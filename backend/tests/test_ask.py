"""Tests for POST /api/ask. The real steps run, and only the network to Gemini is replaced.

The parts have their own tests, in test_search.py, test_embeddings.py and test_gemini.py.
"""

import json
import logging
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from threading import Barrier
from types import SimpleNamespace

import httpx2
import pytest
from pydantic import SecretStr
from sqlalchemy import func, select, text

from app import question_limit
from app.config import settings
from app.database import engine
from app.models import Note
from fake_gemini import answer, embeddings, interaction, sent_data, sent_texts
from helpers import all_rows, bad_texts, log_in_as, save_for_real
from records import new_client, new_note, new_project, new_request
from test_requests import saved_rows

URL = "/api/ask"
QUESTION = "What about the menu?"  # "menu" is its only important word
ANSWER_TEXT = "Ručak i večera su dvije liste.\nPrices are in euros."
NAMES = "title: Nina, Blue Fig Bistro, Online shop"


@pytest.fixture(autouse=True)
def key(monkeypatch):
    monkeypatch.setattr(settings, "gemini_api_key", SecretStr("invented-gemini-key"))


@pytest.fixture
def shop(session, freelancer):
    """A project of the freelancer. Its names are in NAMES."""
    shop = shop_of(user=freelancer)
    session.add(shop)
    session.commit()
    return shop


def shop_of(**user):
    nina = new_client(**user, name="Nina", company="Blue Fig Bistro")
    return new_project(client=nina, name="Online shop")


def save(session, *records):
    """Save the records, and return them as the API has to show them."""
    session.add_all(records)
    session.commit()
    return [in_answer(record) for record in records]


def in_answer(record):
    is_note = isinstance(record, Note)
    project, client = record.project, record.project.client
    return {
        "type": "note" if is_note else "request",
        "id": record.id,
        "title": None if is_note else record.title,
        "text": record.content if is_note else record.description,
        "agreed_on": str(record.agreed_on) if is_note else None,
        "project": {"id": project.id, "name": project.name},
        "client": {"id": client.id, "name": client.name},
    }


def by_place(request):
    """The embeddings of Gemini. By meaning, "Place 1" in a text is the best one, then "Place 2"."""
    places = [re.search(r"Place (\d+)", text) for text in sent_texts(request)]
    return embeddings(*[[1, int(place[1]) if place else 0] + [0] * 766 for place in places])


def ask(me, question=QUESTION):
    return me.post(URL, json={"question": question})


def result(status, records, answer=None):
    return {"status": status, "answer": answer, "records": records}


def assert_result(response, *expected):
    assert (response.status_code, response.json()) == (200, result(*expected))


@pytest.fixture
def three(session, shop):
    """Three records that are found in this order, which is not the order of their ids."""
    third, second, first = save(
        session,
        new_note(project=shop, content="Delivery is free. Place 3"),
        new_request(project=shop, title="Logo", description="Make it blue. Place 2"),
        new_note(project=shop, content="Lunch and dinner. Place 1", agreed_on=date(2026, 5, 4)),
    )
    return [first, second, third]


# The sources


@pytest.mark.parametrize("number", [1, 2], ids=["note", "request"])
def test_only_the_used_record_shows_with_exactly_its_fields(me, gemini, three, number):
    gemini.answers = [by_place, answer(answer=ANSWER_TEXT, used=[number])]

    response = ask(me)

    assert_result(response, "answered", [three[number - 1]], ANSWER_TEXT)


@pytest.mark.parametrize(
    ("used", "shown"),
    [
        pytest.param([3, 1], [1, 3], id="order of the search"),
        pytest.param([2, 2, 1, 2], [1, 2], id="duplicates"),
        pytest.param([0, 4, 6, -1, 2], [2], id="numbers that were not sent"),
        pytest.param([True, 1.0, "1", None, [1], {"1": 1}, 3], [3], id="not whole numbers"),
    ],
)
def test_only_numbers_that_were_sent_are_sources(me, gemini, three, used, shown):
    gemini.answers = [by_place, answer(answer=ANSWER_TEXT, used=used)]

    response = ask(me)

    assert_result(response, "answered", [three[number - 1] for number in shown], ANSWER_TEXT)


@pytest.mark.parametrize(
    "used", [[], [4], [0, 6], [True], [1.0], ["1"], [None], [[1]], 1, "1", None], ids=str
)
def test_answer_without_a_valid_number_shows_every_sent_record(me, gemini, three, used):
    gemini.answers = [by_place, answer(answer=ANSWER_TEXT, used=used)]

    response = ask(me)

    assert_result(response, "answered_without_sources", three, ANSWER_TEXT)


def test_only_the_best_5_are_sent_and_only_they_can_be_sources(me, session, gemini, shop):
    notes = [new_note(project=shop, content=f"Place {place}") for place in range(7, 0, -1)]
    best_first = save(session, *notes)[::-1]
    gemini.answers = [by_place, answer(answer=ANSWER_TEXT, used=[7, 6, 5])]

    response = ask(me)

    sent = sent_data(gemini.calls[1])["records"]
    assert [(record["number"], record["text"]) for record in sent] == [
        (place, f"Place {place}") for place in range(1, 6)
    ]
    assert_result(response, "answered", [best_first[4]], ANSWER_TEXT)


def test_data_that_the_model_invents_is_never_in_a_record(me, gemini, three):
    invented = {"id": 999, "number": 1, "title": "Invented title", "text": "Invented text"}
    gemini.answers = [
        by_place,
        answer(answer="See the Invented title.", used=[2], records=[invented], **invented),
    ]

    response = ask(me)

    assert_result(response, "answered", [three[1]], "See the Invented title.")


# The steps


def test_both_calls_get_the_question_and_the_records(me, session, gemini, three):
    gemini.answers = [by_place, answer()]

    ask(me, f" \n{QUESTION}\t ")

    embeddings_call, answer_call = gemini.calls
    question_text, *texts = sent_texts(embeddings_call)
    assert question_text == f"task: question answering | query: {QUESTION}"
    assert sorted(texts) == [
        f"{NAMES} | text: Delivery is free. Place 3",
        f"{NAMES} | text: Lunch and dinner. Place 1",
        f"{NAMES}, Logo | text: Make it blue. Place 2",
    ]
    data = sent_data(answer_call)
    assert data["question"] == QUESTION
    assert [record["text"] for record in data["records"]] == [record["text"] for record in three]
    assert len(all_rows(session)["embeddings"]) == 3


# These two time zones never have the same date, so one of them has another date than Python.
@pytest.mark.parametrize("zone", ["Etc/GMT-14", "Etc/GMT+12"])
def test_today_is_the_date_of_the_database(me, session, gemini, three, zone):
    session.execute(text(f"SET LOCAL TIME ZONE '{zone}'"))
    today = session.scalar(select(func.current_date()))
    gemini.answers = [by_place, answer()]

    ask(me)

    assert sent_data(gemini.calls[1])["today"] == str(today)


def test_nothing_found_shows_every_sent_record_and_no_text_of_the_model(me, gemini, three):
    gemini.answers = [by_place, answer(found=False, answer="I do not know.", used=[1])]

    assert_result(ask(me), "not_found", three)


def test_user_without_records_makes_no_call(me, session, gemini, other_freelancer):
    save(session, new_note(project=shop_of(user=other_freelancer)))

    # "ž" is two bytes, so this also proves that characters are counted and not bytes.
    for question in [QUESTION, "ž" * 500]:
        assert_result(ask(me, question), "not_found", [])

    assert gemini.calls == []


@pytest.fixture
def matching(session, shop):
    """More than 5 records with a word of the question. Returns the best 5 by words."""
    notes = [new_note(project=shop, content=f"The menu. Place {place}") for place in range(1, 7)]
    request = new_request(project=shop, title="Menu", description="The menu of the menu. Place 9")
    other = new_note(project=shop, content="Delivery is free. Place 1")
    *notes, request, _ = save(session, *notes, request, other)
    return [request, *notes[:4]]


def test_embeddings_call_fails(me, session, gemini, matching):
    gemini.answers = [httpx2.Response(500)]

    assert_result(ask(me), "unavailable", matching)

    assert len(gemini.calls) == 1  # so the model was not called
    assert all_rows(session)["embeddings"] == []


def test_without_a_key_there_is_only_the_word_search_and_no_call(
    me, gemini, matching, monkeypatch
):
    monkeypatch.setattr(settings, "gemini_api_key", SecretStr(""))

    assert_result(ask(me), "unavailable", matching)

    assert gemini.calls == []


def test_word_search_without_a_match_gives_an_empty_list(me, gemini, three):
    gemini.answers = [httpx2.Response(500)]

    assert_result(ask(me), "unavailable", [])


def test_answer_call_fails(me, session, gemini, shop):
    first, second, third = save(
        session,
        new_note(project=shop, content="Lunch and dinner. Place 1"),
        new_note(project=shop, content="Delivery is free. Place 2"),
        new_note(project=shop, content="The menu. Place 3"),
    )
    gemini.answers = [by_place, httpx2.Response(500)]

    response = ask(me)

    # Only the third one is found by words too, so these are the records of both searches.
    assert_result(response, "unavailable", [third, first, second])
    assert len(all_rows(session)["embeddings"]) == 3  # the next question needs no new ones


def every_vector_with(number):
    """An answer with this number, written as in the JSON, in each vector."""

    def write(request):
        vector = f'{{"values": [{number}{", 0.5" * 767}]}}'
        vectors = ", ".join([vector] * len(sent_texts(request)))
        return httpx2.Response(200, content=f'{{"embeddings": [{vectors}]}}')

    return write


NESTED = "[" * 200_000  # too deep for the JSON parser of Python


def failures(call):
    """What can go wrong in this call. New for each test, because a response is used only once."""
    both = {
        "no connection": httpx2.ConnectError("invented"),
        "too slow": httpx2.ReadTimeout("invented"),
        "wrong key": httpx2.Response(403),
        "used quota": httpx2.Response(429),
        "not JSON": httpx2.Response(200, content="invented"),
        "nested JSON": httpx2.Response(200, content=NESTED),
    }
    if call == "embeddings":
        return both | {
            "one vector for all": embeddings([0.5] * 768),
            "not a number": every_vector_with("NaN"),
            "infinite": every_vector_with("1e400"),
            "too large for the database": every_vector_with("1e39"),
            "too large for Python": every_vector_with("1" + "0" * 400),
        }
    return both | {
        "cut off": interaction("{}", status="incomplete"),
        "blank answer": answer(answer=" "),
        "nested JSON from the model": interaction(NESTED),
    }


@pytest.mark.parametrize("case", failures("embeddings"))
def test_problem_with_the_embeddings_is_never_a_server_error(me, gemini, matching, case):
    gemini.answers = [failures("embeddings")[case]]

    assert_result(ask(me), "unavailable", matching)


@pytest.mark.parametrize("case", failures("answer"))
def test_problem_with_the_answer_is_never_a_server_error(me, gemini, three, case):
    gemini.answers = [by_place, failures("answer")[case]]

    assert_result(ask(me), "unavailable", three)


def test_number_that_is_too_small_for_the_database_counts_as_zero(me, session, gemini, three):
    gemini.answers = [every_vector_with("1e-50"), answer()]

    assert ask(me).json()["status"] == "answered"

    assert {row.vector[0] for row in all_rows(session)["embeddings"]} == {0}


def test_question_records_and_answer_are_not_logged(me, gemini, three, caplog):
    caplog.set_level(logging.INFO)

    for answers in [
        [httpx2.Response(500)],
        [by_place, httpx2.Response(500)],
        [by_place, answer(answer=ANSWER_TEXT)],
    ]:
        gemini.answers = answers
        assert ask(me).status_code == 200

    assert "generativelanguage.googleapis.com" in caplog.text  # so the calls are in the log
    private = [QUESTION, "menu", "Nina", "Online shop", "Logo", ANSWER_TEXT, "euros"]
    private += [record["text"] for record in three]
    assert [words for words in private if words in caplog.text] == []


# A wrong question


@pytest.mark.parametrize("case", bad_texts(500) | {"null": None})
def test_bad_question_is_refused(me, gemini, three, case):
    body = {"question": (bad_texts(500) | {"null": None})[case]}

    # json.dumps can write an unpaired surrogate, and the test client cannot.
    headers = {"Content-Type": "application/json"}
    response = me.post(URL, content=json.dumps(body), headers=headers)

    assert response.status_code == 422
    assert [error["loc"] for error in response.json()["detail"]] == [["body", "question"]]
    assert gemini.calls == []


@pytest.mark.parametrize(
    ("body", "place"),
    [
        pytest.param({}, ["body", "question"], id="missing"),
        pytest.param({"question": f"{QUESTION} " * 30}, ["body", "question"], id="too long"),
        pytest.param({"question": QUESTION, "user_id": 1}, ["body"], id="unknown field"),
    ],
)
def test_refused_question_is_not_repeated(me, gemini, three, body, place):
    response = me.post(URL, json=body)

    assert response.status_code == 422
    assert [error["loc"] for error in response.json()["detail"]] == [place]
    assert "menu" not in response.text
    assert "user_id" not in response.text
    assert gemini.calls == []


# The limit of 50 questions in 24 hours


@pytest.fixture
def clock(monkeypatch):
    """A clock for the question limit that moves only when a test moves it."""
    clock = SimpleNamespace(now=1000.0)
    monkeypatch.setattr("app.question_limit.monotonic", lambda: clock.now)
    return clock


def fail(_):
    return httpx2.Response(500)


def ask_while_gemini_fails(me, gemini, times=1):
    """Return each status: "unavailable" if Gemini was called, or "limit_reached"."""
    gemini.answers = [fail] * times
    return [ask(me).json()["status"] for _ in range(times)]


def use_all_questions(user):
    assert all(question_limit.start_question(user.id) for _ in range(50))


def test_after_50_answers_there_is_only_the_word_search_and_no_call(me, gemini, matching):
    gemini.answers = [by_place, lambda _: answer()] * 50
    assert [ask(me).json()["status"] for _ in range(50)] == ["answered"] * 50
    assert len(gemini.calls) == 100  # two calls, but still one question

    # The merged order would be another one, because the request is far away by meaning.
    assert_result(ask(me), "limit_reached", matching)

    assert len(gemini.calls) == 100


def test_there_is_room_again_when_the_oldest_question_is_24_hours_old(me, gemini, three, clock):
    start = clock.now
    for minute in range(50):
        clock.now = start + minute * 60
        assert ask_while_gemini_fails(me, gemini) == ["unavailable"]

    # Refused questions do not count, so they do not make the wait longer.
    clock.now = start + 24 * 60 * 60 - 1
    assert ask_while_gemini_fails(me, gemini, times=10) == ["limit_reached"] * 10

    # Only the oldest question is gone now, so there is room for one more.
    clock.now = start + 24 * 60 * 60
    assert ask_while_gemini_fails(me, gemini, times=2) == ["unavailable", "limit_reached"]


def test_limit_of_one_user_does_not_affect_another(
    me, session, freelancer, other_freelancer, gemini, three
):
    save(session, new_note(project=shop_of(user=other_freelancer)))
    they = log_in_as(other_freelancer)
    use_all_questions(freelancer)

    assert ask_while_gemini_fails(me, gemini) == ["limit_reached"]
    assert ask_while_gemini_fails(they, gemini, times=51) == ["unavailable"] * 50 + [
        "limit_reached"
    ]


def test_question_counts_once_and_before_its_first_call(me, freelancer, gemini, three):
    counted = []

    def look(answer_of_gemini):
        def wait(request):
            counted.append(len(question_limit.questions[freelancer.id]))
            return answer_of_gemini(request)

        return wait

    for answers in [[fail], [by_place, fail], [by_place, lambda _: answer()]]:
        gemini.answers = [look(answer_of_gemini) for answer_of_gemini in answers]
        ask(me)

    assert counted == [1, 2, 2, 3, 3]
    assert len(question_limit.questions[freelancer.id]) == 3


def test_second_tries_after_503_are_still_one_question(me, freelancer, gemini, three):
    gemini.answers = [
        httpx2.Response(503),
        by_place,
        httpx2.Response(503),
        answer(answer=ANSWER_TEXT, used=[1]),
    ]

    assert_result(ask(me), "answered", [three[0]], ANSWER_TEXT)

    assert len(gemini.calls) == 4
    assert len(question_limit.questions[freelancer.id]) == 1


@pytest.mark.parametrize("used", [0, 50])
def test_question_without_a_call_does_not_count(
    me, session, freelancer, gemini, shop, monkeypatch, used
):
    if used:
        use_all_questions(freelancer)

    assert_result(ask(me), "not_found", [])  # no records yet
    assert ask(me, "").status_code == 422
    note = save(session, new_note(project=shop, content="The menu."))
    for bad_key in ["", "invented\nkey"]:
        monkeypatch.setattr(settings, "gemini_api_key", SecretStr(bad_key))
        assert_result(ask(me), "unavailable", note)

    assert len(question_limit.questions.get(freelancer.id, [])) == used
    assert gemini.calls == []


def test_old_questions_are_removed_for_all_users(clock):
    for user_id in [1, 2, 3]:
        question_limit.start_question(user_id)

    clock.now += 24 * 60 * 60
    question_limit.start_question(4)

    assert question_limit.questions == {4: [clock.now]}


def test_question_limit_does_not_follow_the_time_of_the_computer():
    assert question_limit.monotonic is time.monotonic


def test_counting_questions_is_safe_when_threads_interrupt_each_other():
    # Python now changes threads as often as it can. Without the lock, most rounds fail.
    normal_interval = sys.getswitchinterval()
    sys.setswitchinterval(1e-6)
    try:
        with ThreadPoolExecutor(20) as pool:
            for _ in range(100):
                question_limit.questions.clear()
                assert sum(pool.map(question_limit.start_question, [1] * 70)) == 50
    finally:
        sys.setswitchinterval(normal_interval)


# Ownership


@pytest.mark.parametrize(
    "case", ["answered", "no key", "limit reached", "embeddings fail", "answer fails"]
)
def test_only_own_records_even_if_another_freelancers_match_better(
    me, session, freelancer, other_freelancer, gemini, shop, monkeypatch, case
):
    # The others have the same names, more words of the question, and a closer meaning.
    others_shop = shop_of(user=other_freelancer)
    others = save(
        session,
        new_note(project=others_shop, content="Secret menu of the menu. Place 1"),
        new_request(project=others_shop, title="Menu", description="Secret menu. Place 2"),
    )
    own = save(
        session,
        new_note(project=shop, content="The menu. Place 3"),
        new_request(project=shop, title="Logo", description="Also on the menu. Place 4"),
    )
    they = log_in_as(other_freelancer)
    gemini.answers = {
        "answered": [by_place, answer(used=[1, 2, 3, 4, 5])],
        "no key": [],
        "limit reached": [],
        "embeddings fail": [httpx2.Response(500)],
        "answer fails": [by_place, httpx2.Response(500)],
    }[case]
    if case == "no key":
        monkeypatch.setattr(settings, "gemini_api_key", SecretStr(""))
    if case == "limit reached":
        use_all_questions(freelancer)

    response = ask(me)

    statuses = {"answered": "answered", "limit reached": "limit_reached"}
    assert response.json()["status"] == statuses.get(case, "unavailable")
    assert response.json()["records"] == own
    sent = "".join(json.dumps(json.loads(call.content)) for call in gemini.calls)
    assert "Secret" not in sent
    assert ("The menu. Place 3" in sent) is (case not in ("no key", "limit reached"))
    saved = {(row.note_id, row.request_id) for row in all_rows(session)["embeddings"]}
    has_embeddings = case in ("answered", "answer fails")
    assert saved == ({(own[0]["id"], None), (None, own[1]["id"])} if has_embeddings else set())

    # The other freelancer gets their own records for the same question.
    gemini.answers = [] if case == "no key" else [httpx2.Response(500)]
    assert ask(they).json()["records"] == others


# The tests below use real connections and commits, as the running app does.


@pytest.fixture
def saved(real_commits):
    """A project with a note and a request."""
    project = shop_of()
    new_note(project=project, content="The menu. Place 1")
    new_request(project=project, description="Add the summer dishes. Place 2")
    return save_for_real(project)


def test_no_connection_is_used_during_both_calls(saved, gemini):
    used = []

    def look(answer_of_gemini):
        def wait(request):
            used.append(engine.pool.checkedout())
            return answer_of_gemini(request)

        return wait

    gemini.answers = [look(by_place), look(lambda _: answer())]

    response = ask(log_in_as(saved.client.user))

    assert response.json()["status"] == "answered"
    # An open transaction would keep its connection.
    assert used == [0, 0]


@pytest.mark.parametrize("failing", ["embeddings", "answer"])
def test_note_and_request_can_be_saved_while_gemini_fails(saved, gemini, failing):
    user, [note], [request] = saved.client.user, saved.notes, saved.requests
    codes = []

    def save_and_fail(_):
        """Runs while the question waits for Gemini."""
        me = log_in_as(user)
        new_request_fields = {"title": "New title", "description": "New description"}
        for method, path, body in [
            ("POST", f"/api/projects/{saved.id}/notes", {"content": "New note"}),
            ("PATCH", f"/api/notes/{note.id}", {"content": "Changed note"}),
            ("POST", f"/api/projects/{saved.id}/requests", new_request_fields),
            ("PATCH", f"/api/requests/{request.id}", {"title": "Changed title"}),
        ]:
            codes.append(me.request(method, path, json=body).status_code)
        return httpx2.Response(500)

    gemini.answers = [save_and_fail] if failing == "embeddings" else [by_place, save_and_fail]
    calls = len(gemini.answers)

    response = ask(log_in_as(user))

    assert (response.status_code, response.json()["status"]) == (200, "unavailable")
    assert codes == [201, 200, 201, 200]
    assert len(gemini.calls) == calls  # saving a record calls nobody
    rows = saved_rows()
    assert {row.content for row in rows["notes"]} == {"New note", "Changed note"}
    assert {row.title for row in rows["requests"]} == {"New title", "Changed title"}


def test_many_questions_at_the_same_moment_never_pass_the_limit(saved, gemini):
    user = saved.client.user
    for _ in range(45):
        question_limit.start_question(user.id)
    gemini.answers = [fail] * 20
    all_are_ready = Barrier(20, timeout=10)

    def wait_and_ask(client):
        all_are_ready.wait()
        return ask(client).json()["status"]

    with ThreadPoolExecutor(20) as pool:
        statuses = list(pool.map(wait_and_ask, [log_in_as(user) for _ in range(20)]))

    assert sorted(statuses) == ["limit_reached"] * 15 + ["unavailable"] * 5
    assert len(gemini.calls) == 5
