"""
issueSync — FastAPI application entry point.

Local development:
    uvicorn app.main:app --reload

Lambda entry point (Phase 2):
    The ``handler`` symbol at the bottom of this module is the Lambda handler.
    Set the Lambda handler to ``app.main.handler``.
"""
import logging

from fastapi import FastAPI

from app.routers import health as health_router
from app.routers import sync as sync_router

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s — %(message)s",
)

# ---------------------------------------------------------------------------
# Application factory
# ---------------------------------------------------------------------------
app = FastAPI(
    title="issueSync",
    description=(
        "Receives GitLab issue webhooks from a source instance and mirrors "
        "them by creating corresponding issues on a target GitLab instance."
    ),
    version="0.1.0",
)

app.include_router(health_router.router)
app.include_router(sync_router.router)

# ---------------------------------------------------------------------------
# Lambda handler (Phase 2 — Mangum adapter)
#
# Mangum wraps the ASGI app so it can be invoked as a Lambda function.
# When running locally with uvicorn this block is simply ignored at runtime
# (uvicorn never imports ``handler``).
# ---------------------------------------------------------------------------
try:
    from mangum import Mangum  # noqa: PLC0415

    handler = Mangum(app, lifespan="off")
    """
    AWS Lambda entry point.
    Configure the Lambda function handler as: ``app.main.handler``
    ``lifespan="off"`` disables ASGI lifespan events which are not meaningful
    in a Lambda execution environment.
    """
except ImportError:
    # mangum is optional for local development; Lambda packaging must include it.
    pass
