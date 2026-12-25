"""Field rules that several schemas share."""

from typing import Annotated

from pydantic import AfterValidator, EmailStr, Field, StringConstraints, ValidationInfo


def require_visible_character(text: str, info: ValidationInfo) -> str:
    """Refuse text with only invisible characters, which PostgreSQL can count as blank."""
    if not any(c.isprintable() and not c.isspace() for c in text):
        raise ValueError(f"The {info.field_name} needs at least one visible character")
    return text


def text_up_to(length: int):
    # The pattern refuses the NUL character, which PostgreSQL cannot store.
    rules = StringConstraints(
        strip_whitespace=True, min_length=1, max_length=length, pattern=r"^[^\x00]*$"
    )
    return Annotated[str, rules, AfterValidator(require_visible_character)]


LongText = text_up_to(5000)  # these columns have no limit in the database
Email = Annotated[EmailStr, AfterValidator(str.lower)]
RecordId = Annotated[int, Field(ge=1, le=2147483647)]  # the largest integer in PostgreSQL
