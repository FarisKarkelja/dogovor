"""Field rules that several schemas share."""

from typing import Annotated

from pydantic import AfterValidator, EmailStr, StringConstraints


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
