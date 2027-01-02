from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict

from app.schemas.fields import text_up_to


class Question(BaseModel):
    model_config = ConfigDict(extra="forbid")

    question: text_up_to(500)


class ParentOfRecord(BaseModel):
    """The project or the client of a record."""

    id: int
    name: str


class FoundRecord(BaseModel):
    """A note or a request that the search found."""

    model_config = ConfigDict(from_attributes=True)

    type: Literal["note", "request"]
    id: int
    title: str | None  # null for a note
    text: str
    agreed_on: date | None  # null for a request
    project: ParentOfRecord
    client: ParentOfRecord


class AnswerDetails(BaseModel):
    status: Literal[
        "answered", "answered_without_sources", "not_found", "unavailable", "limit_reached"
    ]
    answer: str | None
    records: list[FoundRecord]
