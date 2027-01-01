"""The search of the Ask page, in a freelancer's own notes and requests."""

from dataclasses import dataclass

from sqlalchemy import Cast, ColumnElement, Label, Text, cast, func, literal, null, union_all
from sqlalchemy.dialects.postgresql import TSQUERY
from sqlalchemy.orm import Session

from app.models import Client, Note, Project, Request, User
from app.services.ownership import own_notes, own_requests
from app.services.requests import id_and_name


@dataclass(frozen=True)
class Record:
    """A note or a request, with plain values that need no more queries."""

    type: str  # "note" or "request"
    id: int
    title: str | None  # None for a note
    text: str
    project: dict  # id and name
    client: dict  # id and name
    word_score: float  # 0 if the record has no important word of the question


def own_records(session: Session, user: User, question: str) -> list[Record]:
    """All own notes and requests, also those that do not match. One query reads everything."""
    notes = own_notes(user).with_only_columns(
        *record_columns("note", Note.id, null(), Note.content, question)
    )
    requests = own_requests(user).with_only_columns(
        *record_columns("request", Request.id, Request.title, Request.description, question)
    )
    return [Record(**row._mapping) for row in session.execute(union_all(notes, requests))]


def record_columns(
    record_type: str,
    record_id: ColumnElement,
    title: ColumnElement,
    text: ColumnElement,
    question: str,
) -> list[Label]:
    """The fields of Record, so notes and requests fit in one query."""
    # concat_ws leaves out what is null: the title of a note, or a missing company.
    searched = func.concat_ws(" ", title, text, Project.name, Client.name, Client.company)
    score = func.ts_rank(func.to_tsvector("english", searched), any_word_of(question))
    return [
        literal(record_type).label("type"),
        record_id.label("id"),
        title.label("title"),
        text.label("text"),
        id_and_name(Project).label("project"),
        id_and_name(Client).label("client"),
        score.label("word_score"),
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
