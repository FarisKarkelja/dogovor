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


def test_app_starts_without_the_gemini_settings(monkeypatch):
    for name in ["GEMINI_API_KEY", "GEMINI_EMBEDDING_MODEL", "GEMINI_ANSWER_MODEL"]:
        monkeypatch.delenv(name)

    settings = load_settings()

    assert settings.gemini_api_key.get_secret_value() == ""
    assert settings.gemini_embedding_model == "gemini-embedding-2"
    assert settings.gemini_answer_model == "gemini-3.5-flash-lite"


def test_gemini_models_can_be_changed(monkeypatch):
    monkeypatch.setenv("GEMINI_EMBEDDING_MODEL", "other-embedding-model")
    monkeypatch.setenv("GEMINI_ANSWER_MODEL", "other-answer-model")

    settings = load_settings()

    assert settings.gemini_embedding_model == "other-embedding-model"
    assert settings.gemini_answer_model == "other-answer-model"


@pytest.mark.parametrize("key", ["invented-gemini-key", "invented-\ngemini-key"])
def test_gemini_key_is_not_printed(monkeypatch, key):
    monkeypatch.setenv("GEMINI_API_KEY", key)

    settings = load_settings()

    is_loaded = settings.gemini_api_key.get_secret_value() == key
    printed = f"{settings} {settings!r} {settings.model_dump()} {settings.model_dump_json()}"
    assert is_loaded
    assert "gemini_api_key" in printed
    assert "gemini-key" not in printed
