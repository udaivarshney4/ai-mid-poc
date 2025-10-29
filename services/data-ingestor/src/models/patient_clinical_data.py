"""
PatientClinicalData model for normalized clinical data from FHIR.
Represents processed and cached patient data for PA workflows.
"""

from typing import Optional, List, Any
from pydantic import BaseModel, Field
from datetime import datetime
from enum import Enum


class DiagnosisStatus(str, Enum):
    """Diagnosis status."""
    ACTIVE = "active"
    RESOLVED = "resolved"
    INACTIVE = "inactive"


class MedicationStatus(str, Enum):
    """Medication status."""
    ACTIVE = "active"
    COMPLETED = "completed"
    STOPPED = "stopped"


class ObservationStatus(str, Enum):
    """Observation/lab result status."""
    FINAL = "final"
    PRELIMINARY = "preliminary"
    CORRECTED = "corrected"


class VitalSignType(str, Enum):
    """Vital sign type."""
    WEIGHT = "weight"
    HEIGHT = "height"
    BMI = "bmi"
    BLOOD_PRESSURE = "blood_pressure"
    HEART_RATE = "heart_rate"
    TEMPERATURE = "temperature"


class AllergySeverity(str, Enum):
    """Allergy severity."""
    MILD = "mild"
    MODERATE = "moderate"
    SEVERE = "severe"


class AllergyVerificationStatus(str, Enum):
    """Allergy verification status."""
    CONFIRMED = "confirmed"
    UNCONFIRMED = "unconfirmed"
    REFUTED = "refuted"


class Diagnosis(BaseModel):
    """Normalized diagnosis data."""
    icd10Code: str = Field(..., description="ICD-10 diagnosis code")
    description: str = Field(..., description="Diagnosis description")
    onsetDate: Optional[datetime] = Field(None, description="Diagnosis onset date")
    status: DiagnosisStatus = Field(..., description="Current status")
    fhirResourceId: str = Field(..., description="Reference to FHIR Condition resource")


class Medication(BaseModel):
    """Normalized medication data."""
    medicationName: str = Field(..., description="Medication name")
    dosage: Optional[str] = Field(None, description="Dosage information")
    frequency: Optional[str] = Field(None, description="Frequency (e.g., 'twice daily')")
    startDate: Optional[datetime] = Field(None, description="Medication start date")
    status: MedicationStatus = Field(..., description="Current status")
    fhirResourceId: str = Field(..., description="Reference to FHIR MedicationRequest resource")


class LabResult(BaseModel):
    """Normalized lab result data."""
    loincCode: Optional[str] = Field(None, description="LOINC code for lab test")
    name: str = Field(..., description="Lab test name")
    value: str = Field(..., description="Lab result value")
    unit: Optional[str] = Field(None, description="Unit of measurement")
    referenceRange: Optional[str] = Field(None, description="Reference range")
    date: datetime = Field(..., description="Lab result date")
    status: ObservationStatus = Field(..., description="Result status")
    fhirResourceId: str = Field(..., description="Reference to FHIR Observation resource")


class VitalSign(BaseModel):
    """Normalized vital sign data."""
    type: VitalSignType = Field(..., description="Type of vital sign")
    value: str = Field(..., description="Vital sign value")
    unit: Optional[str] = Field(None, description="Unit of measurement")
    date: datetime = Field(..., description="Measurement date")
    fhirResourceId: str = Field(..., description="Reference to FHIR Observation resource")


class Allergy(BaseModel):
    """Normalized allergy data."""
    allergen: str = Field(..., description="Allergen name")
    reaction: Optional[str] = Field(None, description="Allergic reaction description")
    severity: Optional[AllergySeverity] = Field(None, description="Severity level")
    verificationStatus: Optional[AllergyVerificationStatus] = Field(None, description="Verification status")
    fhirResourceId: str = Field(..., description="Reference to FHIR AllergyIntolerance resource")


class FHIRResources(BaseModel):
    """Raw FHIR resources (for reference and debugging)."""
    patient: Optional[dict] = Field(None, description="FHIR Patient resource")
    conditions: List[dict] = Field(default_factory=list, description="FHIR Condition resources")
    medicationRequests: List[dict] = Field(default_factory=list, description="FHIR MedicationRequest resources")
    observations: List[dict] = Field(default_factory=list, description="FHIR Observation resources")
    allergyIntolerances: List[dict] = Field(default_factory=list, description="FHIR AllergyIntolerance resources")


class PatientClinicalData(BaseModel):
    """
    Complete patient clinical data model.
    Combines raw FHIR resources with normalized, processed data.
    """
    # Patient & Session Identifiers
    patientId: str = Field(..., description="EHR patient identifier (Epic MRN)")
    fhirPatientId: str = Field(..., description="FHIR Patient resource ID")
    sessionId: str = Field(..., description="Session identifier for caching")

    # Raw FHIR Resources
    fhirResources: FHIRResources = Field(
        default_factory=FHIRResources,
        description="Raw FHIR resources"
    )

    # Processed Clinical Data (normalized)
    diagnoses: List[Diagnosis] = Field(
        default_factory=list,
        description="Normalized diagnosis list"
    )
    currentMedications: List[Medication] = Field(
        default_factory=list,
        description="Current medications list"
    )
    labs: List[LabResult] = Field(
        default_factory=list,
        description="Lab results"
    )
    vitalSigns: List[VitalSign] = Field(
        default_factory=list,
        description="Vital signs"
    )
    allergies: List[Allergy] = Field(
        default_factory=list,
        description="Allergies and intolerances"
    )

    # Retrieval Metadata
    retrievedAt: datetime = Field(
        default_factory=datetime.utcnow,
        description="Timestamp of FHIR data retrieval"
    )
    retrievalSource: str = Field(..., description="Epic FHIR endpoint URL")
    retrievalDuration: Optional[int] = Field(
        None,
        description="Retrieval time in milliseconds"
    )
    cacheExpiresAt: datetime = Field(..., description="Cache expiration timestamp (15 minutes)")
    correlationId: str = Field(..., description="Correlation ID for distributed tracing")

    class Config:
        json_schema_extra = {
            "example": {
                "patientId": "MRN12345",
                "fhirPatientId": "e7dXZqrC.bUJ.bP0zv-LnNA3",
                "sessionId": "sess-abc123",
                "diagnoses": [
                    {
                        "icd10Code": "E11.9",
                        "description": "Type 2 diabetes mellitus without complications",
                        "onsetDate": "2023-01-15T00:00:00Z",
                        "status": "active",
                        "fhirResourceId": "condition-123"
                    }
                ],
                "currentMedications": [
                    {
                        "medicationName": "Metformin 500mg",
                        "dosage": "500mg",
                        "frequency": "twice daily",
                        "startDate": "2023-01-15T00:00:00Z",
                        "status": "active",
                        "fhirResourceId": "medreq-456"
                    }
                ],
                "labs": [
                    {
                        "loincCode": "2339-0",
                        "name": "Glucose",
                        "value": "110",
                        "unit": "mg/dL",
                        "referenceRange": "70-100",
                        "date": "2024-01-01T10:30:00Z",
                        "status": "final",
                        "fhirResourceId": "obs-789"
                    }
                ],
                "vitalSigns": [
                    {
                        "type": "weight",
                        "value": "185",
                        "unit": "lbs",
                        "date": "2024-01-01T10:00:00Z",
                        "fhirResourceId": "obs-weight-001"
                    }
                ],
                "allergies": [
                    {
                        "allergen": "Penicillin",
                        "reaction": "Rash",
                        "severity": "moderate",
                        "verificationStatus": "confirmed",
                        "fhirResourceId": "allergy-001"
                    }
                ],
                "retrievedAt": "2024-01-15T10:30:00Z",
                "retrievalSource": "https://fhir.epic.com/interconnect-fhir-oauth/api/FHIR/R4",
                "retrievalDuration": 1250,
                "cacheExpiresAt": "2024-01-15T10:45:00Z",
                "correlationId": "corr-abc123"
            }
        }
