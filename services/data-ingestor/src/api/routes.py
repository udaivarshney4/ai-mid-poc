"""
Data Ingestor API routes.
Provides endpoints for retrieving patient clinical data from Epic FHIR.
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../../../../shared/python'))

from fastapi import APIRouter, HTTPException, status, Query, Request
from pydantic import BaseModel
from datetime import datetime, timedelta
from typing import Optional
import logging
import time
import uuid

from models.patient_clinical_data import PatientClinicalData
from fhir_client import EpicFHIRClient, FHIRClientError, FHIRResourceNotFoundError
from data_mapper import FHIRDataMapper
from cache_manager import CacheManager
from audit_client import AuditLoggerClient
from resilience import CircuitBreakerOpenError

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/v1", tags=["clinical-data"])


class ClinicalDataResponse(BaseModel):
    """Response model for clinical data."""
    data: PatientClinicalData
    cached: bool
    retrievalTimeMs: Optional[int] = None


class CacheDeleteResponse(BaseModel):
    """Response model for cache deletion."""
    deleted: bool
    message: str


# Global instances (will be injected from main.py)
fhir_client: Optional[EpicFHIRClient] = None
cache_manager: Optional[CacheManager] = None
audit_client: Optional[AuditLoggerClient] = None


def set_dependencies(
    fhir: EpicFHIRClient,
    cache: CacheManager,
    audit: AuditLoggerClient
):
    """
    Set global dependencies.
    Called from main.py during startup.
    """
    global fhir_client, cache_manager, audit_client
    fhir_client = fhir
    cache_manager = cache
    audit_client = audit


@router.get(
    "/fhir/patient/{patientId}/clinical-data",
    response_model=ClinicalDataResponse,
    status_code=status.HTTP_200_OK,
    summary="Get patient clinical data",
    description="Retrieve complete clinical data for a patient from Epic FHIR (with caching)"
)
async def get_clinical_data(
    request: Request,
    patientId: str,
    sessionId: Optional[str] = Query(None, description="Session ID for cache isolation"),
    bypassCache: bool = Query(False, description="Bypass cache and fetch fresh data")
) -> ClinicalDataResponse:
    """
    Retrieve patient clinical data from Epic FHIR.

    This endpoint:
    1. Checks Redis cache first (15-minute TTL)
    2. If cache miss or bypass, fetches from Epic FHIR
    3. Maps raw FHIR to normalized clinical data
    4. Caches the result
    5. Logs audit event for PHI access

    Args:
        patientId: Epic Patient FHIR ID
        sessionId: Optional session ID for cache isolation
        bypassCache: Force fresh data retrieval

    Returns:
        ClinicalDataResponse with patient clinical data
    """
    if not fhir_client or not cache_manager:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Service dependencies not initialized"
        )

    # Generate session ID if not provided
    if not sessionId:
        sessionId = str(uuid.uuid4())

    # Get correlation ID from request
    correlation_id = request.headers.get("X-Correlation-ID", str(uuid.uuid4()))

    # Get user info from headers (in production, extract from auth token)
    user_id = request.headers.get("X-User-ID", "system")
    user_ip = request.client.host if request.client else "unknown"
    user_agent = request.headers.get("User-Agent", "unknown")

    start_time = time.time()
    cached = False

    try:
        # Check cache first (unless bypass requested)
        if not bypassCache:
            cached_data = await cache_manager.get(patientId, sessionId)
            if cached_data:
                logger.info(
                    f"Returning cached clinical data for patient: {patientId}",
                    extra={"correlationId": correlation_id}
                )

                return ClinicalDataResponse(
                    data=cached_data,
                    cached=True,
                    retrievalTimeMs=int((time.time() - start_time) * 1000)
                )

        # Cache miss or bypass - fetch from FHIR
        logger.info(
            f"Fetching clinical data from FHIR for patient: {patientId}",
            extra={"correlationId": correlation_id}
        )

        # Fetch FHIR resources in parallel (in production, use asyncio.gather)
        patient = await fhir_client.get_patient(patientId)
        conditions = await fhir_client.search_conditions(patientId)
        medication_requests = await fhir_client.search_medication_requests(patientId)

        # Fetch observations (labs and vitals)
        lab_observations = await fhir_client.search_observations(
            patientId,
            category="laboratory"
        )
        vital_observations = await fhir_client.search_observations(
            patientId,
            category="vital-signs"
        )
        all_observations = lab_observations + vital_observations

        allergy_intolerances = await fhir_client.search_allergy_intolerances(patientId)

        # Map FHIR resources to normalized data
        diagnoses, medications, labs, vitals, allergies, fhir_resources = \
            FHIRDataMapper.map_all_resources(
                patient,
                conditions,
                medication_requests,
                all_observations,
                allergy_intolerances
            )

        # Get patient MRN from identifier
        patient_mrn = patientId  # In production, extract MRN from patient identifiers

        # Calculate retrieval duration
        retrieval_duration_ms = int((time.time() - start_time) * 1000)

        # Create PatientClinicalData
        cache_expires_at = datetime.utcnow() + timedelta(minutes=15)

        clinical_data = PatientClinicalData(
            patientId=patient_mrn,
            fhirPatientId=patientId,
            sessionId=sessionId,
            fhirResources=fhir_resources,
            diagnoses=diagnoses,
            currentMedications=medications,
            labs=labs,
            vitalSigns=vitals,
            allergies=allergies,
            retrievedAt=datetime.utcnow(),
            retrievalSource=fhir_client.base_url,
            retrievalDuration=retrieval_duration_ms,
            cacheExpiresAt=cache_expires_at,
            correlationId=correlation_id
        )

        # Cache the data
        await cache_manager.set(patient_mrn, sessionId, clinical_data)

        # Log audit event for PHI access
        if audit_client:
            try:
                data_types = []
                if diagnoses:
                    data_types.append("diagnoses")
                if medications:
                    data_types.append("medications")
                if labs:
                    data_types.append("labs")
                if vitals:
                    data_types.append("vitals")
                if allergies:
                    data_types.append("allergies")

                await audit_client.log_clinical_data_accessed(
                    patient_id=patient_mrn,
                    user_id=user_id,
                    user_type="provider",  # In production, determine from auth token
                    ip_address=user_ip,
                    user_agent=user_agent,
                    correlation_id=correlation_id,
                    session_id=sessionId,
                    data_types=data_types
                )
            except Exception as e:
                logger.error(f"Failed to log audit event: {e}")
                # Don't fail the request if audit logging fails

        logger.info(
            f"Successfully retrieved clinical data for patient: {patientId}, "
            f"duration: {retrieval_duration_ms}ms",
            extra={"correlationId": correlation_id}
        )

        return ClinicalDataResponse(
            data=clinical_data,
            cached=False,
            retrievalTimeMs=retrieval_duration_ms
        )

    except FHIRResourceNotFoundError as e:
        logger.error(
            f"Patient not found in FHIR: {patientId}",
            extra={"correlationId": correlation_id}
        )
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Patient not found: {patientId}"
        )

    except CircuitBreakerOpenError as e:
        logger.error(
            f"Circuit breaker open for FHIR client: {str(e)}",
            extra={"correlationId": correlation_id}
        )
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="FHIR service temporarily unavailable due to repeated failures"
        )

    except FHIRClientError as e:
        logger.error(
            f"FHIR client error for patient {patientId}: {str(e)}",
            extra={"correlationId": correlation_id}
        )
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Failed to retrieve data from FHIR: {str(e)}"
        )

    except Exception as e:
        logger.error(
            f"Unexpected error retrieving clinical data for patient {patientId}: {str(e)}",
            exc_info=True,
            extra={"correlationId": correlation_id}
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve clinical data"
        )


@router.delete(
    "/fhir/patient/{patientId}/clinical-data/cache",
    response_model=CacheDeleteResponse,
    status_code=status.HTTP_200_OK,
    summary="Delete cached clinical data",
    description="Invalidate cached clinical data for a patient (all sessions or specific session)"
)
async def delete_cached_data(
    request: Request,
    patientId: str,
    sessionId: Optional[str] = Query(None, description="Specific session ID to delete (omit for all)")
) -> CacheDeleteResponse:
    """
    Delete cached clinical data for a patient.

    Args:
        patientId: Patient MRN
        sessionId: Optional session ID (if omitted, deletes all sessions)

    Returns:
        CacheDeleteResponse with deletion status
    """
    if not cache_manager:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Cache service not available"
        )

    correlation_id = request.headers.get("X-Correlation-ID", str(uuid.uuid4()))

    try:
        if sessionId:
            # Delete specific session
            deleted = await cache_manager.delete(patientId, sessionId)
            message = (
                f"Cache deleted for patient {patientId}, session {sessionId}"
                if deleted
                else f"No cache found for patient {patientId}, session {sessionId}"
            )
        else:
            # Delete all sessions for patient
            deleted_count = await cache_manager.delete_all_for_patient(patientId)
            deleted = deleted_count > 0
            message = (
                f"Deleted {deleted_count} cache entries for patient {patientId}"
                if deleted
                else f"No cache found for patient {patientId}"
            )

        logger.info(message, extra={"correlationId": correlation_id})

        return CacheDeleteResponse(
            deleted=deleted,
            message=message
        )

    except Exception as e:
        logger.error(
            f"Failed to delete cache for patient {patientId}: {str(e)}",
            extra={"correlationId": correlation_id}
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete cached data"
        )
