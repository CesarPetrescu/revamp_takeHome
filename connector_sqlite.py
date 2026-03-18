from contextlib import closing
import sqlite3

from db_errors import DuplicateEventIdError
from schemas import EventIn
from settings import get_settings


def get_connection() -> sqlite3.Connection:
    sqlite_path = get_settings().sqlite_db_path
    sqlite_path.parent.mkdir(parents=True, exist_ok=True)

    connection = sqlite3.connect(sqlite_path)
    connection.row_factory = sqlite3.Row
    return connection


def initialize_database() -> None:
    with closing(get_connection()) as connection:
        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS events (
                event_id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                event_type TEXT NOT NULL CHECK (
                    event_type IN ('product_view', 'add_to_cart', 'purchase')
                ),
                product_id TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_events_user_id ON events (user_id);
            """
        )
        connection.commit()


def insert_event(event: EventIn) -> None:
    with closing(get_connection()) as connection:
        try:
            connection.execute(
                """
                INSERT INTO events (event_id, user_id, event_type, product_id)
                VALUES (?, ?, ?, ?)
                """,
                (event.event_id, event.user_id, event.event_type, event.product_id),
            )
            connection.commit()
        except sqlite3.IntegrityError as exc:
            raise DuplicateEventIdError from exc


def fetch_event_by_id(event_id: str) -> dict[str, str] | None:
    with closing(get_connection()) as connection:
        row = connection.execute(
            """
            SELECT event_id, user_id, event_type, product_id
            FROM events
            WHERE event_id = ?
            """,
            (event_id,),
        ).fetchone()

    return dict(row) if row else None


def fetch_user_summary_row(user_id: str) -> dict[str, int]:
    with closing(get_connection()) as connection:
        row = connection.execute(
            """
            SELECT
                COALESCE(SUM(CASE WHEN event_type = 'product_view' THEN 1 ELSE 0 END), 0) AS views,
                COALESCE(SUM(CASE WHEN event_type = 'add_to_cart' THEN 1 ELSE 0 END), 0) AS adds_to_cart,
                COALESCE(SUM(CASE WHEN event_type = 'purchase' THEN 1 ELSE 0 END), 0) AS purchases
            FROM events
            WHERE user_id = ?
            """,
            (user_id,),
        ).fetchone()

    return dict(row)
