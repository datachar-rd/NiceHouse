"""Tour and appointment service."""

from datetime import datetime, time, timedelta
from typing import Any, Dict, List, Optional
from uuid import UUID

from sqlalchemy import and_, delete, func, or_, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from ..models.property import Property
from ..models.tour import Tour, TourAvailability, TourFeedback, TourStatus, TourType
from ..models.user import User
from ..schemas.tour import (
    AvailabilityQuery,
    AvailabilitySlot,
    TourAvailabilityCreate,
    TourAvailabilityUpdate,
    TourCancellation,
    TourConfirmation,
    TourFeedbackCreate,
    TourFeedbackUpdate,
    TourFilters,
    TourRequest,
    TourStats,
    TourUpdate,
)
from ..utils.exceptions import ConflictError, NotFoundError, ValidationError


class TourService:
    """Service for managing tours and appointments."""

    def __init__(self, db: Session):
        self.db = db

    # Tour CRUD operations
    async def create_tour(self, tour_data: TourRequest, requester_id: UUID) -> Tour:
        """Create a new tour request."""

        # Verify property exists and get owner
        property_obj = (
            self.db.query(Property)
            .filter(Property.id == tour_data.property_id, Property.is_deleted == False)
            .first()
        )

        if not property_obj:
            raise NotFoundError("Property not found")

        # Verify requester is not the owner
        if property_obj.owner_id == requester_id:
            raise ValidationError("Cannot request tour of your own property")

        # Check for existing pending/confirmed tours for same property and requester
        existing_tour = (
            self.db.query(Tour)
            .filter(
                Tour.property_id == tour_data.property_id,
                Tour.requester_id == requester_id,
                Tour.status.in_([TourStatus.PENDING, TourStatus.CONFIRMED]),
                Tour.is_deleted == False,
            )
            .first()
        )

        if existing_tour:
            raise ConflictError(
                "You already have a pending or confirmed tour for this property"
            )

        # Check owner availability (if they have availability settings)
        if not await self._check_owner_availability(
            property_obj.owner_id, tour_data.scheduled_at, tour_data.duration_minutes
        ):
            raise ValidationError("Owner is not available at the requested time")

        # Create tour
        tour = Tour(
            property_id=tour_data.property_id,
            requester_id=requester_id,
            owner_id=property_obj.owner_id,
            tour_type=tour_data.tour_type,
            scheduled_at=tour_data.scheduled_at,
            duration_minutes=tour_data.duration_minutes,
            requester_notes=tour_data.requester_notes,
            requester_phone=tour_data.requester_phone,
            requester_email=tour_data.requester_email,
            status=TourStatus.PENDING,
        )

        self.db.add(tour)
        self.db.commit()
        self.db.refresh(tour)

        return tour

    async def get_tour(self, tour_id: UUID, user_id: UUID) -> Optional[Tour]:
        """Get tour by ID (only if user is participant)."""

        tour = (
            self.db.query(Tour)
            .options(
                selectinload(Tour.property),
                selectinload(Tour.requester),
                selectinload(Tour.owner),
                selectinload(Tour.feedback),
            )
            .filter(
                Tour.id == tour_id,
                Tour.is_deleted == False,
                or_(Tour.requester_id == user_id, Tour.owner_id == user_id),
            )
            .first()
        )

        return tour

    async def get_tours(
        self, user_id: UUID, filters: TourFilters, skip: int = 0, limit: int = 20
    ) -> tuple[List[Tour], int]:
        """Get tours for a user with filtering."""

        query = (
            self.db.query(Tour)
            .options(
                selectinload(Tour.property),
                selectinload(Tour.requester),
                selectinload(Tour.owner),
            )
            .filter(
                Tour.is_deleted == False,
                or_(Tour.requester_id == user_id, Tour.owner_id == user_id),
            )
        )

        # Apply filters
        if filters.property_id:
            query = query.filter(Tour.property_id == filters.property_id)

        if filters.status:
            query = query.filter(Tour.status == filters.status)

        if filters.tour_type:
            query = query.filter(Tour.tour_type == filters.tour_type)

        if filters.date_from:
            query = query.filter(Tour.scheduled_at >= filters.date_from)

        if filters.date_to:
            query = query.filter(Tour.scheduled_at <= filters.date_to)

        if filters.upcoming_only:
            query = query.filter(
                Tour.scheduled_at > datetime.now(),
                Tour.status.in_([TourStatus.PENDING, TourStatus.CONFIRMED]),
            )

        # Get total count
        total = query.count()

        # Apply pagination and ordering
        tours = query.order_by(Tour.scheduled_at.desc()).offset(skip).limit(limit).all()

        return tours, total

    async def update_tour(
        self, tour_id: UUID, tour_data: TourUpdate, user_id: UUID
    ) -> Tour:
        """Update tour (only by owner)."""

        tour = (
            self.db.query(Tour)
            .filter(
                Tour.id == tour_id, Tour.owner_id == user_id, Tour.is_deleted == False
            )
            .first()
        )

        if not tour:
            raise NotFoundError(
                "Tour not found or you don't have permission to update it"
            )

        if tour.status not in [TourStatus.PENDING, TourStatus.CONFIRMED]:
            raise ValidationError("Cannot update tour in current status")

        # Update fields
        update_data = tour_data.dict(exclude_unset=True)
        for field, value in update_data.items():
            setattr(tour, field, value)

        tour.updated_at = datetime.now()

        self.db.commit()
        self.db.refresh(tour)

        return tour

    async def confirm_tour(
        self, tour_id: UUID, confirmation: TourConfirmation, user_id: UUID
    ) -> Tour:
        """Confirm a tour (only by owner)."""

        tour = (
            self.db.query(Tour)
            .filter(
                Tour.id == tour_id, Tour.owner_id == user_id, Tour.is_deleted == False
            )
            .first()
        )

        if not tour:
            raise NotFoundError(
                "Tour not found or you don't have permission to confirm it"
            )

        if tour.status != TourStatus.PENDING:
            raise ValidationError("Can only confirm pending tours")

        # Update tour
        tour.status = TourStatus.CONFIRMED
        tour.confirmed_at = datetime.now()

        if confirmation.owner_notes:
            tour.owner_notes = confirmation.owner_notes

        # Set virtual meeting details if virtual tour
        if tour.tour_type == TourType.VIRTUAL:
            if confirmation.meeting_link:
                tour.meeting_link = confirmation.meeting_link
            if confirmation.meeting_id:
                tour.meeting_id = confirmation.meeting_id
            if confirmation.meeting_password:
                tour.meeting_password = confirmation.meeting_password
            else:
                # Auto-generate virtual meeting if not provided
                from .virtual_tour_service import VirtualTourService

                virtual_service = VirtualTourService(self.db)

                # Create meeting with enhanced features
                meeting_data = await virtual_service.create_virtual_meeting(
                    tour_id,
                    tour.scheduled_at,
                    tour.duration_minutes,
                    recording_enabled=True,  # Enable recording by default
                    quality_settings={
                        "hd_video": True,
                        "chat_enabled": True,
                        "noise_suppression": True,
                        "bandwidth_optimization": True,
                    },
                )

                tour.meeting_link = meeting_data["meeting_link"]
                tour.meeting_id = meeting_data["meeting_id"]
                tour.meeting_password = meeting_data.get("meeting_password")

                # Store additional meeting metadata in tour notes
                meeting_info = {
                    "provider": meeting_data.get("provider"),
                    "room_name": meeting_data.get("room_name"),
                    "recording_enabled": meeting_data.get("recording_enabled"),
                    "quality_settings": meeting_data.get("quality_settings"),
                    "pre_meeting_checks": meeting_data.get(
                        "pre_meeting_checks", {}
                    ).get("connection_test"),
                    "fallback_options": len(meeting_data.get("fallback_options", [])),
                }

                if tour.owner_notes:
                    tour.owner_notes += f"\n\nVirtual Meeting Info: {meeting_info}"
                else:
                    tour.owner_notes = f"Virtual Meeting Info: {meeting_info}"

        self.db.commit()
        self.db.refresh(tour)

        return tour

    async def cancel_tour(
        self, tour_id: UUID, cancellation: TourCancellation, user_id: UUID
    ) -> Tour:
        """Cancel a tour (by requester or owner)."""

        tour = (
            self.db.query(Tour)
            .filter(
                Tour.id == tour_id,
                or_(Tour.requester_id == user_id, Tour.owner_id == user_id),
                Tour.is_deleted == False,
            )
            .first()
        )

        if not tour:
            raise NotFoundError(
                "Tour not found or you don't have permission to cancel it"
            )

        if tour.status not in [TourStatus.PENDING, TourStatus.CONFIRMED]:
            raise ValidationError("Cannot cancel tour in current status")

        # Update tour
        tour.status = TourStatus.CANCELLED
        tour.cancelled_at = datetime.now()
        tour.cancelled_by = user_id
        tour.cancellation_reason = cancellation.cancellation_reason

        self.db.commit()
        self.db.refresh(tour)

        return tour

    async def complete_tour(self, tour_id: UUID, user_id: UUID) -> Tour:
        """Mark tour as completed (by owner)."""

        tour = (
            self.db.query(Tour)
            .filter(
                Tour.id == tour_id, Tour.owner_id == user_id, Tour.is_deleted == False
            )
            .first()
        )

        if not tour:
            raise NotFoundError(
                "Tour not found or you don't have permission to complete it"
            )

        if tour.status != TourStatus.CONFIRMED:
            raise ValidationError("Can only complete confirmed tours")

        tour.status = TourStatus.COMPLETED
        tour.completed_at = datetime.now()

        self.db.commit()
        self.db.refresh(tour)

        return tour

    # Availability management
    async def create_availability(
        self, availability_data: TourAvailabilityCreate, user_id: UUID
    ) -> TourAvailability:
        """Create availability slot for user."""

        try:
            availability = TourAvailability(user_id=user_id, **availability_data.dict())

            self.db.add(availability)
            self.db.commit()
            self.db.refresh(availability)

            return availability

        except IntegrityError:
            self.db.rollback()
            raise ConflictError("Availability slot already exists for this time period")

    async def get_user_availability(self, user_id: UUID) -> List[TourAvailability]:
        """Get all availability slots for a user."""

        return (
            self.db.query(TourAvailability)
            .filter(
                TourAvailability.user_id == user_id,
                TourAvailability.is_deleted == False,
            )
            .order_by(TourAvailability.day_of_week, TourAvailability.start_time)
            .all()
        )

    async def update_availability(
        self,
        availability_id: UUID,
        availability_data: TourAvailabilityUpdate,
        user_id: UUID,
    ) -> TourAvailability:
        """Update availability slot."""

        availability = (
            self.db.query(TourAvailability)
            .filter(
                TourAvailability.id == availability_id,
                TourAvailability.user_id == user_id,
                TourAvailability.is_deleted == False,
            )
            .first()
        )

        if not availability:
            raise NotFoundError("Availability slot not found")

        # Update fields
        update_data = availability_data.dict(exclude_unset=True)
        for field, value in update_data.items():
            setattr(availability, field, value)

        self.db.commit()
        self.db.refresh(availability)

        return availability

    async def delete_availability(self, availability_id: UUID, user_id: UUID) -> bool:
        """Delete availability slot."""

        availability = (
            self.db.query(TourAvailability)
            .filter(
                TourAvailability.id == availability_id,
                TourAvailability.user_id == user_id,
                TourAvailability.is_deleted == False,
            )
            .first()
        )

        if not availability:
            raise NotFoundError("Availability slot not found")

        availability.soft_delete()
        self.db.commit()

        return True

    async def check_availability(
        self, query: AvailabilityQuery
    ) -> List[AvailabilitySlot]:
        """Check user availability for a date range."""

        # Get user's availability settings
        availability_slots = await self.get_user_availability(query.user_id)

        if not availability_slots:
            return []  # No availability set

        # Get existing tours in the date range
        existing_tours = (
            self.db.query(Tour)
            .filter(
                Tour.owner_id == query.user_id,
                Tour.scheduled_at >= query.date_from,
                Tour.scheduled_at <= query.date_to,
                Tour.status.in_([TourStatus.PENDING, TourStatus.CONFIRMED]),
                Tour.is_deleted == False,
            )
            .all()
        )

        # Generate available slots
        available_slots = []
        current_date = query.date_from.date()
        end_date = query.date_to.date()

        while current_date <= end_date:
            day_of_week = current_date.weekday()  # 0=Monday, 6=Sunday

            # Find availability for this day
            day_availability = [
                slot
                for slot in availability_slots
                if slot.day_of_week == day_of_week and slot.is_available
            ]

            for slot in day_availability:
                # Generate time slots for this availability window
                slot_start = datetime.combine(current_date, slot.start_time)
                slot_end = datetime.combine(current_date, slot.end_time)

                # Check if slot is in the future
                if slot_start < datetime.now():
                    continue

                # Generate available time slots within this window
                current_time = slot_start
                while (
                    current_time + timedelta(minutes=query.duration_minutes) <= slot_end
                ):
                    slot_end_time = current_time + timedelta(
                        minutes=query.duration_minutes
                    )

                    # Check if this slot conflicts with existing tours
                    conflict = any(
                        tour.scheduled_at < slot_end_time
                        and tour.scheduled_at + timedelta(minutes=tour.duration_minutes)
                        > current_time
                        for tour in existing_tours
                    )

                    if not conflict:
                        available_slots.append(
                            AvailabilitySlot(
                                date=current_time,
                                duration_minutes=query.duration_minutes,
                                timezone=slot.timezone,
                            )
                        )

                    # Move to next 30-minute slot
                    current_time += timedelta(minutes=30)

            current_date += timedelta(days=1)

        return available_slots

    # Feedback management
    async def create_feedback(
        self, tour_id: UUID, feedback_data: TourFeedbackCreate, user_id: UUID
    ) -> TourFeedback:
        """Create tour feedback (only by requester)."""

        # Verify tour exists and user is the requester
        tour = (
            self.db.query(Tour)
            .filter(
                Tour.id == tour_id,
                Tour.requester_id == user_id,
                Tour.is_deleted == False,
            )
            .first()
        )

        if not tour:
            raise NotFoundError(
                "Tour not found or you don't have permission to provide feedback"
            )

        if tour.status != TourStatus.COMPLETED:
            raise ValidationError("Can only provide feedback for completed tours")

        # Check if feedback already exists
        existing_feedback = (
            self.db.query(TourFeedback)
            .filter(TourFeedback.tour_id == tour_id, TourFeedback.is_deleted == False)
            .first()
        )

        if existing_feedback:
            raise ConflictError("Feedback already exists for this tour")

        feedback = TourFeedback(tour_id=tour_id, **feedback_data.dict())

        self.db.add(feedback)
        self.db.commit()
        self.db.refresh(feedback)

        return feedback

    async def update_feedback(
        self, feedback_id: UUID, feedback_data: TourFeedbackUpdate, user_id: UUID
    ) -> TourFeedback:
        """Update tour feedback."""

        feedback = (
            self.db.query(TourFeedback)
            .join(Tour)
            .filter(
                TourFeedback.id == feedback_id,
                or_(Tour.requester_id == user_id, Tour.owner_id == user_id),
                TourFeedback.is_deleted == False,
            )
            .first()
        )

        if not feedback:
            raise NotFoundError(
                "Feedback not found or you don't have permission to update it"
            )

        # Update fields
        update_data = feedback_data.dict(exclude_unset=True)
        for field, value in update_data.items():
            setattr(feedback, field, value)

        self.db.commit()
        self.db.refresh(feedback)

        return feedback

    # Statistics and analytics
    async def get_tour_stats(
        self,
        user_id: UUID,
        date_from: Optional[datetime] = None,
        date_to: Optional[datetime] = None,
    ) -> TourStats:
        """Get tour statistics for a user."""

        query = self.db.query(Tour).filter(
            Tour.owner_id == user_id, Tour.is_deleted == False
        )

        if date_from:
            query = query.filter(Tour.scheduled_at >= date_from)

        if date_to:
            query = query.filter(Tour.scheduled_at <= date_to)

        tours = query.all()

        if not tours:
            return TourStats(
                total_tours=0,
                pending_tours=0,
                confirmed_tours=0,
                completed_tours=0,
                cancelled_tours=0,
                virtual_tours=0,
                presencial_tours=0,
                completion_rate=0.0,
            )

        # Calculate statistics
        total_tours = len(tours)
        pending_tours = len([t for t in tours if t.status == TourStatus.PENDING])
        confirmed_tours = len([t for t in tours if t.status == TourStatus.CONFIRMED])
        completed_tours = len([t for t in tours if t.status == TourStatus.COMPLETED])
        cancelled_tours = len([t for t in tours if t.status == TourStatus.CANCELLED])
        virtual_tours = len([t for t in tours if t.tour_type == TourType.VIRTUAL])
        presencial_tours = len([t for t in tours if t.tour_type == TourType.PRESENCIAL])

        # Calculate completion rate
        scheduled_tours = confirmed_tours + completed_tours + cancelled_tours
        completion_rate = (
            completed_tours / scheduled_tours if scheduled_tours > 0 else 0.0
        )

        # Get average rating from feedback
        feedback_query = (
            self.db.query(TourFeedback)
            .join(Tour)
            .filter(Tour.owner_id == user_id, TourFeedback.is_deleted == False)
        )

        if date_from:
            feedback_query = feedback_query.filter(Tour.scheduled_at >= date_from)

        if date_to:
            feedback_query = feedback_query.filter(Tour.scheduled_at <= date_to)

        feedbacks = feedback_query.all()

        if feedbacks:
            ratings = []
            for feedback in feedbacks:
                if feedback.tour_rating:
                    ratings.append(feedback.tour_rating)

            average_rating = sum(ratings) / len(ratings) if ratings else None
        else:
            average_rating = None

        return TourStats(
            total_tours=total_tours,
            pending_tours=pending_tours,
            confirmed_tours=confirmed_tours,
            completed_tours=completed_tours,
            cancelled_tours=cancelled_tours,
            virtual_tours=virtual_tours,
            presencial_tours=presencial_tours,
            average_rating=average_rating,
            completion_rate=completion_rate,
        )

    # Helper methods
    async def _check_owner_availability(
        self, owner_id: UUID, scheduled_at: datetime, duration_minutes: int
    ) -> bool:
        """Check if owner is available at the requested time."""

        # Get owner's availability settings
        day_of_week = scheduled_at.weekday()
        scheduled_time = scheduled_at.time()

        availability = (
            self.db.query(TourAvailability)
            .filter(
                TourAvailability.user_id == owner_id,
                TourAvailability.day_of_week == day_of_week,
                TourAvailability.is_available == True,
                TourAvailability.start_time <= scheduled_time,
                TourAvailability.end_time >= scheduled_time,
                TourAvailability.is_deleted == False,
            )
            .first()
        )

        if not availability:
            return True  # No availability restrictions set, assume available

        # Check if the full duration fits within the availability window
        end_time = (
            datetime.combine(scheduled_at.date(), scheduled_time)
            + timedelta(minutes=duration_minutes)
        ).time()

        if end_time > availability.end_time:
            return False

        # Check for conflicting tours
        tour_start = scheduled_at
        tour_end = scheduled_at + timedelta(minutes=duration_minutes)

        conflicting_tour = (
            self.db.query(Tour)
            .filter(
                Tour.owner_id == owner_id,
                Tour.status.in_([TourStatus.PENDING, TourStatus.CONFIRMED]),
                Tour.scheduled_at < tour_end,
                func.date_add(
                    Tour.scheduled_at, func.interval(Tour.duration_minutes, "MINUTE")
                )
                > tour_start,
                Tour.is_deleted == False,
            )
            .first()
        )

        return conflicting_tour is None

    async def get_tours_needing_reminders(self) -> List[Tour]:
        """Get tours that need reminder notifications."""

        now = datetime.now()

        # Tours needing 24-hour reminder
        tours_24h = (
            self.db.query(Tour)
            .filter(
                Tour.status == TourStatus.CONFIRMED,
                Tour.reminder_sent_24h == False,
                Tour.scheduled_at > now,
                Tour.scheduled_at <= now + timedelta(hours=24),
                Tour.is_deleted == False,
            )
            .all()
        )

        # Tours needing 2-hour reminder
        tours_2h = (
            self.db.query(Tour)
            .filter(
                Tour.status == TourStatus.CONFIRMED,
                Tour.reminder_sent_2h == False,
                Tour.scheduled_at > now,
                Tour.scheduled_at <= now + timedelta(hours=2),
                Tour.is_deleted == False,
            )
            .all()
        )

        return tours_24h + tours_2h

    async def mark_reminder_sent(self, tour_id: UUID, reminder_type: str) -> bool:
        """Mark reminder as sent for a tour."""

        tour = (
            self.db.query(Tour)
            .filter(Tour.id == tour_id, Tour.is_deleted == False)
            .first()
        )

        if not tour:
            return False

        if reminder_type == "24h":
            tour.reminder_sent_24h = True
        elif reminder_type == "2h":
            tour.reminder_sent_2h = True
        else:
            return False

        self.db.commit()
        return True

    async def check_virtual_tour_readiness(
        self, tour_id: UUID, user_id: UUID
    ) -> Dict[str, Any]:
        """Check if virtual tour is ready and provide quality recommendations."""

        tour = (
            self.db.query(Tour)
            .filter(
                Tour.id == tour_id,
                or_(Tour.requester_id == user_id, Tour.owner_id == user_id),
                Tour.is_deleted == False,
            )
            .first()
        )

        if not tour:
            raise NotFoundError(
                "Tour not found or you don't have permission to access it"
            )

        if tour.tour_type != TourType.VIRTUAL:
            raise ValidationError("This is not a virtual tour")

        if tour.status != TourStatus.CONFIRMED:
            raise ValidationError("Tour must be confirmed to check readiness")

        # Check if meeting link exists
        if not tour.meeting_link:
            return {
                "ready": False,
                "error": "No meeting link available",
                "action_required": "Contact support to generate meeting link",
            }

        # Test connection quality
        from .virtual_tour_service import VirtualTourService

        virtual_service = VirtualTourService(self.db)

        quality_data = await virtual_service.test_connection_quality()

        # Determine readiness based on quality
        quality_score = quality_data.get("quality_score", 0)

        readiness_data = {
            "ready": quality_score >= 40,  # Minimum threshold for virtual tours
            "quality_score": quality_score,
            "quality_rating": quality_data.get("quality_rating"),
            "meeting_link": tour.meeting_link,
            "meeting_password": tour.meeting_password,
            "scheduled_at": tour.scheduled_at.isoformat(),
            "duration_minutes": tour.duration_minutes,
            "recommendations": quality_data.get("recommendations", []),
            "device_compatibility": quality_data.get("device_compatibility", {}),
            "network_info": quality_data.get("network_info", {}),
            "pre_meeting_checklist": [
                {
                    "item": "Test camera and microphone",
                    "completed": quality_data.get("device_compatibility", {}).get(
                        "camera", False
                    )
                    and quality_data.get("device_compatibility", {}).get(
                        "microphone", False
                    ),
                    "url": f"{tour.meeting_link}/test-devices",
                },
                {
                    "item": "Check internet connection",
                    "completed": quality_score >= 60,
                    "url": f"{tour.meeting_link}/test-connection",
                },
                {
                    "item": "Close unnecessary applications",
                    "completed": False,
                    "description": "Close other video calls, streaming, or bandwidth-heavy applications",
                },
                {
                    "item": "Find a quiet location",
                    "completed": False,
                    "description": "Choose a quiet space with good lighting for the tour",
                },
            ],
        }

        # Add fallback options if quality is poor
        if quality_score < 60:
            readiness_data["fallback_options"] = [
                {
                    "type": "audio_only",
                    "description": "Switch to audio-only mode during the call",
                    "instructions": "Click the video button to turn off your camera",
                },
                {
                    "type": "phone_dial_in",
                    "description": "Join by phone if internet connection is unstable",
                    "phone_numbers": ["+1 829 956 7488", "+1 646 558 8656"],
                },
                {
                    "type": "reschedule",
                    "description": "Reschedule for a time when you have better internet",
                    "contact": "Contact the property owner to reschedule",
                },
            ]

        return readiness_data

    async def handle_virtual_tour_issues(
        self, tour_id: UUID, issue_type: str, user_id: UUID
    ) -> Dict[str, Any]:
        """Handle common virtual tour technical issues."""

        tour = (
            self.db.query(Tour)
            .filter(
                Tour.id == tour_id,
                or_(Tour.requester_id == user_id, Tour.owner_id == user_id),
                Tour.is_deleted == False,
            )
            .first()
        )

        if not tour:
            raise NotFoundError("Tour not found")

        issue_handlers = {
            "connection_failed": self._handle_connection_failed,
            "audio_issues": self._handle_audio_issues,
            "video_issues": self._handle_video_issues,
            "meeting_not_starting": self._handle_meeting_not_starting,
            "poor_quality": self._handle_poor_quality,
            "browser_compatibility": self._handle_browser_compatibility,
        }

        handler = issue_handlers.get(issue_type)
        if not handler:
            return {
                "error": f"Unknown issue type: {issue_type}",
                "general_support": "Please contact support for assistance",
            }

        return await handler(tour)

    async def _handle_connection_failed(self, tour: Tour) -> Dict[str, Any]:
        """Handle connection failure issues."""

        return {
            "issue": "connection_failed",
            "solutions": [
                {
                    "step": 1,
                    "action": "Check internet connection",
                    "description": "Ensure you have a stable internet connection",
                },
                {
                    "step": 2,
                    "action": "Refresh the page",
                    "description": "Close and reopen the meeting link",
                },
                {
                    "step": 3,
                    "action": "Try a different browser",
                    "description": "Use Chrome, Firefox, or Safari for best compatibility",
                },
                {
                    "step": 4,
                    "action": "Use phone dial-in",
                    "description": "Call +1 829 956 7488 and use meeting ID",
                    "meeting_id": tour.meeting_id,
                },
            ],
            "emergency_contact": "If issues persist, contact the property owner directly",
        }

    async def _handle_audio_issues(self, tour: Tour) -> Dict[str, Any]:
        """Handle audio-related issues."""

        return {
            "issue": "audio_issues",
            "solutions": [
                {
                    "step": 1,
                    "action": "Check microphone permissions",
                    "description": "Allow the browser to access your microphone",
                },
                {
                    "step": 2,
                    "action": "Test microphone",
                    "description": "Use the browser microphone test feature",
                },
                {
                    "step": 3,
                    "action": "Check volume levels",
                    "description": "Ensure microphone and speaker volumes are adequate",
                },
                {
                    "step": 4,
                    "action": "Use headphones",
                    "description": "Headphones can reduce echo and improve audio quality",
                },
            ],
            "test_url": f"{tour.meeting_link}/test-audio",
        }

    async def _handle_video_issues(self, tour: Tour) -> Dict[str, Any]:
        """Handle video-related issues."""

        return {
            "issue": "video_issues",
            "solutions": [
                {
                    "step": 1,
                    "action": "Check camera permissions",
                    "description": "Allow the browser to access your camera",
                },
                {
                    "step": 2,
                    "action": "Close other applications",
                    "description": "Close other apps that might be using the camera",
                },
                {
                    "step": 3,
                    "action": "Improve lighting",
                    "description": "Ensure you have good lighting for better video quality",
                },
                {
                    "step": 4,
                    "action": "Switch to audio-only",
                    "description": "Continue the tour with audio only if video fails",
                },
            ],
            "test_url": f"{tour.meeting_link}/test-video",
        }

    async def _handle_meeting_not_starting(self, tour: Tour) -> Dict[str, Any]:
        """Handle meeting not starting issues."""

        return {
            "issue": "meeting_not_starting",
            "solutions": [
                {
                    "step": 1,
                    "action": "Wait for the host",
                    "description": "The property owner may need to start the meeting first",
                },
                {
                    "step": 2,
                    "action": "Check the time",
                    "description": f'Meeting is scheduled for {tour.scheduled_at.strftime("%Y-%m-%d %H:%M")}',
                },
                {
                    "step": 3,
                    "action": "Verify meeting link",
                    "description": "Ensure you are using the correct meeting link",
                },
                {
                    "step": 4,
                    "action": "Contact property owner",
                    "description": "Reach out if the meeting does not start within 10 minutes",
                },
            ],
            "meeting_link": tour.meeting_link,
            "meeting_password": tour.meeting_password,
        }

    async def _handle_poor_quality(self, tour: Tour) -> Dict[str, Any]:
        """Handle poor video/audio quality issues."""

        return {
            "issue": "poor_quality",
            "solutions": [
                {
                    "step": 1,
                    "action": "Check internet speed",
                    "description": "Ensure you have at least 2 Mbps for good quality",
                },
                {
                    "step": 2,
                    "action": "Close other applications",
                    "description": "Close streaming, downloads, or other bandwidth-heavy apps",
                },
                {
                    "step": 3,
                    "action": "Move closer to router",
                    "description": "Get closer to your WiFi router for better signal",
                },
                {
                    "step": 4,
                    "action": "Switch to audio-only",
                    "description": "Turn off video to improve audio quality",
                },
            ],
            "speed_test_url": "https://fast.com",
        }

    async def _handle_browser_compatibility(self, tour: Tour) -> Dict[str, Any]:
        """Handle browser compatibility issues."""

        return {
            "issue": "browser_compatibility",
            "solutions": [
                {
                    "step": 1,
                    "action": "Use supported browser",
                    "description": "Chrome, Firefox, Safari, or Edge work best",
                },
                {
                    "step": 2,
                    "action": "Update browser",
                    "description": "Ensure you have the latest browser version",
                },
                {
                    "step": 3,
                    "action": "Enable JavaScript",
                    "description": "Make sure JavaScript is enabled in browser settings",
                },
                {
                    "step": 4,
                    "action": "Clear browser cache",
                    "description": "Clear cache and cookies, then try again",
                },
            ],
            "supported_browsers": [
                "Chrome 74+",
                "Firefox 60+",
                "Safari 12+",
                "Edge 79+",
            ],
        }
