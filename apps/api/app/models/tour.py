"""Tour and appointment related models."""

import enum
from datetime import datetime, time
from typing import List, Optional

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Column,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    Time,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import BaseModelWithSoftDelete


class TourType(enum.Enum):
    """Tour types."""

    PRESENCIAL = "presencial"
    VIRTUAL = "virtual"


class TourStatus(enum.Enum):
    """Tour status."""

    PENDING = "pending"
    CONFIRMED = "confirmed"
    CANCELLED = "cancelled"
    COMPLETED = "completed"
    NO_SHOW = "no_show"


class DayOfWeek(enum.Enum):
    """Days of the week (0=Monday, 6=Sunday)."""

    MONDAY = 0
    TUESDAY = 1
    WEDNESDAY = 2
    THURSDAY = 3
    FRIDAY = 4
    SATURDAY = 5
    SUNDAY = 6


class Tour(BaseModelWithSoftDelete):
    """Tour/appointment model with Dominican Republic timezone support."""

    __tablename__ = "tours"

    # Property and participants
    property_id: Mapped[UUID] = mapped_column(
        ForeignKey("properties.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="Property being toured",
    )
    requester_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="User requesting the tour",
    )
    owner_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="Property owner or agent",
    )

    # Tour details
    tour_type: Mapped[TourType] = mapped_column(
        Enum(TourType),
        nullable=False,
        index=True,
        comment="Type of tour (presencial/virtual)",
    )
    status: Mapped[TourStatus] = mapped_column(
        Enum(TourStatus),
        nullable=False,
        default=TourStatus.PENDING,
        index=True,
        comment="Tour status",
    )

    # Scheduling (all times in Dominican Republic timezone)
    scheduled_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        index=True,
        comment="Scheduled tour date and time (America/Santo_Domingo)",
    )
    duration_minutes: Mapped[int] = mapped_column(
        Integer, nullable=False, default=60, comment="Tour duration in minutes"
    )

    # Virtual tour details
    meeting_link: Mapped[Optional[str]] = mapped_column(
        String(500), nullable=True, comment="Video call link for virtual tours"
    )
    meeting_id: Mapped[Optional[str]] = mapped_column(
        String(100), nullable=True, comment="Meeting ID for virtual tours"
    )
    meeting_password: Mapped[Optional[str]] = mapped_column(
        String(50), nullable=True, comment="Meeting password for virtual tours"
    )

    # Communication
    requester_notes: Mapped[Optional[str]] = mapped_column(
        Text, nullable=True, comment="Notes from the tour requester"
    )
    owner_notes: Mapped[Optional[str]] = mapped_column(
        Text, nullable=True, comment="Notes from the property owner/agent"
    )

    # Contact information
    requester_phone: Mapped[Optional[str]] = mapped_column(
        String(20), nullable=True, comment="Requester contact phone"
    )
    requester_email: Mapped[Optional[str]] = mapped_column(
        String(255), nullable=True, comment="Requester contact email"
    )

    # Status tracking
    confirmed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True, comment="When tour was confirmed"
    )
    cancelled_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True, comment="When tour was cancelled"
    )
    completed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True, comment="When tour was completed"
    )

    # Cancellation details
    cancelled_by: Mapped[Optional[UUID]] = mapped_column(
        ForeignKey("users.id"), nullable=True, comment="User who cancelled the tour"
    )
    cancellation_reason: Mapped[Optional[str]] = mapped_column(
        Text, nullable=True, comment="Reason for cancellation"
    )

    # Reminder tracking
    reminder_sent_24h: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, comment="24-hour reminder sent"
    )
    reminder_sent_2h: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, comment="2-hour reminder sent"
    )

    # Relationships
    property_obj: Mapped["Property"] = relationship(
        "Property", foreign_keys=[property_id]
    )
    requester: Mapped["User"] = relationship("User", foreign_keys=[requester_id])
    owner: Mapped["User"] = relationship("User", foreign_keys=[owner_id])
    cancelled_by_user: Mapped[Optional["User"]] = relationship(
        "User", foreign_keys=[cancelled_by]
    )
    feedback: Mapped[Optional["TourFeedback"]] = relationship(
        "TourFeedback",
        back_populates="tour",
        uselist=False,
        cascade="all, delete-orphan",
    )

    # Constraints and indexes
    __table_args__ = (
        # Ensure requester and owner are different
        CheckConstraint("requester_id != owner_id", name="different_requester_owner"),
        # Duration validation
        CheckConstraint(
            "duration_minutes > 0 AND duration_minutes <= 480", name="valid_duration"
        ),
        # Virtual tour validation
        CheckConstraint(
            "(tour_type = 'virtual' AND meeting_link IS NOT NULL) OR tour_type = 'presencial'",
            name="virtual_tour_has_link",
        ),
        # Status transition validation
        CheckConstraint(
            "(status = 'confirmed' AND confirmed_at IS NOT NULL) OR status != 'confirmed'",
            name="confirmed_has_timestamp",
        ),
        CheckConstraint(
            "(status = 'cancelled' AND cancelled_at IS NOT NULL AND cancelled_by IS NOT NULL) OR status != 'cancelled'",
            name="cancelled_has_details",
        ),
        CheckConstraint(
            "(status = 'completed' AND completed_at IS NOT NULL) OR status != 'completed'",
            name="completed_has_timestamp",
        ),
        # Indexes for performance
        Index("idx_tours_property_date", "property_id", "scheduled_at"),
        Index("idx_tours_requester_status", "requester_id", "status"),
        Index("idx_tours_owner_status", "owner_id", "status"),
        Index("idx_tours_scheduled_status", "scheduled_at", "status"),
        Index(
            "idx_tours_reminders",
            "scheduled_at",
            "reminder_sent_24h",
            "reminder_sent_2h",
        ),
    )

    @property
    def is_upcoming(self) -> bool:
        """Check if tour is upcoming."""
        return (
            self.status in (TourStatus.PENDING, TourStatus.CONFIRMED)
            and self.scheduled_at > datetime.now()
        )

    @property
    def can_be_cancelled(self) -> bool:
        """Check if tour can be cancelled."""
        return self.status in (TourStatus.PENDING, TourStatus.CONFIRMED)

    @property
    def can_be_confirmed(self) -> bool:
        """Check if tour can be confirmed."""
        return self.status == TourStatus.PENDING

    @property
    def needs_24h_reminder(self) -> bool:
        """Check if 24-hour reminder should be sent."""
        if self.reminder_sent_24h or self.status not in (TourStatus.CONFIRMED,):
            return False

        now = datetime.now()
        time_until_tour = self.scheduled_at - now
        return time_until_tour.total_seconds() <= 24 * 3600  # 24 hours

    @property
    def needs_2h_reminder(self) -> bool:
        """Check if 2-hour reminder should be sent."""
        if self.reminder_sent_2h or self.status not in (TourStatus.CONFIRMED,):
            return False

        now = datetime.now()
        time_until_tour = self.scheduled_at - now
        return time_until_tour.total_seconds() <= 2 * 3600  # 2 hours


class TourAvailability(BaseModelWithSoftDelete):
    """User availability preferences for tour scheduling."""

    __tablename__ = "tour_availability"

    # User relationship
    user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="User setting availability",
    )

    # Day and time preferences
    day_of_week: Mapped[int] = mapped_column(
        Integer, nullable=False, comment="Day of week (0=Monday, 6=Sunday)"
    )
    start_time: Mapped[time] = mapped_column(
        Time, nullable=False, comment="Available start time"
    )
    end_time: Mapped[time] = mapped_column(
        Time, nullable=False, comment="Available end time"
    )

    # Availability status
    is_available: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        comment="Is user available during this time",
    )

    # Timezone (should match user profile)
    timezone: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="America/Santo_Domingo",
        comment="Timezone for the availability times",
    )

    # Relationships
    user: Mapped["User"] = relationship("User")

    # Constraints and indexes
    __table_args__ = (
        # Day of week validation
        CheckConstraint(
            "day_of_week >= 0 AND day_of_week <= 6", name="valid_day_of_week"
        ),
        # Time validation
        CheckConstraint("start_time < end_time", name="valid_time_range"),
        # Timezone validation
        CheckConstraint(
            "timezone IN ('America/Santo_Domingo', 'America/New_York', 'America/Los_Angeles', 'UTC')",
            name="valid_timezone",
        ),
        # Unique constraint to prevent duplicate availability slots
        UniqueConstraint(
            "user_id",
            "day_of_week",
            "start_time",
            "end_time",
            name="unique_availability_slot",
        ),
        # Indexes
        Index("idx_tour_availability_user_day", "user_id", "day_of_week"),
        Index("idx_tour_availability_time", "day_of_week", "start_time", "end_time"),
    )


class TourFeedback(BaseModelWithSoftDelete):
    """Post-tour feedback and reviews."""

    __tablename__ = "tour_feedback"

    # Tour relationship
    tour_id: Mapped[UUID] = mapped_column(
        ForeignKey("tours.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
        comment="Tour being reviewed",
    )

    # Feedback from requester about the property
    property_rating: Mapped[Optional[int]] = mapped_column(
        Integer, nullable=True, comment="Property rating (1-5 stars)"
    )
    property_feedback: Mapped[Optional[str]] = mapped_column(
        Text, nullable=True, comment="Feedback about the property"
    )

    # Feedback about the tour experience
    tour_rating: Mapped[Optional[int]] = mapped_column(
        Integer, nullable=True, comment="Tour experience rating (1-5 stars)"
    )
    tour_feedback: Mapped[Optional[str]] = mapped_column(
        Text, nullable=True, comment="Feedback about the tour experience"
    )

    # Interest level
    interest_level: Mapped[Optional[str]] = mapped_column(
        String(20), nullable=True, comment="Interest level (high/medium/low/none)"
    )

    # Follow-up preferences
    wants_followup: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, comment="Wants follow-up contact"
    )
    followup_notes: Mapped[Optional[str]] = mapped_column(
        Text, nullable=True, comment="Notes for follow-up"
    )

    # Additional structured feedback
    feedback_data: Mapped[Optional[dict]] = mapped_column(
        JSONB, nullable=True, comment="Additional structured feedback data"
    )

    # Feedback from owner/agent (optional)
    agent_notes: Mapped[Optional[str]] = mapped_column(
        Text, nullable=True, comment="Notes from the agent/owner about the tour"
    )

    # Relationships
    tour: Mapped["Tour"] = relationship("Tour", back_populates="feedback")

    # Constraints and indexes
    __table_args__ = (
        # Rating validation
        CheckConstraint(
            "property_rating IS NULL OR (property_rating >= 1 AND property_rating <= 5)",
            name="valid_property_rating",
        ),
        CheckConstraint(
            "tour_rating IS NULL OR (tour_rating >= 1 AND tour_rating <= 5)",
            name="valid_tour_rating",
        ),
        # Interest level validation
        CheckConstraint(
            "interest_level IS NULL OR interest_level IN ('high', 'medium', 'low', 'none')",
            name="valid_interest_level",
        ),
        # Follow-up validation
        CheckConstraint(
            "(wants_followup = true AND followup_notes IS NOT NULL) OR wants_followup = false",
            name="followup_requires_notes",
        ),
        # Indexes
        Index("idx_tour_feedback_ratings", "property_rating", "tour_rating"),
        Index("idx_tour_feedback_interest", "interest_level", "wants_followup"),
    )

    @property
    def average_rating(self) -> Optional[float]:
        """Calculate average rating if both ratings are provided."""
        if self.property_rating and self.tour_rating:
            return (self.property_rating + self.tour_rating) / 2
        return self.property_rating or self.tour_rating
