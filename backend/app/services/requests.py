"""Change requests from a client, not HTTP requests."""

from sqlalchemy import Function, Select, delete, func, insert, select
from sqlalchemy.orm import Session

from app.models import Client, Project, Request, Tag, User, request_tags
from app.schemas.requests import (
    NewRequest,
    RequestChanges,
    RequestDetails,
    RequestWithParents,
    Status,
)
from app.services.errors import NotFound
from app.services.ownership import find_project, lock_request, lock_tags, own_requests

# The order of every list of requests. False comes before true, so not done is first.
list_order = (Request.status == "done", Request.due_date.nulls_last(), Request.id)

# Without a due date the comparison gives null, and coalesce makes it false.
overdue = func.coalesce(
    (Request.due_date < func.current_date()) & (Request.status != "done"), False
).label("overdue")


def id_and_name(model: type[Client] | type[Project] | type[Tag]) -> Function:
    """A small object in one value, so it needs no query of its own."""
    return func.json_build_object("id", model.id, "name", model.name)


# ARRAY(SELECT ...) in SQL: all tags of one request in one value, or an empty list.
tags = func.array(
    select(id_and_name(Tag))
    .join(request_tags, request_tags.c.tag_id == Tag.id)
    .where(request_tags.c.request_id == Request.id)
    .order_by(func.lower(Tag.name))
    .scalar_subquery()
).label("tags")


def own_details(user: User) -> Select:
    """Own requests with every field of the answer, so one query is enough for a whole list."""
    return own_requests(user).with_only_columns(*Request.__table__.columns, overdue, tags)


def list_requests(session: Session, user: User, project_id: int) -> list[RequestDetails]:
    find_project(session, user, project_id)  # without this, a missing project gives an empty list
    query = own_details(user).where(Request.project_id == project_id).order_by(*list_order)
    return [RequestDetails.model_validate(row) for row in session.execute(query)]


def list_all_requests(
    session: Session,
    user: User,
    statuses: set[Status],
    is_overdue: bool | None,
    project_id: int | None = None,
) -> list[RequestWithParents]:
    """Own requests in all projects. No statuses, or None for the others, means no filter."""
    query = own_details(user).order_by(*list_order)
    query = query.add_columns(
        id_and_name(Project).label("project"), id_and_name(Client).label("client")
    )
    if statuses:
        query = query.where(Request.status.in_(statuses))
    if is_overdue is not None:
        query = query.where(overdue == is_overdue)
    if project_id is not None:
        find_project(session, user, project_id)  # a missing project is an error, not an empty list
        query = query.where(Request.project_id == project_id)
    return [RequestWithParents.model_validate(row) for row in session.execute(query)]


def read_request(session: Session, user: User, request_id: int) -> RequestDetails:
    row = session.execute(own_details(user).where(Request.id == request_id)).one_or_none()
    if row is None:
        raise NotFound("Request not found.")
    return RequestDetails.model_validate(row)


def create_request(
    session: Session, user: User, project_id: int, new_request: NewRequest
) -> RequestDetails:
    # The lock keeps the project from being deleted before the request is saved.
    project = find_project(session, user, project_id, lock=True)
    request = Request(project_id=project.id, **new_request.model_dump(exclude={"tag_ids"}))
    session.add(request)
    session.flush()  # the database sets the id
    replace_tags(session, user, request.id, new_request.tag_ids)
    return commit_and_answer(session, user, request.id)


def change_request(
    session: Session, user: User, request_id: int, changes: RequestChanges
) -> RequestDetails:
    request = lock_request(session, user, request_id)
    for field, value in changes.model_dump(exclude_unset=True, exclude={"tag_ids"}).items():
        setattr(request, field, value)
    session.flush()
    if changes.tag_ids is not None:  # None means missing, because a sent null is refused
        replace_tags(session, user, request_id, changes.tag_ids)
    return commit_and_answer(session, user, request_id)


def replace_tags(session: Session, user: User, request_id: int, tag_ids: list[int]) -> None:
    """Only for a locked or new request. Uses plain SQL, where a link that is gone is no error."""
    unique_ids = set(tag_ids)
    # Deleting a tag locks the tag and then its links, so this has to use the same order.
    lock_tags(session, user, unique_ids)
    session.execute(delete(request_tags).where(request_tags.c.request_id == request_id))
    if unique_ids:
        links = [{"request_id": request_id, "tag_id": tag_id} for tag_id in unique_ids]
        session.execute(insert(request_tags), links)


def commit_and_answer(session: Session, user: User, request_id: int) -> RequestDetails:
    # Read the answer first, because after the commit another call can delete the request.
    answer = read_request(session, user, request_id)
    session.commit()
    return answer


def delete_request(session: Session, user: User, request_id: int) -> None:
    lock_request(session, user, request_id)
    # Not session.delete(): with loaded tags, it fails if one of the links is already gone.
    session.execute(delete(Request).where(Request.id == request_id))
    session.commit()
