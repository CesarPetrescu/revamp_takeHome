from contextlib import closing

from db_errors import DuplicateEventIdError
from schemas import EventIn
from settings import get_settings


def get_connection():
    import psycopg
    from psycopg.rows import dict_row

    return psycopg.connect(get_settings().postgres_url, row_factory=dict_row)


def initialize_database() -> None:
    with closing(get_connection()) as connection:
        with connection.cursor() as cursor:
            cursor.execute(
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
    import psycopg

    with closing(get_connection()) as connection:
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    INSERT INTO events (event_id, user_id, event_type, product_id)
                    VALUES (%s, %s, %s, %s)
                    """,
                    (
                        event.event_id,
                        event.user_id,
                        event.event_type,
                        event.product_id,
                    ),
                )
            connection.commit()
        except psycopg.IntegrityError as exc:
            connection.rollback()
            raise DuplicateEventIdError from exc


def fetch_event_by_id(event_id: str) -> dict[str, str] | None:
    with closing(get_connection()) as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT event_id, user_id, event_type, product_id
                FROM events
                WHERE event_id = %s
                """,
                (event_id,),
            )
            row = cursor.fetchone()

    return row


def fetch_user_summary_row(user_id: str) -> dict[str, int]:
    with closing(get_connection()) as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT
                    COALESCE(SUM(CASE WHEN event_type = 'product_view' THEN 1 ELSE 0 END), 0) AS views,
                    COALESCE(SUM(CASE WHEN event_type = 'add_to_cart' THEN 1 ELSE 0 END), 0) AS adds_to_cart,
                    COALESCE(SUM(CASE WHEN event_type = 'purchase' THEN 1 ELSE 0 END), 0) AS purchases
                FROM events
                WHERE user_id = %s
                """,
                (user_id,),
            )
            row = cursor.fetchone()

    return row
