from typing import Annotated

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.database import DbSession
from app.models import User
from app.services.auth import find_user_by_token

bearer = HTTPBearer()  # reads the token, and answers 401 if there is none


def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials, Depends(bearer)], session: DbSession
) -> User:
    user = find_user_by_token(session, credentials.credentials)
    if user is None:
        raise bearer.make_not_authenticated_error()  # the same 401 as without a token
    return user


# A route is protected when it has a parameter of this type, for example "user: CurrentUser".
CurrentUser = Annotated[User, Depends(get_current_user)]
