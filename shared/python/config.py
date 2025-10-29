"""
Environment configuration loader with validation.
Centralizes configuration management for all services.
"""

import os
from typing import Optional, Any, Dict
from pydantic import BaseModel, Field, field_validator
from pydantic_settings import BaseSettings
import logging

logger = logging.getLogger(__name__)


class DatabaseConfig(BaseModel):
    """MongoDB database configuration."""
    uri: str = Field(..., description="MongoDB connection URI")
    database_name: str = Field(..., description="Database name")
    max_pool_size: int = Field(default=100, description="Maximum connection pool size")
    min_pool_size: int = Field(default=10, description="Minimum connection pool size")
    server_selection_timeout_ms: int = Field(
        default=5000,
        description="Server selection timeout in milliseconds"
    )


class RedisConfig(BaseModel):
    """Redis cache configuration."""
    host: str = Field(default="localhost", description="Redis host")
    port: int = Field(default=6379, description="Redis port")
    db: int = Field(default=0, description="Redis database number")
    password: Optional[str] = Field(default=None, description="Redis password")
    cache_ttl: int = Field(default=900, description="Cache TTL in seconds (15 minutes)")


class AzureOpenAIConfig(BaseModel):
    """Azure OpenAI configuration."""
    endpoint: str = Field(..., description="Azure OpenAI endpoint URL")
    api_key: str = Field(..., description="Azure OpenAI API key")
    deployment: str = Field(default="gpt-4-1106-preview", description="Model deployment name")
    api_version: str = Field(default="2024-02-15-preview", description="API version")
    temperature: float = Field(default=0.3, description="Temperature for generation")
    max_tokens: int = Field(default=4000, description="Maximum tokens for generation")

    @field_validator('temperature')
    @classmethod
    def validate_temperature(cls, v: float) -> float:
        """Validate temperature is between 0 and 1."""
        if not 0 <= v <= 1:
            raise ValueError("temperature must be between 0 and 1")
        return v


class EpicFHIRConfig(BaseModel):
    """Epic FHIR API configuration."""
    base_url: str = Field(..., description="Epic FHIR base URL")
    client_id: str = Field(..., description="Epic OAuth client ID")
    private_key_path: str = Field(..., description="Path to private key for JWT auth")
    sandbox_mode: bool = Field(default=False, description="Enable sandbox mode")
    timeout: int = Field(default=30, description="Request timeout in seconds")


class ServiceConfig(BaseModel):
    """General service configuration."""
    log_level: str = Field(default="INFO", description="Logging level")
    port: int = Field(default=8000, description="Service port")
    environment: str = Field(default="development", description="Environment (development, staging, production)")
    cors_origins: list[str] = Field(
        default=["*"],
        description="CORS allowed origins"
    )

    @field_validator('log_level')
    @classmethod
    def validate_log_level(cls, v: str) -> str:
        """Validate log level."""
        valid_levels = ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]
        if v.upper() not in valid_levels:
            raise ValueError(f"log_level must be one of {valid_levels}")
        return v.upper()


class AuditLoggerServiceConfig(BaseModel):
    """Audit logger service URL configuration."""
    url: str = Field(..., description="Audit logger service URL")


class DataIngestorServiceConfig(BaseModel):
    """Data ingestor service URL configuration."""
    url: str = Field(..., description="Data ingestor service URL")


def load_config_from_env(prefix: str = "") -> Dict[str, Any]:
    """
    Load configuration from environment variables.

    Args:
        prefix: Prefix for environment variables (e.g., "DATA_INGESTOR_")

    Returns:
        Dictionary of configuration values
    """
    config = {}

    for key, value in os.environ.items():
        if prefix and not key.startswith(prefix):
            continue

        # Remove prefix
        config_key = key[len(prefix):] if prefix else key
        config[config_key] = value

    return config


def get_database_config(
    uri_env: str = "MONGODB_URI",
    db_name_env: str = "MONGODB_DB_NAME"
) -> DatabaseConfig:
    """
    Get database configuration from environment.

    Args:
        uri_env: Environment variable name for MongoDB URI
        db_name_env: Environment variable name for database name

    Returns:
        DatabaseConfig instance

    Raises:
        ValueError: If required environment variables are missing
    """
    uri = os.getenv(uri_env)
    db_name = os.getenv(db_name_env)

    if not uri:
        raise ValueError(f"Missing required environment variable: {uri_env}")
    if not db_name:
        raise ValueError(f"Missing required environment variable: {db_name_env}")

    return DatabaseConfig(
        uri=uri,
        database_name=db_name,
        max_pool_size=int(os.getenv("MONGODB_MAX_POOL_SIZE", "100")),
        min_pool_size=int(os.getenv("MONGODB_MIN_POOL_SIZE", "10")),
        server_selection_timeout_ms=int(os.getenv("MONGODB_TIMEOUT_MS", "5000"))
    )


def get_redis_config() -> RedisConfig:
    """
    Get Redis configuration from environment.

    Returns:
        RedisConfig instance
    """
    return RedisConfig(
        host=os.getenv("REDIS_HOST", "localhost"),
        port=int(os.getenv("REDIS_PORT", "6379")),
        db=int(os.getenv("REDIS_DB", "0")),
        password=os.getenv("REDIS_PASSWORD"),
        cache_ttl=int(os.getenv("REDIS_CACHE_TTL", "900"))
    )


def get_azure_openai_config() -> AzureOpenAIConfig:
    """
    Get Azure OpenAI configuration from environment.

    Returns:
        AzureOpenAIConfig instance

    Raises:
        ValueError: If required environment variables are missing
    """
    endpoint = os.getenv("AZURE_OPENAI_ENDPOINT")
    api_key = os.getenv("AZURE_OPENAI_API_KEY")

    if not endpoint:
        raise ValueError("Missing required environment variable: AZURE_OPENAI_ENDPOINT")
    if not api_key:
        raise ValueError("Missing required environment variable: AZURE_OPENAI_API_KEY")

    return AzureOpenAIConfig(
        endpoint=endpoint,
        api_key=api_key,
        deployment=os.getenv("AZURE_OPENAI_DEPLOYMENT", "gpt-4-1106-preview"),
        api_version=os.getenv("AZURE_OPENAI_API_VERSION", "2024-02-15-preview"),
        temperature=float(os.getenv("AZURE_OPENAI_TEMPERATURE", "0.3")),
        max_tokens=int(os.getenv("AZURE_OPENAI_MAX_TOKENS", "4000"))
    )


def get_epic_fhir_config() -> EpicFHIRConfig:
    """
    Get Epic FHIR configuration from environment.

    Returns:
        EpicFHIRConfig instance

    Raises:
        ValueError: If required environment variables are missing
    """
    base_url = os.getenv("EPIC_FHIR_BASE_URL")
    client_id = os.getenv("EPIC_CLIENT_ID")
    private_key_path = os.getenv("EPIC_PRIVATE_KEY_PATH")

    if not base_url:
        raise ValueError("Missing required environment variable: EPIC_FHIR_BASE_URL")
    if not client_id:
        raise ValueError("Missing required environment variable: EPIC_CLIENT_ID")
    if not private_key_path:
        raise ValueError("Missing required environment variable: EPIC_PRIVATE_KEY_PATH")

    return EpicFHIRConfig(
        base_url=base_url,
        client_id=client_id,
        private_key_path=private_key_path,
        sandbox_mode=os.getenv("EPIC_SANDBOX_MODE", "false").lower() == "true",
        timeout=int(os.getenv("EPIC_TIMEOUT", "30"))
    )


def get_service_config(default_port: int = 8000) -> ServiceConfig:
    """
    Get general service configuration from environment.

    Args:
        default_port: Default port if not specified in environment

    Returns:
        ServiceConfig instance
    """
    cors_origins = os.getenv("CORS_ORIGINS", "*")

    return ServiceConfig(
        log_level=os.getenv("LOG_LEVEL", "INFO"),
        port=int(os.getenv("PORT", str(default_port))),
        environment=os.getenv("ENVIRONMENT", "development"),
        cors_origins=cors_origins.split(",") if cors_origins != "*" else ["*"]
    )


def get_audit_logger_config() -> AuditLoggerServiceConfig:
    """
    Get audit logger service configuration.

    Returns:
        AuditLoggerServiceConfig instance

    Raises:
        ValueError: If required environment variable is missing
    """
    url = os.getenv("AUDIT_LOGGER_URL")

    if not url:
        raise ValueError("Missing required environment variable: AUDIT_LOGGER_URL")

    return AuditLoggerServiceConfig(url=url)


def get_data_ingestor_config() -> DataIngestorServiceConfig:
    """
    Get data ingestor service configuration.

    Returns:
        DataIngestorServiceConfig instance

    Raises:
        ValueError: If required environment variable is missing
    """
    url = os.getenv("DATA_INGESTOR_URL")

    if not url:
        raise ValueError("Missing required environment variable: DATA_INGESTOR_URL")

    return DataIngestorServiceConfig(url=url)


def validate_required_env_vars(*var_names: str) -> None:
    """
    Validate that required environment variables are set.

    Args:
        *var_names: Environment variable names to check

    Raises:
        ValueError: If any required variable is missing
    """
    missing = [var for var in var_names if not os.getenv(var)]

    if missing:
        raise ValueError(
            f"Missing required environment variables: {', '.join(missing)}"
        )
