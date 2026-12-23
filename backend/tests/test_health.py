import pytest
from sqlalchemy import create_engine


@pytest.fixture
def database_down(monkeypatch):
    # Nothing listens on port 1, so the connection is refused.
    url = "postgresql+psycopg://fake_user:fake_password@127.0.0.1:1/fake_db"
    monkeypatch.setattr("app.main.engine", create_engine(url, connect_args={"connect_timeout": 3}))


def test_health_when_database_answers(client):
    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "ok"}


def test_health_when_database_is_down(client, database_down):
    response = client.get("/api/health")

    assert response.status_code == 503
    assert response.json() == {"status": "error", "database": "unavailable"}


def test_health_does_not_leak_error_details(client, database_down, caplog):
    response = client.get("/api/health")

    assert [record.getMessage() for record in caplog.records] == ["Database check failed"]
    for detail in ["fake_user", "fake_password", "fake_db", "127.0.0.1", "refused", "Traceback"]:
        assert detail not in response.text
        assert detail not in caplog.text
