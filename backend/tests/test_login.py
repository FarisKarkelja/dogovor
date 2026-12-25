"""Tests for login, the shared login check and GET /api/auth/me.

Checks on passwords, hashes and tokens are saved in a variable before the assert,
so a failing test never prints them. Requests with a token are also made before the
assert, because pytest prints the arguments of a function that is called inside it.
"""

import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from types import SimpleNamespace

import jwt
import pytest
from argon2 import extract_parameters
from fastapi.testclient import TestClient
from sqlalchemy import delete
from sqlalchemy.orm import Session

from app import login_limit, security
from app.config import settings
from app.database import engine, get_session
from app.main import app
from app.models import User
from app.schemas.auth import Login
from app.security import create_token, hash_password
from records import new_user

EMAIL = "freelancer@example.com"
PASSWORD = "an invented test password"
PASSWORD_HASH = hash_password(PASSWORD)

PUBLIC_ROUTES = {
    ("GET", "/api/health"),
    ("POST", "/api/auth/register"),
    ("POST", "/api/auth/login"),
}


@pytest.fixture
def user(session):
    user = new_user(email=EMAIL, password_hash=PASSWORD_HASH)
    session.add(user)
    session.commit()
    return user


@pytest.fixture
def checked_hashes(monkeypatch):
    """The Argon2 settings of every hash that login checks."""
    hasher = security.hasher
    checked = []

    class Recorder:
        def verify(self, password_hash, password):
            checked.append(extract_parameters(password_hash))
            return hasher.verify(password_hash, password)

    monkeypatch.setattr(security, "hasher", Recorder())
    return checked


@pytest.fixture
def clock(monkeypatch):
    """A clock for the login limit that moves only when a test moves it."""
    clock = SimpleNamespace(now=1000.0)
    monkeypatch.setattr("app.login_limit.monotonic", lambda: clock.now)
    return clock


def log_in(api, email=EMAIL, password=PASSWORD):
    return api.post("/api/auth/login", json={"email": email, "password": password})


def log_in_wrong(api, times=1, email=EMAIL):
    """Try a wrong password, and return the status codes."""
    return [log_in(api, email, "a wrong test password").status_code for _ in range(times)]


def get_me(api, authorization):
    return api.get("/api/auth/me", headers={"Authorization": authorization})


@pytest.mark.parametrize("email", [EMAIL, "FREELANCER@Example.com"])
def test_login_returns_a_token_for_8_hours(api, user, email):
    response = log_in(api, email=email)

    assert response.status_code == 200
    body = response.json()
    keys, token_type = set(body), body["token_type"]
    assert keys == {"access_token", "token_type"}
    assert token_type == "bearer"

    token = jwt.decode_complete(body["access_token"], settings.jwt_secret, algorithms=["HS256"])
    algorithm, payload = token["header"]["alg"], token["payload"]
    assert algorithm == "HS256"
    assert set(payload) == {"sub", "iat", "exp"}
    assert payload["sub"] == str(user.id)
    assert payload["exp"] - payload["iat"] == 8 * 60 * 60
    assert abs(payload["iat"] - time.time()) < 60


def test_wrong_password_and_unknown_email_look_the_same(api, user, checked_hashes):
    wrong_password = log_in(api, password="a wrong test password")
    unknown_email = log_in(api, email="unknown@example.com")

    assert wrong_password.status_code == unknown_email.status_code == 401
    assert wrong_password.json() == unknown_email.json() == {"detail": "Wrong email or password."}
    assert wrong_password.headers == unknown_email.headers
    # One hash each, with the same settings, so both take the same time.
    assert checked_hashes == [extract_parameters(PASSWORD_HASH)] * 2


def test_unknown_email_is_refused_even_if_the_dummy_hash_matches(api, monkeypatch):
    monkeypatch.setattr("app.services.auth.password_matches", lambda *_: True)

    assert log_in(api, email="unknown@example.com").status_code == 401


# "é" is two bytes, so this also proves that characters are counted and not bytes.
@pytest.mark.parametrize(("length", "code"), [(0, 401), (1, 401), (14, 401), (128, 401), (129, 422)])
def test_only_a_too_long_password_is_invalid(api, user, checked_hashes, length, code):
    response = log_in(api, password="é" * length)

    assert response.status_code == code
    assert len(checked_hashes) == (1 if code == 401 else 0)
    repeats_the_input = "éé" in response.text
    assert not repeats_the_input


def test_printed_login_data_does_not_show_the_password():
    shows_the_password = PASSWORD in repr(Login(email=EMAIL, password=PASSWORD))
    assert not shows_the_password


def test_each_user_gets_only_their_own_data(api, session, user):
    other = new_user(name="Other Freelancer", email="other@example.com", password_hash=PASSWORD_HASH)
    session.add(other)
    session.commit()

    for person in [user, other]:
        token = log_in(api, email=person.email).json()["access_token"]
        response = get_me(api, f"Bearer {token}")

        assert response.status_code == 200
        is_own_data = response.json() == {
            "id": person.id,
            "name": person.name,
            "email": person.email,
        }
        assert is_own_data


def sign(payload, secret=settings.jwt_secret, algorithm="HS256"):
    return jwt.encode(payload, secret, algorithm=algorithm)


def change_signature(token):
    """Change one character in the middle, because the last one does not always count."""
    start, signature = token.rsplit(".", 1)
    middle = len(signature) // 2
    other = "A" if signature[middle] != "A" else "B"
    return f"{start}.{signature[:middle]}{other}{signature[middle + 1:]}"


def change_payload(token, payload):
    """Put another payload between the original header and signature."""
    header, _, signature = token.split(".")
    return ".".join([header, sign(payload).split(".")[1], signature])


# Each case makes the Authorization header from a valid token and its payload.
BAD_LOGINS = {
    "no header": lambda token, payload: None,
    "no token": lambda token, payload: "Bearer",
    "no scheme": lambda token, payload: token,
    "another scheme": lambda token, payload: f"Basic {token}",
    "random text": lambda token, payload: "Bearer random text",
    "changed signature": lambda token, payload: f"Bearer {change_signature(token)}",
    "changed payload": lambda token, payload: (
        f"Bearer {change_payload(token, payload | {'exp': payload['exp'] + 1})}"
    ),
    "another secret": lambda token, payload: f"Bearer {sign(payload, 'another-secret-' * 5)}",
    "another algorithm": lambda token, payload: f"Bearer {sign(payload, algorithm='HS512')}",
    "signature removed": lambda token, payload: f"Bearer {token.rsplit('.', 1)[0]}.",
    "algorithm none": lambda token, payload: f"Bearer {sign(payload, None, 'none')}",
    "expired": lambda token, payload: f"Bearer {sign(payload | {'exp': int(time.time()) - 1})}",
    "no sub": lambda token, payload: f"Bearer {sign({'exp': payload['exp']})}",
    "no exp": lambda token, payload: f"Bearer {sign({'sub': payload['sub']})}",
    "sub is not a number": lambda token, payload: f"Bearer {sign(payload | {'sub': 'x'})}",
}


@pytest.mark.parametrize("case", BAD_LOGINS)
def test_bad_token_gets_the_same_401(api, user, case):
    payload = {"sub": str(user.id), "exp": int(time.time()) + 60}
    token = sign(payload)
    unchanged = get_me(api, f"Bearer {token}")
    assert unchanged.status_code == 200  # so only the change can make it bad

    authorization = BAD_LOGINS[case](token, payload)
    response = api.get("/api/auth/me") if authorization is None else get_me(api, authorization)

    assert_not_authenticated(response)


def test_deleted_user_gets_the_same_401(api, session, user):
    authorization = f"Bearer {create_token(user.id)}"
    before = get_me(api, authorization)
    assert before.status_code == 200

    session.execute(delete(User))
    session.commit()

    assert_not_authenticated(get_me(api, authorization))


def assert_not_authenticated(response):
    assert response.status_code == 401
    is_the_same_answer = response.json() == {"detail": "Not authenticated"}
    assert is_the_same_answer
    assert response.headers["www-authenticate"] == "Bearer"


def test_every_other_route_needs_a_login(api):
    # app.routes does not list the routes of included routers, but the OpenAPI schema does.
    routes = {
        (method.upper(), path)
        for path, methods in app.openapi()["paths"].items()
        for method in methods
    }
    protected = routes - PUBLIC_ROUTES

    assert PUBLIC_ROUTES < routes
    assert ("GET", "/api/auth/me") in protected
    for method, path in protected:
        response = api.request(method, re.sub(r"{\w+}", "1", path))
        assert response.status_code == 401, f"{method} {path} is not protected"


def test_after_5_wrong_attempts_even_the_right_password_is_refused(api, user):
    assert log_in_wrong(api, times=5) == [401] * 5

    response = log_in(api, email=EMAIL.upper())  # capital letters are the same email

    assert response.status_code == 429
    is_expected = response.json() == {"detail": "Too many attempts. Try again in 15 minutes."}
    assert is_expected


def test_unknown_email_is_limited_too_and_other_emails_are_not_affected(api, user):
    assert log_in_wrong(api, times=6, email="unknown@example.com") == [401] * 5 + [429]
    assert log_in(api).status_code == 200


def test_refused_attempt_uses_no_database_and_no_hash(api, user, checked_hashes):
    log_in_wrong(api, times=5)
    app.dependency_overrides[get_session] = lambda: None  # a query would now fail

    assert log_in(api).status_code == 429
    assert len(checked_hashes) == 5


def test_block_ends_when_the_oldest_attempt_is_15_minutes_old(api, user, clock):
    start = clock.now
    for minute in range(5):
        clock.now = start + minute * 60
        assert log_in_wrong(api) == [401]

    # Refused attempts are not counted, so they do not make the block longer.
    clock.now = start + 15 * 60 - 1
    assert log_in_wrong(api, times=10) == [429] * 10

    # Only the oldest attempt is gone now, so there is room for one more.
    clock.now = start + 15 * 60
    assert log_in_wrong(api, times=2) == [401, 429]

    clock.now = start + 16 * 60
    assert log_in(api).status_code == 200


def test_successful_login_clears_the_count(api, user):
    assert log_in_wrong(api, times=4) == [401] * 4
    assert log_in(api).status_code == 200

    assert log_in_wrong(api, times=6) == [401] * 5 + [429]


def test_old_attempts_are_removed_for_all_emails(api, clock):
    for name in ["first", "second", "third"]:
        log_in_wrong(api, email=f"{name}@example.com")

    clock.now += 15 * 60
    log_in_wrong(api, email="fourth@example.com")

    assert set(login_limit.attempts) == {"fourth@example.com"}


def test_limit_does_not_follow_the_time_of_the_computer():
    assert login_limit.monotonic is time.monotonic


def test_only_5_of_many_logins_at_the_same_moment_check_a_password(real_commits, checked_hashes):
    with Session(engine) as session, session.begin():
        session.add(new_user(email=EMAIL, password_hash=PASSWORD_HASH))
    all_are_ready = Barrier(20, timeout=10)

    def wait_and_log_in(client):
        all_are_ready.wait()
        return log_in_wrong(client)[0]

    with ThreadPoolExecutor(20) as pool:
        codes = list(pool.map(wait_and_log_in, [TestClient(app) for _ in range(20)]))

    assert sorted(codes) == [401] * 5 + [429] * 15
    assert len(checked_hashes) == 5


def test_counting_is_safe_when_threads_interrupt_each_other():
    # Python now changes threads as often as it can. Without the lock, most rounds fail.
    normal_interval = sys.getswitchinterval()
    sys.setswitchinterval(1e-6)
    try:
        with ThreadPoolExecutor(20) as pool:
            for _ in range(100):
                login_limit.attempts.clear()
                assert sum(pool.map(login_limit.start_attempt, [EMAIL] * 20)) == 5
    finally:
        sys.setswitchinterval(normal_interval)
