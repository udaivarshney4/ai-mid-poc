"""
Correlation ID middleware for FastAPI.
Ensures all requests have a correlation ID for distributed tracing.
"""

from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response
from contextvars import ContextVar
from typing import Optional, Callable
import uuid
import logging

logger = logging.getLogger(__name__)

# Context variable for correlation ID (request-scoped)
correlation_id_context: ContextVar[Optional[str]] = ContextVar('correlation_id', default=None)


class CorrelationIdMiddleware(BaseHTTPMiddleware):
    """
    Middleware to handle correlation ID for distributed tracing.

    - Extracts correlation ID from X-Correlation-ID header if present
    - Generates new UUID if not present
    - Adds correlation ID to response headers
    - Stores correlation ID in context variable for use throughout request
    """

    def __init__(self, app, header_name: str = "X-Correlation-ID"):
        """
        Initialize correlation ID middleware.

        Args:
            app: FastAPI application
            header_name: Name of correlation ID header (default: X-Correlation-ID)
        """
        super().__init__(app)
        self.header_name = header_name

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """
        Process request with correlation ID.

        Args:
            request: Incoming request
            call_next: Next middleware in chain

        Returns:
            Response with correlation ID header
        """
        # Get or generate correlation ID
        correlation_id = request.headers.get(self.header_name)

        if not correlation_id:
            correlation_id = str(uuid.uuid4())
            logger.debug(f"Generated new correlation ID: {correlation_id}")
        else:
            logger.debug(f"Using existing correlation ID: {correlation_id}")

        # Set in context for use throughout request
        correlation_id_context.set(correlation_id)

        try:
            # Process request
            response = await call_next(request)

            # Add correlation ID to response headers
            response.headers[self.header_name] = correlation_id

            return response

        except Exception as e:
            logger.error(
                f"Error in correlation ID middleware: {str(e)}",
                extra={"correlationId": correlation_id}
            )
            raise

        finally:
            # Clear correlation ID from context
            correlation_id_context.set(None)


def get_correlation_id() -> Optional[str]:
    """
    Get correlation ID from current request context.

    Returns:
        Correlation ID or None if not set
    """
    return correlation_id_context.get()


def set_correlation_id(correlation_id: str) -> None:
    """
    Set correlation ID in current request context.

    Args:
        correlation_id: Correlation ID to set
    """
    correlation_id_context.set(correlation_id)
