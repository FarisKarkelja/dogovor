import pytest
from sqlalchemy import delete, select

from app.models import Client, Note, Project, Request, Tag, User, request_tags
from records import new_client, new_note, new_project, new_request, new_tag, new_user

EVERYTHING = {
    "users": {"first@example.com", "second@example.com"},
    "clients": {"Client A", "Client B", "Other client"},
    "projects": {"A1", "A2", "B1", "Other project"},
    "requests": {"A1 request", "A1 second request", "A2 request", "B1 request", "Other request"},
    "notes": {"A1 note", "A1 second note", "A2 note", "B1 note", "Other note"},
    "tags": {"Bug", "Design", "Other tag"},
    "links": {
        ("A1 request", "Bug"),
        ("A1 request", "Design"),
        ("A1 second request", "Bug"),
        ("A2 request", "Design"),
        ("B1 request", "Bug"),
        ("Other request", "Other tag"),
    },
}


@pytest.fixture
def records(session):
    """Two freelancers. The first has two clients, and the first client has two projects."""
    first = new_user(email="first@example.com")
    second = new_user(email="second@example.com")
    client_a = new_client(user=first, name="Client A")
    client_b = new_client(user=first, name="Client B")
    other_client = new_client(user=second, name="Other client")
    a1 = new_project(client=client_a, name="A1")
    a2 = new_project(client=client_a, name="A2")
    b1 = new_project(client=client_b, name="B1")
    other_project = new_project(client=other_client, name="Other project")
    bug = new_tag(user=first, name="Bug")
    design = new_tag(user=first, name="Design")
    other_tag = new_tag(user=second, name="Other tag")
    session.add_all(
        [
            new_request(project=a1, title="A1 request", tags=[bug, design]),
            new_request(project=a1, title="A1 second request", tags=[bug]),
            new_request(project=a2, title="A2 request", tags=[design]),
            new_request(project=b1, title="B1 request", tags=[bug]),
            new_request(project=other_project, title="Other request", tags=[other_tag]),
            new_note(project=a1, content="A1 note"),
            new_note(project=a1, content="A1 second note"),
            new_note(project=a2, content="A2 note"),
            new_note(project=b1, content="B1 note"),
            new_note(project=other_project, content="Other note"),
        ]
    )
    session.flush()
    assert names_left(session) == EVERYTHING


def names_left(session):
    links = (
        select(Request.title, Tag.name)
        .select_from(request_tags)
        .outerjoin(Request, Request.id == request_tags.c.request_id)
        .outerjoin(Tag, Tag.id == request_tags.c.tag_id)
    )
    return {
        "users": set(session.scalars(select(User.email))),
        "clients": set(session.scalars(select(Client.name))),
        "projects": set(session.scalars(select(Project.name))),
        "requests": set(session.scalars(select(Request.title))),
        "notes": set(session.scalars(select(Note.content))),
        "tags": set(session.scalars(select(Tag.name))),
        "links": {tuple(link) for link in session.execute(links)},
    }


# There is one test for each row of "What a delete removes" in the Phase 2 spec.
# These tests send a plain DELETE, so only the database can remove the records below it.


def test_deleting_a_user_deletes_everything_they_own(session, records):
    session.execute(delete(User).where(User.email == "first@example.com"))

    assert names_left(session) == {
        "users": {"second@example.com"},
        "clients": {"Other client"},
        "projects": {"Other project"},
        "requests": {"Other request"},
        "notes": {"Other note"},
        "tags": {"Other tag"},
        "links": {("Other request", "Other tag")},
    }


AFTER_DELETING_CLIENT_A = {
    "users": {"first@example.com", "second@example.com"},
    "clients": {"Client B", "Other client"},
    "projects": {"B1", "Other project"},
    "requests": {"B1 request", "Other request"},
    "notes": {"B1 note", "Other note"},
    "tags": {"Bug", "Design", "Other tag"},
    "links": {("B1 request", "Bug"), ("Other request", "Other tag")},
}


def test_deleting_a_client_deletes_everything_under_it(session, records):
    session.execute(delete(Client).where(Client.name == "Client A"))

    assert names_left(session) == AFTER_DELETING_CLIENT_A


def test_deleting_a_project_deletes_everything_under_it(session, records):
    session.execute(delete(Project).where(Project.name == "A1"))

    assert names_left(session) == {
        "users": {"first@example.com", "second@example.com"},
        "clients": {"Client A", "Client B", "Other client"},
        "projects": {"A2", "B1", "Other project"},
        "requests": {"A2 request", "B1 request", "Other request"},
        "notes": {"A2 note", "B1 note", "Other note"},
        "tags": {"Bug", "Design", "Other tag"},
        "links": {
            ("A2 request", "Design"),
            ("B1 request", "Bug"),
            ("Other request", "Other tag"),
        },
    }


AFTER_DELETING_A1_REQUEST = EVERYTHING | {
    "requests": {"A1 second request", "A2 request", "B1 request", "Other request"},
    "links": {
        ("A1 second request", "Bug"),
        ("A2 request", "Design"),
        ("B1 request", "Bug"),
        ("Other request", "Other tag"),
    },
}


def test_deleting_a_request_deletes_its_links_but_no_tags(session, records):
    session.execute(delete(Request).where(Request.title == "A1 request"))

    assert names_left(session) == AFTER_DELETING_A1_REQUEST


AFTER_DELETING_BUG = EVERYTHING | {
    "tags": {"Design", "Other tag"},
    "links": {
        ("A1 request", "Design"),
        ("A2 request", "Design"),
        ("Other request", "Other tag"),
    },
}


def test_deleting_a_tag_deletes_its_links_but_no_requests(session, records):
    session.execute(delete(Tag).where(Tag.name == "Bug"))

    assert names_left(session) == AFTER_DELETING_BUG


def test_deleting_a_note_deletes_nothing_else(session, records):
    session.execute(delete(Note).where(Note.content == "A1 note"))

    assert names_left(session) == EVERYTHING | {
        "notes": {"A1 second note", "A2 note", "B1 note", "Other note"}
    }


@pytest.mark.parametrize(
    ("find", "expected"),
    [
        (select(Client).where(Client.name == "Client A"), AFTER_DELETING_CLIENT_A),
        (select(Request).where(Request.title == "A1 request"), AFTER_DELETING_A1_REQUEST),
        (select(Tag).where(Tag.name == "Bug"), AFTER_DELETING_BUG),
    ],
    ids=["client", "request", "tag"],
)
def test_deleting_through_the_models_works_too(session, records, find, expected):
    session.expunge_all()  # forget the children, as when the app loads only this record
    session.delete(session.scalars(find).one())
    session.flush()

    assert names_left(session) == expected
