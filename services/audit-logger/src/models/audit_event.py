"""
AuditEvent data model for HIPAA-compliant audit logging.
Tracks all PHI access and PA workflow actions.
"""

from datetime import datetime
from enum import Enum
from typing import Optional, Any
from pydantic import BaseModel, Field, field_validator
import uuid


class EventType(str, Enum):
    """Audit event type classification."""
    PA_CREATED = "pa_created"
    PA_UPDATED = "pa_updated"
    PA_SUBMITTED = "pa_submitted"
    CLINICAL_DATA_ACCESSED = "clinical_data_accessed"
    AI_SUGGESTION_GENERATED = "ai_suggestion_generated"
    FORM_FIELD_EDITED = "form_field_edited"
    PHI_ACCESSED = "phi_accessed"
    USER_LOGIN = "user_login"


class EventCategory(str, Enum):
    """High-level event category."""
    ACCESS = "access"
    MODIFICATION = "modification"
    SUBMISSION = "submission"
    AUTHENTICATION = "authentication"


class Severity(str, Enum):
    """Event severity level."""
    INFO = "info"
    WARN = "warn"
    ERROR = "error"


class UserType(str, Enum):
    """Type of user performing the action."""
    PROVIDER = "provider"
    SYSTEM = "system"
    ADMIN = "admin"


class ResourceType(str, Enum):
    """Type of resource being acted upon."""
    PA_REQUEST = "pa_request"
    PATIENT_DATA = "patient_data"
    AI_SUGGESTION = "ai_suggestion"
    FORM_FIELD = "form_field"


class Action(str, Enum):
    """Action performed on resource."""
    CREATE = "create"
    READ = "read"
    UPDATE = "update"
    DELETE = "delete"
    SUBMIT = "submit"
    ACCESS = "access"


class Outcome(str, Enum):
    """Outcome of the action."""
    SUCCESS = "success"
    FAILURE = "failure"


class Actor(BaseModel):
    """Represents who performed the action."""
    userId: str = Field(..., description="Provider ID or system service account")
    userType: UserType
    ipAddress: str = Field(..., description="Source IP address")
    userAgent: str = Field(..., description="Browser/client user agent")


class Resource(BaseModel):
    """Represents what was acted upon."""
    resourceType: ResourceType
    resourceId: str = Field(..., description="ID of affected resource")
    patientId: str = Field(..., description="Patient MRN for PHI tracking")


class AuditEvent(BaseModel):
    """
    AuditEvent model for HIPAA compliance tracking.
    Represents an immutable audit log entry.
    """
    eventId: str = Field(
        default_factory=lambda: str(uuid.uuid4()),
        description="Unique event identifier (UUID)"
    )

    # Event Classification
    eventType: EventType
    eventCategory: EventCategory
    severity: Severity

    # Actor (Who)
    actor: Actor

    # Resource (What)
    resource: Resource

    # Action (How)
    action: Action
    actionDetails: Optional[dict[str, Any]] = Field(
        default=None,
        description="Action-specific metadata (e.g., field changed, old value, new value)"
    )

    # Outcome
    outcome: Outcome
    outcomeDescription: Optional[str] = Field(
        default=None,
        description="Error message if failure"
    )

    # Context
    correlationId: str = Field(..., description="Distributed tracing ID")
    sessionId: str = Field(..., description="User session ID")

    # Metadata
    timestamp: datetime = Field(
        default_factory=datetime.utcnow,
        description="Event timestamp"
    )
    source: str = Field(..., description="Service that generated event (e.g., 'agent-orchestrator')")

    @field_validator('timestamp')
    @classmethod
    def timestamp_not_future(cls, v: datetime) -> datetime:
        """Validate that timestamp is not in the future."""
        if v > datetime.utcnow():
            raise ValueError("timestamp must not be in future")
        return v

    @field_validator('eventId')
    @classmethod
    def validate_event_id(cls, v: str) -> str:
        """Validate that eventId is a valid UUID."""
        try:
            uuid.UUID(v)
        except ValueError:
            raise ValueError("eventId must be a valid UUID v4")
        return v

    class Config:
        json_schema_extra = {
            "example": {
                "eventId": "550e8400-e29b-41d4-a716-446655440000",
                "eventType": "pa_created",
                "eventCategory": "modification",
                "severity": "info",
                "actor": {
                    "userId": "PROV123",
                    "userType": "provider",
                    "ipAddress": "192.168.1.100",
                    "userAgent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
                },
                "resource": {
                    "resourceType": "pa_request",
                    "resourceId": "PA-2024-001",
                    "patientId": "MRN12345"
                },
                "action": "create",
                "actionDetails": {
                    "therapeuticArea": "glp1",
                    "payerId": "PAYER001"
                },
                "outcome": "success",
                "correlationId": "corr-abc123",
                "sessionId": "sess-xyz789",
                "timestamp": "2024-01-15T10:30:00Z",
                "source": "agent-orchestrator"
            }
        }
