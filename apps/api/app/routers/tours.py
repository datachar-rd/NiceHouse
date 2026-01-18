"""Tour and appointment management endpoints."""

import logging
from datetime import datetime
from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from ..auth.dependencies import get_current_active_user
from ..database import get_db
from ..models.user import User
from ..schemas.common import PaginatedResponse, PaginationParams, SuccessResponse
from ..schemas.tour import (
    AvailabilityQuery,
    AvailabilityResponse,
    TourAvailabilityCreate,
    TourAvailabilityResponse,
    TourAvailabilityUpdate,
    TourCancellation,
    TourConfirmation,
    TourFeedbackCreate,
    TourFeedbackResponse,
    TourFeedbackUpdate,
    TourFilters,
    TourRequest,
    TourResponse,
    TourStats,
    TourUpdate,
    TourWithDetails,
)
from ..services.tour_service import TourService
from ..utils.exceptions import ConflictError, NotFoundError, ValidationError

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/tours", tags=["Tours"])


# Tour management endpoints
@router.post(
    "/",
    response_model=TourResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Request a tour",
)
async def request_tour(
    tour_data: TourRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """
    Request a tour for a property.

    Creates a new tour request that will be sent to the property owner for confirmation.
    The tour can be either presencial (in-person) or virtual.

    - **property_id**: ID of the property to tour
    - **tour_type**: Type of tour (presencial or virtual)
    - **scheduled_at**: Requested date and time for the tour
    - **duration_minutes**: Requested duration (default 60 minutes)
    - **requester_notes**: Optional notes from the requester
    - **requester_phone**: Contact phone number
    - **requester_email**: Contact email address
    """
    try:
        tour_service = TourService(db)
        tour = await tour_service.create_tour(tour_data, current_user.id)

        logger.info(
            f"Tour requested: {tour.id} for property {tour.property_id} by user {current_user.id}"
        )

        return tour

    except ValidationError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except ConflictError as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e))
    except NotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


@router.get(
    "/", response_model=PaginatedResponse[TourWithDetails], summary="Get user's tours"
)
async def get_tours(
    filters: TourFilters = Depends(),
    pagination: PaginationParams = Depends(),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """
    Get tours for the current user.

    Returns both tours requested by the user and tours for properties owned by the user.
    Supports filtering by status, type, date range, and other criteria.
    """
    try:
        tour_service = TourService(db)
        tours, total = await tour_service.get_tours(
            current_user.id, filters, pagination.offset, pagination.size
        )

        return PaginatedResponse.create(
            data=tours, total=total, page=pagination.page, size=pagination.size
        )

    except Exception as e:
        logger.error(f"Error getting tours for user {current_user.id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error",
        )


@router.get("/{tour_id}", response_model=TourWithDetails, summary="Get tour details")
async def get_tour(
    tour_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """
    Get detailed information about a specific tour.

    Only accessible by the tour requester or property owner.
    """
    try:
        tour_service = TourService(db)
        tour = await tour_service.get_tour(tour_id, current_user.id)

        if not tour:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Tour not found"
            )

        return tour

    except Exception as e:
        logger.error(f"Error getting tour {tour_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error",
        )


@router.patch("/{tour_id}", response_model=TourResponse, summary="Update tour")
async def update_tour(
    tour_id: UUID,
    tour_data: TourUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """
    Update tour details.

    Only the property owner can update tour details.
    Can update scheduling, notes, and virtual meeting information.
    """
    try:
        tour_service = TourService(db)
        tour = await tour_service.update_tour(tour_id, tour_data, current_user.id)

        logger.info(f"Tour updated: {tour_id} by user {current_user.id}")

        return tour

    except NotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except ValidationError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.post("/{tour_id}/confirm", response_model=TourResponse, summary="Confirm tour")
async def confirm_tour(
    tour_id: UUID,
    confirmation: TourConfirmation,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """
    Confirm a pending tour.

    Only the property owner can confirm tours.
    For virtual tours, meeting details should be provided.
    """
    try:
        tour_service = TourService(db)
        tour = await tour_service.confirm_tour(tour_id, confirmation, current_user.id)

        logger.info(f"Tour confirmed: {tour_id} by user {current_user.id}")

        return tour

    except NotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except ValidationError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.post("/{tour_id}/cancel", response_model=TourResponse, summary="Cancel tour")
async def cancel_tour(
    tour_id: UUID,
    cancellation: TourCancellation,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """
    Cancel a tour.

    Both the requester and property owner can cancel tours.
    A cancellation reason is required.
    """
    try:
        tour_service = TourService(db)
        tour = await tour_service.cancel_tour(tour_id, cancellation, current_user.id)

        logger.info(f"Tour cancelled: {tour_id} by user {current_user.id}")

        return tour

    except NotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except ValidationError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.post(
    "/{tour_id}/complete", response_model=TourResponse, summary="Mark tour as completed"
)
async def complete_tour(
    tour_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """
    Mark a tour as completed.

    Only the property owner can mark tours as completed.
    This enables the requester to provide feedback.
    """
    try:
        tour_service = TourService(db)
        tour = await tour_service.complete_tour(tour_id, current_user.id)

        logger.info(f"Tour completed: {tour_id} by user {current_user.id}")

        return tour

    except NotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except ValidationError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


# Availability management endpoints
@router.post(
    "/availability",
    response_model=TourAvailabilityResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create availability slot",
)
async def create_availability(
    availability_data: TourAvailabilityCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """
    Create an availability slot for tour scheduling.

    Property owners can set their availability preferences to help with tour scheduling.
    """
    try:
        tour_service = TourService(db)
        availability = await tour_service.create_availability(
            availability_data, current_user.id
        )

        logger.info(f"Availability created for user {current_user.id}")

        return availability

    except ConflictError as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e))


@router.get(
    "/availability",
    response_model=List[TourAvailabilityResponse],
    summary="Get user availability",
)
async def get_availability(
    db: Session = Depends(get_db), current_user: User = Depends(get_current_active_user)
):
    """
    Get all availability slots for the current user.
    """
    try:
        tour_service = TourService(db)
        availability = await tour_service.get_user_availability(current_user.id)

        return availability

    except Exception as e:
        logger.error(f"Error getting availability for user {current_user.id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error",
        )


@router.patch(
    "/availability/{availability_id}",
    response_model=TourAvailabilityResponse,
    summary="Update availability slot",
)
async def update_availability(
    availability_id: UUID,
    availability_data: TourAvailabilityUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """
    Update an availability slot.
    """
    try:
        tour_service = TourService(db)
        availability = await tour_service.update_availability(
            availability_id, availability_data, current_user.id
        )

        logger.info(
            f"Availability updated: {availability_id} by user {current_user.id}"
        )

        return availability

    except NotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


@router.delete(
    "/availability/{availability_id}",
    response_model=SuccessResponse,
    summary="Delete availability slot",
)
async def delete_availability(
    availability_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """
    Delete an availability slot.
    """
    try:
        tour_service = TourService(db)
        success = await tour_service.delete_availability(
            availability_id, current_user.id
        )

        if success:
            logger.info(
                f"Availability deleted: {availability_id} by user {current_user.id}"
            )
            return SuccessResponse(message="Availability slot deleted successfully")
        else:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Availability slot not found",
            )

    except NotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


@router.post(
    "/availability/check",
    response_model=AvailabilityResponse,
    summary="Check availability",
)
async def check_availability(
    query: AvailabilityQuery,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """
    Check availability for a user in a specific date range.

    Returns available time slots that can be used for tour scheduling.
    """
    try:
        tour_service = TourService(db)
        available_slots = await tour_service.check_availability(query)

        return AvailabilityResponse(
            user_id=query.user_id,
            available_slots=available_slots,
            timezone="America/Santo_Domingo",  # Default Dominican timezone
        )

    except Exception as e:
        logger.error(f"Error checking availability: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error",
        )


# Feedback endpoints
@router.post(
    "/{tour_id}/feedback",
    response_model=TourFeedbackResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create tour feedback",
)
async def create_feedback(
    tour_id: UUID,
    feedback_data: TourFeedbackCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """
    Provide feedback for a completed tour.

    Only the tour requester can provide feedback, and only for completed tours.
    """
    try:
        tour_service = TourService(db)
        feedback = await tour_service.create_feedback(
            tour_id, feedback_data, current_user.id
        )

        logger.info(f"Feedback created for tour {tour_id} by user {current_user.id}")

        return feedback

    except NotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except ValidationError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except ConflictError as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e))


@router.patch(
    "/feedback/{feedback_id}",
    response_model=TourFeedbackResponse,
    summary="Update tour feedback",
)
async def update_feedback(
    feedback_id: UUID,
    feedback_data: TourFeedbackUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """
    Update tour feedback.

    Both the requester and property owner can update feedback (different fields).
    """
    try:
        tour_service = TourService(db)
        feedback = await tour_service.update_feedback(
            feedback_id, feedback_data, current_user.id
        )

        logger.info(f"Feedback updated: {feedback_id} by user {current_user.id}")

        return feedback

    except NotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


# Statistics endpoints
@router.get("/stats", response_model=TourStats, summary="Get tour statistics")
async def get_tour_stats(
    date_from: Optional[datetime] = Query(
        None, description="Start date for statistics"
    ),
    date_to: Optional[datetime] = Query(None, description="End date for statistics"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """
    Get tour statistics for the current user.

    Returns statistics about tours for properties owned by the user.
    """
    try:
        tour_service = TourService(db)
        stats = await tour_service.get_tour_stats(current_user.id, date_from, date_to)

        return stats

    except Exception as e:
        logger.error(f"Error getting tour stats for user {current_user.id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error",
        )


# Admin/system endpoints (for background tasks)
@router.get(
    "/system/reminders",
    response_model=List[TourResponse],
    summary="Get tours needing reminders",
)
async def get_tours_needing_reminders(
    db: Session = Depends(get_db), current_user: User = Depends(get_current_active_user)
):
    """
    Get tours that need reminder notifications.

    This endpoint is intended for system/admin use to process reminder notifications.
    """
    # TODO: Add admin permission check
    try:
        tour_service = TourService(db)
        tours = await tour_service.get_tours_needing_reminders()

        return tours

    except Exception as e:
        logger.error(f"Error getting tours needing reminders: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error",
        )


@router.post(
    "/system/reminders/{tour_id}/mark-sent",
    response_model=SuccessResponse,
    summary="Mark reminder as sent",
)
async def mark_reminder_sent(
    tour_id: UUID,
    reminder_type: str = Query(
        ..., pattern="^(24h|2h)$", description="Type of reminder (24h or 2h)"
    ),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """
    Mark a reminder as sent for a tour.

    This endpoint is intended for system/admin use after sending reminder notifications.
    """
    # TODO: Add admin permission check
    try:
        tour_service = TourService(db)
        success = await tour_service.mark_reminder_sent(tour_id, reminder_type)

        if success:
            return SuccessResponse(message=f"Reminder {reminder_type} marked as sent")
        else:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Tour not found"
            )

    except Exception as e:
        logger.error(f"Error marking reminder as sent: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error",
        )


# Virtual tour specific endpoints
@router.get(
    "/{tour_id}/virtual/readiness",
    response_model=dict,
    summary="Check virtual tour readiness",
)
async def check_virtual_tour_readiness(
    tour_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """
    Check if a virtual tour is ready and provide quality recommendations.

    This endpoint tests connection quality, verifies meeting setup, and provides
    a pre-meeting checklist to ensure the best virtual tour experience.

    - **tour_id**: ID of the virtual tour to check
    """
    try:
        tour_service = TourService(db)
        readiness_data = await tour_service.check_virtual_tour_readiness(
            tour_id, current_user.id
        )

        logger.info(
            f"Virtual tour readiness checked for tour {tour_id} by user {current_user.id}"
        )
        return readiness_data

    except NotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except ValidationError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        logger.error(f"Error checking virtual tour readiness: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error",
        )


@router.post(
    "/{tour_id}/virtual/issues",
    response_model=dict,
    summary="Handle virtual tour issues",
)
async def handle_virtual_tour_issues(
    tour_id: UUID,
    issue_type: str = Query(
        ...,
        description="Type of issue (connection_failed, audio_issues, video_issues, meeting_not_starting, poor_quality, browser_compatibility)",
    ),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """
    Get troubleshooting help for common virtual tour technical issues.

    Provides step-by-step solutions for various technical problems that may
    occur during virtual tours.

    - **tour_id**: ID of the virtual tour having issues
    - **issue_type**: Type of technical issue being experienced
    """
    try:
        tour_service = TourService(db)
        issue_help = await tour_service.handle_virtual_tour_issues(
            tour_id, issue_type, current_user.id
        )

        logger.info(
            f"Virtual tour issue help provided for tour {tour_id}, issue: {issue_type}"
        )
        return issue_help

    except NotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except ValidationError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        logger.error(f"Error handling virtual tour issues: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error",
        )
