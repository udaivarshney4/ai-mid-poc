"""
Health check endpoints for Data Ingestor service.
"""

from fastapi import APIRouter, status
from pydantic import BaseModel
from datetime import datetime
from typing import Optional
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
        service="data-ingestor"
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
    Checks Redis and MongoDB connectivity and returns status.

    Note: Dependencies are injected and checked in main.py
    """
    # This will be enhanced in main.py with actual dependency checks
    dependencies = {
        "redis": "not_checked",
        "mongodb": "not_checked",
        "epic_fhir": "not_checked"
    }

    overall_status = "ready"

    response_status = (
        status.HTTP_200_OK if overall_status == "ready"
        else status.HTTP_503_SERVICE_UNAVAILABLE
    )

    return ReadinessResponse(
        status=overall_status,
        timestamp=datetime.utcnow(),
        service="data-ingestor",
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
