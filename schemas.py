from typing import Literal

from pydantic import BaseModel


class EventIn(BaseModel):
    event_id: str
    user_id: str
    event_type: Literal["product_view", "add_to_cart", "purchase"]
    product_id: str


class EventResponse(BaseModel):
    status: Literal["created", "ignored"]
    event_id: str


class UserSummary(BaseModel):
    user_id: str
    views: int
    adds_to_cart: int
    purchases: int
