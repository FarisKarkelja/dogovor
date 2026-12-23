from sqlalchemy import create_engine

from app.config import settings

engine = create_engine(
    settings.database_url,
    pool_pre_ping=True,  # check connections before use, so the app recovers after an outage
    connect_args={"connect_timeout": 3},  # seconds
)
