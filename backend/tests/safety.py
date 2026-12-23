from sqlalchemy import make_url


def require_test_database(url: str) -> None:
    name = make_url(url).database or ""
    if not name.endswith("_test"):
        raise RuntimeError(f"Tests refuse to run: database name '{name}' does not end in _test")
