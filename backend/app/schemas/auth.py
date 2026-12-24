from pydantic import BaseModel, Field

from app.schemas.fields import Email, text_up_to
from app.security import MAX_PASSWORD_LENGTH, MIN_PASSWORD_LENGTH


class NewUser(BaseModel):
    name: text_up_to(100)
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
