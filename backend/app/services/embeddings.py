"""The embeddings of a freelancer's own notes and requests: what is missing, and saving it."""

from collections.abc import Collection
from dataclasses import replace
from hashlib import sha256
from itertools import accumulate

from sqlalchemy import func
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.config import settings
from app.gemini import VECTOR_SIZE, embed
from app.models import Embedding, Note, Request, User
from app.services.ownership import own_notes, own_requests
from app.services.search import Record

# The most that one question sends, so that it stays under Google's free limits for a minute.
MAX_RECORDS = 50
MAX_CHARACTERS = 60_000


def update_embeddings(
    session: Session, user: User, question: str, records: list[Record]
) -> tuple[list[float], list[Record]]:
    """Embed the question and the records without a current embedding, in one call.

    Returns the vector of the question, and all the records. A record has a vector only if it is
    current. If the call fails, GeminiUnavailable is raised and nothing is saved.
    """
    records = [without_outdated_vector(record) for record in records]
    missing = choose_missing(records)
    # Ends the transaction and frees the connection while the app waits for Gemini.
    # Unlike after a commit or rollback, the user keeps its id without a new query.
    session.close()
    question_vector, *vectors = embed(
        [f"task: question answering | query: {question}", *map(record_text, missing)]
    )
    embedded = {
        (record.type, record.id): replace(record, fingerprint=fingerprint(record), vector=vector)
        for record, vector in zip(missing, vectors, strict=True)
    }
    save_embeddings(session, user, embedded.values())
    return question_vector, [embedded.get((r.type, r.id), r) for r in records]


def record_text(record: Record) -> str:
    """The exact text that is sent to Gemini, in the form that Google asks for."""
    names = [record.client["name"], record.company, record.project["name"], record.title]
    return f"title: {', '.join(name for name in names if name)} | text: {record.text}"


def fingerprint(record: Record) -> str:
    """Different as soon as the embedding of the record would be different."""
    source = f"{settings.gemini_embedding_model}\n{VECTOR_SIZE}\n{record_text(record)}"
    return sha256(source.encode()).hexdigest()


def without_outdated_vector(record: Record) -> Record:
    if record.fingerprint == fingerprint(record):
        return record
    return replace(record, fingerprint=None, vector=None)


def choose_missing(records: list[Record]) -> list[Record]:
    """The records without a vector, the last changed first, as many as one question may send."""
    missing = [record for record in records if record.vector is None]
    # The type and id give records that were changed at the same moment a fixed order.
    missing.sort(key=lambda record: (record.changed_at, record.type, record.id), reverse=True)
    sizes = accumulate(len(record_text(record)) for record in missing)
    fitting = [record for record, size in zip(missing, sizes) if size <= MAX_CHARACTERS]
    return fitting[:MAX_RECORDS]


def save_embeddings(session: Session, user: User, records: Collection[Record]) -> None:
    """Save the embeddings of the records that still exist, or replace the ones already there."""
    for record_type, own, model, column in [
        ("note", own_notes(user), Note, Embedding.note_id),
        ("request", own_requests(user), Request, Embedding.request_id),
    ]:
        embedded = {record.id: record for record in records if record.type == record_type}
        # The lock keeps a record from being deleted before its embedding is saved. A record that
        # is being deleted or changed right now is skipped, so this never waits for such a call.
        # Always by id, so two questions at the same moment cannot block each other.
        still_there = (
            own.where(model.id.in_(embedded))
            .with_only_columns(model.id)
            .order_by(model.id)
            .with_for_update(read=True, key_share=True, skip_locked=True, of=model)
        )
        rows = [
            {
                column.key: record_id,
                "fingerprint": embedded[record_id].fingerprint,
                "vector": embedded[record_id].vector,
            }
            for record_id in session.scalars(still_there)
        ]
        if rows:
            new = insert(Embedding).values(rows)
            changes = {
                "fingerprint": new.excluded.fingerprint,
                "vector": new.excluded.vector,
                "updated_at": func.now(),
            }
            session.execute(new.on_conflict_do_update(index_elements=[column], set_=changes))
    session.commit()
