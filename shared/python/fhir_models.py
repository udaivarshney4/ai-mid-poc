"""
FHIR R4 data models for PA AutoFill workflow.
Simplified Pydantic models for key FHIR resources.
"""

from typing import Optional, List, Any
from pydantic import BaseModel, Field
from datetime import datetime
from enum import Enum


class CodingSystem(str, Enum):
    """Common coding systems."""
    SNOMED = "http://snomed.info/sct"
    ICD10 = "http://hl7.org/fhir/sid/icd-10"
    LOINC = "http://loinc.org"
    RXNORM = "http://www.nlm.nih.gov/research/umls/rxnorm"


class AdministrativeGender(str, Enum):
    """FHIR AdministrativeGender."""
    MALE = "male"
    FEMALE = "female"
    OTHER = "other"
    UNKNOWN = "unknown"


class ObservationStatus(str, Enum):
    """FHIR Observation status."""
    REGISTERED = "registered"
    PRELIMINARY = "preliminary"
    FINAL = "final"
    AMENDED = "amended"
    CORRECTED = "corrected"
    CANCELLED = "cancelled"
    ENTERED_IN_ERROR = "entered-in-error"
    UNKNOWN = "unknown"


class ConditionClinicalStatus(str, Enum):
    """FHIR Condition clinical status."""
    ACTIVE = "active"
    RECURRENCE = "recurrence"
    RELAPSE = "relapse"
    INACTIVE = "inactive"
    REMISSION = "remission"
    RESOLVED = "resolved"


class MedicationRequestStatus(str, Enum):
    """FHIR MedicationRequest status."""
    ACTIVE = "active"
    ON_HOLD = "on-hold"
    CANCELLED = "cancelled"
    COMPLETED = "completed"
    ENTERED_IN_ERROR = "entered-in-error"
    STOPPED = "stopped"
    DRAFT = "draft"
    UNKNOWN = "unknown"


# Base FHIR types
class Coding(BaseModel):
    """FHIR Coding data type."""
    system: Optional[str] = None
    code: Optional[str] = None
    display: Optional[str] = None


class CodeableConcept(BaseModel):
    """FHIR CodeableConcept data type."""
    coding: Optional[List[Coding]] = []
    text: Optional[str] = None


class Quantity(BaseModel):
    """FHIR Quantity data type."""
    value: Optional[float] = None
    unit: Optional[str] = None
    system: Optional[str] = None
    code: Optional[str] = None


class Reference(BaseModel):
    """FHIR Reference data type."""
    reference: Optional[str] = None
    display: Optional[str] = None
    identifier: Optional[dict] = None


class Period(BaseModel):
    """FHIR Period data type."""
    start: Optional[datetime] = None
    end: Optional[datetime] = None


class HumanName(BaseModel):
    """FHIR HumanName data type."""
    use: Optional[str] = None
    text: Optional[str] = None
    family: Optional[str] = None
    given: Optional[List[str]] = []
    prefix: Optional[List[str]] = []
    suffix: Optional[List[str]] = []


class Address(BaseModel):
    """FHIR Address data type."""
    use: Optional[str] = None
    type: Optional[str] = None
    text: Optional[str] = None
    line: Optional[List[str]] = []
    city: Optional[str] = None
    state: Optional[str] = None
    postalCode: Optional[str] = None
    country: Optional[str] = None


# FHIR Resources
class Patient(BaseModel):
    """FHIR Patient resource (simplified)."""
    resourceType: str = "Patient"
    id: Optional[str] = None
    identifier: Optional[List[dict]] = []
    active: Optional[bool] = None
    name: Optional[List[HumanName]] = []
    telecom: Optional[List[dict]] = []
    gender: Optional[AdministrativeGender] = None
    birthDate: Optional[str] = None
    address: Optional[List[Address]] = []


class Condition(BaseModel):
    """FHIR Condition resource (simplified)."""
    resourceType: str = "Condition"
    id: Optional[str] = None
    clinicalStatus: Optional[CodeableConcept] = None
    verificationStatus: Optional[CodeableConcept] = None
    category: Optional[List[CodeableConcept]] = []
    code: Optional[CodeableConcept] = None
    subject: Optional[Reference] = None
    onsetDateTime: Optional[datetime] = None
    onsetPeriod: Optional[Period] = None
    recordedDate: Optional[datetime] = None


class MedicationRequest(BaseModel):
    """FHIR MedicationRequest resource (simplified)."""
    resourceType: str = "MedicationRequest"
    id: Optional[str] = None
    status: Optional[MedicationRequestStatus] = None
    intent: Optional[str] = None
    medicationCodeableConcept: Optional[CodeableConcept] = None
    medicationReference: Optional[Reference] = None
    subject: Optional[Reference] = None
    authoredOn: Optional[datetime] = None
    requester: Optional[Reference] = None
    dosageInstruction: Optional[List[dict]] = []


class Observation(BaseModel):
    """FHIR Observation resource (simplified)."""
    resourceType: str = "Observation"
    id: Optional[str] = None
    status: Optional[ObservationStatus] = None
    category: Optional[List[CodeableConcept]] = []
    code: Optional[CodeableConcept] = None
    subject: Optional[Reference] = None
    effectiveDateTime: Optional[datetime] = None
    effectivePeriod: Optional[Period] = None
    issued: Optional[datetime] = None
    valueQuantity: Optional[Quantity] = None
    valueCodeableConcept: Optional[CodeableConcept] = None
    valueString: Optional[str] = None
    valueBoolean: Optional[bool] = None
    valueInteger: Optional[int] = None
    interpretation: Optional[List[CodeableConcept]] = []
    referenceRange: Optional[List[dict]] = []


class AllergyIntolerance(BaseModel):
    """FHIR AllergyIntolerance resource (simplified)."""
    resourceType: str = "AllergyIntolerance"
    id: Optional[str] = None
    clinicalStatus: Optional[CodeableConcept] = None
    verificationStatus: Optional[CodeableConcept] = None
    type: Optional[str] = None
    category: Optional[List[str]] = []
    criticality: Optional[str] = None
    code: Optional[CodeableConcept] = None
    patient: Optional[Reference] = None
    onsetDateTime: Optional[datetime] = None
    recordedDate: Optional[datetime] = None
    reaction: Optional[List[dict]] = []


class Bundle(BaseModel):
    """FHIR Bundle resource."""
    resourceType: str = "Bundle"
    id: Optional[str] = None
    type: str  # searchset, transaction, batch, etc.
    total: Optional[int] = None
    entry: Optional[List[dict]] = []


# Helper functions
def extract_coding_display(codeable_concept: Optional[CodeableConcept]) -> Optional[str]:
    """
    Extract display text from CodeableConcept.

    Args:
        codeable_concept: CodeableConcept instance

    Returns:
        Display text or None
    """
    if not codeable_concept:
        return None

    if codeable_concept.text:
        return codeable_concept.text

    if codeable_concept.coding and len(codeable_concept.coding) > 0:
        return codeable_concept.coding[0].display

    return None


def extract_coding_code(
    codeable_concept: Optional[CodeableConcept],
    system: Optional[str] = None
) -> Optional[str]:
    """
    Extract code from CodeableConcept, optionally filtered by system.

    Args:
        codeable_concept: CodeableConcept instance
        system: Filter by coding system (e.g., SNOMED, ICD10)

    Returns:
        Code or None
    """
    if not codeable_concept or not codeable_concept.coding:
        return None

    for coding in codeable_concept.coding:
        if system is None or coding.system == system:
            return coding.code

    return None


def get_patient_identifier(patient: Patient, system: Optional[str] = None) -> Optional[str]:
    """
    Extract patient identifier (MRN).

    Args:
        patient: Patient resource
        system: Filter by identifier system

    Returns:
        Identifier value or None
    """
    if not patient.identifier:
        return None

    for identifier in patient.identifier:
        if system is None or identifier.get("system") == system:
            return identifier.get("value")

    # Return first identifier if no system match
    if len(patient.identifier) > 0:
        return patient.identifier[0].get("value")

    return None


def format_human_name(name: HumanName) -> str:
    """
    Format HumanName as a string.

    Args:
        name: HumanName instance

    Returns:
        Formatted name string
    """
    if name.text:
        return name.text

    parts = []

    if name.prefix:
        parts.extend(name.prefix)

    if name.given:
        parts.extend(name.given)

    if name.family:
        parts.append(name.family)

    if name.suffix:
        parts.extend(name.suffix)

    return " ".join(parts) if parts else ""
