"""Tests for the project routes. Calls to another freelancer's project are in test_ownership.py."""

import json
from datetime import datetime

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import engine
from app.models import Client, Project
from helpers import (
    BAD_IDS,
    all_rows,
    bad_texts,
    call_during_delete,
    delete_after_commit,
    log_in_as,
    save_for_real,
)
from records import (
    new_client,
    new_client_with_records,
    new_note,
    new_project,
    new_request,
    new_tag,
)

URL = "/api/projects"
FULL = {
    "name": "Demo website",
    "description": "A page for the menu.\n\nA page for the opening hours.",
}
NOT_FOUND = {"detail": "Project not found."}

BAD_VALUES = {
    "name": bad_texts(200) | {"null": None},
    "description": bad_texts(5000),
}


def projects_of(client):
    """The address for the projects of this client."""
    return f"/api/clients/{client.id}/projects"


def create(me, client, **values):
    return me.post(projects_of(client), json={"name": "Demo website"} | values).json()


@pytest.fixture
def bistro(session, freelancer):
    """A client of the freelancer. The fixture "client" is the test client."""
    bistro = new_client(user=freelancer)
    session.add(bistro)
    session.commit()
    return bistro


@pytest.fixture(params=["POST", "PATCH"])
def send(request, me, bistro):
    """Sends a body to create a project, and in a second test to change one."""
    url = projects_of(bistro) if request.param == "POST" else f"{URL}/{create(me, bistro)['id']}"

    def send(body):
        # json.dumps can write an unpaired surrogate, and the test client cannot.
        content = body if isinstance(body, bytes) else json.dumps(body)
        headers = {"Content-Type": "application/json"}
        return me.request(request.param, url, content=content, headers=headers)

    return send


def test_create_saves_the_project_and_returns_exactly_its_fields(me, session, bistro):
    response = me.post(projects_of(bistro), json=FULL)

    assert response.status_code == 201
    project = session.scalars(select(Project)).one()
    assert project.client_id == bistro.id
    assert {field: getattr(project, field) for field in FULL} == FULL
    body = response.json()
    body["created_at"] = datetime.fromisoformat(body["created_at"])
    ids = {"id": project.id, "client_id": bistro.id}
    assert body == FULL | ids | {"created_at": project.created_at}


def test_only_the_name_is_required(me, bistro):
    assert create(me, bistro)["description"] is None

    response = me.post(projects_of(bistro), json={"description": "A page for the menu."})

    assert response.status_code == 422
    assert [error["loc"] for error in response.json()["detail"]] == [["body", "name"]]


def test_read_and_list_return_the_same_fields(me, bistro):
    assert me.get(projects_of(bistro)).json() == []
    created = create(me, bistro, **FULL)

    one, all_projects = me.get(f"{URL}/{created['id']}"), me.get(projects_of(bistro))

    assert (one.status_code, one.json()) == (200, created)
    assert (all_projects.status_code, all_projects.json()) == (200, [created])


def test_list_shows_only_the_projects_of_that_client(me, session, freelancer, bistro):
    bakery = new_client(user=freelancer, name="Demo Bakery")
    session.add(bakery)
    session.commit()
    bistro_project, bakery_project = create(me, bistro), create(me, bakery)

    assert me.get(projects_of(bistro)).json() == [bistro_project]
    assert me.get(projects_of(bakery)).json() == [bakery_project]


def test_list_is_sorted_by_name_without_looking_at_capital_letters_and_then_by_id(me, bistro):
    # A few equal names are in the right order by chance, so this needs many.
    created = [create(me, bistro, name=name) for name in ["zebra", "apple", "Banana", "Apple"] * 5]

    projects = me.get(projects_of(bistro)).json()

    assert projects == sorted(created, key=lambda project: (project["name"].lower(), project["id"]))


@pytest.mark.parametrize(
    ("field", "value"),
    [("name", "New name"), ("description", "New description"), ("description", None)],
)
def test_patch_changes_only_the_sent_field(me, bistro, field, value):
    created = create(me, bistro, **FULL)
    url = f"{URL}/{created['id']}"

    response = me.patch(url, json={field: value})

    assert response.status_code == 200
    assert response.json() == created | {field: value}
    assert me.get(url).json() == created | {field: value}


def test_empty_patch_changes_nothing(me, session, bistro):
    created = create(me, bistro, **FULL)
    before = all_rows(session)

    response = me.patch(f"{URL}/{created['id']}", json={})

    assert (response.status_code, response.json()) == (200, created)
    assert all_rows(session) == before


def test_text_is_trimmed(send, session):
    response = send({field: f" \n{value}\t " for field, value in FULL.items()})

    assert response.is_success
    assert response.json().items() >= FULL.items()
    project = session.scalars(select(Project)).one()
    assert {field: getattr(project, field) for field in FULL} == FULL


# "ž" is two bytes, so this also proves that characters are counted and not bytes.
@pytest.mark.parametrize(("field", "length"), [("name", 200), ("description", 5000)])
def test_longest_value_is_accepted(send, field, length):
    response = send({"name": "Demo website"} | {field: "ž" * length})

    assert response.is_success
    assert response.json()[field] == "ž" * length


@pytest.mark.parametrize(
    ("field", "case"), [(field, case) for field, cases in BAD_VALUES.items() for case in cases]
)
def test_bad_value_is_refused(send, session, field, case):
    before = all_rows(session)

    response = send({"name": "Changed"} | {field: BAD_VALUES[field][case]})

    assert response.status_code == 422
    assert [error["loc"] for error in response.json()["detail"]] == [["body", field]]
    assert all_rows(session) == before


# The client is only in the address, so a project cannot move to another client.
@pytest.mark.parametrize("field", ["invented_field", "client_id", "user_id"])
def test_unknown_field_is_refused_without_repeating_its_name(send, session, field):
    before = all_rows(session)

    response = send({"name": "Changed", field: 1})

    assert response.status_code == 422
    assert [error["loc"] for error in response.json()["detail"]] == [["body"]]
    assert field not in response.text
    assert all_rows(session) == before


def test_body_that_is_not_utf_8_gives_400(send, session):
    before = all_rows(session)

    response = send(b'{"name": "\xff"}')

    assert response.status_code == 400
    assert response.json() == {"detail": "There was an error parsing the body"}
    assert all_rows(session) == before


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("GET", "/api/clients/{client_id}/projects"),
        ("POST", "/api/clients/{client_id}/projects"),
        ("GET", "/api/projects/{project_id}"),
        ("PATCH", "/api/projects/{project_id}"),
        ("DELETE", "/api/projects/{project_id}"),
    ],
)
@pytest.mark.parametrize("case", BAD_IDS)
def test_bad_id_is_refused(me, method, path, case):
    name = "client_id" if "client_id" in path else "project_id"

    response = me.request(method, path.format(**{name: BAD_IDS[case]}), json={"name": "Changed"})

    assert response.status_code == 422
    assert [error["loc"] for error in response.json()["detail"]] == [["path", name]]


def test_delete_removes_everything_under_the_project_and_nothing_else(
    me, session, freelancer, other_freelancer
):
    tag, other_tag = new_tag(user=freelancer), new_tag(user=other_freelancer)
    client = new_client_with_records(freelancer, tag)
    session.add_all([tag, other_tag])
    session.add_all([client, new_client_with_records(other_freelancer, other_tag)])
    session.commit()
    before = all_rows(session)
    project = new_project(client=client)
    session.add_all([new_note(project=project), new_request(project=project, tags=[tag])])
    session.commit()
    url = f"{URL}/{project.id}"
    added = {table for table, rows in all_rows(session).items() if len(rows) > len(before[table])}
    assert added == {"projects", "requests", "notes", "request_tags"}

    response = me.delete(url)

    assert (response.status_code, response.content) == (204, b"")
    assert all_rows(session) == before
    again = me.delete(url)
    assert (again.status_code, again.json()) == (404, NOT_FOUND)


@pytest.mark.parametrize("method", ["PATCH", "DELETE"])
def test_project_that_is_deleted_while_a_call_waits_gives_404(real_commits, method):
    project = save_for_real(new_project())
    me = log_in_as(project.client.user)

    response = call_during_delete(
        lambda: me.request(method, f"{URL}/{project.id}", json={"name": "Changed"}), project
    )

    assert (response.status_code, response.json()) == (404, NOT_FOUND)


def test_client_that_is_deleted_while_a_project_is_created_gives_404(real_commits):
    client = save_for_real(new_client())
    me = log_in_as(client.user)

    response = call_during_delete(lambda: me.post(projects_of(client), json=FULL), client)

    assert (response.status_code, response.json()) == (404, {"detail": "Client not found."})
    with Session(engine) as session:
        assert session.scalars(select(Project)).all() == []


@pytest.mark.parametrize("method", ["PATCH", "DELETE"])
def test_call_for_a_project_does_not_wait_for_its_client(real_commits, method):
    project = save_for_real(new_project())
    me = log_in_as(project.client.user)

    with engine.begin() as connection:
        connection.execute(select(Client).with_for_update())
        response = me.request(method, f"{URL}/{project.id}", json={"name": "Changed"})

    assert response.is_success


@pytest.mark.parametrize(("method", "code"), [("POST", 201), ("PATCH", 200)])
def test_project_that_is_deleted_right_after_it_was_saved_is_still_returned(
    real_commits, method, code
):
    project = save_for_real(new_project())
    me = log_in_as(project.client.user)
    url = projects_of(project.client) if method == "POST" else f"{URL}/{project.id}"

    with delete_after_commit(Project) as deleted:
        response = me.request(method, url, json=FULL)

    assert deleted == [2 if method == "POST" else 1]  # so the project was saved, and is gone
    assert response.status_code == code
    assert response.json().keys() == {*FULL, "id", "client_id", "created_at"}
    assert response.json().items() >= (FULL | {"client_id": project.client_id}).items()
