"""Tests for the note routes. Calls to another freelancer's note are in test_ownership.py."""

import json
from datetime import datetime

import pytest
from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from app.database import engine
from app.models import Client, Note, Project
from helpers import (
    BAD_IDS,
    all_rows,
    bad_texts,
    call_during_delete,
    delete_after_commit,
    log_in_as,
    save_for_real,
)
from records import new_client, new_client_with_records, new_note, new_project, new_tag

URL = "/api/notes"
NEW = {"content": "The menu changes twice a year."}
FULL = {
    "content": "The menu changes twice a year.\n\nThe opening hours never change.",
    "agreed_on": "2025-11-03",  # never today, so a date that is set again is noticed
}
NOT_FOUND = {"detail": "Note not found."}

BAD_VALUES = {
    "content": bad_texts(5000) | {"null": None},
    "agreed_on": bad_texts(10)
    | {"not a date": "yesterday", "missing day": "2026-02-30", "null": None},
}


def notes_of(project):
    """The address for the notes of this project."""
    return f"/api/projects/{project.id}/notes"


def create(me, project, **values):
    return me.post(notes_of(project), json=NEW | values).json()


@pytest.fixture
def website(session, freelancer):
    """A project of the freelancer."""
    website = new_project(client=new_client(user=freelancer))
    session.add(website)
    session.commit()
    return website


@pytest.fixture(params=["POST", "PATCH"])
def send(request, me, website):
    """Sends a body to create a note, and in a second test to change one."""
    url = notes_of(website) if request.param == "POST" else f"{URL}/{create(me, website)['id']}"

    def send(body):
        # json.dumps can write an unpaired surrogate, and the test client cannot.
        content = body if isinstance(body, bytes) else json.dumps(body)
        headers = {"Content-Type": "application/json"}
        return me.request(request.param, url, content=content, headers=headers)

    return send


def test_create_saves_the_note_and_returns_exactly_its_fields(me, session, website):
    response = me.post(notes_of(website), json=FULL)

    assert response.status_code == 201
    note = session.scalars(select(Note)).one()
    assert note.project_id == website.id
    assert {field: str(getattr(note, field)) for field in FULL} == FULL
    body = response.json()
    body["created_at"] = datetime.fromisoformat(body["created_at"])
    ids = {"id": note.id, "project_id": website.id}
    assert body == FULL | ids | {"created_at": note.created_at}


def test_only_the_content_is_required(me, session, website):
    response = me.post(notes_of(website), json=NEW)
    assert response.status_code == 201
    assert response.json()["agreed_on"] == str(session.scalar(select(func.current_date())))

    response = me.post(notes_of(website), json={"agreed_on": "2025-11-03"})

    assert response.status_code == 422
    assert [error["loc"] for error in response.json()["detail"]] == [["body", "content"]]


# These two time zones never have the same date, so one of them has another date than Python.
@pytest.mark.parametrize("zone", ["Etc/GMT-14", "Etc/GMT+12"])
def test_missing_date_is_the_date_of_the_database(me, session, website, zone):
    session.execute(text(f"SET LOCAL TIME ZONE '{zone}'"))
    today = session.scalar(select(func.current_date()))

    created = create(me, website)

    assert created["agreed_on"] == str(today)
    assert session.scalars(select(Note.agreed_on)).one() == today


@pytest.mark.parametrize("agreed_on", ["2016-02-29", "2126-03-01"], ids=["earlier", "future"])
def test_earlier_and_future_date_are_accepted(send, session, agreed_on):
    response = send(NEW | {"agreed_on": agreed_on})

    assert response.is_success
    assert response.json()["agreed_on"] == agreed_on
    assert str(session.scalars(select(Note.agreed_on)).one()) == agreed_on


def test_read_and_list_return_the_same_fields(me, website):
    assert me.get(notes_of(website)).json() == []
    created = create(me, website, **FULL)

    one, all_notes = me.get(f"{URL}/{created['id']}"), me.get(notes_of(website))

    assert (one.status_code, one.json()) == (200, created)
    assert (all_notes.status_code, all_notes.json()) == (200, [created])


def test_list_shows_only_the_notes_of_that_project(me, session, website):
    shop = new_project(client=website.client, name="Demo shop")
    session.add(shop)
    session.commit()
    website_note, shop_note = create(me, website), create(me, shop)

    assert me.get(notes_of(website)).json() == [website_note]
    assert me.get(notes_of(shop)).json() == [shop_note]


def test_list_shows_the_newest_date_first_and_then_the_newest_note(me, website):
    # A few equal dates are in the right order by chance, so this needs many.
    dates = ["2025-11-03", "2126-03-01", "2026-01-15"] * 5
    created = [create(me, website, agreed_on=agreed_on) for agreed_on in dates]

    notes = me.get(notes_of(website)).json()

    newest_first = sorted(created, key=lambda note: (note["agreed_on"], note["id"]), reverse=True)
    assert notes == newest_first


@pytest.mark.parametrize(
    ("field", "value"), [("content", "New content"), ("agreed_on", "2026-01-15")]
)
def test_patch_changes_only_the_sent_field(me, website, field, value):
    created = create(me, website, **FULL)
    url = f"{URL}/{created['id']}"

    response = me.patch(url, json={field: value})

    assert response.status_code == 200
    assert response.json() == created | {field: value}
    assert me.get(url).json() == created | {field: value}


def test_empty_patch_changes_nothing(me, session, website):
    created = create(me, website, **FULL)
    before = all_rows(session)

    response = me.patch(f"{URL}/{created['id']}", json={})

    assert (response.status_code, response.json()) == (200, created)
    assert all_rows(session) == before


def test_text_is_trimmed(send, session):
    response = send({"content": f" \n{FULL['content']}\t "})

    assert response.is_success
    assert response.json()["content"] == FULL["content"]
    assert session.scalars(select(Note.content)).one() == FULL["content"]


# "ž" is two bytes, so this also proves that characters are counted and not bytes.
def test_longest_content_is_accepted(send):
    response = send({"content": "ž" * 5000})

    assert response.is_success
    assert response.json()["content"] == "ž" * 5000


@pytest.mark.parametrize(
    ("field", "case"), [(field, case) for field, cases in BAD_VALUES.items() for case in cases]
)
def test_bad_value_is_refused(send, session, field, case):
    before = all_rows(session)

    response = send(FULL | {field: BAD_VALUES[field][case]})

    assert response.status_code == 422
    assert [error["loc"] for error in response.json()["detail"]] == [["body", field]]
    assert all_rows(session) == before


# The project is only in the address, so a note cannot move to another project.
@pytest.mark.parametrize("field", ["invented_field", "project_id", "user_id"])
def test_unknown_field_is_refused_without_repeating_its_name(send, session, field):
    before = all_rows(session)

    response = send(FULL | {field: 1})

    assert response.status_code == 422
    assert [error["loc"] for error in response.json()["detail"]] == [["body"]]
    assert field not in response.text
    assert all_rows(session) == before


def test_body_that_is_not_utf_8_gives_400(send, session):
    before = all_rows(session)

    response = send(b'{"content": "\xff"}')

    assert response.status_code == 400
    assert response.json() == {"detail": "There was an error parsing the body"}
    assert all_rows(session) == before


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("GET", "/api/projects/{project_id}/notes"),
        ("POST", "/api/projects/{project_id}/notes"),
        ("GET", "/api/notes/{note_id}"),
        ("PATCH", "/api/notes/{note_id}"),
        ("DELETE", "/api/notes/{note_id}"),
    ],
)
@pytest.mark.parametrize("case", BAD_IDS)
def test_bad_id_is_refused(me, method, path, case):
    name = "project_id" if "project_id" in path else "note_id"

    response = me.request(method, path.format(**{name: BAD_IDS[case]}), json=NEW)

    assert response.status_code == 422
    assert [error["loc"] for error in response.json()["detail"]] == [["path", name]]


def test_delete_removes_the_note_and_nothing_else(me, session, freelancer, other_freelancer):
    tag, other_tag = new_tag(user=freelancer), new_tag(user=other_freelancer)
    client = new_client_with_records(freelancer, tag)
    session.add_all([client, new_client_with_records(other_freelancer, other_tag)])
    session.commit()
    before = all_rows(session)
    note = new_note(project=client.projects[0])
    session.add(note)
    session.commit()
    url = f"{URL}/{note.id}"
    added = {table for table, rows in all_rows(session).items() if len(rows) > len(before[table])}
    assert added == {"notes"}

    response = me.delete(url)

    assert (response.status_code, response.content) == (204, b"")
    assert all_rows(session) == before
    again = me.delete(url)
    assert (again.status_code, again.json()) == (404, NOT_FOUND)


@pytest.mark.parametrize("method", ["PATCH", "DELETE"])
def test_note_that_is_deleted_while_a_call_waits_gives_404(real_commits, method):
    note = save_for_real(new_note())
    me = log_in_as(note.project.client.user)

    response = call_during_delete(
        lambda: me.request(method, f"{URL}/{note.id}", json={"content": "Changed"}), note
    )

    assert (response.status_code, response.json()) == (404, NOT_FOUND)


def test_project_that_is_deleted_while_a_note_is_created_gives_404(real_commits):
    project = save_for_real(new_project())
    me = log_in_as(project.client.user)

    response = call_during_delete(lambda: me.post(notes_of(project), json=FULL), project)

    assert (response.status_code, response.json()) == (404, {"detail": "Project not found."})
    with Session(engine) as session:
        assert session.scalars(select(Note)).all() == []


@pytest.mark.parametrize("method", ["PATCH", "DELETE"])
def test_call_for_a_note_does_not_wait_for_its_project_or_client(real_commits, method):
    note = save_for_real(new_note())
    me = log_in_as(note.project.client.user)

    with engine.begin() as connection:
        connection.execute(select(Client).with_for_update())
        connection.execute(select(Project).with_for_update())
        response = me.request(method, f"{URL}/{note.id}", json={"content": "Changed"})

    assert response.is_success


@pytest.mark.parametrize(("method", "code"), [("POST", 201), ("PATCH", 200)])
def test_note_that_is_deleted_right_after_it_was_saved_is_still_returned(
    real_commits, method, code
):
    note = save_for_real(new_note())
    me = log_in_as(note.project.client.user)
    url = notes_of(note.project) if method == "POST" else f"{URL}/{note.id}"

    with delete_after_commit(Note) as deleted:
        response = me.request(method, url, json=FULL)

    assert deleted == [2 if method == "POST" else 1]  # so the note was saved, and is gone
    assert response.status_code == code
    assert response.json().keys() == {*FULL, "id", "project_id", "created_at"}
    assert response.json().items() >= (FULL | {"project_id": note.project_id}).items()
