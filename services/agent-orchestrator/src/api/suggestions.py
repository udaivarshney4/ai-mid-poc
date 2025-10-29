"""
AI suggestion API endpoints.
Handles AI suggestion generation and provider feedback.
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../../../../shared/python'))

from fastapi import APIRouter, HTTPException, status, Request
from pydantic import BaseModel
from typing import Optional, List
import logging
import uuid
import httpx

from pymongo.database import Database
from models.pa_request import PriorAuthorizationRequest
from models.ai_suggestion import AISuggestion, ProviderAction
from suggestion_engine import SuggestionEngine, SuggestionEngineError
from api_client_base import APIClientBase

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/v1", tags=["suggestions"])


# Request/Response models
class GenerateSuggestionsRequest(BaseModel):
    """Request model for generating suggestions."""
    fieldIds: Optional[List[str]] = None  # If None, generate for all fields


class SuggestionsResponse(BaseModel):
    """Response model for suggestions."""
    suggestions: List[dict]
    summary: dict
    message: str = "Suggestions generated successfully"


class ProvideFeedbackRequest(BaseModel):
    """Request model for provider feedback."""
    action: ProviderAction
    modifiedValue: Optional[str] = None
    feedback: Optional[str] = None
    providerId: str


class FeedbackResponse(BaseModel):
    """Response model for feedback."""
    suggestion: dict
    message: str = "Feedback recorded"


# Global dependencies
db: Optional[Database] = None
suggestion_engine: Optional[SuggestionEngine] = None
data_ingestor_client: Optional[APIClientBase] = None


def set_dependencies(
    database: Database,
    engine: SuggestionEngine,
    ingestor_client: APIClientBase
):
    """Set global dependencies."""
    global db, suggestion_engine, data_ingestor_client
    db = database
    suggestion_engine = engine
    data_ingestor_client = ingestor_client


@router.post(
    "/pa-requests/{requestId}/suggestions",
    response_model=SuggestionsResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Generate AI suggestions",
    description="Generate AI suggestions for PA form fields using clinical data"
)
async def generate_suggestions(
    request: Request,
    requestId: str,
    body: GenerateSuggestionsRequest
) -> SuggestionsResponse:
    """
    Generate AI suggestions for PA form fields.

    This endpoint:
    1. Fetches PA request from MongoDB
    2. Retrieves patient clinical data from Data Ingestor
    3. Generates AI suggestions using Azure OpenAI
    4. Stores suggestions in MongoDB
    5. Returns suggestions with confidence scores

    Args:
        requestId: PA request ID
        body: Generation options (specific field IDs or all)

    Returns:
        Generated suggestions
    """
    if not db or not suggestion_engine or not data_ingestor_client:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Service dependencies not available"
        )

    correlation_id = request.headers.get("X-Correlation-ID", str(uuid.uuid4()))

    try:
        # Fetch PA request
        pa_request_doc = db.pa_requests.find_one({"requestId": requestId})

        if not pa_request_doc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"PA request not found: {requestId}"
            )

        pa_request = PriorAuthorizationRequest(**pa_request_doc)

        logger.info(
            f"Generating suggestions for PA request: {requestId}",
            extra={"correlationId": correlation_id}
        )

        # Fetch clinical data from Data Ingestor
        try:
            response = await data_ingestor_client.get(
                f"/fhir/patient/{pa_request.patient.patientId}/clinical-data",
                correlation_id=correlation_id,
                query_params={"sessionId": correlation_id}
            )

            clinical_data_response = response.json()
            clinical_data = clinical_data_response.get("data", {})

        except httpx.HTTPError as e:
            logger.error(
                f"Failed to fetch clinical data: {str(e)}",
                extra={"correlationId": correlation_id}
            )
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="Failed to retrieve patient clinical data"
            )

        # Generate suggestions
        try:
            suggestions = await suggestion_engine.generate_suggestions_for_request(
                pa_request=pa_request,
                clinical_data=clinical_data,
                correlation_id=correlation_id,
                field_ids=body.fieldIds
            )
        except SuggestionEngineError as e:
            logger.error(
                f"Suggestion generation failed: {str(e)}",
                extra={"correlationId": correlation_id}
            )
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to generate suggestions: {str(e)}"
            )

        # Store suggestions in MongoDB
        if suggestions:
            db.ai_suggestions.insert_many(
                [s.model_dump(mode='json') for s in suggestions]
            )

        # Get summary
        summary = suggestion_engine.get_suggestion_summary(suggestions)

        logger.info(
            f"Generated {len(suggestions)} suggestions for {requestId}",
            extra={"correlationId": correlation_id}
        )

        return SuggestionsResponse(
            suggestions=[s.model_dump(mode='json') for s in suggestions],
            summary=summary
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(
            f"Unexpected error generating suggestions: {str(e)}",
            exc_info=True,
            extra={"correlationId": correlation_id}
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to generate suggestions"
        )


@router.post(
    "/pa-requests/{requestId}/suggestions/{suggestionId}/feedback",
    response_model=FeedbackResponse,
    status_code=status.HTTP_200_OK,
    summary="Provide feedback on suggestion",
    description="Record provider's action on an AI suggestion (accept/modify/reject)"
)
async def provide_feedback(
    request: Request,
    requestId: str,
    suggestionId: str,
    body: ProvideFeedbackRequest
) -> FeedbackResponse:
    """
    Record provider feedback on AI suggestion.

    Args:
        requestId: PA request ID
        suggestionId: Suggestion ID
        body: Feedback data

    Returns:
        Updated suggestion
    """
    if not db:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database not available"
        )

    correlation_id = request.headers.get("X-Correlation-ID", str(uuid.uuid4()))

    try:
        # Fetch suggestion
        suggestion_doc = db.ai_suggestions.find_one({
            "suggestionId": suggestionId,
            "paRequestId": requestId
        })

        if not suggestion_doc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Suggestion not found: {suggestionId}"
            )

        # Create suggestion object
        suggestion = AISuggestion(**suggestion_doc)

        # Apply feedback
        if body.action == ProviderAction.ACCEPTED:
            suggestion.accept()
        elif body.action == ProviderAction.MODIFIED:
            suggestion.modify(body.modifiedValue, body.feedback)
        elif body.action == ProviderAction.REJECTED:
            suggestion.reject(body.feedback)

        # Update in MongoDB
        db.ai_suggestions.update_one(
            {"suggestionId": suggestionId},
            {"$set": suggestion.model_dump(mode='json')}
        )

        logger.info(
            f"Recorded feedback for suggestion {suggestionId}: {body.action.value}",
            extra={"correlationId": correlation_id}
        )

        return FeedbackResponse(
            suggestion=suggestion.model_dump(mode='json'),
            message=f"Feedback recorded: {body.action.value}"
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(
            f"Failed to record feedback: {str(e)}",
            extra={"correlationId": correlation_id}
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to record feedback"
        )


@router.get(
    "/pa-requests/{requestId}/suggestions",
    response_model=SuggestionsResponse,
    status_code=status.HTTP_200_OK,
    summary="Get suggestions for PA request",
    description="Retrieve all AI suggestions for a PA request"
)
async def get_suggestions(
    request: Request,
    requestId: str
) -> SuggestionsResponse:
    """
    Get all suggestions for a PA request.

    Args:
        requestId: PA request ID

    Returns:
        List of suggestions
    """
    if not db or not suggestion_engine:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Service dependencies not available"
        )

    correlation_id = request.headers.get("X-Correlation-ID", str(uuid.uuid4()))

    try:
        # Fetch suggestions from MongoDB
        suggestions_docs = list(db.ai_suggestions.find({"paRequestId": requestId}))

        if not suggestions_docs:
            return SuggestionsResponse(
                suggestions=[],
                summary=suggestion_engine.get_suggestion_summary([]),
                message="No suggestions found"
            )

        # Convert to AISuggestion objects
        suggestions = [AISuggestion(**doc) for doc in suggestions_docs]

        # Get summary
        summary = suggestion_engine.get_suggestion_summary(suggestions)

        logger.info(
            f"Retrieved {len(suggestions)} suggestions for {requestId}",
            extra={"correlationId": correlation_id}
        )

        return SuggestionsResponse(
            suggestions=[s.model_dump(mode='json') for s in suggestions],
            summary=summary
        )

    except Exception as e:
        logger.error(
            f"Failed to retrieve suggestions: {str(e)}",
            extra={"correlationId": correlation_id}
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve suggestions"
        )
