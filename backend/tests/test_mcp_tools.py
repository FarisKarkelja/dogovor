"""Tests for the MCP tools, in memory. The login over HTTP is in test_mcp_login.py."""

import anyio
import pytest
from mcp import Client
from mcp.server.auth.provider import AccessToken

from app.database import engine
from app.mcp.tools import server
from app.services import projects
from helpers import log_in_as, save_for_real
from records import new_client, new_project, new_user

# Each tool, with arguments that are valid for the owner.
TOOLS = {"list_projects": {}}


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


def test_list_projects_is_marked_as_read_only():
    [tool] = ask_server(lambda client: client.list_tools()).tools

    assert tool.annotations.read_only_hint is True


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
