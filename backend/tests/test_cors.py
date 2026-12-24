import pytest


@pytest.mark.parametrize("origin", ["http://first.example", "http://second.example"])
def test_cors_allows_listed_address(client, origin):
    response = client.get("/api/health", headers={"Origin": origin})

    assert response.headers["access-control-allow-origin"] == origin


def test_cors_does_not_allow_other_address(client):
    response = client.get("/api/health", headers={"Origin": "http://other.example"})

    assert "access-control-allow-origin" not in response.headers


def ask_before_a_call(client, origin="http://first.example", method="POST", headers="content-type"):
    """The question that a browser sends before a call from another address."""
    return client.options(
        "/api/auth/login",
        headers={
            "Origin": origin,
            "Access-Control-Request-Method": method,
            "Access-Control-Request-Headers": headers,
        },
    )


@pytest.mark.parametrize("method", ["GET", "POST"])
def test_browser_may_send_the_calls_of_the_frontend(client, method):
    response = ask_before_a_call(client, method=method, headers="authorization, content-type")

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://first.example"
    assert "access-control-allow-credentials" not in response.headers


@pytest.mark.parametrize(
    "change",
    [
        {"origin": "http://other.example"},
        {"method": "PUT"},
        {"method": "PATCH"},
        {"method": "DELETE"},
        {"headers": "x-other"},
    ],
)
def test_browser_may_not_send_other_calls(client, change):
    assert ask_before_a_call(client, **change).status_code == 400


def test_page_can_read_the_errors_of_login(api):
    codes = []
    for _ in range(6):
        response = api.post(
            "/api/auth/login",
            json={"email": "unknown@example.com", "password": "wrong"},
            headers={"Origin": "http://first.example"},
        )
        codes.append(response.status_code)
        assert response.headers["access-control-allow-origin"] == "http://first.example"

    assert codes == [401] * 5 + [429]
