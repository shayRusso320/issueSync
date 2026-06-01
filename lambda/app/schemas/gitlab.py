"""
Pydantic v2 models for GitLab webhook payloads and API request/response bodies.
"""
from __future__ import annotations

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


class GitLabMilestone(BaseModel):
    id: int
    title: str


class GitLabObjectAttributes(BaseModel):
    """Core issue fields from the webhook object_attributes block."""

    id: int
    iid: int
    title: str
    description: str | None = None
    state: str
    url: str
    labels: list[GitLabLabel] = Field(default_factory=list)
    start_date: str | None = None        # "YYYY-MM-DD" or null
    due_date: str | None = None          # "YYYY-MM-DD" or null
    confidential: bool = False
    milestone: GitLabMilestone | None = None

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
    assignees: list[GitLabUser] = Field(default_factory=list)

    model_config = {"extra": "allow"}


# ---------------------------------------------------------------------------
# Target GitLab API — issue creation request body
# ---------------------------------------------------------------------------


class CreateIssueRequest(BaseModel):
    """Body sent to POST /api/v4/projects/{id}/issues on the target instance."""

    title: str
    description: str | None = None
    labels: str | None = None            # comma-separated label names
    start_date: str | None = None        # "YYYY-MM-DD"
    due_date: str | None = None          # "YYYY-MM-DD"
    confidential: bool = False
    assignee_ids: list[int] = Field(default_factory=list)
    milestone_title: str | None = None   # resolved to milestone_id by service layer


# ---------------------------------------------------------------------------
# Response models
# ---------------------------------------------------------------------------


class HealthResponse(BaseModel):
    status: str


class SyncIssueResponse(BaseModel):
    status: str
    target_issue_iid: int
    target_issue_url: str
