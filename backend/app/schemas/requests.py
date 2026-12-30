"""Schemas for change requests from a client, not for HTTP requests."""

from datetime import date, datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.fields import LongText, RecordId, text_up_to

Status = Literal["open", "in_progress", "done"]
Priority = Literal["low", "medium", "high"]
TagIds = Annotated[list[RecordId], Field(max_length=50)]  # the same id twice counts as two here


class NewRequestWithoutTags(BaseModel):
    """The fields of a new request. Tags cannot be set here."""

    model_config = ConfigDict(extra="forbid")

    title: text_up_to(200)
    description: LongText
    status: Status = "open"
    priority: Priority = "medium"
    due_date: date | None = None


class NewRequest(NewRequestWithoutTags):
    tag_ids: TagIds = []


class RequestChangesWithoutTags(BaseModel):
    """Only the fields that are sent are changed. Tags cannot be changed here."""

    model_config = ConfigDict(extra="forbid")

    # All fields can be missing, but a sent null is refused, except for the due date.
    title: text_up_to(200) = None
    description: LongText = None
    status: Status = None
    priority: Priority = None
    due_date: date | None = None


class RequestChanges(RequestChangesWithoutTags):
    """Only the fields that are sent are changed."""

    tag_ids: TagIds = None  # can be missing, but a sent null is refused


class TagOfRequest(BaseModel):
    id: int
    name: str


class RequestDetails(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    project_id: int
    title: str
    description: str
    status: Status
    priority: Priority
    due_date: date | None
    overdue: bool
    tags: list[TagOfRequest]
    created_at: datetime


class ParentOfRequest(BaseModel):
    """The project or the client of a request."""

    id: int
    name: str


class RequestWithParents(RequestDetails):
    """Only for the list of all own requests, which come from several projects and clients."""

    project: ParentOfRequest
    client: ParentOfRequest


class RequestList(BaseModel):
    """The answer of the MCP tool. The total also counts the requests that are left out."""

    total: int
    requests: list[RequestWithParents]
