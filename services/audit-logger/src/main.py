"""
Audit Logger Service - FastAPI application entry point.
Provides HIPAA-compliant audit logging for PA AutoFill workflow.
"""

import os
import sys
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import logging

# Add parent directory to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../../../shared/python'))

from mongodb import get_mongodb_manager, MongoDBManager
from audit_handler import AuditEventHandler
from api import routes, health
from logging_config import setup_logging, set_correlation_id, clear_correlation_id
import uuid

# Environment variables
MONGODB_URI = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
MONGODB_AUDIT_DB_NAME = os.getenv("MONGODB_AUDIT_DB_NAME", "pa_autofill_audit")
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
PORT = int(os.getenv("PORT", "8003"))

# Global instances
mongodb_manager: MongoDBManager = None
audit_handler: AuditEventHandler = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifespan manager for startup and shutdown events.
    """
    global mongodb_manager, audit_handler

    # Startup
    logger = logging.getLogger(__name__)
    logger.info("Starting Audit Logger Service...")

    try:
        # Initialize MongoDB connection
        mongodb_manager = get_mongodb_manager(
            uri=MONGODB_URI,
            database_name=MONGODB_AUDIT_DB_NAME,
            service_name="audit-logger"
        )
        logger.info("MongoDB connection established")

        # Initialize audit handler
        audit_handler = AuditEventHandler(mongodb_manager.get_database())
        logger.info("Audit handler initialized")

        # Override dependency
        app.dependency_overrides[routes.get_audit_handler] = lambda: audit_handler

        logger.info("Audit Logger Service started successfully")

        yield

    except Exception as e:
        logger.error(f"Failed to start Audit Logger Service: {e}")
        raise

    finally:
        # Shutdown
        logger.info("Shutting down Audit Logger Service...")
        if mongodb_manager:
            mongodb_manager.disconnect()
        logger.info("Audit Logger Service stopped")


# Initialize structured logging
setup_logging(LOG_LEVEL)
logger = logging.getLogger(__name__)

# Create FastAPI application
app = FastAPI(
    title="Audit Logger Service",
    description="HIPAA-compliant audit logging service for PA AutoFill workflow",
    version="1.0.0",
    lifespan=lifespan
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Correlation ID middleware
@app.middleware("http")
async def correlation_id_middleware(request: Request, call_next):
    """
    Middleware to handle correlation ID for distributed tracing.
    """
    # Get or generate correlation ID
    correlation_id = request.headers.get("X-Correlation-ID") or str(uuid.uuid4())

    # Set in context
    set_correlation_id(correlation_id)

    try:
        # Add correlation ID to response headers
        response = await call_next(request)
        response.headers["X-Correlation-ID"] = correlation_id
        return response
    finally:
        # Clear correlation ID from context
        clear_correlation_id()


# Global exception handler
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """
    Global exception handler for unhandled errors.
    """
    logger.error(
        f"Unhandled exception: {str(exc)}",
        exc_info=True,
        extra={
            "path": request.url.path,
            "method": request.method
        }
    )

    return JSONResponse(
        status_code=500,
        content={
            "error": "Internal server error",
            "message": "An unexpected error occurred",
            "path": request.url.path
        }
    )


# Include routers
app.include_router(routes.router)
app.include_router(health.router)


# Root endpoint
@app.get("/", tags=["root"])
async def root():
    """Root endpoint with service information."""
    return {
        "service": "audit-logger",
        "version": "1.0.0",
        "status": "running",
        "description": "HIPAA-compliant audit logging service"
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=PORT,
        reload=True,
        log_config=None  # Use our custom JSON logging
    )
