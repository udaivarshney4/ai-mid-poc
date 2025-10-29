"""
Error handling middleware for FastAPI.
Provides consistent error responses and logging.
"""

from fastapi import Request, status
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response
from typing import Callable
import logging
import traceback

from .correlation import get_correlation_id

logger = logging.getLogger(__name__)


class ErrorHandlerMiddleware(BaseHTTPMiddleware):
    """
    Middleware to handle exceptions and provide consistent error responses.

    Features:
    - Catches unhandled exceptions
    - Logs errors with correlation ID
    - Returns standardized error responses
    - Includes stack traces in debug mode
    """

    def __init__(self, app, debug: bool = False):
        """
        Initialize error handler middleware.

        Args:
            app: FastAPI application
            debug: If True, include stack traces in responses
        """
        super().__init__(app)
        self.debug = debug

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """
        Process request with error handling.

        Args:
            request: Incoming request
            call_next: Next middleware in chain

        Returns:
            Response (may be error response if exception occurred)
        """
        try:
            response = await call_next(request)
            return response

        except Exception as exc:
            return await self._handle_exception(request, exc)

    async def _handle_exception(self, request: Request, exc: Exception) -> JSONResponse:
        """
        Handle exception and return error response.

        Args:
            request: Request that caused exception
            exc: Exception that was raised

        Returns:
            JSONResponse with error details
        """
        correlation_id = get_correlation_id()

        # Log error with full context
        logger.error(
            f"Unhandled exception in {request.method} {request.url.path}: {str(exc)}",
            exc_info=True,
            extra={
                "correlationId": correlation_id,
                "method": request.method,
                "path": request.url.path,
                "query_params": str(request.query_params)
            }
        )

        # Build error response
        error_response = {
            "error": "Internal Server Error",
            "message": "An unexpected error occurred",
            "path": request.url.path,
            "method": request.method,
            "correlationId": correlation_id
        }

        # Include details in debug mode
        if self.debug:
            error_response["detail"] = str(exc)
            error_response["trace"] = traceback.format_exc()

        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content=error_response
        )


class HTTPException(Exception):
    """Custom HTTP exception with status code and detail."""

    def __init__(self, status_code: int, detail: str):
        """
        Initialize HTTP exception.

        Args:
            status_code: HTTP status code
            detail: Error detail message
        """
        self.status_code = status_code
        self.detail = detail
        super().__init__(detail)


def validation_error_response(errors: list) -> JSONResponse:
    """
    Create standardized validation error response.

    Args:
        errors: List of validation errors

    Returns:
        JSONResponse with validation errors
    """
    correlation_id = get_correlation_id()

    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "error": "Validation Error",
            "message": "Request validation failed",
            "errors": errors,
            "correlationId": correlation_id
        }
    )


def not_found_response(resource: str, resource_id: str) -> JSONResponse:
    """
    Create standardized not found error response.

    Args:
        resource: Resource type (e.g., "PA Request")
        resource_id: Resource ID that was not found

    Returns:
        JSONResponse with not found error
    """
    correlation_id = get_correlation_id()

    return JSONResponse(
        status_code=status.HTTP_404_NOT_FOUND,
        content={
            "error": "Not Found",
            "message": f"{resource} not found",
            "resourceId": resource_id,
            "correlationId": correlation_id
        }
    )


def unauthorized_response(message: str = "Authentication required") -> JSONResponse:
    """
    Create standardized unauthorized error response.

    Args:
        message: Error message

    Returns:
        JSONResponse with unauthorized error
    """
    correlation_id = get_correlation_id()

    return JSONResponse(
        status_code=status.HTTP_401_UNAUTHORIZED,
        content={
            "error": "Unauthorized",
            "message": message,
            "correlationId": correlation_id
        }
    )


def forbidden_response(message: str = "Access forbidden") -> JSONResponse:
    """
    Create standardized forbidden error response.

    Args:
        message: Error message

    Returns:
        JSONResponse with forbidden error
    """
    correlation_id = get_correlation_id()

    return JSONResponse(
        status_code=status.HTTP_403_FORBIDDEN,
        content={
            "error": "Forbidden",
            "message": message,
            "correlationId": correlation_id
        }
    )


def conflict_response(message: str, details: dict = None) -> JSONResponse:
    """
    Create standardized conflict error response.

    Args:
        message: Error message
        details: Additional conflict details

    Returns:
        JSONResponse with conflict error
    """
    correlation_id = get_correlation_id()

    response_content = {
        "error": "Conflict",
        "message": message,
        "correlationId": correlation_id
    }

    if details:
        response_content["details"] = details

    return JSONResponse(
        status_code=status.HTTP_409_CONFLICT,
        content=response_content
    )
