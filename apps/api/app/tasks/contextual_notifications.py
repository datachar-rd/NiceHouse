"""Celery tasks for contextual notifications processing."""

import logging
from datetime import datetime, timedelta
from typing import Any, Dict, List
from uuid import UUID

from celery import Celery
from sqlalchemy import and_, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db_session
from ..models.property import Property
from ..models.saved_search import FavoriteProperty, SavedSearch, TourReminder
from ..models.tour import Tour
from ..services.contextual_notification_service import contextual_notification_service

logger = logging.getLogger(__name__)

# Use the same Celery app from notifications
from .notifications import celery_app


@celery_app.task(bind=True, max_retries=3)
def check_new_properties_for_alerts(self):
    """Check for new properties that match saved searches."""

    try:
        import asyncio

        return asyncio.run(_check_new_properties_for_alerts_async())
    except Exception as e:
        logger.error(f"Failed to check new properties for alerts: {e}")
        raise self.retry(countdown=300, exc=e)  # Retry in 5 minutes


async def _check_new_properties_for_alerts_async():
    """Async implementation of check_new_properties_for_alerts."""

    async with get_db_session() as db:
        try:
            result = (
                await contextual_notification_service.check_new_properties_for_searches(
                    db=db
                )
            )

            logger.info(
                f"Checked new properties for alerts: {result['alerts_created']} alerts created, "
                f"{result['properties_checked']} properties checked, "
                f"{result['searches_checked']} searches checked"
            )

            return result

        except Exception as e:
            logger.error(f"Failed to check new properties for alerts: {e}")
            raise


@celery_app.task(bind=True, max_retries=3)
def check_price_changes_for_favorites(self):
    """Check for price changes on favorite properties."""

    try:
        import asyncio

        return asyncio.run(_check_price_changes_for_favorites_async())
    except Exception as e:
        logger.error(f"Failed to check price changes for favorites: {e}")
        raise self.retry(countdown=300, exc=e)


async def _check_price_changes_for_favorites_async():
    """Async implementation of check_price_changes_for_favorites."""

    async with get_db_session() as db:
        try:
            result = (
                await contextual_notification_service.check_price_changes_for_favorites(
                    db=db
                )
            )

            logger.info(
                f"Checked price changes for favorites: {result['alerts_created']} alerts created, "
                f"{result['favorites_checked']} favorites checked"
            )

            return result

        except Exception as e:
            logger.error(f"Failed to check price changes for favorites: {e}")
            raise


@celery_app.task(bind=True, max_retries=3)
def send_pending_tour_reminders(self):
    """Send pending tour reminders."""

    try:
        import asyncio

        return asyncio.run(_send_pending_tour_reminders_async())
    except Exception as e:
        logger.error(f"Failed to send pending tour reminders: {e}")
        raise self.retry(countdown=60, exc=e)  # Retry in 1 minute


async def _send_pending_tour_reminders_async():
    """Async implementation of send_pending_tour_reminders."""

    async with get_db_session() as db:
        try:
            result = await contextual_notification_service.send_pending_tour_reminders(
                db=db
            )

            logger.info(
                f"Sent tour reminders: {result['reminders_sent']} sent, "
                f"{result['total_pending']} total pending"
            )

            return result

        except Exception as e:
            logger.error(f"Failed to send pending tour reminders: {e}")
            raise


@celery_app.task(bind=True, max_retries=3)
def create_tour_reminders_for_new_tours(self, tour_ids: List[str]):
    """Create tour reminders for newly scheduled tours."""

    try:
        import asyncio

        return asyncio.run(_create_tour_reminders_for_new_tours_async(tour_ids))
    except Exception as e:
        logger.error(f"Failed to create tour reminders: {e}")
        raise self.retry(countdown=60, exc=e)


async def _create_tour_reminders_for_new_tours_async(tour_ids: List[str]):
    """Async implementation of create_tour_reminders_for_new_tours."""

    async with get_db_session() as db:
        try:
            results = []

            for tour_id_str in tour_ids:
                try:
                    tour_id = UUID(tour_id_str)
                    result = (
                        await contextual_notification_service.create_tour_reminders(
                            tour_id=tour_id, db=db
                        )
                    )
                    results.append(result)

                except Exception as e:
                    logger.error(
                        f"Failed to create reminders for tour {tour_id_str}: {e}"
                    )
                    results.append(
                        {"success": False, "error": str(e), "tour_id": tour_id_str}
                    )

            successful_count = sum(1 for r in results if r.get("success"))

            logger.info(
                f"Created tour reminders for {successful_count}/{len(tour_ids)} tours"
            )

            return {
                "total_tours": len(tour_ids),
                "successful": successful_count,
                "results": results,
            }

        except Exception as e:
            logger.error(f"Failed to create tour reminders for new tours: {e}")
            raise


@celery_app.task(bind=True, max_retries=3)
def process_daily_search_alerts(self):
    """Process daily search alerts for users with daily frequency."""

    try:
        import asyncio

        return asyncio.run(_process_daily_search_alerts_async())
    except Exception as e:
        logger.error(f"Failed to process daily search alerts: {e}")
        raise self.retry(countdown=3600, exc=e)  # Retry in 1 hour


async def _process_daily_search_alerts_async():
    """Async implementation of process_daily_search_alerts."""

    async with get_db_session() as db:
        try:
            # Get saved searches with daily frequency that haven't been checked today
            today_start = datetime.utcnow().replace(
                hour=0, minute=0, second=0, microsecond=0
            )

            searches_result = await db.execute(
                select(SavedSearch).where(
                    and_(
                        SavedSearch.is_active == True,
                        SavedSearch.alerts_enabled == True,
                        SavedSearch.alert_frequency == "DAILY",
                        or_(
                            SavedSearch.last_checked.is_(None),
                            SavedSearch.last_checked < today_start,
                        ),
                    )
                )
            )
            searches = searches_result.scalars().all()

            if not searches:
                logger.info("No daily searches to process")
                return {"searches_processed": 0, "alerts_created": 0}

            # Get properties created in the last 24 hours
            yesterday = datetime.utcnow() - timedelta(days=1)
            properties_result = await db.execute(
                select(Property).where(
                    and_(Property.created_at >= yesterday, Property.is_active == True)
                )
            )
            properties = properties_result.scalars().all()

            if not properties:
                # Update last_checked even if no new properties
                for search in searches:
                    search.last_checked = datetime.utcnow()
                await db.commit()

                logger.info("No new properties to check for daily alerts")
                return {"searches_processed": len(searches), "alerts_created": 0}

            # Check each property against each search
            alerts_created = 0

            for search in searches:
                search_alerts = 0

                for property in properties:
                    if await contextual_notification_service._property_matches_search(
                        property, search
                    ):
                        await contextual_notification_service._create_property_alert(
                            search, property, "NEW_PROPERTY", db
                        )
                        search_alerts += 1
                        alerts_created += 1

                # Update last checked time
                search.last_checked = datetime.utcnow()

                logger.info(
                    f"Created {search_alerts} alerts for search '{search.name}'"
                )

            await db.commit()

            logger.info(
                f"Processed {len(searches)} daily searches, created {alerts_created} alerts"
            )

            return {
                "searches_processed": len(searches),
                "alerts_created": alerts_created,
                "properties_checked": len(properties),
            }

        except Exception as e:
            logger.error(f"Failed to process daily search alerts: {e}")
            raise


@celery_app.task(bind=True, max_retries=3)
def process_weekly_search_alerts(self):
    """Process weekly search alerts for users with weekly frequency."""

    try:
        import asyncio

        return asyncio.run(_process_weekly_search_alerts_async())
    except Exception as e:
        logger.error(f"Failed to process weekly search alerts: {e}")
        raise self.retry(countdown=3600, exc=e)


async def _process_weekly_search_alerts_async():
    """Async implementation of process_weekly_search_alerts."""

    async with get_db_session() as db:
        try:
            # Get saved searches with weekly frequency that haven't been checked this week
            week_start = datetime.utcnow() - timedelta(days=7)

            searches_result = await db.execute(
                select(SavedSearch).where(
                    and_(
                        SavedSearch.is_active == True,
                        SavedSearch.alerts_enabled == True,
                        SavedSearch.alert_frequency == "WEEKLY",
                        or_(
                            SavedSearch.last_checked.is_(None),
                            SavedSearch.last_checked < week_start,
                        ),
                    )
                )
            )
            searches = searches_result.scalars().all()

            if not searches:
                logger.info("No weekly searches to process")
                return {"searches_processed": 0, "alerts_created": 0}

            # Get properties created in the last week
            properties_result = await db.execute(
                select(Property).where(
                    and_(Property.created_at >= week_start, Property.is_active == True)
                )
            )
            properties = properties_result.scalars().all()

            if not properties:
                # Update last_checked even if no new properties
                for search in searches:
                    search.last_checked = datetime.utcnow()
                await db.commit()

                logger.info("No new properties to check for weekly alerts")
                return {"searches_processed": len(searches), "alerts_created": 0}

            # Check each property against each search
            alerts_created = 0

            for search in searches:
                search_alerts = 0

                for property in properties:
                    if await contextual_notification_service._property_matches_search(
                        property, search
                    ):
                        await contextual_notification_service._create_property_alert(
                            search, property, "NEW_PROPERTY", db
                        )
                        search_alerts += 1
                        alerts_created += 1

                # Update last checked time
                search.last_checked = datetime.utcnow()

                logger.info(
                    f"Created {search_alerts} alerts for weekly search '{search.name}'"
                )

            await db.commit()

            logger.info(
                f"Processed {len(searches)} weekly searches, created {alerts_created} alerts"
            )

            return {
                "searches_processed": len(searches),
                "alerts_created": alerts_created,
                "properties_checked": len(properties),
            }

        except Exception as e:
            logger.error(f"Failed to process weekly search alerts: {e}")
            raise


@celery_app.task(bind=True, max_retries=3)
def cleanup_old_alerts(self, days_to_keep: int = 90):
    """Clean up old property alerts and tour reminders."""

    try:
        import asyncio

        return asyncio.run(_cleanup_old_alerts_async(days_to_keep))
    except Exception as e:
        logger.error(f"Failed to cleanup old alerts: {e}")
        raise self.retry(countdown=3600, exc=e)


async def _cleanup_old_alerts_async(days_to_keep: int):
    """Async implementation of cleanup_old_alerts."""

    async with get_db_session() as db:
        try:
            cutoff_date = datetime.utcnow() - timedelta(days=days_to_keep)

            # Delete old property alerts
            from ..models.saved_search import PropertyAlert

            old_alerts_result = await db.execute(
                select(PropertyAlert).where(PropertyAlert.created_at < cutoff_date)
            )
            old_alerts = old_alerts_result.scalars().all()

            for alert in old_alerts:
                await db.delete(alert)

            # Delete old completed tour reminders
            old_reminders_result = await db.execute(
                select(TourReminder).where(
                    and_(
                        TourReminder.created_at < cutoff_date,
                        TourReminder.notification_sent == True,
                    )
                )
            )
            old_reminders = old_reminders_result.scalars().all()

            for reminder in old_reminders:
                await db.delete(reminder)

            await db.commit()

            logger.info(
                f"Cleaned up {len(old_alerts)} old property alerts and "
                f"{len(old_reminders)} old tour reminders older than {days_to_keep} days"
            )

            return {
                "deleted_alerts": len(old_alerts),
                "deleted_reminders": len(old_reminders),
            }

        except Exception as e:
            logger.error(f"Failed to cleanup old alerts: {e}")
            raise


# Update periodic tasks configuration
celery_app.conf.beat_schedule.update(
    {
        "check-new-properties-for-alerts": {
            "task": "app.tasks.contextual_notifications.check_new_properties_for_alerts",
            "schedule": 300.0,  # Every 5 minutes
        },
        "check-price-changes-for-favorites": {
            "task": "app.tasks.contextual_notifications.check_price_changes_for_favorites",
            "schedule": 3600.0,  # Every hour
        },
        "send-pending-tour-reminders": {
            "task": "app.tasks.contextual_notifications.send_pending_tour_reminders",
            "schedule": 60.0,  # Every minute
        },
        "process-daily-search-alerts": {
            "task": "app.tasks.contextual_notifications.process_daily_search_alerts",
            "schedule": 86400.0,  # Daily at midnight
        },
        "process-weekly-search-alerts": {
            "task": "app.tasks.contextual_notifications.process_weekly_search_alerts",
            "schedule": 604800.0,  # Weekly
        },
        "cleanup-old-contextual-alerts": {
            "task": "app.tasks.contextual_notifications.cleanup_old_alerts",
            "schedule": 86400.0,  # Daily
            "args": (90,),  # Keep 90 days
        },
    }
)
