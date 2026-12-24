"""Tests for the request routes. Calls to another freelancer's request are in test_ownership.py.

"Request" means a change request from a client, not an HTTP request.
"""

import json
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from datetime import datetime, timedelta

import pytest
from sqlalchemy import event, func, select, text, update
from sqlalchemy.orm import Session

from app.database import engine
from app.models import Client, Project, Request, Tag, request_tags
from helpers import (
    BAD_IDS,
    all_rows,
    bad_texts,
    call_during_delete,
    delete_after_commit,
    log_in_as,
    save_for_real,
    wait_until_blocked_by,
)
from records import new_client, new_client_with_records, new_project, new_request, new_tag
from test_ownership import whole_answer

URL = "/api/requests"
NEW = {"title": "Change the menu", "description": "Add the summer dishes."}
FULL = {
    "title": "Fix the menu",
    "description": "It does not open.\n\nOnly on phones.",
    "status": "in_progress",
    "priority": "high",
    "due_date": "2126-03-01",  # far away, so only the tests about overdue have late requests
}
NOT_FOUND = {"detail": "Request not found."}
TAG_NOT_FOUND = {"detail": "Tag not found."}

STATUSES = ["open", "in_progress", "done"]
PRIORITIES = ["low", "medium", "high"]
BAD_VALUES = {
    "title": bad_texts(200) | {"null": None},
    "description": bad_texts(5000) | {"null": None},
    "status": {"unknown": "late", "overdue": "overdue", "capital letter": "Open", "null": None},
    "priority": {"unknown": "urgent", "capital letter": "High", "null": None},
    "due_date": {"blank": "", "not a date": "tomorrow", "missing day": "2026-02-30"},
    "tag_ids": {"not a list": 1, "null": None},
}


def requests_of(project):
    """The address for the requests of this project."""
    return f"/api/projects/{project.id}/requests"


def create(me, project, **values):
    return me.post(requests_of(project), json=NEW | values).json()


def save_tags(session, user, *names):
    tags = [new_tag(user=user, name=name) for name in names]
    session.add_all(tags)
    session.commit()
    return tags


def place(request):
    """The sort key of every list: not done first, then the earliest due date, then the id."""
    due_date = request["due_date"]
    # Two requests without a due date are equal up to the id, so None is never compared with text.
    return request["status"] == "done", due_date is None, due_date, request["id"]


def in_answer(*tags):
    """These tags as they are in the answer for a request."""
    return [{"id": tag.id, "name": tag.name} for tag in tags]


@pytest.fixture
def website(session, freelancer):
    """A project of the freelancer."""
    website = new_project(client=new_client(user=freelancer))
    session.add(website)
    session.commit()
    return website


@pytest.fixture(params=["POST", "PATCH"])
def send(request, me, website):
    """Sends a body to create a request, and in a second test to change one."""
    if request.param == "POST":
        url = requests_of(website)
    else:
        url = f"{URL}/{create(me, website)['id']}"

    def send(body):
        # json.dumps can write an unpaired surrogate, and the test client cannot.
        content = body if isinstance(body, bytes) else json.dumps(body)
        headers = {"Content-Type": "application/json"}
        return me.request(request.param, url, content=content, headers=headers)

    return send


def test_create_saves_the_request_and_returns_exactly_its_fields(me, session, freelancer, website):
    [bug] = save_tags(session, freelancer, "Bug")

    response = me.post(requests_of(website), json=FULL | {"tag_ids": [bug.id]})

    assert response.status_code == 201
    request = session.scalars(select(Request)).one()
    assert request.project_id == website.id
    assert {field: str(getattr(request, field)) for field in FULL} == FULL
    body = response.json()
    body["created_at"] = datetime.fromisoformat(body["created_at"])
    assert body == FULL | {
        "id": request.id,
        "project_id": website.id,
        "overdue": False,
        "tags": in_answer(bug),
        "created_at": request.created_at,
    }


def test_only_the_title_and_description_are_required(me, website):
    created = create(me, website)
    defaults = {"status": "open", "priority": "medium", "due_date": None, "tags": []}
    assert {field: created[field] for field in defaults} == defaults

    response = me.post(requests_of(website), json={"status": "open"})

    assert response.status_code == 422
    errors = [error["loc"] for error in response.json()["detail"]]
    assert errors == [["body", "title"], ["body", "description"]]


@pytest.mark.parametrize(
    ("field", "value"),
    [("status", value) for value in STATUSES] + [("priority", value) for value in PRIORITIES],
)
def test_every_status_and_priority_is_accepted(send, field, value):
    response = send(NEW | {field: value})

    assert response.is_success
    assert response.json()[field] == value


def test_read_and_list_return_the_same_fields(me, session, freelancer, website):
    tags = save_tags(session, freelancer, "Bug", "Design")
    assert me.get(requests_of(website)).json() == []
    created = create(me, website, **FULL, tag_ids=[tag.id for tag in tags])

    one, all_requests = me.get(f"{URL}/{created['id']}"), me.get(requests_of(website))

    assert (one.status_code, one.json()) == (200, created)
    assert (all_requests.status_code, all_requests.json()) == (200, [created])


def test_list_shows_only_the_requests_of_that_project(me, session, website):
    shop = new_project(client=website.client, name="Demo shop")
    session.add(shop)
    session.commit()
    website_request, shop_request = create(me, website), create(me, shop)

    assert me.get(requests_of(website)).json() == [website_request]
    assert me.get(requests_of(shop)).json() == [shop_request]


def test_list_shows_not_done_first_then_the_earliest_due_date_and_then_the_id(me, website):
    # A few equal requests are in the right order by chance, so this needs many.
    created = [
        create(me, website, status=status, due_date=due_date)
        for due_date in [None, "2126-03-02", "2126-03-01"] * 5
        for status in STATUSES
    ]

    requests = me.get(requests_of(website)).json()

    assert requests == sorted(created, key=place)


def test_list_needs_no_extra_query_for_each_request(me, session, freelancer, website):
    tag_ids = [tag.id for tag in save_tags(session, freelancer, "Bug", "Design")]
    counts = []

    for number_of_requests in [1, 10]:
        while len(me.get(requests_of(website)).json()) < number_of_requests:
            create(me, website, tag_ids=tag_ids)
        with sent_queries() as queries:
            me.get(requests_of(website))
        counts.append(len(queries))

    assert counts[0] == counts[1] > 0


@contextmanager
def sent_queries():
    """Gives a list with every SQL statement that is sent to the database."""
    queries = []

    def remember(_connection, _cursor, statement, *_):
        queries.append(statement)

    event.listen(engine, "before_cursor_execute", remember)
    try:
        yield queries
    finally:
        event.remove(engine, "before_cursor_execute", remember)


def test_list_of_all_shows_the_requests_of_every_project_in_the_same_order(me, session, freelancer):
    assert me.get(URL).json() == []
    bistro, dentist = [new_client(user=freelancer, name=name) for name in ["Bistro", "Dentist"]]
    # Bistro has two projects, so at least one of them has another id than its client.
    projects = [
        new_project(client=client, name=name)
        for client, name in [(bistro, "Website"), (bistro, "Booking"), (dentist, "Website")]
    ]
    session.add_all(projects)
    [bug] = save_tags(session, freelancer, "Bug")
    parents = {
        project.id: {
            "project": {"id": project.id, "name": project.name},
            "client": {"id": project.client.id, "name": project.client.name},
        }
        for project in projects
    }
    created = [
        create(me, project, status=status, due_date=due_date, tag_ids=[bug.id]) | parents[project.id]
        for due_date in [None, "2126-03-02", "2126-03-01"] * 2
        for project in projects
        for status in STATUSES
    ]

    response = me.get(URL)

    assert response.status_code == 200
    assert response.json() == sorted(created, key=place)


@pytest.fixture
def every_case(session, freelancer, other_freelancer):
    """Save requests with every status and kind of due date, the same for both freelancers.

    Gives the values of the own requests that decide about the filters and the order.
    """
    today = session.scalar(select(func.current_date()))
    cases = [(status, days) for days in [None, 1, 0, -1] for status in STATUSES]
    projects = [new_project(client=new_client(user=u)) for u in (freelancer, other_freelancer)]
    own, others = [
        [
            new_request(
                project=project,
                status=status,
                due_date=None if days is None else today + timedelta(days=days),
            )
            for status, days in cases
        ]
        for project in projects
    ]
    session.add_all(own + others)
    session.commit()
    return [
        {
            "id": request.id,
            "status": status,
            "due_date": request.due_date,
            "overdue": days == -1 and status != "done",
        }
        for request, (status, days) in zip(own, cases, strict=True)
    ]


@pytest.mark.parametrize("overdue", [None, True, False])
@pytest.mark.parametrize(
    "statuses",
    [[], *[[status] for status in STATUSES], ["open", "in_progress"], ["done", "open"], STATUSES],
    ids=lambda statuses: "+".join(statuses) or "every status",
)
def test_filters_work_alone_and_together_and_show_only_own_requests(
    me, every_case, statuses, overdue
):
    filters = {"status": statuses} | ({} if overdue is None else {"overdue": overdue})

    response = me.get(URL, params=filters)

    assert response.status_code == 200
    assert [request["id"] for request in response.json()] == [
        request["id"]
        for request in sorted(every_case, key=place)
        if (not statuses or request["status"] in statuses)
        and (overdue is None or request["overdue"] is overdue)
    ]


def test_overdue_true_and_false_together_give_the_whole_list(me, every_case):
    late, not_late = [me.get(URL, params={"overdue": value}).json() for value in [True, False]]

    assert [request["status"] for request in late] == ["open", "in_progress"]
    assert {request["status"] for request in not_late} == set(STATUSES)
    assert None in {request["due_date"] for request in not_late}
    assert len(late + not_late) == len(every_case)
    assert sorted(late + not_late, key=place) == me.get(URL).json()


@pytest.mark.parametrize(
    ("query", "place_of_error"),
    [
        ("status=late", ["status", 0]),
        ("status=overdue", ["status", 0]),  # overdue is a filter of its own, not a status
        ("status=Open", ["status", 0]),
        ("status=", ["status", 0]),
        ("status=open&status=late", ["status", 1]),
        ("status=open&overdue=late", ["overdue"]),
        ("overdue=", ["overdue"]),
        ("overdue=null", ["overdue"]),
    ],
)
def test_bad_filter_is_refused(me, query, place_of_error):
    response = me.get(f"{URL}?{query}")

    assert response.status_code == 422
    errors = [error["loc"] for error in response.json()["detail"]]
    assert errors == [["query", *place_of_error]]


def test_list_of_all_needs_no_extra_query_for_each_request(me, session, freelancer):
    [bug] = save_tags(session, freelancer, "Bug")
    counts = []

    for number_of_requests in [1, 10]:
        # Each request has its own project and client, because one that is loaded is not read again.
        while len(me.get(URL).json()) < number_of_requests:
            project = new_project(client=new_client(user=freelancer))
            session.add(new_request(project=project, tags=[bug]))
            session.commit()
        session.expire_all()
        with sent_queries() as queries:
            me.get(URL)
        counts.append(len(queries))

    assert counts[0] == counts[1] > 0


@pytest.mark.parametrize("status", STATUSES)
@pytest.mark.parametrize(
    "days",
    [
        pytest.param(-1, id="yesterday"),
        pytest.param(0, id="today"),
        pytest.param(1, id="tomorrow"),
        pytest.param(None, id="no due date"),
    ],
)
def test_overdue_means_a_due_date_before_today_and_not_done(
    send, me, session, website, status, days
):
    today = session.scalar(select(func.current_date()))
    due_date = None if days is None else str(today + timedelta(days=days))

    response = send(NEW | {"status": status, "due_date": due_date})

    assert response.is_success
    assert response.json()["overdue"] is (days == -1 and status != "done")
    assert me.get(requests_of(website)).json() == [response.json()]


# These two time zones never have the same date, so one of them has another date than Python.
@pytest.mark.parametrize("zone", ["Etc/GMT-14", "Etc/GMT+12"])
def test_overdue_uses_the_date_of_the_database(me, session, website, zone):
    session.execute(text(f"SET LOCAL TIME ZONE '{zone}'"))
    today = session.scalar(select(func.current_date()))
    yesterday = today - timedelta(days=1)

    created = [create(me, website, due_date=str(day)) for day in [yesterday, today]]

    assert [request["overdue"] for request in created] == [True, False]
    for request in created:
        same = me.get(URL, params={"overdue": request["overdue"]}).json()
        assert [found["id"] for found in same] == [request["id"]]


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("title", "New title"),
        ("description", "New description"),
        ("status", "done"),
        ("priority", "low"),
        ("due_date", "2126-04-01"),
        ("due_date", None),
    ],
)
def test_patch_changes_only_the_sent_field(me, session, freelancer, website, field, value):
    [bug] = save_tags(session, freelancer, "Bug")
    created = create(me, website, **FULL, tag_ids=[bug.id])
    url = f"{URL}/{created['id']}"

    response = me.patch(url, json={field: value})

    assert response.status_code == 200
    assert response.json() == created | {field: value}
    assert me.get(url).json() == created | {field: value}


def test_empty_patch_changes_nothing(me, session, freelancer, website):
    [bug] = save_tags(session, freelancer, "Bug")
    created = create(me, website, **FULL, tag_ids=[bug.id])
    before = all_rows(session)

    response = me.patch(f"{URL}/{created['id']}", json={})

    assert (response.status_code, response.json()) == (200, created)
    assert all_rows(session) == before


def test_text_is_trimmed(send, session):
    response = send({field: f" \n{value}\t " for field, value in NEW.items()})

    assert response.is_success
    assert response.json().items() >= NEW.items()
    request = session.scalars(select(Request)).one()
    assert {field: getattr(request, field) for field in NEW} == NEW


# "ž" is two bytes, so this also proves that characters are counted and not bytes.
@pytest.mark.parametrize(("field", "length"), [("title", 200), ("description", 5000)])
def test_longest_value_is_accepted(send, field, length):
    response = send(NEW | {field: "ž" * length})

    assert response.is_success
    assert response.json()[field] == "ž" * length


@pytest.mark.parametrize(
    ("field", "case"), [(field, case) for field, cases in BAD_VALUES.items() for case in cases]
)
def test_bad_value_is_refused(send, session, field, case):
    before = all_rows(session)

    response = send(FULL | {field: BAD_VALUES[field][case]})

    assert response.status_code == 422
    assert [error["loc"] for error in response.json()["detail"]] == [["body", field]]
    assert all_rows(session) == before


# Overdue is calculated, and the project is only in the address, so a request cannot move.
@pytest.mark.parametrize("field", ["invented_field", "overdue", "project_id", "user_id"])
def test_unknown_field_is_refused_without_repeating_its_name(send, session, field):
    before = all_rows(session)

    response = send(FULL | {field: 1})

    assert response.status_code == 422
    assert [error["loc"] for error in response.json()["detail"]] == [["body"]]
    assert field not in response.text
    assert all_rows(session) == before


def test_body_that_is_not_utf_8_gives_400(send, session):
    before = all_rows(session)

    response = send(b'{"title": "\xff"}')

    assert response.status_code == 400
    assert response.json() == {"detail": "There was an error parsing the body"}
    assert all_rows(session) == before


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("GET", "/api/projects/{project_id}/requests"),
        ("POST", "/api/projects/{project_id}/requests"),
        ("GET", "/api/requests/{request_id}"),
        ("PATCH", "/api/requests/{request_id}"),
        ("DELETE", "/api/requests/{request_id}"),
    ],
)
@pytest.mark.parametrize("case", BAD_IDS)
def test_bad_id_is_refused(me, method, path, case):
    name = "project_id" if "project_id" in path else "request_id"

    response = me.request(method, path.format(**{name: BAD_IDS[case]}), json=NEW)

    assert response.status_code == 422
    assert [error["loc"] for error in response.json()["detail"]] == [["path", name]]


def test_tags_are_saved_and_shown_from_a_to_z(send, session, freelancer):
    # As for the list of tags, only the wide "ｚ" shows that capital letters do not count.
    tags = save_tags(session, freelancer, "ｚebra", "Zebra", "apple", "Banana")

    response = send(NEW | {"tag_ids": [tag.id for tag in tags]})

    assert response.is_success
    assert response.json()["tags"] == in_answer(*sorted(tags, key=lambda tag: tag.name.lower()))
    assert {link.tag_id for link in all_rows(session)["request_tags"]} == {tag.id for tag in tags}


def test_patch_replaces_or_removes_all_tags_of_only_this_request(me, session, freelancer, website):
    bug, design, menu = save_tags(session, freelancer, "Bug", "Design", "Menu")
    created, other = [create(me, website, tag_ids=[bug.id, design.id]) for _ in range(2)]
    url = f"{URL}/{created['id']}"

    for tags in [[design, menu], []]:
        response = me.patch(url, json={"tag_ids": [tag.id for tag in tags]})

        assert response.status_code == 200
        assert response.json() == created | {"tags": in_answer(*tags)}
        links = [(created["id"], tag.id) for tag in tags]
        links += [(other["id"], tag.id) for tag in [bug, design]]
        assert sorted(all_rows(session)["request_tags"]) == sorted(links)


def test_same_tag_twice_counts_once(send, session, freelancer):
    bug, design = save_tags(session, freelancer, "Bug", "Design")

    response = send(NEW | {"tag_ids": [bug.id, design.id, bug.id]})

    assert response.is_success
    assert response.json()["tags"] == in_answer(bug, design)
    assert len(all_rows(session)["request_tags"]) == 2


@pytest.mark.parametrize("equal", [False, True], ids=["different ids", "the same id"])
def test_50_tag_ids_are_accepted_and_51_are_refused(send, session, freelancer, equal):
    tags = save_tags(session, freelancer, *[f"Tag {number:02}" for number in range(51)])
    tag_ids = [tags[0].id] * 51 if equal else [tag.id for tag in tags]
    before = all_rows(session)

    refused = send(NEW | {"tag_ids": tag_ids})

    assert refused.status_code == 422
    assert [error["loc"] for error in refused.json()["detail"]] == [["body", "tag_ids"]]
    assert all_rows(session) == before
    accepted = send(NEW | {"tag_ids": tag_ids[:50]})
    assert accepted.is_success
    assert len(accepted.json()["tags"]) == (1 if equal else 50)


@pytest.mark.parametrize("tag_id", [0, -1, 2147483648, "abc", None])
def test_bad_tag_id_is_refused(send, session, tag_id):
    before = all_rows(session)

    response = send(FULL | {"tag_ids": [tag_id]})

    assert response.status_code == 422
    assert [error["loc"] for error in response.json()["detail"]] == [["body", "tag_ids", 0]]
    assert all_rows(session) == before


def test_another_freelancers_tag_looks_like_a_missing_one(
    send, session, freelancer, other_freelancer
):
    [own_tag], [others_tag] = [save_tags(session, u, "Bug") for u in (freelancer, other_freelancer)]
    own_id, others_id = own_tag.id, others_tag.id
    before = all_rows(session)

    others = send(FULL | {"tag_ids": [own_id, others_id]})
    after_others = all_rows(session)
    missing = send(FULL | {"tag_ids": [own_id, 2147483647]})
    after_missing = all_rows(session)

    assert (others.status_code, others.json()) == (404, TAG_NOT_FOUND)
    assert whole_answer(others) == whole_answer(missing)
    assert after_others == before
    assert after_missing == before
    # The same call works with only the own tag, so only the second tag made the difference.
    assert send(FULL | {"tag_ids": [own_id]}).is_success


def test_delete_removes_the_request_and_its_links_and_nothing_else(
    me, session, freelancer, other_freelancer
):
    tag, other_tag = new_tag(user=freelancer), new_tag(user=other_freelancer)
    client = new_client_with_records(freelancer, tag)
    session.add_all([client, new_client_with_records(other_freelancer, other_tag)])
    session.commit()
    before = all_rows(session)
    request = new_request(project=client.projects[0], tags=[tag])
    session.add(request)
    session.commit()
    url = f"{URL}/{request.id}"
    added = {table for table, rows in all_rows(session).items() if len(rows) > len(before[table])}
    assert added == {"requests", "request_tags"}

    response = me.delete(url)

    assert (response.status_code, response.content) == (204, b"")
    assert all_rows(session) == before
    again = me.delete(url)
    assert (again.status_code, again.json()) == (404, NOT_FOUND)


# The tests below use two connections and real commits. Every wait has a time limit: in the
# helpers, in the timeout of the pool, and for PostgreSQL in the lock_timeout of conftest.py.


def save_request_and_tag(linked):
    """Save a request and a tag of the same freelancer, and return both."""
    tag = new_tag()
    project = new_project(client=new_client(user=tag.user))
    request = save_for_real(new_request(project=project, tags=[tag] if linked else []))
    if not linked:
        save_for_real(tag)
    return request, tag


def saved_rows():
    with Session(engine) as session:
        return all_rows(session)


@pytest.mark.parametrize("method", ["PATCH", "DELETE"])
def test_request_that_is_deleted_while_a_call_waits_gives_404(real_commits, method):
    request = save_for_real(new_request())
    me = log_in_as(request.project.client.user)

    response = call_during_delete(
        lambda: me.request(method, f"{URL}/{request.id}", json={"title": "Changed"}), request
    )

    assert (response.status_code, response.json()) == (404, NOT_FOUND)


def test_project_that_is_deleted_while_a_request_is_created_gives_404(real_commits):
    project = save_for_real(new_project())
    me = log_in_as(project.client.user)

    response = call_during_delete(lambda: me.post(requests_of(project), json=FULL), project)

    assert (response.status_code, response.json()) == (404, {"detail": "Project not found."})
    assert saved_rows()["requests"] == []


@pytest.mark.parametrize("method", ["POST", "PATCH"])
def test_tag_that_is_deleted_while_it_is_being_linked_gives_404(real_commits, method):
    request, tag = save_request_and_tag(linked=False)
    me = log_in_as(tag.user)
    url = requests_of(request.project) if method == "POST" else f"{URL}/{request.id}"
    before = saved_rows()

    response = call_during_delete(
        lambda: me.request(method, url, json=FULL | {"tag_ids": [tag.id]}), tag
    )

    assert (response.status_code, response.json()) == (404, TAG_NOT_FOUND)
    assert saved_rows() == before | {"tags": []}


def test_tag_that_is_deleted_while_a_patch_removes_it_is_no_error(real_commits):
    request, tag = save_request_and_tag(linked=True)
    me = log_in_as(tag.user)

    response = call_during_delete(
        lambda: me.patch(f"{URL}/{request.id}", json={"tag_ids": []}), tag
    )

    assert (response.status_code, response.json()["tags"]) == (200, [])
    assert saved_rows()["request_tags"] == []


def test_request_that_is_deleted_while_one_of_its_tags_is_deleted_gives_204(real_commits):
    request, tag = save_request_and_tag(linked=True)
    me = log_in_as(tag.user)

    response = call_during_delete(lambda: me.delete(f"{URL}/{request.id}"), tag)

    assert (response.status_code, response.content) == (204, b"")
    rows = saved_rows()
    assert (rows["requests"], rows["request_tags"]) == ([], [])


def test_two_calls_that_add_the_same_tag_at_the_same_moment(real_commits):
    request, tag = save_request_and_tag(linked=False)

    def add_tag(_):
        return log_in_as(tag.user).patch(f"{URL}/{request.id}", json={"tag_ids": [tag.id]})

    with first_commit_waits_for_another_call(), ThreadPoolExecutor(2) as pool:
        responses = list(pool.map(add_tag, range(2), timeout=15))

    assert [response.status_code for response in responses] == [200, 200]
    assert [response.json()["tags"] for response in responses] == [in_answer(tag)] * 2
    assert saved_rows()["request_tags"] == [(request.id, tag.id)]


@contextmanager
def first_commit_waits_for_another_call():
    """The first call that wants to commit waits until another call is blocked by it."""
    waited = []

    def wait(session):
        if not waited:
            waited.append(True)
            wait_until_blocked_by(session.connection())

    event.listen(Session, "before_commit", wait)
    try:
        yield
    finally:
        event.remove(Session, "before_commit", wait)


def test_tags_are_locked_in_the_order_of_their_ids_and_before_their_links(real_commits):
    # Otherwise two calls could each hold a tag or a link that the other one needs.
    request, first = save_request_and_tag(linked=True)
    second = save_for_real(new_tag(user_id=first.user_id, name="Design"))
    me = log_in_as(first.user)
    with engine.begin() as connection:
        # A changed row moves to the end of the table, so the table has another order than the ids.
        connection.execute(update(Tag).where(Tag.id == first.id).values(name="Menu"))

    with ThreadPoolExecutor(1) as pool, engine.connect() as connection:
        connection.execute(select(Tag).where(Tag.id == first.id).with_for_update())
        body = {"tag_ids": [second.id, first.id]}
        answer = pool.submit(lambda: me.patch(f"{URL}/{request.id}", json=body))
        wait_until_blocked_by(connection)
        free_tags, free_links = [
            connection.execute(select(table).with_for_update(skip_locked=True)).all()
            for table in (Tag.id, request_tags)
        ]
        connection.commit()
        response = answer.result(timeout=10)

    # While the call waited for the first tag, it had not locked the second one or the link.
    assert set(free_tags) == {(first.id,), (second.id,)}
    assert free_links == [(request.id, first.id)]
    assert response.status_code == 200


@pytest.mark.parametrize("method", ["PATCH", "DELETE"])
def test_call_for_a_request_does_not_wait_for_its_project_or_client(real_commits, method):
    request = save_for_real(new_request())
    me = log_in_as(request.project.client.user)

    with engine.begin() as connection:
        connection.execute(select(Client).with_for_update())
        connection.execute(select(Project).with_for_update())
        response = me.request(method, f"{URL}/{request.id}", json={"title": "Changed"})

    assert response.is_success


@pytest.mark.parametrize(("method", "code"), [("POST", 201), ("PATCH", 200)])
def test_request_that_is_deleted_right_after_it_was_saved_is_still_returned(
    real_commits, method, code
):
    request, tag = save_request_and_tag(linked=False)
    me = log_in_as(tag.user)
    url = requests_of(request.project) if method == "POST" else f"{URL}/{request.id}"

    with delete_after_commit(Request) as deleted:
        response = me.request(method, url, json=FULL | {"tag_ids": [tag.id]})

    assert deleted == [2 if method == "POST" else 1]  # so the request was saved, and is gone
    assert response.status_code == code
    body = response.json()
    assert body.keys() == {*FULL, "id", "project_id", "overdue", "tags", "created_at"}
    assert body.items() >= (FULL | {"project_id": request.project_id}).items()
    assert body["tags"] == in_answer(tag)
