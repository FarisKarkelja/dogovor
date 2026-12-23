from datetime import UTC, datetime

import pytest
from sqlalchemy import func, null, select
from sqlalchemy.exc import IntegrityError, ProgrammingError

from records import new_client, new_project, new_user

LONG_AGO = datetime(2020, 1, 1, tzinfo=UTC)


def error_when_saving(session, record, error=IntegrityError):
    """Save a bad record and return PostgreSQL's details, so tests can check which rule refused it."""
    session.add(record)
    with pytest.raises(error) as caught:
        session.flush()
    return caught.value.orig.diag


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


@pytest.mark.parametrize("new_record", [new_user, new_client, new_project])
def test_id_cannot_be_chosen(session, new_record):
    details = error_when_saving(session, new_record(id=1), error=ProgrammingError)

    assert details.sqlstate == "428C9"  # the id is always generated


@pytest.mark.parametrize(
    ("new_record", "column", "constraint"),
    [
        (new_client, "user_id", "fk_clients_user_id_users"),
        (new_project, "client_id", "fk_projects_client_id_clients"),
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


@pytest.mark.parametrize("new_record", [new_user, new_client, new_project])
def test_timestamps_are_filled_in(session, new_record):
    record = new_record()
    session.add(record)
    session.flush()
    session.refresh(record)

    now = session.scalar(select(func.now()))
    assert record.created_at == now
    assert record.updated_at == now


@pytest.mark.parametrize("new_record", [new_user, new_client, new_project])
def test_updated_at_changes_on_an_update(session, new_record):
    # now() is the same during the whole transaction, so a record created normally
    # would have the same updated_at before and after. Start from an old date instead.
    record = new_record(created_at=LONG_AGO, updated_at=LONG_AGO)
    session.add(record)
    session.flush()
    session.refresh(record)
    assert (record.created_at, record.updated_at) == (LONG_AGO, LONG_AGO)

    record.name = "New name"
    session.flush()
    session.refresh(record)

    assert record.updated_at == session.scalar(select(func.now()))
    assert record.created_at == LONG_AGO
