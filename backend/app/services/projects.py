from collections.abc import Sequence

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models import Project, User
from app.schemas.projects import NewProject, ProjectChanges, ProjectDetails
from app.services.ownership import find_client, find_project, own_projects


def list_projects(session: Session, user: User, client_id: int) -> Sequence[Project]:
    find_client(session, user, client_id)  # without this, a missing client gives an empty list
    query = own_projects(user).where(Project.client_id == client_id)
    return session.scalars(query.order_by(func.lower(Project.name), Project.id)).all()


def create_project(
    session: Session, user: User, client_id: int, new_project: NewProject
) -> ProjectDetails:
    # The lock keeps the client from being deleted before the project is saved.
    client = find_client(session, user, client_id, lock=True)
    project = Project(client_id=client.id, **new_project.model_dump())
    session.add(project)
    session.flush()  # the database sets the id and created_at
    return commit_and_answer(session, project)


def change_project(
    session: Session, user: User, project_id: int, changes: ProjectChanges
) -> ProjectDetails:
    project = find_project(session, user, project_id, lock=True)
    for field, value in changes.model_dump(exclude_unset=True).items():
        setattr(project, field, value)
    return commit_and_answer(session, project)


def commit_and_answer(session: Session, project: Project) -> ProjectDetails:
    # Read the answer first, because after the commit another call can delete the project.
    answer = ProjectDetails.model_validate(project)
    session.commit()
    return answer


def delete_project(session: Session, user: User, project_id: int) -> None:
    session.delete(find_project(session, user, project_id, lock=True))
    session.commit()
