from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from pydantic import AfterValidator, BaseModel, EmailStr, Field, StringConstraints
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_session
from app.models import User
from app.security import MAX_PASSWORD_LENGTH, MIN_PASSWORD_LENGTH, hash_password

router = APIRouter(prefix="/api/auth")

# The pattern refuses the NUL character, which PostgreSQL cannot store.
Name = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=100, pattern=r"^[^\x00]*$"),
]
Email = Annotated[EmailStr, AfterValidator(str.lower)]


class NewUser(BaseModel):
    name: Name
    email: Email
    # repr=False keeps the password out of printed objects.
    password: str = Field(
        min_length=MIN_PASSWORD_LENGTH, max_length=MAX_PASSWORD_LENGTH, repr=False
    )


class PublicUser(BaseModel):
    """The only user details that the API returns."""

    id: int
    name: str
    email: str


@router.post("/register", status_code=201, response_model=PublicUser)
def register(new_user: NewUser, session: Annotated[Session, Depends(get_session)]):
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
