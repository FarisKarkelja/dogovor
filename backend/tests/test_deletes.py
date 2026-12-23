import pytest
from sqlalchemy import delete, select

from app.models import Client, Project, User
from records import new_client, new_project, new_user


@pytest.fixture
def records(session):
    """Two freelancers. The first has two clients, and the first client has two projects."""
    first = new_user(email="first@example.com")
    second = new_user(email="second@example.com")
    client_a = new_client(user=first, name="Client A")
    client_b = new_client(user=first, name="Client B")
    other_client = new_client(user=second, name="Other client")
    session.add_all(
        [
            new_project(client=client_a, name="A1"),
            new_project(client=client_a, name="A2"),
            new_project(client=client_b, name="B1"),
            new_project(client=other_client, name="Other project"),
        ]
    )
    session.flush()


def names_left(session):
    return {
        "users": set(session.scalars(select(User.email))),
        "clients": set(session.scalars(select(Client.name))),
        "projects": set(session.scalars(select(Project.name))),
    }


# These tests send a plain DELETE, so only the database can remove the records below it.


def test_deleting_a_user_deletes_everything_they_own(session, records):
    session.execute(delete(User).where(User.email == "first@example.com"))

    assert names_left(session) == {
        "users": {"second@example.com"},
        "clients": {"Other client"},
        "projects": {"Other project"},
    }


def test_deleting_a_client_deletes_its_projects(session, records):
    session.execute(delete(Client).where(Client.name == "Client A"))

    assert names_left(session) == {
        "users": {"first@example.com", "second@example.com"},
        "clients": {"Client B", "Other client"},
        "projects": {"B1", "Other project"},
    }


def test_deleting_a_project_deletes_only_that_project(session, records):
    session.execute(delete(Project).where(Project.name == "A1"))

    assert names_left(session) == {
        "users": {"first@example.com", "second@example.com"},
        "clients": {"Client A", "Client B", "Other client"},
        "projects": {"A2", "B1", "Other project"},
    }


def test_deleting_through_the_models_works_too(session, records):
    session.expunge_all()  # forget the children, as when the app loads only the client
    session.delete(session.scalars(select(Client).where(Client.name == "Client A")).one())
    session.flush()

    assert names_left(session) == {
        "users": {"first@example.com", "second@example.com"},
        "clients": {"Client B", "Other client"},
        "projects": {"B1", "Other project"},
    }
