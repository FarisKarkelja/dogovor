"""Helpers for the tests of all record types."""

from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from time import monotonic, sleep

from fastapi.testclient import TestClient
from sqlalchemy import delete, event, func, select, text
from sqlalchemy.orm import Session

from app.database import engine
from app.main import app
from app.models import Base, User
from app.security import create_token

BAD_IDS = {
    "zero": "0",
    "negative": "-1",
    "too large": "2147483648",
    "5,000 digits": "9" * 5000,
    "not a number": "abc",
}


def bad_texts(max_length: int) -> dict:
    """Values that every text field refuses."""
    return {
        "blank": "",
        "only spaces": " \n\t ",
        "only invisible characters": "\u200b",
        "NUL": "a\x00b",
        "unpaired surrogate": "a\ud800b",
        "wrong type": 1,
        "too long": "x" * (max_length + 1),
    }


def log_in_as(user: User) -> TestClient:
    """A test client that sends a real token of this user with every call."""
    return TestClient(app, headers={"Authorization": f"Bearer {create_token(user.id)}"})


def all_rows(session) -> dict:
    """Every saved row of every table, to compare before and after a call."""
    session.rollback()  # like the end of a real call, which loses what was not committed
    return {
        table.name: session.execute(select(table).order_by(*table.primary_key)).all()
        for table in Base.metadata.sorted_tables
    }


# The helpers below are for tests with two connections. Use them with real_commits.


def save_for_real(record):
    with Session(engine, expire_on_commit=False) as session, session.begin():
        session.add(record)
    return record


def call_during_delete(call, record):
    """Make a call while another transaction deletes the record, and return the answer."""
    model = type(record)
    # The connection closes before the pool, so the call never waits for a failed test.
    with ThreadPoolExecutor(1) as pool, engine.connect() as connection:
        connection.execute(delete(model).where(model.id == record.id))
        answer = pool.submit(call)
        wait_until_blocked_by(connection)
        connection.commit()
        return answer.result(timeout=10)


def wait_until_blocked_by(connection):
    """Return when another connection waits for a lock of this one. Fail after 5 seconds."""
    pid = connection.scalar(select(func.pg_backend_pid()))
    blocked = text("SELECT count(*) FROM pg_stat_activity WHERE :pid = ANY(pg_blocking_pids(pid))")
    end = monotonic() + 5
    while monotonic() < end:
        with engine.connect() as observer:
            if observer.scalar(blocked, {"pid": pid}):
                return
        sleep(0.01)
    raise AssertionError("No other connection waited for the lock")


@contextmanager
def delete_after_commit(model):
    """Delete all records of a type on a second connection, right after the app's commit.

    Gives a list with the number of deleted records for each commit.
    """
    deleted = []

    def delete_all(_session):
        with engine.begin() as connection:
            deleted.append(connection.execute(delete(model)).rowcount)

    event.listen(Session, "after_commit", delete_all)
    try:
        yield deleted
    finally:
        event.remove(Session, "after_commit", delete_all)
