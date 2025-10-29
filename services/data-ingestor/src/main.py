"""
Data Ingestor Service - FastAPI application entry point.
Provides Epic FHIR data ingestion with caching for PA AutoFill workflow.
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
    get_epic_fhir_config,
    get_redis_config,
    get_service_config,
    get_audit_logger_config
)
from mongodb import get_mongodb_manager, MongoDBManager
from middleware import CorrelationIdMiddleware, ErrorHandlerMiddleware
from fhir_client import EpicFHIRClient
from cache_manager import CacheManager
from audit_client import AuditLoggerClient
from api import routes, health

# Environment variables
MONGODB_URI = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
MONGODB_DB_NAME = os.getenv("MONGODB_DB_NAME", "pa_autofill")

# Global instances
fhir_client: EpicFHIRClient = None
cache_manager: CacheManager = None
audit_client: AuditLoggerClient = None
mongodb_manager: MongoDBManager = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifespan manager for startup and shutdown events.
    """
    global fhir_client, cache_manager, audit_client, mongodb_manager

    # Get configuration
    service_config = get_service_config(default_port=8001)
    logger = logging.getLogger(__name__)
    logger.info("Starting Data Ingestor Service...")

    try:
        # Initialize Epic FHIR client
        fhir_config = get_epic_fhir_config()
        fhir_client = EpicFHIRClient(
            base_url=fhir_config.base_url,
            client_id=fhir_config.client_id,
            private_key_path=fhir_config.private_key_path,
            sandbox_mode=fhir_config.sandbox_mode,
            timeout=fhir_config.timeout
        )
        logger.info("Epic FHIR client initialized")

        # Initialize Redis cache manager
        redis_config = get_redis_config()
        cache_manager = CacheManager(
            redis_host=redis_config.host,
            redis_port=redis_config.port,
            redis_db=redis_config.db,
            redis_password=redis_config.password,
            cache_ttl=redis_config.cache_ttl
        )
        await cache_manager.connect()
        logger.info("Redis cache manager connected")

        # Initialize MongoDB connection
        mongodb_manager = get_mongodb_manager(
            uri=MONGODB_URI,
            database_name=MONGODB_DB_NAME,
            service_name="data-ingestor"
        )
        logger.info("MongoDB connection established")

        # Initialize audit logger client
        try:
            audit_config = get_audit_logger_config()
            audit_client = AuditLoggerClient(base_url=audit_config.url)
            logger.info("Audit logger client initialized")
        except Exception as e:
            logger.warning(f"Audit logger not available: {e}")
            audit_client = None

        # Inject dependencies into routes
        routes.set_dependencies(fhir_client, cache_manager, audit_client)

        logger.info("Data Ingestor Service started successfully")

        yield

    except Exception as e:
        logger.error(f"Failed to start Data Ingestor Service: {e}")
        raise

    finally:
        # Shutdown
        logger.info("Shutting down Data Ingestor Service...")

        if fhir_client:
            await fhir_client.close()
            logger.info("FHIR client closed")

        if cache_manager:
            await cache_manager.disconnect()
            logger.info("Cache manager disconnected")

        if audit_client:
            await audit_client.close()
            logger.info("Audit client closed")

        if mongodb_manager:
            mongodb_manager.disconnect()
            logger.info("MongoDB disconnected")

        logger.info("Data Ingestor Service stopped")


# Get service configuration
service_config = get_service_config(default_port=8001)

# Initialize structured logging
from logging_config import setup_logging
setup_logging(service_config.log_level)
logger = logging.getLogger(__name__)

# Create FastAPI application
app = FastAPI(
    title="Data Ingestor Service",
    description="Epic FHIR data ingestion service for PA AutoFill workflow",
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
app.include_router(routes.router)
app.include_router(health.router)


# Root endpoint
@app.get("/", tags=["root"])
async def root():
    """Root endpoint with service information."""
    return {
        "service": "data-ingestor",
        "version": "1.0.0",
        "status": "running",
        "description": "Epic FHIR data ingestion service"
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
