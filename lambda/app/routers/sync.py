"""
Webhook sync endpoint.

POST /sync-issue — receives a GitLab issue event and mirrors it to the target instance.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import logging

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import ValidationError

from app.config import Settings
from app.dependencies import get_config
from app.schemas.gitlab import (
    CreateIssueRequest,
    GitLabIssueWebhook,
    SyncIssueResponse,
)
import httpx

from app.services.gitlab import GitLabAPIError, create_issue

logger = logging.getLogger(__name__)

router = APIRouter(tags=["sync"])


def _valid_signature(
    signing_token: str,
    message_id: str,
    timestamp: str,
    body: str,
    received_signatures: str,
) -> bool:
    """Verify a GitLab webhook signing token signature (from official GitLab docs)."""
    raw_key = base64.b64decode(signing_token.removeprefix("whsec_"))
    message = f"{message_id}.{timestamp}.{body}".encode("utf-8")
    digest = hmac.new(raw_key, message, hashlib.sha256).digest()
    expected = "v1," + base64.b64encode(digest).decode("utf-8")
    return any(
        hmac.compare_digest(expected, sig)
        for sig in received_signatures.split(" ")
    )


def _build_description(webhook: GitLabIssueWebhook) -> str | None:
    parts: list[str] = [
        f"> Mirrored from **{webhook.project.name}** "
        f"([{webhook.object_attributes.url}]({webhook.object_attributes.url}))"
        f" by {webhook.user.name} (@{webhook.user.username})",
    ]
    if webhook.object_attributes.description:
        parts.append("")
        parts.append(webhook.object_attributes.description)
    return "\n".join(parts)


@router.post("/sync-issue", response_model=SyncIssueResponse)
async def sync_issue(
    request: Request,
    settings: Settings = Depends(get_config),
) -> SyncIssueResponse:
    """
    Receive a GitLab issue webhook and create a matching issue on the target instance.

    Authentication: verifies the HMAC-SHA256 signature in the ``webhook-signature``
    header using the ``GITLAB_SIGNING_SECRET`` (whsec_-prefixed base64 key).
    """
    # ------------------------------------------------------------------
    # 1. Read raw body (needed for signature verification)
    # ------------------------------------------------------------------
    body_bytes = await request.body()
    body_str = body_bytes.decode("utf-8")

    # ------------------------------------------------------------------
    # 2. Verify signing token signature
    # ------------------------------------------------------------------
    message_id = request.headers.get("webhook-id")
    timestamp = request.headers.get("webhook-timestamp")
    received_signatures = request.headers.get("webhook-signature")

    if not all([message_id, timestamp, received_signatures]):
        logger.warning("Webhook received with missing signature headers")
        raise HTTPException(status_code=401, detail="Missing webhook signature headers")

    if not _valid_signature(
        settings.GITLAB_SIGNING_SECRET,
        message_id,
        timestamp,
        body_str,
        received_signatures,
    ):
        logger.warning("Webhook received with invalid signature")
        raise HTTPException(status_code=401, detail="Invalid webhook signature")

    # ------------------------------------------------------------------
    # 3. Parse body into schema
    # ------------------------------------------------------------------
    try:
        webhook = GitLabIssueWebhook.model_validate_json(body_bytes)
    except ValidationError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    # ------------------------------------------------------------------
    # 4. Only handle issue events
    # ------------------------------------------------------------------
    if webhook.object_kind != "issue":
        logger.info("Ignoring non-issue webhook event: %s", webhook.object_kind)
        raise HTTPException(
            status_code=422,
            detail=f"Expected object_kind='issue', got '{webhook.object_kind}'",
        )

    # ------------------------------------------------------------------
    # 5. Build the payload for the target GitLab API
    # ------------------------------------------------------------------
    label_names = ",".join(lbl.title for lbl in webhook.object_attributes.labels)
    assignee_ids = [u.id for u in webhook.assignees]
    milestone_title = (
        webhook.object_attributes.milestone.title
        if webhook.object_attributes.milestone
        else None
    )

    create_payload = CreateIssueRequest(
        title=webhook.object_attributes.title,
        description=_build_description(webhook),
        labels=label_names if label_names else None,
        start_date=webhook.object_attributes.start_date,
        due_date=webhook.object_attributes.due_date,
        confidential=webhook.object_attributes.confidential,
        assignee_ids=assignee_ids,
        milestone_title=milestone_title,
    )

    # ------------------------------------------------------------------
    # 6. Call the target GitLab API
    # ------------------------------------------------------------------
    try:
        created = await create_issue(settings, create_payload)
    except GitLabAPIError as exc:
        logger.error("Failed to create issue on target GitLab: %s", exc)
        raise HTTPException(
            status_code=502,
            detail=f"Target GitLab API error: {exc.detail}",
        ) from exc
    except httpx.HTTPError as exc:
        logger.error("Network error calling target GitLab: %s", exc)
        raise HTTPException(
            status_code=502,
            detail=f"Target GitLab unreachable: {exc}",
        ) from exc

    logger.info(
        "Mirrored issue #%s from project %s -> target issue !%s",
        webhook.object_attributes.iid,
        webhook.project.name,
        created.get("iid"),
    )

    return SyncIssueResponse(
        status="created",
        target_issue_iid=created["iid"],
        target_issue_url=created["web_url"],
    )
