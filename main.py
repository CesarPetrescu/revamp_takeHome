from contextlib import asynccontextmanager

from fastapi import FastAPI

from connector import get_database_backend, initialize_database
from event_service import fetch_user_summary, store_event
from schemas import EventIn, EventResponse, UserSummary


@asynccontextmanager
async def lifespan(_: FastAPI):
    initialize_database()
    yield


app = FastAPI(
    title="Event Processing Service",
    lifespan=lifespan,
)


@app.get("/")
def root() -> dict[str, str]:
    return {
        "message": "Event Processing Service",
        "docs": "/docs",
        "database_backend": get_database_backend(),
    }


@app.post("/events", response_model=EventResponse)
def create_event(event: EventIn):
    return store_event(event)


@app.get("/users/{user_id}/summary", response_model=UserSummary)
def get_user_summary(user_id: str) -> UserSummary:
    return fetch_user_summary(user_id)
