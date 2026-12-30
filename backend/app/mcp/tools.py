"""The MCP server and its tools. Like the routers, a tool has no rules and no queries."""

from collections.abc import Iterator
from contextlib import contextmanager

from mcp.server import MCPServer
from mcp.server.auth.settings import AuthSettings
from mcp.server.mcpserver.exceptions import ToolError
from mcp_types import ToolAnnotations

from app.mcp.login import LoginTokens, user_session
from app.schemas.fields import RecordId, text_up_to
from app.schemas.notes import NoteList
from app.schemas.projects import ProjectList
from app.schemas.requests import RequestList, Status
from app.services import notes, projects, requests
from app.services.errors import NotFound

MAX_RECORDS = 50  # in one answer
READ_ONLY = ToolAnnotations(read_only_hint=True)

server = MCPServer(
    "Dogovor",
    token_verifier=LoginTokens(),
    # The SDK needs an address here, but without a resource_server_url it publishes nothing.
    auth=AuthSettings(issuer_url="http://unused.invalid", resource_server_url=None),
    log_level=None,  # otherwise the SDK changes the logging of the whole app
)


@contextmanager
def tool_errors() -> Iterator[None]:
    """Show the agent the message of a missing record. The SDK hides every other error."""
    try:
        yield
    except NotFound as error:
        raise ToolError(str(error)) from error


@server.tool(annotations=READ_ONLY)
def list_projects() -> ProjectList:
    """List the freelancer's projects, each with its client, sorted by client and project name.

    Returns at most 50 projects, and in "total" the number of all projects.
    """
    with user_session() as (session, user):
        found = projects.list_all_projects(session, user)
    return ProjectList(total=len(found), projects=found[:MAX_RECORDS])


@server.tool(annotations=READ_ONLY)
def list_requests(
    status: set[Status] = set(), overdue: bool | None = None, project_id: RecordId | None = None
) -> RequestList:
    """List the change requests from clients. Not done comes first, then the earliest due date.

    Without a filter, it lists the requests of all projects. The filters work together:
    - status: only requests with one of these statuses
    - overdue: true for only late requests, which are past their due date and not done
    - project_id: only one project, with the id from list_projects

    Returns at most 50 requests, and in "total" the number of all matching requests.
    If the total is higher than 50, use a filter to see the others.
    """
    with tool_errors(), user_session() as (session, user):
        found = requests.list_all_requests(session, user, status, overdue, project_id)
    return RequestList(total=len(found), requests=found[:MAX_RECORDS])


@server.tool(annotations=READ_ONLY)
def search_notes(words: text_up_to(200), project_id: RecordId | None = None) -> NoteList:
    """Search the notes, which record what was agreed with a client. The newest comes first.

    This finds words, not meaning. A note matches only if its text contains every word, in any
    order. So use one or two important words, not a question. If nothing is found, try another
    word or a shorter form: "menu" also finds "menus".

    Use project_id, with the id from list_projects, to search only one project.

    Returns at most 50 notes, and in "total" the number of all matching notes.
    """
    with tool_errors(), user_session() as (session, user):
        found = notes.search_notes(session, user, words, project_id)
    return NoteList(total=len(found), notes=found[:MAX_RECORDS])
