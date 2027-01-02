"""The steps of one question on the Ask page. The search and the calls to Gemini are elsewhere."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.gemini import GeminiUnavailable, generate_answer, has_usable_key
from app.models import User
from app.question_limit import start_question
from app.schemas.ask import AnswerDetails, FoundRecord
from app.services.embeddings import update_embeddings
from app.services.search import BEST_OF_BOTH, Record, by_meaning, by_words, merge, own_records


def answer_question(session: Session, user: User, question: str) -> AnswerDetails:
    records = own_records(session, user, question)
    # Read here and not before the second call, where it would open a new transaction.
    today = session.scalar(select(func.current_date()))
    if not records:
        return details("not_found", [])
    # Without a usable key there is no call below, so the question must not count.
    if has_usable_key() and not start_question(user.id):
        return details("limit_reached", by_words(records)[:BEST_OF_BOTH])

    try:
        # Ends the transaction before its call, and again after saving the new embeddings.
        question_vector, records = update_embeddings(session, user, question, records)
    except GeminiUnavailable:  # also without a key, and then there was no call
        return details("unavailable", by_words(records)[:BEST_OF_BOTH])

    best = merge(by_meaning(records, question_vector), by_words(records))
    try:
        answer = generate_answer(question, best, today)
    except GeminiUnavailable:
        return details("unavailable", best)

    if not answer.found:
        return details("not_found", best)
    sources = choose_sources(answer.used, best)
    if not sources:
        return details("answered_without_sources", best, answer.text)
    return details("answered", sources, answer.text)


def choose_sources(used: list, sent: list[Record]) -> list[Record]:
    """The sent records whose number the model named, each once and in the order of the search."""
    # Without the check of the type, True and 1.0 would count as 1.
    numbers = {number for number in used if type(number) is int}
    return [record for number, record in enumerate(sent, start=1) if number in numbers]


def details(status: str, records: list[Record], answer: str | None = None) -> AnswerDetails:
    found = [FoundRecord.model_validate(record) for record in records]
    return AnswerDetails(status=status, answer=answer, records=found)
