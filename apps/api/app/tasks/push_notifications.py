"""Celery tasks for enhanced push notification processing."""

import logging
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional
from uuid import UUID

from celery import Celery
from sqlalchemy import and_, func, or_, select, text
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from ..database import get_db_session
from ..models.notification import (
    Notification,
    NotificationAnalytics,
    NotificationCategory,
    NotificationDevice,
    NotificationPriority,
    NotificationStatus,
    NotificationType,
)
from ..models.user import User
from ..services.firebase_service import firebase_service
from ..services.push_notification_service import (
    NotificationTarget,
    PersonalizationConfig,
    PersonalizationLevel,
    SchedulingConfig,
    TargetingCriteria,
    push_notification_service,
)

logger = logging.getLogger(__name__)

# Initialize Celery app for push notifications
celery_app = Celery(
    "nicehouse_push_notifications", broker="memory://", backend="cache+memory://"
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="America/Santo_Domingo",
    enable_utc=True,
    task_routes={
        "app.tasks.push_notifications.send_personalized_campaign": {
            "queue": "push_campaigns"
        },
        "app.tasks.push_notifications.optimize_notification_timing": {
            "queue": "push_optimization"
        },
        "app.tasks.push_notifications.analyze_push_performance": {
            "queue": "push_analytics"
        },
        "app.tasks.push_notifications.segment_users_for_targeting": {
            "queue": "push_targeting"
        },
    },
)


@celery_app.task(bind=True, max_retries=3)
def send_personalized_campaign(
    self,
    title_template: str,
    body_template: str,
    targeting_config: Dict[str, Any],
    personalization_config: Dict[str, Any],
    scheduling_config: Dict[str, Any],
    category: str = "system_update",
    priority: str = "normal",
    action_url: Optional[str] = None,
    image_url: Optional[str] = None,
    metadata: Optional[Dict[str, Any]] = None,
):
    """Send a personalized push notification campaign."""

    try:
        import asyncio

        return asyncio.run(
            _send_personalized_campaign_async(
                title_template,
                body_template,
                targeting_config,
                personalization_config,
                scheduling_config,
                category,
                priority,
                action_url,
                image_url,
                metadata,
            )
        )
    except Exception as e:
        logger.error(f"Failed to send personalized campaign: {e}")
        raise self.retry(countdown=300, exc=e)  # Retry after 5 minutes


async def _send_personalized_campaign_async(
    title_template: str,
    body_template: str,
    targeting_config: Dict[str, Any],
    personalization_config: Dict[str, Any],
    scheduling_config: Dict[str, Any],
    category: str,
    priority: str,
    action_url: Optional[str],
    image_url: Optional[str],
    metadata: Optional[Dict[str, Any]],
):
    """Async implementation of send_personalized_campaign."""

    try:
        # Convert config dictionaries to objects
        target = NotificationTarget(
            criteria=TargetingCriteria(targeting_config["criteria"]),
            filters=targeting_config.get("filters", {}),
            max_recipients=targeting_config.get("max_recipients"),
            exclude_user_ids=[
                UUID(uid) for uid in targeting_config.get("exclude_user_ids", [])
            ],
        )

        personalization = PersonalizationConfig(
            level=PersonalizationLevel(personalization_config["level"]),
            use_user_name=personalization_config.get("use_user_name", True),
            use_location=personalization_config.get("use_location", True),
            use_preferences=personalization_config.get("use_preferences", True),
            use_behavior=personalization_config.get("use_behavior", False),
            custom_variables=personalization_config.get("custom_variables"),
        )

        scheduling = SchedulingConfig(
            respect_quiet_hours=scheduling_config.get("respect_quiet_hours", True),
            optimize_for_timezone=scheduling_config.get("optimize_for_timezone", True),
            optimize_for_engagement=scheduling_config.get(
                "optimize_for_engagement", True
            ),
            max_delay_hours=scheduling_config.get("max_delay_hours", 24),
            fallback_time=scheduling_config.get("fallback_time", "09:00"),
        )

        # Convert enums
        notification_category = NotificationCategory(category)
        notification_priority = NotificationPriority(priority)

        # Send campaign
        result = await push_notification_service.send_targeted_notification(
            title_template=title_template,
            body_template=body_template,
            target=target,
            personalization=personalization,
            scheduling=scheduling,
            category=notification_category,
            priority=notification_priority,
            action_url=action_url,
            image_url=image_url,
            metadata=metadata,
        )

        logger.info(f"Campaign sent successfully: {result}")
        return result

    except Exception as e:
        logger.error(f"Failed to send personalized campaign: {e}")
        raise


@celery_app.task(bind=True)
def optimize_notification_timing(self, user_id: str, notification_id: str):
    """Optimize notification timing based on user behavior patterns."""

    try:
        import asyncio

        return asyncio.run(
            _optimize_notification_timing_async(UUID(user_id), UUID(notification_id))
        )
    except Exception as e:
        logger.error(f"Failed to optimize notification timing: {e}")
        raise


async def _optimize_notification_timing_async(user_id: UUID, notification_id: UUID):
    """Async implementation of optimize_notification_timing."""

    async with get_db_session() as db:
        try:
            # Get user and notification
            user_result = await db.execute(
                select(User)
                .where(User.id == user_id)
                .options(selectinload(User.notification_preferences))
            )
            user = user_result.scalar_one_or_none()

            notification_result = await db.execute(
                select(Notification).where(Notification.id == notification_id)
            )
            notification = notification_result.scalar_one_or_none()

            if not user or not notification:
                return {"error": "User or notification not found"}

            # Analyze user's historical engagement patterns
            engagement_analysis = await _analyze_user_engagement_patterns(user, db)

            # Calculate optimal send time
            optimal_time = await _calculate_ml_optimal_time(
                user, engagement_analysis, db
            )

            # Update notification if optimal time is better than current
            if optimal_time and (
                not notification.scheduled_at
                or optimal_time != notification.scheduled_at
            ):
                notification.scheduled_at = optimal_time
                notification.extra_metadata = notification.extra_metadata or {}
                notification.extra_metadata.update(
                    {
                        "timing_optimized": True,
                        "original_scheduled_at": (
                            notification.scheduled_at.isoformat()
                            if notification.scheduled_at
                            else None
                        ),
                        "optimization_reason": engagement_analysis.get(
                            "optimization_reason", "ml_prediction"
                        ),
                    }
                )

                await db.commit()

                logger.info(
                    f"Optimized timing for notification {notification_id}: {optimal_time}"
                )

                return {
                    "success": True,
                    "original_time": (
                        notification.scheduled_at.isoformat()
                        if notification.scheduled_at
                        else None
                    ),
                    "optimized_time": optimal_time.isoformat(),
                    "engagement_score": engagement_analysis.get(
                        "predicted_engagement_score", 0
                    ),
                }

            return {"success": True, "message": "No optimization needed"}

        except Exception as e:
            logger.error(f"Failed to optimize notification timing: {e}")
            raise


async def _analyze_user_engagement_patterns(
    user: User, db: AsyncSession
) -> Dict[str, Any]:
    """Analyze user's historical engagement patterns."""

    try:
        # Get user's notification history for the last 30 days
        thirty_days_ago = datetime.utcnow() - timedelta(days=30)

        result = await db.execute(
            text(
                """
                SELECT 
                    EXTRACT(hour FROM delivered_at) as hour,
                    EXTRACT(dow FROM delivered_at) as day_of_week,
                    COUNT(*) as total_notifications,
                    COUNT(CASE WHEN read_at IS NOT NULL THEN 1 END) as opened_notifications,
                    COUNT(CASE WHEN clicked_at IS NOT NULL THEN 1 END) as clicked_notifications,
                    AVG(EXTRACT(epoch FROM (read_at - delivered_at))/60) as avg_time_to_open_minutes
                FROM notifications 
                WHERE user_id = :user_id 
                    AND notification_type = 'push'
                    AND delivered_at IS NOT NULL
                    AND delivered_at >= :thirty_days_ago
                GROUP BY 
                    EXTRACT(hour FROM delivered_at),
                    EXTRACT(dow FROM delivered_at)
                ORDER BY 
                    (COUNT(CASE WHEN clicked_at IS NOT NULL THEN 1 END)::float / COUNT(*)) DESC
            """
            ).bindparam(user_id=user.id, thirty_days_ago=thirty_days_ago)
        )

        engagement_data = result.fetchall()

        if not engagement_data:
            return {
                "has_data": False,
                "optimization_reason": "no_historical_data",
                "predicted_engagement_score": 0.5,  # Default score
            }

        # Find best performing time slots
        best_slots = []
        for row in engagement_data[:5]:  # Top 5 slots
            hour, day_of_week, total, opened, clicked, avg_time = row

            open_rate = (opened / total) if total > 0 else 0
            click_rate = (clicked / total) if total > 0 else 0
            engagement_score = (open_rate * 0.6) + (click_rate * 0.4)

            best_slots.append(
                {
                    "hour": int(hour),
                    "day_of_week": int(day_of_week),
                    "engagement_score": engagement_score,
                    "open_rate": open_rate,
                    "click_rate": click_rate,
                    "sample_size": total,
                    "avg_time_to_open": avg_time or 0,
                }
            )

        # Calculate overall patterns
        total_notifications = sum(row[2] for row in engagement_data)
        total_opened = sum(row[3] for row in engagement_data)
        total_clicked = sum(row[4] for row in engagement_data)

        overall_open_rate = (
            (total_opened / total_notifications) if total_notifications > 0 else 0
        )
        overall_click_rate = (
            (total_clicked / total_notifications) if total_notifications > 0 else 0
        )

        return {
            "has_data": True,
            "best_time_slots": best_slots,
            "overall_open_rate": overall_open_rate,
            "overall_click_rate": overall_click_rate,
            "total_notifications": total_notifications,
            "optimization_reason": "historical_analysis",
            "predicted_engagement_score": (
                best_slots[0]["engagement_score"] if best_slots else 0.5
            ),
        }

    except Exception as e:
        logger.error(f"Failed to analyze engagement patterns for user {user.id}: {e}")
        return {
            "has_data": False,
            "optimization_reason": "analysis_error",
            "predicted_engagement_score": 0.5,
        }


async def _calculate_ml_optimal_time(
    user: User, engagement_analysis: Dict[str, Any], db: AsyncSession
) -> Optional[datetime]:
    """Calculate ML-based optimal send time."""

    try:
        if not engagement_analysis.get("has_data"):
            # Use general best practices for Dominican Republic
            now = datetime.utcnow()
            # Convert to Dominican time (UTC-4)
            local_now = now - timedelta(hours=4)

            # Best general times: 9 AM, 2 PM, 7 PM
            optimal_hours = [9, 14, 19]
            current_hour = local_now.hour

            # Find next optimal hour
            for hour in optimal_hours:
                if hour > current_hour:
                    target_time = local_now.replace(
                        hour=hour, minute=0, second=0, microsecond=0
                    )
                    return target_time + timedelta(hours=4)  # Convert back to UTC

            # If no optimal hour today, use first optimal hour tomorrow
            tomorrow = local_now.date() + timedelta(days=1)
            target_time = datetime.combine(
                tomorrow, datetime.min.time().replace(hour=optimal_hours[0])
            )
            return target_time + timedelta(hours=4)  # Convert back to UTC

        # Use ML-based prediction from engagement data
        best_slots = engagement_analysis.get("best_time_slots", [])
        if not best_slots:
            return None

        # Get the best slot with sufficient sample size
        best_slot = None
        for slot in best_slots:
            if slot["sample_size"] >= 3:  # Minimum sample size
                best_slot = slot
                break

        if not best_slot:
            best_slot = best_slots[0]  # Use best slot even with small sample

        # Calculate target time
        now = datetime.utcnow()
        local_now = now - timedelta(hours=4)  # Convert to Dominican time

        target_hour = best_slot["hour"]
        target_day_of_week = best_slot["day_of_week"]

        # Find next occurrence of the optimal day and hour
        current_day_of_week = local_now.weekday()
        days_ahead = (target_day_of_week - current_day_of_week) % 7

        if days_ahead == 0:  # Same day
            if target_hour > local_now.hour:
                # Later today
                target_time = local_now.replace(
                    hour=target_hour, minute=0, second=0, microsecond=0
                )
            else:
                # Next week same day
                target_time = local_now.replace(
                    hour=target_hour, minute=0, second=0, microsecond=0
                )
                target_time += timedelta(days=7)
        else:
            # Different day this week
            target_date = local_now.date() + timedelta(days=days_ahead)
            target_time = datetime.combine(
                target_date, datetime.min.time().replace(hour=target_hour)
            )

        # Don't schedule more than 7 days in advance
        if (target_time - local_now).days > 7:
            target_time = local_now.replace(
                hour=target_hour, minute=0, second=0, microsecond=0
            )
            if target_time <= local_now:
                target_time += timedelta(days=1)

        # Convert back to UTC
        return target_time + timedelta(hours=4)

    except Exception as e:
        logger.error(f"Failed to calculate ML optimal time: {e}")
        return None


@celery_app.task(bind=True)
def analyze_push_performance(self, time_period_hours: int = 24):
    """Analyze push notification performance and generate insights."""

    try:
        import asyncio

        return asyncio.run(_analyze_push_performance_async(time_period_hours))
    except Exception as e:
        logger.error(f"Failed to analyze push performance: {e}")
        raise


async def _analyze_push_performance_async(time_period_hours: int):
    """Async implementation of analyze_push_performance."""

    async with get_db_session() as db:
        try:
            # Define time range
            end_time = datetime.utcnow()
            start_time = end_time - timedelta(hours=time_period_hours)

            # Get performance metrics
            result = await db.execute(
                text(
                    """
                    SELECT 
                        category,
                        priority,
                        COUNT(*) as total_sent,
                        COUNT(CASE WHEN status = 'delivered' THEN 1 END) as delivered,
                        COUNT(CASE WHEN read_at IS NOT NULL THEN 1 END) as opened,
                        COUNT(CASE WHEN clicked_at IS NOT NULL THEN 1 END) as clicked,
                        COUNT(CASE WHEN status = 'failed' THEN 1 END) as failed,
                        AVG(EXTRACT(epoch FROM (delivered_at - sent_at))/60) as avg_delivery_time_minutes,
                        AVG(EXTRACT(epoch FROM (read_at - delivered_at))/60) as avg_time_to_open_minutes
                    FROM notifications 
                    WHERE notification_type = 'push'
                        AND created_at >= :start_time
                        AND created_at <= :end_time
                    GROUP BY category, priority
                    ORDER BY total_sent DESC
                """
                ).bindparam(start_time=start_time, end_time=end_time)
            )

            performance_data = result.fetchall()

            # Calculate overall metrics
            overall_metrics = {
                "total_notifications": 0,
                "total_delivered": 0,
                "total_opened": 0,
                "total_clicked": 0,
                "total_failed": 0,
                "overall_delivery_rate": 0,
                "overall_open_rate": 0,
                "overall_click_rate": 0,
            }

            category_performance = []

            for row in performance_data:
                (
                    category,
                    priority,
                    total,
                    delivered,
                    opened,
                    clicked,
                    failed,
                    avg_delivery,
                    avg_open,
                ) = row

                delivery_rate = (delivered / total * 100) if total > 0 else 0
                open_rate = (opened / delivered * 100) if delivered > 0 else 0
                click_rate = (clicked / delivered * 100) if delivered > 0 else 0

                category_performance.append(
                    {
                        "category": category,
                        "priority": priority,
                        "total_sent": total,
                        "delivered": delivered,
                        "opened": opened,
                        "clicked": clicked,
                        "failed": failed,
                        "delivery_rate": round(delivery_rate, 2),
                        "open_rate": round(open_rate, 2),
                        "click_rate": round(click_rate, 2),
                        "avg_delivery_time_minutes": round(avg_delivery or 0, 2),
                        "avg_time_to_open_minutes": round(avg_open or 0, 2),
                    }
                )

                # Add to overall metrics
                overall_metrics["total_notifications"] += total
                overall_metrics["total_delivered"] += delivered
                overall_metrics["total_opened"] += opened
                overall_metrics["total_clicked"] += clicked
                overall_metrics["total_failed"] += failed

            # Calculate overall rates
            if overall_metrics["total_notifications"] > 0:
                overall_metrics["overall_delivery_rate"] = round(
                    (
                        overall_metrics["total_delivered"]
                        / overall_metrics["total_notifications"]
                    )
                    * 100,
                    2,
                )

            if overall_metrics["total_delivered"] > 0:
                overall_metrics["overall_open_rate"] = round(
                    (
                        overall_metrics["total_opened"]
                        / overall_metrics["total_delivered"]
                    )
                    * 100,
                    2,
                )
                overall_metrics["overall_click_rate"] = round(
                    (
                        overall_metrics["total_clicked"]
                        / overall_metrics["total_delivered"]
                    )
                    * 100,
                    2,
                )

            # Generate insights
            insights = await _generate_performance_insights(
                category_performance, overall_metrics
            )

            # Get device performance
            device_performance = await _analyze_device_performance(
                start_time, end_time, db
            )

            # Get timing analysis
            timing_analysis = await _analyze_timing_performance(
                start_time, end_time, db
            )

            analysis_result = {
                "analysis_period": {
                    "start_time": start_time.isoformat(),
                    "end_time": end_time.isoformat(),
                    "hours": time_period_hours,
                },
                "overall_metrics": overall_metrics,
                "category_performance": category_performance,
                "device_performance": device_performance,
                "timing_analysis": timing_analysis,
                "insights": insights,
                "generated_at": datetime.utcnow().isoformat(),
            }

            logger.info(
                f"Push performance analysis completed for {time_period_hours}h period"
            )
            return analysis_result

        except Exception as e:
            logger.error(f"Failed to analyze push performance: {e}")
            raise


async def _generate_performance_insights(
    category_performance: List[Dict[str, Any]], overall_metrics: Dict[str, Any]
) -> List[str]:
    """Generate actionable insights from performance data."""

    insights = []

    try:
        # Overall performance insights
        if overall_metrics["overall_delivery_rate"] < 90:
            insights.append(
                f"Delivery rate is below optimal at {overall_metrics['overall_delivery_rate']}%. "
                "Consider reviewing device token validation and Firebase configuration."
            )

        if overall_metrics["overall_open_rate"] < 15:
            insights.append(
                f"Open rate is low at {overall_metrics['overall_open_rate']}%. "
                "Consider improving notification titles and timing optimization."
            )

        if overall_metrics["overall_click_rate"] < 5:
            insights.append(
                f"Click rate is low at {overall_metrics['overall_click_rate']}%. "
                "Consider improving call-to-action and notification relevance."
            )

        # Category-specific insights
        if category_performance:
            best_category = max(category_performance, key=lambda x: x["open_rate"])
            worst_category = min(category_performance, key=lambda x: x["open_rate"])

            if best_category["open_rate"] > worst_category["open_rate"] * 1.5:
                insights.append(
                    f"'{best_category['category']}' notifications perform significantly better "
                    f"({best_category['open_rate']}% open rate) than '{worst_category['category']}' "
                    f"({worst_category['open_rate']}% open rate). Consider applying similar strategies."
                )

            # High failure rate categories
            high_failure_categories = [
                cat
                for cat in category_performance
                if cat["failed"] > cat["total_sent"] * 0.1  # More than 10% failure
            ]

            for cat in high_failure_categories:
                failure_rate = (cat["failed"] / cat["total_sent"]) * 100
                insights.append(
                    f"'{cat['category']}' notifications have high failure rate ({failure_rate:.1f}%). "
                    "Review targeting criteria and device token validity."
                )

        # Performance benchmarks
        if overall_metrics["overall_open_rate"] > 25:
            insights.append(
                "Excellent open rate performance! Current strategies are working well."
            )
        elif overall_metrics["overall_open_rate"] > 20:
            insights.append(
                "Good open rate performance. Consider A/B testing to optimize further."
            )

        return insights

    except Exception as e:
        logger.error(f"Failed to generate insights: {e}")
        return ["Unable to generate insights due to analysis error."]


async def _analyze_device_performance(
    start_time: datetime, end_time: datetime, db: AsyncSession
) -> Dict[str, Any]:
    """Analyze performance by device type."""

    try:
        result = await db.execute(
            text(
                """
                SELECT 
                    nd.device_type,
                    COUNT(n.id) as total_sent,
                    COUNT(CASE WHEN n.status = 'delivered' THEN 1 END) as delivered,
                    COUNT(CASE WHEN n.read_at IS NOT NULL THEN 1 END) as opened,
                    COUNT(CASE WHEN n.clicked_at IS NOT NULL THEN 1 END) as clicked
                FROM notifications n
                JOIN notification_devices nd ON n.user_id = nd.user_id
                WHERE n.notification_type = 'push'
                    AND n.created_at >= :start_time
                    AND n.created_at <= :end_time
                    AND nd.is_active = true
                GROUP BY nd.device_type
                ORDER BY total_sent DESC
            """
            ).bindparam(start_time=start_time, end_time=end_time)
        )

        device_data = result.fetchall()
        device_performance = []

        for row in device_data:
            device_type, total, delivered, opened, clicked = row

            delivery_rate = (delivered / total * 100) if total > 0 else 0
            open_rate = (opened / delivered * 100) if delivered > 0 else 0
            click_rate = (clicked / delivered * 100) if delivered > 0 else 0

            device_performance.append(
                {
                    "device_type": device_type,
                    "total_sent": total,
                    "delivered": delivered,
                    "opened": opened,
                    "clicked": clicked,
                    "delivery_rate": round(delivery_rate, 2),
                    "open_rate": round(open_rate, 2),
                    "click_rate": round(click_rate, 2),
                }
            )

        return {
            "by_device_type": device_performance,
            "best_performing_device": (
                max(device_performance, key=lambda x: x["open_rate"])["device_type"]
                if device_performance
                else None
            ),
        }

    except Exception as e:
        logger.error(f"Failed to analyze device performance: {e}")
        return {"error": str(e)}


async def _analyze_timing_performance(
    start_time: datetime, end_time: datetime, db: AsyncSession
) -> Dict[str, Any]:
    """Analyze performance by timing."""

    try:
        result = await db.execute(
            text(
                """
                SELECT 
                    EXTRACT(hour FROM delivered_at) as hour,
                    EXTRACT(dow FROM delivered_at) as day_of_week,
                    COUNT(*) as total_delivered,
                    COUNT(CASE WHEN read_at IS NOT NULL THEN 1 END) as opened,
                    COUNT(CASE WHEN clicked_at IS NOT NULL THEN 1 END) as clicked
                FROM notifications 
                WHERE notification_type = 'push'
                    AND delivered_at IS NOT NULL
                    AND delivered_at >= :start_time
                    AND delivered_at <= :end_time
                GROUP BY 
                    EXTRACT(hour FROM delivered_at),
                    EXTRACT(dow FROM delivered_at)
                HAVING COUNT(*) >= 5
                ORDER BY 
                    (COUNT(CASE WHEN clicked_at IS NOT NULL THEN 1 END)::float / COUNT(*)) DESC
            """
            ).bindparam(start_time=start_time, end_time=end_time)
        )

        timing_data = result.fetchall()
        timing_performance = []

        day_names = [
            "Monday",
            "Tuesday",
            "Wednesday",
            "Thursday",
            "Friday",
            "Saturday",
            "Sunday",
        ]

        for row in timing_data:
            hour, day_of_week, total, opened, clicked = row

            open_rate = (opened / total * 100) if total > 0 else 0
            click_rate = (clicked / total * 100) if total > 0 else 0

            timing_performance.append(
                {
                    "hour": int(hour),
                    "day_of_week": int(day_of_week),
                    "day_name": day_names[int(day_of_week)],
                    "total_delivered": total,
                    "opened": opened,
                    "clicked": clicked,
                    "open_rate": round(open_rate, 2),
                    "click_rate": round(click_rate, 2),
                    "engagement_score": round(
                        (open_rate * 0.6) + (click_rate * 0.4), 2
                    ),
                }
            )

        # Find best times
        best_hours = {}
        for perf in timing_performance:
            hour = perf["hour"]
            if (
                hour not in best_hours
                or perf["engagement_score"] > best_hours[hour]["engagement_score"]
            ):
                best_hours[hour] = perf

        best_performing_hours = sorted(
            best_hours.values(), key=lambda x: x["engagement_score"], reverse=True
        )[:5]

        return {
            "hourly_performance": timing_performance,
            "best_performing_hours": best_performing_hours,
            "optimal_send_times": [
                f"{perf['hour']:02d}:00 on {perf['day_name']}s"
                for perf in best_performing_hours[:3]
            ],
        }

    except Exception as e:
        logger.error(f"Failed to analyze timing performance: {e}")
        return {"error": str(e)}


@celery_app.task(bind=True)
def segment_users_for_targeting(self, segmentation_criteria: Dict[str, Any]):
    """Segment users for targeted push notification campaigns."""

    try:
        import asyncio

        return asyncio.run(_segment_users_for_targeting_async(segmentation_criteria))
    except Exception as e:
        logger.error(f"Failed to segment users: {e}")
        raise


async def _segment_users_for_targeting_async(segmentation_criteria: Dict[str, Any]):
    """Async implementation of segment_users_for_targeting."""

    async with get_db_session() as db:
        try:
            segments = {}

            # Define segmentation queries
            segment_queries = {
                "high_engagement": """
                    SELECT DISTINCT u.id, u.first_name, u.email, u.created_at
                    FROM users u
                    JOIN notifications n ON u.id = n.user_id
                    WHERE n.notification_type = 'push'
                        AND n.delivered_at >= NOW() - INTERVAL '30 days'
                        AND n.read_at IS NOT NULL
                    GROUP BY u.id, u.first_name, u.email, u.created_at
                    HAVING COUNT(CASE WHEN n.read_at IS NOT NULL THEN 1 END)::float / COUNT(*) > 0.3
                """,
                "property_searchers": """
                    SELECT DISTINCT u.id, u.first_name, u.email, u.created_at
                    FROM users u
                    JOIN user_analytics ua ON u.id = ua.user_id
                    WHERE ua.searches_total > 5
                        AND ua.last_activity_at >= NOW() - INTERVAL '14 days'
                """,
                "verified_users": """
                    SELECT u.id, u.first_name, u.email, u.created_at
                    FROM users u
                    WHERE u.is_verified = true
                        AND EXISTS (
                            SELECT 1 FROM notification_devices nd 
                            WHERE nd.user_id = u.id AND nd.is_active = true
                        )
                """,
                "inactive_users": """
                    SELECT u.id, u.first_name, u.email, u.created_at
                    FROM users u
                    WHERE u.last_seen_at < NOW() - INTERVAL '7 days'
                        AND u.last_seen_at > NOW() - INTERVAL '30 days'
                        AND EXISTS (
                            SELECT 1 FROM notification_devices nd 
                            WHERE nd.user_id = u.id AND nd.is_active = true
                        )
                """,
                "new_users": """
                    SELECT u.id, u.first_name, u.email, u.created_at
                    FROM users u
                    WHERE u.created_at >= NOW() - INTERVAL '7 days'
                        AND EXISTS (
                            SELECT 1 FROM notification_devices nd 
                            WHERE nd.user_id = u.id AND nd.is_active = true
                        )
                """,
            }

            # Execute segmentation queries
            for segment_name, query in segment_queries.items():
                if segmentation_criteria.get(segment_name, True):  # Include by default
                    try:
                        result = await db.execute(text(query))
                        users = result.fetchall()

                        segments[segment_name] = {
                            "count": len(users),
                            "users": [
                                {
                                    "id": str(user[0]),
                                    "first_name": user[1],
                                    "email": user[2],
                                    "created_at": (
                                        user[3].isoformat() if user[3] else None
                                    ),
                                }
                                for user in users[
                                    :100
                                ]  # Limit to first 100 for response size
                            ],
                            "description": _get_segment_description(segment_name),
                        }

                    except Exception as e:
                        logger.error(
                            f"Failed to execute query for segment {segment_name}: {e}"
                        )
                        segments[segment_name] = {"error": str(e)}

            # Calculate segment overlaps
            overlaps = await _calculate_segment_overlaps(segments, db)

            return {
                "segments": segments,
                "overlaps": overlaps,
                "total_targetable_users": sum(
                    seg.get("count", 0) for seg in segments.values() if "count" in seg
                ),
                "generated_at": datetime.utcnow().isoformat(),
            }

        except Exception as e:
            logger.error(f"Failed to segment users: {e}")
            raise


def _get_segment_description(segment_name: str) -> str:
    """Get description for a user segment."""

    descriptions = {
        "high_engagement": "Users with >30% notification open rate in the last 30 days",
        "property_searchers": "Active users with 5+ searches in the last 14 days",
        "verified_users": "Users who have completed identity verification",
        "inactive_users": "Users who haven't been active in 7-30 days",
        "new_users": "Users who registered in the last 7 days",
    }

    return descriptions.get(segment_name, f"Custom segment: {segment_name}")


async def _calculate_segment_overlaps(
    segments: Dict[str, Any], db: AsyncSession
) -> Dict[str, Any]:
    """Calculate overlaps between user segments."""

    try:
        overlaps = {}
        segment_names = [name for name, data in segments.items() if "users" in data]

        for i, segment1 in enumerate(segment_names):
            for segment2 in segment_names[i + 1 :]:
                users1 = {user["id"] for user in segments[segment1]["users"]}
                users2 = {user["id"] for user in segments[segment2]["users"]}

                overlap_count = len(users1.intersection(users2))
                overlap_percentage = (
                    (overlap_count / min(len(users1), len(users2)) * 100)
                    if users1 and users2
                    else 0
                )

                overlaps[f"{segment1}_vs_{segment2}"] = {
                    "overlap_count": overlap_count,
                    "overlap_percentage": round(overlap_percentage, 2),
                }

        return overlaps

    except Exception as e:
        logger.error(f"Failed to calculate segment overlaps: {e}")
        return {"error": str(e)}


# Periodic tasks for push notification optimization
celery_app.conf.beat_schedule = {
    "analyze-push-performance-hourly": {
        "task": "app.tasks.push_notifications.analyze_push_performance",
        "schedule": 3600.0,  # Every hour
        "args": (24,),  # Analyze last 24 hours
    },
    "optimize-notification-timing-daily": {
        "task": "app.tasks.push_notifications.segment_users_for_targeting",
        "schedule": 86400.0,  # Every day
        "args": ({"all_segments": True},),
    },
}
