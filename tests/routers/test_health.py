"""
Tests for GET /healthyz and GET /readyz.
"""
import httpx
import respx


# ---------------------------------------------------------------------------
# /healthyz
# ---------------------------------------------------------------------------


def test_healthyz_returns_200(client):
    response = client.get("/healthyz")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


# ---------------------------------------------------------------------------
# /readyz — happy path
# ---------------------------------------------------------------------------


@respx.mock
def test_readyz_returns_200_when_gitlab_reachable(client):
    """Mock the target GitLab project endpoint to return 200."""
    respx.get("http://target.gitlab.test/api/v4/projects/42").mock(
        return_value=httpx.Response(200, json={"id": 42, "name": "target-project"})
    )

    response = client.get("/readyz")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


# ---------------------------------------------------------------------------
# /readyz — failure scenarios
# ---------------------------------------------------------------------------


@respx.mock
def test_readyz_returns_503_when_gitlab_returns_401(client):
    respx.get("http://target.gitlab.test/api/v4/projects/42").mock(
        return_value=httpx.Response(401, json={"message": "401 Unauthorized"})
    )

    response = client.get("/readyz")
    assert response.status_code == 503
    assert "unreachable" in response.json()["detail"].lower()


@respx.mock
def test_readyz_returns_503_when_gitlab_unreachable(client):
    """Simulate a network error (connection refused)."""
    respx.get("http://target.gitlab.test/api/v4/projects/42").mock(
        side_effect=httpx.ConnectError("Connection refused")
    )

    response = client.get("/readyz")
    assert response.status_code == 503
