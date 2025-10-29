"""
Structured JSON logging configuration with correlation ID support.
Provides consistent logging format across all audit logger components.
"""

import logging
import json
import sys
from datetime import datetime
from typing import Optional
from contextvars import ContextVar

# Context variable for correlation ID (request-scoped)
correlation_id_context: ContextVar[Optional[str]] = ContextVar('correlation_id', default=None)


class JSONFormatter(logging.Formatter):
    """Custom JSON formatter for structured logging."""

    def format(self, record: logging.LogRecord) -> str:
        """
        Format log record as JSON with standard fields.

        Args:
            record: LogRecord instance

        Returns:
            JSON-formatted log string
        """
        log_data = {
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "service": "audit-logger",
        }

        # Add correlation ID if available
        correlation_id = correlation_id_context.get()
        if correlation_id:
            log_data["correlationId"] = correlation_id

        # Add extra fields from log record
        if hasattr(record, 'correlationId'):
            log_data["correlationId"] = record.correlationId

        if hasattr(record, 'eventId'):
            log_data["eventId"] = record.eventId

        if hasattr(record, 'userId'):
            log_data["userId"] = record.userId

        if hasattr(record, 'patientId'):
            log_data["patientId"] = record.patientId

        # Add exception info if present
        if record.exc_info:
            log_data["exception"] = self.formatException(record.exc_info)

        # Add stack info if present
        if record.stack_info:
            log_data["stack_info"] = self.formatStack(record.stack_info)

        # Add source location
        log_data["source"] = {
            "file": record.pathname,
            "line": record.lineno,
            "function": record.funcName
        }

        return json.dumps(log_data)


def setup_logging(log_level: str = "INFO") -> None:
    """
    Configure structured JSON logging for the application.

    Args:
        log_level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
    """
    # Get root logger
    root_logger = logging.getLogger()

    # Set log level
    level = getattr(logging, log_level.upper(), logging.INFO)
    root_logger.setLevel(level)

    # Remove existing handlers
    root_logger.handlers.clear()

    # Create console handler with JSON formatter
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(level)
    console_handler.setFormatter(JSONFormatter())

    # Add handler to root logger
    root_logger.addHandler(console_handler)

    # Set specific logger levels
    logging.getLogger("uvicorn").setLevel(logging.WARNING)
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)
    logging.getLogger("pymongo").setLevel(logging.WARNING)

    root_logger.info(f"Structured JSON logging configured with level: {log_level}")


def set_correlation_id(correlation_id: str) -> None:
    """
    Set correlation ID for current context (request-scoped).

    Args:
        correlation_id: Correlation ID to set
    """
    correlation_id_context.set(correlation_id)


def get_correlation_id() -> Optional[str]:
    """
    Get correlation ID from current context.

    Returns:
        Correlation ID or None if not set
    """
    return correlation_id_context.get()


def clear_correlation_id() -> None:
    """Clear correlation ID from current context."""
    correlation_id_context.set(None)


# Convenience function for logging with correlation ID
def log_with_context(
    logger: logging.Logger,
    level: int,
    message: str,
    correlation_id: Optional[str] = None,
    **kwargs
) -> None:
    """
    Log message with correlation ID and additional context.

    Args:
        logger: Logger instance
        level: Log level (logging.INFO, logging.ERROR, etc.)
        message: Log message
        correlation_id: Correlation ID (uses context if not provided)
        **kwargs: Additional fields to include in log
    """
    extra = dict(kwargs)

    if correlation_id:
        extra['correlationId'] = correlation_id
    else:
        ctx_correlation_id = get_correlation_id()
        if ctx_correlation_id:
            extra['correlationId'] = ctx_correlation_id

    logger.log(level, message, extra=extra)
