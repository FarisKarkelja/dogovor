"""Tests for the MCP tools, in memory. The login over HTTP is in test_mcp_login.py."""

from datetime import date

import anyio
import pytest
from mcp import Client
from mcp.server.auth.provider import AccessToken

from app.database import engine
from app.mcp.tools import server
from app.services import projects
from helpers import BAD_IDS, bad_texts, log_in_as, save_for_real
from records import new_client, new_note, new_project, new_request, new_user

# Each tool, with arguments that are valid for the owner.
TOOLS = {"list_projects": {}, "list_requests": {}, "search_notes": {"words": "menu"}}
READ_ONLY = {"list_projects", "list_requests", "search_notes"}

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
    """The tools act for the freelancer and use the rolled-back session."""
    monkeypatch.setattr("app.mcp.login.engine", session.get_bind())
    log_in(monkeypatch, freelancer)
    return freelancer


def test_every_tool_has_an_entry():
    tools = ask_server(lambda client: client.list_tools()).tools

    assert {tool.name for tool in tools} == set(TOOLS)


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


def test_only_tools_that_read_are_marked_as_read_only():
    tools = ask_server(lambda client: client.list_tools()).tools

    marked = {tool.name for tool in tools if tool.annotations and tool.annotations.read_only_hint}
    assert marked == READ_ONLY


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


@pytest.mark.parametrize("name", ["list_requests", "search_notes"])
def test_another_freelancers_project_looks_like_a_missing_one(
    user, session, other_freelancer, name
):
    project = new_project(client=new_client(user=other_freelancer))
    session.add(project)
    session.commit()

    for project_id in [project.id, 2147483647]:
        answer = call_tool(name, **TOOLS[name], project_id=project_id)

        assert answer.is_error
        assert answer.content[0].text == f"Error executing tool {name}: Project not found."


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
