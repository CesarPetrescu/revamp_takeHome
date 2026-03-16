from dataclasses import dataclass
from functools import lru_cache
import os
from pathlib import Path
from urllib.parse import quote_plus


BASE_DIR = Path(__file__).resolve().parent
ENV_FILE = BASE_DIR / ".env"


def load_dotenv() -> None:
    if not ENV_FILE.exists():
        return

    for raw_line in ENV_FILE.read_text().splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue

        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip("\"'"))


@dataclass(frozen=True)
class Settings:
    database_backend: str
    sqlite_db_path: Path
    postgres_url: str
    postgres_host: str
    postgres_port: int
    postgres_db: str
    postgres_user: str
    postgres_password: str


def _resolve_sqlite_path(raw_path: str) -> Path:
    sqlite_path = Path(raw_path)
    if not sqlite_path.is_absolute():
        sqlite_path = BASE_DIR / sqlite_path
    return sqlite_path


def _build_postgres_url() -> str:
    explicit_url = os.getenv("POSTGRES_URL", "").strip()
    if explicit_url:
        return explicit_url

    host = os.getenv("POSTGRES_HOST", "localhost").strip()
    port = os.getenv("POSTGRES_PORT", "5432").strip()
    database = os.getenv("POSTGRES_DB", "event_service").strip()
    user = os.getenv("POSTGRES_USER", "app_user").strip()
    password = os.getenv("POSTGRES_PASSWORD", "app_password").strip()

    return (
        f"postgresql://{quote_plus(user)}:{quote_plus(password)}"
        f"@{host}:{port}/{database}"
    )


@lru_cache
def get_settings() -> Settings:
    load_dotenv()

    database_backend = os.getenv("DATABASE_BACKEND", "sqlite").strip().lower()
    if database_backend not in {"sqlite", "postgres"}:
        raise ValueError(
            "DATABASE_BACKEND must be either 'sqlite' or 'postgres'"
        )

    return Settings(
        database_backend=database_backend,
        sqlite_db_path=_resolve_sqlite_path(
            os.getenv("SQLITE_DB_PATH", "events.db").strip()
        ),
        postgres_url=_build_postgres_url(),
        postgres_host=os.getenv("POSTGRES_HOST", "localhost").strip(),
        postgres_port=int(os.getenv("POSTGRES_PORT", "5432").strip()),
        postgres_db=os.getenv("POSTGRES_DB", "event_service").strip(),
        postgres_user=os.getenv("POSTGRES_USER", "app_user").strip(),
        postgres_password=os.getenv("POSTGRES_PASSWORD", "app_password").strip(),
    )
