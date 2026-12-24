from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.schemas.fields import text_up_to


class NewTag(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: text_up_to(50)


class TagChanges(BaseModel):
    """Only the fields that are sent are changed."""

    model_config = ConfigDict(extra="forbid")

    name: text_up_to(50) = None  # can be missing, but a sent null is refused


class TagDetails(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    created_at: datetime
