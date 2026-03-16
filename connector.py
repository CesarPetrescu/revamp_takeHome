from db_errors import DuplicateEventIdError
from schemas import EventIn
from settings import get_settings


def get_database_backend() -> str:
    return get_settings().database_backend


def _get_backend_module():
    if get_database_backend() == "postgres":
        import connector_postgres as backend_module
    else:
        import connector_sqlite as backend_module

    return backend_module


def initialize_database() -> None:
    _get_backend_module().initialize_database()


def insert_event(event: EventIn) -> None:
    _get_backend_module().insert_event(event)


def fetch_event_by_id(event_id: str) -> dict[str, str] | None:
    return _get_backend_module().fetch_event_by_id(event_id)


def fetch_user_summary_row(user_id: str) -> dict[str, int]:
    return _get_backend_module().fetch_user_summary_row(user_id)
