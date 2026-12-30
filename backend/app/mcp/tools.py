"""The MCP server and its tools. Like the routers, a tool has no rules and no queries."""

from mcp.server import MCPServer
from mcp.server.auth.settings import AuthSettings
from mcp_types import ToolAnnotations

from app.mcp.login import LoginTokens, user_session
from app.schemas.projects import ProjectList
from app.services import projects

MAX_RECORDS = 50  # in one answer

server = MCPServer(
    "Dogovor",
    token_verifier=LoginTokens(),
    # The SDK needs an address here, but without a resource_server_url it publishes nothing.
    auth=AuthSettings(issuer_url="http://unused.invalid", resource_server_url=None),
    log_level=None,  # otherwise the SDK changes the logging of the whole app
)


@server.tool(annotations=ToolAnnotations(read_only_hint=True))
def list_projects() -> ProjectList:
    """List the freelancer's projects, each with its client, sorted by client and project name.

    Returns at most 50 projects, and in "total" the number of all projects.
    """
    with user_session() as (session, user):
        found = projects.list_all_projects(session, user)
    return ProjectList(total=len(found), projects=found[:MAX_RECORDS])
