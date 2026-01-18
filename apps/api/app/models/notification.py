"""Notification models for the NiceHouse platform."""

import enum
from datetime import datetime
from typing import Any, Dict, Optional
from uuid import UUID, uuid4

from sqlalchemy import (
    JSON,
    Boolean,
    Column,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
)
from sqlalchemy.dialects.postgresql import UUID as PostgresUUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from .base import Base


class NotificationType(enum.Enum):
    """Types of notifications."""

    PUSH = "push"
    EMAIL = "email"
    SMS = "sms"
    WHATSAPP = "whatsapp"
    IN_APP = "in_app"


class NotificationCategory(enum.Enum):
    """Categories of notifications."""

    PROPERTY_ALERT = "property_alert"
    TOUR_REMINDER = "tour_reminder"
    CHAT_MESSAGE = "chat_message"
    VERIFICATION_UPDATE = "verification_update"
    PRICE_CHANGE = "price_change"
    SYSTEM_UPDATE = "system_update"
    MARKETING = "marketing"


class NotificationStatus(enum.Enum):
    """Status of notification delivery."""

    PENDING = "pending"
    SENT = "sent"
    DELIVERED = "delivered"
    FAILED = "failed"
    CANCELLED = "cancelled"


class NotificationPriority(enum.Enum):
    """Priority levels for notifications."""

    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"
    URGENT = "urgent"


class NotificationTemplate(Base):
    """Template for notifications."""

    __tablename__ = "notification_templates"

    id = Column(PostgresUUID(as_uuid=True), primary_key=True, default=uuid4)
    name = Column(String(100), nullable=False, unique=True)
    category = Column(Enum(NotificationCategory), nullable=False)
    notification_type = Column(Enum(NotificationType), nullable=False)

    # Template content
    title_template = Column(String(200), nullable=False)
    body_template = Column(Text, nullable=False)
    action_url_template = Column(String(500))

    # WhatsApp specific
    whatsapp_template_name = Column(String(100))
    whatsapp_template_language = Column(String(10), default="es")

    # Metadata
    variables = Column(JSON)  # List of required variables
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationships
    notifications = relationship("Notification", back_populates="template")

    def __repr__(self):
        return f"<NotificationTemplate {self.name}>"


class NotificationPreference(Base):
    """User notification preferences."""

    __tablename__ = "notification_preferences"

    id = Column(PostgresUUID(as_uuid=True), primary_key=True, default=uuid4)
    user_id = Column(PostgresUUID(as_uuid=True), ForeignKey("users.id"), nullable=False)

    # Notification type preferences
    push_enabled = Column(Boolean, default=True)
    email_enabled = Column(Boolean, default=True)
    sms_enabled = Column(Boolean, default=False)
    whatsapp_enabled = Column(Boolean, default=False)
    in_app_enabled = Column(Boolean, default=True)

    # Category preferences
    property_alerts = Column(Boolean, default=True)
    tour_reminders = Column(Boolean, default=True)
    chat_messages = Column(Boolean, default=True)
    verification_updates = Column(Boolean, default=True)
    price_changes = Column(Boolean, default=True)
    system_updates = Column(Boolean, default=True)
    marketing = Column(Boolean, default=False)

    # Timing preferences
    quiet_hours_start = Column(String(5))  # HH:MM format
    quiet_hours_end = Column(String(5))  # HH:MM format
    timezone = Column(String(50), default="America/Santo_Domingo")

    # Frequency limits
    max_daily_notifications = Column(Integer, default=50)
    max_hourly_notifications = Column(Integer, default=10)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationships
    user = relationship("User", back_populates="notification_preferences")

    # Indexes
    __table_args__ = (Index("idx_notification_preferences_user_id", "user_id"),)

    def __repr__(self):
        return f"<NotificationPreference user_id={self.user_id}>"


class Notification(Base):
    """Individual notification record."""

    __tablename__ = "notifications"

    id = Column(PostgresUUID(as_uuid=True), primary_key=True, default=uuid4)
    user_id = Column(PostgresUUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    template_id = Column(
        PostgresUUID(as_uuid=True), ForeignKey("notification_templates.id")
    )

    # Notification details
    notification_type = Column(Enum(NotificationType), nullable=False)
    category = Column(Enum(NotificationCategory), nullable=False)
    priority = Column(Enum(NotificationPriority), default=NotificationPriority.NORMAL)

    # Content
    title = Column(String(200), nullable=False)
    body = Column(Text, nullable=False)
    action_url = Column(String(500))
    image_url = Column(String(500))

    # Delivery details
    status = Column(Enum(NotificationStatus), default=NotificationStatus.PENDING)
    scheduled_at = Column(DateTime(timezone=True))
    sent_at = Column(DateTime(timezone=True))
    delivered_at = Column(DateTime(timezone=True))
    failed_at = Column(DateTime(timezone=True))

    # External service details
    external_id = Column(String(200))  # FCM message ID, WhatsApp message ID, etc.
    external_response = Column(JSON)  # Response from external service

    # Metadata
    extra_metadata = Column(JSON)  # Additional data for the notification
    retry_count = Column(Integer, default=0)
    max_retries = Column(Integer, default=3)

    # Tracking
    read_at = Column(DateTime(timezone=True))
    clicked_at = Column(DateTime(timezone=True))

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationships
    user = relationship("User", back_populates="notifications")
    template = relationship("NotificationTemplate", back_populates="notifications")

    # Indexes
    __table_args__ = (
        Index("idx_notifications_user_id", "user_id"),
        Index("idx_notifications_status", "status"),
        Index("idx_notifications_scheduled_at", "scheduled_at"),
        Index("idx_notifications_category", "category"),
        Index("idx_notifications_created_at", "created_at"),
    )

    def __repr__(self):
        return f"<Notification {self.id} - {self.title[:30]}>"


class NotificationDevice(Base):
    """User devices for push notifications."""

    __tablename__ = "notification_devices"

    id = Column(PostgresUUID(as_uuid=True), primary_key=True, default=uuid4)
    user_id = Column(PostgresUUID(as_uuid=True), ForeignKey("users.id"), nullable=False)

    # Device details
    device_token = Column(String(500), nullable=False, unique=True)
    device_type = Column(String(20), nullable=False)  # ios, android, web
    device_id = Column(String(200))
    app_version = Column(String(20))

    # Status
    is_active = Column(Boolean, default=True)
    last_used_at = Column(DateTime(timezone=True))

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationships
    user = relationship("User", back_populates="notification_devices")

    # Indexes
    __table_args__ = (
        Index("idx_notification_devices_user_id", "user_id"),
        Index("idx_notification_devices_token", "device_token"),
        Index("idx_notification_devices_active", "is_active"),
    )

    def __repr__(self):
        return f"<NotificationDevice {self.device_type} - {self.device_token[:20]}...>"


class NotificationQueue(Base):
    """Queue for batch notification processing."""

    __tablename__ = "notification_queue"

    id = Column(PostgresUUID(as_uuid=True), primary_key=True, default=uuid4)
    notification_id = Column(
        PostgresUUID(as_uuid=True), ForeignKey("notifications.id"), nullable=False
    )

    # Queue details
    queue_name = Column(String(50), nullable=False)
    priority = Column(Integer, default=0)  # Higher number = higher priority

    # Processing status
    status = Column(
        String(20), default="queued"
    )  # queued, processing, completed, failed
    attempts = Column(Integer, default=0)
    max_attempts = Column(Integer, default=3)

    # Timing
    scheduled_for = Column(DateTime(timezone=True))
    processed_at = Column(DateTime(timezone=True))
    next_retry_at = Column(DateTime(timezone=True))

    # Error handling
    error_message = Column(Text)
    error_details = Column(JSON)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationships
    notification = relationship("Notification")

    # Indexes
    __table_args__ = (
        Index("idx_notification_queue_status", "status"),
        Index("idx_notification_queue_scheduled", "scheduled_for"),
        Index("idx_notification_queue_priority", "priority"),
        Index("idx_notification_queue_queue_name", "queue_name"),
    )

    def __repr__(self):
        return f"<NotificationQueue {self.queue_name} - {self.status}>"


class NotificationAnalytics(Base):
    """Analytics for notification performance."""

    __tablename__ = "notification_analytics"

    id = Column(PostgresUUID(as_uuid=True), primary_key=True, default=uuid4)

    # Time period
    date = Column(DateTime(timezone=True), nullable=False)
    hour = Column(Integer)  # 0-23 for hourly analytics

    # Dimensions
    notification_type = Column(Enum(NotificationType))
    category = Column(Enum(NotificationCategory))
    template_id = Column(
        PostgresUUID(as_uuid=True), ForeignKey("notification_templates.id")
    )

    # Metrics
    sent_count = Column(Integer, default=0)
    delivered_count = Column(Integer, default=0)
    failed_count = Column(Integer, default=0)
    read_count = Column(Integer, default=0)
    clicked_count = Column(Integer, default=0)

    # Rates (calculated)
    delivery_rate = Column(Integer)  # Percentage * 100
    read_rate = Column(Integer)  # Percentage * 100
    click_rate = Column(Integer)  # Percentage * 100

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationships
    template = relationship("NotificationTemplate")

    # Indexes
    __table_args__ = (
        Index("idx_notification_analytics_date", "date"),
        Index("idx_notification_analytics_type", "notification_type"),
        Index("idx_notification_analytics_category", "category"),
        Index("idx_notification_analytics_template", "template_id"),
    )

    def __repr__(self):
        return f"<NotificationAnalytics {self.date} - {self.notification_type}>"
