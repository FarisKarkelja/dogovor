"""Change requests from a client, not HTTP requests."""

from sqlalchemy import Select, delete, func, insert, select
from sqlalchemy.orm import Session

from app.models import Request, Tag, User, request_tags
from app.schemas.requests import NewRequest, RequestChanges, RequestDetails
from app.services.errors import NotFound
from app.services.ownership import find_project, lock_request, lock_tags, own_requests

# Without a due date the comparison gives null, and coalesce makes it false.
overdue = func.coalesce(
    (Request.due_date < func.current_date()) & (Request.status != "done"), False
).label("overdue")

# ARRAY(SELECT ...) in SQL: all tags of one request in one value, or an empty list.
tags = func.array(
    select(func.json_build_object("id", Tag.id, "name", Tag.name))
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
    query = own_details(user).where(Request.project_id == project_id)
    # False comes before true, so the requests that are not done are first.
    query = query.order_by(Request.status == "done", Request.due_date.nulls_last(), Request.id)
    return [RequestDetails.model_validate(row) for row in session.execute(query)]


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
