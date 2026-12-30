"""The login of the MCP server: the token check, and the user and database session of a call."""

from collections.abc import Iterator
from contextlib import contextmanager

from anyio import to_thread
from mcp.server.auth.middleware.auth_context import get_access_token
from mcp.server.auth.provider import AccessToken, TokenVerifier
from mcp.server.mcpserver.exceptions import ToolError
from sqlalchemy.orm import Session

from app.database import engine
from app.models import User
from app.services.auth import find_user_by_token


class LoginTokens(TokenVerifier):
    """Accepts the same tokens as the API."""

    async def verify_token(self, token: str) -> AccessToken | None:
        # The SDK does not use a worker thread here, so a slow query would block the whole app.
        return await to_thread.run_sync(check_token, token)


def check_token(token: str) -> AccessToken | None:
    with Session(engine) as session:
        user = find_user_by_token(session, token)
        if user is None:
            return None
        # The tools need only the user id. The token is left out, so it can never be logged.
        return AccessToken(token="", client_id="", scopes=[], subject=str(user.id))


@contextmanager
def user_session() -> Iterator[tuple[Session, User]]:
    """The database session and the user of one call. The session closes after an error too."""
    login = get_access_token()
    with Session(engine) as session:
        user = session.get(User, int(login.subject)) if login else None
        if user is None:
            raise ToolError("Not authenticated")
        yield session, user
