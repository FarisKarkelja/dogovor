"""Valid example records. A test changes only the values that it is about."""

from app.models import Client, Project, User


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


def new_project(**values) -> Project:
    defaults = {"name": "Demo website"}
    if not values.keys() & {"client", "client_id"}:
        defaults["client"] = new_client()
    return Project(**defaults | values)
