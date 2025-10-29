"""
Agent Orchestrator Service - FastAPI application entry point.
Provides PA request management and AI suggestion generation.
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../../../shared/python'))

from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import logging

from config import (
    get_azure_openai_config,
    get_service_config,
    get_audit_logger_config,
    get_data_ingestor_config
)
from mongodb import get_mongodb_manager, MongoDBManager
from middleware import CorrelationIdMiddleware, ErrorHandlerMiddleware
from api_client_base import APIClientBase
from audit_client import AuditLoggerClient
from openai_client import AzureOpenAIClient
from suggestion_engine import SuggestionEngine
from api import pa_requests, suggestions, health

# Environment variables
MONGODB_URI = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
MONGODB_DB_NAME = os.getenv("MONGODB_DB_NAME", "pa_autofill")

# Global instances
openai_client: AzureOpenAIClient = None
suggestion_engine: SuggestionEngine = None
data_ingestor_client: APIClientBase = None
audit_client: AuditLoggerClient = None
mongodb_manager: MongoDBManager = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifespan manager for startup and shutdown events.
    """
    global openai_client, suggestion_engine, data_ingestor_client, audit_client, mongodb_manager

    # Get configuration
    service_config = get_service_config(default_port=8002)
    logger = logging.getLogger(__name__)
    logger.info("Starting Agent Orchestrator Service...")

    try:
        # Initialize Azure OpenAI client
        openai_config = get_azure_openai_config()
        openai_client = AzureOpenAIClient(
            endpoint=openai_config.endpoint,
            api_key=openai_config.api_key,
            deployment=openai_config.deployment,
            api_version=openai_config.api_version,
            temperature=openai_config.temperature,
            max_tokens=openai_config.max_tokens
        )
        logger.info("Azure OpenAI client initialized")

        # Initialize suggestion engine
        suggestion_engine = SuggestionEngine(openai_client)
        logger.info("AI suggestion engine initialized")

        # Initialize MongoDB connection
        mongodb_manager = get_mongodb_manager(
            uri=MONGODB_URI,
            database_name=MONGODB_DB_NAME,
            service_name="agent-orchestrator"
        )
        logger.info("MongoDB connection established")

        # Initialize Data Ingestor client
        try:
            ingestor_config = get_data_ingestor_config()
            data_ingestor_client = APIClientBase(
                base_url=ingestor_config.url,
                service_name="data-ingestor"
            )
            logger.info("Data Ingestor client initialized")
        except Exception as e:
            logger.warning(f"Data Ingestor client not available: {e}")
            data_ingestor_client = None

        # Initialize audit logger client
        try:
            audit_config = get_audit_logger_config()
            audit_client = AuditLoggerClient(base_url=audit_config.url)
            logger.info("Audit logger client initialized")
        except Exception as e:
            logger.warning(f"Audit logger not available: {e}")
            audit_client = None

        # Inject dependencies into route modules
        pa_requests.set_dependencies(
            database=mongodb_manager.get_database(),
            audit=audit_client
        )

        suggestions.set_dependencies(
            database=mongodb_manager.get_database(),
            engine=suggestion_engine,
            ingestor_client=data_ingestor_client
        )

        logger.info("Agent Orchestrator Service started successfully")

        yield

    except Exception as e:
        logger.error(f"Failed to start Agent Orchestrator Service: {e}")
        raise

    finally:
        # Shutdown
        logger.info("Shutting down Agent Orchestrator Service...")

        if data_ingestor_client:
            await data_ingestor_client.close()
            logger.info("Data Ingestor client closed")

        if audit_client:
            await audit_client.close()
            logger.info("Audit client closed")

        if mongodb_manager:
            mongodb_manager.disconnect()
            logger.info("MongoDB disconnected")

        logger.info("Agent Orchestrator Service stopped")


# Get service configuration
service_config = get_service_config(default_port=8002)

# Initialize structured logging
from logging_config import setup_logging
setup_logging(service_config.log_level)
logger = logging.getLogger(__name__)

# Create FastAPI application
app = FastAPI(
    title="Agent Orchestrator Service",
    description="PA request management and AI suggestion service",
    version="1.0.0",
    lifespan=lifespan
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=service_config.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Add custom middleware
app.add_middleware(CorrelationIdMiddleware)
app.add_middleware(
    ErrorHandlerMiddleware,
    debug=(service_config.environment == "development")
)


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
app.include_router(pa_requests.router)
app.include_router(suggestions.router)
app.include_router(health.router)


# Root endpoint
@app.get("/", tags=["root"])
async def root():
    """Root endpoint with service information."""
    return {
        "service": "agent-orchestrator",
        "version": "1.0.0",
        "status": "running",
        "description": "PA request management and AI suggestion service"
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=service_config.port,
        reload=(service_config.environment == "development"),
        log_config=None  # Use our custom JSON logging
    )
