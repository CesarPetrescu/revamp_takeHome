# Event Processing Service

Simple FastAPI service for ingesting e-commerce events, storing them in either SQLite or Postgres and returning per-user summaries.

## Data Model / Storage Design

- `event_id TEXT PRIMARY KEY`
- `user_id TEXT NOT NULL`
- `event_type TEXT NOT NULL`
- `product_id TEXT NOT NULL`

## Scaling Notes
todo

## Assumptions and Tradeoffs

