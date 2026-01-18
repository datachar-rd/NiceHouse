"""Celery tasks for notification processing."""

import logging
from datetime import datetime, timedelta
from typing import Any, Dict, List
from uuid import UUID

from celery import Celery
from sqlalchemy import and_, func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from ..database import get_db_session
from ..models.notification import (
    Notification,
    NotificationAnalytics,
    NotificationCategory,
    NotificationDevice,
    NotificationQueue,
    NotificationStatus,
    NotificationType,
)
from ..models.user import User
from ..services.firebase_service import firebase_service
from ..services.notification_queue_service import notification_queue_service
from ..services.notification_service import notification_service

logger = logging.getLogger(__name__)

# Initialize Celery app
celery_app = Celery(
    "nicehouse_notifications", broker="memory://", backend="cache+memory://"
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="America/Santo_Domingo",
    enable_utc=True,
    task_routes={
        "app.tasks.notifications.process_notification_queue": {
            "queue": "notifications"
        },
        "app.tasks.notifications.send_scheduled_notifications": {
            "queue": "notifications"
        },
        "app.tasks.notifications.cleanup_old_notifications": {"queue": "maintenance"},
        "app.tasks.notifications.update_notification_analytics": {"queue": "analytics"},
    },
)


@celery_app.task(bind=True, max_retries=3)
def process_notification_queue(
    self, queue_name: str = "default", consumer_id: str = None
):
    """Process notifications in the queue (Redis removed)."""

    try:
        import asyncio

        consumer_id = consumer_id or f"worker_{self.request.id}"
        return asyncio.run(_process_notification_queue_async(queue_name, consumer_id))
    except Exception as e:
        logger.error(f"Failed to process notification queue: {e}")
        raise self.retry(countdown=60, exc=e)


async def _process_notification_queue_async(queue_name: str, consumer_id: str):
    """Enhanced async implementation of process_notification_queue."""

    try:
        # Dequeue batch of notifications
        queue_items = await notification_queue_service.dequeue_batch(
            queue_name=queue_name,
            batch_size=50,  # Process in smaller batches for better performance
            consumer_id=consumer_id,
        )

        if not queue_items:
            logger.info(f"No notifications to process in queue: {queue_name}")
            return {"processed": 0, "failed": 0, "skipped": 0}

        processed_count = 0
        failed_count = 0
        skipped_count = 0

        async with get_db_session() as db:
            for queue_item_data in queue_items:
                try:
                    queue_item_id = UUID(queue_item_data["queue_item_id"])
                    notification_id = UUID(queue_item_data["notification_id"])

                    # Get notification with user data
                    notification_result = await db.execute(
                        select(Notification)
                        .where(Notification.id == notification_id)
                        .options(selectinload(Notification.user))
                    )
                    notification = notification_result.scalar_one_or_none()

                    if not notification:
                        logger.warning(f"Notification {notification_id} not found")
                        await notification_queue_service.acknowledge_processed(
                            queue_item_id=queue_item_id,
                            queue_name=queue_name,
                            consumer_id=consumer_id,
                            success=False,
                            error_message="Notification not found",
                        )
                        skipped_count += 1
                        continue

                    # Check rate limits before processing
                    allowed, rate_info = (
                        await notification_queue_service.check_rate_limit(
                            user_id=notification.user_id,
                            notification_type=notification.notification_type,
                            window_minutes=60,
                            max_count=10,
                        )
                    )

                    if not allowed:
                        logger.info(
                            f"Rate limit exceeded for user {notification.user_id}, re-queuing"
                        )
                        # Re-queue with delay
                        await notification_queue_service.enqueue_notification(
                            notification_id=notification_id,
                            delay_seconds=300,  # 5 minute delay
                            queue_name=queue_name,
                        )
                        await notification_queue_service.acknowledge_processed(
                            queue_item_id=queue_item_id,
                            queue_name=queue_name,
                            consumer_id=consumer_id,
                            success=True,  # Successfully handled (re-queued)
                        )
                        skipped_count += 1
                        continue

                    # Send notification
                    content = {
                        "title": notification.title,
                        "body": notification.body,
                        "action_url": notification.action_url,
                    }

                    send_result = (
                        await notification_service._send_immediate_notification(
                            notification, notification.user, content, db
                        )
                    )

                    if send_result["success"]:
                        # Record for rate limiting
                        await notification_queue_service.record_notification_sent(
                            user_id=notification.user_id,
                            notification_type=notification.notification_type,
                        )

                        await notification_queue_service.acknowledge_processed(
                            queue_item_id=queue_item_id,
                            queue_name=queue_name,
                            consumer_id=consumer_id,
                            success=True,
                        )
                        processed_count += 1
                    else:
                        await notification_queue_service.acknowledge_processed(
                            queue_item_id=queue_item_id,
                            queue_name=queue_name,
                            consumer_id=consumer_id,
                            success=False,
                            error_message=send_result.get("error", "Unknown error"),
                        )
                        failed_count += 1

                except Exception as e:
                    logger.error(
                        f"Failed to process queue item {queue_item_data.get('queue_item_id')}: {e}"
                    )

                    try:
                        await notification_queue_service.acknowledge_processed(
                            queue_item_id=UUID(queue_item_data["queue_item_id"]),
                            queue_name=queue_name,
                            consumer_id=consumer_id,
                            success=False,
                            error_message=str(e),
                        )
                    except Exception as ack_error:
                        logger.error(f"Failed to acknowledge failed item: {ack_error}")

                    failed_count += 1

        logger.info(
            f"Queue processing complete for {queue_name}: "
            f"processed={processed_count}, failed={failed_count}, skipped={skipped_count}"
        )

        return {
            "processed": processed_count,
            "failed": failed_count,
            "skipped": skipped_count,
            "total": len(queue_items),
        }

    except Exception as e:
        logger.error(f"Failed to process notification queue {queue_name}: {e}")
        raise


@celery_app.task(bind=True)
def send_scheduled_notifications(self):
    """Send notifications that are scheduled for now."""

    try:
        import asyncio

        return asyncio.run(_send_scheduled_notifications_async())
    except Exception as e:
        logger.error(f"Failed to send scheduled notifications: {e}")
        raise


async def _send_scheduled_notifications_async():
    """Async implementation of send_scheduled_notifications."""

    async with get_db_session() as db:
        try:
            # Get notifications scheduled for now or earlier
            result = await db.execute(
                select(Notification)
                .where(
                    and_(
                        Notification.status == NotificationStatus.PENDING,
                        Notification.scheduled_at <= datetime.utcnow(),
                    )
                )
                .options(selectinload(Notification.user))
                .limit(100)  # Process in batches
            )

            notifications = result.scalars().all()

            if not notifications:
                logger.info("No scheduled notifications to send")
                return {"sent": 0}

            sent_count = 0

            for notification in notifications:
                try:
                    # Send notification
                    content = {
                        "title": notification.title,
                        "body": notification.body,
                        "action_url": notification.action_url,
                    }

                    result = await notification_service._send_immediate_notification(
                        notification, notification.user, content, db
                    )

                    if result["success"]:
                        sent_count += 1

                except Exception as e:
                    logger.error(
                        f"Failed to send scheduled notification {notification.id}: {e}"
                    )
                    notification.status = NotificationStatus.FAILED
                    notification.failed_at = datetime.utcnow()
                    await db.commit()

            logger.info(f"Sent {sent_count} scheduled notifications")
            return {"sent": sent_count}

        except Exception as e:
            logger.error(f"Failed to send scheduled notifications: {e}")
            raise


@celery_app.task(bind=True)
def cleanup_old_notifications(self, days_to_keep: int = 90):
    """Clean up old notifications and related data."""

    try:
        import asyncio

        return asyncio.run(_cleanup_old_notifications_async(days_to_keep))
    except Exception as e:
        logger.error(f"Failed to cleanup old notifications: {e}")
        raise


async def _cleanup_old_notifications_async(days_to_keep: int):
    """Async implementation of cleanup_old_notifications."""

    async with get_db_session() as db:
        try:
            cutoff_date = datetime.utcnow() - timedelta(days=days_to_keep)

            # Delete old notifications
            notifications_result = await db.execute(
                select(Notification).where(Notification.created_at < cutoff_date)
            )
            old_notifications = notifications_result.scalars().all()

            for notification in old_notifications:
                await db.delete(notification)

            # Delete old queue items
            queue_result = await db.execute(
                select(NotificationQueue).where(
                    and_(
                        NotificationQueue.created_at < cutoff_date,
                        NotificationQueue.status.in_(["completed", "failed"]),
                    )
                )
            )
            old_queue_items = queue_result.scalars().all()

            for queue_item in old_queue_items:
                await db.delete(queue_item)

            # Deactivate old devices (not used in 30 days)
            device_cutoff = datetime.utcnow() - timedelta(days=30)
            await db.execute(
                update(NotificationDevice)
                .where(
                    or_(
                        NotificationDevice.last_used_at < device_cutoff,
                        NotificationDevice.last_used_at.is_(None),
                    )
                )
                .values(is_active=False)
            )

            await db.commit()

            logger.info(
                f"Cleaned up {len(old_notifications)} notifications and "
                f"{len(old_queue_items)} queue items older than {days_to_keep} days"
            )

            return {
                "deleted_notifications": len(old_notifications),
                "deleted_queue_items": len(old_queue_items),
            }

        except Exception as e:
            logger.error(f"Failed to cleanup old notifications: {e}")
            raise


@celery_app.task(bind=True)
def update_notification_analytics(self):
    """Update notification analytics data."""

    try:
        import asyncio

        return asyncio.run(_update_notification_analytics_async())
    except Exception as e:
        logger.error(f"Failed to update notification analytics: {e}")
        raise


async def _update_notification_analytics_async():
    """Async implementation of update_notification_analytics."""

    async with get_db_session() as db:
        try:
            # Get current hour
            current_time = datetime.utcnow()
            current_date = current_time.date()
            current_hour = current_time.hour

            # Calculate analytics for each notification type and category
            for notification_type in NotificationType:
                for category in NotificationCategory:
                    # Get counts for this hour
                    sent_result = await db.execute(
                        select(func.count(Notification.id)).where(
                            and_(
                                Notification.notification_type == notification_type,
                                Notification.category == category,
                                Notification.sent_at
                                >= datetime.combine(current_date, datetime.min.time()),
                                Notification.sent_at
                                < datetime.combine(current_date, datetime.min.time())
                                + timedelta(hours=current_hour + 1),
                                Notification.status == NotificationStatus.SENT,
                            )
                        )
                    )
                    sent_count = sent_result.scalar() or 0

                    delivered_result = await db.execute(
                        select(func.count(Notification.id)).where(
                            and_(
                                Notification.notification_type == notification_type,
                                Notification.category == category,
                                Notification.delivered_at
                                >= datetime.combine(current_date, datetime.min.time()),
                                Notification.delivered_at
                                < datetime.combine(current_date, datetime.min.time())
                                + timedelta(hours=current_hour + 1),
                                Notification.status == NotificationStatus.DELIVERED,
                            )
                        )
                    )
                    delivered_count = delivered_result.scalar() or 0

                    failed_result = await db.execute(
                        select(func.count(Notification.id)).where(
                            and_(
                                Notification.notification_type == notification_type,
                                Notification.category == category,
                                Notification.failed_at
                                >= datetime.combine(current_date, datetime.min.time()),
                                Notification.failed_at
                                < datetime.combine(current_date, datetime.min.time())
                                + timedelta(hours=current_hour + 1),
                                Notification.status == NotificationStatus.FAILED,
                            )
                        )
                    )
                    failed_count = failed_result.scalar() or 0

                    read_result = await db.execute(
                        select(func.count(Notification.id)).where(
                            and_(
                                Notification.notification_type == notification_type,
                                Notification.category == category,
                                Notification.read_at
                                >= datetime.combine(current_date, datetime.min.time()),
                                Notification.read_at
                                < datetime.combine(current_date, datetime.min.time())
                                + timedelta(hours=current_hour + 1),
                            )
                        )
                    )
                    read_count = read_result.scalar() or 0

                    clicked_result = await db.execute(
                        select(func.count(Notification.id)).where(
                            and_(
                                Notification.notification_type == notification_type,
                                Notification.category == category,
                                Notification.clicked_at
                                >= datetime.combine(current_date, datetime.min.time()),
                                Notification.clicked_at
                                < datetime.combine(current_date, datetime.min.time())
                                + timedelta(hours=current_hour + 1),
                            )
                        )
                    )
                    clicked_count = clicked_result.scalar() or 0

                    # Skip if no activity
                    if sent_count == 0 and delivered_count == 0 and failed_count == 0:
                        continue

                    # Calculate rates
                    delivery_rate = (
                        int((delivered_count / sent_count * 100))
                        if sent_count > 0
                        else 0
                    )
                    read_rate = (
                        int((read_count / delivered_count * 100))
                        if delivered_count > 0
                        else 0
                    )
                    click_rate = (
                        int((clicked_count / delivered_count * 100))
                        if delivered_count > 0
                        else 0
                    )

                    # Check if analytics record exists
                    existing_result = await db.execute(
                        select(NotificationAnalytics).where(
                            and_(
                                NotificationAnalytics.date == current_date,
                                NotificationAnalytics.hour == current_hour,
                                NotificationAnalytics.notification_type
                                == notification_type,
                                NotificationAnalytics.category == category,
                            )
                        )
                    )
                    existing = existing_result.scalar_one_or_none()

                    if existing:
                        # Update existing record
                        existing.sent_count = sent_count
                        existing.delivered_count = delivered_count
                        existing.failed_count = failed_count
                        existing.read_count = read_count
                        existing.clicked_count = clicked_count
                        existing.delivery_rate = delivery_rate
                        existing.read_rate = read_rate
                        existing.click_rate = click_rate
                        existing.updated_at = datetime.utcnow()
                    else:
                        # Create new record
                        analytics = NotificationAnalytics(
                            date=current_date,
                            hour=current_hour,
                            notification_type=notification_type,
                            category=category,
                            sent_count=sent_count,
                            delivered_count=delivered_count,
                            failed_count=failed_count,
                            read_count=read_count,
                            clicked_count=clicked_count,
                            delivery_rate=delivery_rate,
                            read_rate=read_rate,
                            click_rate=click_rate,
                        )
                        db.add(analytics)

            await db.commit()

            logger.info(
                f"Updated notification analytics for {current_date} hour {current_hour}"
            )
            return {"success": True, "date": str(current_date), "hour": current_hour}

        except Exception as e:
            logger.error(f"Failed to update notification analytics: {e}")
            raise


@celery_app.task(bind=True)
def validate_device_tokens(self):
    """Validate and clean up invalid device tokens."""

    try:
        import asyncio

        return asyncio.run(_validate_device_tokens_async())
    except Exception as e:
        logger.error(f"Failed to validate device tokens: {e}")
        raise


@celery_app.task(bind=True)
def maintain_notification_queues(self):
    """Maintain notification queues - cleanup stale items and monitor health."""

    try:
        import asyncio

        return asyncio.run(_maintain_notification_queues_async())
    except Exception as e:
        logger.error(f"Failed to maintain notification queues: {e}")
        raise


async def _maintain_notification_queues_async():
    """Async implementation of maintain_notification_queues."""

    try:
        maintenance_results = {}

        # List of queues to maintain
        queue_names = ["default", "high_priority", "low_priority", "scheduled"]

        for queue_name in queue_names:
            try:
                # Cleanup stale processing items
                cleanup_result = (
                    await notification_queue_service.cleanup_stale_processing_items(
                        queue_name=queue_name, max_age_minutes=60
                    )
                )

                # Get queue statistics
                stats = await notification_queue_service.get_queue_stats(queue_name)

                maintenance_results[queue_name] = {
                    "cleanup": cleanup_result,
                    "stats": stats,
                }

                # Log warnings for unhealthy queues
                redis_stats = stats["redis_stats"]
                db_stats = stats["database_stats"]

                if redis_stats["total_items"] > 1000:
                    logger.warning(
                        f"Queue {queue_name} has {redis_stats['total_items']} items - consider scaling"
                    )

                if db_stats["failed"] > 100:
                    logger.warning(
                        f"Queue {queue_name} has {db_stats['failed']} failed items"
                    )

                if db_stats["processing"] > 50:
                    logger.warning(
                        f"Queue {queue_name} has {db_stats['processing']} items stuck in processing"
                    )

            except Exception as e:
                logger.error(f"Failed to maintain queue {queue_name}: {e}")
                maintenance_results[queue_name] = {"error": str(e)}

        logger.info("Queue maintenance completed")
        return maintenance_results

    except Exception as e:
        logger.error(f"Failed to maintain notification queues: {e}")
        raise


@celery_app.task(bind=True)
def process_batch_notifications(
    self, notification_ids: List[str], queue_name: str = "batch"
):
    """Process a batch of notifications efficiently."""

    try:
        import asyncio

        return asyncio.run(
            _process_batch_notifications_async(notification_ids, queue_name)
        )
    except Exception as e:
        logger.error(f"Failed to process batch notifications: {e}")
        raise


async def _process_batch_notifications_async(
    notification_ids: List[str], queue_name: str
):
    """Async implementation of process_batch_notifications."""

    try:
        from ..services.notification_queue_service import QueuePriority

        enqueued_count = 0
        failed_count = 0

        # Enqueue all notifications with batch priority
        for notification_id_str in notification_ids:
            try:
                notification_id = UUID(notification_id_str)

                await notification_queue_service.enqueue_notification(
                    notification_id=notification_id,
                    priority=QueuePriority.NORMAL,
                    queue_name=queue_name,
                    metadata={"batch_processing": True},
                )

                enqueued_count += 1

            except Exception as e:
                logger.error(
                    f"Failed to enqueue notification {notification_id_str}: {e}"
                )
                failed_count += 1

        # Trigger immediate processing of the batch queue
        if enqueued_count > 0:
            process_notification_queue.delay(queue_name)

        logger.info(
            f"Batch processing: enqueued {enqueued_count}, failed {failed_count}"
        )

        return {
            "enqueued": enqueued_count,
            "failed": failed_count,
            "total": len(notification_ids),
        }

    except Exception as e:
        logger.error(f"Failed to process batch notifications: {e}")
        raise


@celery_app.task(bind=True)
def monitor_rate_limits(self):
    """Monitor and report on rate limiting across users."""

    try:
        import asyncio

        return asyncio.run(_monitor_rate_limits_async())
    except Exception as e:
        logger.error(f"Failed to monitor rate limits: {e}")
        raise


async def _monitor_rate_limits_async():
    """Async implementation of monitor_rate_limits."""

    try:
        # Get users who have sent notifications recently
        async with get_db_session() as db:
            recent_senders_result = await db.execute(
                select(Notification.user_id)
                .where(
                    Notification.created_at >= datetime.utcnow() - timedelta(hours=1)
                )
                .distinct()
                .limit(100)  # Monitor top 100 active users
            )

            user_ids = [row[0] for row in recent_senders_result.fetchall()]

        if not user_ids:
            logger.info("No recent notification activity to monitor")
            return {"monitored_users": 0}

        rate_limit_violations = []

        for user_id in user_ids:
            try:
                status = await notification_queue_service.get_user_rate_limit_status(
                    user_id
                )

                # Check for violations
                for notification_type, limits in status["rate_limits"].items():
                    if not limits["overall_allowed"]:
                        rate_limit_violations.append(
                            {
                                "user_id": str(user_id),
                                "notification_type": notification_type,
                                "hourly_count": limits["hourly"]["current_count"],
                                "daily_count": limits["daily"]["current_count"],
                            }
                        )

            except Exception as e:
                logger.error(f"Failed to check rate limits for user {user_id}: {e}")

        if rate_limit_violations:
            logger.warning(f"Found {len(rate_limit_violations)} rate limit violations")

            # Could send alerts to administrators here
            for violation in rate_limit_violations[:10]:  # Log first 10
                logger.warning(f"Rate limit violation: {violation}")

        return {
            "monitored_users": len(user_ids),
            "violations": len(rate_limit_violations),
            "violation_details": rate_limit_violations[:10],  # Return first 10
        }

    except Exception as e:
        logger.error(f"Failed to monitor rate limits: {e}")
        raise


async def _validate_device_tokens_async():
    """Async implementation of validate_device_tokens."""

    async with get_db_session() as db:
        try:
            # Get active devices
            result = await db.execute(
                select(NotificationDevice).where(NotificationDevice.is_active == True)
            )
            devices = result.scalars().all()

            if not devices:
                logger.info("No active devices to validate")
                return {"validated": 0, "deactivated": 0}

            # Validate tokens in batches
            batch_size = 100
            deactivated_count = 0

            for i in range(0, len(devices), batch_size):
                batch = devices[i : i + batch_size]
                tokens = [device.device_token for device in batch]

                # Get invalid tokens
                invalid_tokens = await firebase_service.get_invalid_tokens(tokens)

                # Deactivate invalid devices
                for device in batch:
                    if device.device_token in invalid_tokens:
                        device.is_active = False
                        deactivated_count += 1
                        logger.info(
                            f"Deactivated invalid device token: {device.device_token[:20]}..."
                        )

            await db.commit()

            logger.info(
                f"Validated {len(devices)} devices, deactivated {deactivated_count} invalid tokens"
            )
            return {"validated": len(devices), "deactivated": deactivated_count}

        except Exception as e:
            logger.error(f"Failed to validate device tokens: {e}")
            raise


# Periodic tasks configuration
celery_app.conf.beat_schedule = {
    "process-notification-queue-default": {
        "task": "app.tasks.notifications.process_notification_queue",
        "schedule": 30.0,  # Every 30 seconds
        "args": ("default",),
    },
    "process-notification-queue-high-priority": {
        "task": "app.tasks.notifications.process_notification_queue",
        "schedule": 15.0,  # Every 15 seconds for high priority
        "args": ("high_priority",),
    },
    "process-notification-queue-scheduled": {
        "task": "app.tasks.notifications.process_notification_queue",
        "schedule": 60.0,  # Every minute for scheduled
        "args": ("scheduled",),
    },
    "send-scheduled-notifications": {
        "task": "app.tasks.notifications.send_scheduled_notifications",
        "schedule": 60.0,  # Every minute
    },
    "cleanup-old-notifications": {
        "task": "app.tasks.notifications.cleanup_old_notifications",
        "schedule": 86400.0,  # Daily
        "args": (90,),  # Keep 90 days
    },
    "update-notification-analytics": {
        "task": "app.tasks.notifications.update_notification_analytics",
        "schedule": 3600.0,  # Every hour
    },
    "validate-device-tokens": {
        "task": "app.tasks.notifications.validate_device_tokens",
        "schedule": 86400.0,  # Daily
    },
    "maintain-notification-queues": {
        "task": "app.tasks.notifications.maintain_notification_queues",
        "schedule": 300.0,  # Every 5 minutes
    },
    "monitor-rate-limits": {
        "task": "app.tasks.notifications.monitor_rate_limits",
        "schedule": 900.0,  # Every 15 minutes
    },
}
