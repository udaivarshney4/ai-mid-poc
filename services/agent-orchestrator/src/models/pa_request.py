"""
PriorAuthorizationRequest model for PA workflow.
Represents complete PA request with form data, patient info, and submission details.
"""

from typing import Optional, List, Any
from pydantic import BaseModel, Field, field_validator
from datetime import datetime, timedelta
from enum import Enum
import uuid


class PAStatus(str, Enum):
    """PA request status."""
    DRAFT = "draft"
    PENDING_REVIEW = "pending_review"
    PENDING_SUBMISSION = "pending_submission"
    SUBMITTED = "submitted"
    FAILED = "failed"
    RESUBMIT = "resubmit"
    APPROVED = "approved"
    DENIED = "denied"


class TherapeuticArea(str, Enum):
    """Therapeutic area for medication."""
    GLP1 = "glp1"
    CGRP = "cgrp"


class FieldType(str, Enum):
    """Form field type."""
    TEXT = "text"
    TEXTAREA = "textarea"
    SELECT = "select"
    RADIO = "radio"
    CHECKBOX = "checkbox"
    DATE = "date"
    NUMBER = "number"


class FieldSource(str, Enum):
    """Source of field value."""
    AI_SUGGESTION = "ai_suggestion"
    PROVIDER_ENTRY = "provider_entry"
    PREFILLED = "prefilled"


class PatientInfo(BaseModel):
    """Patient information."""
    patientId: str = Field(..., description="Patient MRN")
    firstName: str
    lastName: str
    dateOfBirth: str
    gender: Optional[str] = None
    phone: Optional[str] = None
    address: Optional[str] = None


class ProviderInfo(BaseModel):
    """Provider information."""
    providerId: str = Field(..., description="Provider ID")
    npi: str = Field(..., description="10-digit NPI")
    firstName: str
    lastName: str
    specialty: Optional[str] = None
    phone: Optional[str] = None
    fax: Optional[str] = None

    @field_validator('npi', mode='before')
    @classmethod
    def validate_npi(cls, v: str) -> str:
        """Validate NPI is 10 digits."""
        if v and len(v) != 10:
            raise ValueError("NPI must be 10 digits")
        return v


class MedicationInfo(BaseModel):
    """Medication information."""
    medicationName: str
    ndc: Optional[str] = Field(None, description="National Drug Code")
    dosage: Optional[str] = None
    frequency: Optional[str] = None
    duration: Optional[str] = None
    therapeuticArea: TherapeuticArea


class FormField(BaseModel):
    """Individual form field."""
    fieldId: str = Field(..., description="Unique field identifier")
    fieldName: str = Field(..., description="Field label/name")
    fieldType: FieldType
    required: bool = Field(default=False, description="Is field required?")
    value: Optional[Any] = Field(None, description="Field value")
    source: Optional[FieldSource] = Field(None, description="Source of value")
    options: Optional[List[str]] = Field(None, description="Options for select/radio fields")
    helpText: Optional[str] = Field(None, description="Help text for field")
    aiSuggestionId: Optional[str] = Field(None, description="Reference to AI suggestion")


class FormData(BaseModel):
    """PA form data."""
    formTemplateId: str = Field(..., description="Form template identifier")
    formVersion: str = Field(default="1.0", description="Form version")
    fields: List[FormField] = Field(default_factory=list, description="Form fields")
    completionPercentage: float = Field(default=0.0, description="Form completion percentage")


class SubmissionInfo(BaseModel):
    """PA submission information."""
    submittedAt: Optional[datetime] = None
    submittedBy: Optional[str] = Field(None, description="Provider ID who submitted")
    payerConfirmationNumber: Optional[str] = None
    submissionMethod: Optional[str] = Field(None, description="api or edi")
    responseReceived: bool = Field(default=False)
    responseData: Optional[dict] = None


class PriorAuthorizationRequest(BaseModel):
    """
    Complete Prior Authorization Request model.
    Represents entire PA workflow from creation to submission.
    """
    # Identifiers
    requestId: str = Field(
        default_factory=lambda: str(uuid.uuid4()),
        description="Unique PA request identifier"
    )

    # Patient Information
    patient: PatientInfo

    # Provider Information
    provider: ProviderInfo

    # Medication Information
    medication: MedicationInfo

    # Payer Information
    payerId: str = Field(..., description="Payer identifier")
    payerName: str = Field(..., description="Payer name")

    # Clinical Summary
    clinicalSummary: Optional[dict] = Field(
        None,
        description="Clinical data summary (diagnoses, labs, medications)"
    )

    # Form Data
    formData: FormData

    # Status
    status: PAStatus = Field(default=PAStatus.DRAFT)
    statusHistory: List[dict] = Field(
        default_factory=list,
        description="Status change history"
    )

    # Submission
    submission: Optional[SubmissionInfo] = None

    # Metadata
    createdAt: datetime = Field(default_factory=datetime.utcnow)
    updatedAt: datetime = Field(default_factory=datetime.utcnow)
    createdBy: str = Field(..., description="Provider ID who created request")
    lastModifiedBy: str = Field(..., description="Provider ID who last modified")

    # Draft Management
    isDraft: bool = Field(default=True)
    draftExpiresAt: Optional[datetime] = Field(
        None,
        description="Draft expiration (90 days from creation)"
    )

    # Tracing
    correlationId: str = Field(..., description="Correlation ID for distributed tracing")

    def model_post_init(self, __context):
        """Post-initialization logic."""
        # Set draft expiration if draft
        if self.isDraft and not self.draftExpiresAt:
            self.draftExpiresAt = self.createdAt + timedelta(days=90)

    def update_status(self, new_status: PAStatus, updated_by: str) -> None:
        """
        Update PA request status and record in history.

        Args:
            new_status: New status
            updated_by: Provider ID making the change
        """
        old_status = self.status

        # Add to history
        self.statusHistory.append({
            "fromStatus": old_status.value,
            "toStatus": new_status.value,
            "timestamp": datetime.utcnow().isoformat(),
            "updatedBy": updated_by
        })

        # Update status
        self.status = new_status
        self.updatedAt = datetime.utcnow()
        self.lastModifiedBy = updated_by

        # Update draft flag
        if new_status != PAStatus.DRAFT:
            self.isDraft = False

    def calculate_completion_percentage(self) -> float:
        """
        Calculate form completion percentage based on required fields.

        Returns:
            Completion percentage (0-100)
        """
        if not self.formData.fields:
            return 0.0

        required_fields = [f for f in self.formData.fields if f.required]
        if not required_fields:
            return 100.0

        filled_required = [
            f for f in required_fields
            if f.value is not None and str(f.value).strip() != ""
        ]

        percentage = (len(filled_required) / len(required_fields)) * 100
        self.formData.completionPercentage = round(percentage, 2)

        return self.formData.completionPercentage

    def is_ready_for_submission(self) -> bool:
        """
        Check if PA request is ready for submission.

        Returns:
            True if ready for submission
        """
        # Must not be draft
        if self.isDraft:
            return False

        # Must have 100% completion
        completion = self.calculate_completion_percentage()
        if completion < 100.0:
            return False

        # Must be in correct status
        if self.status not in [PAStatus.PENDING_SUBMISSION, PAStatus.FAILED, PAStatus.RESUBMIT]:
            return False

        return True

    class Config:
        json_schema_extra = {
            "example": {
                "requestId": "550e8400-e29b-41d4-a716-446655440000",
                "patient": {
                    "patientId": "MRN12345",
                    "firstName": "John",
                    "lastName": "Doe",
                    "dateOfBirth": "1980-01-15",
                    "gender": "male",
                    "phone": "555-0100"
                },
                "provider": {
                    "providerId": "PROV123",
                    "npi": "1234567890",
                    "firstName": "Jane",
                    "lastName": "Smith",
                    "specialty": "Endocrinology"
                },
                "medication": {
                    "medicationName": "Ozempic",
                    "ndc": "00169-4060-13",
                    "dosage": "1mg",
                    "frequency": "once weekly",
                    "therapeuticArea": "glp1"
                },
                "payerId": "PAYER001",
                "payerName": "UnitedHealthcare",
                "formData": {
                    "formTemplateId": "glp1-standard-v1",
                    "formVersion": "1.0",
                    "fields": [
                        {
                            "fieldId": "diagnosis_code",
                            "fieldName": "Primary Diagnosis Code",
                            "fieldType": "text",
                            "required": True,
                            "value": "E11.9",
                            "source": "ai_suggestion"
                        }
                    ],
                    "completionPercentage": 85.0
                },
                "status": "pending_review",
                "createdBy": "PROV123",
                "lastModifiedBy": "PROV123",
                "isDraft": False,
                "correlationId": "corr-abc123"
            }
        }
