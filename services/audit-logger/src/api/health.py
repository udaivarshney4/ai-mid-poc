"""
Health check endpoints for Kubernetes liveness and readiness probes.
"""

from fastapi import APIRouter, status, Depends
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
        service="audit-logger"
    )


@router.get(
    "/ready",
    response_model=ReadinessResponse,
    status_code=status.HTTP_200_OK,
    summary="Readiness probe",
    description="Readiness check for Kubernetes readiness probe with dependency checks"
)
async def readiness_check(
    db=Depends(lambda: None)  # Will be replaced with actual DB dependency
) -> ReadinessResponse:
    """
    Readiness check endpoint (readiness probe).
    Checks MongoDB connectivity and returns 200 OK if ready to serve traffic.
    """
    dependencies = {}

    # Check MongoDB connectivity
    mongodb_status = "healthy"
    try:
        # This will be replaced with actual MongoDB health check
        # For now, assume healthy if we reach this point
        if db is not None:
            # Test MongoDB connection
            db.client.admin.command('ping')
            mongodb_status = "healthy"
        else:
            mongodb_status = "not_configured"
    except Exception as e:
        logger.error(f"MongoDB health check failed: {e}")
        mongodb_status = "unhealthy"

    dependencies["mongodb"] = mongodb_status

    # Determine overall status
    overall_status = "ready" if all(
        status == "healthy" for status in dependencies.values()
    ) else "not_ready"

    response_status = (
        status.HTTP_200_OK if overall_status == "ready"
        else status.HTTP_503_SERVICE_UNAVAILABLE
    )

    return ReadinessResponse(
        status=overall_status,
        timestamp=datetime.utcnow(),
        service="audit-logger",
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
