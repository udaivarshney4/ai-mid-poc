"""
Redis cache manager for patient clinical data.
Implements 15-minute TTL caching to reduce FHIR API calls.
"""

from typing import Optional
import json
import redis.asyncio as redis
from datetime import datetime, timedelta
import logging

from models.patient_clinical_data import PatientClinicalData

logger = logging.getLogger(__name__)


class CacheManager:
    """
    Redis-based cache manager for patient clinical data.

    Features:
    - 15-minute TTL for cached data
    - Automatic serialization/deserialization
    - Session-based cache keys
    - Cache invalidation
    """

    def __init__(
        self,
        redis_host: str = "localhost",
        redis_port: int = 6379,
        redis_db: int = 0,
        redis_password: Optional[str] = None,
        cache_ttl: int = 900  # 15 minutes in seconds
    ):
        """
        Initialize cache manager.

        Args:
            redis_host: Redis server host
            redis_port: Redis server port
            redis_db: Redis database number
            redis_password: Redis password (optional)
            cache_ttl: Cache TTL in seconds (default 900 = 15 minutes)
        """
        self.redis_host = redis_host
        self.redis_port = redis_port
        self.redis_db = redis_db
        self.redis_password = redis_password
        self.cache_ttl = cache_ttl

        self.redis_client: Optional[redis.Redis] = None

        logger.info(
            f"Cache manager initialized: {redis_host}:{redis_port}, "
            f"TTL={cache_ttl}s"
        )

    async def connect(self):
        """Establish connection to Redis."""
        try:
            self.redis_client = redis.Redis(
                host=self.redis_host,
                port=self.redis_port,
                db=self.redis_db,
                password=self.redis_password,
                decode_responses=True,
                socket_connect_timeout=5,
                socket_keepalive=True
            )

            # Test connection
            await self.redis_client.ping()
            logger.info("Successfully connected to Redis")

        except Exception as e:
            logger.error(f"Failed to connect to Redis: {e}")
            raise

    async def disconnect(self):
        """Close Redis connection."""
        if self.redis_client:
            await self.redis_client.close()
            logger.info("Disconnected from Redis")

    def _get_cache_key(self, patient_id: str, session_id: str) -> str:
        """
        Generate cache key for patient clinical data.

        Args:
            patient_id: Patient MRN
            session_id: Session identifier

        Returns:
            Cache key string
        """
        return f"clinical_data:{patient_id}:{session_id}"

    async def get(
        self,
        patient_id: str,
        session_id: str
    ) -> Optional[PatientClinicalData]:
        """
        Retrieve cached patient clinical data.

        Args:
            patient_id: Patient MRN
            session_id: Session identifier

        Returns:
            PatientClinicalData if cached, None otherwise
        """
        if not self.redis_client:
            logger.warning("Redis client not connected, skipping cache lookup")
            return None

        try:
            cache_key = self._get_cache_key(patient_id, session_id)
            cached_data = await self.redis_client.get(cache_key)

            if cached_data:
                logger.info(f"Cache HIT for patient: {patient_id}, session: {session_id}")

                # Deserialize JSON to PatientClinicalData
                data_dict = json.loads(cached_data)
                clinical_data = PatientClinicalData(**data_dict)

                # Check if cache has expired based on cacheExpiresAt
                if clinical_data.cacheExpiresAt < datetime.utcnow():
                    logger.info(f"Cache expired for patient: {patient_id}, invalidating")
                    await self.delete(patient_id, session_id)
                    return None

                return clinical_data
            else:
                logger.info(f"Cache MISS for patient: {patient_id}, session: {session_id}")
                return None

        except json.JSONDecodeError as e:
            logger.error(f"Failed to deserialize cached data: {e}")
            # Delete corrupted cache entry
            await self.delete(patient_id, session_id)
            return None
        except Exception as e:
            logger.error(f"Cache retrieval error: {e}")
            return None

    async def set(
        self,
        patient_id: str,
        session_id: str,
        clinical_data: PatientClinicalData
    ) -> bool:
        """
        Cache patient clinical data with TTL.

        Args:
            patient_id: Patient MRN
            session_id: Session identifier
            clinical_data: PatientClinicalData to cache

        Returns:
            True if successfully cached, False otherwise
        """
        if not self.redis_client:
            logger.warning("Redis client not connected, skipping cache write")
            return False

        try:
            cache_key = self._get_cache_key(patient_id, session_id)

            # Serialize PatientClinicalData to JSON
            data_json = clinical_data.model_dump_json()

            # Set with TTL
            await self.redis_client.setex(
                cache_key,
                self.cache_ttl,
                data_json
            )

            logger.info(
                f"Cached clinical data for patient: {patient_id}, "
                f"session: {session_id}, TTL: {self.cache_ttl}s"
            )
            return True

        except Exception as e:
            logger.error(f"Cache write error: {e}")
            return False

    async def delete(self, patient_id: str, session_id: str) -> bool:
        """
        Delete cached patient clinical data.

        Args:
            patient_id: Patient MRN
            session_id: Session identifier

        Returns:
            True if successfully deleted, False otherwise
        """
        if not self.redis_client:
            logger.warning("Redis client not connected, skipping cache delete")
            return False

        try:
            cache_key = self._get_cache_key(patient_id, session_id)
            deleted_count = await self.redis_client.delete(cache_key)

            if deleted_count > 0:
                logger.info(f"Deleted cache for patient: {patient_id}, session: {session_id}")
                return True
            else:
                logger.info(f"No cache found to delete for patient: {patient_id}, session: {session_id}")
                return False

        except Exception as e:
            logger.error(f"Cache delete error: {e}")
            return False

    async def delete_all_for_patient(self, patient_id: str) -> int:
        """
        Delete all cached data for a patient (all sessions).

        Args:
            patient_id: Patient MRN

        Returns:
            Number of cache entries deleted
        """
        if not self.redis_client:
            logger.warning("Redis client not connected, skipping cache delete")
            return 0

        try:
            pattern = f"clinical_data:{patient_id}:*"
            keys = []

            # Scan for matching keys
            async for key in self.redis_client.scan_iter(match=pattern, count=100):
                keys.append(key)

            if keys:
                deleted_count = await self.redis_client.delete(*keys)
                logger.info(f"Deleted {deleted_count} cache entries for patient: {patient_id}")
                return deleted_count
            else:
                logger.info(f"No cache entries found for patient: {patient_id}")
                return 0

        except Exception as e:
            logger.error(f"Cache delete error: {e}")
            return 0

    async def health_check(self) -> bool:
        """
        Check if Redis connection is healthy.

        Returns:
            True if healthy, False otherwise
        """
        if not self.redis_client:
            return False

        try:
            await self.redis_client.ping()
            return True
        except Exception as e:
            logger.warning(f"Redis health check failed: {e}")
            return False

    async def get_stats(self) -> dict:
        """
        Get cache statistics.

        Returns:
            Dictionary with cache stats
        """
        if not self.redis_client:
            return {"connected": False}

        try:
            info = await self.redis_client.info("stats")

            return {
                "connected": True,
                "total_connections_received": info.get("total_connections_received", 0),
                "total_commands_processed": info.get("total_commands_processed", 0),
                "keyspace_hits": info.get("keyspace_hits", 0),
                "keyspace_misses": info.get("keyspace_misses", 0)
            }
        except Exception as e:
            logger.error(f"Failed to get cache stats: {e}")
            return {"connected": False, "error": str(e)}
