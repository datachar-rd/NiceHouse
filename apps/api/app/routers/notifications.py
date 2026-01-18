"""Notification management endpoints."""

import logging
from datetime import datetime
from typing import Any, Dict, List, Optional
from uuid import UUID

from fastapi import APIRouter, Body, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import and_, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from ..auth.dependencies import get_current_user
from ..database import get_db
from ..models.notification import (
    Notification,
    NotificationCategory,
    NotificationDevice,
    NotificationPreference,
    NotificationPriority,
    NotificationTemplate,
    NotificationType,
)
from ..models.user import User
from ..services.notification_service import notification_service
from ..utils.exceptions import NiceHouseError

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/notifications", tags=["Notifications"])


class NotificationError(NiceHouseError):
    """Notification endpoint errors."""

    pass


# Pydantic models for request/response
class DeviceRegistrationRequest(BaseModel):
    device_token: str = Field(..., description="FCM device token")
    device_type: str = Field(..., description="Device type (ios, android, web)")
    device_id: Optional[str] = Field(None, description="Unique device identifier")
    app_version: Optional[str] = Field(None, description="App version")


class NotificationPreferencesRequest(BaseModel):
    push_enabled: Optional[bool] = None
    email_enabled: Optional[bool] = None
    sms_enabled: Optional[bool] = None
    whatsapp_enabled: Optional[bool] = None
    in_app_enabled: Optional[bool] = None

    property_alerts: Optional[bool] = None
    tour_reminders: Optional[bool] = None
    chat_messages: Optional[bool] = None
    verification_updates: Optional[bool] = None
    price_changes: Optional[bool] = None
    system_updates: Optional[bool] = None
    marketing: Optional[bool] = None

    quiet_hours_start: Optional[str] = Field(
        None, pattern=r"^([01]?[0-9]|2[0-3]):[0-5][0-9]$"
    )
    quiet_hours_end: Optional[str] = Field(
        None, pattern=r"^([01]?[0-9]|2[0-3]):[0-5][0-9]$"
    )
    timezone: Optional[str] = None
    max_daily_notifications: Optional[int] = Field(None, ge=1, le=200)
    max_hourly_notifications: Optional[int] = Field(None, ge=1, le=50)


class SendNotificationRequest(BaseModel):
    template_name: str = Field(..., description="Notification template name")
    variables: Optional[Dict[str, Any]] = Field(None, description="Template variables")
    notification_types: Optional[List[NotificationType]] = Field(
        None, description="Notification types to send"
    )
    priority: NotificationPriority = Field(
        NotificationPriority.NORMAL, description="Notification priority"
    )
    scheduled_at: Optional[datetime] = Field(
        None, description="When to send the notification"
    )
    metadata: Optional[Dict[str, Any]] = Field(None, description="Additional metadata")


class NotificationResponse(BaseModel):
    id: str
    title: str
    body: str
    category: str
    priority: str
    action_url: Optional[str]
    image_url: Optional[str]
    read_at: Optional[datetime]
    created_at: datetime


class NotificationListResponse(BaseModel):
    notifications: List[NotificationResponse]
    total: int
    limit: int
    offset: int
    unread_count: int


class NotificationPreferencesResponse(BaseModel):
    push_enabled: bool
    email_enabled: bool
    sms_enabled: bool
    whatsapp_enabled: bool
    in_app_enabled: bool

    property_alerts: bool
    tour_reminders: bool
    chat_messages: bool
    verification_updates: bool
    price_changes: bool
    system_updates: bool
    marketing: bool

    quiet_hours_start: Optional[str]
    quiet_hours_end: Optional[str]
    timezone: str
    max_daily_notifications: int
    max_hourly_notifications: int


@router.post("/register-device")
async def register_device(
    request: DeviceRegistrationRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Register a device for push notifications."""

    try:
        result = await notification_service.register_device(
            user_id=current_user.id,
            device_token=request.device_token,
            device_type=request.device_type,
            device_id=request.device_id,
            app_version=request.app_version,
            db=db,
        )

        if result["success"]:
            return {"success": True, "message": "Device registered successfully"}
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, detail=result["error"]
            )

    except Exception as e:
        logger.error(f"Failed to register device: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to register device",
        )


@router.delete("/devices/{device_token}")
async def unregister_device(
    device_token: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Unregister a device from push notifications."""

    try:
        # Find and deactivate the device
        result = await db.execute(
            select(NotificationDevice).where(
                and_(
                    NotificationDevice.device_token == device_token,
                    NotificationDevice.user_id == current_user.id,
                )
            )
        )
        device = result.scalar_one_or_none()

        if not device:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Device not found"
            )

        device.is_active = False
        await db.commit()

        return {"success": True, "message": "Device unregistered successfully"}

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to unregister device: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to unregister device",
        )


@router.get("/", response_model=NotificationListResponse)
async def get_notifications(
    limit: int = Query(20, le=100, description="Number of notifications to return"),
    offset: int = Query(0, ge=0, description="Number of notifications to skip"),
    unread_only: bool = Query(False, description="Return only unread notifications"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get user's notifications."""

    try:
        result = await notification_service.get_user_notifications(
            user_id=current_user.id,
            limit=limit,
            offset=offset,
            unread_only=unread_only,
            db=db,
        )

        if not result["success"]:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=result["error"],
            )

        # Get unread count
        unread_count_result = await db.execute(
            select(func.count(Notification.id)).where(
                and_(
                    Notification.user_id == current_user.id,
                    Notification.read_at.is_(None),
                    Notification.notification_type == NotificationType.IN_APP,
                )
            )
        )
        unread_count = unread_count_result.scalar() or 0

        return NotificationListResponse(
            notifications=[
                NotificationResponse(**notification)
                for notification in result["notifications"]
            ],
            total=result["total"],
            limit=result["limit"],
            offset=result["offset"],
            unread_count=unread_count,
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get notifications: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get notifications",
        )


@router.patch("/{notification_id}/read")
async def mark_notification_read(
    notification_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Mark a notification as read."""

    try:
        # Find the notification
        result = await db.execute(
            select(Notification).where(
                and_(
                    Notification.id == notification_id,
                    Notification.user_id == current_user.id,
                )
            )
        )
        notification = result.scalar_one_or_none()

        if not notification:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Notification not found"
            )

        # Mark as read
        notification.read_at = datetime.utcnow()
        await db.commit()

        return {"success": True, "message": "Notification marked as read"}

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to mark notification as read: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to mark notification as read",
        )


@router.patch("/mark-all-read")
async def mark_all_notifications_read(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Mark all notifications as read."""

    try:
        # Update all unread notifications
        await db.execute(
            update(Notification)
            .where(
                and_(
                    Notification.user_id == current_user.id,
                    Notification.read_at.is_(None),
                )
            )
            .values(read_at=datetime.utcnow())
        )
        await db.commit()

        return {"success": True, "message": "All notifications marked as read"}

    except Exception as e:
        logger.error(f"Failed to mark all notifications as read: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to mark all notifications as read",
        )


@router.get("/preferences", response_model=NotificationPreferencesResponse)
async def get_notification_preferences(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get user's notification preferences."""

    try:
        # Get user preferences
        result = await db.execute(
            select(NotificationPreference).where(
                NotificationPreference.user_id == current_user.id
            )
        )
        preferences = result.scalar_one_or_none()

        if not preferences:
            # Create default preferences
            preferences = NotificationPreference(user_id=current_user.id)
            db.add(preferences)
            await db.commit()

        return NotificationPreferencesResponse(
            push_enabled=preferences.push_enabled,
            email_enabled=preferences.email_enabled,
            sms_enabled=preferences.sms_enabled,
            whatsapp_enabled=preferences.whatsapp_enabled,
            in_app_enabled=preferences.in_app_enabled,
            property_alerts=preferences.property_alerts,
            tour_reminders=preferences.tour_reminders,
            chat_messages=preferences.chat_messages,
            verification_updates=preferences.verification_updates,
            price_changes=preferences.price_changes,
            system_updates=preferences.system_updates,
            marketing=preferences.marketing,
            quiet_hours_start=preferences.quiet_hours_start,
            quiet_hours_end=preferences.quiet_hours_end,
            timezone=preferences.timezone,
            max_daily_notifications=preferences.max_daily_notifications,
            max_hourly_notifications=preferences.max_hourly_notifications,
        )

    except Exception as e:
        logger.error(f"Failed to get notification preferences: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get notification preferences",
        )


@router.patch("/preferences")
async def update_notification_preferences(
    request: NotificationPreferencesRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Update user's notification preferences."""

    try:
        # Get or create preferences
        result = await db.execute(
            select(NotificationPreference).where(
                NotificationPreference.user_id == current_user.id
            )
        )
        preferences = result.scalar_one_or_none()

        if not preferences:
            preferences = NotificationPreference(user_id=current_user.id)
            db.add(preferences)

        # Update preferences
        update_data = request.dict(exclude_unset=True)
        for field, value in update_data.items():
            setattr(preferences, field, value)

        await db.commit()

        return {"success": True, "message": "Notification preferences updated"}

    except Exception as e:
        logger.error(f"Failed to update notification preferences: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update notification preferences",
        )


@router.get("/templates")
async def get_notification_templates(
    category: Optional[NotificationCategory] = Query(
        None, description="Filter by category"
    ),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get available notification templates."""

    try:
        query = select(NotificationTemplate).where(
            NotificationTemplate.is_active == True
        )

        if category:
            query = query.where(NotificationTemplate.category == category)

        result = await db.execute(query)
        templates = result.scalars().all()

        return {
            "templates": [
                {
                    "id": str(template.id),
                    "name": template.name,
                    "category": template.category.value,
                    "notification_type": template.notification_type.value,
                    "title_template": template.title_template,
                    "body_template": template.body_template,
                    "variables": template.variables or [],
                }
                for template in templates
            ]
        }

    except Exception as e:
        logger.error(f"Failed to get notification templates: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get notification templates",
        )


@router.post("/send")
async def send_notification(
    request: SendNotificationRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Send a notification to the current user (for testing)."""

    try:
        result = await notification_service.send_notification(
            user_id=current_user.id,
            template_name=request.template_name,
            variables=request.variables,
            notification_types=request.notification_types,
            priority=request.priority,
            scheduled_at=request.scheduled_at,
            metadata=request.metadata,
            db=db,
        )

        if result["success"]:
            return {
                "success": True,
                "notification_id": result["notification_id"],
                "results": result["results"],
            }
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=result.get("reason", "Failed to send notification"),
            )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to send notification: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to send notification",
        )


@router.get("/stats")
async def get_notification_stats(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get user's notification statistics."""

    try:
        # Get notification counts by status
        stats_result = await db.execute(
            select(Notification.status, func.count(Notification.id))
            .where(Notification.user_id == current_user.id)
            .group_by(Notification.status)
        )

        status_counts = {status.value: 0 for status in NotificationStatus}
        for status, count in stats_result:
            status_counts[status.value] = count

        # Get unread count
        unread_result = await db.execute(
            select(func.count(Notification.id)).where(
                and_(
                    Notification.user_id == current_user.id,
                    Notification.read_at.is_(None),
                    Notification.notification_type == NotificationType.IN_APP,
                )
            )
        )
        unread_count = unread_result.scalar() or 0

        # Get device count
        device_result = await db.execute(
            select(func.count(NotificationDevice.id)).where(
                and_(
                    NotificationDevice.user_id == current_user.id,
                    NotificationDevice.is_active == True,
                )
            )
        )
        device_count = device_result.scalar() or 0

        return {
            "total_notifications": sum(status_counts.values()),
            "unread_count": unread_count,
            "active_devices": device_count,
            "status_counts": status_counts,
        }

    except Exception as e:
        logger.error(f"Failed to get notification stats: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get notification stats",
        )
