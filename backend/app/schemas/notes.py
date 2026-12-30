from datetime import date, datetime

from pydantic import BaseModel, ConfigDict

from app.schemas.fields import LongText


class NewNote(BaseModel):
    model_config = ConfigDict(extra="forbid")

    content: LongText
    agreed_on: date = None  # can be missing, but a sent null is refused


class NoteChanges(BaseModel):
    """Only the fields that are sent are changed."""

    model_config = ConfigDict(extra="forbid")

    # Both fields can be missing, but a sent null is refused.
    content: LongText = None
    agreed_on: date = None


class NoteDetails(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    project_id: int
    content: str
    agreed_on: date
    created_at: datetime


class ParentOfNote(BaseModel):
    """The project or the client of a note."""

    id: int
    name: str


class NoteWithParents(NoteDetails):
    """Only for the search, which finds notes from several projects and clients."""

    project: ParentOfNote
    client: ParentOfNote


class NoteList(BaseModel):
    """The answer of the MCP tool. The total also counts the notes that are left out."""

    total: int
    notes: list[NoteWithParents]
