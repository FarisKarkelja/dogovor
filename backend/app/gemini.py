"""The calls to the Gemini API. Nothing else calls Google or knows its address."""

import logging
import re

import httpx2

from app.config import settings

ADDRESS = "https://generativelanguage.googleapis.com/v1beta"
VECTOR_SIZE = 768
EMBEDDING_SECONDS = 10

# Only visible ASCII characters. A header with another character, such as a line break,
# is refused by httpx2 with an error and a log line that repeat the whole key.
USABLE_KEY = re.compile(r"[!-~]+")

logger = logging.getLogger(__name__)


class GeminiUnavailable(Exception):
    """Every problem with Gemini. It has no details, because they can contain the key."""


def embed(texts: list[str]) -> list[list[float]]:
    """Return one vector for each text, in the same order. A failed call is not repeated."""
    if not USABLE_KEY.fullmatch(settings.gemini_api_key.get_secret_value()):
        logger.warning("Gemini embeddings call not made: no usable key")
        raise GeminiUnavailable

    model = f"models/{settings.gemini_embedding_model}"
    # Each text has its own entry, because several texts in one entry give one mixed vector.
    entries = [
        {
            "model": model,
            "content": {"parts": [{"text": text}]},
            "outputDimensionality": VECTOR_SIZE,
        }
        for text in texts
    ]
    try:
        response = httpx2.post(
            f"{ADDRESS}/{model}:batchEmbedContents",
            headers={"x-goog-api-key": settings.gemini_api_key.get_secret_value()},
            json={"requests": entries},
            timeout=EMBEDDING_SECONDS,
        )
        if response.status_code == 200:
            embeddings = response.json()["embeddings"]
            vectors = [[float(number) for number in item["values"]] for item in embeddings]
            if [len(vector) for vector in vectors] == [VECTOR_SIZE] * len(texts):
                return vectors
            problem = "wrong number or size of vectors"
        else:
            problem = response.status_code
    except (httpx2.HTTPError, httpx2.InvalidURL, ValueError, KeyError, TypeError) as error:
        problem = type(error).__name__  # never its message

    # Raised after the "except", so the error is not linked to the one that knows the key.
    logger.warning("Gemini embeddings call failed: %s", problem)
    raise GeminiUnavailable
