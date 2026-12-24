from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.schemas.fields import Email, text_up_to


class NewClient(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: text_up_to(200)
    company: text_up_to(200) | None = None
    email: Email | None = None
    phone: text_up_to(50) | None = None


class ClientChanges(BaseModel):
    """Only the fields that are sent are changed."""

    model_config = ConfigDict(extra="forbid")

    name: text_up_to(200) = None  # can be missing, but a sent null is refused
    company: text_up_to(200) | None = None
    email: Email | None = None
    phone: text_up_to(50) | None = None


class ClientDetails(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    company: str | None
    email: str | None
    phone: str | None
    created_at: datetime
