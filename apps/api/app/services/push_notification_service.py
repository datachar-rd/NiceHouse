"""Enhanced push notification service with personalization, targeting, and analytics."""

import logging
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple
from uuid import UUID

from sqlalchemy import and_, func, or_, select, text
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from ..database import get_db_session
from ..models.analytics import PropertyAnalytics, UserAnalytics
from ..models.notification import (
    Notification,
    NotificationAnalytics,
    NotificationCategory,
    NotificationDevice,
    NotificationPriority,
    NotificationStatus,
    NotificationType,
)
from ..models.property import Property
from ..models.user import User
from ..services.firebase_service import firebase_service
from ..utils.exceptions import NiceHouseError
from .notification_queue_service import notification_queue_service

logger = logging.getLogger(__name__)


class TargetingCriteria(Enum):
    """Targeting criteria for push notifications."""

    ALL_USERS = "all_users"
    VERIFIED_USERS = "verified_users"
    PROPERTY_OWNERS = "property_owners"
    ACTIVE_SEARCHERS = "active_searchers"
    LOCATION_BASED = "location_based"
    BEHAVIOR_BASED = "behavior_based"
    CUSTOM_SEGMENT = "custom_segment"


class PersonalizationLevel(Enum):
    """Levels of personalization for notifications."""

    BASIC = "basic"  # Name and basic preferences
    BEHAVIORAL = "behavioral"  # Based on user behavior
    CONTEXTUAL = "contextual"  # Based on current context
    PREDICTIVE = "predictive"  # Based on ML predictions


@dataclass
class NotificationTarget:
    """Target configuration for notifications."""

    criteria: TargetingCriteria
    filters: Dict[str, Any]
    max_recipients: Optional[int] = None
    exclude_user_ids: Optional[List[UUID]] = None


@dataclass
class PersonalizationConfig:
    """Configuration for notification personalization."""

    level: PersonalizationLevel
    use_user_name: bool = True
    use_location: bool = True
    use_preferences: bool = True
    use_behavior: bool = False
    custom_variables: Optional[Dict[str, Any]] = None


@dataclass
class SchedulingConfig:
    """Configuration for notification scheduling optimization."""

    respect_quiet_hours: bool = True
    optimize_for_timezone: bool = True
    optimize_for_engagement: bool = True
    max_delay_hours: int = 24
    fallback_time: Optional[str] = "09:00"  # HH:MM format


@dataclass
class NotificationMetrics:
    """Metrics for notification performance."""

    sent_count: int = 0
    delivered_count: int = 0
    opened_count: int = 0
    clicked_count: int = 0
    failed_count: int = 0
    delivery_rate: float = 0.0
    open_rate: float = 0.0
    click_rate: float = 0.0


class PushNotificationError(NiceHouseError):
    """Push notification service errors."""

    pass


class PushNotificationService:
    """Enhanced push notification service with advanced features."""

    def __init__(self):
        self.firebase = firebase_service
        self.queue_service = notification_queue_service

    async def send_targeted_notification(
        self,
        title_template: str,
        body_template: str,
        target: NotificationTarget,
        personalization: PersonalizationConfig,
        scheduling: SchedulingConfig,
        category: NotificationCategory = NotificationCategory.SYSTEM_UPDATE,
        priority: NotificationPriority = NotificationPriority.NORMAL,
        action_url: Optional[str] = None,
        image_url: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
        db: Optional[AsyncSession] = None,
    ) -> Dict[str, Any]:
        """
        Send targeted push notification with personalization and scheduling.

        Args:
            title_template: Title template with variables
            body_template: Body template with variables
            target: Targeting configuration
            personalization: Personalization configuration
            scheduling: Scheduling configuration
            category: Notification category
            priority: Notification priority
            action_url: Optional action URL
            image_url: Optional image URL
            metadata: Additional metadata
            db: Database session

        Returns:
            Dict with campaign results
        """
        if db is None:
            async with get_db_session() as db:
                return await self._send_targeted_notification_impl(
                    title_template,
                    body_template,
                    target,
                    personalization,
                    scheduling,
                    category,
                    priority,
                    action_url,
                    image_url,
                    metadata,
                    db,
                )
        else:
            return await self._send_targeted_notification_impl(
                title_template,
                body_template,
                target,
                personalization,
                scheduling,
                category,
                priority,
                action_url,
                image_url,
                metadata,
                db,
            )

    async def _send_targeted_notification_impl(
        self,
        title_template: str,
        body_template: str,
        target: NotificationTarget,
        personalization: PersonalizationConfig,
        scheduling: SchedulingConfig,
        category: NotificationCategory,
        priority: NotificationPriority,
        action_url: Optional[str],
        image_url: Optional[str],
        metadata: Optional[Dict[str, Any]],
        db: AsyncSession,
    ) -> Dict[str, Any]:
        """Internal implementation of send_targeted_notification."""

        try:
            # Get target users
            target_users = await self._get_target_users(target, db)

            if not target_users:
                return {
                    "success": False,
                    "error": "No users match targeting criteria",
                    "targeted_users": 0,
                }

            logger.info(
                f"Targeting {len(target_users)} users for notification campaign"
            )

            # Create notifications for each user
            notifications_created = []
            personalization_failures = 0

            for user in target_users:
                try:
                    # Generate personalized content
                    personalized_content = await self._personalize_content(
                        user, title_template, body_template, personalization, db
                    )

                    # Calculate optimal send time
                    optimal_time = await self._calculate_optimal_send_time(
                        user, scheduling, db
                    )

                    # Create notification record
                    notification = Notification(
                        user_id=user.id,
                        notification_type=NotificationType.PUSH,
                        category=category,
                        priority=priority,
                        title=personalized_content["title"],
                        body=personalized_content["body"],
                        action_url=action_url,
                        image_url=image_url,
                        scheduled_at=optimal_time,
                        metadata={
                            **(metadata or {}),
                            "campaign_id": str(UUID.uuid4()),
                            "personalization_level": personalization.level.value,
                            "targeting_criteria": target.criteria.value,
                            "optimal_time_calculated": (
                                optimal_time.isoformat() if optimal_time else None
                            ),
                        },
                    )

                    db.add(notification)
                    notifications_created.append(notification)

                except Exception as e:
                    logger.error(
                        f"Failed to create notification for user {user.id}: {e}"
                    )
                    personalization_failures += 1

            # Flush to get notification IDs
            await db.flush()

            # Queue notifications for delivery
            queued_count = 0
            queue_failures = 0

            for notification in notifications_created:
                try:
                    if (
                        notification.scheduled_at
                        and notification.scheduled_at > datetime.utcnow()
                    ):
                        # Schedule for later
                        delay_seconds = int(
                            (
                                notification.scheduled_at - datetime.utcnow()
                            ).total_seconds()
                        )
                        await self.queue_service.enqueue_notification(
                            notification_id=notification.id,
                            delay_seconds=delay_seconds,
                            queue_name="scheduled_push",
                        )
                    else:
                        # Send immediately
                        await self.queue_service.enqueue_notification(
                            notification_id=notification.id, queue_name="immediate_push"
                        )

                    queued_count += 1

                except Exception as e:
                    logger.error(f"Failed to queue notification {notification.id}: {e}")
                    queue_failures += 1

            await db.commit()

            # Trigger immediate processing for immediate notifications
            if queued_count > 0:
                from ..tasks.notifications import process_notification_queue

                process_notification_queue.delay("immediate_push")

            return {
                "success": True,
                "campaign_id": (
                    notifications_created[0].extra_metadata.get("campaign_id")
                    if notifications_created
                    else None
                ),
                "targeted_users": len(target_users),
                "notifications_created": len(notifications_created),
                "notifications_queued": queued_count,
                "personalization_failures": personalization_failures,
                "queue_failures": queue_failures,
            }

        except Exception as e:
            await db.rollback()
            logger.error(f"Failed to send targeted notification: {e}")
            raise PushNotificationError(f"Failed to send targeted notification: {e}")

    async def _get_target_users(
        self, target: NotificationTarget, db: AsyncSession
    ) -> List[User]:
        """Get users matching targeting criteria."""

        try:
            # Base query for users with active push notification devices
            query = (
                select(User)
                .join(NotificationDevice, User.id == NotificationDevice.user_id)
                .where(
                    and_(
                        NotificationDevice.is_active == True,
                        NotificationDevice.device_type.in_(["ios", "android"]),
                    )
                )
                .options(selectinload(User.notification_preferences))
                .distinct()
            )

            # Apply targeting criteria
            if target.criteria == TargetingCriteria.VERIFIED_USERS:
                query = query.where(User.is_verified == True)

            elif target.criteria == TargetingCriteria.PROPERTY_OWNERS:
                query = query.join(Property, User.id == Property.owner_id).distinct()

            elif target.criteria == TargetingCriteria.ACTIVE_SEARCHERS:
                # Users who have searched in the last 7 days
                week_ago = datetime.utcnow() - timedelta(days=7)
                query = query.where(User.last_seen_at >= week_ago)

            elif target.criteria == TargetingCriteria.LOCATION_BASED:
                if "latitude" in target.filters and "longitude" in target.filters:
                    lat = target.filters["latitude"]
                    lng = target.filters["longitude"]
                    radius_km = target.filters.get("radius_km", 10)

                    # Use PostGIS for location filtering
                    query = query.where(
                        text(
                            "ST_DWithin("
                            "ST_GeogFromText('POINT(' || users.longitude || ' ' || users.latitude || ')'), "
                            "ST_GeogFromText(:point), :radius)"
                        ).bindparam(
                            point=f"POINT({lng} {lat})",
                            radius=radius_km * 1000,  # Convert to meters
                        )
                    )

            elif target.criteria == TargetingCriteria.BEHAVIOR_BASED:
                # Apply behavioral filters
                if "min_property_views" in target.filters:
                    min_views = target.filters["min_property_views"]
                    query = query.join(
                        UserAnalytics, User.id == UserAnalytics.user_id
                    ).where(UserAnalytics.property_views_total >= min_views)

            # Apply additional filters
            if target.filters:
                if "created_after" in target.filters:
                    query = query.where(
                        User.created_at >= target.filters["created_after"]
                    )

                if "user_type" in target.filters:
                    query = query.where(User.user_type == target.filters["user_type"])

                if "verification_level" in target.filters:
                    query = query.where(
                        User.verification_level == target.filters["verification_level"]
                    )

            # Exclude specific users
            if target.exclude_user_ids:
                query = query.where(~User.id.in_(target.exclude_user_ids))

            # Apply limit
            if target.max_recipients:
                query = query.limit(target.max_recipients)

            result = await db.execute(query)
            return result.scalars().all()

        except Exception as e:
            logger.error(f"Failed to get target users: {e}")
            raise PushNotificationError(f"Failed to get target users: {e}")

    async def _personalize_content(
        self,
        user: User,
        title_template: str,
        body_template: str,
        config: PersonalizationConfig,
        db: AsyncSession,
    ) -> Dict[str, str]:
        """Personalize notification content for a user."""

        try:
            # Start with basic variables
            variables = {
                "user_name": (
                    user.first_name
                    if config.use_user_name and user.first_name
                    else "Usuario"
                ),
                "full_name": (
                    f"{user.first_name} {user.last_name}".strip()
                    if user.first_name
                    else "Usuario"
                ),
            }

            # Add custom variables
            if config.custom_variables:
                variables.update(config.custom_variables)

            # Add location-based variables
            if config.use_location and user.city:
                variables.update(
                    {
                        "user_city": user.city,
                        "user_province": user.province or "República Dominicana",
                    }
                )

            # Add behavioral variables for advanced personalization
            if config.level in [
                PersonalizationLevel.BEHAVIORAL,
                PersonalizationLevel.PREDICTIVE,
            ]:
                behavioral_vars = await self._get_behavioral_variables(user, db)
                variables.update(behavioral_vars)

            # Add contextual variables
            if config.level in [
                PersonalizationLevel.CONTEXTUAL,
                PersonalizationLevel.PREDICTIVE,
            ]:
                contextual_vars = await self._get_contextual_variables(user, db)
                variables.update(contextual_vars)

            # Render templates
            from jinja2 import Template

            title_tmpl = Template(title_template)
            body_tmpl = Template(body_template)

            return {
                "title": title_tmpl.render(**variables),
                "body": body_tmpl.render(**variables),
            }

        except Exception as e:
            logger.error(f"Failed to personalize content for user {user.id}: {e}")
            # Fallback to basic personalization
            return {
                "title": title_template.replace(
                    "{{user_name}}", user.first_name or "Usuario"
                ),
                "body": body_template.replace(
                    "{{user_name}}", user.first_name or "Usuario"
                ),
            }

    async def _get_behavioral_variables(
        self, user: User, db: AsyncSession
    ) -> Dict[str, Any]:
        """Get behavioral variables for personalization."""

        try:
            # Get user analytics
            analytics_result = await db.execute(
                select(UserAnalytics).where(UserAnalytics.user_id == user.id)
            )
            analytics = analytics_result.scalar_one_or_none()

            if not analytics:
                return {}

            # Get user's most viewed property type
            most_viewed_type = "apartamento"  # Default
            if analytics.search_filters:
                filters = analytics.search_filters
                if "property_type" in filters:
                    most_viewed_type = filters["property_type"]

            # Get user's price range
            avg_price_range = "moderado"
            if analytics.avg_price_interest:
                if analytics.avg_price_interest < 50000:
                    avg_price_range = "económico"
                elif analytics.avg_price_interest > 200000:
                    avg_price_range = "premium"

            return {
                "favorite_property_type": most_viewed_type,
                "price_preference": avg_price_range,
                "total_searches": analytics.searches_total or 0,
                "total_views": analytics.property_views_total or 0,
                "is_active_user": analytics.last_activity_at
                and (datetime.utcnow() - analytics.last_activity_at).days < 7,
            }

        except Exception as e:
            logger.error(f"Failed to get behavioral variables for user {user.id}: {e}")
            return {}

    async def _get_contextual_variables(
        self, user: User, db: AsyncSession
    ) -> Dict[str, Any]:
        """Get contextual variables for personalization."""

        try:
            variables = {}

            # Time-based context
            now = datetime.utcnow()
            hour = now.hour

            if 5 <= hour < 12:
                variables["time_greeting"] = "Buenos días"
            elif 12 <= hour < 18:
                variables["time_greeting"] = "Buenas tardes"
            else:
                variables["time_greeting"] = "Buenas noches"

            # Day of week context
            weekday = now.weekday()
            if weekday < 5:  # Monday to Friday
                variables["day_context"] = "durante la semana"
            else:
                variables["day_context"] = "en el fin de semana"

            # Recent activity context
            if user.last_seen_at:
                days_since_last_seen = (now - user.last_seen_at).days
                if days_since_last_seen == 0:
                    variables["activity_context"] = "hoy"
                elif days_since_last_seen == 1:
                    variables["activity_context"] = "ayer"
                elif days_since_last_seen < 7:
                    variables["activity_context"] = "esta semana"
                else:
                    variables["activity_context"] = "hace tiempo"

            return variables

        except Exception as e:
            logger.error(f"Failed to get contextual variables for user {user.id}: {e}")
            return {}

    async def _calculate_optimal_send_time(
        self, user: User, config: SchedulingConfig, db: AsyncSession
    ) -> Optional[datetime]:
        """Calculate optimal send time for a user."""

        try:
            now = datetime.utcnow()

            # If not optimizing, send immediately
            if not config.optimize_for_engagement and not config.respect_quiet_hours:
                return None

            # Get user preferences
            prefs = user.notification_preferences
            optimal_time = now

            # Respect quiet hours
            if config.respect_quiet_hours and prefs:
                if prefs.quiet_hours_start and prefs.quiet_hours_end:
                    quiet_start = datetime.strptime(
                        prefs.quiet_hours_start, "%H:%M"
                    ).time()
                    quiet_end = datetime.strptime(prefs.quiet_hours_end, "%H:%M").time()
                    current_time = now.time()

                    # Check if we're in quiet hours
                    in_quiet_hours = False
                    if quiet_start <= quiet_end:
                        # Same day quiet hours
                        in_quiet_hours = quiet_start <= current_time <= quiet_end
                    else:
                        # Overnight quiet hours
                        in_quiet_hours = (
                            current_time >= quiet_start or current_time <= quiet_end
                        )

                    if in_quiet_hours:
                        # Schedule for after quiet hours
                        if quiet_start <= quiet_end:
                            # Schedule for after quiet_end today
                            optimal_time = datetime.combine(now.date(), quiet_end)
                            if optimal_time <= now:
                                optimal_time += timedelta(days=1)
                        else:
                            # Schedule for after quiet_end (next day)
                            tomorrow = now.date() + timedelta(days=1)
                            optimal_time = datetime.combine(tomorrow, quiet_end)

            # Optimize for engagement based on user's historical activity
            if config.optimize_for_engagement:
                optimal_hour = await self._get_user_optimal_hour(user, db)
                if optimal_hour is not None:
                    # Adjust to optimal hour if within reasonable range
                    target_time = optimal_time.replace(
                        hour=optimal_hour, minute=0, second=0
                    )

                    # Don't delay more than max_delay_hours
                    if (
                        target_time - now
                    ).total_seconds() <= config.max_delay_hours * 3600:
                        optimal_time = target_time

            # Fallback time if optimization pushes too far
            if (optimal_time - now).total_seconds() > config.max_delay_hours * 3600:
                if config.fallback_time:
                    fallback_hour, fallback_minute = map(
                        int, config.fallback_time.split(":")
                    )
                    tomorrow = now.date() + timedelta(days=1)
                    optimal_time = datetime.combine(
                        tomorrow,
                        datetime.min.time().replace(
                            hour=fallback_hour, minute=fallback_minute
                        ),
                    )
                else:
                    optimal_time = None  # Send immediately

            # Don't schedule in the past
            if optimal_time and optimal_time <= now:
                optimal_time = None

            return optimal_time

        except Exception as e:
            logger.error(
                f"Failed to calculate optimal send time for user {user.id}: {e}"
            )
            return None

    async def _get_user_optimal_hour(
        self, user: User, db: AsyncSession
    ) -> Optional[int]:
        """Get user's optimal hour for notifications based on historical engagement."""

        try:
            # Get user's notification engagement by hour
            result = await db.execute(
                text(
                    """
                    SELECT 
                        EXTRACT(hour FROM delivered_at) as hour,
                        COUNT(*) as total,
                        COUNT(CASE WHEN read_at IS NOT NULL THEN 1 END) as opened,
                        COUNT(CASE WHEN clicked_at IS NOT NULL THEN 1 END) as clicked
                    FROM notifications 
                    WHERE user_id = :user_id 
                        AND notification_type = 'push'
                        AND delivered_at IS NOT NULL
                        AND delivered_at >= NOW() - INTERVAL '30 days'
                    GROUP BY EXTRACT(hour FROM delivered_at)
                    HAVING COUNT(*) >= 3
                    ORDER BY 
                        (COUNT(CASE WHEN clicked_at IS NOT NULL THEN 1 END)::float / COUNT(*)) DESC,
                        (COUNT(CASE WHEN read_at IS NOT NULL THEN 1 END)::float / COUNT(*)) DESC
                    LIMIT 1
                """
                ).bindparam(user_id=user.id)
            )

            row = result.fetchone()
            if row:
                return int(row[0])

            # Fallback to general optimal hours (9 AM - 11 AM, 2 PM - 4 PM, 7 PM - 9 PM)
            current_hour = datetime.utcnow().hour
            optimal_hours = [9, 10, 11, 14, 15, 16, 19, 20, 21]

            # Find next optimal hour
            for hour in optimal_hours:
                if hour > current_hour:
                    return hour

            # If no optimal hour today, return first optimal hour tomorrow
            return optimal_hours[0]

        except Exception as e:
            logger.error(f"Failed to get optimal hour for user {user.id}: {e}")
            return None

    async def get_campaign_analytics(
        self, campaign_id: str, db: Optional[AsyncSession] = None
    ) -> Dict[str, Any]:
        """Get analytics for a notification campaign."""

        if db is None:
            async with get_db_session() as db:
                return await self._get_campaign_analytics_impl(campaign_id, db)
        else:
            return await self._get_campaign_analytics_impl(campaign_id, db)

    async def _get_campaign_analytics_impl(
        self, campaign_id: str, db: AsyncSession
    ) -> Dict[str, Any]:
        """Internal implementation of get_campaign_analytics."""

        try:
            # Get campaign notifications
            result = await db.execute(
                select(Notification).where(
                    Notification.extra_metadata["campaign_id"].astext == campaign_id
                )
            )
            notifications = result.scalars().all()

            if not notifications:
                return {"error": "Campaign not found"}

            # Calculate metrics
            metrics = NotificationMetrics()

            for notification in notifications:
                if notification.status == NotificationStatus.SENT:
                    metrics.sent_count += 1
                elif notification.status == NotificationStatus.DELIVERED:
                    metrics.delivered_count += 1
                elif notification.status == NotificationStatus.FAILED:
                    metrics.failed_count += 1

                if notification.read_at:
                    metrics.opened_count += 1

                if notification.clicked_at:
                    metrics.clicked_count += 1

            # Calculate rates
            total_sent = metrics.sent_count + metrics.delivered_count
            if total_sent > 0:
                metrics.delivery_rate = (metrics.delivered_count / total_sent) * 100

            if metrics.delivered_count > 0:
                metrics.open_rate = (
                    metrics.opened_count / metrics.delivered_count
                ) * 100
                metrics.click_rate = (
                    metrics.clicked_count / metrics.delivered_count
                ) * 100

            # Get campaign metadata
            first_notification = notifications[0]
            campaign_metadata = first_notification.extra_metadata or {}

            return {
                "campaign_id": campaign_id,
                "created_at": first_notification.created_at.isoformat(),
                "total_notifications": len(notifications),
                "targeting_criteria": campaign_metadata.get("targeting_criteria"),
                "personalization_level": campaign_metadata.get("personalization_level"),
                "metrics": {
                    "sent": metrics.sent_count,
                    "delivered": metrics.delivered_count,
                    "opened": metrics.opened_count,
                    "clicked": metrics.clicked_count,
                    "failed": metrics.failed_count,
                    "delivery_rate": round(metrics.delivery_rate, 2),
                    "open_rate": round(metrics.open_rate, 2),
                    "click_rate": round(metrics.click_rate, 2),
                },
                "status_breakdown": {
                    "pending": len(
                        [
                            n
                            for n in notifications
                            if n.status == NotificationStatus.PENDING
                        ]
                    ),
                    "sent": metrics.sent_count,
                    "delivered": metrics.delivered_count,
                    "failed": metrics.failed_count,
                },
            }

        except Exception as e:
            logger.error(f"Failed to get campaign analytics: {e}")
            return {"error": str(e)}

    async def track_notification_interaction(
        self,
        notification_id: UUID,
        interaction_type: str,  # "opened", "clicked", "dismissed"
        metadata: Optional[Dict[str, Any]] = None,
        db: Optional[AsyncSession] = None,
    ) -> Dict[str, Any]:
        """Track user interaction with a notification."""

        if db is None:
            async with get_db_session() as db:
                return await self._track_notification_interaction_impl(
                    notification_id, interaction_type, metadata, db
                )
        else:
            return await self._track_notification_interaction_impl(
                notification_id, interaction_type, metadata, db
            )

    async def _track_notification_interaction_impl(
        self,
        notification_id: UUID,
        interaction_type: str,
        metadata: Optional[Dict[str, Any]],
        db: AsyncSession,
    ) -> Dict[str, Any]:
        """Internal implementation of track_notification_interaction."""

        try:
            # Get notification
            result = await db.execute(
                select(Notification).where(Notification.id == notification_id)
            )
            notification = result.scalar_one_or_none()

            if not notification:
                return {"success": False, "error": "Notification not found"}

            now = datetime.utcnow()

            # Update notification based on interaction type
            if interaction_type == "opened" and not notification.read_at:
                notification.read_at = now
            elif interaction_type == "clicked" and not notification.clicked_at:
                notification.clicked_at = now
                # Also mark as read if not already
                if not notification.read_at:
                    notification.read_at = now

            # Update metadata if provided
            if metadata:
                current_metadata = notification.extra_metadata or {}
                current_metadata.update(
                    {
                        f"{interaction_type}_metadata": metadata,
                        f"{interaction_type}_at": now.isoformat(),
                    }
                )
                notification.extra_metadata = current_metadata

            await db.commit()

            logger.info(
                f"Tracked {interaction_type} interaction for notification {notification_id}"
            )

            return {"success": True, "interaction_type": interaction_type}

        except Exception as e:
            await db.rollback()
            logger.error(f"Failed to track notification interaction: {e}")
            return {"success": False, "error": str(e)}


# Global push notification service instance
push_notification_service = PushNotificationService()
