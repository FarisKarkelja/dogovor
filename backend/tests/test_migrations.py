import logging

from sqlalchemy import text


def test_migrations_keep_the_app_logger_on(migrated_database):
    assert not logging.getLogger("app.main").disabled


def test_session_uses_the_test_database(session):
    assert session.scalar(text("SELECT current_database()")).endswith("_test")
