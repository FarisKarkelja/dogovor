from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.login_limit import WINDOW_MINUTES, clear_attempts, start_attempt
from app.models import User
from app.schemas.auth import Login, NewUser
from app.security import DUMMY_HASH, create_token, hash_password, password_matches, read_token
from app.services.errors import Conflict, TooManyAttempts, WrongLogin


def save_user(session: Session, new_user: NewUser) -> User:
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
            raise Conflict("This email is already registered.") from None
        # Leave out the error itself, because it can contain the password hash.
        raise RuntimeError(f"The user was not saved because of the rule {rule}") from None
    return user


def check_login(session: Session, login: Login) -> str:
    """Return a new token if the email and password are right."""
    if not start_attempt(login.email):
        raise TooManyAttempts(f"Too many attempts. Try again in {WINDOW_MINUTES} minutes.")
    user = session.scalar(select(User).where(User.email == login.email))
    matches = password_matches(login.password, user.password_hash if user else DUMMY_HASH)
    if user is None or not matches:
        raise WrongLogin("Wrong email or password.")
    clear_attempts(login.email)
    return create_token(user.id)


def find_user_by_token(session: Session, token: str) -> User | None:
    user_id = read_token(token)
    return session.get(User, user_id) if user_id is not None else None
