"""
Health-check endpoints.

GET /healthyz — liveness probe, always returns 200.
GET /readyz    — readiness probe, checks config completeness and target API reachability.
"""
from __future__ import annotations

import logging

from fastapi import APIRouter, Depends, HTTPException

from app.config import Settings
from app.dependencies import get_config
from app.schemas.gitlab import HealthResponse
from app.services.gitlab import GitLabAPIError, check_target_reachable

logger = logging.getLogger(__name__)

router = APIRouter(tags=["health"])


@router.get("/healthyz", response_model=HealthResponse)
async def healthyz() -> HealthResponse:
    """Liveness probe. Returns 200 as long as the process is running."""
    return HealthResponse(status="ok")


@router.get("/readyz", response_model=HealthResponse)
async def readyz(settings: Settings = Depends(get_config)) -> HealthResponse:
    """
    Readiness probe.

    Checks:
    1. All required env vars are present (guaranteed by pydantic-settings at startup,
       but we surface the error here for explicitness).
    2. The target GitLab API is reachable and the token is valid.

    Returns 200 if all checks pass, 503 otherwise.
    """
    try:
        await check_target_reachable(settings)
    except GitLabAPIError as exc:
        logger.warning("Readiness check failed — GitLab API error: %s", exc)
        raise HTTPException(
            status_code=503,
            detail=f"Target GitLab API unreachable: {exc.detail}",
        ) from exc
    except Exception as exc:  # noqa: BLE001
        logger.warning("Readiness check failed — unexpected error: %s", exc)
        raise HTTPException(
            status_code=503,
            detail=f"Target GitLab API unreachable: {exc}",
        ) from exc

    return HealthResponse(status="ok")
