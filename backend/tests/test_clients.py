"""Tests for the client routes. Calls to another freelancer's client are in test_ownership.py."""

import json
from datetime import datetime

import pytest
from sqlalchemy import select

from app.models import Client
from helpers import (
    BAD_IDS,
    all_rows,
    bad_texts,
    call_during_delete,
    delete_after_commit,
    log_in_as,
    save_for_real,
)
from records import new_client, new_client_with_records, new_tag
from test_register import email_with_length

URL = "/api/clients"
FULL = {
    "name": "Demo Bistro",
    "company": "Demo Food Ltd",
    "email": "bistro@example.com",
    "phone": "+387 00 111 222",
}
NOT_FOUND = {"detail": "Client not found."}

BAD_VALUES = {
    "name": bad_texts(200) | {"null": None},
    "company": bad_texts(200),
    "email": bad_texts(254)
    | {
        "no address": "bistro",
        "NUL": "a\x00b@example.com",
        "unpaired surrogate": "a\ud800b@example.com",
        "too long": email_with_length(255),
    },
    "phone": bad_texts(50),
}


def create(me, **values):
    return me.post(URL, json={"name": "Demo Bistro"} | values).json()


@pytest.fixture(params=["POST", "PATCH"])
def send(request, me):
    """Sends a body to create a client, and in a second test to change one."""
    url = URL if request.param == "POST" else f"{URL}/{create(me)['id']}"

    def send(body):
        # json.dumps can write an unpaired surrogate, and the test client cannot.
        content = body if isinstance(body, bytes) else json.dumps(body)
        headers = {"Content-Type": "application/json"}
        return me.request(request.param, url, content=content, headers=headers)

    return send


def test_create_saves_the_client_and_returns_exactly_its_fields(me, session, freelancer):
    response = me.post(URL, json=FULL)

    assert response.status_code == 201
    client = session.scalars(select(Client)).one()
    assert client.user_id == freelancer.id
    assert {field: getattr(client, field) for field in FULL} == FULL
    body = response.json()
    body["created_at"] = datetime.fromisoformat(body["created_at"])
    assert body == FULL | {"id": client.id, "created_at": client.created_at}


def test_only_the_name_is_required(me):
    created = create(me)
    assert (created["company"], created["email"], created["phone"]) == (None, None, None)

    response = me.post(URL, json={"company": "Demo Food Ltd"})

    assert response.status_code == 422
    assert [error["loc"] for error in response.json()["detail"]] == [["body", "name"]]


def test_read_and_list_return_the_same_fields(me):
    assert me.get(URL).json() == []
    created = create(me, **FULL)

    one, all_clients = me.get(f"{URL}/{created['id']}"), me.get(URL)

    assert (one.status_code, one.json()) == (200, created)
    assert (all_clients.status_code, all_clients.json()) == (200, [created])


def test_list_is_sorted_by_name_without_looking_at_capital_letters_and_then_by_id(me):
    # A few equal names are in the right order by chance, so this needs many.
    created = [create(me, name=name) for name in ["zebra", "apple", "Banana", "Apple"] * 5]

    clients = me.get(URL).json()

    assert clients == sorted(created, key=lambda client: (client["name"].lower(), client["id"]))


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("name", "New name"),
        ("company", "New Ltd"),
        ("email", "new@example.com"),
        ("phone", "+387 00 333 444"),
        ("company", None),
        ("email", None),
        ("phone", None),
    ],
)
def test_patch_changes_only_the_sent_field(me, field, value):
    created = create(me, **FULL)
    url = f"{URL}/{created['id']}"

    response = me.patch(url, json={field: value})

    assert response.status_code == 200
    assert response.json() == created | {field: value}
    assert me.get(url).json() == created | {field: value}


def test_empty_patch_changes_nothing(me, session):
    created = create(me, **FULL)
    before = all_rows(session)

    response = me.patch(f"{URL}/{created['id']}", json={})

    assert (response.status_code, response.json()) == (200, created)
    assert all_rows(session) == before


def test_text_is_trimmed_and_the_email_is_saved_in_lowercase(send, session):
    typed = {field: f" \n{value}\t " for field, value in FULL.items()}
    response = send(typed | {"email": " Bistro@Example.COM "})

    assert response.is_success
    assert response.json().items() >= FULL.items()
    client = session.scalars(select(Client)).one()
    assert {field: getattr(client, field) for field in FULL} == FULL


# "ž" is two bytes, so this also proves that characters are counted and not bytes.
@pytest.mark.parametrize(
    ("field", "value"),
    [
        pytest.param("name", "ž" * 200, id="name"),
        pytest.param("company", "ž" * 200, id="company"),
        pytest.param("email", email_with_length(254), id="email"),
        pytest.param("phone", "ž" * 50, id="phone"),
    ],
)
def test_longest_value_is_accepted(send, field, value):
    response = send({"name": "Demo Bistro"} | {field: value})

    assert response.is_success
    assert response.json()[field] == value


@pytest.mark.parametrize(
    ("field", "case"), [(field, case) for field, cases in BAD_VALUES.items() for case in cases]
)
def test_bad_value_is_refused(send, session, field, case):
    before = all_rows(session)

    response = send({"name": "Changed"} | {field: BAD_VALUES[field][case]})

    assert response.status_code == 422
    assert [error["loc"] for error in response.json()["detail"]] == [["body", field]]
    assert all_rows(session) == before


@pytest.mark.parametrize("field", ["invented_field", "user_id"])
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


@pytest.mark.parametrize("method", ["GET", "PATCH", "DELETE"])
@pytest.mark.parametrize("case", BAD_IDS)
def test_bad_id_is_refused(me, method, case):
    response = me.request(method, f"{URL}/{BAD_IDS[case]}", json={})

    assert response.status_code == 422
    assert [error["loc"] for error in response.json()["detail"]] == [["path", "client_id"]]


def test_delete_removes_everything_under_the_client_and_nothing_else(
    me, session, freelancer, other_freelancer
):
    tag, other_tag = new_tag(user=freelancer), new_tag(user=other_freelancer)
    session.add_all([tag, other_tag])
    session.add(new_client_with_records(freelancer, tag))
    session.add(new_client_with_records(other_freelancer, other_tag))
    session.commit()
    before = all_rows(session)
    client = new_client_with_records(freelancer, tag)
    session.add(client)
    session.commit()
    url = f"{URL}/{client.id}"
    added = {table for table, rows in all_rows(session).items() if len(rows) > len(before[table])}
    assert added == {"clients", "projects", "requests", "notes", "request_tags"}

    response = me.delete(url)

    assert (response.status_code, response.content) == (204, b"")
    assert all_rows(session) == before
    again = me.delete(url)
    assert (again.status_code, again.json()) == (404, NOT_FOUND)


@pytest.mark.parametrize("method", ["PATCH", "DELETE"])
def test_client_that_is_deleted_while_a_call_waits_gives_404(real_commits, method):
    client = save_for_real(new_client())
    me = log_in_as(client.user)

    response = call_during_delete(
        lambda: me.request(method, f"{URL}/{client.id}", json={"name": "Changed"}), client
    )

    assert (response.status_code, response.json()) == (404, NOT_FOUND)


@pytest.mark.parametrize(("method", "code"), [("POST", 201), ("PATCH", 200)])
def test_client_that_is_deleted_right_after_it_was_saved_is_still_returned(
    real_commits, method, code
):
    client = save_for_real(new_client())
    me = log_in_as(client.user)
    url = URL if method == "POST" else f"{URL}/{client.id}"

    with delete_after_commit(Client) as deleted:
        response = me.request(method, url, json=FULL)

    assert deleted == [2 if method == "POST" else 1]  # so the client was saved, and is gone
    assert response.status_code == code
    assert response.json().keys() == {*FULL, "id", "created_at"}
    assert response.json().items() >= FULL.items()
