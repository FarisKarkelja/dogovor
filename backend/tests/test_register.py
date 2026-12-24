"""Tests for POST /api/auth/register.

Checks on passwords and hashes are saved in a variable before the assert,
so a failing test never prints the password or the hash.
"""

import traceback
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import event, func, select
from sqlalchemy.exc import DataError
from sqlalchemy.orm import Session

from app.database import engine
from app.main import app
from app.models import User
from app.schemas.auth import NewUser
from app.security import password_matches
from records import new_user

URL = "/api/auth/register"
PASSWORD = "an invented test password"
VALID = {"name": "Demo Freelancer", "email": "freelancer@example.com", "password": PASSWORD}


def register(client, **changes):
    return client.post(URL, json=VALID | changes)


def count_users(session):
    return session.scalar(select(func.count()).select_from(User))


def email_with_length(length):
    start = "x" * 64 + "@" + "a" * 60 + "." + "b" * 60 + "."
    end = ".example.com"
    return start + "c" * (length - len(start) - len(end)) + end


def test_register_saves_the_user_and_returns_only_public_details(api, session):
    response = register(api)

    assert response.status_code == 201
    user = session.scalars(select(User)).one()
    assert (user.name, user.email) == ("Demo Freelancer", "freelancer@example.com")
    is_public_user = response.json() == {"id": user.id, "name": user.name, "email": user.email}
    assert is_public_user


def test_password_is_saved_only_as_an_argon2id_hash(api, session):
    register(api)

    password_hash = session.scalar(select(User.password_hash))
    is_argon2id = password_hash.startswith("$argon2id$")
    assert is_argon2id
    right_password_matches = password_matches(PASSWORD, password_hash)
    wrong_password_matches = password_matches(PASSWORD.upper(), password_hash)
    assert right_password_matches
    assert not wrong_password_matches


def test_name_and_email_are_cleaned_but_the_password_is_not(api, session):
    typed_password = f"  {PASSWORD} "
    response = register(
        api, name="  Demo Freelancer ", email=" Freelancer@Example.COM ", password=typed_password
    )

    assert response.status_code == 201
    user = session.scalars(select(User)).one()
    assert (user.name, user.email) == ("Demo Freelancer", "freelancer@example.com")
    typed_password_matches = password_matches(typed_password, user.password_hash)
    trimmed_password_matches = password_matches(PASSWORD, user.password_hash)
    assert typed_password_matches
    assert not trimmed_password_matches


def test_printed_request_data_does_not_show_the_password():
    shows_the_password = PASSWORD in repr(NewUser(**VALID))
    assert not shows_the_password


@pytest.mark.parametrize("email", ["freelancer@example.com", "FREELANCER@Example.com"])
def test_used_email_is_refused(api, session, email):
    register(api)

    response = register(api, name="Someone Else", email=email)

    assert response.status_code == 409
    assert response.json() == {"detail": "This email is already registered."}
    session.rollback()  # the refused user is still waiting in the shared session
    assert session.scalars(select(User.name)).all() == ["Demo Freelancer"]


def test_two_registrations_at_the_same_moment(real_commits):
    # Each request waits for the other one right before its INSERT. Neither user is saved
    # at that point, so only the unique rule in the database can refuse the second one.
    both_are_ready = Barrier(2, timeout=10)

    def wait_for_the_other(*_):
        both_are_ready.wait()

    event.listen(User, "before_insert", wait_for_the_other)
    try:
        with ThreadPoolExecutor(2) as pool:
            responses = list(pool.map(register, [TestClient(app), TestClient(app)]))
    finally:
        event.remove(User, "before_insert", wait_for_the_other)

    assert sorted(response.status_code for response in responses) == [201, 409]
    with Session(engine) as session:
        assert count_users(session) == 1


def test_other_database_error_is_not_reported_as_a_used_email(api, monkeypatch):
    # Validation refuses a blank name, so only a changed model can reach this database rule.
    monkeypatch.setattr("app.services.auth.User", lambda **values: User(**values | {"name": " "}))

    with pytest.raises(Exception) as caught:
        register(api)

    log = "".join(traceback.format_exception(caught.value))
    names_the_rule = "ck_users_name_not_blank" in log
    shows_the_hash = "$argon2" in log
    assert names_the_rule
    assert not shows_the_hash


def test_database_errors_do_not_show_the_saved_values(session):
    session.add(new_user(name="x" * 101, password_hash="invented-hash"))

    with pytest.raises(DataError) as caught:
        session.flush()

    shows_the_hash = "invented-hash" in str(caught.value)
    assert not shows_the_hash


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("name", "x"),
        ("name", " " + "x" * 100 + " "),
        ("email", email_with_length(254)),
    ],
)
def test_shortest_and_longest_values_are_accepted(api, field, value):
    assert register(api, **{field: value}).status_code == 201


@pytest.mark.parametrize("name", ["Željko Đurić", "Юлия", "李雷", "نور"])
def test_name_with_accents_or_in_another_alphabet_is_accepted(api, session, name):
    assert register(api, name=name).status_code == 201
    assert session.scalar(select(User.name)) == name


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("name", ""),
        ("name", " \n\t "),
        ("name", "\u180e"),
        ("name", "\u200b"),
        ("name", "x" * 101),
        ("name", "Demo\x00Freelancer"),
        ("name", None),
        ("email", ""),
        ("email", "freelancer"),
        ("email", "freelancer@example"),
        ("email", "two words@example.com"),
        ("email", email_with_length(255)),
        ("email", None),
    ],
)
def test_invalid_name_or_email_is_refused(api, session, field, value):
    response = register(api, **{field: value})

    assert response.status_code == 422
    assert [error["loc"] for error in response.json()["detail"]] == [["body", field]]
    assert count_users(session) == 0


# "é" is two bytes, so this also proves that characters are counted and not bytes.
@pytest.mark.parametrize(("length", "code"), [(14, 422), (15, 201), (128, 201), (129, 422)])
def test_password_length(api, session, length, code):
    assert register(api, password="é" * length).status_code == code
    assert count_users(session) == (1 if code == 201 else 0)


@pytest.mark.parametrize("field", ["name", "email", "password"])
def test_missing_field_is_refused(api, field):
    response = api.post(URL, json={name: VALID[name] for name in VALID if name != field})

    assert response.status_code == 422
    locations = [error["loc"] for error in response.json()["detail"]]
    assert locations == [["body", field]]


# Every case has the word "invented" in the part that FastAPI would repeat.
@pytest.mark.parametrize(
    "body",
    [
        pytest.param(VALID | {"password": "invented"}, id="short password"),
        pytest.param(VALID | {"password": [PASSWORD]}, id="password in a list"),
        pytest.param({"email": VALID["email"], "password": PASSWORD}, id="missing name"),
        pytest.param([PASSWORD], id="not an object"),
        pytest.param(VALID | {"email": "demo@invented≠.com"}, id="wrong email"),
        pytest.param(VALID | {"name": "invented" * 20}, id="long name"),
    ],
)
def test_invalid_data_is_not_repeated(api, body):
    response = api.post(URL, json=body)

    assert response.status_code == 422
    keys = {key for error in response.json()["detail"] for key in error}
    repeats_the_input = "invented" in response.text
    assert keys == {"type", "loc", "msg"}
    assert not repeats_the_input
