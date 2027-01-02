import os
import traceback

import pytest
from sqlalchemy import delete, event, func, select, text, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

import seed
from app.database import engine
from app.models import Base, Client, Note, Project, Request, Tag, User, request_tags
from app.security import password_matches
from helpers import log_in_as
from records import (
    new_client,
    new_embedding,
    new_note,
    new_project,
    new_request,
    new_tag,
    new_user,
)

# The table under "Demo data" in the Phase 2 spec.
LEJLA = {"clients": 3, "projects": 4, "requests": 8, "notes": 6, "tags": 5, "request_tags": 10}
MARKO = {"clients": 1, "projects": 1, "requests": 3, "notes": 2, "tags": 2, "request_tags": 2}
TOTAL = {
    "users": 2,
    "clients": 4,
    "projects": 5,
    "requests": 11,
    "notes": 8,
    "tags": 7,
    "request_tags": 12,
}
# The seed creates no embeddings, because the first question on the Ask page does.
ROWS = TOTAL | {"embeddings": 0}

is_overdue = (Request.due_date < func.current_date()) & (Request.status != "done")


def all_rows(session):
    """Every row of every table, with all its values.

    A number replaces each password hash, so a failing test never prints a real one.
    """

    def printable(value):
        if isinstance(value, list):  # a vector, which could not be in a set
            return tuple(value)
        return hash(value) if str(value).startswith("$argon2") else value

    return {
        table.name: {tuple(map(printable, row)) for row in session.execute(select(table))}
        for table in Base.metadata.sorted_tables
    }


def row_counts(session):
    return {name: len(rows) for name, rows in all_rows(session).items()}


def owned_by(session, email):
    """Count one freelancer's records, following the foreign keys in the database."""

    def count(query):
        return session.scalar(query.where(User.email == email))

    links = select(func.count()).select_from(request_tags)
    links = links.join(Request, Request.id == request_tags.c.request_id)
    return {
        "clients": count(select(func.count(Client.id)).join(Client.user)),
        "projects": count(select(func.count(Project.id)).join(Project.client).join(Client.user)),
        "requests": count(
            select(func.count(Request.id))
            .join(Request.project)
            .join(Project.client)
            .join(Client.user)
        ),
        "notes": count(
            select(func.count(Note.id)).join(Note.project).join(Project.client).join(Client.user)
        ),
        "tags": count(select(func.count(Tag.id)).join(Tag.user)),
        "request_tags": count(
            links.join(Request.project).join(Project.client).join(Client.user)
        ),
    }


def add_other_user(session, email):
    """Another freelancer with one record in every table."""
    user = new_user(email=email, name="Lejla Demo")  # the same name as a demo user
    project = new_project(client=new_client(user=user))
    session.add(new_request(project=project, tags=[new_tag(user=user)]))
    session.add(new_embedding(note=new_note(project=project)))
    session.flush()


def test_counts_match_the_spec(session):
    created = seed.seed(session)

    assert owned_by(session, "lejla.demo@example.com") == LEJLA
    assert owned_by(session, "marko.demo@example.com") == MARKO
    assert row_counts(session) == ROWS
    assert created == TOTAL


def test_second_run_starts_again_with_the_same_data(session):
    seed.seed(session)
    session.execute(update(Client).values(name="Changed"))
    session.execute(delete(Note))
    project_id = session.scalar(select(func.min(Project.id)))
    request = new_request(project_id=project_id, title="Added by hand")
    session.add(new_embedding(request=request))
    session.flush()

    seed.seed(session)

    assert row_counts(session) == ROWS
    assert "Changed" not in session.scalars(select(Client.name)).all()
    assert "Added by hand" not in session.scalars(select(Request.title)).all()


def test_only_the_two_demo_users_are_deleted(session):
    add_other_user(session, "other@example.com")
    add_other_user(session, "not.lejla.demo@example.com")
    before = all_rows(session)
    assert all(len(rows) == 2 for rows in before.values())

    seed.seed(session)
    seed.seed(session)

    after = all_rows(session)
    for table, rows in before.items():
        assert rows <= after[table]  # every row is still there, with the same values
        assert len(after[table]) == len(rows) + ROWS[table]


def test_overdue_requests(session):
    seed.seed(session)

    overdue = (
        select(User.email, func.count())
        .select_from(Request)
        .join(Request.project)
        .join(Project.client)
        .join(Client.user)
        .where(is_overdue)
        .group_by(User.email)
    )
    assert dict(session.execute(overdue).all()) == {
        "lejla.demo@example.com": 3,
        "marko.demo@example.com": 1,
    }


@pytest.mark.parametrize(
    ("email", "number_of_requests", "late"),
    [
        (
            "lejla.demo@example.com",
            LEJLA["requests"],
            [
                "Replace the old price list",
                "Navigation does not open on phones",
                "Booking email arrives twice",
            ],
        ),
        ("marko.demo@example.com", MARKO["requests"], ["Wrong start time for the Monday class"]),
    ],
)
def test_list_of_all_requests_of_a_demo_user(api, session, email, number_of_requests, late):
    seed.seed(session)
    me = log_in_as(session.scalars(select(User).where(User.email == email)).one())

    assert len(me.get("/api/requests").json()) == number_of_requests
    overdue = me.get("/api/requests", params={"overdue": True}).json()
    assert [request["title"] for request in overdue] == late


def test_requests_cover_every_case(session):
    seed.seed(session)

    assert set(session.scalars(select(Request.status))) == {"open", "in_progress", "done"}
    assert set(session.scalars(select(Request.priority))) == {"low", "medium", "high"}
    assert session.scalars(select(Request).where(Request.due_date.is_(None))).all()
    done_late = (Request.status == "done") & (Request.due_date < func.current_date())
    assert session.scalars(select(Request).where(done_late)).all()


def test_every_note_has_a_different_date_and_none_is_in_the_future(session):
    seed.seed(session)

    dates = session.scalars(select(Note.agreed_on)).all()
    assert len(set(dates)) == len(dates) == 8
    assert max(dates) <= session.scalar(select(func.current_date()))


def test_one_note_is_about_the_menu(session):
    seed.seed(session)

    notes = session.scalars(select(Note.content)).all()
    assert any("the menu page shows" in note for note in notes)


def test_tags_and_links(session):
    seed.seed(session)

    def used_more_than_once(column):
        return len(session.scalars(select(column).group_by(column).having(func.count() > 1)).all())

    assert used_more_than_once(request_tags.c.request_id) == 3
    assert used_more_than_once(request_tags.c.tag_id) == 5
    for email in ["lejla.demo@example.com", "marko.demo@example.com"]:
        tags = session.scalars(select(Tag.name).join(Tag.user).where(User.email == email)).all()
        assert {"Bug", "Design"} <= set(tags)


def test_no_link_joins_two_freelancers(session):
    seed.seed(session)

    owners = (
        select(Client.user_id, Tag.user_id)
        .select_from(request_tags)
        .join(Request, Request.id == request_tags.c.request_id)
        .join(Request.project)
        .join(Project.client)
        .join(Tag, Tag.id == request_tags.c.tag_id)
    )
    assert all(client_owner == tag_owner for client_owner, tag_owner in session.execute(owners))


def test_no_real_addresses(session):
    seed.seed(session)

    emails = session.scalars(select(User.email)).all()
    emails += session.scalars(select(Client.email).where(Client.email.is_not(None))).all()
    assert all(email.endswith("@example.com") for email in emails)


def test_both_demo_users_have_the_demo_password_with_their_own_hash(session):
    seed.seed(session)

    first, second = session.scalars(select(User.password_hash)).all()
    right = [password_matches(os.environ["DEMO_PASSWORD"], hashed) for hashed in [first, second]]
    wrong = [password_matches("a wrong test password", hashed) for hashed in [first, second]]
    hashes_are_different = first != second
    assert right == [True, True]
    assert wrong == [False, False]
    assert hashes_are_different


@pytest.mark.parametrize("email", ["lejla.demo@example.com", "marko.demo@example.com"])
def test_demo_user_can_log_in(api, session, email):
    seed.seed(session)

    values = {"email": email, "password": os.environ["DEMO_PASSWORD"]}
    login = api.post("/api/auth/login", json=values)
    assert login.status_code == 200
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
    user = api.get("/api/auth/me", headers=headers)
    assert user.status_code == 200
    assert user.json()["email"] == email


@pytest.fixture
def set_demo_password(monkeypatch):
    """Set or remove DEMO_PASSWORD, without the value from .env."""

    def set_value(value):
        monkeypatch.setitem(seed.DemoSettings.model_config, "env_file", None)
        monkeypatch.delenv("DEMO_PASSWORD")
        if value is not None:
            monkeypatch.setenv("DEMO_PASSWORD", value)

    return set_value


# "é" is two bytes, so this also proves that characters are counted and not bytes.
@pytest.mark.parametrize("length", [15, 128])
def test_shortest_and_longest_demo_password(set_demo_password, length):
    set_demo_password("é" * length)

    is_the_value = seed.read_demo_password() == "é" * length
    assert is_the_value


@pytest.mark.parametrize("length", [None, 0, 14, 129])
def test_bad_demo_password_stops_the_seed(real_commits, set_demo_password, capsys, length):
    seed.main()
    with Session(engine) as session:
        before = all_rows(session)
    capsys.readouterr()
    set_demo_password(None if length is None else "é" * length)
    used_connections = []

    def remember(*_):
        used_connections.append("one more")

    event.listen(engine, "checkout", remember)
    try:
        with pytest.raises(SystemExit) as caught:
            seed.main()
    finally:
        event.remove(engine, "checkout", remember)

    assert used_connections == []  # the database was not touched
    message = str(caught.value)
    names_the_variable_and_the_rule = "DEMO_PASSWORD" in message and "15 to 128" in message
    shown = "".join(traceback.format_exception(caught.value)) + "".join(capsys.readouterr())
    shows_the_value = "éé" in shown
    assert names_the_variable_and_the_rule
    assert not shows_the_value
    with Session(engine) as session:
        assert all_rows(session) == before


def test_dates_follow_the_database_not_python(session):
    # These two time zones are 26 hours apart, so they never have the same date.
    # Python's date can match only one of them.
    days_ago = {}
    for zone in ["Etc/GMT+12", "Pacific/Kiritimati"]:
        session.execute(text(f"SET LOCAL TIME ZONE '{zone}'"))
        seed.seed(session)
        today = session.scalar(select(func.current_date()))
        dates = [*session.scalars(select(Note.agreed_on)), *session.scalars(select(Request.due_date))]
        days_ago[zone] = sorted((today - date).days for date in dates if date)

    assert days_ago["Etc/GMT+12"] == days_ago["Pacific/Kiritimati"]


def test_command_saves_the_data_and_prints_the_counts(real_commits, capsys):
    seed.main()

    with Session(engine) as session:
        assert row_counts(session) == ROWS
    output = capsys.readouterr().out
    for table, count in TOTAL.items():
        assert f"  {table}: {count}\n" in output


def test_command_does_not_print_the_password_or_a_hash(real_commits, capsys):
    seed.main()

    output = "".join(capsys.readouterr())
    shows_a_secret = os.environ["DEMO_PASSWORD"] in output or "$argon2" in output
    assert not shows_a_secret


def test_failure_halfway_changes_nothing(real_commits, monkeypatch):
    seed.main()
    with Session(engine) as session, session.begin():
        add_other_user(session, "other@example.com")
        session.execute(update(Client).values(company="Changed by hand"))
    with Session(engine) as session:
        before = all_rows(session)

    build_marko = seed.build_marko

    def build_marko_with_a_bad_note(day):
        user = build_marko(day)
        user.clients[0].projects[0].notes[0].content = ""  # the database refuses this
        return user

    # Notes are saved after users, clients and projects, so part of the work is already done.
    monkeypatch.setattr(seed, "build_marko", build_marko_with_a_bad_note)
    with pytest.raises(IntegrityError, match="ck_notes_content_not_blank"):
        seed.main()

    with Session(engine) as session:
        assert all_rows(session) == before
