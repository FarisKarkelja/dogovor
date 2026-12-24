from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError

MIN_PASSWORD_LENGTH = 15
MAX_PASSWORD_LENGTH = 128

hasher = PasswordHasher()  # the default settings are Argon2id with the values from RFC 9106


def hash_password(password: str) -> str:
    return hasher.hash(password)


def password_matches(password: str, password_hash: str) -> bool:
    try:
        return hasher.verify(password_hash, password)
    except VerifyMismatchError:
        return False
