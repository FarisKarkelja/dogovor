"""Tests for the login of the MCP server, over HTTP. What the tools do is in test_mcp_tools.py.

The app runs on a real server here and opens its own database sessions, so records are
really saved. Answers to calls with a token are saved in a variable before the assert,
so a failing test never prints the token.
"""

import logging
import time
from concurrent.futures import ThreadPoolExecutor

import anyio
import httpx2
import pytest
import uvicorn
from mcp import Client
from mcp.client.oauth import BearerAuth
from sqlalchemy import delete, text
from sqlalchemy.orm import Session

from app.database import engine
from app.main import app
from app.models import User
from app.security import create_token
from app.services import projects
from helpers import save_for_real, wait_until_blocked_by
from records import new_client, new_project, new_user
from test_login import BAD_LOGINS, sign


@pytest.fixture(scope="module")
def address():
    """The address of the running app. The SDK starts only once, so all tests share one app."""
    server = uvicorn.Server(uvicorn.Config(app, port=0, log_config=None))  # 0 means a free port
    with ThreadPoolExecutor(1) as pool:
        running = pool.submit(server.run)
        while not server.started:
            assert not running.done(), "The app did not start"
            time.sleep(0.01)
        port = server.servers[0].sockets[0].getsockname()[1]
        yield f"http://127.0.0.1:{port}"
        server.should_exit = True


@pytest.fixture
def user(real_commits):
    return save_for_real(new_user())


@pytest.fixture
def tool_runs(monkeypatch):
    """The user id of every call that reached the tool."""
    runs = []

    def record(session, user):
        runs.append(user.id)
        return []

    monkeypatch.setattr(projects, "list_all_projects", record)
    return runs


def post(address, authorization, **headers):
    """Call list_projects with plain HTTP, as in the older versions of the protocol."""
    body = {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "list_projects"}}
    headers["Accept"] = "application/json, text/event-stream"
    if authorization is not None:
        headers["Authorization"] = authorization
    return httpx2.post(f"{address}/mcp", json=body, headers=headers)


def list_projects(address, user, mode="auto"):
    """Call list_projects with the client of the SDK. Return the protocol version and the answer."""

    async def call():
        login = BearerAuth(create_token(user.id))
        async with Client(f"{address}/mcp", auth=login, mode=mode) as client:
            answer = await client.call_tool("list_projects")
            return client.protocol_version, answer.structured_content

    return anyio.run(call)


def assert_refused(response):
    assert response.status_code == 401
    is_the_same_answer = response.json() == {
        "error": "invalid_token",
        "error_description": "Authentication required",
    }
    assert is_the_same_answer
    challenge = response.headers["www-authenticate"]
    assert challenge.startswith("Bearer ")
    assert "resource_metadata" not in challenge  # this would send the agent to a sign-in page


@pytest.mark.parametrize("case", BAD_LOGINS)
def test_bad_login_gets_401_before_the_tool_runs(address, user, tool_runs, case):
    payload = {"sub": str(user.id), "exp": int(time.time()) + 60}
    token = sign(payload)
    unchanged = post(address, f"Bearer {token}")
    assert unchanged.status_code == 200  # so only the change can make it bad
    assert tool_runs == [user.id]

    response = post(address, BAD_LOGINS[case](token, payload))

    assert_refused(response)
    assert tool_runs == [user.id]


def test_deleted_user_gets_401_before_the_tool_runs(address, user, tool_runs):
    authorization = f"Bearer {create_token(user.id)}"
    before = post(address, authorization)
    assert before.status_code == 200

    with Session(engine) as session, session.begin():
        session.execute(delete(User))

    response = post(address, authorization)
    assert_refused(response)
    assert tool_runs == [user.id]


@pytest.mark.parametrize(("mode", "version"), [("auto", "2026-07-28"), ("legacy", "2025-11-25")])
def test_each_freelancer_gets_only_their_own_projects(address, real_commits, mode, version):
    for name in ["first", "second"]:
        owner = new_user(email=f"{name}@example.com")
        save_for_real(new_project(name=f"Project of the {name}", client=new_client(user=owner)))
    with Session(engine) as session:
        users = {user.email: user for user in session.query(User)}

    for name in ["first", "second"]:
        used_version, answer = list_projects(address, users[f"{name}@example.com"], mode)

        assert used_version == version
        assert answer["total"] == 1
        assert [project["name"] for project in answer["projects"]] == [f"Project of the {name}"]


@pytest.mark.parametrize(
    ("header", "code"),
    [({"Host": "other.example"}, 421), ({"Origin": "http://other.example"}, 403)],
)
def test_call_for_or_from_another_address_is_refused(address, user, tool_runs, header, code):
    response = post(address, f"Bearer {create_token(user.id)}", **header)

    assert response.status_code == code
    assert tool_runs == []


@pytest.mark.parametrize(
    "path",
    [
        "/.well-known/oauth-protected-resource",
        "/.well-known/oauth-protected-resource/mcp",
        "/.well-known/oauth-authorization-server",
        "/.well-known/oauth-authorization-server/mcp",
        "/.well-known/openid-configuration",
        "/authorize",
        "/token",
        "/register",
    ],
)
def test_there_is_no_oauth_address(address, path):
    assert httpx2.get(address + path).status_code == 404


@pytest.mark.parametrize(
    ("method", "path", "code", "detail"),
    [
        ("GET", "/api/unknown", 404, "Not Found"),
        ("PUT", "/api/clients", 405, "Method Not Allowed"),
    ],
)
def test_api_answers_a_wrong_call_as_before(address, method, path, code, detail):
    response = httpx2.request(method, address + path)

    assert (response.status_code, response.json()) == (code, {"detail": detail})


# The token check reads only users, and the tool also reads projects. So each lock stops one of them.
@pytest.mark.parametrize("table", ["users", "projects"])
def test_slow_query_does_not_block_other_calls(address, user, table):
    with ThreadPoolExecutor(1) as pool, engine.connect() as connection:
        connection.execute(text(f"LOCK TABLE {table} IN ACCESS EXCLUSIVE MODE"))
        slow_call = pool.submit(list_projects, address, user)
        wait_until_blocked_by(connection)

        other_call = httpx2.get(f"{address}/api/health", timeout=3)

        assert other_call.status_code == 200
        assert not slow_call.done()
        connection.commit()
        assert slow_call.result(timeout=10)[1] == {"total": 0, "projects": []}


def test_token_is_never_logged(address, user, caplog):
    caplog.set_level(logging.DEBUG)
    token = create_token(user.id)

    codes = [post(address, f"Bearer {token}").status_code, post(address, token).status_code]

    assert codes == [200, 401]
    loggers = {record.name for record in caplog.records}
    assert {"uvicorn.access", "mcp.server.streamable_http_manager"} <= loggers
    is_logged = any(part in caplog.text for part in [token, *token.split(".")])
    assert not is_logged
