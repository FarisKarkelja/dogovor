"""Stands in for Google in all tests. It replaces the network below httpx2, so the real calls run."""

import json

import httpx2


class FakeGemini:
    def __init__(self):
        # For the next calls, in order: a response, an error to raise, or a function that gets
        # the request and returns a response. It runs while the app waits for Gemini.
        self.answers = []
        self.calls = []  # every request that the app sent
        self.unexpected = []  # the host of every call without a prepared answer

    def receive(self, request: httpx2.Request) -> httpx2.Response:
        self.calls.append(request)
        if not self.answers:
            self.unexpected.append(request.url.host)
            raise AssertionError(f"Unexpected call to {request.url.host}")
        answer = self.answers.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return answer(request) if callable(answer) else answer


def embeddings(*vectors) -> httpx2.Response:
    """The answer of Gemini with these vectors."""
    return httpx2.Response(200, json={"embeddings": [{"values": vector} for vector in vectors]})


def sent_texts(request: httpx2.Request) -> list[str]:
    """The texts of a call for embeddings."""
    entries = json.loads(request.content)["requests"]
    return [entry["content"]["parts"][0]["text"] for entry in entries]
