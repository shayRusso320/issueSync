"""
Service layer for calling the target GitLab API.

All HTTP calls are made with httpx in async mode.
No long-lived clients are kept — each call opens and closes its own client
so this code is safe inside a Lambda function.
"""
from __future__ import annotations

import httpx

from app.config import Settings
from app.schemas.gitlab import CreateIssueRequest


class GitLabAPIError(Exception):
    """Raised when the target GitLab API returns an unexpected response."""

    def __init__(self, status_code: int, detail: str) -> None:
        self.status_code = status_code
        self.detail = detail
        super().__init__(f"GitLab API error {status_code}: {detail}")


async def check_target_reachable(settings: Settings) -> None:
    """
    Verify that the target GitLab instance is reachable and the token works.

    Makes a GET request to /api/v4/projects/{id} and raises GitLabAPIError on
    any non-2xx response, or an httpx error if the host is unreachable.
    """
    url = (
        f"{settings.GITLAB_TARGET_URL.rstrip('/')}"
        f"/api/v4/projects/{settings.GITLAB_TARGET_PROJECT_ID}"
    )
    headers = {"PRIVATE-TOKEN": settings.GITLAB_TARGET_TOKEN}

    async with httpx.AsyncClient(timeout=10.0) as client:
        response = await client.get(url, headers=headers)

    if not response.is_success:
        raise GitLabAPIError(
            status_code=response.status_code,
            detail=response.text[:200],
        )


async def create_issue(
    settings: Settings,
    payload: CreateIssueRequest,
) -> dict:
    """
    Create an issue on the target GitLab project.

    Returns the parsed JSON response from the GitLab API (the created issue object).
    Raises GitLabAPIError on non-2xx responses.
    """
    url = (
        f"{settings.GITLAB_TARGET_URL.rstrip('/')}"
        f"/api/v4/projects/{settings.GITLAB_TARGET_PROJECT_ID}/issues"
    )
    headers = {"PRIVATE-TOKEN": settings.GITLAB_TARGET_TOKEN}

    body: dict = {"title": payload.title}
    if payload.description is not None:
        body["description"] = payload.description
    if payload.labels is not None:
        body["labels"] = payload.labels

    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.post(url, headers=headers, json=body)

    if not response.is_success:
        raise GitLabAPIError(
            status_code=response.status_code,
            detail=response.text[:200],
        )

    return response.json()
