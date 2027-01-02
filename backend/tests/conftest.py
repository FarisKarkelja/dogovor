import os
from pathlib import Path

import httpx2
import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import delete
from sqlalchemy.orm import Session

from safety import require_test_database

BACKEND = Path(__file__).resolve().parents[1]


class DatabaseForTests(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=BACKEND / ".env",
        extra="ignore",
        hide_input_in_errors=True,
    )

    test_database_url: str


test_database_url = DatabaseForTests().test_database_url
require_test_database(test_database_url)

# Set these before the app is imported. They win over .env,
# so the app never receives the development database URL.
os.environ["DATABASE_URL"] = test_database_url
os.environ["CORS_ORIGINS"] = "http://first.example, http://second.example"
os.environ["API_HOST"] = "127.0.0.1"
os.environ["API_PORT"] = "8000"
os.environ["JWT_SECRET"] = "invented-secret-only-for-tests-" * 3
os.environ["DEMO_PASSWORD"] = "invented-demo-password-only-for-tests"
os.environ["GEMINI_API_KEY"] = ""  # so no test ever has the real key
os.environ["GEMINI_EMBEDDING_MODEL"] = "gemini-embedding-2"
os.environ["GEMINI_ANSWER_MODEL"] = "gemini-3.5-flash-lite"
# PostgreSQL stops a call that waits too long for a lock, so a failed test never hangs.
os.environ["PGOPTIONS"] = "-c lock_timeout=10s"

from app import login_limit, question_limit  # noqa: E402
from app.database import engine, get_session  # noqa: E402
from app.main import app  # noqa: E402
from app.models import User  # noqa: E402
from fake_gemini import FakeGemini  # noqa: E402
from helpers import log_in_as  # noqa: E402
from records import new_user  # noqa: E402


@pytest.fixture(autouse=True)
def no_login_attempts():
    """Every test starts without counted logins."""
    login_limit.attempts.clear()


@pytest.fixture(autouse=True)
def no_counted_questions():
    """Every test starts without counted questions."""
    question_limit.questions.clear()


@pytest.fixture(autouse=True)
def gemini(monkeypatch):
    """Keep every test away from Google. A call without a prepared answer makes the test fail."""
    fake = FakeGemini()
    send = httpx2.HTTPTransport.handle_request

    def handle_request(transport, request):
        if request.url.host == "127.0.0.1":  # test_mcp_login.py calls the app on a real server
            return send(transport, request)
        return fake.receive(request)

    monkeypatch.setattr(httpx2.HTTPTransport, "handle_request", handle_request)
    monkeypatch.setattr("app.gemini.sleep", fake.waits.append)  # so no test really waits
    yield fake
    # The error of the call is not enough, because the app could catch it.
    assert fake.unexpected == []


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture(scope="session")
def migrated_database():
    """Rebuild the test database once per run, so it never has an old schema."""
    require_test_database(engine.url)  # the downgrade deletes every table
    config = Config(BACKEND / "alembic.ini")
    command.downgrade(config, "base")
    command.upgrade(config, "head")
    return config


@pytest.fixture
def session(migrated_database):
    """A database session whose changes are undone after the test, even after a commit."""
    with engine.connect() as connection:
        transaction = connection.begin()
        with Session(connection, join_transaction_mode="create_savepoint") as session:
            yield session
        transaction.rollback()


@pytest.fixture
def api(client, session):
    """The test client, with requests that use the rolled-back session."""
    app.dependency_overrides[get_session] = lambda: session
    yield client
    app.dependency_overrides.clear()


@pytest.fixture
def freelancer(session):
    return save_user(session, "freelancer@example.com")


@pytest.fixture
def other_freelancer(session):
    return save_user(session, "other@example.com")


def save_user(session, email):
    user = new_user(email=email)
    session.add(user)
    session.commit()
    return user


@pytest.fixture
def me(api, freelancer):
    """The test client, logged in as the freelancer."""
    return log_in_as(freelancer)


@pytest.fixture
def real_commits(migrated_database):
    """For tests of code that really commits. Empties the test database afterwards."""
    yield
    require_test_database(engine.url)
    with Session(engine) as session, session.begin():
        session.execute(delete(User))
