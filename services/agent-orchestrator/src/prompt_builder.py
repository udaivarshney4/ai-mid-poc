"""
Prompt builder for PA form field suggestions.
Constructs system and user prompts with clinical context.
"""

from typing import Dict, Any, List, Optional
import json
import logging

logger = logging.getLogger(__name__)


class PromptBuilder:
    """
    Builds prompts for AI suggestion generation.

    Implements:
    - System prompt with instructions and format
    - User prompt with clinical context
    - Chain-of-thought prompting
    - Structured output format
    """

    SYSTEM_PROMPT_TEMPLATE = """You are a medical AI assistant helping healthcare providers complete Prior Authorization (PA) forms for medications.

Your role is to:
1. Analyze patient clinical data (diagnoses, medications, labs, vitals)
2. Suggest accurate values for PA form fields
3. Provide clear reasoning for each suggestion
4. Assign confidence scores (0-1) based on data quality

Guidelines:
- Use only information present in the clinical data provided
- Be specific and cite exact data points (e.g., ICD-10 codes, lab values, dates)
- If data is insufficient, suggest "INSUFFICIENT_DATA" with explanation
- Use medical terminology accurately
- For diagnosis fields, prefer ICD-10 codes
- For medication history, include dosage and duration
- For lab results, include values, units, and dates
- Assign confidence: HIGH (0.8-1.0) = clear data, MEDIUM (0.5-0.79) = inferred data, LOW (0-0.49) = uncertain

Therapeutic Areas:
- GLP-1: Medications for Type 2 diabetes (e.g., Ozempic, Wegovy, Mounjaro)
- CGRP: Medications for migraine prevention (e.g., Aimovig, Ajovy, Emgality)

Output Format (JSON):
{
  "suggestedValue": "<your suggestion>",
  "confidence": <0.0-1.0>,
  "reasoning": "<detailed explanation with data references>",
  "sourceReferences": ["<reference 1>", "<reference 2>"]
}

Think step-by-step and explain your reasoning clearly."""

    @classmethod
    def build_system_prompt(cls) -> str:
        """
        Build system prompt with instructions.

        Returns:
            System prompt string
        """
        return cls.SYSTEM_PROMPT_TEMPLATE

    @classmethod
    def build_user_prompt(
        cls,
        field_name: str,
        field_description: str,
        clinical_data: Dict[str, Any],
        therapeutic_area: str,
        medication_name: str,
        additional_context: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Build user prompt with clinical context.

        Args:
            field_name: PA form field name
            field_description: Field description/help text
            clinical_data: Patient clinical data
            therapeutic_area: glp1 or cgrp
            medication_name: Medication being requested
            additional_context: Additional contextual information

        Returns:
            User prompt string
        """
        # Extract relevant clinical data sections
        diagnoses = clinical_data.get("diagnoses", [])
        medications = clinical_data.get("currentMedications", [])
        labs = clinical_data.get("labs", [])
        vitals = clinical_data.get("vitalSigns", [])
        allergies = clinical_data.get("allergies", [])

        # Format clinical data sections
        diagnoses_str = cls._format_diagnoses(diagnoses)
        medications_str = cls._format_medications(medications)
        labs_str = cls._format_labs(labs)
        vitals_str = cls._format_vitals(vitals)
        allergies_str = cls._format_allergies(allergies)

        # Build prompt
        prompt = f"""Complete the following PA form field:

Field: {field_name}
Description: {field_description}

Medication Request:
- Medication: {medication_name}
- Therapeutic Area: {therapeutic_area.upper()}

Patient Clinical Data:

DIAGNOSES:
{diagnoses_str}

CURRENT MEDICATIONS:
{medications_str}

LABORATORY RESULTS:
{labs_str}

VITAL SIGNS:
{vitals_str}

ALLERGIES:
{allergies_str}
"""

        if additional_context:
            prompt += f"\nADDITIONAL CONTEXT:\n{json.dumps(additional_context, indent=2)}\n"

        prompt += "\nProvide your suggestion in JSON format as specified."

        return prompt

    @staticmethod
    def _format_diagnoses(diagnoses: List[Dict[str, Any]]) -> str:
        """Format diagnoses for prompt."""
        if not diagnoses:
            return "No documented diagnoses."

        lines = []
        for diag in diagnoses[:10]:  # Limit to 10 most recent
            icd10 = diag.get("icd10Code", "N/A")
            desc = diag.get("description", "Unknown")
            onset = diag.get("onsetDate", "Unknown")
            status = diag.get("status", "Unknown")
            lines.append(f"- {icd10}: {desc} (onset: {onset}, status: {status})")

        return "\n".join(lines)

    @staticmethod
    def _format_medications(medications: List[Dict[str, Any]]) -> str:
        """Format medications for prompt."""
        if not medications:
            return "No current medications documented."

        lines = []
        for med in medications[:15]:  # Limit to 15
            name = med.get("medicationName", "Unknown")
            dosage = med.get("dosage", "")
            frequency = med.get("frequency", "")
            start_date = med.get("startDate", "Unknown")
            status = med.get("status", "Unknown")

            med_str = f"- {name}"
            if dosage:
                med_str += f" {dosage}"
            if frequency:
                med_str += f" {frequency}"
            med_str += f" (started: {start_date}, status: {status})"

            lines.append(med_str)

        return "\n".join(lines)

    @staticmethod
    def _format_labs(labs: List[Dict[str, Any]]) -> str:
        """Format lab results for prompt."""
        if not labs:
            return "No laboratory results available."

        lines = []
        for lab in labs[:20]:  # Limit to 20 most recent
            name = lab.get("name", "Unknown")
            value = lab.get("value", "N/A")
            unit = lab.get("unit", "")
            ref_range = lab.get("referenceRange", "")
            date = lab.get("date", "Unknown")
            loinc = lab.get("loincCode", "")

            lab_str = f"- {name}: {value}"
            if unit:
                lab_str += f" {unit}"
            if ref_range:
                lab_str += f" (ref: {ref_range})"
            if loinc:
                lab_str += f" [LOINC: {loinc}]"
            lab_str += f" on {date}"

            lines.append(lab_str)

        return "\n".join(lines)

    @staticmethod
    def _format_vitals(vitals: List[Dict[str, Any]]) -> str:
        """Format vital signs for prompt."""
        if not vitals:
            return "No vital signs recorded."

        lines = []
        for vital in vitals[:10]:  # Limit to 10 most recent
            v_type = vital.get("type", "Unknown")
            value = vital.get("value", "N/A")
            unit = vital.get("unit", "")
            date = vital.get("date", "Unknown")

            vital_str = f"- {v_type.upper()}: {value}"
            if unit:
                vital_str += f" {unit}"
            vital_str += f" on {date}"

            lines.append(vital_str)

        return "\n".join(lines)

    @staticmethod
    def _format_allergies(allergies: List[Dict[str, Any]]) -> str:
        """Format allergies for prompt."""
        if not allergies:
            return "No known allergies."

        lines = []
        for allergy in allergies:
            allergen = allergy.get("allergen", "Unknown")
            reaction = allergy.get("reaction", "")
            severity = allergy.get("severity", "")

            allergy_str = f"- {allergen}"
            if reaction:
                allergy_str += f" (reaction: {reaction})"
            if severity:
                allergy_str += f" [severity: {severity}]"

            lines.append(allergy_str)

        return "\n".join(lines)

    @classmethod
    def build_complete_prompt(
        cls,
        field_name: str,
        field_description: str,
        clinical_data: Dict[str, Any],
        therapeutic_area: str,
        medication_name: str,
        additional_context: Optional[Dict[str, Any]] = None
    ) -> tuple[str, str]:
        """
        Build complete system and user prompts.

        Args:
            field_name: PA form field name
            field_description: Field description
            clinical_data: Patient clinical data
            therapeutic_area: glp1 or cgrp
            medication_name: Medication name
            additional_context: Additional context

        Returns:
            Tuple of (system_prompt, user_prompt)
        """
        system_prompt = cls.build_system_prompt()

        user_prompt = cls.build_user_prompt(
            field_name=field_name,
            field_description=field_description,
            clinical_data=clinical_data,
            therapeutic_area=therapeutic_area,
            medication_name=medication_name,
            additional_context=additional_context
        )

        logger.debug(
            f"Built prompts for field '{field_name}': "
            f"system={len(system_prompt)} chars, user={len(user_prompt)} chars"
        )

        return system_prompt, user_prompt
