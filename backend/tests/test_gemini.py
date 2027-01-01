"""Tests for the calls to Gemini. The real code runs, and only the network is replaced."""

import json
import logging
from traceback import TracebackException

import httpx2
import pytest
from pydantic import SecretStr

from app.config import settings
from app.gemini import GeminiUnavailable, embed
from fake_gemini import embeddings

KEY = "invented-gemini-key"
TEXT = "Nina pays half of the price first."
URL = "https://generativelanguage.googleapis.com/v1beta/models/{}:batchEmbedContents"
# What an error or an answer of Google could repeat. It must never get any further.
LEAK = f"{KEY} {TEXT}"


@pytest.fixture(autouse=True)
def key(monkeypatch):
    monkeypatch.setattr(settings, "gemini_api_key", SecretStr(KEY))


def vector(first, size=768):
    return [first] + [0.5] * (size - 1)


def assert_unavailable(caplog, problem):
    """The call gives GeminiUnavailable, and the key and the text are nowhere."""
    caplog.set_level(logging.DEBUG)

    with pytest.raises(GeminiUnavailable) as caught:
        embed([TEXT])

    error = caught.value
    assert (error.args, error.__cause__, error.__context__) == ((), None, None)
    assert [r.getMessage() for r in caplog.records if r.name == "app.gemini"] == [problem]
    assert KEY not in caplog.text
    assert TEXT not in caplog.text
    # The longest form of a traceback, with the local variables of every function in gemini.py.
    steps = error.__traceback__.tb_next
    traceback = "".join(TracebackException(type(error), error, steps, capture_locals=True).format())
    assert "in embed" in traceback
    assert KEY not in traceback


def test_each_text_gets_its_own_vector_in_the_same_order(gemini):
    gemini.answers = [embeddings(vector(1), vector(-0.25), vector(0.75))]

    vectors = embed(["first", "second č", "third"])

    assert vectors == [vector(1.0), vector(-0.25), vector(0.75)]
    [call] = gemini.calls
    assert (call.method, str(call.url)) == ("POST", URL.format("gemini-embedding-2"))
    assert json.loads(call.content) == {
        "requests": [
            {
                "model": "models/gemini-embedding-2",
                "content": {"parts": [{"text": text}]},
                "outputDimensionality": 768,
            }
            for text in ["first", "second č", "third"]
        ]
    }
    assert call.headers["content-type"] == "application/json"
    assert set(call.extensions["timeout"].values()) == {10}


def test_key_is_only_in_its_header(gemini):
    gemini.answers = [embeddings(vector(1))]

    embed([TEXT])

    [call] = gemini.calls
    assert [name for name, value in call.headers.items() if KEY in value] == ["x-goog-api-key"]
    assert call.headers["x-goog-api-key"] == KEY
    assert KEY not in str(call.url)
    assert KEY not in call.content.decode()


def test_another_model_is_used(gemini, monkeypatch):
    monkeypatch.setattr(settings, "gemini_embedding_model", "other-model")
    gemini.answers = [embeddings(vector(1))]

    embed([TEXT])

    [call] = gemini.calls
    assert str(call.url) == URL.format("other-model")
    assert json.loads(call.content)["requests"][0]["model"] == "models/other-model"


def test_successful_call_logs_neither_the_key_nor_the_text(gemini, caplog):
    caplog.set_level(logging.DEBUG)
    gemini.answers = [embeddings(vector(1))]

    embed([TEXT])

    assert "batchEmbedContents" in caplog.text  # httpx2 logs the address
    assert KEY not in caplog.text
    assert TEXT not in caplog.text


@pytest.mark.parametrize(
    "bad_key",
    [
        pytest.param("", id="no key"),
        pytest.param(f"{KEY}\n", id="line break at the end"),
        pytest.param(f"{KEY}\r\nx-other: 1", id="line break inside"),
        pytest.param(f" {KEY}", id="space"),
        pytest.param(f"{KEY}č", id="not ASCII"),
    ],
)
def test_missing_or_unusable_key_makes_no_call(gemini, monkeypatch, caplog, bad_key):
    monkeypatch.setattr(settings, "gemini_api_key", SecretStr(bad_key))

    assert_unavailable(caplog, "Gemini embeddings call not made: no usable key")

    assert gemini.calls == []


@pytest.mark.parametrize(
    "error",
    [
        httpx2.ConnectError,
        httpx2.ConnectTimeout,
        httpx2.ReadTimeout,
        httpx2.RemoteProtocolError,
        httpx2.LocalProtocolError,
    ],
)
def test_no_connection_or_a_slow_answer(gemini, caplog, error):
    gemini.answers = [error(LEAK)]

    assert_unavailable(caplog, f"Gemini embeddings call failed: {error.__name__}")

    assert len(gemini.calls) == 1  # not repeated


@pytest.mark.parametrize("code", [302, 400, 401, 403, 429, 500, 503])
def test_every_code_except_200_is_a_failed_call(gemini, caplog, code):
    # The vectors are right, so only the code can make the call fail.
    content = {"embeddings": [{"values": vector(1)}], "error": {"message": LEAK}}
    headers = {"location": "https://other.example", "retry-after": "0"}
    gemini.answers = [httpx2.Response(code, json=content, headers=headers)]

    assert_unavailable(caplog, f"Gemini embeddings call failed: {code}")

    assert len(gemini.calls) == 1  # not repeated, and no redirect with the key


WRONG_SIZE = "wrong number or size of vectors"


@pytest.mark.parametrize(
    ("content", "problem"),
    [
        pytest.param(LEAK, "JSONDecodeError", id="not JSON"),
        pytest.param("", "JSONDecodeError", id="empty"),
        pytest.param(b"\xff", "UnicodeDecodeError", id="not UTF-8"),
        pytest.param(json.dumps({"error": LEAK}), "KeyError", id="no vectors"),
        pytest.param(json.dumps([LEAK]), "TypeError", id="a list"),
        pytest.param(json.dumps({"embeddings": None}), "TypeError", id="null"),
        pytest.param(json.dumps({"embeddings": [{"values": ["a"]}]}), "ValueError", id="text"),
        pytest.param(json.dumps({"embeddings": []}), WRONG_SIZE, id="too few vectors"),
        pytest.param(embeddings(vector(1), vector(1)).content, WRONG_SIZE, id="too many vectors"),
        pytest.param(embeddings(vector(1, 767)).content, WRONG_SIZE, id="767 numbers"),
        pytest.param(embeddings(vector(1, 3072)).content, WRONG_SIZE, id="3072 numbers"),
    ],
)
def test_wrong_answer(gemini, caplog, content, problem):
    gemini.answers = [httpx2.Response(200, content=content)]

    assert_unavailable(caplog, f"Gemini embeddings call failed: {problem}")

    assert len(gemini.calls) == 1  # not repeated


def test_unexpected_call_is_noticed(gemini):
    """The app must not turn it into GeminiUnavailable, which another test could expect."""
    with pytest.raises(AssertionError, match="Unexpected call"):
        embed([TEXT])

    assert gemini.unexpected == ["generativelanguage.googleapis.com"]
    gemini.unexpected.clear()  # otherwise the fixture makes this test fail, as it should
