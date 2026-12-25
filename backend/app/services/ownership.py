"""Every query for a freelancer's records starts here, so it finds only their own."""

from sqlalchemy import Select, select
from sqlalchemy.orm import Session

from app.models import Client, Note, Project, Request, Tag, User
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


def own_requests(user: User) -> Select[tuple[Request]]:
    return (
        select(Request)
        .join(Request.project)
        .join(Project.client)
        .where(Client.user_id == user.id)
    )


def lock_request(session: Session, user: User, request_id: int) -> Request:
    """Lock the request before changing or deleting it. Its project and client are not locked."""
    query = own_requests(user).where(Request.id == request_id).with_for_update(of=Request)
    request = session.scalar(query)
    if request is None:
        raise NotFound("Request not found.")
    return request


def own_notes(user: User) -> Select[tuple[Note]]:
    return select(Note).join(Note.project).join(Project.client).where(Client.user_id == user.id)


def find_note(session: Session, user: User, note_id: int, lock: bool = False) -> Note:
    """Lock the note before changing or deleting it. Its project and client are not locked."""
    query = own_notes(user).where(Note.id == note_id)
    if lock:
        query = query.with_for_update(of=Note)
    note = session.scalar(query)
    if note is None:
        raise NotFound("Note not found.")
    return note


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


def lock_tags(session: Session, user: User, tag_ids: set[int]) -> None:
    """Lock the tags before linking them, always by id, so two calls cannot block each other."""
    query = own_tags(user).where(Tag.id.in_(tag_ids)).order_by(Tag.id).with_for_update(of=Tag)
    if len(session.scalars(query).all()) < len(tag_ids):
        raise NotFound("Tag not found.")
