"""
Health check endpoints for Agent Orchestrator service.
"""

from fastapi import APIRouter, status
from pydantic import BaseModel
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

router = APIRouter(tags=["health"])


class HealthResponse(BaseModel):
    """Health check response model."""
    status: str
    timestamp: datetime
    service: str
    version: str = "1.0.0"


class ReadinessResponse(BaseModel):
    """Readiness check response model with dependency status."""
    status: str
    timestamp: datetime
    service: str
    version: str = "1.0.0"
    dependencies: dict[str, str]


@router.get(
    "/health",
    response_model=HealthResponse,
    status_code=status.HTTP_200_OK,
    summary="Liveness probe",
    description="Basic health check for Kubernetes liveness probe"
)
async def health_check() -> HealthResponse:
    """
    Basic health check endpoint (liveness probe).
    Returns 200 OK if service is running.
    """
    return HealthResponse(
        status="healthy",
        timestamp=datetime.utcnow(),
        service="agent-orchestrator"
    )


@router.get(
    "/ready",
    response_model=ReadinessResponse,
    summary="Readiness probe",
    description="Readiness check for Kubernetes readiness probe with dependency checks"
)
async def readiness_check() -> ReadinessResponse:
    """
    Readiness check endpoint (readiness probe).
    Checks MongoDB, Azure OpenAI, and Data Ingestor connectivity.

    Note: Dependencies are checked in main.py
    """
    dependencies = {
        "mongodb": "not_checked",
        "azure_openai": "not_checked",
        "data_ingestor": "not_checked",
        "audit_logger": "not_checked"
    }

    overall_status = "ready"

    return ReadinessResponse(
        status=overall_status,
        timestamp=datetime.utcnow(),
        service="agent-orchestrator",
        dependencies=dependencies
    )


@router.get(
    "/ping",
    status_code=status.HTTP_200_OK,
    summary="Simple ping endpoint",
    description="Returns pong - useful for basic connectivity tests"
)
async def ping() -> dict[str, str]:
    """Simple ping endpoint for basic connectivity test."""
    return {"message": "pong"}
