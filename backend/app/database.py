from typing import Annotated

from fastapi import Depends
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.config import settings

engine = create_engine(
    settings.database_url,
    pool_pre_ping=True,  # check connections before use, so the app recovers after an outage
    connect_args={"connect_timeout": 3},  # seconds
    hide_parameters=True,  # error messages must not show saved values, such as a password hash
)


def get_session():
    """One database session per request."""
    with Session(engine) as session:
        yield session


DbSession = Annotated[Session, Depends(get_session)]
