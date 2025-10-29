"""
Audit event handler for MongoDB insertion.
Provides append-only, immutable audit log functionality.
"""

from datetime import datetime
from typing import Optional, List
from pymongo.database import Database
from pymongo.errors import PyMongoError
import logging

from models.audit_event import AuditEvent, EventType, EventCategory, Outcome

logger = logging.getLogger(__name__)


class AuditEventHandler:
    """Handles audit event persistence to MongoDB."""

    def __init__(self, db: Database):
        """
        Initialize audit event handler.

        Args:
            db: MongoDB database instance (should be audit database)
        """
        self.db = db
        self.collection = db.audit_events

    async def create_audit_event(self, audit_event: AuditEvent) -> str:
        """
        Create a new audit event (append-only operation).

        Args:
            audit_event: AuditEvent instance to persist

        Returns:
            eventId of created audit event

        Raises:
            PyMongoError: If database insertion fails
        """
        try:
            # Convert Pydantic model to dict for MongoDB
            event_dict = audit_event.model_dump(mode='json')

            # Insert into audit_events collection (append-only)
            result = self.collection.insert_one(event_dict)

            logger.info(
                f"Audit event created: eventId={audit_event.eventId}, "
                f"eventType={audit_event.eventType.value}, "
                f"correlationId={audit_event.correlationId}"
            )

            return audit_event.eventId

        except PyMongoError as e:
            logger.error(
                f"Failed to create audit event: eventId={audit_event.eventId}, error={e}",
                extra={"correlationId": audit_event.correlationId}
            )
            raise

    async def get_audit_events(
        self,
        patient_id: Optional[str] = None,
        user_id: Optional[str] = None,
        event_type: Optional[EventType] = None,
        event_category: Optional[EventCategory] = None,
        outcome: Optional[Outcome] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        correlation_id: Optional[str] = None,
        limit: int = 100,
        skip: int = 0
    ) -> List[dict]:
        """
        Query audit events with filters.

        Args:
            patient_id: Filter by patient MRN
            user_id: Filter by actor user ID
            event_type: Filter by event type
            event_category: Filter by event category
            outcome: Filter by outcome
            start_date: Filter events after this timestamp
            end_date: Filter events before this timestamp
            correlation_id: Filter by correlation ID
            limit: Maximum number of results (default 100, max 1000)
            skip: Number of results to skip for pagination

        Returns:
            List of audit event documents
        """
        try:
            # Build query filter
            query = {}

            if patient_id:
                query["resource.patientId"] = patient_id

            if user_id:
                query["actor.userId"] = user_id

            if event_type:
                query["eventType"] = event_type.value

            if event_category:
                query["eventCategory"] = event_category.value

            if outcome:
                query["outcome"] = outcome.value

            if correlation_id:
                query["correlationId"] = correlation_id

            # Date range filter
            if start_date or end_date:
                query["timestamp"] = {}
                if start_date:
                    query["timestamp"]["$gte"] = start_date
                if end_date:
                    query["timestamp"]["$lte"] = end_date

            # Enforce maximum limit
            limit = min(limit, 1000)

            # Execute query with pagination and sorting (newest first)
            cursor = self.collection.find(query).sort("timestamp", -1).skip(skip).limit(limit)
            events = list(cursor)

            # Convert ObjectId to string for JSON serialization
            for event in events:
                event["_id"] = str(event["_id"])

            logger.info(
                f"Retrieved {len(events)} audit events with filters: "
                f"patientId={patient_id}, userId={user_id}, eventType={event_type}"
            )

            return events

        except PyMongoError as e:
            logger.error(f"Failed to retrieve audit events: error={e}")
            raise

    async def get_audit_event_by_id(self, event_id: str) -> Optional[dict]:
        """
        Retrieve a single audit event by eventId.

        Args:
            event_id: Unique event identifier

        Returns:
            Audit event document or None if not found
        """
        try:
            event = self.collection.find_one({"eventId": event_id})

            if event:
                event["_id"] = str(event["_id"])
                logger.info(f"Retrieved audit event: eventId={event_id}")
            else:
                logger.warning(f"Audit event not found: eventId={event_id}")

            return event

        except PyMongoError as e:
            logger.error(f"Failed to retrieve audit event: eventId={event_id}, error={e}")
            raise

    async def get_patient_audit_trail(
        self,
        patient_id: str,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        limit: int = 100
    ) -> List[dict]:
        """
        Retrieve complete audit trail for a specific patient (HIPAA compliance).

        Args:
            patient_id: Patient MRN
            start_date: Filter events after this timestamp
            end_date: Filter events before this timestamp
            limit: Maximum number of results

        Returns:
            List of audit events for the patient
        """
        return await self.get_audit_events(
            patient_id=patient_id,
            start_date=start_date,
            end_date=end_date,
            limit=limit
        )

    async def get_user_activity(
        self,
        user_id: str,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        limit: int = 100
    ) -> List[dict]:
        """
        Retrieve audit trail for a specific user's activity.

        Args:
            user_id: Provider ID or system user
            start_date: Filter events after this timestamp
            end_date: Filter events before this timestamp
            limit: Maximum number of results

        Returns:
            List of audit events for the user
        """
        return await self.get_audit_events(
            user_id=user_id,
            start_date=start_date,
            end_date=end_date,
            limit=limit
        )

    async def get_correlation_trace(self, correlation_id: str) -> List[dict]:
        """
        Retrieve all audit events for a specific correlation ID (distributed tracing).

        Args:
            correlation_id: Correlation ID for request tracing

        Returns:
            List of audit events with the correlation ID
        """
        return await self.get_audit_events(
            correlation_id=correlation_id,
            limit=1000  # Higher limit for trace analysis
        )
