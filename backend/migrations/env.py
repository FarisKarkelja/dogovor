from logging.config import fileConfig

from alembic import context

from app.database import engine
from app.models import Base

# By default, fileConfig turns off every logger that already exists, including the app's.
fileConfig(context.config.config_file_name, disable_existing_loggers=False)

# Use the app's engine instead of a URL in alembic.ini,
# because that file format breaks on passwords with % codes.
with engine.connect() as connection:
    context.configure(connection=connection, target_metadata=Base.metadata)

    with context.begin_transaction():
        context.run_migrations()
