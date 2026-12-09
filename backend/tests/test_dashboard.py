import pytest


def test_homepage_loads(client):
    response = client.get("/")
    assert response.status_code == 200


@pytest.mark.parametrize(
    "endpoint",
    [
        "/api/stockout-risks",
        "/api/expiry-risks",
        "/api/redistribution",
        "/api/procurement",
    ],
)
def test_analytics_api_returns_valid_response(client, endpoint):
    response = client.get(endpoint)

    assert response.status_code == 200, (
        f"{endpoint} returned {response.status_code}: {response.text}"
    )

    # Ensure the API returns valid JSON.
    response.json()
