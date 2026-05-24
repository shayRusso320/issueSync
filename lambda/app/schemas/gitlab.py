"""
Pydantic v2 models for GitLab webhook payloads and API request/response bodies.
"""
from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# GitLab webhook — issue event payload (subset of fields we care about)
# ---------------------------------------------------------------------------


class GitLabUser(BaseModel):
    id: int
    name: str
    username: str


class GitLabProject(BaseModel):
    id: int
    name: str
    description: str | None = None
    web_url: str
    namespace: str | None = None


class GitLabLabel(BaseModel):
    id: int
    title: str
    color: str | None = None
    description: str | None = None


class GitLabObjectAttributes(BaseModel):
    """Core issue fields from the webhook object_attributes block."""

    id: int
    iid: int
    title: str
    description: str | None = None
    state: str
    url: str
    labels: list[GitLabLabel] = Field(default_factory=list)

    # Allow extra fields from GitLab without failing validation
    model_config = {"extra": "allow"}


class GitLabIssueWebhook(BaseModel):
    """
    Top-level payload sent by GitLab for issue events.
    See: https://docs.gitlab.com/ee/user/project/integrations/webhook_events.html#issue-events
    """

    object_kind: str  # should be "issue"
    user: GitLabUser
    project: GitLabProject
    object_attributes: GitLabObjectAttributes
    labels: list[GitLabLabel] = Field(default_factory=list)

    model_config = {"extra": "allow"}


# ---------------------------------------------------------------------------
# Target GitLab API — issue creation request body
# ---------------------------------------------------------------------------


class CreateIssueRequest(BaseModel):
    """Body sent to POST /api/v4/projects/{id}/issues on the target instance."""

    title: str
    description: str | None = None
    labels: str | None = None  # comma-separated label names


# ---------------------------------------------------------------------------
# Response models
# ---------------------------------------------------------------------------


class HealthResponse(BaseModel):
    status: str


class SyncIssueResponse(BaseModel):
    status: str
    target_issue_iid: int
    target_issue_url: str
