"""Tests that no route shows or changes another freelancer's records.

Every protected route in the OpenAPI schema needs an entry in ROUTES. Its address
decides which tests it gets, so a new route is tested as soon as it has an entry.
"""

import pytest

from app.main import app
from helpers import all_rows, log_in_as
from records import new_client_with_records, new_tag
from test_login import PUBLIC_ROUTES

# Each protected route, with a body that is valid for the owner.
ROUTES = {
    ("GET", "/api/auth/me"): None,  # has no records, and test_login.py checks whose data it shows
    ("GET", "/api/clients"): None,
    ("POST", "/api/clients"): {"name": "New client"},
    ("GET", "/api/clients/{client_id}"): None,
    ("PATCH", "/api/clients/{client_id}"): {"name": "Changed"},
    ("DELETE", "/api/clients/{client_id}"): None,
    ("GET", "/api/clients/{client_id}/projects"): None,
    ("POST", "/api/clients/{client_id}/projects"): {"name": "New project"},
    ("GET", "/api/projects/{project_id}"): None,
    ("PATCH", "/api/projects/{project_id}"): {"name": "Changed"},
    ("DELETE", "/api/projects/{project_id}"): None,
    ("GET", "/api/projects/{project_id}/requests"): None,
    ("POST", "/api/projects/{project_id}/requests"): {"title": "New", "description": "New text"},
    ("GET", "/api/requests"): None,  # with filters in test_requests.py
    ("GET", "/api/requests/{request_id}"): None,
    ("PATCH", "/api/requests/{request_id}"): {"title": "Changed", "tag_ids": []},
    ("DELETE", "/api/requests/{request_id}"): None,
    ("GET", "/api/projects/{project_id}/notes"): None,
    ("POST", "/api/projects/{project_id}/notes"): {"content": "New note"},
    ("GET", "/api/notes/{note_id}"): None,
    ("PATCH", "/api/notes/{note_id}"): {"content": "Changed"},
    ("DELETE", "/api/notes/{note_id}"): None,
    ("GET", "/api/tags"): None,
    ("POST", "/api/tags"): {"name": "New tag"},
    ("GET", "/api/tags/{tag_id}"): None,
    ("PATCH", "/api/tags/{tag_id}"): {"name": "Changed"},
    ("DELETE", "/api/tags/{tag_id}"): None,
    ("POST", "/api/ask"): {"question": "What about the menu?"},  # its tests are in test_ask.py
}
WITH_ID = [(method, path) for method, path in ROUTES if "{" in path]
LISTS = [path for method, path in ROUTES if method == "GET" and path.endswith("s")]
# The Ask page creates no record.
CREATES = [path for method, path in ROUTES if method == "POST" and path != "/api/ask"]


def save_records(session, user):
    """Save one record of every type for this user, and return the ids for the addresses."""
    tag = new_tag(user=user)
    client = new_client_with_records(user, tag)
    session.add_all([tag, client])
    session.commit()
    project = client.projects[0]
    return {
        "client_id": client.id,
        "project_id": project.id,
        "request_id": project.requests[0].id,
        "note_id": project.notes[0].id,
        "tag_id": tag.id,
    }


def test_every_protected_route_has_an_entry():
    routes = {
        (method.upper(), path)
        for path, methods in app.openapi()["paths"].items()
        for method in methods
    }

    assert routes - PUBLIC_ROUTES == set(ROUTES)


@pytest.mark.parametrize(("method", "path"), WITH_ID)
def test_another_freelancers_record_looks_like_a_missing_one(
    me, session, freelancer, other_freelancer, method, path
):
    save_records(session, freelancer)
    ids = save_records(session, other_freelancer)
    missing_ids = dict.fromkeys(ids, 2147483647)
    body = ROUTES[method, path]
    before = all_rows(session)

    others = me.request(method, path.format(**ids), json=body)
    missing = me.request(method, path.format(**missing_ids), json=body)

    assert others.status_code == 404
    assert whole_answer(others) == whole_answer(missing)
    assert all_rows(session) == before
    # The same call works for the owner, so only the owner made the difference.
    assert log_in_as(other_freelancer).request(method, path.format(**ids), json=body).is_success


def whole_answer(response):
    return response.status_code, response.headers, response.content


@pytest.mark.parametrize("path", LISTS)
def test_list_shows_only_own_records(me, session, freelancer, other_freelancer, path):
    ids = save_records(session, freelancer)
    save_records(session, other_freelancer)

    response = me.get(path.format(**ids))

    record = path.rpartition("/")[2].removesuffix("s")  # for example "client"
    assert [item["id"] for item in response.json()] == [ids[f"{record}_id"]]


@pytest.mark.parametrize("path", CREATES)
def test_new_record_belongs_to_the_logged_in_freelancer(
    me, session, freelancer, other_freelancer, path
):
    own_path = path.format(**save_records(session, freelancer))
    others_path = path.format(**save_records(session, other_freelancer))
    body = ROUTES["POST", path]
    table = path.rpartition("/")[2]
    before = owners(session, table)

    own_id = me.post(own_path, json=body).json()["id"]
    others_id = log_in_as(other_freelancer).post(others_path, json=body).json()["id"]

    new = {own_id: freelancer.id, others_id: other_freelancer.id}
    assert not before.keys() & new.keys()
    assert owners(session, table) == before | new


def owners(session, table):
    """The user id for each record in the table, found through its project and client."""
    rows = all_rows(session)
    if table in ("clients", "tags"):
        return {row.id: row.user_id for row in rows[table]}
    client_owners = {client.id: client.user_id for client in rows["clients"]}
    project_owners = {row.id: client_owners[row.client_id] for row in rows["projects"]}
    if table == "projects":
        return project_owners
    return {row.id: project_owners[row.project_id] for row in rows[table]}
