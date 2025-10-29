"""
Audit Logger client library for other services.
Provides easy-to-use interface for logging audit events.
"""

from typing import Optional, Dict, Any
from datetime import datetime
import httpx
from tenacity import retry, stop_after_attempt, wait_exponential
import logging

logger = logging.getLogger(__name__)


class AuditLoggerClient:
    """
    Client for interacting with the Audit Logger service.
    Provides methods to create audit events with automatic retry logic.
    """

    def __init__(
        self,
        base_url: str,
        timeout: float = 10.0,
        max_retries: int = 3
    ):
        """
        Initialize audit logger client.

        Args:
            base_url: Base URL of audit logger service (e.g., http://localhost:8003/v1)
            timeout: Request timeout in seconds
            max_retries: Maximum number of retry attempts
        """
        self.base_url = base_url.rstrip('/')
        self.timeout = timeout
        self.max_retries = max_retries
        self.client = httpx.AsyncClient(timeout=timeout)

    async def close(self):
        """Close the HTTP client."""
        await self.client.aclose()

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=10)
    )
    async def create_audit_event(
        self,
        event_type: str,
        event_category: str,
        actor_user_id: str,
        actor_user_type: str,
        actor_ip_address: str,
        actor_user_agent: str,
        resource_type: str,
        resource_id: str,
        patient_id: str,
        action: str,
        outcome: str,
        correlation_id: str,
        session_id: str,
        source: str,
        severity: str = "info",
        action_details: Optional[Dict[str, Any]] = None,
        outcome_description: Optional[str] = None
    ) -> Optional[str]:
        """
        Create an audit event.

        Args:
            event_type: Type of event (pa_created, pa_updated, etc.)
            event_category: Category (access, modification, submission, authentication)
            actor_user_id: User ID performing the action
            actor_user_type: Type of user (provider, system, admin)
            actor_ip_address: IP address of the actor
            actor_user_agent: User agent string
            resource_type: Type of resource (pa_request, patient_data, etc.)
            resource_id: ID of the resource
            patient_id: Patient MRN
            action: Action performed (create, read, update, delete, submit, access)
            outcome: Outcome of action (success, failure)
            correlation_id: Correlation ID for distributed tracing
            session_id: Session ID
            source: Source service name
            severity: Severity level (info, warn, error)
            action_details: Additional action-specific metadata
            outcome_description: Description of outcome (especially for failures)

        Returns:
            Event ID if successful, None if failed
        """
        try:
            payload = {
                "eventType": event_type,
                "eventCategory": event_category,
                "severity": severity,
                "actor": {
                    "userId": actor_user_id,
                    "userType": actor_user_type,
                    "ipAddress": actor_ip_address,
                    "userAgent": actor_user_agent
                },
                "resource": {
                    "resourceType": resource_type,
                    "resourceId": resource_id,
                    "patientId": patient_id
                },
                "action": action,
                "actionDetails": action_details,
                "outcome": outcome,
                "outcomeDescription": outcome_description,
                "correlationId": correlation_id,
                "sessionId": session_id,
                "source": source
            }

            response = await self.client.post(
                f"{self.base_url}/audit-events",
                json=payload,
                headers={"X-Correlation-ID": correlation_id}
            )

            if response.status_code == 201:
                result = response.json()
                event_id = result.get("eventId")
                logger.info(
                    f"Audit event created: eventId={event_id}, eventType={event_type}",
                    extra={"correlationId": correlation_id}
                )
                return event_id
            else:
                logger.error(
                    f"Failed to create audit event: status={response.status_code}, "
                    f"response={response.text}",
                    extra={"correlationId": correlation_id}
                )
                return None

        except Exception as e:
            logger.error(
                f"Exception creating audit event: error={str(e)}",
                extra={"correlationId": correlation_id}
            )
            return None

    async def log_pa_created(
        self,
        pa_request_id: str,
        patient_id: str,
        provider_id: str,
        ip_address: str,
        user_agent: str,
        correlation_id: str,
        session_id: str,
        therapeutic_area: Optional[str] = None
    ) -> Optional[str]:
        """
        Convenience method to log PA request creation.

        Args:
            pa_request_id: PA request ID
            patient_id: Patient MRN
            provider_id: Provider ID
            ip_address: Provider's IP address
            user_agent: Provider's user agent
            correlation_id: Correlation ID
            session_id: Session ID
            therapeutic_area: Therapeutic area (glp1, cgrp)

        Returns:
            Event ID if successful
        """
        action_details = {}
        if therapeutic_area:
            action_details["therapeuticArea"] = therapeutic_area

        return await self.create_audit_event(
            event_type="pa_created",
            event_category="modification",
            actor_user_id=provider_id,
            actor_user_type="provider",
            actor_ip_address=ip_address,
            actor_user_agent=user_agent,
            resource_type="pa_request",
            resource_id=pa_request_id,
            patient_id=patient_id,
            action="create",
            outcome="success",
            correlation_id=correlation_id,
            session_id=session_id,
            source="agent-orchestrator",
            severity="info",
            action_details=action_details if action_details else None
        )

    async def log_clinical_data_accessed(
        self,
        patient_id: str,
        user_id: str,
        user_type: str,
        ip_address: str,
        user_agent: str,
        correlation_id: str,
        session_id: str,
        data_types: Optional[list] = None
    ) -> Optional[str]:
        """
        Convenience method to log clinical data access (PHI access tracking).

        Args:
            patient_id: Patient MRN
            user_id: User accessing the data
            user_type: Type of user (provider, system)
            ip_address: User's IP address
            user_agent: User's user agent
            correlation_id: Correlation ID
            session_id: Session ID
            data_types: List of data types accessed (diagnoses, medications, labs, etc.)

        Returns:
            Event ID if successful
        """
        action_details = {}
        if data_types:
            action_details["dataTypes"] = data_types

        return await self.create_audit_event(
            event_type="clinical_data_accessed",
            event_category="access",
            actor_user_id=user_id,
            actor_user_type=user_type,
            actor_ip_address=ip_address,
            actor_user_agent=user_agent,
            resource_type="patient_data",
            resource_id=patient_id,
            patient_id=patient_id,
            action="access",
            outcome="success",
            correlation_id=correlation_id,
            session_id=session_id,
            source="data-ingestor",
            severity="info",
            action_details=action_details if action_details else None
        )

    async def log_ai_suggestion_generated(
        self,
        pa_request_id: str,
        patient_id: str,
        provider_id: str,
        ip_address: str,
        user_agent: str,
        correlation_id: str,
        session_id: str,
        field_count: Optional[int] = None,
        model: Optional[str] = None
    ) -> Optional[str]:
        """
        Convenience method to log AI suggestion generation.

        Args:
            pa_request_id: PA request ID
            patient_id: Patient MRN
            provider_id: Provider ID
            ip_address: Provider's IP address
            user_agent: Provider's user agent
            correlation_id: Correlation ID
            session_id: Session ID
            field_count: Number of fields with suggestions
            model: AI model used

        Returns:
            Event ID if successful
        """
        action_details = {}
        if field_count:
            action_details["fieldCount"] = field_count
        if model:
            action_details["model"] = model

        return await self.create_audit_event(
            event_type="ai_suggestion_generated",
            event_category="modification",
            actor_user_id="system",
            actor_user_type="system",
            actor_ip_address=ip_address,
            actor_user_agent=user_agent,
            resource_type="ai_suggestion",
            resource_id=pa_request_id,
            patient_id=patient_id,
            action="create",
            outcome="success",
            correlation_id=correlation_id,
            session_id=session_id,
            source="agent-orchestrator",
            severity="info",
            action_details=action_details if action_details else None
        )

    async def log_pa_submitted(
        self,
        pa_request_id: str,
        patient_id: str,
        provider_id: str,
        ip_address: str,
        user_agent: str,
        correlation_id: str,
        session_id: str,
        payer_id: Optional[str] = None,
        submission_method: Optional[str] = None
    ) -> Optional[str]:
        """
        Convenience method to log PA submission.

        Args:
            pa_request_id: PA request ID
            patient_id: Patient MRN
            provider_id: Provider ID
            ip_address: Provider's IP address
            user_agent: Provider's user agent
            correlation_id: Correlation ID
            session_id: Session ID
            payer_id: Payer ID
            submission_method: Submission method (api, edi)

        Returns:
            Event ID if successful
        """
        action_details = {}
        if payer_id:
            action_details["payerId"] = payer_id
        if submission_method:
            action_details["submissionMethod"] = submission_method

        return await self.create_audit_event(
            event_type="pa_submitted",
            event_category="submission",
            actor_user_id=provider_id,
            actor_user_type="provider",
            actor_ip_address=ip_address,
            actor_user_agent=user_agent,
            resource_type="pa_request",
            resource_id=pa_request_id,
            patient_id=patient_id,
            action="submit",
            outcome="success",
            correlation_id=correlation_id,
            session_id=session_id,
            source="agent-orchestrator",
            severity="info",
            action_details=action_details if action_details else None
        )


# Singleton instance for convenience
_audit_client: Optional[AuditLoggerClient] = None


def get_audit_client(base_url: str) -> AuditLoggerClient:
    """
    Get or create singleton audit logger client.

    Args:
        base_url: Base URL of audit logger service

    Returns:
        AuditLoggerClient instance
    """
    global _audit_client
    if _audit_client is None:
        _audit_client = AuditLoggerClient(base_url)
    return _audit_client
