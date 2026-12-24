import pytest
from pydantic import ValidationError

from app.config import Settings


def load_settings():
    return Settings(_env_file=None)  # only from environment variables, never from .env


@pytest.mark.parametrize(
    "secret",
    [
        pytest.param(None, id="missing"),
        pytest.param("", id="empty"),
        pytest.param("replace-me", id="example value"),
        pytest.param("invented-secret-with-31-letters", id="31 characters"),
    ],
)
def test_app_needs_a_long_jwt_secret(monkeypatch, secret):
    monkeypatch.delenv("JWT_SECRET")
    if secret is not None:
        monkeypatch.setenv("JWT_SECRET", secret)

    with pytest.raises(ValidationError) as caught:
        load_settings()

    message = str(caught.value)
    names_the_variable = "jwt_secret" in message
    shows_the_value = bool(secret) and secret in message
    assert names_the_variable
    assert not shows_the_value


def test_jwt_secret_with_32_characters_is_enough_and_is_not_printed(monkeypatch):
    secret = "invented-secret-with-32-letters!"
    monkeypatch.setenv("JWT_SECRET", secret)

    settings = load_settings()

    is_loaded = settings.jwt_secret == secret
    shows_the_value = secret in repr(settings)
    assert is_loaded
    assert not shows_the_value


def test_app_starts_without_the_demo_password(monkeypatch):
    monkeypatch.delenv("DEMO_PASSWORD")

    load_settings()

    assert "demo_password" not in Settings.model_fields
