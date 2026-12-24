"""Every query for a freelancer's records starts here, so it finds only their own."""

from sqlalchemy import Select, select
from sqlalchemy.orm import Session

from app.models import Client, Project, Tag, User
from app.services.errors import NotFound


def own_clients(user: User) -> Select[tuple[Client]]:
    return select(Client).where(Client.user_id == user.id)


def find_client(session: Session, user: User, client_id: int, lock: bool = False) -> Client:
    """Lock the client before changing or deleting it, so a second call waits for the first."""
    query = own_clients(user).where(Client.id == client_id)
    if lock:
        query = query.with_for_update(of=Client)
    client = session.scalar(query)
    if client is None:
        raise NotFound("Client not found.")
    return client


def own_projects(user: User) -> Select[tuple[Project]]:
    return select(Project).join(Project.client).where(Client.user_id == user.id)


def find_project(session: Session, user: User, project_id: int, lock: bool = False) -> Project:
    """Lock the project before changing or deleting it. Its client is not locked."""
    query = own_projects(user).where(Project.id == project_id)
    if lock:
        query = query.with_for_update(of=Project)
    project = session.scalar(query)
    if project is None:
        raise NotFound("Project not found.")
    return project


def own_tags(user: User) -> Select[tuple[Tag]]:
    return select(Tag).where(Tag.user_id == user.id)


def find_tag(session: Session, user: User, tag_id: int, lock: bool = False) -> Tag:
    """Lock the tag before changing or deleting it, so a second call waits for the first."""
    query = own_tags(user).where(Tag.id == tag_id)
    if lock:
        query = query.with_for_update(of=Tag)
    tag = session.scalar(query)
    if tag is None:
        raise NotFound("Tag not found.")
    return tag
