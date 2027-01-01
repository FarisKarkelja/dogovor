import math
from array import array
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import func, insert, null, select
from sqlalchemy.exc import IntegrityError, ProgrammingError

from app.models import request_tags
from records import (
    new_client,
    new_embedding,
    new_note,
    new_project,
    new_request,
    new_tag,
    new_user,
)

LONG_AGO = datetime(2020, 1, 1, tzinfo=UTC)


def error_when_saving(session, record, error=IntegrityError):
    """Save a bad record and return PostgreSQL's details, so tests can check which rule refused it."""
    session.add(record)
    with pytest.raises(error) as caught:
        session.flush()
    return caught.value.orig.diag


def save(session, record):
    """Save a record and read it back, so the values are those in the database."""
    session.add(record)
    session.flush()
    session.refresh(record)
    return record


@pytest.mark.parametrize("blank", ["", " \n\t "])
@pytest.mark.parametrize(
    ("new_record", "table", "column"),
    [
        (new_user, "users", "name"),
        (new_user, "users", "email"),
        (new_user, "users", "password_hash"),
        (new_client, "clients", "name"),
        (new_client, "clients", "company"),
        (new_client, "clients", "email"),
        (new_client, "clients", "phone"),
        (new_project, "projects", "name"),
        (new_project, "projects", "description"),
        (new_request, "requests", "title"),
        (new_request, "requests", "description"),
        (new_note, "notes", "content"),
        (new_tag, "tags", "name"),
        (new_embedding, "embeddings", "fingerprint"),
    ],
)
def test_blank_text_is_refused(session, new_record, table, column, blank):
    details = error_when_saving(session, new_record(**{column: blank}))

    assert details.constraint_name == f"ck_{table}_{column}_not_blank"


@pytest.mark.parametrize(("new_record", "table"), [(new_user, "users"), (new_client, "clients")])
def test_uppercase_email_is_refused(session, new_record, table):
    details = error_when_saving(session, new_record(email="Someone@example.com"))

    assert details.constraint_name == f"ck_{table}_email_lowercase"


@pytest.mark.parametrize(
    ("new_record", "table", "column"),
    [
        (new_user, "users", "name"),
        (new_user, "users", "email"),
        (new_user, "users", "password_hash"),
        (new_user, "users", "created_at"),
        (new_user, "users", "updated_at"),
        (new_client, "clients", "user_id"),
        (new_client, "clients", "name"),
        (new_client, "clients", "created_at"),
        (new_client, "clients", "updated_at"),
        (new_project, "projects", "client_id"),
        (new_project, "projects", "name"),
        (new_project, "projects", "created_at"),
        (new_project, "projects", "updated_at"),
        (new_request, "requests", "project_id"),
        (new_request, "requests", "title"),
        (new_request, "requests", "description"),
        (new_request, "requests", "status"),
        (new_request, "requests", "priority"),
        (new_request, "requests", "created_at"),
        (new_request, "requests", "updated_at"),
        (new_note, "notes", "project_id"),
        (new_note, "notes", "content"),
        (new_note, "notes", "agreed_on"),
        (new_note, "notes", "created_at"),
        (new_note, "notes", "updated_at"),
        (new_tag, "tags", "user_id"),
        (new_tag, "tags", "name"),
        (new_tag, "tags", "created_at"),
        (new_tag, "tags", "updated_at"),
        (new_embedding, "embeddings", "fingerprint"),
        (new_embedding, "embeddings", "vector"),
        (new_embedding, "embeddings", "created_at"),
        (new_embedding, "embeddings", "updated_at"),
    ],
)
def test_missing_value_is_refused(session, new_record, table, column):
    # null() sends NULL to the database. With None, SQLAlchemy would use the default instead.
    details = error_when_saving(session, new_record(**{column: null()}))

    assert (details.sqlstate, details.table_name, details.column_name) == ("23502", table, column)


def test_optional_columns_accept_null(session):
    client = new_client(company=None, email=None, phone=None)
    project = new_project(client=client, description=None)
    session.add(project)
    session.flush()
    session.refresh(client)
    session.refresh(project)

    assert (client.company, client.email, client.phone) == (None, None, None)
    assert project.description is None
    assert save(session, new_request(project=project, due_date=None)).due_date is None


@pytest.mark.parametrize(
    "new_record",
    [new_user, new_client, new_project, new_request, new_note, new_tag, new_embedding],
)
def test_id_cannot_be_chosen(session, new_record):
    details = error_when_saving(session, new_record(id=1), error=ProgrammingError)

    assert details.sqlstate == "428C9"  # the id is always generated


@pytest.mark.parametrize(
    ("new_record", "column", "constraint"),
    [
        (new_client, "user_id", "fk_clients_user_id_users"),
        (new_project, "client_id", "fk_projects_client_id_clients"),
        (new_request, "project_id", "fk_requests_project_id_projects"),
        (new_note, "project_id", "fk_notes_project_id_projects"),
        (new_tag, "user_id", "fk_tags_user_id_users"),
        (new_embedding, "note_id", "fk_embeddings_note_id_notes"),
        (new_embedding, "request_id", "fk_embeddings_request_id_requests"),
    ],
)
def test_parent_must_exist(session, new_record, column, constraint):
    details = error_when_saving(session, new_record(**{column: 0}))

    assert details.constraint_name == constraint


def test_user_email_is_unique(session):
    session.add(new_user(email="same@example.com"))
    session.flush()

    details = error_when_saving(session, new_user(email="same@example.com"))

    assert details.constraint_name == "uq_users_email"


def test_client_and_project_details_can_repeat(session):
    user = new_user()
    clients = [new_client(user=user, name="Ana", email="ana@example.com") for _ in range(2)]
    projects = [new_project(client=clients[0], name="Website") for _ in range(2)]
    session.add_all(clients + projects)
    session.flush()

    assert clients[0].id != clients[1].id
    assert projects[0].id != projects[1].id


@pytest.mark.parametrize("status", ["", "Open", "in progress", "closed", "overdue"])
def test_unknown_status_is_refused(session, status):
    details = error_when_saving(session, new_request(status=status))

    assert details.constraint_name == "ck_requests_status_allowed"


@pytest.mark.parametrize("priority", ["", "Medium", "normal", "urgent"])
def test_unknown_priority_is_refused(session, priority):
    details = error_when_saving(session, new_request(priority=priority))

    assert details.constraint_name == "ck_requests_priority_allowed"


@pytest.mark.parametrize("status", ["open", "in_progress", "done"])
def test_every_status_is_accepted(session, status):
    assert save(session, new_request(status=status)).status == status


@pytest.mark.parametrize("priority", ["low", "medium", "high"])
def test_every_priority_is_accepted(session, priority):
    assert save(session, new_request(priority=priority)).priority == priority


def test_request_defaults(session):
    request = save(session, new_request())

    assert (request.status, request.priority, request.due_date) == ("open", "medium", None)


def test_due_date_can_be_in_the_past(session):
    yesterday = session.scalar(select(func.current_date())) - timedelta(days=1)

    assert save(session, new_request(due_date=yesterday)).due_date == yesterday


def test_agreed_on_is_today_when_left_out(session):
    # Compare with the database's date, because Python can be in another time zone.
    assert save(session, new_note()).agreed_on == session.scalar(select(func.current_date()))


@pytest.mark.parametrize("days", [-30, 30])
def test_agreed_on_can_be_earlier_or_in_the_future(session, days):
    agreed_on = session.scalar(select(func.current_date())) + timedelta(days=days)

    assert save(session, new_note(agreed_on=agreed_on)).agreed_on == agreed_on


def test_tag_name_is_unique_for_one_freelancer_ignoring_case(session):
    user = new_user()
    assert save(session, new_tag(user=user, name="Bug")).name == "Bug"  # saved as typed

    details = error_when_saving(session, new_tag(user=user, name="bug"))

    assert details.constraint_name == "uq_tags_user_id_lower_name"


def test_two_freelancers_can_have_the_same_tag(session):
    first = save(session, new_tag(user=new_user(email="first@example.com"), name="Bug"))
    second = save(session, new_tag(user=new_user(email="second@example.com"), name="Bug"))

    assert first.id != second.id


def test_requests_and_tags_are_many_to_many(session):
    project = new_project()
    bug = new_tag(user=project.client.user, name="Bug")
    design = new_tag(user=project.client.user, name="Design")
    first = new_request(project=project, title="First", tags=[bug, design])
    second = new_request(project=project, title="Second", tags=[bug])
    session.add_all([first, second])
    session.flush()
    session.expire_all()  # read the links back from the database

    assert {tag.name for tag in first.tags} == {"Bug", "Design"}
    assert {request.title for request in bug.requests} == {"First", "Second"}


@pytest.mark.parametrize(
    ("change", "sqlstate", "rule"),
    [
        ({}, "23505", "pk_request_tags"),  # the same link again
        ({"request_id": 0}, "23503", "fk_request_tags_request_id_requests"),
        ({"tag_id": 0}, "23503", "fk_request_tags_tag_id_tags"),
        ({"request_id": None}, "23502", "request_id"),
        ({"tag_id": None}, "23502", "tag_id"),
    ],
)
def test_bad_link_is_refused(session, change, sqlstate, rule):
    request = new_request()
    tag = new_tag(user=request.project.client.user)
    request.tags = [tag]
    save(session, request)

    link = {"request_id": request.id, "tag_id": tag.id} | change
    with pytest.raises(IntegrityError) as caught:
        session.execute(insert(request_tags).values(**link))

    details = caught.value.orig.diag
    assert (details.sqlstate, details.constraint_name or details.column_name) == (sqlstate, rule)


def test_embedding_without_a_note_or_request_is_refused(session):
    details = error_when_saving(session, new_embedding(note=None))

    assert details.constraint_name == "ck_embeddings_exactly_one_record"


def test_embedding_with_a_note_and_a_request_is_refused(session):
    project = new_project()
    both = {"note": new_note(project=project), "request": new_request(project=project)}

    details = error_when_saving(session, new_embedding(**both))

    assert details.constraint_name == "ck_embeddings_exactly_one_record"


@pytest.mark.parametrize(("new_record", "parent"), [(new_note, "note"), (new_request, "request")])
def test_second_embedding_of_a_record_is_refused(session, new_record, parent):
    record = new_record()
    save(session, new_embedding(**{parent: record}))

    details = error_when_saving(session, new_embedding(**{parent: record}))

    assert details.constraint_name == f"uq_embeddings_{parent}_id"


def test_vector_is_the_same_within_the_precision_of_real(session):
    vector = [math.sin(number) for number in range(768)]

    saved = save(session, new_embedding(vector=vector)).vector

    # REAL keeps about 7 digits, and array("f") rounds to the same precision.
    assert array("f", saved) == array("f", vector)


@pytest.mark.parametrize(
    "new_record",
    [new_user, new_client, new_project, new_request, new_note, new_tag, new_embedding],
)
def test_timestamps_are_filled_in(session, new_record):
    record = new_record()
    session.add(record)
    session.flush()
    session.refresh(record)

    now = session.scalar(select(func.now()))
    assert record.created_at == now
    assert record.updated_at == now


@pytest.mark.parametrize(
    ("new_record", "column"),
    [
        (new_user, "name"),
        (new_client, "name"),
        (new_project, "name"),
        (new_request, "title"),
        (new_note, "content"),
        (new_tag, "name"),
        (new_embedding, "fingerprint"),
    ],
)
def test_updated_at_changes_on_an_update(session, new_record, column):
    # now() is the same during the whole transaction, so a record created normally
    # would have the same updated_at before and after. Start from an old date instead.
    record = new_record(created_at=LONG_AGO, updated_at=LONG_AGO)
    session.add(record)
    session.flush()
    session.refresh(record)
    assert (record.created_at, record.updated_at) == (LONG_AGO, LONG_AGO)

    setattr(record, column, "New text")
    session.flush()
    session.refresh(record)

    assert record.updated_at == session.scalar(select(func.now()))
    assert record.created_at == LONG_AGO
