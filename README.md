# Event Processing Service

Simple FastAPI service for ingesting e-commerce events, storing them in either SQLite or Postgres and returning per-user summaries.

## Quick Start
```bash
# SQLite (default)
pip install -r requirements.txt
uvicorn main:app --reload

# PostgreSQL (via Docker Compose)
docker compose up --build

# Tests (needs venv activated)
source venv/bin/activate
python -m unittest tests.test_event_service -v

# Run without the benchmark (faster)
python -m unittest tests.test_event_service.SQLiteEventServiceTests.test_summary_nonexistent_user_returns_zeros tests.test_event_service.SQLiteEventServiceTests.test_summary_multiple_event_types tests.test_event_service.SQLiteEventServiceTests.test_store_event_creates_summary_and_ignores_exact_duplicate tests.test_event_service.SQLiteEventServiceTests.test_store_event_rejects_duplicate_id_with_different_data tests.test_event_service.PostgresSchemaTests -v
```

## Data Model / Storage Design

Events are stored in a single `events` table:

| Column       | Type | Constraint              |
|--------------|------|-------------------------|
| `event_id`   | TEXT | PRIMARY KEY             |
| `user_id`    | TEXT | NOT NULL, INDEXED       |
| `event_type` | TEXT | NOT NULL, CHECK IN (product_view, add_to_cart, purchase) |
| `product_id` | TEXT | NOT NULL                |

`event_id` is the primary key, so the database rejects duplicate event
IDs and prevents double-counting. The service treats an exact retry as
ignored and returns a conflict only when the same `event_id` is reused
with different data.

An index on `user_id` supports the summary query and avoids a full
table scan when aggregating events for a single user.


## Test Coverage

| Test | What it verifies |
|------|-----------------|
| `test_initialize_database_creates_user_id_index` (SQLite) | Schema creates `idx_events_user_id` index on `user_id` |
| `test_store_event_creates_summary_and_ignores_exact_duplicate` | Insert returns 201, exact retry returns "ignored", summary counts correctly, no double-counting |
| `test_summary_nonexistent_user_returns_zeros` | Summary for unknown user returns all-zero counts |
| `test_summary_multiple_event_types` | All three event types (`product_view`, `add_to_cart`, `purchase`) are counted correctly |
| `test_store_event_rejects_duplicate_id_with_different_data` | Same `event_id` with different payload returns 409 |
| `test_benchmark_1m_inserts_and_summaries` | Inserts 1M events across 1K users, queries all summaries, asserts correctness and prints throughput |

## Scaling Notes
SQLite is included for local development only and does not support
concurrent writes.

With PostgreSQL, the system scales horizontally:

**Application layer:** The backend is stateless, so multiple replicas
can run behind a load balancer (Kubernetes Deployment + HPA, or
equivalent). Autoscaling can be driven by CPU utilization or
requests-per-second.

**Database layer:** A single primary handles writes, with read replicas
serving the summary endpoint. Connection routing via PgBouncer or
application-level logic.

**Caching:** Redis can be introduced for frequently requested user
summaries. The service checks cache first, falls back to Postgres on
miss. Postgres remains the source of truth; cache is invalidated on
new events for that user.

**Not in scope for v1:** async ingest queue (Redis/Kafka) for burst
absorption, connection pooling, horizontal DB sharding.

## Assumptions and Tradeoffs

- Events are written synchronously, with no queue or background
  workers. Simpler to reason about, but under burst traffic the
  database becomes the bottleneck.

- No authentication or rate limiting. In production, both would sit at
  the API gateway / load balancer level.

- SQLite is supported as an alternative backend for zero-dependency
  local development and testing. PostgreSQL is the production target.

- The summary endpoint computes counts on every request (no
  materialized view or cache). Acceptable at this scale, but would need
  caching or pre-aggregation under heavy read traffic.

- A new database connection is opened per request (no connection
  pooling). Acceptable for this exercise, but in production a pool
  (PgBouncer or psycopg's built-in ConnectionPool) would be necessary.

- The storage backend is selected at startup via DATABASE_BACKEND.
  A connector abstraction layer keeps service logic database-agnostic,
  but adds a layer of indirection that wouldn't be needed in a
  single-backend production deployment.