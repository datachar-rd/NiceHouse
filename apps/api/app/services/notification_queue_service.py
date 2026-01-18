"""
Enhanced notification queue service with Redis-based queuing and rate limiting.
This service provides advanced queuing capabilities for notification processing.
"""

import asyncio
import json
import logging
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple
from uuid import UUID

# Redis removed; using DB-backed queue only
from sqlalchemy import and_, func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from ..config import get_settings
from ..database import get_db_session
from ..models.notification import (
    Notification,
    NotificationDevice,
    NotificationPriority,
    NotificationQueue,
    NotificationStatus,
    NotificationType,
)
from ..models.user import User
from ..utils.exceptions import NiceHouseError

logger = logging.getLogger(__name__)
settings = get_settings()


class QueuePriority(Enum):
    """Queue priority levels."""

    LOW = 1
    NORMAL = 5
    HIGH = 10
    URGENT = 20


class NotificationQueueError(NiceHouseError):
    """Notification queue service errors."""

    pass


class NotificationQueueService:
    """Enhanced service for notification queue management with Redis."""

    def __init__(self):
        self.queue_prefix = "notification_queue"
        self.rate_limit_prefix = "rate_limit"
        self.batch_size = 100

    async def close(self):
        """No external resources to close."""

    async def enqueue_notification(
        self,
        notification_id: UUID,
        priority: QueuePriority = QueuePriority.NORMAL,
        delay_seconds: int = 0,
        queue_name: str = "default",
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        Enqueue notification for processing with Redis-based queuing.

        Args:
            notification_id: ID of the notification to queue
            priority: Queue priority level
            delay_seconds: Delay before processing (0 for immediate)
            queue_name: Name of the queue
            metadata: Additional metadata for processing

        Returns:
            Dict with queue result information
        """
        try:
            # Create queue item in database
            async with get_db_session() as db:
                queue_item = NotificationQueue(
                    notification_id=notification_id,
                    queue_name=queue_name,
                    priority=priority.value,
                    scheduled_for=(
                        datetime.utcnow() + timedelta(seconds=delay_seconds)
                        if delay_seconds > 0
                        else None
                    ),
                )
                db.add(queue_item)
                await db.commit()

                # Redis queue removed. DB row serves as the queue entry.

                logger.info(
                    f"Enqueued notification {notification_id} in queue {queue_name} with priority {priority.name}"
                )

                return {
                    "success": True,
                    "queue_item_id": str(queue_item.id),
                    "queue_name": queue_name,
                    "priority": priority.name,
                    "scheduled_for": (
                        queue_item.scheduled_for.isoformat()
                        if queue_item.scheduled_for
                        else None
                    ),
                }

        except Exception as e:
            logger.error(f"Failed to enqueue notification {notification_id}: {e}")
            raise NotificationQueueError(f"Failed to enqueue notification: {e}")

    def _calculate_score(self, priority: QueuePriority, delay_seconds: int) -> float:
        """Calculate Redis sorted set score for queue ordering."""
        # Higher priority = lower score (processed first)
        # Delayed items get higher scores based on timestamp
        base_score = datetime.utcnow().timestamp() + delay_seconds
        priority_adjustment = (20 - priority.value) * 1000  # Priority adjustment
        return base_score - priority_adjustment

    async def dequeue_batch(
        self,
        queue_name: str = "default",
        batch_size: Optional[int] = None,
        consumer_id: str = "default_consumer",
    ) -> List[Dict[str, Any]]:
        """
        Dequeue a batch of notifications for processing.

        Args:
            queue_name: Name of the queue to process
            batch_size: Number of items to dequeue (defaults to service batch_size)
            consumer_id: ID of the consumer processing the batch

        Returns:
            List of notification items to process
        """
        batch_size = batch_size or self.batch_size
        queue_key = f"{self.queue_prefix}:{queue_name}"
        processing_key = f"{queue_key}:processing:{consumer_id}"

        try:
            # Get items ready for processing (score <= current timestamp)
            current_time = datetime.utcnow().timestamp()

            # Use Redis transaction to atomically move items to processing
            async with self.redis_client.pipeline(transaction=True) as pipe:
                # Get items ready for processing
                items = await self.redis_client.zrangebyscore(
                    queue_key,
                    min=0,
                    max=current_time,
                    start=0,
                    num=batch_size,
                    withscores=True,
                )

                if not items:
                    return []

                # Move items to processing set
                for item_data, score in items:
                    pipe.zrem(queue_key, item_data)
                    pipe.zadd(processing_key, {item_data: score})
                    # Set expiration for processing key (cleanup orphaned items)
                    pipe.expire(processing_key, 3600)  # 1 hour

                await pipe.execute()

            # Parse and return items
            result = []
            for item_data, score in items:
                try:
                    parsed_data = json.loads(item_data)
                    parsed_data["score"] = score
                    result.append(parsed_data)
                except json.JSONDecodeError as e:
                    logger.error(f"Failed to parse queue item data: {e}")
                    continue

            logger.info(f"Dequeued {len(result)} items from queue {queue_name}")
            return result

        except Exception as e:
            logger.error(f"Failed to dequeue from {queue_name}: {e}")
            raise NotificationQueueError(f"Failed to dequeue batch: {e}")

    async def acknowledge_processed(
        self,
        queue_item_id: UUID,
        queue_name: str = "default",
        consumer_id: str = "default_consumer",
        success: bool = True,
        error_message: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Acknowledge that a notification has been processed.

        Args:
            queue_item_id: ID of the queue item
            queue_name: Name of the queue
            consumer_id: ID of the consumer
            success: Whether processing was successful
            error_message: Error message if processing failed

        Returns:
            Dict with acknowledgment result
        """
        try:
            processing_key = (
                f"{self.queue_prefix}:{queue_name}:processing:{consumer_id}"
            )

            # Update database record
            async with get_db_session() as db:
                result = await db.execute(
                    select(NotificationQueue).where(
                        NotificationQueue.id == queue_item_id
                    )
                )
                queue_item = result.scalar_one_or_none()

                if not queue_item:
                    logger.warning(f"Queue item {queue_item_id} not found")
                    return {"success": False, "error": "Queue item not found"}

                if success:
                    queue_item.status = "completed"
                    queue_item.processed_at = datetime.utcnow()
                else:
                    queue_item.attempts += 1
                    queue_item.error_message = error_message

                    # Retry logic
                    if queue_item.attempts < queue_item.max_attempts:
                        queue_item.status = "queued"
                        queue_item.next_retry_at = datetime.utcnow() + timedelta(
                            minutes=2**queue_item.attempts  # Exponential backoff
                        )

                        # Re-queue for retry
                        await self._requeue_for_retry(queue_item, db)
                    else:
                        queue_item.status = "failed"

                await db.commit()

            # Remove from processing set
            # Find and remove the item from processing set
            processing_items = await self.redis_client.zrange(processing_key, 0, -1)
            for item_data in processing_items:
                try:
                    parsed_data = json.loads(item_data)
                    if parsed_data.get("queue_item_id") == str(queue_item_id):
                        await self.redis_client.zrem(processing_key, item_data)
                        break
                except json.JSONDecodeError:
                    continue

            return {
                "success": True,
                "status": queue_item.status,
                "attempts": queue_item.attempts,
            }

        except Exception as e:
            logger.error(f"Failed to acknowledge queue item {queue_item_id}: {e}")
            raise NotificationQueueError(f"Failed to acknowledge processing: {e}")

    async def _requeue_for_retry(self, queue_item: NotificationQueue, db: AsyncSession):
        """Re-queue item for retry with exponential backoff."""
        try:
            queue_key = f"{self.queue_prefix}:{queue_item.queue_name}"

            # Calculate retry delay
            retry_delay = 2**queue_item.attempts * 60  # Minutes to seconds
            score = self._calculate_score(
                QueuePriority(queue_item.priority), retry_delay
            )

            queue_data = {
                "queue_item_id": str(queue_item.id),
                "notification_id": str(queue_item.notification_id),
                "priority": queue_item.priority,
                "scheduled_for": queue_item.next_retry_at.isoformat(),
                "metadata": {"retry_attempt": queue_item.attempts},
            }

            await self.redis_client.zadd(queue_key, {json.dumps(queue_data): score})

            logger.info(
                f"Re-queued item {queue_item.id} for retry (attempt {queue_item.attempts})"
            )

        except Exception as e:
            logger.error(f"Failed to re-queue item {queue_item.id}: {e}")
            raise

    async def get_queue_stats(self, queue_name: str = "default") -> Dict[str, Any]:
        """Get statistics for a queue."""
        try:
            queue_key = f"{self.queue_prefix}:{queue_name}"

            # Get queue length
            total_items = await self.redis_client.zcard(queue_key)

            # Get items ready for processing
            current_time = datetime.utcnow().timestamp()
            ready_items = await self.redis_client.zcount(queue_key, 0, current_time)

            # Get scheduled items
            scheduled_items = total_items - ready_items

            # Get database stats
            async with get_db_session() as db:
                # Pending items
                pending_result = await db.execute(
                    select(func.count(NotificationQueue.id)).where(
                        and_(
                            NotificationQueue.queue_name == queue_name,
                            NotificationQueue.status == "queued",
                        )
                    )
                )
                pending_count = pending_result.scalar() or 0

                # Processing items
                processing_result = await db.execute(
                    select(func.count(NotificationQueue.id)).where(
                        and_(
                            NotificationQueue.queue_name == queue_name,
                            NotificationQueue.status == "processing",
                        )
                    )
                )
                processing_count = processing_result.scalar() or 0

                # Failed items
                failed_result = await db.execute(
                    select(func.count(NotificationQueue.id)).where(
                        and_(
                            NotificationQueue.queue_name == queue_name,
                            NotificationQueue.status == "failed",
                        )
                    )
                )
                failed_count = failed_result.scalar() or 0

                # Completed items (last 24 hours)
                completed_result = await db.execute(
                    select(func.count(NotificationQueue.id)).where(
                        and_(
                            NotificationQueue.queue_name == queue_name,
                            NotificationQueue.status == "completed",
                            NotificationQueue.processed_at
                            >= datetime.utcnow() - timedelta(days=1),
                        )
                    )
                )
                completed_count = completed_result.scalar() or 0

            return {
                "queue_name": queue_name,
                "redis_stats": {
                    "total_items": total_items,
                    "ready_items": ready_items,
                    "scheduled_items": scheduled_items,
                },
                "database_stats": {
                    "pending": pending_count,
                    "processing": processing_count,
                    "failed": failed_count,
                    "completed_24h": completed_count,
                },
                "timestamp": datetime.utcnow().isoformat(),
            }

        except Exception as e:
            logger.error(f"Failed to get queue stats for {queue_name}: {e}")
            raise NotificationQueueError(f"Failed to get queue stats: {e}")

    async def cleanup_stale_processing_items(
        self, queue_name: str = "default", max_age_minutes: int = 60
    ) -> Dict[str, Any]:
        """Clean up stale items in processing state."""
        try:
            processing_pattern = f"{self.queue_prefix}:{queue_name}:processing:*"
            processing_keys = await self.redis_client.keys(processing_pattern)

            cleaned_count = 0
            cutoff_time = datetime.utcnow().timestamp() - (max_age_minutes * 60)

            for processing_key in processing_keys:
                # Get stale items
                stale_items = await self.redis_client.zrangebyscore(
                    processing_key, min=0, max=cutoff_time, withscores=True
                )

                if stale_items:
                    # Move back to main queue
                    queue_key = f"{self.queue_prefix}:{queue_name}"

                    async with self.redis_client.pipeline(transaction=True) as pipe:
                        for item_data, score in stale_items:
                            pipe.zrem(processing_key, item_data)
                            # Re-queue with current timestamp
                            new_score = datetime.utcnow().timestamp()
                            pipe.zadd(queue_key, {item_data: new_score})

                        await pipe.execute()

                    cleaned_count += len(stale_items)
                    logger.info(
                        f"Cleaned up {len(stale_items)} stale items from {processing_key}"
                    )

            return {
                "success": True,
                "cleaned_items": cleaned_count,
                "max_age_minutes": max_age_minutes,
            }

        except Exception as e:
            logger.error(f"Failed to cleanup stale processing items: {e}")
            raise NotificationQueueError(f"Failed to cleanup stale items: {e}")

    # Rate limiting methods
    async def check_rate_limit(
        self,
        user_id: UUID,
        notification_type: NotificationType,
        window_minutes: int = 60,
        max_count: int = 10,
    ) -> Tuple[bool, Dict[str, Any]]:
        """
        Check if user has exceeded rate limit for notification type.

        Args:
            user_id: User ID to check
            notification_type: Type of notification
            window_minutes: Time window in minutes
            max_count: Maximum notifications allowed in window

        Returns:
            Tuple of (allowed, rate_limit_info)
        """
        try:
            rate_key = f"{self.rate_limit_prefix}:{user_id}:{notification_type.value}:{window_minutes}"
            current_time = datetime.utcnow()
            window_start = current_time - timedelta(minutes=window_minutes)

            # Remove old entries
            await self.redis_client.zremrangebyscore(
                rate_key, min=0, max=window_start.timestamp()
            )

            # Count current entries
            current_count = await self.redis_client.zcard(rate_key)

            if current_count >= max_count:
                # Get oldest entry to determine when limit resets
                oldest_entries = await self.redis_client.zrange(
                    rate_key, 0, 0, withscores=True
                )

                reset_time = None
                if oldest_entries:
                    oldest_timestamp = oldest_entries[0][1]
                    reset_time = datetime.fromtimestamp(oldest_timestamp) + timedelta(
                        minutes=window_minutes
                    )

                return False, {
                    "allowed": False,
                    "current_count": current_count,
                    "max_count": max_count,
                    "window_minutes": window_minutes,
                    "reset_time": reset_time.isoformat() if reset_time else None,
                }

            return True, {
                "allowed": True,
                "current_count": current_count,
                "max_count": max_count,
                "window_minutes": window_minutes,
                "remaining": max_count - current_count,
            }

        except Exception as e:
            logger.error(f"Failed to check rate limit for user {user_id}: {e}")
            # Allow on error to avoid blocking notifications
            return True, {"allowed": True, "error": str(e)}

    async def record_notification_sent(
        self, user_id: UUID, notification_type: NotificationType
    ) -> Dict[str, Any]:
        """Record that a notification was sent for rate limiting."""
        try:
            current_time = datetime.utcnow()

            # Record for different time windows
            for window_minutes in [60, 1440]:  # 1 hour, 24 hours
                rate_key = f"{self.rate_limit_prefix}:{user_id}:{notification_type.value}:{window_minutes}"

                # Add current timestamp
                await self.redis_client.zadd(
                    rate_key, {str(current_time.timestamp()): current_time.timestamp()}
                )

                # Set expiration
                await self.redis_client.expire(rate_key, window_minutes * 60)

            return {"success": True, "recorded_at": current_time.isoformat()}

        except Exception as e:
            logger.error(f"Failed to record notification for user {user_id}: {e}")
            return {"success": False, "error": str(e)}

    async def get_user_rate_limit_status(self, user_id: UUID) -> Dict[str, Any]:
        """Get rate limit status for all notification types for a user."""
        try:
            status = {}

            for notification_type in NotificationType:
                # Check hourly limit
                hourly_allowed, hourly_info = await self.check_rate_limit(
                    user_id, notification_type, window_minutes=60, max_count=10
                )

                # Check daily limit
                daily_allowed, daily_info = await self.check_rate_limit(
                    user_id, notification_type, window_minutes=1440, max_count=50
                )

                status[notification_type.value] = {
                    "hourly": hourly_info,
                    "daily": daily_info,
                    "overall_allowed": hourly_allowed and daily_allowed,
                }

            return {
                "user_id": str(user_id),
                "rate_limits": status,
                "timestamp": datetime.utcnow().isoformat(),
            }

        except Exception as e:
            logger.error(f"Failed to get rate limit status for user {user_id}: {e}")
            return {"error": str(e)}


# Global notification queue service instance
notification_queue_service = NotificationQueueService()


async def get_notification_queue_service() -> NotificationQueueService:
    """Get notification queue service instance."""
    return notification_queue_service
