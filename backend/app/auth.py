from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import AfterValidator, BaseModel, EmailStr, Field, StringConstraints
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.database import DbSession
from app.login_limit import WINDOW_MINUTES, clear_attempts, start_attempt
from app.models import User
from app.security import (
    DUMMY_HASH,
    MAX_PASSWORD_LENGTH,
    MIN_PASSWORD_LENGTH,
    create_token,
    hash_password,
    password_matches,
    read_token,
)

router = APIRouter(prefix="/api/auth")
bearer = HTTPBearer()  # reads the token, and answers 401 if there is none


def require_visible_character(name: str) -> str:
    """Refuse a name with only invisible characters, which PostgreSQL can count as blank."""
    if not any(c.isprintable() and not c.isspace() for c in name):
        raise ValueError("The name needs at least one visible character")
    return name


# The pattern refuses the NUL character, which PostgreSQL cannot store.
Name = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=100, pattern=r"^[^\x00]*$"),
    AfterValidator(require_visible_character),
]
Email = Annotated[EmailStr, AfterValidator(str.lower)]


class NewUser(BaseModel):
    name: Name
    email: Email
    # repr=False keeps the password out of printed objects.
    password: str = Field(
        min_length=MIN_PASSWORD_LENGTH, max_length=MAX_PASSWORD_LENGTH, repr=False
    )


class Login(BaseModel):
    email: Email
    # There is no minimum, because a short password is only a wrong password.
    password: str = Field(max_length=MAX_PASSWORD_LENGTH, repr=False)


class PublicUser(BaseModel):
    """The only user details that the API returns."""

    id: int
    name: str
    email: str


def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials, Depends(bearer)], session: DbSession
) -> User:
    user_id = read_token(credentials.credentials)
    user = session.get(User, user_id) if user_id is not None else None
    if user is None:
        raise bearer.make_not_authenticated_error()  # the same 401 as without a token
    return user


# A route is protected when it has a parameter of this type, for example "user: CurrentUser".
CurrentUser = Annotated[User, Depends(get_current_user)]


@router.post("/register", status_code=201, response_model=PublicUser)
def register(new_user: NewUser, session: DbSession):
    user = User(
        name=new_user.name,
        email=new_user.email,
        password_hash=hash_password(new_user.password),
    )
    session.add(user)
    try:
        session.commit()
    except IntegrityError as error:
        rule = error.orig.diag.constraint_name
        if rule == "uq_users_email":
            raise HTTPException(409, "This email is already registered.") from None
        # Leave out the error itself, because it can contain the password hash.
        raise RuntimeError(f"The user was not saved because of the rule {rule}") from None
    return user


@router.post("/login")
def log_in(login: Login, session: DbSession):
    if not start_attempt(login.email):
        raise HTTPException(429, f"Too many attempts. Try again in {WINDOW_MINUTES} minutes.")
    user = session.scalar(select(User).where(User.email == login.email))
    matches = password_matches(login.password, user.password_hash if user else DUMMY_HASH)
    if user is None or not matches:
        raise HTTPException(401, "Wrong email or password.")
    clear_attempts(login.email)
    return {"access_token": create_token(user.id), "token_type": "bearer"}


@router.get("/me", response_model=PublicUser)
def me(user: CurrentUser):
    return user
