"""
Shared pytest fixtures for the issueSync test suite.
"""
import base64
import hashlib
import hmac
import json

import pytest
from fastapi.testclient import TestClient

from app.config import Settings, get_settings
from app.main import app

# A valid whsec_-prefixed base64 signing secret used across all tests.
# Value before encoding: "test-signing-secret"
TEST_SIGNING_SECRET = "whsec_" + base64.b64encode(b"test-signing-secret").decode()


def make_signature_headers(body: dict, message_id: str = "msg-1", timestamp: str = "1234567890") -> dict:
    """Return webhook-id/timestamp/signature headers for a given payload dict."""
    body_str = json.dumps(body, separators=(",", ":"))
    raw_key = base64.b64decode(TEST_SIGNING_SECRET.removeprefix("whsec_"))
    message = f"{message_id}.{timestamp}.{body_str}".encode("utf-8")
    digest = hmac.new(raw_key, message, hashlib.sha256).digest()
    signature = "v1," + base64.b64encode(digest).decode("utf-8")
    return {
        "webhook-id": message_id,
        "webhook-timestamp": timestamp,
        "webhook-signature": signature,
    }


@pytest.fixture(autouse=True)
def override_settings(monkeypatch):
    """
    Override app settings with known test values before each test and clear the
    lru_cache so a fresh Settings instance is created.
    """
    monkeypatch.setenv("GITLAB_TARGET_URL", "http://target.gitlab.test")
    monkeypatch.setenv("GITLAB_TARGET_TOKEN", "test-token")
    monkeypatch.setenv("GITLAB_TARGET_PROJECT_ID", "42")
    monkeypatch.setenv("GITLAB_SIGNING_SECRET", TEST_SIGNING_SECRET)

    # Clear the lru_cache so get_settings() picks up the monkeypatched env vars.
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


@pytest.fixture
def client():
    """Return a synchronous TestClient for the FastAPI app."""
    # Override the dependency so tests use the monkeypatched env vars.
    app.dependency_overrides[get_settings] = lambda: Settings()
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


# ---------------------------------------------------------------------------
# Reusable webhook payload factory
# ---------------------------------------------------------------------------

SAMPLE_WEBHOOK: dict = {
    "object_kind": "issue",
    "user": {"id": 1, "name": "Alice", "username": "alice"},
    "project": {
        "id": 10,
        "name": "source-project",
        "web_url": "http://source.gitlab.test/alice/source-project",
        "namespace": "alice",
    },
    "object_attributes": {
        "id": 100,
        "iid": 5,
        "title": "Bug: something is broken",
        "description": "Steps to reproduce ...",
        "state": "opened",
        "url": "http://source.gitlab.test/alice/source-project/-/issues/5",
        "labels": [],
        "due_date": None,
        "confidential": False,
        "milestone": None,
    },
    "labels": [],
    "assignees": [],
}
