"""Tests for the search of the Ask page. They call the service directly, without a route."""

from datetime import UTC, datetime

import pytest

from app.models import Note
from app.services.search import Record, by_words, own_records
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
    note = new_note(project=website, updated_at=datetime(2026, 5, 1, tzinfo=UTC))
    request = new_request(project=website, updated_at=datetime(2026, 5, 2, tzinfo=UTC))
    save(session, note, request, new_embedding(note=note, fingerprint="a" * 64, vector=[0.5, -2.0]))
    same = {
        "project": {"id": website.id, "name": website.name},
        "client": {"id": website.client.id, "name": website.client.name},
        "company": "Blue Fig Bistro",
        "word_score": 0,
    }
    of_note = {"changed_at": note.updated_at, "fingerprint": "a" * 64, "vector": [0.5, -2.0]}
    of_request = {"changed_at": request.updated_at, "fingerprint": None, "vector": None}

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
    same = {"company": None, "changed_at": None, "fingerprint": None, "vector": None}
    records = [
        Record(record_type, record_id, None, "Delivery", {}, {}, **same, word_score=0.1)
        for record_type in ["note", "request"]
        for record_id in [1, 2]
    ]

    assert by_words(records) == by_words(records[::-1]) == records
