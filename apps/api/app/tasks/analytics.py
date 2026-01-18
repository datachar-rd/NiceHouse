"""Celery tasks for analytics processing."""

import logging
from datetime import datetime, timedelta
from typing import Any, Dict, List
from uuid import UUID

from celery import Celery
from sqlalchemy import and_, desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db_session
from ..models.analytics import (
    AnalyticsEvent,
    DeviceType,
    EventType,
    MarketAnalytics,
    PropertyAnalytics,
    UserAnalytics,
)
from ..models.property import Property
from ..models.user import User
from ..services.analytics_service import analytics_service

logger = logging.getLogger(__name__)

# Use the same Celery app from notifications
from .notifications import celery_app


@celery_app.task(bind=True, max_retries=3)
def process_hourly_analytics(self):
    """Process hourly analytics aggregation."""

    try:
        import asyncio

        return asyncio.run(_process_hourly_analytics_async())
    except Exception as e:
        logger.error(f"Failed to process hourly analytics: {e}")
        raise self.retry(countdown=300, exc=e)


async def _process_hourly_analytics_async():
    """Async implementation of process_hourly_analytics."""

    async with get_db_session() as db:
        try:
            # Process analytics for the previous hour
            now = datetime.utcnow()
            target_hour = now.replace(minute=0, second=0, microsecond=0) - timedelta(
                hours=1
            )

            # Get all properties that had activity in the target hour
            properties_result = await db.execute(
                select(AnalyticsEvent.property_id)
                .where(
                    and_(
                        AnalyticsEvent.property_id.is_not(None),
                        AnalyticsEvent.timestamp >= target_hour,
                        AnalyticsEvent.timestamp < target_hour + timedelta(hours=1),
                    )
                )
                .distinct()
            )

            property_ids = [row[0] for row in properties_result.fetchall()]

            if not property_ids:
                logger.info(f"No property activity found for hour {target_hour}")
                return {"processed_properties": 0, "hour": target_hour.isoformat()}

            # Process analytics for each property
            processed_count = 0
            for property_id in property_ids:
                try:
                    await analytics_service.update_property_analytics(
                        property_id=property_id,
                        date=target_hour,
                        hour=target_hour.hour,
                        db=db,
                    )
                    processed_count += 1

                except Exception as e:
                    logger.error(
                        f"Failed to process analytics for property {property_id}: {e}"
                    )

            logger.info(
                f"Processed hourly analytics for {processed_count} properties at {target_hour}"
            )

            return {
                "processed_properties": processed_count,
                "hour": target_hour.isoformat(),
                "total_properties": len(property_ids),
            }

        except Exception as e:
            logger.error(f"Failed to process hourly analytics: {e}")
            raise


@celery_app.task(bind=True, max_retries=3)
def process_daily_analytics(self):
    """Process daily analytics aggregation."""

    try:
        import asyncio

        return asyncio.run(_process_daily_analytics_async())
    except Exception as e:
        logger.error(f"Failed to process daily analytics: {e}")
        raise self.retry(countdown=600, exc=e)


async def _process_daily_analytics_async():
    """Async implementation of process_daily_analytics."""

    async with get_db_session() as db:
        try:
            # Process analytd to generate insights for property {property_id}: {exc}")
            now = datetime.utcnow()
            target_day = now.replace(
                hour=0, minute=0, second=0, microsecond=0
            ) - timedelta(days=1)
            # Get all properties that had activity in the target day
            properties_result = await db.execute(
                select(AnalyticsEvent.property_id)
                .where(
                    and_(
                        AnalyticsEvent.property_id.is_not(None),
                        AnalyticsEvent.timestamp >= target_day,
                        AnalyticsEvent.timestamp < target_day + timedelta(days=1),
                    )
                )
                .distinct()
            )
            property_ids = [row[0] for row in properties_result.fetchall()]
            if not property_ids:
                logger.info(f"No property activity found for day {target_day}")
                return {"processed_properties": 0, "day": target_day.isoformat()}
            # Process analytics for each property
            processed_count = 0
            for property_id in property_ids:
                try:
                    await analytics_service.update_property_analytics(
                        property_id=property_id, date=target_day, db=db
                    )
                    processed_count += 1
                except Exception as e:
                    logger.error(
                        f"Failed to process analytics for property {property_id}: {e}"
                    )
            logger.info(
                f"Processed daily analytics for {processed_count} properties at {target_day}"
            )
            return {
                "processed_properties": processed_count,
                "day": target_day.isoformat(),
                "total_properties": len(property_ids),
            }
        except Exception as e:
            logger.error(f"Failed to process daily analytics: {e}")
        raise self.retry(exc=exc)


async def _generate_property_insights_async(property_id: str) -> Dict[str, Any]:
    """Async helper for generating property insights."""
    elasticsearch_service = await get_elasticsearch_service()

    try:
        # Get analytics data for the property
        date_range = {
            "start": datetime.utcnow() - timedelta(days=30),
            "end": datetime.utcnow(),
        }

        analytics_data = await elasticsearch_service.get_property_analytics(
            property_id, date_range
        )

        # Generate insights based on analytics data
        insights = {
            "property_id": property_id,
            "period": "30_days",
            "total_views": analytics_data.get("total_views", {}).get("value", 0),
            "unique_visitors": analytics_data.get("unique_users", {}).get("value", 0),
            "engagement_rate": 0,
            "top_referrers": [],
            "view_trends": [],
            "recommendations": [],
            "generated_at": datetime.utcnow().isoformat(),
        }

        # Calculate engagement rate
        total_views = insights["total_views"]
        unique_visitors = insights["unique_visitors"]
        if unique_visitors > 0:
            insights["engagement_rate"] = round((total_views / unique_visitors), 2)

        # Extract top referrers
        if "top_referrers" in analytics_data:
            insights["top_referrers"] = [
                {"source": bucket["key"], "views": bucket["doc_count"]}
                for bucket in analytics_data["top_referrers"]["buckets"][:5]
            ]

        # Extract view trends
        if "views_over_time" in analytics_data:
            insights["view_trends"] = [
                {"date": bucket["key_as_string"], "views": bucket["doc_count"]}
                for bucket in analytics_data["views_over_time"]["buckets"]
            ]

        # Generate recommendations
        recommendations = []

        if total_views < 10:
            recommendations.append(
                {
                    "type": "visibility",
                    "message": "Consider improving your property title and description to increase visibility",
                    "priority": "high",
                }
            )

        if unique_visitors > 0 and (total_views / unique_visitors) < 1.5:
            recommendations.append(
                {
                    "type": "engagement",
                    "message": "Add more high-quality photos to increase user engagement",
                    "priority": "medium",
                }
            )

        insights["recommendations"] = recommendations

        logger.info(f"Generated insights for property {property_id}")
        return insights

    except Exception as e:
        logger.error(f"Error generating property insights: {e}")
        raise


@celery_app.task(name="update_analytics_aggregations")
def update_analytics_aggregations():
    """Update analytics aggregations and cached metrics."""
    try:
        return asyncio.run(_update_analytics_aggregations_async())
    except Exception as exc:
        logger.error(f"Failed to update analytics aggregations: {exc}")
        raise


async def _update_analytics_aggregations_async() -> Dict[str, Any]:
    """Async helper for updating analytics aggregations."""
    elasticsearch_service = await get_elasticsearch_service()

    try:
        # Get market insights
        date_range = {
            "start": datetime.utcnow() - timedelta(days=7),
            "end": datetime.utcnow(),
        }

        market_insights = await elasticsearch_service.get_market_insights(date_range)

        # TODO: Store aggregated data in database or cache
        logger.info("Updated analytics aggregations")

        return {
            "success": True,
            "total_activity": market_insights.get("total_activity", {}).get("value", 0),
            "unique_users": market_insights.get("unique_users", {}).get("value", 0),
            "updated_at": datetime.utcnow().isoformat(),
        }

    except Exception as e:
        logger.error(f"Error updating analytics aggregations: {e}")
        raise


@celery_app.task(name="cleanup_old_analytics")
def cleanup_old_analytics():
    """Clean up old analytics data."""
    try:
        return asyncio.run(_cleanup_old_analytics_async())
    except Exception as exc:
        logger.error(f"Failed to cleanup old analytics: {exc}")
        raise


async def _cleanup_old_analytics_async() -> Dict[str, Any]:
    """Async helper for cleaning up old analytics data."""
    # TODO: Implement analytics data cleanup
    logger.info("Cleaning up old analytics data")

    return {"deleted_count": 0, "cleanup_date": datetime.utcnow().isoformat()}
