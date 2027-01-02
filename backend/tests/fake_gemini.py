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
        self.waits = []  # the seconds of every wait before a second try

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


def interaction(text: str, **values) -> httpx2.Response:
    """The answer of Gemini with this text from the model, after a step with its thoughts."""
    steps = [
        {"type": "thought", "signature": "aW52ZW50ZWQ="},
        {"type": "model_output", "content": [{"type": "text", "text": text}]},
    ]
    defaults = {"object": "interaction", "status": "completed", "steps": steps}
    return httpx2.Response(200, json=defaults | values)


def answer(**values) -> httpx2.Response:
    """The answer of Gemini with these fields in the JSON that the model writes."""
    defaults = {"found": True, "answer": "Delivery costs 5 euros.", "used": [1]}
    return interaction(json.dumps(defaults | values))


def sent_data(request: httpx2.Request) -> dict:
    """The question, the date and the records of a call for an answer."""
    return json.loads(json.loads(request.content)["input"])
