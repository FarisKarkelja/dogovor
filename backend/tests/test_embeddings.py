"""Tests for the embeddings of notes and requests. They call the service directly, without a route.

The rules of the table are in test_table_rules.py, and deleting is in test_deletes.py.
"""

from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, date, datetime, timedelta
from threading import Barrier

import httpx2
import pytest
from pydantic import SecretStr
from sqlalchemy import delete, func, select, text, update
from sqlalchemy.orm import Session

from app.config import settings
from app.database import engine
from app.gemini import GeminiUnavailable
from app.models import Client, Embedding, Note, Project, Request, User, request_tags
from app.services.embeddings import update_embeddings
from app.services.search import own_records
from fake_gemini import embeddings, sent_texts
from helpers import all_rows, save_for_real
from records import new_client, new_embedding, new_note, new_project, new_request, new_tag
from test_ownership import ROUTES, save_records
from test_requests import first_commit_waits_for_another_call, saved_rows, sent_queries

QUESTION = "What about the menu?"
LONG_AGO = datetime(2026, 5, 1, tzinfo=UTC)
NAMES = "title: Nina, Blue Fig Bistro, Online shop"
NOTE_TEXT = f"{NAMES} | text: The menu changes twice a year."
REQUEST_TEXT = f"{NAMES}, Change the menu | text: Add the summer dishes."

RECORD_ROUTES = [
    (method, path)
    for method, path in ROUTES
    if path.startswith(("/api/clients", "/api/projects", "/api/requests", "/api/notes"))
]


@pytest.fixture(autouse=True)
def key(monkeypatch):
    monkeypatch.setattr(settings, "gemini_api_key", SecretStr("invented-gemini-key"))


@pytest.fixture
def shop(session, freelancer):
    """The id of a project of the freelancer. Its names are in NAMES."""
    return save(session, shop_of(user=freelancer))


def shop_of(**user):
    nina = new_client(**user, name="Nina", company="Blue Fig Bistro")
    return new_project(client=nina, name="Online shop")


def save(session, record):
    """Save the record and return its id, because a question detaches all loaded records."""
    session.add(record)
    session.commit()
    return record.id


def change(session, statement):
    session.execute(statement)
    session.commit()


def vector(place):
    return [float(place)] + [0.5] * 767


def one_vector_each(request):
    """The answer of Gemini. Each vector starts with the place of its text, from 0."""
    return embeddings(*[vector(place) for place, _ in enumerate(sent_texts(request))])


def ask(session, user, gemini, answer=one_vector_each):
    """Do what one question does. Return the sent texts of records, and all records."""
    gemini.answers = [answer]
    calls_before = len(gemini.calls)
    records = own_records(session, user, QUESTION)
    question_vector, records = update_embeddings(session, user, QUESTION, records)
    [call] = gemini.calls[calls_before:]
    question_text, *texts = sent_texts(call)
    assert question_text == f"task: question answering | query: {QUESTION}"
    assert question_vector == vector(0)
    return texts, records


def saved_vectors(session):
    """The first number of each saved vector, by the type and id of its record."""
    rows = session.scalars(select(Embedding)).all()
    return {
        ("note", row.note_id) if row.note_id else ("request", row.request_id): row.vector[0]
        for row in rows
    }


@pytest.mark.parametrize(("method", "path"), RECORD_ROUTES)
def test_work_with_records_sends_no_query_for_embeddings(me, session, freelancer, method, path):
    ids = save_records(session, freelancer)
    session.add(new_embedding(note_id=ids["note_id"]))
    session.add(new_embedding(request_id=ids["request_id"]))
    session.commit()

    with sent_queries() as queries:
        response = me.request(method, path.format(**ids), json=ROUTES[method, path])

    assert response.is_success
    assert queries
    assert not [query for query in queries if "embeddings" in query]


def test_first_question_embeds_every_record_in_the_same_call(session, freelancer, gemini, shop):
    note = save(session, new_note(project_id=shop, updated_at=LONG_AGO))
    request = save(session, new_request(project_id=shop, updated_at=LONG_AGO + timedelta(days=1)))
    blog = new_project(client=new_client(user=freelancer, name="Marko"), name="Blog")
    other = save(session, new_note(project=blog, updated_at=LONG_AGO + timedelta(days=2)))

    texts, records = ask(session, freelancer, gemini)

    # The last changed record is the first one, after the question.
    other_text = "title: Marko, Blog | text: The menu changes twice a year."
    assert texts == [other_text, REQUEST_TEXT, NOTE_TEXT]
    expected = {("note", other): 1, ("request", request): 2, ("note", note): 3}
    assert saved_vectors(session) == expected
    assert {(r.type, r.id): r.vector for r in records} == {
        record: vector(place) for record, place in expected.items()
    }


def test_user_without_records_sends_only_the_question(session, freelancer, gemini):
    assert ask(session, freelancer, gemini) == ([], [])
    assert saved_vectors(session) == {}


def test_only_new_and_changed_records_are_sent(session, freelancer, gemini, shop):
    note = save(session, new_note(project_id=shop))
    request = save(session, new_request(project_id=shop))
    ask(session, freelancer, gemini)
    assert ask(session, freelancer, gemini)[0] == []

    new = save(session, new_note(project_id=shop, content="Delivery is free."))
    assert ask(session, freelancer, gemini)[0] == [f"{NAMES} | text: Delivery is free."]

    change(session, update(Note).where(Note.id == note).values(content="Only one menu."))
    texts, records = ask(session, freelancer, gemini)
    assert texts == [f"{NAMES} | text: Only one menu."]
    # The records that were not sent keep their saved vectors.
    expected = {("note", note): 1, ("request", request): 1, ("note", new): 1}
    assert saved_vectors(session) == expected
    assert {(r.type, r.id): r.vector[0] for r in records} == expected

    change(session, update(Request).values(description="Add the winter dishes."))
    assert ask(session, freelancer, gemini)[0] == [
        f"{NAMES}, Change the menu | text: Add the winter dishes."
    ]


@pytest.mark.parametrize(
    ("statement", "new_names"),
    [
        (update(Client).values(name="Iva"), "Iva, Blue Fig Bistro, Online shop, Change the menu"),
        (update(Client).values(company=None), "Nina, Online shop, Change the menu"),
        (update(Project).values(name="Blog"), "Nina, Blue Fig Bistro, Blog, Change the menu"),
        (update(Request).values(title="Logo"), "Nina, Blue Fig Bistro, Online shop, Logo"),
    ],
    ids=["client", "company", "project", "title"],
)
def test_new_name_or_title_makes_an_embedding_outdated(
    session, freelancer, gemini, shop, statement, new_names
):
    save(session, new_request(project_id=shop))
    ask(session, freelancer, gemini)
    [before] = all_rows(session)["embeddings"]

    change(session, statement)

    assert ask(session, freelancer, gemini)[0] == [
        f"title: {new_names} | text: Add the summer dishes."
    ]
    # The same row has the new fingerprint, so the next question sends nothing.
    [after] = all_rows(session)["embeddings"]
    assert (after.id, after.request_id) == (before.id, before.request_id)
    assert after.fingerprint != before.fingerprint
    assert ask(session, freelancer, gemini)[0] == []


def test_another_model_makes_every_embedding_outdated(
    session, freelancer, gemini, shop, monkeypatch
):
    save(session, new_note(project_id=shop))
    save(session, new_request(project_id=shop))
    ask(session, freelancer, gemini)

    monkeypatch.setattr(settings, "gemini_embedding_model", "other-model")

    assert sorted(ask(session, freelancer, gemini)[0]) == sorted([NOTE_TEXT, REQUEST_TEXT])
    assert ask(session, freelancer, gemini)[0] == []


def test_replaced_embedding_has_a_new_updated_at(session, freelancer, gemini, shop):
    note = save(session, new_note(project_id=shop))
    save(session, new_embedding(note_id=note, created_at=LONG_AGO, updated_at=LONG_AGO))

    ask(session, freelancer, gemini)

    [embedding] = all_rows(session)["embeddings"]
    assert embedding.created_at == LONG_AGO
    assert embedding.updated_at > LONG_AGO


def test_status_priority_due_date_and_tag_do_not_change_an_embedding(
    session, freelancer, gemini, shop
):
    request = save(session, new_request(project_id=shop))
    tag = save(session, new_tag(user=freelancer))
    ask(session, freelancer, gemini)

    values = {"status": "done", "priority": "high", "due_date": date(2027, 2, 1)}
    change(session, update(Request).values(values))
    change(session, request_tags.insert().values(request_id=request, tag_id=tag))

    assert ask(session, freelancer, gemini)[0] == []


def test_at_most_50_records_the_last_changed_first(session, freelancer, gemini, shop):
    # The ids are in another order than the changes.
    minutes = [*range(0, 60, 2), *range(1, 60, 2)]
    notes = {
        minute: save(
            session,
            new_note(
                project_id=shop,
                content=f"Minute {minute}",
                updated_at=LONG_AGO + timedelta(minutes=minute),
            ),
        )
        for minute in minutes
    }

    texts, records = ask(session, freelancer, gemini)

    assert texts == [f"{NAMES} | text: Minute {minute}" for minute in range(59, 9, -1)]
    # The others have no vector yet. The next question sends them.
    without_vector = {record.id for record in records if record.vector is None}
    assert without_vector == {notes[minute] for minute in range(10)}
    texts, records = ask(session, freelancer, gemini)
    assert texts == [f"{NAMES} | text: Minute {minute}" for minute in range(9, -1, -1)]
    assert None not in [record.vector for record in records]
    assert ask(session, freelancer, gemini)[0] == []


@pytest.mark.parametrize(("one_more", "sent"), [("", 12), ("x", 11)], ids=["60,000", "60,001"])
def test_at_most_60000_characters(session, freelancer, gemini, shop, one_more, sent):
    # With its names, each text has 5,000 characters. č is one character, but two bytes.
    content = "č" * (5000 - len(f"{NAMES} | text: "))
    for day in range(12):
        # The first note is the oldest one, so it is the last one that could fit.
        text = content + (one_more if day == 0 else "")
        save(
            session,
            new_note(project_id=shop, content=text, updated_at=LONG_AGO + timedelta(days=day)),
        )

    texts, _ = ask(session, freelancer, gemini)

    assert [len(text) for text in texts] == [5000] * sent
    assert len(ask(session, freelancer, gemini)[0]) == 12 - sent


def test_only_own_records_are_sent_and_saved(session, freelancer, other_freelancer, gemini, shop):
    others_shop = save(session, shop_of(user=other_freelancer))
    own = save(session, new_note(project_id=shop, content="Own note"))
    others = save(session, new_note(project_id=others_shop, content="Other note"))
    others_records = own_records(session, other_freelancer, QUESTION)

    assert ask(session, freelancer, gemini)[0] == [f"{NAMES} | text: Own note"]
    assert saved_vectors(session).keys() == {("note", own)}

    # Also the saving starts from the own records, so a wrong list could never be saved.
    gemini.answers = [one_vector_each]
    update_embeddings(session, freelancer, QUESTION, others_records)
    assert saved_vectors(session).keys() == {("note", own)}

    assert ask(session, other_freelancer, gemini)[0] == [f"{NAMES} | text: Other note"]
    assert saved_vectors(session).keys() == {("note", own), ("note", others)}


def test_nothing_is_saved_if_the_call_fails(session, freelancer, gemini, shop):
    note = save(session, new_note(project_id=shop))
    save(session, new_request(project_id=shop))
    save(session, new_embedding(note_id=note))  # outdated, so the call is for both
    before = all_rows(session)

    with pytest.raises(GeminiUnavailable):
        ask(session, freelancer, gemini, httpx2.Response(500))

    assert len(sent_texts(gemini.calls[-1])) == 3
    assert all_rows(session) == before


def test_notes_and_requests_are_never_changed(session, freelancer, gemini, shop):
    note = save(session, new_note(project_id=shop, updated_at=LONG_AGO))
    save(session, new_request(project_id=shop, updated_at=LONG_AGO))
    before = all_rows(session)

    ask(session, freelancer, gemini)
    change(session, update(Embedding).where(Embedding.note_id == note).values(fingerprint="old"))
    ask(session, freelancer, gemini)  # replaces the embedding of the note

    after = all_rows(session)
    assert len(after["embeddings"]) == 2
    assert after | {"embeddings": []} == before


def test_record_that_changes_during_the_call_is_sent_again(session, freelancer, gemini, shop):
    note = save(session, new_note(project_id=shop))

    def change_note(request):
        change(session, update(Note).values(content="Only one menu."))
        return one_vector_each(request)

    texts, [record] = ask(session, freelancer, gemini, change_note)
    # The vector belongs to the text that was read and sent.
    assert texts == [NOTE_TEXT]
    assert (record.text, record.vector) == ("The menu changes twice a year.", vector(1))

    # The saved embedding has the fingerprint of the old text, so it counts as outdated.
    texts, [record] = ask(session, freelancer, gemini)
    assert texts == [f"{NAMES} | text: Only one menu."]
    assert (record.text, record.vector) == ("Only one menu.", vector(1))
    assert saved_vectors(session).keys() == {("note", note)}


# The tests below use real connections and commits, as the running app does.


@pytest.fixture
def saved(real_commits):
    """A user with two notes and a request. Returns the user, and the type and id of each record."""
    project = shop_of()
    notes = [new_note(project=project, content=content) for content in ["First", "Second"]]
    request = new_request(project=project)
    save_for_real(project)
    return project.client.user, [("note", note.id) for note in notes], ("request", request.id)


@pytest.mark.parametrize("finished", [True, False], ids=["deleted", "being deleted"])
@pytest.mark.parametrize("model", [Note, Request, Project, User])
def test_record_that_is_deleted_during_the_call_is_skipped(saved, gemini, model, finished):
    user, [first_note, second_note], request = saved
    kept = {
        Note: {second_note, request},  # only the first note is deleted
        Request: {first_note, second_note},
        Project: set(),
        User: set(),
    }[model]

    with engine.connect() as connection, Session(engine) as session:

        def delete_records(call):
            statement = delete(model)
            if model is Note:
                statement = statement.where(Note.id == first_note[1])
            assert connection.execute(statement).rowcount == 1
            if finished:
                connection.commit()
            return one_vector_each(call)

        # An unfinished delete would also make this wait until the lock_timeout, and fail.
        texts, _ = ask(session, user, gemini, delete_records)
        assert len(texts) == 3
        connection.commit()
        assert saved_vectors(session).keys() == kept


def test_two_questions_at_the_same_moment_leave_one_embedding_each(saved, gemini):
    user, notes, request = saved
    both_wait = Barrier(2, timeout=10)

    def answer(call):
        both_wait.wait()
        return one_vector_each(call)

    def question(_):
        with Session(engine) as session:
            records = own_records(session, user, QUESTION)
            return update_embeddings(session, user, QUESTION, records)[1]

    gemini.answers = [answer, answer]
    # The first one commits only when the second one waits for it, so both really save.
    with first_commit_waits_for_another_call(), ThreadPoolExecutor(2) as pool:
        results = list(pool.map(question, range(2), timeout=15))

    assert [len(sent_texts(call)) for call in gemini.calls] == [4, 4]
    for records in results:
        assert len(records) == 3
        assert None not in [record.vector for record in records]
    rows = saved_rows()["embeddings"]
    assert len(rows) == 3
    with Session(engine) as session:
        assert saved_vectors(session).keys() == {*notes, request}
        assert ask(session, user, gemini)[0] == []  # so each fingerprint is right


def test_no_transaction_is_open_during_the_call(saved, gemini):
    user, *_ = saved
    activity = text("SELECT state, xact_start FROM pg_stat_activity WHERE pid = :pid")
    seen = []

    with engine.connect() as observer, Session(engine) as session:
        # The records are read in the same transaction, so on this connection of the database.
        pid = session.scalar(select(func.pg_backend_pid()))

        def look(call):
            seen.append(tuple(observer.execute(activity, {"pid": pid}).one()))
            seen.append(engine.pool.checkedout())
            return one_vector_each(call)

        ask(session, user, gemini, look)

    # The connection has no transaction, and it is free again. Only the observer uses one.
    assert seen == [("idle", None), 1]
