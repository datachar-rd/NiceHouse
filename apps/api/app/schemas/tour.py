"""Tour and appointment related schemas."""

from datetime import datetime, time
from typing import List, Optional
from uuid import UUID

from pydantic import BaseModel, Field, model_validator, validator

from ..models.tour import DayOfWeek, TourStatus, TourType
from .common import BaseSchema, TimestampMixin, UUIDMixin


# Base schemas
class TourBase(BaseSchema):
    """Base tour schema."""

    tour_type: TourType = Field(..., description="Type of tour (presencial/virtual)")
    scheduled_at: datetime = Field(..., description="Scheduled tour date and time")
    duration_minutes: int = Field(
        60, ge=15, le=480, description="Tour duration in minutes"
    )
    requester_notes: Optional[str] = Field(
        None, max_length=1000, description="Notes from the tour requester"
    )
    requester_phone: Optional[str] = Field(
        None, max_length=20, description="Requester contact phone"
    )
    requester_email: Optional[str] = Field(
        None, max_length=255, description="Requester contact email"
    )


class TourAvailabilityBase(BaseSchema):
    """Base tour availability schema."""

    day_of_week: int = Field(
        ..., ge=0, le=6, description="Day of week (0=Monday, 6=Sunday)"
    )
    start_time: time = Field(..., description="Available start time")
    end_time: time = Field(..., description="Available end time")
    is_available: bool = Field(True, description="Is user available during this time")
    timezone: str = Field(
        "America/Santo_Domingo", description="Timezone for the availability times"
    )

    @validator("timezone")
    def validate_timezone(cls, v):
        """Validate timezone."""
        allowed_timezones = [
            "America/Santo_Domingo",
            "America/New_York",
            "America/Los_Angeles",
            "UTC",
        ]
        if v not in allowed_timezones:
            raise ValueError(f'Timezone must be one of: {", ".join(allowed_timezones)}')
        return v

    @model_validator(mode="after")
    def validate_time_range(self):
        """Validate that start_time is before end_time."""
        if self.start_time and self.end_time and self.start_time >= self.end_time:
            raise ValueError("start_time must be before end_time")
        return self


class TourFeedbackBase(BaseSchema):
    """Base tour feedback schema."""

    property_rating: Optional[int] = Field(
        None, ge=1, le=5, description="Property rating (1-5 stars)"
    )
    property_feedback: Optional[str] = Field(
        None, max_length=2000, description="Feedback about the property"
    )
    tour_rating: Optional[int] = Field(
        None, ge=1, le=5, description="Tour experience rating (1-5 stars)"
    )
    tour_feedback: Optional[str] = Field(
        None, max_length=2000, description="Feedback about the tour experience"
    )
    interest_level: Optional[str] = Field(None, description="Interest level")
    wants_followup: bool = Field(False, description="Wants follow-up contact")
    followup_notes: Optional[str] = Field(
        None, max_length=1000, description="Notes for follow-up"
    )

    @validator("interest_level")
    def validate_interest_level(cls, v):
        """Validate interest level."""
        if v is not None:
            allowed_levels = ["high", "medium", "low", "none"]
            if v not in allowed_levels:
                raise ValueError(
                    f'Interest level must be one of: {", ".join(allowed_levels)}'
                )
        return v

    @model_validator(mode="after")
    def validate_followup(self):
        """Validate that followup notes are provided when followup is wanted."""
        if self.wants_followup and not self.followup_notes:
            raise ValueError("followup_notes is required when wants_followup is true")
        return self


# Request schemas
class TourRequest(TourBase):
    """Tour request schema."""

    property_id: UUID = Field(..., description="Property ID to tour")

    @validator("scheduled_at")
    def validate_future_date(cls, v):
        """Validate that scheduled date is in the future."""
        if v <= datetime.now():
            raise ValueError("Scheduled time must be in the future")
        return v


class TourUpdate(BaseSchema):
    """Tour update schema."""

    scheduled_at: Optional[datetime] = Field(
        None, description="New scheduled date and time"
    )
    duration_minutes: Optional[int] = Field(
        None, ge=15, le=480, description="Tour duration in minutes"
    )
    owner_notes: Optional[str] = Field(
        None, max_length=1000, description="Notes from the property owner/agent"
    )
    meeting_link: Optional[str] = Field(
        None, max_length=500, description="Video call link for virtual tours"
    )
    meeting_id: Optional[str] = Field(
        None, max_length=100, description="Meeting ID for virtual tours"
    )
    meeting_password: Optional[str] = Field(
        None, max_length=50, description="Meeting password for virtual tours"
    )


class TourConfirmation(BaseSchema):
    """Tour confirmation schema."""

    owner_notes: Optional[str] = Field(
        None, max_length=1000, description="Notes from the property owner/agent"
    )
    meeting_link: Optional[str] = Field(
        None, max_length=500, description="Video call link for virtual tours"
    )
    meeting_id: Optional[str] = Field(
        None, max_length=100, description="Meeting ID for virtual tours"
    )
    meeting_password: Optional[str] = Field(
        None, max_length=50, description="Meeting password for virtual tours"
    )


class TourCancellation(BaseSchema):
    """Tour cancellation schema."""

    cancellation_reason: str = Field(
        ..., max_length=1000, description="Reason for cancellation"
    )


class TourAvailabilityCreate(TourAvailabilityBase):
    """Create tour availability schema."""

    pass


class TourAvailabilityUpdate(BaseSchema):
    """Update tour availability schema."""

    start_time: Optional[time] = Field(None, description="Available start time")
    end_time: Optional[time] = Field(None, description="Available end time")
    is_available: Optional[bool] = Field(
        None, description="Is user available during this time"
    )
    timezone: Optional[str] = Field(
        None, description="Timezone for the availability times"
    )

    @validator("timezone")
    def validate_timezone(cls, v):
        """Validate timezone."""
        if v is not None:
            allowed_timezones = [
                "America/Santo_Domingo",
                "America/New_York",
                "America/Los_Angeles",
                "UTC",
            ]
            if v not in allowed_timezones:
                raise ValueError(
                    f'Timezone must be one of: {", ".join(allowed_timezones)}'
                )
        return v


class TourFeedbackCreate(TourFeedbackBase):
    """Create tour feedback schema."""

    pass


class TourFeedbackUpdate(BaseSchema):
    """Update tour feedback schema."""

    property_rating: Optional[int] = Field(
        None, ge=1, le=5, description="Property rating (1-5 stars)"
    )
    property_feedback: Optional[str] = Field(
        None, max_length=2000, description="Feedback about the property"
    )
    tour_rating: Optional[int] = Field(
        None, ge=1, le=5, description="Tour experience rating (1-5 stars)"
    )
    tour_feedback: Optional[str] = Field(
        None, max_length=2000, description="Feedback about the tour experience"
    )
    interest_level: Optional[str] = Field(None, description="Interest level")
    wants_followup: Optional[bool] = Field(None, description="Wants follow-up contact")
    followup_notes: Optional[str] = Field(
        None, max_length=1000, description="Notes for follow-up"
    )
    agent_notes: Optional[str] = Field(
        None, max_length=1000, description="Notes from the agent/owner"
    )


# Response schemas
class TourResponse(TourBase, UUIDMixin, TimestampMixin):
    """Tour response schema."""

    property_id: UUID = Field(..., description="Property ID")
    requester_id: UUID = Field(..., description="Requester user ID")
    owner_id: UUID = Field(..., description="Owner user ID")
    status: TourStatus = Field(..., description="Tour status")

    # Status timestamps
    confirmed_at: Optional[datetime] = Field(
        None, description="When tour was confirmed"
    )
    cancelled_at: Optional[datetime] = Field(
        None, description="When tour was cancelled"
    )
    completed_at: Optional[datetime] = Field(
        None, description="When tour was completed"
    )

    # Virtual tour details
    meeting_link: Optional[str] = Field(
        None, description="Video call link for virtual tours"
    )
    meeting_id: Optional[str] = Field(None, description="Meeting ID for virtual tours")

    # Communication
    owner_notes: Optional[str] = Field(
        None, description="Notes from the property owner/agent"
    )

    # Cancellation details
    cancelled_by: Optional[UUID] = Field(
        None, description="User who cancelled the tour"
    )
    cancellation_reason: Optional[str] = Field(
        None, description="Reason for cancellation"
    )

    # Reminder tracking
    reminder_sent_24h: bool = Field(False, description="24-hour reminder sent")
    reminder_sent_2h: bool = Field(False, description="2-hour reminder sent")


class TourWithDetails(TourResponse):
    """Tour response with related entity details."""

    # Related entities (optional, loaded on demand)
    property_title: Optional[str] = Field(None, description="Property title")
    property_address: Optional[str] = Field(None, description="Property address")
    requester_name: Optional[str] = Field(None, description="Requester full name")
    requester_email: Optional[str] = Field(None, description="Requester email")
    owner_name: Optional[str] = Field(None, description="Owner full name")
    owner_email: Optional[str] = Field(None, description="Owner email")


class TourAvailabilityResponse(TourAvailabilityBase, UUIDMixin, TimestampMixin):
    """Tour availability response schema."""

    user_id: UUID = Field(..., description="User ID")


class TourFeedbackResponse(TourFeedbackBase, UUIDMixin, TimestampMixin):
    """Tour feedback response schema."""

    tour_id: UUID = Field(..., description="Tour ID")
    agent_notes: Optional[str] = Field(None, description="Notes from the agent/owner")

    @property
    def average_rating(self) -> Optional[float]:
        """Calculate average rating if both ratings are provided."""
        if self.property_rating and self.tour_rating:
            return (self.property_rating + self.tour_rating) / 2
        return self.property_rating or self.tour_rating


# Filter and search schemas
class TourFilters(BaseSchema):
    """Tour filtering parameters."""

    property_id: Optional[UUID] = Field(None, description="Filter by property ID")
    requester_id: Optional[UUID] = Field(None, description="Filter by requester ID")
    owner_id: Optional[UUID] = Field(None, description="Filter by owner ID")
    status: Optional[TourStatus] = Field(None, description="Filter by tour status")
    tour_type: Optional[TourType] = Field(None, description="Filter by tour type")
    date_from: Optional[datetime] = Field(
        None, description="Filter tours from this date"
    )
    date_to: Optional[datetime] = Field(
        None, description="Filter tours until this date"
    )
    upcoming_only: bool = Field(False, description="Show only upcoming tours")


class AvailabilityQuery(BaseSchema):
    """Availability query parameters."""

    user_id: UUID = Field(..., description="User ID to check availability")
    date_from: datetime = Field(..., description="Start date for availability check")
    date_to: datetime = Field(..., description="End date for availability check")
    duration_minutes: int = Field(
        60, ge=15, le=480, description="Required duration in minutes"
    )


class AvailabilitySlot(BaseSchema):
    """Available time slot."""

    date: datetime = Field(..., description="Available date and time")
    duration_minutes: int = Field(..., description="Available duration")
    timezone: str = Field(..., description="Timezone")


class AvailabilityResponse(BaseSchema):
    """Availability response."""

    user_id: UUID = Field(..., description="User ID")
    available_slots: List[AvailabilitySlot] = Field(
        ..., description="Available time slots"
    )
    timezone: str = Field(..., description="User's timezone")


# Statistics schemas
class TourStats(BaseSchema):
    """Tour statistics."""

    total_tours: int = Field(..., description="Total number of tours")
    pending_tours: int = Field(..., description="Number of pending tours")
    confirmed_tours: int = Field(..., description="Number of confirmed tours")
    completed_tours: int = Field(..., description="Number of completed tours")
    cancelled_tours: int = Field(..., description="Number of cancelled tours")
    virtual_tours: int = Field(..., description="Number of virtual tours")
    presencial_tours: int = Field(..., description="Number of presencial tours")
    average_rating: Optional[float] = Field(None, description="Average tour rating")
    completion_rate: float = Field(..., description="Tour completion rate (0-1)")


# Bulk operations schemas
class BulkTourUpdate(BaseSchema):
    """Bulk tour update schema."""

    tour_ids: List[UUID] = Field(
        ..., min_items=1, max_items=100, description="Tour IDs to update"
    )
    status: Optional[TourStatus] = Field(None, description="New status for all tours")
    owner_notes: Optional[str] = Field(
        None, max_length=1000, description="Notes to add to all tours"
    )


class BulkTourResponse(BaseSchema):
    """Bulk tour operation response."""

    updated_count: int = Field(..., description="Number of tours updated")
    failed_count: int = Field(..., description="Number of tours that failed to update")
    errors: List[str] = Field([], description="Error messages for failed updates")
