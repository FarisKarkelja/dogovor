from datetime import UTC, datetime, timedelta

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError

from app.config import settings

MIN_PASSWORD_LENGTH = 15
MAX_PASSWORD_LENGTH = 128
TOKEN_LIFETIME = timedelta(hours=8)

hasher = PasswordHasher()  # the default settings are Argon2id with the values from RFC 9106


def hash_password(password: str) -> str:
    return hasher.hash(password)


def password_matches(password: str, password_hash: str) -> bool:
    try:
        return hasher.verify(password_hash, password)
    except VerifyMismatchError:
        return False


# Login checks this hash when the email is unknown, so the answer does not come faster.
DUMMY_HASH = hash_password("no user has this password")


def create_token(user_id: int) -> str:
    now = datetime.now(UTC)
    payload = {"sub": str(user_id), "iat": now, "exp": now + TOKEN_LIFETIME}
    return jwt.encode(payload, settings.jwt_secret, algorithm="HS256")


def read_token(token: str) -> int | None:
    """Return the user id, or None if the token is not valid."""
    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret,
            algorithms=["HS256"],
            options={"require": ["sub", "exp"]},
        )
        return int(payload["sub"])
    except (jwt.InvalidTokenError, ValueError):
        return None
