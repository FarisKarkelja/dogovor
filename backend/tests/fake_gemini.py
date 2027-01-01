"""Stands in for Google in all tests. It replaces the network below httpx2, so the real calls run."""

import httpx2


class FakeGemini:
    def __init__(self):
        self.answers = []  # for the next calls, in order: a response, or an error to raise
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
        return answer


def embeddings(*vectors) -> httpx2.Response:
    """The answer of Gemini with these vectors."""
    return httpx2.Response(200, json={"embeddings": [{"values": vector} for vector in vectors]})
