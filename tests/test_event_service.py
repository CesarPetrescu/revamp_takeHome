import json
import os
import sqlite3
import time
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import connector_postgres
import connector_sqlite
from event_service import fetch_user_summary, store_event
from fastapi import HTTPException
from schemas import EventIn
from settings import get_settings


class SQLiteEventServiceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = TemporaryDirectory()
        self.sqlite_path = Path(self.temp_dir.name) / "events.db"

        self.previous_backend = os.environ.get("DATABASE_BACKEND")
        self.previous_sqlite_path = os.environ.get("SQLITE_DB_PATH")

        os.environ["DATABASE_BACKEND"] = "sqlite"
        os.environ["SQLITE_DB_PATH"] = str(self.sqlite_path)
        get_settings.cache_clear()
        connector_sqlite.initialize_database()

    def tearDown(self) -> None:
        if self.previous_backend is None:
            os.environ.pop("DATABASE_BACKEND", None)
        else:
            os.environ["DATABASE_BACKEND"] = self.previous_backend

        if self.previous_sqlite_path is None:
            os.environ.pop("SQLITE_DB_PATH", None)
        else:
            os.environ["SQLITE_DB_PATH"] = self.previous_sqlite_path

        get_settings.cache_clear()
        self.temp_dir.cleanup()

    def test_initialize_database_creates_user_id_index(self) -> None:
        with sqlite3.connect(self.sqlite_path) as connection:
            indexes = connection.execute("PRAGMA index_list('events')").fetchall()

        index_names = {index[1] for index in indexes}
        self.assertIn("idx_events_user_id", index_names)

        with sqlite3.connect(self.sqlite_path) as connection:
            index_columns = connection.execute(
                "PRAGMA index_info('idx_events_user_id')"
            ).fetchall()

        self.assertEqual(["user_id"], [column[2] for column in index_columns])

    def test_store_event_creates_summary_and_ignores_exact_duplicate(self) -> None:
        event = EventIn(
            event_id="evt_001",
            user_id="u123",
            event_type="product_view",
            product_id="p45",
        )

        response = store_event(event)
        self.assertEqual(201, response.status_code)
        self.assertEqual(
            {"status": "created", "event_id": "evt_001"},
            json.loads(response.body),
        )

        duplicate_response = store_event(event)
        self.assertEqual("ignored", duplicate_response.status)
        self.assertEqual("evt_001", duplicate_response.event_id)

        summary = fetch_user_summary("u123")
        self.assertEqual(
            {
                "user_id": "u123",
                "views": 1,
                "adds_to_cart": 0,
                "purchases": 0,
            },
            summary.model_dump(),
        )

    def test_summary_nonexistent_user_returns_zeros(self) -> None:
        summary = fetch_user_summary("no_such_user")
        self.assertEqual(
            {
                "user_id": "no_such_user",
                "views": 0,
                "adds_to_cart": 0,
                "purchases": 0,
            },
            summary.model_dump(),
        )

    def test_summary_multiple_event_types(self) -> None:
        events = [
            EventIn(event_id="e1", user_id="u1", event_type="product_view", product_id="p1"),
            EventIn(event_id="e2", user_id="u1", event_type="product_view", product_id="p2"),
            EventIn(event_id="e3", user_id="u1", event_type="add_to_cart", product_id="p1"),
            EventIn(event_id="e4", user_id="u1", event_type="purchase", product_id="p1"),
            EventIn(event_id="e5", user_id="u1", event_type="purchase", product_id="p2"),
            EventIn(event_id="e6", user_id="u1", event_type="purchase", product_id="p3"),
        ]
        for event in events:
            store_event(event)

        summary = fetch_user_summary("u1")
        self.assertEqual(
            {
                "user_id": "u1",
                "views": 2,
                "adds_to_cart": 1,
                "purchases": 3,
            },
            summary.model_dump(),
        )

    def test_store_event_rejects_duplicate_id_with_different_data(self) -> None:
        original_event = EventIn(
            event_id="evt_001",
            user_id="u123",
            event_type="product_view",
            product_id="p45",
        )
        conflicting_event = EventIn(
            event_id="evt_001",
            user_id="u123",
            event_type="purchase",
            product_id="p45",
        )

        store_event(original_event)

        with self.assertRaises(HTTPException) as context:
            store_event(conflicting_event)

        self.assertEqual(409, context.exception.status_code)
        self.assertIn("already exists with different data", context.exception.detail)

    def test_benchmark_1m_inserts_and_summaries(self) -> None:
        num_events = 1_000_000
        num_users = 1_000
        event_types = ["product_view", "add_to_cart", "purchase"]

        # Build all events upfront so construction time isn't measured
        events = [
            EventIn(
                event_id=f"evt_{i}",
                user_id=f"u_{i % num_users}",
                event_type=event_types[i % 3],
                product_id=f"p_{i % 500}",
            )
            for i in range(num_events)
        ]

        # Benchmark inserts
        start = time.perf_counter()
        for event in events:
            store_event(event)
        insert_elapsed = time.perf_counter() - start

        print(
            f"\n[benchmark] {num_events:,} inserts: {insert_elapsed:.2f}s "
            f"({num_events / insert_elapsed:,.0f} events/sec)"
        )

        # Benchmark summaries — query every user
        start = time.perf_counter()
        for uid in range(num_users):
            summary = fetch_user_summary(f"u_{uid}")
            # Each user has 1_000_000 / 1_000 = 1_000 events
            total = summary.views + summary.adds_to_cart + summary.purchases
            self.assertEqual(1_000, total)
        summary_elapsed = time.perf_counter() - start

        print(
            f"[benchmark] {num_users:,} summary queries: {summary_elapsed:.2f}s "
            f"({num_users / summary_elapsed:,.0f} queries/sec)"
        )

        # Sanity-check one user's breakdown
        s = fetch_user_summary("u_0")
        # u_0 gets events 0,1000,2000,... -> event_type cycles: i%3
        # For i where i%1000==0: types are 0%3=0, 1000%3=1, 2000%3=2, 3000%3=0, ...
        # 1000 events total, cycling through 3 types → 334, 333, 333
        self.assertEqual(334, s.views)
        self.assertEqual(333, s.adds_to_cart)
        self.assertEqual(333, s.purchases)


class PostgresSchemaTests(unittest.TestCase):
    def test_initialize_database_creates_user_id_index(self) -> None:
        executed_sql = []

        class FakeCursor:
            def __enter__(self):
                return self

            def __exit__(self, exc_type, exc, tb):
                return False

            def execute(self, sql, params=None):
                del params
                executed_sql.append(" ".join(sql.split()))

        class FakeConnection:
            def __init__(self):
                self.committed = False
                self.closed = False
                self.cursor_instance = FakeCursor()

            def cursor(self):
                return self.cursor_instance

            def commit(self):
                self.committed = True

            def close(self):
                self.closed = True

        connection = FakeConnection()

        with patch.object(connector_postgres, "get_connection", return_value=connection):
            connector_postgres.initialize_database()

        self.assertTrue(
            any(
                "CREATE INDEX IF NOT EXISTS idx_events_user_id ON events (user_id)"
                in statement
                for statement in executed_sql
            )
        )
        self.assertTrue(connection.committed)
        self.assertTrue(connection.closed)


if __name__ == "__main__":
    unittest.main()
