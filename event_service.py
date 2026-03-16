from fastapi import HTTPException, status
from fastapi.responses import JSONResponse

from connector import DuplicateEventIdError, fetch_event_by_id, fetch_user_summary_row, insert_event
from schemas import EventIn, EventResponse, UserSummary


def store_event(event: EventIn) -> JSONResponse | EventResponse:
    try:
        insert_event(event)
    except DuplicateEventIdError:
        existing_event = fetch_event_by_id(event.event_id)

        if existing_event and existing_event == event.model_dump():
            return EventResponse(status="ignored", event_id=event.event_id)

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"event_id '{event.event_id}' already exists with different data",
        ) from None

    return JSONResponse(
        status_code=status.HTTP_201_CREATED,
        content=EventResponse(status="created", event_id=event.event_id).model_dump(),
    )


def fetch_user_summary(user_id: str) -> UserSummary:
    summary_row = fetch_user_summary_row(user_id)
    return UserSummary(
        user_id=user_id,
        views=summary_row["views"],
        adds_to_cart=summary_row["adds_to_cart"],
        purchases=summary_row["purchases"],
    )
