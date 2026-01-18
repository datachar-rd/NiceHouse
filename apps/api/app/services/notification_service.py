"""Main notification service that coordinates all notification channels."""

import logging
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional
from uuid import UUID

from jinja2 import Template
from sqlalchemy import and_, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from ..database import get_db_session
from ..models.notification import (
    Notification,
    NotificationCategory,
    NotificationDevice,
    NotificationPreference,
    NotificationPriority,
    NotificationQueue,
    NotificationStatus,
    NotificationTemplate,
    NotificationType,
)
from ..models.user import User
from ..utils.exceptions import NiceHouseError
from .firebase_service import firebase_service
from .whatsapp_service import whatsapp_service

logger = logging.getLogger(__name__)


class NotificationError(NiceHouseError):
    """Notification service errors."""

    pass


class NotificationService:
    """Main service for managing notifications across all channels."""

    def __init__(self):
        self.firebase = firebase_service
        self.whatsapp = whatsapp_service

    async def send_notification(
        self,
        user_id: UUID,
        template_name: str,
        variables: Optional[Dict[str, Any]] = None,
        notification_types: Optional[List[NotificationType]] = None,
        priority: NotificationPriority = NotificationPriority.NORMAL,
        scheduled_at: Optional[datetime] = None,
        metadata: Optional[Dict[str, Any]] = None,
        db: Optional[AsyncSession] = None,
    ) -> Dict[str, Any]:
        """
        Send notification to a user using specified template.

        Args:
            user_id: Target user ID
            template_name: Name of the notification template
            variables: Variables to substitute in template
            notification_types: List of notification types to send (if None, uses user preferences)
            priority: Notification priority
            scheduled_at: When to send the notification (if None, sends immediately)
            metadata: Additional metadata for the notification
            db: Database session

        Returns:
            Dict with notification results
        """
        if db is None:
            async with get_db_session() as db:
                return await self._send_notification_impl(
                    user_id,
                    template_name,
                    variables,
                    notification_types,
                    priority,
                    scheduled_at,
                    metadata,
                    db,
                )
        else:
            return await self._send_notification_impl(
                user_id,
                template_name,
                variables,
                notification_types,
                priority,
                scheduled_at,
                metadata,
                db,
            )

    async def _send_notification_impl(
        self,
        user_id: UUID,
        template_name: str,
        variables: Optional[Dict[str, Any]],
        notification_types: Optional[List[NotificationType]],
        priority: NotificationPriority,
        scheduled_at: Optional[datetime],
        metadata: Optional[Dict[str, Any]],
        db: AsyncSession,
    ) -> Dict[str, Any]:
        """Internal implementation of send_notification."""

        try:
            # Get user and preferences
            user_result = await db.execute(
                select(User)
                .where(User.id == user_id)
                .options(selectinload(User.notification_preferences))
            )
            user = user_result.scalar_one_or_none()

            if not user:
                raise NotificationError(f"User {user_id} not found")

            # Get notification template
            template_result = await db.execute(
                select(NotificationTemplate).where(
                    and_(
                        NotificationTemplate.name == template_name,
                        NotificationTemplate.is_active == True,
                    )
                )
            )
            template = template_result.scalar_one_or_none()

            if not template:
                raise NotificationError(
                    f"Template '{template_name}' not found or inactive"
                )

            # Determine notification types to send
            if notification_types is None:
                notification_types = await self._get_user_preferred_types(
                    user, template.category, db
                )

            # Check if user can receive notifications
            if not await self._can_send_notification(
                user, template.category, priority, db
            ):
                logger.info(f"Notification blocked by user preferences: {user_id}")
                return {"success": False, "reason": "blocked_by_preferences"}

            # Render template content
            variables = variables or {}
            rendered_content = await self._render_template(template, variables)

            results = {}

            # Send notifications for each type
            for notification_type in notification_types:
                try:
                    # Create notification record
                    notification = Notification(
                        user_id=user_id,
                        template_id=template.id,
                        notification_type=notification_type,
                        category=template.category,
                        priority=priority,
                        title=rendered_content["title"],
                        body=rendered_content["body"],
                        action_url=rendered_content.get("action_url"),
                        scheduled_at=scheduled_at,
                        metadata=metadata,
                    )

                    db.add(notification)
                    await db.flush()  # Get the ID

                    # Send immediately or queue for later
                    if scheduled_at is None or scheduled_at <= datetime.utcnow():
                        result = await self._send_immediate_notification(
                            notification, user, rendered_content, db
                        )
                    else:
                        result = await self._queue_notification(notification, db)

                    results[notification_type.value] = result

                except Exception as e:
                    logger.error(
                        f"Failed to send {notification_type.value} notification: {e}"
                    )
                    results[notification_type.value] = {
                        "success": False,
                        "error": str(e),
                    }

            await db.commit()

            return {
                "success": True,
                "notification_id": str(notification.id),
                "results": results,
            }

        except Exception as e:
            await db.rollback()
            logger.error(f"Failed to send notification: {e}")
            raise NotificationError(f"Failed to send notification: {e}")

    async def _get_user_preferred_types(
        self, user: User, category: NotificationCategory, db: AsyncSession
    ) -> List[NotificationType]:
        """Get user's preferred notification types for a category."""

        # Get user preferences
        prefs = user.notification_preferences
        if not prefs:
            # Create default preferences
            prefs = NotificationPreference(user_id=user.id)
            db.add(prefs)
            await db.flush()

        # Check category preference
        category_enabled = getattr(prefs, category.value.lower(), True)
        if not category_enabled:
            return []

        # Get enabled notification types
        enabled_types = []

        if prefs.push_enabled:
            enabled_types.append(NotificationType.PUSH)
        if prefs.email_enabled:
            enabled_types.append(NotificationType.EMAIL)
        if prefs.sms_enabled:
            enabled_types.append(NotificationType.SMS)
        if prefs.whatsapp_enabled and user.whatsapp_number:
            enabled_types.append(NotificationType.WHATSAPP)
        if prefs.in_app_enabled:
            enabled_types.append(NotificationType.IN_APP)

        return enabled_types

    async def _can_send_notification(
        self,
        user: User,
        category: NotificationCategory,
        priority: NotificationPriority,
        db: AsyncSession,
    ) -> bool:
        """Check if notification can be sent based on user preferences and limits."""

        prefs = user.notification_preferences
        if not prefs:
            return True

        # Check quiet hours
        if await self._is_quiet_hours(prefs):
            # Only allow urgent notifications during quiet hours
            if priority != NotificationPriority.URGENT:
                return False

        # Check daily/hourly limits
        if not await self._check_rate_limits(user.id, prefs, db):
            return False

        return True

    async def _is_quiet_hours(self, prefs: NotificationPreference) -> bool:
        """Check if current time is within user's quiet hours."""

        if not prefs.quiet_hours_start or not prefs.quiet_hours_end:
            return False

        # Get current time in user's timezone
        # For now, using UTC - in production, would use user's timezone
        current_time = datetime.utcnow().time()

        start_time = datetime.strptime(prefs.quiet_hours_start, "%H:%M").time()
        end_time = datetime.strptime(prefs.quiet_hours_end, "%H:%M").time()

        if start_time <= end_time:
            # Same day quiet hours
            return start_time <= current_time <= end_time
        else:
            # Overnight quiet hours
            return current_time >= start_time or current_time <= end_time

    async def _check_rate_limits(
        self, user_id: UUID, prefs: NotificationPreference, db: AsyncSession
    ) -> bool:
        """Check if user has exceeded notification rate limits."""

        now = datetime.utcnow()

        # Check hourly limit
        hour_ago = now - timedelta(hours=1)
        hourly_count_result = await db.execute(
            select(Notification).where(
                and_(
                    Notification.user_id == user_id,
                    Notification.created_at >= hour_ago,
                    Notification.status != NotificationStatus.CANCELLED,
                )
            )
        )
        hourly_count = len(hourly_count_result.scalars().all())

        if hourly_count >= prefs.max_hourly_notifications:
            logger.warning(f"Hourly notification limit exceeded for user {user_id}")
            return False

        # Check daily limit
        day_ago = now - timedelta(days=1)
        daily_count_result = await db.execute(
            select(Notification).where(
                and_(
                    Notification.user_id == user_id,
                    Notification.created_at >= day_ago,
                    Notification.status != NotificationStatus.CANCELLED,
                )
            )
        )
        daily_count = len(daily_count_result.scalars().all())

        if daily_count >= prefs.max_daily_notifications:
            logger.warning(f"Daily notification limit exceeded for user {user_id}")
            return False

        return True

    async def _render_template(
        self, template: NotificationTemplate, variables: Dict[str, Any]
    ) -> Dict[str, str]:
        """Render notification template with variables."""

        try:
            title_template = Template(template.title_template)
            body_template = Template(template.body_template)

            rendered = {
                "title": title_template.render(**variables),
                "body": body_template.render(**variables),
            }

            if template.action_url_template:
                action_template = Template(template.action_url_template)
                rendered["action_url"] = action_template.render(**variables)

            return rendered

        except Exception as e:
            logger.error(f"Failed to render template {template.name}: {e}")
            raise NotificationError(f"Failed to render template: {e}")

    async def _send_immediate_notification(
        self,
        notification: Notification,
        user: User,
        content: Dict[str, str],
        db: AsyncSession,
    ) -> Dict[str, Any]:
        """Send notification immediately."""

        try:
            if notification.notification_type == NotificationType.PUSH:
                return await self._send_push_notification(
                    notification, user, content, db
                )
            elif notification.notification_type == NotificationType.WHATSAPP:
                return await self._send_whatsapp_notification(
                    notification, user, content, db
                )
            elif notification.notification_type == NotificationType.EMAIL:
                return await self._send_email_notification(
                    notification, user, content, db
                )
            elif notification.notification_type == NotificationType.SMS:
                return await self._send_sms_notification(
                    notification, user, content, db
                )
            elif notification.notification_type == NotificationType.IN_APP:
                return await self._send_in_app_notification(
                    notification, user, content, db
                )
            else:
                raise NotificationError(
                    f"Unsupported notification type: {notification.notification_type}"
                )

        except Exception as e:
            # Update notification status
            notification.status = NotificationStatus.FAILED
            notification.failed_at = datetime.utcnow()
            await db.commit()

            logger.error(
                f"Failed to send {notification.notification_type.value} notification: {e}"
            )
            return {"success": False, "error": str(e)}

    async def _send_push_notification(
        self,
        notification: Notification,
        user: User,
        content: Dict[str, str],
        db: AsyncSession,
    ) -> Dict[str, Any]:
        """Send push notification via Firebase."""

        # Get user's active devices
        devices_result = await db.execute(
            select(NotificationDevice).where(
                and_(
                    NotificationDevice.user_id == user.id,
                    NotificationDevice.is_active == True,
                )
            )
        )
        devices = devices_result.scalars().all()

        if not devices:
            notification.status = NotificationStatus.FAILED
            await db.commit()
            return {"success": False, "error": "No active devices found"}

        # Send to all devices
        device_tokens = [device.device_token for device in devices]

        priority_map = {
            NotificationPriority.LOW: "normal",
            NotificationPriority.NORMAL: "normal",
            NotificationPriority.HIGH: "high",
            NotificationPriority.URGENT: "high",
        }

        result = await self.firebase.send_notification(
            device_tokens=device_tokens,
            title=content["title"],
            body=content["body"],
            data={
                "notification_id": str(notification.id),
                "category": notification.category.value,
                "user_id": str(user.id),
            },
            action_url=content.get("action_url"),
            priority=priority_map[notification.priority],
        )

        # Update notification status
        if result["success_count"] > 0:
            notification.status = NotificationStatus.SENT
            notification.sent_at = datetime.utcnow()
            notification.external_response = result
        else:
            notification.status = NotificationStatus.FAILED
            notification.failed_at = datetime.utcnow()

        await db.commit()

        return {
            "success": result["success_count"] > 0,
            "sent_to_devices": result["success_count"],
            "failed_devices": result["failure_count"],
        }

    async def _send_whatsapp_notification(
        self,
        notification: Notification,
        user: User,
        content: Dict[str, str],
        db: AsyncSession,
    ) -> Dict[str, Any]:
        """Send WhatsApp notification using Dominican templates."""

        if not user.whatsapp_number or not user.whatsapp_opt_in:
            notification.status = NotificationStatus.FAILED
            await db.commit()
            return {
                "success": False,
                "error": "User not opted in to WhatsApp notifications",
            }

        # Map notification categories to Dominican templates
        template_mapping = {
            NotificationCategory.PROPERTY_ALERT: "property_alert",
            NotificationCategory.TOUR_REMINDER: "tour_reminder",
            NotificationCategory.PRICE_CHANGE: "price_change",
            NotificationCategory.VERIFICATION_UPDATE: "verification_approved",
            NotificationCategory.CHAT_MESSAGE: "chat_message",
        }

        template_key = template_mapping.get(notification.category)

        if template_key:
            # Use Dominican template
            parameters = self._extract_template_parameters(notification, content)
            result = await self.whatsapp.send_dominican_template(
                to=user.whatsapp_number,
                template_key=template_key,
                parameters=parameters,
                notification_id=str(notification.id),
            )
        else:
            # Fallback to text message for unmapped categories
            result = await self.whatsapp.send_text_message(
                to=user.whatsapp_number, text=f"{content['title']}\n\n{content['body']}"
            )

        # Update notification status
        if result["success"]:
            notification.status = NotificationStatus.SENT
            notification.sent_at = datetime.utcnow()
            notification.external_id = result.get("message_id")
            notification.external_response = result
        else:
            notification.status = NotificationStatus.FAILED
            notification.failed_at = datetime.utcnow()
            notification.external_response = result

        await db.commit()

        return result

    def _extract_template_parameters(
        self, notification: Notification, content: Dict[str, str]
    ) -> List[str]:
        """Extract parameters for WhatsApp templates from notification data."""

        # Get metadata from notification
        extra_metadata = notification.extra_metadata or {}

        # Default parameters that work for most templates
        parameters = []

        if notification.category == NotificationCategory.PROPERTY_ALERT:
            # Parameters: user_name, location, price, bedrooms, bathrooms, property_url
            parameters = [
                extra_metadata.get("user_name", "Usuario"),
                extra_metadata.get("property_location", "Ubicación no disponible"),
                extra_metadata.get("property_price", "Precio no disponible"),
                str(extra_metadata.get("property_bedrooms", "N/A")),
                str(extra_metadata.get("property_bathrooms", "N/A")),
                extra_metadata.get("property_url", "https://nicehouse.do"),
            ]
        elif notification.category == NotificationCategory.TOUR_REMINDER:
            # Parameters: user_name, property_title, address, datetime, agent_name
            parameters = [
                extra_metadata.get("user_name", "Usuario"),
                extra_metadata.get("property_title", "Propiedad"),
                extra_metadata.get("property_address", "Dirección no disponible"),
                extra_metadata.get("tour_datetime", "Fecha no disponible"),
                extra_metadata.get("agent_name", "Agente"),
            ]
        elif notification.category == NotificationCategory.PRICE_CHANGE:
            # Parameters: user_name, property_title, location, old_price, new_price, savings, property_url
            parameters = [
                extra_metadata.get("user_name", "Usuario"),
                extra_metadata.get("property_title", "Propiedad"),
                extra_metadata.get("property_location", "Ubicación"),
                extra_metadata.get("old_price", "0"),
                extra_metadata.get("new_price", "0"),
                extra_metadata.get("price_savings", "0"),
                extra_metadata.get("property_url", "https://nicehouse.do"),
            ]
        elif notification.category == NotificationCategory.VERIFICATION_UPDATE:
            # Parameters: user_name
            parameters = [metadata.get("user_name", "Usuario")]
        elif notification.category == NotificationCategory.CHAT_MESSAGE:
            # Parameters: user_name, property_title, sender_name, message_preview, chat_url
            parameters = [
                metadata.get("user_name", "Usuario"),
                metadata.get("property_title", "Propiedad"),
                metadata.get("sender_name", "Usuario"),
                metadata.get("message_preview", content["body"][:100]),
                metadata.get("chat_url", "https://nicehouse.do/chat"),
            ]

        return parameters

    async def _send_email_notification(
        self,
        notification: Notification,
        user: User,
        content: Dict[str, str],
        db: AsyncSession,
    ) -> Dict[str, Any]:
        """Send email notification."""

        # Email service would be implemented here
        # For now, just mark as sent
        notification.status = NotificationStatus.SENT
        notification.sent_at = datetime.utcnow()
        await db.commit()

        return {"success": True, "message": "Email service not implemented"}

    async def _send_sms_notification(
        self,
        notification: Notification,
        user: User,
        content: Dict[str, str],
        db: AsyncSession,
    ) -> Dict[str, Any]:
        """Send SMS notification."""

        # SMS service would be implemented here
        # For now, just mark as sent
        notification.status = NotificationStatus.SENT
        notification.sent_at = datetime.utcnow()
        await db.commit()

        return {"success": True, "message": "SMS service not implemented"}

    async def _send_in_app_notification(
        self,
        notification: Notification,
        user: User,
        content: Dict[str, str],
        db: AsyncSession,
    ) -> Dict[str, Any]:
        """Send in-app notification."""

        # In-app notifications are just stored in database
        notification.status = NotificationStatus.DELIVERED
        notification.sent_at = datetime.utcnow()
        notification.delivered_at = datetime.utcnow()
        await db.commit()

        return {"success": True, "message": "In-app notification stored"}

    async def _queue_notification(
        self, notification: Notification, db: AsyncSession
    ) -> Dict[str, Any]:
        """Queue notification for later delivery."""

        queue_item = NotificationQueue(
            notification_id=notification.id,
            queue_name=f"{notification.notification_type.value}_queue",
            scheduled_for=notification.scheduled_at,
            priority=notification.priority.value,
        )

        db.add(queue_item)
        await db.commit()

        return {"success": True, "message": "Notification queued for delivery"}

    async def register_device(
        self,
        user_id: UUID,
        device_token: str,
        device_type: str,
        device_id: Optional[str] = None,
        app_version: Optional[str] = None,
        db: Optional[AsyncSession] = None,
    ) -> Dict[str, Any]:
        """Register a device for push notifications."""

        if db is None:
            async with get_db_session() as db:
                return await self._register_device_impl(
                    user_id, device_token, device_type, device_id, app_version, db
                )
        else:
            return await self._register_device_impl(
                user_id, device_token, device_type, device_id, app_version, db
            )

    async def _register_device_impl(
        self,
        user_id: UUID,
        device_token: str,
        device_type: str,
        device_id: Optional[str],
        app_version: Optional[str],
        db: AsyncSession,
    ) -> Dict[str, Any]:
        """Internal implementation of register_device."""

        try:
            # Check if device already exists
            existing_result = await db.execute(
                select(NotificationDevice).where(
                    NotificationDevice.device_token == device_token
                )
            )
            existing_device = existing_result.scalar_one_or_none()

            if existing_device:
                # Update existing device
                existing_device.user_id = user_id
                existing_device.device_type = device_type
                existing_device.device_id = device_id
                existing_device.app_version = app_version
                existing_device.is_active = True
                existing_device.last_used_at = datetime.utcnow()
            else:
                # Create new device
                device = NotificationDevice(
                    user_id=user_id,
                    device_token=device_token,
                    device_type=device_type,
                    device_id=device_id,
                    app_version=app_version,
                    last_used_at=datetime.utcnow(),
                )
                db.add(device)

            await db.commit()

            return {"success": True, "message": "Device registered successfully"}

        except Exception as e:
            await db.rollback()
            logger.error(f"Failed to register device: {e}")
            return {"success": False, "error": str(e)}

    async def get_user_notifications(
        self,
        user_id: UUID,
        limit: int = 20,
        offset: int = 0,
        unread_only: bool = False,
        db: Optional[AsyncSession] = None,
    ) -> Dict[str, Any]:
        """Get user's notifications."""

        if db is None:
            async with get_db_session() as db:
                return await self._get_user_notifications_impl(
                    user_id, limit, offset, unread_only, db
                )
        else:
            return await self._get_user_notifications_impl(
                user_id, limit, offset, unread_only, db
            )

    async def _get_user_notifications_impl(
        self,
        user_id: UUID,
        limit: int,
        offset: int,
        unread_only: bool,
        db: AsyncSession,
    ) -> Dict[str, Any]:
        """Internal implementation of get_user_notifications."""

        try:
            query = select(Notification).where(
                and_(
                    Notification.user_id == user_id,
                    or_(
                        Notification.notification_type == NotificationType.IN_APP,
                        Notification.status == NotificationStatus.DELIVERED,
                    ),
                )
            )

            if unread_only:
                query = query.where(Notification.read_at.is_(None))

            query = query.order_by(Notification.created_at.desc())
            query = query.offset(offset).limit(limit)

            result = await db.execute(query)
            notifications = result.scalars().all()

            # Get total count
            count_query = select(Notification).where(
                and_(
                    Notification.user_id == user_id,
                    or_(
                        Notification.notification_type == NotificationType.IN_APP,
                        Notification.status == NotificationStatus.DELIVERED,
                    ),
                )
            )

            if unread_only:
                count_query = count_query.where(Notification.read_at.is_(None))

            count_result = await db.execute(count_query)
            total = len(count_result.scalars().all())

            return {
                "success": True,
                "notifications": [
                    {
                        "id": str(n.id),
                        "title": n.title,
                        "body": n.body,
                        "category": n.category.value,
                        "priority": n.priority.value,
                        "action_url": n.action_url,
                        "image_url": n.image_url,
                        "read_at": n.read_at.isoformat() if n.read_at else None,
                        "created_at": n.created_at.isoformat(),
                    }
                    for n in notifications
                ],
                "total": total,
                "limit": limit,
                "offset": offset,
            }

        except Exception as e:
            logger.error(f"Failed to get user notifications: {e}")
            return {"success": False, "error": str(e)}


# Global notification service instance
notification_service = NotificationService()
