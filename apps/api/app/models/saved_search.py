"""Saved search and alert models."""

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
    Numeric,
    String,
    Text,
)
from sqlalchemy.dialects.postgresql import UUID as PostgresUUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from .base import Base


class SearchFrequency(enum.Enum):
    """Frequency for search alerts."""

    IMMEDIATE = "immediate"
    DAILY = "daily"
    WEEKLY = "weekly"
    MONTHLY = "monthly"


class AlertType(enum.Enum):
    """Types of property alerts."""

    NEW_PROPERTY = "new_property"
    PRICE_CHANGE = "price_change"
    STATUS_CHANGE = "status_change"
    SIMILAR_PROPERTY = "similar_property"


class SavedSearch(Base):
    """User saved searches with alert preferences."""

    __tablename__ = "saved_searches"

    id = Column(PostgresUUID(as_uuid=True), primary_key=True, default=uuid4)
    user_id = Column(PostgresUUID(as_uuid=True), ForeignKey("users.id"), nullable=False)

    # Search details
    name = Column(String(100), nullable=False)
    description = Column(Text)

    # Search criteria
    search_criteria = Column(
        JSON, nullable=False
    )  # Location, price range, property type, etc.

    # Alert settings
    alerts_enabled = Column(Boolean, default=True)
    alert_frequency = Column(Enum(SearchFrequency), default=SearchFrequency.DAILY)
    alert_types = Column(
        JSON, default=lambda: ["new_property"]
    )  # List of AlertType values

    # Notification preferences
    email_alerts = Column(Boolean, default=True)
    push_alerts = Column(Boolean, default=True)
    whatsapp_alerts = Column(Boolean, default=False)

    # Tracking
    last_alert_sent = Column(DateTime(timezone=True))
    total_alerts_sent = Column(Integer, default=0)
    last_checked = Column(DateTime(timezone=True))

    # Status
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationships
    user = relationship("User", back_populates="saved_searches")
    alerts = relationship("PropertyAlert", back_populates="saved_search")

    # Indexes
    __table_args__ = (
        Index("idx_saved_searches_user_id", "user_id"),
        Index("idx_saved_searches_active", "is_active"),
        Index("idx_saved_searches_alerts_enabled", "alerts_enabled"),
        Index("idx_saved_searches_last_checked", "last_checked"),
    )

    def __repr__(self):
        return f"<SavedSearch {self.name} - {self.user_id}>"


class PropertyAlert(Base):
    """Individual property alerts sent to users."""

    __tablename__ = "property_alerts"

    id = Column(PostgresUUID(as_uuid=True), primary_key=True, default=uuid4)
    user_id = Column(PostgresUUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    saved_search_id = Column(
        PostgresUUID(as_uuid=True), ForeignKey("saved_searches.id")
    )
    property_id = Column(
        PostgresUUID(as_uuid=True), ForeignKey("properties.id"), nullable=False
    )

    # Alert details
    alert_type = Column(Enum(AlertType), nullable=False)
    title = Column(String(200), nullable=False)
    message = Column(Text, nullable=False)

    # Property data at time of alert
    property_data = Column(JSON)  # Snapshot of property data

    # Price change specific
    old_price = Column(Numeric(12, 2))
    new_price = Column(Numeric(12, 2))
    price_change_percentage = Column(Numeric(5, 2))

    # Notification tracking
    notification_sent = Column(Boolean, default=False)
    notification_id = Column(PostgresUUID(as_uuid=True), ForeignKey("notifications.id"))

    # User interaction
    viewed_at = Column(DateTime(timezone=True))
    clicked_at = Column(DateTime(timezone=True))
    dismissed_at = Column(DateTime(timezone=True))

    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    user = relationship("User", back_populates="property_alerts")
    saved_search = relationship("SavedSearch", back_populates="alerts")
    property = relationship("Property")
    notification = relationship("Notification")

    # Indexes
    __table_args__ = (
        Index("idx_property_alerts_user_id", "user_id"),
        Index("idx_property_alerts_property_id", "property_id"),
        Index("idx_property_alerts_type", "alert_type"),
        Index("idx_property_alerts_created_at", "created_at"),
        Index("idx_property_alerts_notification_sent", "notification_sent"),
    )

    def __repr__(self):
        return f"<PropertyAlert {self.alert_type.value} - {self.property_id}>"


class FavoriteProperty(Base):
    """User favorite properties for price change alerts."""

    __tablename__ = "favorite_properties"

    id = Column(PostgresUUID(as_uuid=True), primary_key=True, default=uuid4)
    user_id = Column(PostgresUUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    property_id = Column(
        PostgresUUID(as_uuid=True), ForeignKey("properties.id"), nullable=False
    )

    # Alert preferences
    price_alerts_enabled = Column(Boolean, default=True)
    status_alerts_enabled = Column(Boolean, default=True)

    # Tracking
    price_at_favorite = Column(Numeric(12, 2))  # Price when favorited
    last_price_check = Column(DateTime(timezone=True))

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationships
    user = relationship("User", back_populates="favorite_properties")
    property = relationship("Property")

    # Indexes
    __table_args__ = (
        Index("idx_favorite_properties_user_id", "user_id"),
        Index("idx_favorite_properties_property_id", "property_id"),
        Index("idx_favorite_properties_price_alerts", "price_alerts_enabled"),
        Index("idx_favorite_properties_last_check", "last_price_check"),
        # Unique constraint to prevent duplicate favorites
        Index("idx_favorite_properties_unique", "user_id", "property_id", unique=True),
    )

    def __repr__(self):
        return f"<FavoriteProperty {self.user_id} - {self.property_id}>"


class TourReminder(Base):
    """Tour reminders and notifications."""

    __tablename__ = "tour_reminders"

    id = Column(PostgresUUID(as_uuid=True), primary_key=True, default=uuid4)
    tour_id = Column(PostgresUUID(as_uuid=True), ForeignKey("tours.id"), nullable=False)
    user_id = Column(PostgresUUID(as_uuid=True), ForeignKey("users.id"), nullable=False)

    # Reminder details
    reminder_type = Column(
        String(50), nullable=False
    )  # confirmation, 24h_reminder, 1h_reminder, etc.
    scheduled_at = Column(DateTime(timezone=True), nullable=False)

    # Notification tracking
    notification_sent = Column(Boolean, default=False)
    notification_id = Column(PostgresUUID(as_uuid=True), ForeignKey("notifications.id"))
    sent_at = Column(DateTime(timezone=True))

    # Status
    is_active = Column(Boolean, default=True)
    cancelled_at = Column(DateTime(timezone=True))

    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    tour = relationship("Tour")
    user = relationship("User")
    notification = relationship("Notification")

    # Indexes
    __table_args__ = (
        Index("idx_tour_reminders_tour_id", "tour_id"),
        Index("idx_tour_reminders_user_id", "user_id"),
        Index("idx_tour_reminders_scheduled_at", "scheduled_at"),
        Index("idx_tour_reminders_active", "is_active"),
        Index("idx_tour_reminders_sent", "notification_sent"),
    )

    def __repr__(self):
        return f"<TourReminder {self.reminder_type} - {self.tour_id}>"


class ChatNotificationPreference(Base):
    """Chat-specific notification preferences."""

    __tablename__ = "chat_notification_preferences"

    id = Column(PostgresUUID(as_uuid=True), primary_key=True, default=uuid4)
    user_id = Column(PostgresUUID(as_uuid=True), ForeignKey("users.id"), nullable=False)

    # Chat notification settings
    new_message_notifications = Column(Boolean, default=True)
    message_preview_enabled = Column(Boolean, default=True)
    typing_notifications = Column(Boolean, default=True)

    # Specific chat preferences
    mute_all_chats = Column(Boolean, default=False)
    muted_conversations = Column(JSON, default=list)  # List of conversation IDs

    # Timing preferences
    quiet_hours_enabled = Column(Boolean, default=False)
    quiet_hours_start = Column(String(5))  # HH:MM format
    quiet_hours_end = Column(String(5))  # HH:MM format

    # VIP settings
    vip_contacts = Column(
        JSON, default=list
    )  # List of user IDs that bypass quiet hours

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationships
    user = relationship("User", back_populates="chat_notification_preferences")

    # Indexes
    __table_args__ = (Index("idx_chat_notification_preferences_user_id", "user_id"),)

    def __repr__(self):
        return f"<ChatNotificationPreference {self.user_id}>"
