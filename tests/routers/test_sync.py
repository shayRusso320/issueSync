"""
Tests for POST /sync-issue.
"""
import copy
import json

import httpx
import respx

from tests.conftest import SAMPLE_WEBHOOK, make_signature_headers

TARGET_ISSUES_URL = "http://target.gitlab.test/api/v4/projects/42/issues"
TARGET_MILESTONES_URL = "http://target.gitlab.test/api/v4/projects/42/milestones"

CREATED_ISSUE_RESPONSE = {
    "id": 200,
    "iid": 7,
    "title": "Bug: something is broken",
    "web_url": "http://target.gitlab.test/target-group/target-project/-/issues/7",
}


# ---------------------------------------------------------------------------
# Authentication
# ---------------------------------------------------------------------------


def test_sync_issue_rejects_missing_signature_headers(client):
    response = client.post("/sync-issue", json=SAMPLE_WEBHOOK)
    assert response.status_code == 401


def test_sync_issue_rejects_invalid_signature(client):
    headers = {
        "webhook-id": "msg-1",
        "webhook-timestamp": "1234567890",
        "webhook-signature": "v1,invalidsignature==",
    }
    response = client.post("/sync-issue", json=SAMPLE_WEBHOOK, headers=headers)
    assert response.status_code == 401


# ---------------------------------------------------------------------------
# Payload validation
# ---------------------------------------------------------------------------


def test_sync_issue_rejects_non_issue_event(client):
    payload = copy.deepcopy(SAMPLE_WEBHOOK)
    payload["object_kind"] = "push"

    response = client.post(
        "/sync-issue",
        json=payload,
        headers=make_signature_headers(payload),
    )
    assert response.status_code == 422


def test_sync_issue_rejects_invalid_payload(client):
    payload = {"object_kind": "issue"}
    response = client.post(
        "/sync-issue",
        json=payload,
        headers=make_signature_headers(payload),
    )
    assert response.status_code == 422


# ---------------------------------------------------------------------------
# Happy path
# ---------------------------------------------------------------------------


@respx.mock
def test_sync_issue_creates_issue_on_target(client):
    respx.post(TARGET_ISSUES_URL).mock(
        return_value=httpx.Response(201, json=CREATED_ISSUE_RESPONSE)
    )

    response = client.post(
        "/sync-issue",
        json=SAMPLE_WEBHOOK,
        headers=make_signature_headers(SAMPLE_WEBHOOK),
    )

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "created"
    assert body["target_issue_iid"] == 7
    assert "target.gitlab.test" in body["target_issue_url"]


@respx.mock
def test_sync_issue_forwards_title(client):
    posted_body = {}

    def capture(request: httpx.Request):
        posted_body.update(json.loads(request.content))
        return httpx.Response(201, json=CREATED_ISSUE_RESPONSE)

    respx.post(TARGET_ISSUES_URL).mock(side_effect=capture)

    client.post(
        "/sync-issue",
        json=SAMPLE_WEBHOOK,
        headers=make_signature_headers(SAMPLE_WEBHOOK),
    )

    assert posted_body["title"] == SAMPLE_WEBHOOK["object_attributes"]["title"]


@respx.mock
def test_sync_issue_description_contains_source_url(client):
    posted_body = {}

    def capture(request: httpx.Request):
        posted_body.update(json.loads(request.content))
        return httpx.Response(201, json=CREATED_ISSUE_RESPONSE)

    respx.post(TARGET_ISSUES_URL).mock(side_effect=capture)

    client.post(
        "/sync-issue",
        json=SAMPLE_WEBHOOK,
        headers=make_signature_headers(SAMPLE_WEBHOOK),
    )

    assert SAMPLE_WEBHOOK["object_attributes"]["url"] in posted_body["description"]


@respx.mock
def test_sync_issue_forwards_labels(client):
    payload = copy.deepcopy(SAMPLE_WEBHOOK)
    payload["object_attributes"]["labels"] = [
        {"id": 1, "title": "bug", "color": "#ff0000"},
        {"id": 2, "title": "urgent", "color": "#ff9900"},
    ]

    posted_body = {}

    def capture(request: httpx.Request):
        posted_body.update(json.loads(request.content))
        return httpx.Response(201, json=CREATED_ISSUE_RESPONSE)

    respx.post(TARGET_ISSUES_URL).mock(side_effect=capture)

    client.post(
        "/sync-issue",
        json=payload,
        headers=make_signature_headers(payload),
    )

    assert posted_body.get("labels") == "bug,urgent"


# ---------------------------------------------------------------------------
# Metadata forwarding
# ---------------------------------------------------------------------------


@respx.mock
def test_sync_issue_forwards_due_date(client):
    payload = copy.deepcopy(SAMPLE_WEBHOOK)
    payload["object_attributes"]["due_date"] = "2024-12-31"

    posted_body = {}

    def capture(request: httpx.Request):
        posted_body.update(json.loads(request.content))
        return httpx.Response(201, json=CREATED_ISSUE_RESPONSE)

    respx.post(TARGET_ISSUES_URL).mock(side_effect=capture)

    client.post("/sync-issue", json=payload, headers=make_signature_headers(payload))

    assert posted_body.get("due_date") == "2024-12-31"


@respx.mock
def test_sync_issue_forwards_confidential(client):
    payload = copy.deepcopy(SAMPLE_WEBHOOK)
    payload["object_attributes"]["confidential"] = True

    posted_body = {}

    def capture(request: httpx.Request):
        posted_body.update(json.loads(request.content))
        return httpx.Response(201, json=CREATED_ISSUE_RESPONSE)

    respx.post(TARGET_ISSUES_URL).mock(side_effect=capture)

    client.post("/sync-issue", json=payload, headers=make_signature_headers(payload))

    assert posted_body.get("confidential") is True


@respx.mock
def test_sync_issue_forwards_assignee_ids(client):
    payload = copy.deepcopy(SAMPLE_WEBHOOK)
    payload["assignees"] = [
        {"id": 55, "name": "Bob", "username": "bob"},
        {"id": 66, "name": "Carol", "username": "carol"},
    ]

    posted_body = {}

    def capture(request: httpx.Request):
        posted_body.update(json.loads(request.content))
        return httpx.Response(201, json=CREATED_ISSUE_RESPONSE)

    respx.post(TARGET_ISSUES_URL).mock(side_effect=capture)

    client.post("/sync-issue", json=payload, headers=make_signature_headers(payload))

    assert posted_body.get("assignee_ids") == [55, 66]


@respx.mock
def test_sync_issue_forwards_milestone(client):
    payload = copy.deepcopy(SAMPLE_WEBHOOK)
    payload["object_attributes"]["milestone"] = {"id": 10, "title": "v2.0"}

    posted_body = {}

    def capture(request: httpx.Request):
        posted_body.update(json.loads(request.content))
        return httpx.Response(201, json=CREATED_ISSUE_RESPONSE)

    respx.post(TARGET_ISSUES_URL).mock(side_effect=capture)
    respx.get(TARGET_MILESTONES_URL).mock(
        return_value=httpx.Response(200, json=[{"id": 99, "title": "v2.0"}])
    )

    client.post("/sync-issue", json=payload, headers=make_signature_headers(payload))

    assert posted_body.get("milestone_id") == 99


@respx.mock
def test_sync_issue_skips_milestone_when_not_found_on_target(client):
    payload = copy.deepcopy(SAMPLE_WEBHOOK)
    payload["object_attributes"]["milestone"] = {"id": 10, "title": "v2.0"}

    posted_body = {}

    def capture(request: httpx.Request):
        posted_body.update(json.loads(request.content))
        return httpx.Response(201, json=CREATED_ISSUE_RESPONSE)

    respx.post(TARGET_ISSUES_URL).mock(side_effect=capture)
    respx.get(TARGET_MILESTONES_URL).mock(
        return_value=httpx.Response(200, json=[])  # milestone doesn't exist on target
    )

    client.post("/sync-issue", json=payload, headers=make_signature_headers(payload))

    assert "milestone_id" not in posted_body


# ---------------------------------------------------------------------------
# Error propagation
# ---------------------------------------------------------------------------


@respx.mock
def test_sync_issue_returns_502_when_target_gitlab_fails(client):
    respx.post(TARGET_ISSUES_URL).mock(
        return_value=httpx.Response(500, text="Internal Server Error")
    )

    response = client.post(
        "/sync-issue",
        json=SAMPLE_WEBHOOK,
        headers=make_signature_headers(SAMPLE_WEBHOOK),
    )
    assert response.status_code == 502


@respx.mock
def test_sync_issue_returns_502_when_target_gitlab_unreachable(client):
    respx.post(TARGET_ISSUES_URL).mock(
        side_effect=httpx.ConnectError("Connection refused")
    )

    response = client.post(
        "/sync-issue",
        json=SAMPLE_WEBHOOK,
        headers=make_signature_headers(SAMPLE_WEBHOOK),
    )
    assert response.status_code == 502
