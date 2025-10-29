"""
AI suggestion engine for PA form field suggestions.
Orchestrates OpenAI calls, processes responses, and manages suggestions.
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../../../shared/python'))

from typing import Dict, Any, List, Optional
import json
import logging

from openai_client import AzureOpenAIClient, OpenAIClientError
from prompt_builder import PromptBuilder
from models.ai_suggestion import AISuggestion, ConfidenceLevel
from models.pa_request import PriorAuthorizationRequest, FormField

logger = logging.getLogger(__name__)


class SuggestionEngineError(Exception):
    """Base exception for suggestion engine errors."""
    pass


class SuggestionEngine:
    """
    AI suggestion engine for PA form fields.

    Orchestrates:
    - Prompt generation from clinical data
    - OpenAI API calls
    - Response parsing and validation
    - Suggestion object creation
    """

    def __init__(self, openai_client: AzureOpenAIClient):
        """
        Initialize suggestion engine.

        Args:
            openai_client: Azure OpenAI client instance
        """
        self.openai_client = openai_client
        self.prompt_builder = PromptBuilder()

        logger.info("AI suggestion engine initialized")

    async def generate_suggestion(
        self,
        pa_request: PriorAuthorizationRequest,
        field: FormField,
        clinical_data: Dict[str, Any],
        correlation_id: str
    ) -> AISuggestion:
        """
        Generate AI suggestion for a single form field.

        Args:
            pa_request: PA request context
            field: Form field to generate suggestion for
            clinical_data: Patient clinical data
            correlation_id: Correlation ID for tracing

        Returns:
            AISuggestion object

        Raises:
            SuggestionEngineError: If suggestion generation fails
        """
        try:
            logger.info(
                f"Generating suggestion for field: {field.fieldId} ({field.fieldName})",
                extra={"correlationId": correlation_id}
            )

            # Build prompts
            system_prompt, user_prompt = self.prompt_builder.build_complete_prompt(
                field_name=field.fieldName,
                field_description=field.helpText or "",
                clinical_data=clinical_data,
                therapeutic_area=pa_request.medication.therapeuticArea.value,
                medication_name=pa_request.medication.medicationName
            )

            # Generate completion
            response_json = await self.openai_client.generate_json_completion(
                system_prompt=system_prompt,
                user_prompt=user_prompt
            )

            # Parse response
            response_data = json.loads(response_json)

            suggested_value = response_data.get("suggestedValue")
            confidence = float(response_data.get("confidence", 0.5))
            reasoning = response_data.get("reasoning", "")
            source_refs = response_data.get("sourceReferences", [])

            # Determine confidence level
            confidence_level = AISuggestion.determine_confidence_level(confidence)

            # Create suggestion object
            suggestion = AISuggestion(
                paRequestId=pa_request.requestId,
                fieldId=field.fieldId,
                fieldName=field.fieldName,
                suggestedValue=suggested_value,
                confidence=confidence,
                confidenceLevel=confidence_level,
                reasoning=reasoning,
                dataReferences=source_refs,
                modelUsed=self.openai_client.deployment,
                temperature=self.openai_client.temperature,
                correlationId=correlation_id
            )

            logger.info(
                f"Generated suggestion for {field.fieldId}: "
                f"value='{suggested_value}', confidence={confidence:.2f}",
                extra={"correlationId": correlation_id}
            )

            return suggestion

        except json.JSONDecodeError as e:
            logger.error(
                f"Failed to parse OpenAI response as JSON: {e}",
                extra={"correlationId": correlation_id}
            )
            raise SuggestionEngineError(f"Invalid JSON response from AI: {str(e)}")

        except OpenAIClientError as e:
            logger.error(
                f"OpenAI client error generating suggestion: {e}",
                extra={"correlationId": correlation_id}
            )
            raise SuggestionEngineError(f"AI generation failed: {str(e)}")

        except Exception as e:
            logger.error(
                f"Unexpected error generating suggestion: {e}",
                exc_info=True,
                extra={"correlationId": correlation_id}
            )
            raise SuggestionEngineError(f"Unexpected error: {str(e)}")

    async def generate_suggestions_for_request(
        self,
        pa_request: PriorAuthorizationRequest,
        clinical_data: Dict[str, Any],
        correlation_id: str,
        field_ids: Optional[List[str]] = None
    ) -> List[AISuggestion]:
        """
        Generate AI suggestions for multiple form fields.

        Args:
            pa_request: PA request
            clinical_data: Patient clinical data
            correlation_id: Correlation ID
            field_ids: Optional list of specific field IDs (if None, generates for all)

        Returns:
            List of AISuggestion objects

        Raises:
            SuggestionEngineError: If generation fails
        """
        suggestions = []

        # Determine which fields to generate suggestions for
        fields_to_process = pa_request.formData.fields

        if field_ids:
            fields_to_process = [
                f for f in fields_to_process if f.fieldId in field_ids
            ]

        logger.info(
            f"Generating suggestions for {len(fields_to_process)} fields",
            extra={"correlationId": correlation_id}
        )

        # Generate suggestions (in production, use asyncio.gather for parallel)
        for field in fields_to_process:
            try:
                suggestion = await self.generate_suggestion(
                    pa_request=pa_request,
                    field=field,
                    clinical_data=clinical_data,
                    correlation_id=correlation_id
                )
                suggestions.append(suggestion)

            except SuggestionEngineError as e:
                logger.error(
                    f"Failed to generate suggestion for field {field.fieldId}: {e}",
                    extra={"correlationId": correlation_id}
                )
                # Continue with other fields

        logger.info(
            f"Generated {len(suggestions)} suggestions successfully",
            extra={"correlationId": correlation_id}
        )

        return suggestions

    async def regenerate_suggestion(
        self,
        pa_request: PriorAuthorizationRequest,
        field_id: str,
        clinical_data: Dict[str, Any],
        correlation_id: str,
        provider_feedback: Optional[str] = None
    ) -> AISuggestion:
        """
        Regenerate AI suggestion with optional provider feedback.

        Args:
            pa_request: PA request
            field_id: Field ID to regenerate
            clinical_data: Patient clinical data
            correlation_id: Correlation ID
            provider_feedback: Optional feedback from provider

        Returns:
            New AISuggestion object

        Raises:
            SuggestionEngineError: If field not found or generation fails
        """
        # Find field
        field = None
        for f in pa_request.formData.fields:
            if f.fieldId == field_id:
                field = f
                break

        if not field:
            raise SuggestionEngineError(f"Field not found: {field_id}")

        logger.info(
            f"Regenerating suggestion for field: {field_id}",
            extra={"correlationId": correlation_id}
        )

        # Add provider feedback to context if provided
        additional_context = None
        if provider_feedback:
            additional_context = {
                "provider_feedback": provider_feedback,
                "instruction": "Consider the provider's feedback when generating the new suggestion"
            }

        # Build prompts with feedback
        system_prompt, user_prompt = self.prompt_builder.build_complete_prompt(
            field_name=field.fieldName,
            field_description=field.helpText or "",
            clinical_data=clinical_data,
            therapeutic_area=pa_request.medication.therapeuticArea.value,
            medication_name=pa_request.medication.medicationName,
            additional_context=additional_context
        )

        # Generate new suggestion
        response_json = await self.openai_client.generate_json_completion(
            system_prompt=system_prompt,
            user_prompt=user_prompt
        )

        # Parse and create suggestion
        response_data = json.loads(response_json)

        suggestion = AISuggestion(
            paRequestId=pa_request.requestId,
            fieldId=field.fieldId,
            fieldName=field.fieldName,
            suggestedValue=response_data.get("suggestedValue"),
            confidence=float(response_data.get("confidence", 0.5)),
            confidenceLevel=AISuggestion.determine_confidence_level(
                float(response_data.get("confidence", 0.5))
            ),
            reasoning=response_data.get("reasoning", ""),
            dataReferences=response_data.get("sourceReferences", []),
            modelUsed=self.openai_client.deployment,
            temperature=self.openai_client.temperature,
            correlationId=correlation_id
        )

        logger.info(
            f"Regenerated suggestion for {field_id}",
            extra={"correlationId": correlation_id}
        )

        return suggestion

    def get_suggestion_summary(self, suggestions: List[AISuggestion]) -> Dict[str, Any]:
        """
        Get summary statistics for suggestions.

        Args:
            suggestions: List of suggestions

        Returns:
            Summary dict with counts and averages
        """
        if not suggestions:
            return {
                "total": 0,
                "by_confidence": {"high": 0, "medium": 0, "low": 0},
                "average_confidence": 0.0,
                "by_action": {
                    "pending": 0,
                    "accepted": 0,
                    "modified": 0,
                    "rejected": 0
                }
            }

        # Count by confidence level
        confidence_counts = {
            "high": sum(1 for s in suggestions if s.confidenceLevel == ConfidenceLevel.HIGH),
            "medium": sum(1 for s in suggestions if s.confidenceLevel == ConfidenceLevel.MEDIUM),
            "low": sum(1 for s in suggestions if s.confidenceLevel == ConfidenceLevel.LOW)
        }

        # Calculate average confidence
        avg_confidence = sum(s.confidence for s in suggestions) / len(suggestions)

        # Count by provider action
        action_counts = {}
        for action in ["pending", "accepted", "modified", "rejected"]:
            action_counts[action] = sum(
                1 for s in suggestions if s.providerAction.value == action
            )

        return {
            "total": len(suggestions),
            "by_confidence": confidence_counts,
            "average_confidence": round(avg_confidence, 3),
            "by_action": action_counts
        }
