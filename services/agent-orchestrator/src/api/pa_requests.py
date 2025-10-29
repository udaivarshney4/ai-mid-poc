"""
PA request API endpoints.
Handles creation, retrieval, and updates of Prior Authorization requests.
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../../../../shared/python'))

from fastapi import APIRouter, HTTPException, status, Request
from pydantic import BaseModel
from datetime import datetime
from typing import Optional
import logging
import uuid

from pymongo.database import Database
from models.pa_request import (
    PriorAuthorizationRequest,
    PAStatus,
    PatientInfo,
    ProviderInfo,
    MedicationInfo,
    FormData
)
from audit_client import AuditLoggerClient

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/v1", tags=["pa-requests"])


# Request/Response models
class CreatePARequestRequest(BaseModel):
    """Request model for creating PA request."""
    patient: PatientInfo
    provider: ProviderInfo
    medication: MedicationInfo
    payerId: str
    payerName: str
    formData: FormData
    createdBy: str
    correlationId: Optional[str] = None


class UpdatePARequestRequest(BaseModel):
    """Request model for updating PA request."""
    formData: Optional[FormData] = None
    status: Optional[PAStatus] = None
    updatedBy: str


class PARequestResponse(BaseModel):
    """Response model for PA request."""
    request: dict
    message: str = "Success"


# Global dependencies (injected from main.py)
db: Optional[Database] = None
audit_client: Optional[AuditLoggerClient] = None


def set_dependencies(database: Database, audit: AuditLoggerClient):
    """Set global dependencies."""
    global db, audit_client
    db = database
    audit_client = audit


@router.post(
    "/pa-requests",
    response_model=PARequestResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create PA request",
    description="Create a new Prior Authorization request with form data"
)
async def create_pa_request(
    request: Request,
    body: CreatePARequestRequest
) -> PARequestResponse:
    """
    Create a new PA request.

    This endpoint:
    1. Creates PA request with form structure
    2. Stores in MongoDB
    3. Logs audit event
    4. Returns PA request ID

    Args:
        body: PA request creation data

    Returns:
        Created PA request
    """
    if not db:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database not available"
        )

    correlation_id = body.correlationId or request.headers.get("X-Correlation-ID", str(uuid.uuid4()))
    user_ip = request.client.host if request.client else "unknown"
    user_agent = request.headers.get("User-Agent", "unknown")

    try:
        # Create PA request object
        pa_request = PriorAuthorizationRequest(
            patient=body.patient,
            provider=body.provider,
            medication=body.medication,
            payerId=body.payerId,
            payerName=body.payerName,
            formData=body.formData,
            createdBy=body.createdBy,
            lastModifiedBy=body.createdBy,
            correlationId=correlation_id,
            status=PAStatus.DRAFT,
            isDraft=True
        )

        # Calculate initial completion
        pa_request.calculate_completion_percentage()

        # Store in MongoDB
        result = db.pa_requests.insert_one(pa_request.model_dump(mode='json'))

        logger.info(
            f"Created PA request: {pa_request.requestId} for patient {body.patient.patientId}",
            extra={"correlationId": correlation_id}
        )

        # Log audit event
        if audit_client:
            try:
                await audit_client.log_pa_created(
                    pa_request_id=pa_request.requestId,
                    patient_id=body.patient.patientId,
                    provider_id=body.provider.providerId,
                    ip_address=user_ip,
                    user_agent=user_agent,
                    correlation_id=correlation_id,
                    session_id=correlation_id,
                    therapeutic_area=body.medication.therapeuticArea.value
                )
            except Exception as e:
                logger.error(f"Failed to log audit event: {e}")

        return PARequestResponse(
            request=pa_request.model_dump(mode='json'),
            message=f"PA request created: {pa_request.requestId}"
        )

    except Exception as e:
        logger.error(
            f"Failed to create PA request: {str(e)}",
            exc_info=True,
            extra={"correlationId": correlation_id}
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create PA request: {str(e)}"
        )


@router.get(
    "/pa-requests/{requestId}",
    response_model=PARequestResponse,
    status_code=status.HTTP_200_OK,
    summary="Get PA request",
    description="Retrieve a PA request by ID"
)
async def get_pa_request(
    request: Request,
    requestId: str
) -> PARequestResponse:
    """
    Get PA request by ID.

    Args:
        requestId: PA request ID

    Returns:
        PA request data
    """
    if not db:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database not available"
        )

    correlation_id = request.headers.get("X-Correlation-ID", str(uuid.uuid4()))

    try:
        # Fetch from MongoDB
        pa_request_doc = db.pa_requests.find_one({"requestId": requestId})

        if not pa_request_doc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"PA request not found: {requestId}"
            )

        # Convert ObjectId to string
        pa_request_doc["_id"] = str(pa_request_doc["_id"])

        logger.info(
            f"Retrieved PA request: {requestId}",
            extra={"correlationId": correlation_id}
        )

        return PARequestResponse(
            request=pa_request_doc
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(
            f"Failed to retrieve PA request {requestId}: {str(e)}",
            extra={"correlationId": correlation_id}
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve PA request"
        )


@router.patch(
    "/pa-requests/{requestId}",
    response_model=PARequestResponse,
    status_code=status.HTTP_200_OK,
    summary="Update PA request",
    description="Update PA request form data or status"
)
async def update_pa_request(
    request: Request,
    requestId: str,
    body: UpdatePARequestRequest
) -> PARequestResponse:
    """
    Update PA request.

    This endpoint:
    1. Updates form data or status
    2. Recalculates completion percentage
    3. Updates timestamps
    4. Logs audit event

    Args:
        requestId: PA request ID
        body: Update data

    Returns:
        Updated PA request
    """
    if not db:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database not available"
        )

    correlation_id = request.headers.get("X-Correlation-ID", str(uuid.uuid4()))
    user_ip = request.client.host if request.client else "unknown"
    user_agent = request.headers.get("User-Agent", "unknown")

    try:
        # Fetch existing PA request
        pa_request_doc = db.pa_requests.find_one({"requestId": requestId})

        if not pa_request_doc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"PA request not found: {requestId}"
            )

        # Create PA request object
        pa_request = PriorAuthorizationRequest(**pa_request_doc)

        # Update form data if provided
        if body.formData:
            pa_request.formData = body.formData
            pa_request.calculate_completion_percentage()

        # Update status if provided
        if body.status:
            pa_request.update_status(body.status, body.updatedBy)

        # Update metadata
        pa_request.updatedAt = datetime.utcnow()
        pa_request.lastModifiedBy = body.updatedBy

        # Save to MongoDB
        db.pa_requests.update_one(
            {"requestId": requestId},
            {"$set": pa_request.model_dump(mode='json')}
        )

        logger.info(
            f"Updated PA request: {requestId}",
            extra={"correlationId": correlation_id}
        )

        # Log audit event
        if audit_client:
            try:
                await audit_client.create_audit_event(
                    event_type="pa_updated",
                    event_category="modification",
                    actor_user_id=body.updatedBy,
                    actor_user_type="provider",
                    actor_ip_address=user_ip,
                    actor_user_agent=user_agent,
                    resource_type="pa_request",
                    resource_id=requestId,
                    patient_id=pa_request.patient.patientId,
                    action="update",
                    outcome="success",
                    correlation_id=correlation_id,
                    session_id=correlation_id,
                    source="agent-orchestrator",
                    action_details={
                        "fields_updated": ["formData"] if body.formData else [],
                        "status_updated": body.status.value if body.status else None
                    }
                )
            except Exception as e:
                logger.error(f"Failed to log audit event: {e}")

        return PARequestResponse(
            request=pa_request.model_dump(mode='json'),
            message=f"PA request updated: {requestId}"
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(
            f"Failed to update PA request {requestId}: {str(e)}",
            exc_info=True,
            extra={"correlationId": correlation_id}
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update PA request: {str(e)}"
        )
