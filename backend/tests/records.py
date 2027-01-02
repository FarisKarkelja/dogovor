"""Valid example records. A test changes only the values that it is about."""

from app.models import Client, Embedding, Note, Project, Request, Tag, User


def new_user(**values) -> User:
    defaults = {
        "name": "Demo Freelancer",
        "email": "freelancer@example.com",
        "password_hash": "not-a-real-hash",
    }
    return User(**defaults | values)


def new_client(**values) -> Client:
    defaults = {"name": "Demo Bistro"}
    if not values.keys() & {"user", "user_id"}:
        defaults["user"] = new_user()
    return Client(**defaults | values)


def new_client_with_records(user: User, tag: Tag) -> Client:
    """A client with a project, which has a note and a request with this tag."""
    client = new_client(user=user)
    project = new_project(client=client)
    new_note(project=project)
    new_request(project=project, tags=[tag])
    return client


def new_project(**values) -> Project:
    defaults = {"name": "Demo website"}
    if not values.keys() & {"client", "client_id"}:
        defaults["client"] = new_client()
    return Project(**defaults | values)


def new_request(**values) -> Request:
    defaults = {"title": "Change the menu", "description": "Add the summer dishes."}
    if not values.keys() & {"project", "project_id"}:
        defaults["project"] = new_project()
    return Request(**defaults | values)


def new_note(**values) -> Note:
    defaults = {"content": "The menu changes twice a year."}
    if not values.keys() & {"project", "project_id"}:
        defaults["project"] = new_project()
    return Note(**defaults | values)


def new_tag(**values) -> Tag:
    defaults = {"name": "Bug"}
    if not values.keys() & {"user", "user_id"}:
        defaults["user"] = new_user()
    return Tag(**defaults | values)


def new_embedding(**values) -> Embedding:
    defaults = {"fingerprint": "0" * 64, "vector": [0.5, -0.25]}
    if not values.keys() & {"note", "note_id", "request", "request_id"}:
        defaults["note"] = new_note()
    return Embedding(**defaults | values)
