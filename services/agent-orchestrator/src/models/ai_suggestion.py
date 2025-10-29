"""
AISuggestion model for AI-generated form field suggestions.
Tracks AI suggestions, provider actions, and confidence scores.
"""

from typing import Optional, Any
from pydantic import BaseModel, Field
from datetime import datetime
from enum import Enum
import uuid


class ProviderAction(str, Enum):
    """Provider action on AI suggestion."""
    PENDING = "pending"
    ACCEPTED = "accepted"
    MODIFIED = "modified"
    REJECTED = "rejected"


class ConfidenceLevel(str, Enum):
    """AI suggestion confidence level."""
    HIGH = "high"      # >= 0.8
    MEDIUM = "medium"  # 0.5 - 0.79
    LOW = "low"        # < 0.5


class AISuggestion(BaseModel):
    """
    AI suggestion for PA form field.
    Represents AI-generated value with confidence score and provider feedback.
    """
    # Identifiers
    suggestionId: str = Field(
        default_factory=lambda: str(uuid.uuid4()),
        description="Unique suggestion identifier"
    )
    paRequestId: str = Field(..., description="Associated PA request ID")
    fieldId: str = Field(..., description="Form field ID")
    fieldName: str = Field(..., description="Form field name")

    # AI Suggestion
    suggestedValue: Any = Field(..., description="AI-suggested value")
    confidence: float = Field(
        ...,
        ge=0.0,
        le=1.0,
        description="Confidence score (0-1)"
    )
    confidenceLevel: ConfidenceLevel = Field(..., description="Confidence level category")
    reasoning: Optional[str] = Field(
        None,
        description="AI reasoning/explanation for suggestion"
    )

    # Source Data
    sourceData: Optional[dict] = Field(
        None,
        description="Clinical data used to generate suggestion"
    )
    dataReferences: Optional[list] = Field(
        None,
        description="References to specific clinical data points"
    )

    # Provider Action
    providerAction: ProviderAction = Field(
        default=ProviderAction.PENDING,
        description="Provider action on suggestion"
    )
    providerModifiedValue: Optional[Any] = Field(
        None,
        description="Provider's modified value (if modified)"
    )
    providerFeedback: Optional[str] = Field(
        None,
        description="Provider feedback/notes"
    )
    actionTimestamp: Optional[datetime] = Field(
        None,
        description="When provider took action"
    )

    # Metadata
    createdAt: datetime = Field(default_factory=datetime.utcnow)
    modelUsed: str = Field(..., description="AI model used (e.g., gpt-4-1106-preview)")
    temperature: float = Field(default=0.3, description="Model temperature used")
    correlationId: str = Field(..., description="Correlation ID for tracing")

    @classmethod
    def determine_confidence_level(cls, confidence: float) -> ConfidenceLevel:
        """
        Determine confidence level from numeric score.

        Args:
            confidence: Confidence score (0-1)

        Returns:
            ConfidenceLevel enum
        """
        if confidence >= 0.8:
            return ConfidenceLevel.HIGH
        elif confidence >= 0.5:
            return ConfidenceLevel.MEDIUM
        else:
            return ConfidenceLevel.LOW

    def accept(self) -> None:
        """Mark suggestion as accepted by provider."""
        self.providerAction = ProviderAction.ACCEPTED
        self.actionTimestamp = datetime.utcnow()

    def modify(self, modified_value: Any, feedback: Optional[str] = None) -> None:
        """
        Mark suggestion as modified by provider.

        Args:
            modified_value: Provider's modified value
            feedback: Optional feedback
        """
        self.providerAction = ProviderAction.MODIFIED
        self.providerModifiedValue = modified_value
        self.providerFeedback = feedback
        self.actionTimestamp = datetime.utcnow()

    def reject(self, feedback: Optional[str] = None) -> None:
        """
        Mark suggestion as rejected by provider.

        Args:
            feedback: Optional feedback on why rejected
        """
        self.providerAction = ProviderAction.REJECTED
        self.providerFeedback = feedback
        self.actionTimestamp = datetime.utcnow()

    def get_final_value(self) -> Any:
        """
        Get the final value (provider modified or AI suggested).

        Returns:
            Final value to use
        """
        if self.providerAction == ProviderAction.MODIFIED:
            return self.providerModifiedValue
        elif self.providerAction in [ProviderAction.ACCEPTED, ProviderAction.PENDING]:
            return self.suggestedValue
        else:  # REJECTED
            return None

    class Config:
        json_schema_extra = {
            "example": {
                "suggestionId": "550e8400-e29b-41d4-a716-446655440001",
                "paRequestId": "550e8400-e29b-41d4-a716-446655440000",
                "fieldId": "diagnosis_code",
                "fieldName": "Primary Diagnosis Code",
                "suggestedValue": "E11.9",
                "confidence": 0.92,
                "confidenceLevel": "high",
                "reasoning": "Patient has documented Type 2 diabetes mellitus based on ICD-10 code E11.9 in condition records from 2023-01-15. This is the most relevant diagnosis for GLP-1 medication authorization.",
                "sourceData": {
                    "diagnoses": [
                        {
                            "icd10Code": "E11.9",
                            "description": "Type 2 diabetes mellitus without complications",
                            "onsetDate": "2023-01-15"
                        }
                    ]
                },
                "providerAction": "accepted",
                "actionTimestamp": "2024-01-15T10:35:00Z",
                "createdAt": "2024-01-15T10:30:00Z",
                "modelUsed": "gpt-4-1106-preview",
                "temperature": 0.3,
                "correlationId": "corr-abc123"
            }
        }
