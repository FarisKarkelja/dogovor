import pytest


@pytest.mark.parametrize("origin", ["http://first.example", "http://second.example"])
def test_cors_allows_listed_address(client, origin):
    response = client.get("/api/health", headers={"Origin": origin})

    assert response.headers["access-control-allow-origin"] == origin


def test_cors_does_not_allow_other_address(client):
    response = client.get("/api/health", headers={"Origin": "http://other.example"})

    assert "access-control-allow-origin" not in response.headers
