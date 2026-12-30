"""Tests for the MCP tools, in memory. The login over HTTP is in test_mcp_login.py.

Every tool needs an entry in TOOLS, and in WITH_ID if it takes the id of a record.
The entries decide which ownership tests it gets.
"""

from contextlib import nullcontext
from datetime import date

import anyio
import pytest
from mcp import Client
from mcp.server.auth.provider import AccessToken

from app.database import engine
from app.mcp.tools import server
from app.services import projects
from helpers import BAD_IDS, all_rows, bad_texts, log_in_as, save_for_real
from records import new_client, new_note, new_project, new_request, new_user
from test_ownership import owners, save_records
from test_requests import BAD_VALUES as BAD_FIELDS
from test_requests import FULL, NEW

# Each tool, with arguments that are valid for the owner. A test with records sets the real id.
TOOLS = {
    "list_projects": {},
    "list_requests": {},
    "search_notes": {"words": "menu"},
    "create_request": {"project_id": 1, "request": NEW},
    "update_request": {"request_id": 1, "changes": {"title": "Changed"}},
}
READ_ONLY = ["list_projects", "list_requests", "search_notes"]
WITH_ID = {
    "list_requests": "project_id",
    "search_notes": "project_id",
    "create_request": "project_id",
    "update_request": "request_id",
}

BAD_VALUES = {
    ("list_requests", "status"): {
        "unknown": ["late"],
        "overdue": ["overdue"],
        "capital letter": ["Open"],
        "one wrong": ["open", "late"],
        "not a list": "open",
        "null": None,
    },
    ("list_requests", "overdue"): {"not true or false": "late"},
    ("list_requests", "project_id"): BAD_IDS,
    ("search_notes", "words"): bad_texts(200) | {"null": None},
    ("search_notes", "project_id"): BAD_IDS,
    ("create_request", "project_id"): BAD_IDS | {"null": None},
    ("create_request", "request"): {"null": None},
    ("update_request", "request_id"): BAD_IDS | {"null": None},
    ("update_request", "changes"): {"null": None},
}


def ask_server(question):
    """Connect a client to the MCP server, and return its answer to the question."""

    async def ask():
        async with Client(server) as client:
            return await question(client)

    return anyio.run(ask)


def call_tool(name, **arguments):
    return ask_server(lambda client: client.call_tool(name, arguments))


def log_in(monkeypatch, user):
    """The tests in memory skip the login, so this sets the user of the next calls."""
    token = AccessToken(token="", client_id="", scopes=[], subject=str(user.id))
    monkeypatch.setattr("app.mcp.login.get_access_token", lambda: token)


@pytest.fixture
def user(monkeypatch, session, freelancer):
    """The tools act for the freelancer and use the rolled-back session, like the API in "api".

    With a session of their own, all_rows would also undo and so hide what a tool has saved.
    """
    monkeypatch.setattr("app.mcp.login.Session", lambda engine: nullcontext(session))
    log_in(monkeypatch, freelancer)
    return freelancer


def test_every_tool_has_an_entry():
    tools = ask_server(lambda client: client.list_tools()).tools

    assert {tool.name for tool in tools} == set(TOOLS)
    ids = [(tool.name, field) for tool in tools for field in tool.input_schema["properties"]]
    assert {(name, field) for name, field in ids if field.endswith("_id")} == set(WITH_ID.items())


@pytest.mark.parametrize("name", TOOLS)
def test_call_without_a_user_is_refused(name):
    answer = call_tool(name, **TOOLS[name])

    assert answer.is_error
    assert answer.content[0].text == f"Error executing tool {name}: Not authenticated"


@pytest.mark.parametrize("name", TOOLS)
def test_call_of_a_deleted_user_is_refused(user, session, name):
    session.delete(user)
    session.commit()

    answer = call_tool(name, **TOOLS[name])

    assert answer.is_error
    assert answer.content[0].text == f"Error executing tool {name}: Not authenticated"


def test_database_session_closes_also_after_an_error(real_commits, monkeypatch):
    log_in(monkeypatch, save_for_real(new_user()))
    open_during_the_call = []

    def fail(session, user):
        open_during_the_call.append(engine.pool.checkedout())
        raise RuntimeError("An invented error")

    before = engine.pool.checkedout()
    works = call_tool("list_projects")
    after_success = engine.pool.checkedout()
    monkeypatch.setattr(projects, "list_all_projects", fail)
    fails = call_tool("list_projects")
    after_error = engine.pool.checkedout()

    assert (works.is_error, fails.is_error) == (False, True)
    assert open_during_the_call == [before + 1]
    assert after_success == after_error == before


def test_each_tool_is_marked_with_what_it_can_change():
    tools = ask_server(lambda client: client.list_tools()).tools

    hints = {tool.name: tool.annotations for tool in tools if tool.annotations}
    assert {name for name in hints if hints[name].read_only_hint} == set(READ_ONLY)
    # update_request is not here, because it replaces old values.
    assert {name for name in hints if hints[name].destructive_hint is False} == {"create_request"}


@pytest.mark.parametrize("name", TOOLS)
def test_unexpected_error_shows_no_details(monkeypatch, name):
    def fail(engine):
        raise RuntimeError("An invented detail")

    monkeypatch.setattr("app.mcp.login.Session", fail)

    answer = call_tool(name, **TOOLS[name])

    assert answer.is_error
    assert [content.text for content in answer.content] == [f"Error executing tool {name}"]
    assert answer.structured_content is None


@pytest.mark.parametrize(
    ("name", "field", "value"),
    [
        pytest.param(name, field, value, id=f"{name}-{field}-{case}")
        for (name, field), values in BAD_VALUES.items()
        for case, value in values.items()
    ],
)
def test_wrong_argument_is_refused_without_repeating_it(user, name, field, value):
    answer = call_tool(name, **TOOLS[name] | {field: value})

    assert answer.is_error
    message = answer.content[0].text
    assert message.startswith(f"Error executing tool {name}: 1 validation error")
    assert message.splitlines()[1].partition(".")[0] == field
    assert "input_value" not in message


def test_list_projects_returns_every_field_of_the_api_and_the_client(user, session, api):
    client = new_client(user=user, name="Demo Bistro")
    session.add(new_project(client=client, description="A page for the menu."))
    session.add(new_project(client=client, name="Without a description"))
    session.commit()
    from_api = log_in_as(user).get(f"/api/clients/{client.id}/projects").json()

    answer = call_tool("list_projects")

    parent = {"client": {"id": client.id, "name": "Demo Bistro"}}
    assert answer.structured_content == {
        "total": 2,
        "projects": [project | parent for project in from_api],
    }


def test_list_projects_is_sorted_by_client_and_then_by_project(user, session):
    # Two clients have the same name, and their projects must not be mixed.
    clients = [new_client(user=user, name=name) for name in ["zebra", "Apple", "apple", "Banana"]]
    session.add_all(clients)
    session.commit()
    for name in ["zebra", "apple", "Banana", "Apple"] * 2:
        session.add_all([new_project(client=client, name=name) for client in clients])
    session.commit()

    found = call_tool("list_projects").structured_content["projects"]

    def order(project):
        client = project["client"]
        return client["name"].lower(), client["id"], project["name"].lower(), project["id"]

    assert len(found) == 32
    assert found == sorted(found, key=order)


def test_list_projects_returns_at_most_50_and_the_total(user, session):
    client = new_client(user=user)
    session.add_all([new_project(client=client, name=f"Project {n:02}") for n in range(1, 52)])
    session.commit()

    answer = call_tool("list_projects").structured_content

    assert answer["total"] == 51
    names = [project["name"] for project in answer["projects"]]
    assert names == [f"Project {n:02}" for n in range(1, 51)]


def test_list_projects_without_projects_is_empty(user):
    assert call_tool("list_projects").structured_content == {"total": 0, "projects": []}


@pytest.fixture
def website(user, session, other_freelancer):
    """One of two own projects. Both have the same records, and so has another freelancer."""
    client = new_client(user=user, name="Demo Bistro")
    projects = [
        new_project(client=client, name="Website"),
        new_project(client=client, name="Booking"),
        new_project(client=new_client(user=other_freelancer)),
    ]
    for project in projects:
        for due_date in [None, date(2126, 3, 1), date(2025, 11, 3)]:
            for status in ["done", "in_progress", "open"]:
                new_request(project=project, status=status, due_date=due_date)
        for agreed_on in [date(2025, 11, 3), date(2026, 3, 1), date(2026, 1, 15)] * 2:
            new_note(project=project, agreed_on=agreed_on)
    session.add_all(projects)
    session.commit()
    return projects[0]


# The order and the filters of the API have their own tests in test_requests.py.
@pytest.mark.parametrize(
    ("filters", "total"),
    [
        ({}, 18),
        ({"status": ["open"]}, 6),
        ({"status": ["done", "open"]}, 12),
        ({"overdue": True}, 4),
        ({"overdue": False}, 14),
        ({"status": ["open"], "overdue": True}, 2),
    ],
)
def test_list_requests_gives_the_same_list_as_the_api(user, me, website, filters, total):
    from_api = me.get("/api/requests", params=filters).json()
    in_website = [request for request in from_api if request["project_id"] == website.id]

    everywhere = call_tool("list_requests", **filters)
    in_one_project = call_tool("list_requests", **filters, project_id=website.id)

    assert everywhere.structured_content == {"total": total, "requests": from_api}
    assert in_one_project.structured_content == {"total": total // 2, "requests": in_website}


def test_list_requests_returns_at_most_50_and_the_total(user, me, session):
    project = new_project(client=new_client(user=user))
    session.add_all([new_request(project=project) for _ in range(51)])
    session.commit()

    answer = call_tool("list_requests").structured_content

    assert answer == {"total": 51, "requests": me.get("/api/requests").json()[:50]}


def test_list_requests_without_a_match_is_empty(user, session):
    session.add(new_request(project=new_project(client=new_client(user=user)), status="open"))
    session.commit()

    answer = call_tool("list_requests", status=["done"])

    assert answer.structured_content == {"total": 0, "requests": []}


def test_search_notes_returns_every_field_and_the_newest_agreement_first(user, me, website):
    from_api = me.get(f"/api/projects/{website.id}/notes").json()
    parents = {
        "project": {"id": website.id, "name": "Website"},
        "client": {"id": website.client_id, "name": "Demo Bistro"},
    }

    in_one_project = call_tool("search_notes", words="menu", project_id=website.id)
    everywhere = call_tool("search_notes", words="menu").structured_content

    assert in_one_project.structured_content == {
        "total": 6,
        "notes": [note | parents for note in from_api],
    }
    assert everywhere["total"] == len(everywhere["notes"]) == 12
    assert {note["client"]["id"] for note in everywhere["notes"]} == {website.client_id}

    def order(note):
        return note["agreed_on"], note["id"]

    assert everywhere["notes"] == sorted(everywhere["notes"], key=order, reverse=True)


@pytest.mark.parametrize(
    ("content", "words", "is_found"),
    [
        ("The price of the menu changes in May.", "menu price", True),
        ("The price of the menu changes in May.", " MENU\n\tmAY ", True),
        ("The price of the menu changes in May.", "men", True),
        ("The price of the menu changes in May.", "menu June", False),
        ("Račun za Čaršiju", "čaršiju RAČUN", True),
        ("Račun za Čaršiju", "racun", False),
        ("A discount of 100%", "100%", True),
        ("A discount of 1000 KM", "100%KM", False),
        ("The file menu_old", "menu_old", True),
        ("The file menu-old", "menu_old", False),
        (r"Saved in C:\menu", r"C:\menu", True),
        ("Saved in C:menu", r"C:\menu", False),
        ("Open 24/7", "24/7", True),
        ("x" * 200, "x" * 200, True),
    ],
)
def test_search_notes_needs_every_word_exactly_as_text(user, session, content, words, is_found):
    session.add(new_note(project=new_project(client=new_client(user=user)), content=content))
    session.commit()

    answer = call_tool("search_notes", words=words).structured_content

    found = [content] if is_found else []
    assert answer["total"] == len(found)
    assert [note["content"] for note in answer["notes"]] == found


def test_search_notes_returns_at_most_50_and_the_total(user, session):
    project = new_project(client=new_client(user=user))
    session.add_all([new_note(project=project) for _ in range(51)])
    session.commit()
    newest_first = sorted((note.id for note in project.notes), reverse=True)

    answer = call_tool("search_notes", words="menu").structured_content

    assert answer["total"] == 51
    assert [note["id"] for note in answer["notes"]] == newest_first[:50]


@pytest.mark.parametrize("fields", [NEW, FULL], ids=["defaults", "all fields"])
def test_create_request_saves_and_answers_the_same_as_the_api(user, me, session, fields):
    project_id = save_records(session, user)["project_id"]
    from_api = me.post(f"/api/projects/{project_id}/requests", json=fields).json()

    answer = call_tool("create_request", project_id=project_id, request=fields).structured_content

    own_values = {"id": answer["id"], "created_at": answer["created_at"]}
    assert answer["id"] != from_api["id"]
    assert answer == from_api | own_values
    assert me.get(f"/api/requests/{answer['id']}").json() == answer


def test_create_request_needs_a_title_and_a_description(user):
    answer = call_tool("create_request", project_id=1, request={})

    assert answer.is_error
    lines = answer.content[0].text.splitlines()
    fields = [line for line in lines if line.startswith("request.")]
    assert fields == ["request.title", "request.description"]


@pytest.fixture
def full_request(user, me, session):
    """An own request as in the API, with a tag and a value in every field."""
    request_id = save_records(session, user)["request_id"]
    request = me.patch(f"/api/requests/{request_id}", json=FULL).json()
    assert request["tags"]
    return request


@pytest.mark.parametrize(
    "changes",
    [
        {"title": "New title"},
        {"description": "New description"},
        {"status": "done"},
        {"priority": "low"},
        {"due_date": "2126-04-01"},
        {"due_date": None},
        {"title": "New title", "status": "done", "due_date": None},
    ],
    ids=str,
)
def test_update_request_changes_only_the_sent_fields_and_keeps_the_tags(me, full_request, changes):
    answer = call_tool("update_request", request_id=full_request["id"], changes=changes)

    assert answer.structured_content == full_request | changes
    assert me.get(f"/api/requests/{full_request['id']}").json() == full_request | changes


def test_update_request_with_empty_changes_changes_nothing(session, full_request):
    before = all_rows(session)

    answer = call_tool("update_request", request_id=full_request["id"], changes={})

    assert answer.structured_content == full_request
    assert all_rows(session) == before


@pytest.fixture(params=["create_request", "update_request"])
def write(request, user, session):
    """Sends fields to create a request, and in a second test to change one."""
    ids = save_records(session, user)

    def write(fields):
        if request.param == "create_request":
            return call_tool("create_request", project_id=ids["project_id"], request=fields)
        return call_tool("update_request", request_id=ids["request_id"], changes=fields)

    return write


@pytest.mark.parametrize(
    ("field", "value"),
    [
        pytest.param(field, value, id=f"{field}-{case}")
        for field, values in BAD_FIELDS.items()
        if field != "tag_ids"
        for case, value in values.items()
    ]
    # The empty list of tags would remove the tags of a request.
    + [(field, []) for field in ["tag_ids", "invented_field", "overdue", "project_id", "user_id"]],
)
def test_wrong_or_unknown_field_is_refused_and_nothing_is_saved(write, session, field, value):
    before = all_rows(session)

    answer = write(FULL | {field: value})

    assert answer.is_error
    message = answer.content[0].text
    assert "1 validation error" in message
    assert message.splitlines()[1].partition(".")[2] == field
    assert "input_value" not in message
    assert all_rows(session) == before
    assert not write(FULL).is_error  # so only this field made the difference


# The tests below are for the tools what test_ownership.py is for the API.


@pytest.mark.parametrize(("name", "id_name"), WITH_ID.items())
def test_another_freelancers_record_looks_like_a_missing_one(
    user, session, other_freelancer, monkeypatch, name, id_name
):
    save_records(session, user)
    others_id = save_records(session, other_freelancer)[id_name]
    for_others = TOOLS[name] | {id_name: others_id}
    before = all_rows(session)

    others = call_tool(name, **for_others)
    with_user_id = call_tool(name, **for_others, user_id=other_freelancer.id)
    missing = call_tool(name, **TOOLS[name] | {id_name: 2147483647})

    record = id_name.removesuffix("_id").capitalize()  # for example "Project"
    assert missing.is_error
    assert missing.content[0].text == f"Error executing tool {name}: {record} not found."
    assert others == with_user_id == missing
    assert all_rows(session) == before
    # The same call works for the owner, so only the owner made the difference.
    log_in(monkeypatch, other_freelancer)
    assert not call_tool(name, **for_others).is_error


@pytest.mark.parametrize("name", READ_ONLY)
def test_list_shows_only_own_records(user, session, other_freelancer, name):
    ids = save_records(session, user)
    save_records(session, other_freelancer)

    answer = call_tool(name, **TOOLS[name])
    with_user_id = call_tool(name, **TOOLS[name], user_id=other_freelancer.id)

    records = name.rpartition("_")[2]  # for example "projects"
    own_id = ids[records.removesuffix("s") + "_id"]
    assert answer.structured_content["total"] == 1
    assert [record["id"] for record in answer.structured_content[records]] == [own_id]
    assert with_user_id == answer


def test_new_request_is_in_the_users_own_project(user, session, other_freelancer):
    project_id = save_records(session, user)["project_id"]
    save_records(session, other_freelancer)
    before = owners(session, "requests")

    answer = call_tool(
        "create_request", project_id=project_id, request=NEW, user_id=other_freelancer.id
    ).structured_content

    assert answer["project_id"] == project_id
    assert answer["id"] not in before
    assert owners(session, "requests") == before | {answer["id"]: user.id}
