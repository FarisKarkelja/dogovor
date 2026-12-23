import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from pydantic_settings import BaseSettings, SettingsConfigDict

from safety import require_test_database


class DatabaseForTests(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=Path(__file__).resolve().parents[1] / ".env",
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

from app.main import app  # noqa: E402


@pytest.fixture
def client():
    return TestClient(app)
