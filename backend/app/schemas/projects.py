from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.schemas.fields import LongText, text_up_to


class NewProject(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: text_up_to(200)
    description: LongText | None = None


class ProjectChanges(BaseModel):
    """Only the fields that are sent are changed."""

    model_config = ConfigDict(extra="forbid")

    name: text_up_to(200) = None  # can be missing, but a sent null is refused
    description: LongText | None = None


class ProjectDetails(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    client_id: int
    name: str
    description: str | None
    created_at: datetime


class ClientOfProject(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str


class ProjectWithClient(ProjectDetails):
    """Only for the list of all own projects, which belong to several clients."""

    client: ClientOfProject


class ProjectList(BaseModel):
    """The answer of the MCP tool. The total also counts the projects that are left out."""

    total: int
    projects: list[ProjectWithClient]
