"""Tests for the search of the Ask page. They call the service directly, without a route."""

from dataclasses import replace
from datetime import UTC, date, datetime

import pytest

from app.models import Note
from app.services.embeddings import fingerprint, without_outdated_vector
from app.services.search import (
    Record,
    by_meaning,
    by_words,
    merge,
    merged_scores,
    own_records,
    similarity,
)
from records import new_client, new_embedding, new_note, new_project, new_request
from test_requests import sent_queries

SYMBOLS = ["&", "|", "!", "'", ":", "\\", '"', "%", "*", "(", ")", "<->"]


@pytest.fixture
def website(session, freelancer):
    """A project of the freelancer."""
    website = new_project(client=new_client(user=freelancer))
    session.add(website)
    session.commit()
    return website


def save(session, *records):
    session.add_all(records)
    session.commit()


def key(record):
    """The type and id, because a note and a request can have the same id."""
    return "note" if isinstance(record, Note) else "request", record.id


def found(session, user, question):
    """The type and id of each record that matches by words, the best first."""
    return [(r.type, r.id) for r in by_words(own_records(session, user, question))]


def test_every_record_has_exactly_its_own_values(session, freelancer, website):
    website.client.company = "Blue Fig Bistro"
    note = new_note(
        project=website,
        agreed_on=date(2026, 4, 30),
        updated_at=datetime(2026, 5, 1, tzinfo=UTC),
    )
    request = new_request(
        project=website,
        status="in_progress",
        due_date=date(2026, 6, 15),
        updated_at=datetime(2026, 5, 2, tzinfo=UTC),
    )
    save(session, note, request, new_embedding(note=note, fingerprint="a" * 64, vector=[0.5, -2.0]))
    same = {
        "project": {"id": website.id, "name": website.name},
        "client": {"id": website.client.id, "name": website.client.name},
        "company": "Blue Fig Bistro",
        "word_score": 0,
    }
    of_note = {
        "agreed_on": date(2026, 4, 30),
        "status": None,
        "due_date": None,
        "changed_at": note.updated_at,
        "fingerprint": "a" * 64,
        "vector": [0.5, -2.0],
    }
    of_request = {
        "agreed_on": None,
        "status": "in_progress",
        "due_date": date(2026, 6, 15),
        "changed_at": request.updated_at,
        "fingerprint": None,
        "vector": None,
    }

    records = own_records(session, freelancer, "zebra")

    # Without a match, both are still in the list, with the score 0.
    assert sorted(records, key=lambda record: record.type) == [
        Record("note", note.id, None, note.content, **same, **of_note),
        Record("request", request.id, request.title, request.description, **same, **of_request),
    ]
    assert by_words(records) == []


def test_one_query_reads_everything_and_the_question_is_only_a_parameter(
    session, freelancer, website
):
    save(session, *[new(project=website) for new in [new_note, new_request] for _ in range(5)])
    session.refresh(freelancer)  # so its id is loaded before the queries are counted

    with sent_queries() as queries:
        records = own_records(session, freelancer, "zebra")

    assert len(records) == 10
    assert len(queries) == 1
    assert "zebra" not in queries[0]


@pytest.mark.parametrize(
    ("text", "question"),
    [
        ("We pay on Friday.", "Who pays?"),
        ("The client pays on Friday.", "When do they pay?"),
        ("The LOGO is blue.", "logo"),
        ("The logo is blue.", "LOGO"),
        ("Sastanak je u četvrtak.", "ČETVRTAK"),
        ("Sastanak je u ČETVRTAK.", "četvrtak"),
    ],
)
def test_word_form_and_capital_letters_do_not_matter(session, freelancer, website, text, question):
    note = new_note(project=website, content=text)
    save(session, note, new_note(project=website))

    assert found(session, freelancer, question) == [key(note)]


def test_one_matching_word_is_enough_and_more_matching_words_come_first(
    session, freelancer, website
):
    # Not saved in the right order, so the order cannot be right by chance.
    two, one, three, none = [
        new_note(project=website, content=content)
        for content in [
            "The price is not fixed.\n\nDelivery is on Monday.",
            "Delivery is on Monday.",
            "The delivery price is 5 euros.",
            "Parking is free.",
        ]
    ]
    save(session, two, one, three, none)

    notes = found(session, freelancer, "What is the delivery price in euros?")

    assert notes == [key(three), key(two), key(one)]


@pytest.mark.parametrize("question", ["opening", "holidays"], ids=["title", "description"])
def test_word_only_in_the_title_or_description_is_found(session, freelancer, website, question):
    request = new_request(
        project=website, title="Opening hours", description="Show the public holidays."
    )
    save(session, request, new_request(project=website))

    assert found(session, freelancer, question) == [key(request)]


@pytest.mark.parametrize("new_record", [new_note, new_request])
@pytest.mark.parametrize(
    "question", ["shop", "Nina", "Blue Fig"], ids=["project", "client", "company"]
)
def test_word_only_in_a_name_is_found(session, freelancer, website, new_record, question):
    nina = new_client(user=freelancer, name="Nina", company="Blue Fig Bistro")
    record = new_record(project=new_project(client=nina, name="Online shop"))
    save(session, record, new_record(project=website))

    assert found(session, freelancer, question) == [key(record)]


@pytest.mark.parametrize(
    "question", ["What is it about?", "the and for", "", " \n ", "🙂", "".join(SYMBOLS), *SYMBOLS]
)
def test_question_without_an_important_word_finds_nothing(session, freelancer, website, question):
    # The note has the whole question, so only the kind of its words decides.
    save(session, new_note(project=website, content=f"The menu. {question}"))

    assert found(session, freelancer, question) == []


@pytest.mark.parametrize("symbol", SYMBOLS)
def test_symbols_are_normal_characters(session, freelancer, website, symbol):
    menu = new_note(project=website, content="The menu is in euros.")
    logo = new_note(project=website, content="The logo is blue.")
    save(session, menu, logo)

    # With to_tsquery, which reads some symbols as operators, most of these would be an error.
    assert found(session, freelancer, f"{symbol}menu{symbol}") == [key(menu)]
    assert found(session, freelancer, f"menu {symbol} logo") == [key(menu), key(logo)]
    assert found(session, freelancer, f"{symbol}menu{symbol}logo") == [key(menu), key(logo)]


def test_star_does_not_find_the_beginning_of_a_word(session, freelancer, website):
    save(session, new_note(project=website, content="The logo is blue."))

    assert found(session, freelancer, "log:*") == []


def test_symbols_inside_a_web_address_stay_a_part_of_it(session, freelancer, website):
    address = "shop.example/menu?a='1'&b=2"
    other, same = [
        new_note(project=website, content=content)
        for content in ["The shop is at shop.example/start", f"The menu is at {address}"]
    ]
    save(session, other, same)

    # Both have the same host. Only the whole address, with its ' and &, puts the second one first.
    assert found(session, freelancer, address) == [key(same), key(other)]


def test_only_own_records_even_if_another_freelancers_match_better(
    session, freelancer, other_freelancer, website
):
    others_website = new_project(client=new_client(user=other_freelancer))
    own, others = [
        [
            new_note(project=project, content=text),
            new_request(project=project, title="Delivery", description=text),
        ]
        for project, text in [
            (website, "Delivery is on Monday."),
            (others_website, "The delivery price is 5 euros."),
        ]
    ]
    save(session, *own, *others)
    question = "What is the delivery price in euros?"

    own_found = own_records(session, freelancer, question)
    others_found = own_records(session, other_freelancer, question)

    # own_records also gives records that do not match, so this checks the whole list.
    assert {(r.type, r.id) for r in own_found} == {key(record) for record in own}
    assert {(r.type, r.id) for r in others_found} == {key(record) for record in others}
    assert min(r.word_score for r in others_found) > max(r.word_score for r in own_found) > 0


def test_equal_scores_always_give_the_same_order():
    records = [
        record(record_id, record_type, word_score=0.1)
        for record_type in ["note", "request"]
        for record_id in [1, 2]
    ]

    assert by_words(records) == by_words(records[::-1]) == records


# The tests below need no database. The vectors have two numbers instead of 768.


def record(record_id, record_type="note", vector=None, word_score=0):
    return Record(
        type=record_type,
        id=record_id,
        title=None,
        text="Delivery is free.",
        project={"id": 1, "name": "Online shop"},
        client={"id": 1, "name": "Nina"},
        company=None,
        agreed_on=None,
        status=None,
        due_date=None,
        changed_at=datetime(2026, 5, 1, tzinfo=UTC),
        word_score=word_score,
        fingerprint=None,
        vector=vector,
    )


def notes(*ids):
    return [record(record_id) for record_id in ids]


def ids(records):
    return [record.id for record in records]


@pytest.mark.parametrize(
    ("first", "second", "expected"),
    [
        ([1, 0], [2, 0], 1),  # the same direction, and the length does not matter
        ([1, 0], [4, 3], 0.8),  # 4 / (1 * 5)
        ([3, 4], [4, 3], 0.96),  # (12 + 12) / (5 * 5)
        ([1, 0], [0, 7], 0),  # a right angle
        ([1, 0], [-3, 0], -1),  # the opposite direction
    ],
)
def test_cosine_similarity(first, second, expected):
    assert similarity(first, second) == pytest.approx(expected)
    assert similarity(second, first) == pytest.approx(expected)


def test_by_meaning_puts_the_most_similar_record_first():
    records = [
        record(1, vector=[-1, 0]),  # -1
        record(2, vector=[30, 40]),  # 0.6, although it has the longest vector
        record(3, vector=[2, 0]),  # 1
        record(4, vector=[0, 5]),  # 0
        record(5, vector=[4, 3]),  # 0.8
        record(6, vector=None),  # not in the list
    ]

    assert ids(by_meaning(records, [1, 0])) == [3, 5, 2, 4, 1]


def test_vector_with_only_zeros_is_similar_to_nothing():
    assert similarity([0, 0], [1, 0]) == similarity([1, 0], [0, 0]) == 0
    assert similarity([0, 0], [0, 0]) == 0

    records = [record(1, vector=[-1, 0]), record(2, vector=[0, 0]), record(3, vector=[1, 0])]
    assert ids(by_meaning(records, [1, 0])) == [3, 2, 1]
    assert ids(by_meaning(records, [0, 0])) == [1, 2, 3]


def test_equal_similarity_always_gives_the_same_order():
    records = [
        record(record_id, record_type, vector=[4, 3])
        for record_type in ["note", "request"]
        for record_id in [1, 2]
    ]

    assert by_meaning(records, [1, 0]) == by_meaning(records[::-1], [1, 0]) == records


def test_merged_score_adds_one_part_from_each_list():
    # The note and the request have the same id, but they are two records.
    note, request, other = record(1), record(1, "request"), record(2)

    assert merged_scores([note, request], [other, note]) == {
        ("note", 1): 1 / 61 + 1 / 62,
        ("request", 1): 1 / 62,
        ("note", 2): 1 / 61,
    }


def test_record_that_is_good_in_both_lists_wins_over_the_first_of_one_list():
    meaning = notes(1, 2, 3)
    words = notes(4, 5, 3)

    # Note 3 has 2/63 = 0.032. Notes 1 and 4 have 1/61 = 0.016, and notes 2 and 5 have 1/62.
    assert ids(merge(meaning, words)) == [3, 1, 4, 2, 5]


def test_with_equal_scores_the_better_place_by_meaning_decides():
    # Both have 1/61 + 1/62. The lower id and the order by words would put note 1 first.
    assert ids(merge(notes(2, 1), notes(1, 2))) == [2, 1]
    # Each has 1/61, and note 1 has no place by meaning.
    assert ids(merge(notes(2), notes(1))) == [2, 1]


def test_only_the_best_20_of_each_list_count():
    meaning = notes(*range(1, 20))
    words = notes(*range(101, 120))
    twentieth, last = notes(200, 300)

    # In place 20 of both lists, a note has 2/80 = 0.025, more than 1/61 = 0.016.
    # In place 21 it would have 2/81 = 0.0247, so without the limit it would be second.
    best = merge([*meaning, twentieth, last], [*words, twentieth, last])

    assert ids(best) == [200, 1, 101, 2, 102]


def test_fewer_than_5_records():
    assert merge([], []) == []
    assert ids(merge(notes(1, 2), notes(2, 3))) == [2, 1, 3]  # each record only once


def test_one_empty_list_keeps_the_order_of_the_other():
    six = notes(6, 5, 4, 3, 2, 1)

    assert ids(merge(six, [])) == [6, 5, 4, 3, 2]  # no match by words
    assert ids(merge([], six)) == [6, 5, 4, 3, 2]  # no embeddings


def test_outdated_embedding_is_not_used_but_the_record_is_found_by_words():
    current = record(1, vector=[0, 1])
    current = replace(current, fingerprint=fingerprint(current))
    # The same direction as the question, so it would be the first one by meaning.
    outdated = replace(record(2, vector=[1, 0], word_score=0.1), fingerprint="a" * 64)

    records = [without_outdated_vector(each) for each in [current, outdated]]
    meaning, words = by_meaning(records, [1, 0]), by_words(records)

    assert ids(meaning) == [1]
    assert ids(words) == [2]
    assert ids(merge(meaning, words)) == [1, 2]
