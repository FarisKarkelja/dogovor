from pydantic import BaseModel, Field

from app.schemas.fields import Email, Name
from app.security import MAX_PASSWORD_LENGTH, MIN_PASSWORD_LENGTH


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
