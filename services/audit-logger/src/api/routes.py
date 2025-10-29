"""
Audit event API routes.
Provides endpoints for creating and querying audit events.
"""

from fastapi import APIRouter, HTTPException, status, Query, Depends
from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional, List
import logging

from models.audit_event import (
    AuditEvent, EventType, EventCategory, Outcome
)
from audit_handler import AuditEventHandler

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/v1", tags=["audit-events"])


# Request/Response models
class CreateAuditEventRequest(BaseModel):
    """Request model for creating audit events."""
    # Inherits all fields from AuditEvent except auto-generated ones
    eventType: EventType
    eventCategory: EventCategory
    severity: str
    actor: dict
    resource: dict
    action: str
    actionDetails: Optional[dict] = None
    outcome: Outcome
    outcomeDescription: Optional[str] = None
    correlationId: str
    sessionId: str
    source: str


class CreateAuditEventResponse(BaseModel):
    """Response model for created audit event."""
    eventId: str
    timestamp: datetime
    message: str = "Audit event created successfully"


class AuditEventListResponse(BaseModel):
    """Response model for audit event list."""
    events: List[dict]
    total: int
    limit: int
    skip: int


# Dependency to get audit handler (will be injected from main.py)
async def get_audit_handler() -> AuditEventHandler:
    """
    Dependency to get AuditEventHandler instance.
    This will be overridden in main.py with actual handler.
    """
    raise HTTPException(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        detail="Audit handler not configured"
    )


@router.post(
    "/audit-events",
    response_model=CreateAuditEventResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create audit event",
    description="Create a new audit event for HIPAA compliance tracking (append-only)"
)
async def create_audit_event(
    request: CreateAuditEventRequest,
    handler: AuditEventHandler = Depends(get_audit_handler)
) -> CreateAuditEventResponse:
    """
    Create a new audit event.

    This endpoint is used by all services to log audit events for:
    - PHI access tracking
    - PA workflow actions
    - User authentication events
    - System modifications

    All audit events are immutable and append-only.
    """
    try:
        # Create AuditEvent from request
        audit_event = AuditEvent(**request.model_dump())

        # Persist to MongoDB
        event_id = await handler.create_audit_event(audit_event)

        logger.info(
            f"Audit event created via API: eventId={event_id}, "
            f"eventType={request.eventType.value}",
            extra={"correlationId": request.correlationId}
        )

        return CreateAuditEventResponse(
            eventId=event_id,
            timestamp=audit_event.timestamp
        )

    except Exception as e:
        logger.error(
            f"Failed to create audit event: error={str(e)}",
            extra={"correlationId": request.correlationId}
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create audit event: {str(e)}"
        )


@router.get(
    "/audit-events",
    response_model=AuditEventListResponse,
    status_code=status.HTTP_200_OK,
    summary="Query audit events",
    description="Query audit events with filters for compliance reporting and investigation"
)
async def get_audit_events(
    patientId: Optional[str] = Query(None, description="Filter by patient MRN"),
    userId: Optional[str] = Query(None, description="Filter by user ID"),
    eventType: Optional[EventType] = Query(None, description="Filter by event type"),
    eventCategory: Optional[EventCategory] = Query(None, description="Filter by event category"),
    outcome: Optional[Outcome] = Query(None, description="Filter by outcome"),
    startDate: Optional[datetime] = Query(None, description="Filter events after this timestamp (ISO 8601)"),
    endDate: Optional[datetime] = Query(None, description="Filter events before this timestamp (ISO 8601)"),
    correlationId: Optional[str] = Query(None, description="Filter by correlation ID"),
    limit: int = Query(100, ge=1, le=1000, description="Maximum number of results"),
    skip: int = Query(0, ge=0, description="Number of results to skip (pagination)"),
    handler: AuditEventHandler = Depends(get_audit_handler)
) -> AuditEventListResponse:
    """
    Query audit events with filters.

    Supports filtering by:
    - Patient ID (for PHI access audit trail)
    - User ID (for user activity tracking)
    - Event type/category
    - Date range
    - Correlation ID (for distributed tracing)

    Results are sorted by timestamp (newest first) and support pagination.
    """
    try:
        # Query audit events
        events = await handler.get_audit_events(
            patient_id=patientId,
            user_id=userId,
            event_type=eventType,
            event_category=eventCategory,
            outcome=outcome,
            start_date=startDate,
            end_date=endDate,
            correlation_id=correlationId,
            limit=limit,
            skip=skip
        )

        logger.info(
            f"Retrieved {len(events)} audit events with filters: "
            f"patientId={patientId}, userId={userId}, eventType={eventType}"
        )

        return AuditEventListResponse(
            events=events,
            total=len(events),
            limit=limit,
            skip=skip
        )

    except Exception as e:
        logger.error(f"Failed to retrieve audit events: error={str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve audit events: {str(e)}"
        )


@router.get(
    "/audit-events/{eventId}",
    response_model=dict,
    status_code=status.HTTP_200_OK,
    summary="Get audit event by ID",
    description="Retrieve a specific audit event by its unique identifier"
)
async def get_audit_event(
    eventId: str,
    handler: AuditEventHandler = Depends(get_audit_handler)
) -> dict:
    """
    Retrieve a specific audit event by eventId.
    """
    try:
        event = await handler.get_audit_event_by_id(eventId)

        if not event:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Audit event not found: {eventId}"
            )

        logger.info(f"Retrieved audit event by ID: eventId={eventId}")

        return event

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to retrieve audit event: eventId={eventId}, error={str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve audit event: {str(e)}"
        )


@router.get(
    "/audit-events/patient/{patientId}/trail",
    response_model=AuditEventListResponse,
    status_code=status.HTTP_200_OK,
    summary="Get patient audit trail",
    description="Retrieve complete audit trail for a specific patient (HIPAA compliance)"
)
async def get_patient_audit_trail(
    patientId: str,
    startDate: Optional[datetime] = Query(None, description="Filter events after this timestamp"),
    endDate: Optional[datetime] = Query(None, description="Filter events before this timestamp"),
    limit: int = Query(100, ge=1, le=1000, description="Maximum number of results"),
    handler: AuditEventHandler = Depends(get_audit_handler)
) -> AuditEventListResponse:
    """
    Retrieve complete audit trail for a patient.

    This endpoint is used for HIPAA compliance to track all PHI access
    and modifications for a specific patient.
    """
    try:
        events = await handler.get_patient_audit_trail(
            patient_id=patientId,
            start_date=startDate,
            end_date=endDate,
            limit=limit
        )

        logger.info(f"Retrieved patient audit trail: patientId={patientId}, count={len(events)}")

        return AuditEventListResponse(
            events=events,
            total=len(events),
            limit=limit,
            skip=0
        )

    except Exception as e:
        logger.error(f"Failed to retrieve patient audit trail: patientId={patientId}, error={str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve patient audit trail: {str(e)}"
        )


@router.get(
    "/audit-events/correlation/{correlationId}",
    response_model=AuditEventListResponse,
    status_code=status.HTTP_200_OK,
    summary="Get correlation trace",
    description="Retrieve all audit events for a correlation ID (distributed tracing)"
)
async def get_correlation_trace(
    correlationId: str,
    handler: AuditEventHandler = Depends(get_audit_handler)
) -> AuditEventListResponse:
    """
    Retrieve all audit events for a correlation ID.

    Used for distributed tracing to follow a request across multiple services.
    """
    try:
        events = await handler.get_correlation_trace(correlationId)

        logger.info(f"Retrieved correlation trace: correlationId={correlationId}, count={len(events)}")

        return AuditEventListResponse(
            events=events,
            total=len(events),
            limit=1000,
            skip=0
        )

    except Exception as e:
        logger.error(f"Failed to retrieve correlation trace: correlationId={correlationId}, error={str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve correlation trace: {str(e)}"
        )
