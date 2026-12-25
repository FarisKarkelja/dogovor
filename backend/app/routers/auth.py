from fastapi import APIRouter

from app.database import DbSession
from app.dependencies import CurrentUser
from app.schemas.auth import Login, NewUser, PublicUser
from app.services.auth import check_login, save_user

router = APIRouter(prefix="/api/auth")


@router.post("/register", status_code=201, response_model=PublicUser)
def register(new_user: NewUser, session: DbSession):
    return save_user(session, new_user)


@router.post("/login")
def log_in(login: Login, session: DbSession):
    return {"access_token": check_login(session, login), "token_type": "bearer"}


@router.get("/me", response_model=PublicUser)
def me(user: CurrentUser):
    return user
