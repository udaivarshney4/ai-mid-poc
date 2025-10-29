"""
FHIR resource mapper for converting raw FHIR to normalized clinical data.
Maps FHIR R4 resources to PatientClinicalData model.
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../../../shared/python'))

from typing import List, Dict, Any, Optional
from datetime import datetime
import logging

from fhir_models import (
    extract_coding_code,
    extract_coding_display,
    format_human_name
)
from models.patient_clinical_data import (
    Diagnosis,
    DiagnosisStatus,
    Medication,
    MedicationStatus,
    LabResult,
    ObservationStatus,
    VitalSign,
    VitalSignType,
    Allergy,
    AllergySeverity,
    AllergyVerificationStatus,
    FHIRResources
)

logger = logging.getLogger(__name__)


class FHIRDataMapper:
    """
    Maps raw FHIR resources to normalized clinical data structures.
    """

    @staticmethod
    def map_condition_to_diagnosis(condition: Dict[str, Any]) -> Optional[Diagnosis]:
        """
        Map FHIR Condition to Diagnosis.

        Args:
            condition: FHIR Condition resource

        Returns:
            Diagnosis object or None if mapping fails
        """
        try:
            # Extract ICD-10 code
            code_cc = condition.get("code", {})
            icd10_code = None
            description = None

            # Look for ICD-10 coding
            for coding in code_cc.get("coding", []):
                if "icd" in coding.get("system", "").lower():
                    icd10_code = coding.get("code")
                    description = coding.get("display")
                    break

            # Fallback to first coding if no ICD-10
            if not icd10_code and code_cc.get("coding"):
                icd10_code = code_cc["coding"][0].get("code", "UNKNOWN")
                description = code_cc["coding"][0].get("display", "Unknown diagnosis")

            # Fallback to text
            if not description:
                description = code_cc.get("text", "Unknown diagnosis")

            if not icd10_code:
                logger.warning(f"Condition {condition.get('id')} has no code, skipping")
                return None

            # Extract onset date
            onset_date = None
            if "onsetDateTime" in condition:
                onset_date = datetime.fromisoformat(
                    condition["onsetDateTime"].replace("Z", "+00:00")
                )
            elif "onsetPeriod" in condition and "start" in condition["onsetPeriod"]:
                onset_date = datetime.fromisoformat(
                    condition["onsetPeriod"]["start"].replace("Z", "+00:00")
                )

            # Extract clinical status
            clinical_status_str = "active"
            if "clinicalStatus" in condition:
                clinical_status_str = extract_coding_code(
                    condition["clinicalStatus"]
                ) or "active"

            # Map to DiagnosisStatus enum
            status = DiagnosisStatus.ACTIVE
            if "inactive" in clinical_status_str.lower():
                status = DiagnosisStatus.INACTIVE
            elif "resolved" in clinical_status_str.lower():
                status = DiagnosisStatus.RESOLVED

            return Diagnosis(
                icd10Code=icd10_code,
                description=description,
                onsetDate=onset_date,
                status=status,
                fhirResourceId=condition.get("id", "unknown")
            )

        except Exception as e:
            logger.error(f"Failed to map Condition: {str(e)}")
            return None

    @staticmethod
    def map_medication_request_to_medication(med_req: Dict[str, Any]) -> Optional[Medication]:
        """
        Map FHIR MedicationRequest to Medication.

        Args:
            med_req: FHIR MedicationRequest resource

        Returns:
            Medication object or None if mapping fails
        """
        try:
            # Extract medication name
            medication_name = None

            if "medicationCodeableConcept" in med_req:
                medication_name = extract_coding_display(
                    med_req["medicationCodeableConcept"]
                )
            elif "medicationReference" in med_req:
                medication_name = med_req["medicationReference"].get("display", "Unknown medication")

            if not medication_name:
                logger.warning(f"MedicationRequest {med_req.get('id')} has no medication name, skipping")
                return None

            # Extract dosage instruction
            dosage = None
            frequency = None
            if "dosageInstruction" in med_req and len(med_req["dosageInstruction"]) > 0:
                dosage_inst = med_req["dosageInstruction"][0]

                # Dosage text
                if "text" in dosage_inst:
                    dosage = dosage_inst["text"]

                # Timing
                if "timing" in dosage_inst and "code" in dosage_inst["timing"]:
                    frequency = extract_coding_display(dosage_inst["timing"]["code"])

            # Extract authored date (start date)
            start_date = None
            if "authoredOn" in med_req:
                start_date = datetime.fromisoformat(
                    med_req["authoredOn"].replace("Z", "+00:00")
                )

            # Extract status
            status_str = med_req.get("status", "active")

            # Map to MedicationStatus enum
            status = MedicationStatus.ACTIVE
            if status_str == "completed":
                status = MedicationStatus.COMPLETED
            elif status_str == "stopped":
                status = MedicationStatus.STOPPED

            return Medication(
                medicationName=medication_name,
                dosage=dosage,
                frequency=frequency,
                startDate=start_date,
                status=status,
                fhirResourceId=med_req.get("id", "unknown")
            )

        except Exception as e:
            logger.error(f"Failed to map MedicationRequest: {str(e)}")
            return None

    @staticmethod
    def map_observation_to_lab(observation: Dict[str, Any]) -> Optional[LabResult]:
        """
        Map FHIR Observation (laboratory category) to LabResult.

        Args:
            observation: FHIR Observation resource

        Returns:
            LabResult object or None if mapping fails
        """
        try:
            # Extract LOINC code
            code_cc = observation.get("code", {})
            loinc_code = None
            name = None

            # Look for LOINC coding
            for coding in code_cc.get("coding", []):
                if "loinc" in coding.get("system", "").lower():
                    loinc_code = coding.get("code")
                    name = coding.get("display")
                    break

            # Fallback to text or first coding
            if not name:
                name = code_cc.get("text") or code_cc.get("coding", [{}])[0].get("display", "Unknown lab")

            # Extract value
            value = None
            unit = None

            if "valueQuantity" in observation:
                value = str(observation["valueQuantity"].get("value", ""))
                unit = observation["valueQuantity"].get("unit")
            elif "valueString" in observation:
                value = observation["valueString"]
            elif "valueCodeableConcept" in observation:
                value = extract_coding_display(observation["valueCodeableConcept"])

            if not value:
                logger.warning(f"Observation {observation.get('id')} has no value, skipping")
                return None

            # Extract reference range
            reference_range = None
            if "referenceRange" in observation and len(observation["referenceRange"]) > 0:
                ref_range = observation["referenceRange"][0]
                if "text" in ref_range:
                    reference_range = ref_range["text"]
                elif "low" in ref_range and "high" in ref_range:
                    low = ref_range["low"].get("value", "")
                    high = ref_range["high"].get("value", "")
                    reference_range = f"{low}-{high}"

            # Extract date
            date = datetime.utcnow()
            if "effectiveDateTime" in observation:
                date = datetime.fromisoformat(
                    observation["effectiveDateTime"].replace("Z", "+00:00")
                )
            elif "issued" in observation:
                date = datetime.fromisoformat(
                    observation["issued"].replace("Z", "+00:00")
                )

            # Extract status
            status_str = observation.get("status", "final")

            # Map to ObservationStatus enum
            status = ObservationStatus.FINAL
            if status_str == "preliminary":
                status = ObservationStatus.PRELIMINARY
            elif status_str == "corrected":
                status = ObservationStatus.CORRECTED

            return LabResult(
                loincCode=loinc_code,
                name=name,
                value=value,
                unit=unit,
                referenceRange=reference_range,
                date=date,
                status=status,
                fhirResourceId=observation.get("id", "unknown")
            )

        except Exception as e:
            logger.error(f"Failed to map Observation to lab: {str(e)}")
            return None

    @staticmethod
    def map_observation_to_vital(observation: Dict[str, Any]) -> Optional[VitalSign]:
        """
        Map FHIR Observation (vital-signs category) to VitalSign.

        Args:
            observation: FHIR Observation resource

        Returns:
            VitalSign object or None if mapping fails
        """
        try:
            # Determine vital sign type from code
            code_cc = observation.get("code", {})
            code = extract_coding_code(code_cc)
            display = extract_coding_display(code_cc) or ""

            # Map to VitalSignType
            vital_type = None
            if "weight" in display.lower() or code == "29463-7":
                vital_type = VitalSignType.WEIGHT
            elif "height" in display.lower() or code == "8302-2":
                vital_type = VitalSignType.HEIGHT
            elif "bmi" in display.lower() or code == "39156-5":
                vital_type = VitalSignType.BMI
            elif "blood pressure" in display.lower() or code == "85354-9":
                vital_type = VitalSignType.BLOOD_PRESSURE
            elif "heart rate" in display.lower() or code == "8867-4":
                vital_type = VitalSignType.HEART_RATE
            elif "temperature" in display.lower() or code == "8310-5":
                vital_type = VitalSignType.TEMPERATURE

            if not vital_type:
                logger.debug(f"Observation {observation.get('id')} not recognized as vital sign, skipping")
                return None

            # Extract value
            value = None
            unit = None

            if "valueQuantity" in observation:
                value = str(observation["valueQuantity"].get("value", ""))
                unit = observation["valueQuantity"].get("unit")
            elif "valueString" in observation:
                value = observation["valueString"]

            if not value:
                return None

            # Extract date
            date = datetime.utcnow()
            if "effectiveDateTime" in observation:
                date = datetime.fromisoformat(
                    observation["effectiveDateTime"].replace("Z", "+00:00")
                )

            return VitalSign(
                type=vital_type,
                value=value,
                unit=unit,
                date=date,
                fhirResourceId=observation.get("id", "unknown")
            )

        except Exception as e:
            logger.error(f"Failed to map Observation to vital: {str(e)}")
            return None

    @staticmethod
    def map_allergy_intolerance_to_allergy(allergy_int: Dict[str, Any]) -> Optional[Allergy]:
        """
        Map FHIR AllergyIntolerance to Allergy.

        Args:
            allergy_int: FHIR AllergyIntolerance resource

        Returns:
            Allergy object or None if mapping fails
        """
        try:
            # Extract allergen
            code_cc = allergy_int.get("code", {})
            allergen = extract_coding_display(code_cc) or code_cc.get("text", "Unknown allergen")

            # Extract reaction
            reaction = None
            if "reaction" in allergy_int and len(allergy_int["reaction"]) > 0:
                reaction_data = allergy_int["reaction"][0]
                if "manifestation" in reaction_data and len(reaction_data["manifestation"]) > 0:
                    reaction = extract_coding_display(reaction_data["manifestation"][0])

            # Extract severity
            severity = None
            if "criticality" in allergy_int:
                criticality = allergy_int["criticality"]
                if criticality == "high":
                    severity = AllergySeverity.SEVERE
                elif criticality == "low":
                    severity = AllergySeverity.MILD
                else:
                    severity = AllergySeverity.MODERATE

            # Extract verification status
            verification_status = None
            if "verificationStatus" in allergy_int:
                status_code = extract_coding_code(allergy_int["verificationStatus"])
                if "confirmed" in status_code:
                    verification_status = AllergyVerificationStatus.CONFIRMED
                elif "unconfirmed" in status_code:
                    verification_status = AllergyVerificationStatus.UNCONFIRMED
                elif "refuted" in status_code:
                    verification_status = AllergyVerificationStatus.REFUTED

            return Allergy(
                allergen=allergen,
                reaction=reaction,
                severity=severity,
                verificationStatus=verification_status,
                fhirResourceId=allergy_int.get("id", "unknown")
            )

        except Exception as e:
            logger.error(f"Failed to map AllergyIntolerance: {str(e)}")
            return None

    @classmethod
    def map_all_resources(
        cls,
        patient: Dict[str, Any],
        conditions: List[Dict[str, Any]],
        medication_requests: List[Dict[str, Any]],
        observations: List[Dict[str, Any]],
        allergy_intolerances: List[Dict[str, Any]]
    ) -> tuple:
        """
        Map all FHIR resources to normalized clinical data.

        Args:
            patient: FHIR Patient resource
            conditions: List of Condition resources
            medication_requests: List of MedicationRequest resources
            observations: List of Observation resources
            allergy_intolerances: List of AllergyIntolerance resources

        Returns:
            Tuple of (diagnoses, medications, labs, vitals, allergies, fhir_resources)
        """
        diagnoses = []
        medications = []
        labs = []
        vitals = []
        allergies = []

        # Map conditions to diagnoses
        for condition in conditions:
            diagnosis = cls.map_condition_to_diagnosis(condition)
            if diagnosis:
                diagnoses.append(diagnosis)

        # Map medication requests to medications
        for med_req in medication_requests:
            medication = cls.map_medication_request_to_medication(med_req)
            if medication:
                medications.append(medication)

        # Map observations to labs and vitals
        for observation in observations:
            # Check category
            categories = observation.get("category", [])
            is_lab = any("laboratory" in cat.get("text", "").lower() for cat in categories)
            is_vital = any("vital" in cat.get("text", "").lower() for cat in categories)

            if is_lab:
                lab = cls.map_observation_to_lab(observation)
                if lab:
                    labs.append(lab)
            elif is_vital:
                vital = cls.map_observation_to_vital(observation)
                if vital:
                    vitals.append(vital)
            else:
                # Try both
                lab = cls.map_observation_to_lab(observation)
                if lab:
                    labs.append(lab)
                else:
                    vital = cls.map_observation_to_vital(observation)
                    if vital:
                        vitals.append(vital)

        # Map allergy intolerances to allergies
        for allergy_int in allergy_intolerances:
            allergy = cls.map_allergy_intolerance_to_allergy(allergy_int)
            if allergy:
                allergies.append(allergy)

        # Create FHIR resources container
        fhir_resources = FHIRResources(
            patient=patient,
            conditions=conditions,
            medicationRequests=medication_requests,
            observations=observations,
            allergyIntolerances=allergy_intolerances
        )

        logger.info(
            f"Mapped FHIR resources: {len(diagnoses)} diagnoses, "
            f"{len(medications)} medications, {len(labs)} labs, "
            f"{len(vitals)} vitals, {len(allergies)} allergies"
        )

        return diagnoses, medications, labs, vitals, allergies, fhir_resources
