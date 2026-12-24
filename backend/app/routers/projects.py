from fastapi import APIRouter

from app.database import DbSession
from app.dependencies import CurrentUser
from app.schemas.fields import RecordId
from app.schemas.projects import NewProject, ProjectChanges, ProjectDetails
from app.services import projects
from app.services.ownership import find_project

router = APIRouter(prefix="/api")


@router.get("/clients/{client_id}/projects", response_model=list[ProjectDetails])
def list_projects(client_id: RecordId, user: CurrentUser, session: DbSession):
    return projects.list_projects(session, user, client_id)


@router.post("/clients/{client_id}/projects", status_code=201, response_model=ProjectDetails)
def create_project(
    client_id: RecordId, new_project: NewProject, user: CurrentUser, session: DbSession
):
    return projects.create_project(session, user, client_id, new_project)


@router.get("/projects/{project_id}", response_model=ProjectDetails)
def read_project(project_id: RecordId, user: CurrentUser, session: DbSession):
    return find_project(session, user, project_id)


@router.patch("/projects/{project_id}", response_model=ProjectDetails)
def change_project(
    project_id: RecordId, changes: ProjectChanges, user: CurrentUser, session: DbSession
):
    return projects.change_project(session, user, project_id, changes)


@router.delete("/projects/{project_id}", status_code=204)
def delete_project(project_id: RecordId, user: CurrentUser, session: DbSession):
    projects.delete_project(session, user, project_id)
