"""The search of the Ask page, in a freelancer's own notes and requests."""

from dataclasses import dataclass
from datetime import date, datetime
from math import hypot, sumprod

from sqlalchemy import Cast, ColumnElement, Label, Text, cast, func, literal, null, union_all
from sqlalchemy.dialects.postgresql import TSQUERY
from sqlalchemy.orm import Session

from app.models import Client, Embedding, Note, Project, Request, User
from app.services.ownership import own_notes, own_requests
from app.services.requests import id_and_name

# How many records count from each search, and how many are left after merging.
BEST_OF_EACH = 20
BEST_OF_BOTH = 5


@dataclass(frozen=True)
class Record:
    """A note or a request, with plain values that need no more queries."""

    type: str  # "note" or "request"
    id: int
    title: str | None  # None for a note
    text: str
    project: dict  # id and name
    client: dict  # id and name
    company: str | None  # of the client
    agreed_on: date | None  # None for a request
    status: str | None  # None for a note
    due_date: date | None  # None for a note, or for a request without one
    changed_at: datetime
    word_score: float  # 0 if the record has no important word of the question
    # The saved embedding, which can be outdated. None without one.
    fingerprint: str | None
    vector: list[float] | None


def own_records(session: Session, user: User, question: str) -> list[Record]:
    """All own notes and requests, also those that do not match. One query reads everything."""
    notes = (
        own_notes(user)
        .outerjoin(Embedding, Embedding.note_id == Note.id)
        .with_only_columns(
            *record_columns("note", Note, null(), Note.content, question),
            Note.agreed_on,
            null().label("status"),
            null().label("due_date"),
        )
    )
    requests = (
        own_requests(user)
        .outerjoin(Embedding, Embedding.request_id == Request.id)
        .with_only_columns(
            *record_columns("request", Request, Request.title, Request.description, question),
            null().label("agreed_on"),
            Request.status,
            Request.due_date,
        )
    )
    return [Record(**row._mapping) for row in session.execute(union_all(notes, requests))]


def record_columns(
    record_type: str,
    model: type[Note] | type[Request],
    title: ColumnElement,
    text: ColumnElement,
    question: str,
) -> list[Label]:
    """The fields that notes and requests share, so both fit in one query."""
    # concat_ws leaves out what is null: the title of a note, or a missing company.
    searched = func.concat_ws(" ", title, text, Project.name, Client.name, Client.company)
    score = func.ts_rank(func.to_tsvector("english", searched), any_word_of(question))
    return [
        literal(record_type).label("type"),
        model.id.label("id"),
        title.label("title"),
        text.label("text"),
        id_and_name(Project).label("project"),
        id_and_name(Client).label("client"),
        Client.company.label("company"),
        model.updated_at.label("changed_at"),
        score.label("word_score"),
        Embedding.fingerprint.label("fingerprint"),
        Embedding.vector.label("vector"),
    ]


def any_word_of(question: str) -> Cast:
    """A full-text query that matches a text with at least one important word of the question."""
    # plainto_tsquery accepts every text and puts & between the words, so all would be needed.
    # A word never has a space in it, so this replaces only the & between two words.
    all_words = cast(func.plainto_tsquery("english", question), Text)
    return cast(func.replace(all_words, " & ", " | "), TSQUERY)


def by_words(records: list[Record]) -> list[Record]:
    """Only the records that match by words, the best first."""
    matching = [record for record in records if record.word_score > 0]
    # The type and id give records with the same score a fixed order.
    return sorted(matching, key=lambda record: (-record.word_score, record.type, record.id))


def by_meaning(records: list[Record], question_vector: list[float]) -> list[Record]:
    """Only the records with a vector, the closest to the question first.

    The records must come from update_embeddings, which removes every outdated vector.
    """
    embedded = [record for record in records if record.vector is not None]
    return sorted(
        embedded,
        key=lambda record: (-similarity(question_vector, record.vector), record.type, record.id),
    )


def similarity(first: list[float], second: list[float]) -> float:
    """The cosine similarity, from 1 for the same direction to -1 for the opposite one."""
    lengths = hypot(*first) * hypot(*second)
    # A vector with only zeros has no direction, so it is similar to nothing.
    return sumprod(first, second) / lengths if lengths else 0.0


def merge(meaning: list[Record], words: list[Record]) -> list[Record]:
    """The best 5 records of both orders together, the best first."""
    records = {(record.type, record.id): record for record in [*meaning, *words]}
    scores = merged_scores(meaning, words)
    # Sorting keeps the order of equal scores, and the scores begin with the order by meaning.
    # So with equal scores, the better place by meaning decides.
    best = sorted(scores, key=scores.get, reverse=True)[:BEST_OF_BOTH]
    return [records[key] for key in best]


def merged_scores(meaning: list[Record], words: list[Record]) -> dict[tuple[str, int], float]:
    """The score of Reciprocal Rank Fusion, by the type and id of each record."""
    scores = {}
    for order in [meaning, words]:
        for place, record in enumerate(order[:BEST_OF_EACH], start=1):
            key = (record.type, record.id)
            scores[key] = scores.get(key, 0) + 1 / (60 + place)
    return scores
