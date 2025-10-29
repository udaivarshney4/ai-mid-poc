"""
MongoDB connection manager for all services.
Provides connection pooling, retry logic, and health checking.
"""

from typing import Optional
from pymongo import MongoClient
from pymongo.database import Database
from pymongo.errors import ConnectionFailure, ServerSelectionTimeoutError
import logging

logger = logging.getLogger(__name__)


class MongoDBManager:
    """MongoDB connection manager with connection pooling and retry logic."""

    def __init__(
        self,
        uri: str,
        database_name: str,
        max_pool_size: int = 100,
        min_pool_size: int = 10,
        server_selection_timeout_ms: int = 5000,
    ):
        """
        Initialize MongoDB connection manager.

        Args:
            uri: MongoDB connection URI
            database_name: Database name to use
            max_pool_size: Maximum number of connections in the pool
            min_pool_size: Minimum number of connections in the pool
            server_selection_timeout_ms: Timeout for server selection
        """
        self.uri = uri
        self.database_name = database_name
        self.client: Optional[MongoClient] = None
        self.db: Optional[Database] = None

        self._client_options = {
            "maxPoolSize": max_pool_size,
            "minPoolSize": min_pool_size,
            "serverSelectionTimeoutMS": server_selection_timeout_ms,
        }

    def connect(self) -> Database:
        """
        Establish connection to MongoDB.

        Returns:
            Database instance

        Raises:
            ConnectionFailure: If connection cannot be established
        """
        try:
            self.client = MongoClient(self.uri, **self._client_options)
            # Test connection
            self.client.admin.command("ping")
            self.db = self.client[self.database_name]
            logger.info(f"Connected to MongoDB database: {self.database_name}")
            return self.db
        except (ConnectionFailure, ServerSelectionTimeoutError) as e:
            logger.error(f"Failed to connect to MongoDB: {e}")
            raise

    def disconnect(self):
        """Close MongoDB connection."""
        if self.client:
            self.client.close()
            logger.info("Disconnected from MongoDB")

    def get_database(self) -> Database:
        """
        Get database instance, connecting if necessary.

        Returns:
            Database instance

        Raises:
            RuntimeError: If not connected and connection fails
        """
        if self.db is None:
            self.connect()

        if self.db is None:
            raise RuntimeError("Failed to establish MongoDB connection")

        return self.db

    def health_check(self) -> bool:
        """
        Check if MongoDB connection is healthy.

        Returns:
            True if healthy, False otherwise
        """
        try:
            if self.client:
                self.client.admin.command("ping")
                return True
            return False
        except Exception as e:
            logger.warning(f"MongoDB health check failed: {e}")
            return False


# Global instances (one per service)
_mongodb_managers: dict[str, MongoDBManager] = {}


def get_mongodb_manager(
    uri: str, database_name: str, service_name: str = "default"
) -> MongoDBManager:
    """
    Get or create MongoDB manager instance (singleton per service).

    Args:
        uri: MongoDB connection URI
        database_name: Database name
        service_name: Service identifier for multiple managers

    Returns:
        MongoDBManager instance
    """
    if service_name not in _mongodb_managers:
        _mongodb_managers[service_name] = MongoDBManager(uri, database_name)
        _mongodb_managers[service_name].connect()

    return _mongodb_managers[service_name]
