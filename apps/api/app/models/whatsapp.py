"""WhatsApp related models for the NiceHouse platform."""

import enum
from datetime import datetime
from typing import Any, Dict, Optional
from uuid import UUID, uuid4

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    Column,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PostgresUUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from .base import Base


class WhatsAppMessageStatus(enum.Enum):
    """WhatsApp message delivery status."""

    SENT = "sent"
    DELIVERED = "delivered"
    READ = "read"
    FAILED = "failed"


class WhatsAppTemplateCategory(enum.Enum):
    """WhatsApp template categories."""

    MARKETING = "MARKETING"
    UTILITY = "UTILITY"
    AUTHENTICATION = "AUTHENTICATION"
    ACCOUNT_UPDATE = "ACCOUNT_UPDATE"


class WhatsAppTemplateStatus(enum.Enum):
    """WhatsApp template approval status."""

    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    DISABLED = "disabled"


class WhatsAppMessageTracking(Base):
    """Track WhatsApp message delivery and status."""

    __tablename__ = "whatsapp_message_tracking"

    id = Column(PostgresUUID(as_uuid=True), primary_key=True, default=uuid4)
    notification_id = Column(
        PostgresUUID(as_uuid=True),
        ForeignKey("notifications.id", ondelete="CASCADE"),
        nullable=False,
    )

    # WhatsApp message details
    whatsapp_message_id = Column(String(200), nullable=False, index=True)
    phone_number = Column(String(20), nullable=False, index=True)
    template_name = Column(String(100), nullable=True)

    # Status tracking
    status = Column(
        Enum(WhatsAppMessageStatus), nullable=False, default=WhatsAppMessageStatus.SENT
    )
    sent_at = Column(DateTime(timezone=True), nullable=True)
    delivered_at = Column(DateTime(timezone=True), nullable=True)
    read_at = Column(DateTime(timezone=True), nullable=True)
    failed_at = Column(DateTime(timezone=True), nullable=True)

    # Error handling
    error_message = Column(Text, nullable=True)
    webhook_data = Column(JSONB, nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationships
    notification = relationship("Notification")

    # Indexes
    __table_args__ = (
        Index("idx_whatsapp_tracking_notification", "notification_id"),
        Index("idx_whatsapp_tracking_message_id", "whatsapp_message_id"),
        Index("idx_whatsapp_tracking_phone", "phone_number"),
        Index("idx_whatsapp_tracking_status", "status"),
        Index("idx_whatsapp_tracking_created", "created_at"),
    )

    def __repr__(self):
        return f"<WhatsAppMessageTracking {self.whatsapp_message_id} - {self.status.value}>"


class WhatsAppTemplate(Base):
    """WhatsApp message templates for Dominican market."""

    __tablename__ = "whatsapp_templates"

    id = Column(PostgresUUID(as_uuid=True), primary_key=True, default=uuid4)

    # Template identification
    name = Column(String(100), nullable=False)
    display_name = Column(String(200), nullable=False)
    category = Column(Enum(WhatsAppTemplateCategory), nullable=False)
    language = Column(String(10), nullable=False, default="es")

    # Template status
    status = Column(
        Enum(WhatsAppTemplateStatus),
        nullable=False,
        default=WhatsAppTemplateStatus.PENDING,
    )
    is_active = Column(Boolean, nullable=False, default=True)

    # Template content
    template_data = Column(JSONB, nullable=False)
    variables = Column(JSONB, nullable=True)  # List of required variables

    # Metadata
    description = Column(Text, nullable=True)
    usage_notes = Column(Text, nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Constraints
    __table_args__ = (
        UniqueConstraint("name", "language", name="uq_whatsapp_templates_name_lang"),
        Index("idx_whatsapp_templates_name", "name"),
        Index("idx_whatsapp_templates_category", "category"),
        Index("idx_whatsapp_templates_status", "status"),
        Index("idx_whatsapp_templates_active", "is_active"),
        Index("idx_whatsapp_templates_language", "language"),
        CheckConstraint(
            "category IN ('MARKETING', 'UTILITY', 'AUTHENTICATION', 'ACCOUNT_UPDATE')",
            name="valid_template_category",
        ),
        CheckConstraint(
            "status IN ('pending', 'approved', 'rejected', 'disabled')",
            name="valid_template_status",
        ),
        CheckConstraint("language IN ('es', 'en')", name="valid_template_language"),
    )

    def __repr__(self):
        return f"<WhatsAppTemplate {self.name} - {self.language}>"

    @property
    def is_approved(self) -> bool:
        """Check if template is approved and active."""
        return self.status == WhatsAppTemplateStatus.APPROVED and self.is_active

    def get_variables(self) -> list:
        """Get list of template variables."""
        return self.variables or []

    def validate_parameters(self, parameters: list) -> bool:
        """Validate that provided parameters match template requirements."""
        required_vars = self.get_variables()
        return len(parameters) >= len(required_vars)


class WhatsAppOptInLog(Base):
    """Log of WhatsApp opt-in/opt-out events."""

    __tablename__ = "whatsapp_optin_log"

    id = Column(PostgresUUID(as_uuid=True), primary_key=True, default=uuid4)
    user_id = Column(
        PostgresUUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )

    # Opt-in/out details
    action = Column(String(10), nullable=False)  # 'opt_in' or 'opt_out'
    phone_number = Column(String(20), nullable=False)
    source = Column(String(50), nullable=False)  # 'web', 'mobile', 'api', 'admin'

    # Context
    reason = Column(String(200), nullable=True)
    ip_address = Column(String(45), nullable=True)  # IPv4 or IPv6
    user_agent = Column(Text, nullable=True)

    # Metadata
    extra_metadata = Column(JSONB, nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    user = relationship("User")

    # Constraints and indexes
    __table_args__ = (
        Index("idx_whatsapp_optin_log_user", "user_id"),
        Index("idx_whatsapp_optin_log_action", "action"),
        Index("idx_whatsapp_optin_log_phone", "phone_number"),
        Index("idx_whatsapp_optin_log_created", "created_at"),
        CheckConstraint("action IN ('opt_in', 'opt_out')", name="valid_optin_action"),
        CheckConstraint(
            "source IN ('web', 'mobile', 'api', 'admin', 'webhook')",
            name="valid_optin_source",
        ),
    )

    def __repr__(self):
        return f"<WhatsAppOptInLog {self.action} - {self.phone_number}>"


class WhatsAppAnalytics(Base):
    """Analytics for WhatsApp message performance."""

    __tablename__ = "whatsapp_analytics"

    id = Column(PostgresUUID(as_uuid=True), primary_key=True, default=uuid4)

    # Time period
    date = Column(DateTime(timezone=True), nullable=False)
    hour = Column(Integer, nullable=True)  # 0-23 for hourly analytics

    # Dimensions
    template_name = Column(String(100), nullable=True)
    category = Column(Enum(WhatsAppTemplateCategory), nullable=True)

    # Metrics
    messages_sent = Column(Integer, default=0)
    messages_delivered = Column(Integer, default=0)
    messages_read = Column(Integer, default=0)
    messages_failed = Column(Integer, default=0)

    # Calculated rates (percentage * 100)
    delivery_rate = Column(Integer, nullable=True)
    read_rate = Column(Integer, nullable=True)
    failure_rate = Column(Integer, nullable=True)

    # Response metrics
    opt_outs = Column(Integer, default=0)
    user_replies = Column(Integer, default=0)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Indexes
    __table_args__ = (
        Index("idx_whatsapp_analytics_date", "date"),
        Index("idx_whatsapp_analytics_template", "template_name"),
        Index("idx_whatsapp_analytics_category", "category"),
        Index("idx_whatsapp_analytics_hour", "hour"),
        UniqueConstraint(
            "date",
            "hour",
            "template_name",
            "category",
            name="uq_whatsapp_analytics_period",
        ),
    )

    def __repr__(self):
        return f"<WhatsAppAnalytics {self.date} - {self.template_name}>"

    def calculate_rates(self) -> None:
        """Calculate delivery and read rates."""
        if self.messages_sent > 0:
            self.delivery_rate = int(
                (self.messages_delivered / self.messages_sent) * 100
            )
            self.failure_rate = int((self.messages_failed / self.messages_sent) * 100)

            if self.messages_delivered > 0:
                self.read_rate = int(
                    (self.messages_read / self.messages_delivered) * 100
                )
