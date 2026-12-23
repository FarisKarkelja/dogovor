import pytest
from sqlalchemy import text

from app.database import engine
from safety import require_test_database


def test_accepts_name_ending_in_test():
    require_test_database("postgresql+psycopg://user@localhost/dogovor_test")


@pytest.mark.parametrize("name", ["dogovor_dev", "test_dogovor", ""])
def test_refuses_other_names(name):
    with pytest.raises(RuntimeError, match="refuse to run"):
        require_test_database(f"postgresql+psycopg://user@localhost/{name}")


def test_app_is_connected_to_the_test_database():
    with engine.connect() as connection:
        name = connection.scalar(text("SELECT current_database()"))

    assert name.endswith("_test")
