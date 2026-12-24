"""Tests for the tag routes. Calls to another freelancer's tag are in test_ownership.py."""

import json
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from datetime import datetime
from threading import Barrier

import pytest
from sqlalchemy import event, select
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session

from app.database import engine
from app.models import Tag, User
from helpers import (
    BAD_IDS,
    all_rows,
    bad_texts,
    call_during_delete,
    delete_after_commit,
    log_in_as,
    save_for_real,
)
from records import new_client_with_records, new_tag, new_user

URL = "/api/tags"
NOT_FOUND = {"detail": "Tag not found."}
USED_NAME = {"detail": "You already have a tag with this name."}

BAD_NAMES = bad_texts(50) | {"null": None}


def create(me, name="Bug"):
    return me.post(URL, json={"name": name}).json()


@pytest.fixture(params=["POST", "PATCH"])
def send(request, me):
    """Sends a body to create a tag, and in a second test to change one."""
    url = URL if request.param == "POST" else f"{URL}/{create(me, 'Old name')['id']}"

    def send(body):
        # json.dumps can write an unpaired surrogate, and the test client cannot.
        content = body if isinstance(body, bytes) else json.dumps(body)
        headers = {"Content-Type": "application/json"}
        return me.request(request.param, url, content=content, headers=headers)

    return send


@contextmanager
def before_saving_a_tag(action):
    """Call action(mapper, connection, tag) right before each INSERT or UPDATE of a tag."""
    moments = ["before_insert", "before_update"]
    for moment in moments:
        event.listen(Tag, moment, action)
    try:
        yield
    finally:
        for moment in moments:
            event.remove(Tag, moment, action)


def test_create_saves_the_tag_and_returns_exactly_its_fields(me, session, freelancer):
    response = me.post(URL, json={"name": "Bug"})

    assert response.status_code == 201
    tag = session.scalars(select(Tag)).one()
    assert (tag.user_id, tag.name) == (freelancer.id, "Bug")
    body = response.json()
    body["created_at"] = datetime.fromisoformat(body["created_at"])
    assert body == {"id": tag.id, "name": "Bug", "created_at": tag.created_at}


def test_name_is_required(me):
    response = me.post(URL, json={})

    assert response.status_code == 422
    assert [error["loc"] for error in response.json()["detail"]] == [["body", "name"]]


def test_read_and_list_return_the_same_fields(me):
    assert me.get(URL).json() == []
    created = create(me)

    one, all_tags = me.get(f"{URL}/{created['id']}"), me.get(URL)

    assert (one.status_code, one.json()) == (200, created)
    assert (all_tags.status_code, all_tags.json()) == (200, [created])


def test_list_is_sorted_by_name_without_looking_at_capital_letters(me):
    # Many databases sort "apple" before "Banana" anyway. They only show a difference for
    # the wide "ｚ": it comes after "z", but before a capital "Z".
    created = [create(me, name) for name in ["ｚebra", "Zebra", "apple", "Banana"]]

    tags = me.get(URL).json()

    assert tags == sorted(created, key=lambda tag: tag["name"].lower())


def test_patch_changes_the_name(me):
    created = create(me)
    url = f"{URL}/{created['id']}"

    response = me.patch(url, json={"name": "Design"})

    assert response.status_code == 200
    assert response.json() == created | {"name": "Design"}
    assert me.get(url).json() == created | {"name": "Design"}


def test_empty_patch_changes_nothing(me, session):
    created = create(me)
    before = all_rows(session)

    response = me.patch(f"{URL}/{created['id']}", json={})

    assert (response.status_code, response.json()) == (200, created)
    assert all_rows(session) == before


def test_name_is_trimmed(send, session):
    response = send({"name": " \nBug\t "})

    assert response.is_success
    assert response.json()["name"] == "Bug"
    assert session.scalars(select(Tag.name)).all() == ["Bug"]


def test_longest_name_is_accepted(send):
    # "ž" is two bytes, so this also proves that characters are counted and not bytes.
    response = send({"name": "ž" * 50})

    assert response.is_success
    assert response.json()["name"] == "ž" * 50


@pytest.mark.parametrize("case", BAD_NAMES)
def test_bad_name_is_refused(send, session, case):
    before = all_rows(session)

    response = send({"name": BAD_NAMES[case]})

    assert response.status_code == 422
    assert [error["loc"] for error in response.json()["detail"]] == [["body", "name"]]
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
    assert [error["loc"] for error in response.json()["detail"]] == [["path", "tag_id"]]


@pytest.mark.parametrize("name", ["Bug", "bug", " BUG "])
def test_used_name_gives_409_and_changes_nothing(me, send, session, name):
    create(me, "Bug")
    before = all_rows(session)

    response = send({"name": name})

    assert (response.status_code, response.json()) == (409, USED_NAME)
    assert all_rows(session) == before


@pytest.mark.parametrize("name", ["Bug", "bug"])
def test_tag_can_keep_its_name_or_change_only_its_capital_letters(me, name):
    created = create(me, "bug")
    url = f"{URL}/{created['id']}"

    response = me.patch(url, json={"name": name})

    assert (response.status_code, response.json()) == (200, created | {"name": name})
    assert me.get(url).json() == created | {"name": name}


def test_two_freelancers_can_have_the_same_name(send, session, other_freelancer):
    session.add(new_tag(user=other_freelancer, name="Bug"))
    session.commit()

    response = send({"name": "Bug"})

    assert response.is_success
    assert session.scalars(select(Tag.name)).all() == ["Bug", "Bug"]


@pytest.mark.parametrize(("method", "code"), [("POST", 201), ("PATCH", 200)])
def test_two_calls_with_the_same_name_at_the_same_moment(real_commits, method, code):
    user = save_for_real(new_user())
    if method == "POST":
        urls = [URL, URL]
    else:
        tags = [save_for_real(new_tag(user_id=user.id, name=name)) for name in ["First", "Second"]]
        urls = [f"{URL}/{tag.id}" for tag in tags]
    # Each call waits for the other one right before it saves. Neither name is saved at that
    # point, so only the unique rule in the database can refuse the second one. All waits end:
    # the barrier after 10 seconds, and the wait for the other connection by lock_timeout.
    both_are_ready = Barrier(2, timeout=10)

    def call(url, name):
        return log_in_as(user).request(method, url, json={"name": name})

    with before_saving_a_tag(lambda *_: both_are_ready.wait()), ThreadPoolExecutor(2) as pool:
        responses = list(pool.map(call, urls, ["Bug", "bug"], timeout=15))

    saved, refused = sorted(responses, key=lambda response: response.status_code)
    assert saved.status_code == code
    assert (refused.status_code, refused.json()) == (409, USED_NAME)
    with Session(engine) as session:
        names = session.scalars(select(Tag.name)).all()
    assert [name for name in names if name.lower() == "bug"] == [saved.json()["name"]]
    assert len(names) == (1 if method == "POST" else 2)


# Validation refuses these names, so the test sets them after the validation.
@pytest.mark.parametrize(
    ("name", "sqlstate"),
    [pytest.param(" ", "23514", id="blank"), pytest.param("x" * 51, "22001", id="too long")],
)
def test_other_database_error_is_not_reported_as_a_used_name(send, session, name, sqlstate):
    before = all_rows(session)

    # The test client raises an error that the app does not handle. A browser gets a 500.
    with (
        before_saving_a_tag(lambda _mapper, _connection, tag: setattr(tag, "name", name)),
        pytest.raises(DBAPIError) as caught,
    ):
        send({"name": "New name"})

    assert caught.value.orig.sqlstate == sqlstate
    assert all_rows(session) == before


def test_delete_removes_the_tag_from_its_requests_and_nothing_else(
    me, session, freelancer, other_freelancer
):
    design, other_tag = new_tag(user=freelancer, name="Design"), new_tag(user=other_freelancer)
    clients = [new_client_with_records(freelancer, design) for _ in range(2)]
    session.add_all([*clients, new_client_with_records(other_freelancer, other_tag)])
    session.commit()
    before = all_rows(session)
    requests = [client.projects[0].requests[0] for client in clients]
    bug = new_tag(user=freelancer, name="Bug", requests=requests)
    session.add(bug)
    session.commit()
    url = f"{URL}/{bug.id}"
    with_bug = all_rows(session)
    added = {table: len(rows) - len(before[table]) for table, rows in with_bug.items()}
    assert {table: count for table, count in added.items() if count} == {
        "tags": 1,
        "request_tags": 2,
    }

    response = me.delete(url)

    assert (response.status_code, response.content) == (204, b"")
    assert all_rows(session) == before
    again = me.delete(url)
    assert (again.status_code, again.json()) == (404, NOT_FOUND)


@pytest.mark.parametrize("method", ["PATCH", "DELETE"])
def test_tag_that_is_deleted_while_a_call_waits_gives_404(real_commits, method):
    tag = save_for_real(new_tag())
    me = log_in_as(tag.user)

    response = call_during_delete(
        lambda: me.request(method, f"{URL}/{tag.id}", json={"name": "Changed"}), tag
    )

    assert (response.status_code, response.json()) == (404, NOT_FOUND)


@pytest.mark.parametrize("method", ["PATCH", "DELETE"])
def test_call_for_a_tag_does_not_wait_for_its_freelancer_or_another_tag(real_commits, method):
    tag = save_for_real(new_tag())
    save_for_real(new_tag(user_id=tag.user_id, name="Design"))
    me = log_in_as(tag.user)

    with engine.begin() as connection:
        connection.execute(select(User).with_for_update())
        connection.execute(select(Tag).where(Tag.id != tag.id).with_for_update())
        response = me.request(method, f"{URL}/{tag.id}", json={"name": "Changed"})

    assert response.is_success


@pytest.mark.parametrize(("method", "code"), [("POST", 201), ("PATCH", 200)])
def test_tag_that_is_deleted_right_after_it_was_saved_is_still_returned(real_commits, method, code):
    tag = save_for_real(new_tag())
    me = log_in_as(tag.user)
    url = URL if method == "POST" else f"{URL}/{tag.id}"

    with delete_after_commit(Tag) as deleted:
        response = me.request(method, url, json={"name": "Design"})

    assert deleted == [2 if method == "POST" else 1]  # so the tag was saved, and is gone
    assert response.status_code == code
    assert response.json().keys() == {"id", "name", "created_at"}
    assert response.json()["name"] == "Design"
