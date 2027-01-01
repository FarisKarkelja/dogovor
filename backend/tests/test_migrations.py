import logging

from alembic import command
from sqlalchemy import inspect, text
from sqlalchemy.orm import Session

from app.database import engine
from app.models import Base
from helpers import all_rows, save_for_real
from records import new_embedding


def test_migrations_keep_the_app_logger_on(migrated_database):
    assert not logging.getLogger("app.main").disabled


def test_session_uses_the_test_database(session):
    assert session.scalar(text("SELECT current_database()")).endswith("_test")


def test_migrations_go_up_down_and_up_again(migrated_database):
    # The database is already up at this point.
    all_tables = {"alembic_version", *Base.metadata.tables}
    assert set(inspect(engine).get_table_names()) == all_tables

    try:
        command.downgrade(migrated_database, "base")
        assert inspect(engine).get_table_names() == ["alembic_version"]
    finally:
        command.upgrade(migrated_database, "head")  # the other tests need the tables

    assert set(inspect(engine).get_table_names()) == all_tables


def test_second_migration_goes_down_and_up_again(migrated_database):
    try:
        command.downgrade(migrated_database, "0001")
        tables = set(inspect(engine).get_table_names())
        assert tables == {"alembic_version", "users", "clients", "projects"}
    finally:
        command.upgrade(migrated_database, "head")

    assert set(inspect(engine).get_table_names()) == {"alembic_version", *Base.metadata.tables}


def test_third_migration_deletes_only_the_embeddings(migrated_database, real_commits):
    save_for_real(new_embedding())
    with Session(engine) as session:
        before = all_rows(session)
    assert len(before["embeddings"]) == len(before["notes"]) == 1

    try:
        command.downgrade(migrated_database, "0002")
        tables = set(inspect(engine).get_table_names())
        assert tables == {"alembic_version", *Base.metadata.tables} - {"embeddings"}
    finally:
        command.upgrade(migrated_database, "head")

    with Session(engine) as session:
        assert all_rows(session) == before | {"embeddings": []}


def test_models_and_migrations_match(migrated_database):
    command.check(migrated_database)  # raises an error if they differ
