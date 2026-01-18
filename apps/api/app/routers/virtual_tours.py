"""Virtual tour management endpoints."""

import logging
from datetime import datetime
from typing import Any, Dict, List
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from ..auth.dependencies import get_current_active_user
from ..database import get_db
from ..models.user import User
from ..schemas.common import SuccessResponse
from ..services.virtual_tour_service import VirtualTourService
from ..utils.exceptions import ServiceError, ValidationError

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/virtual-tours", tags=["Virtual Tours"])


@router.get(
    "/providers", response_model=List[Dict[str, Any]], summary="Get supported providers"
)
async def get_supported_providers(
    current_user: User = Depends(get_current_active_user),
):
    """
    Get list of supported virtual tour providers.

    Returns information about available video conferencing providers
    that can be used for virtual tours.
    """
    try:
        virtual_service = VirtualTourService()
        providers = virtual_service.get_supported_providers()

        return providers

    except Exception as e:
        logger.error(f"Error getting virtual tour providers: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error",
        )


@router.post(
    "/meetings", response_model=Dict[str, Any], summary="Create virtual meeting"
)
async def create_virtual_meeting(
    tour_id: UUID,
    scheduled_at: datetime,
    duration_minutes: int = 60,
    provider: str = "jitsi",
    recording_enabled: bool = True,
    quality_settings: Dict[str, Any] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """
    Create a virtual meeting for a tour with enhanced features.

    - **tour_id**: ID of the tour
    - **scheduled_at**: When the meeting is scheduled
    - **duration_minutes**: Duration of the meeting
    - **provider**: Video conferencing provider (jitsi, zoom)
    - **recording_enabled**: Enable meeting recording
    - **quality_settings**: Video quality and feature settings
    """
    try:
        virtual_service = VirtualTourService(db)
        meeting_data = await virtual_service.create_virtual_meeting(
            tour_id,
            scheduled_at,
            duration_minutes,
            provider,
            recording_enabled,
            quality_settings,
        )

        logger.info(
            f"Virtual meeting created for tour {tour_id} by user {current_user.id}"
        )

        return meeting_data

    except ValidationError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except ServiceError as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e)
        )


@router.patch(
    "/meetings", response_model=Dict[str, Any], summary="Update virtual meeting"
)
async def update_virtual_meeting(
    meeting_data: Dict[str, Any],
    scheduled_at: datetime = None,
    duration_minutes: int = None,
    current_user: User = Depends(get_current_active_user),
):
    """
    Update an existing virtual meeting.

    - **meeting_data**: Current meeting data
    - **scheduled_at**: New scheduled time (optional)
    - **duration_minutes**: New duration (optional)
    """
    try:
        virtual_service = VirtualTourService()
        updated_data = await virtual_service.update_virtual_meeting(
            meeting_data, scheduled_at, duration_minutes
        )

        logger.info(f"Virtual meeting updated by user {current_user.id}")

        return updated_data

    except ValidationError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except ServiceError as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e)
        )


@router.delete(
    "/meetings", response_model=SuccessResponse, summary="Delete virtual meeting"
)
async def delete_virtual_meeting(
    meeting_data: Dict[str, Any], current_user: User = Depends(get_current_active_user)
):
    """
    Delete a virtual meeting.

    - **meeting_data**: Meeting data to delete
    """
    try:
        virtual_service = VirtualTourService()
        success = await virtual_service.delete_virtual_meeting(meeting_data)

        if success:
            logger.info(f"Virtual meeting deleted by user {current_user.id}")
            return SuccessResponse(message="Virtual meeting deleted successfully")
        else:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to delete meeting",
            )

    except Exception as e:
        logger.error(f"Error deleting virtual meeting: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error",
        )


@router.get(
    "/meetings/status", response_model=Dict[str, Any], summary="Get meeting status"
)
async def get_meeting_status(
    meeting_data: Dict[str, Any], current_user: User = Depends(get_current_active_user)
):
    """
    Get the status of a virtual meeting.

    - **meeting_data**: Meeting data to check
    """
    try:
        virtual_service = VirtualTourService()
        status_data = await virtual_service.get_meeting_status(meeting_data)

        return status_data

    except Exception as e:
        logger.error(f"Error getting meeting status: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error",
        )


@router.get(
    "/meetings/recording",
    response_model=Dict[str, Any],
    summary="Get meeting recording",
)
async def get_meeting_recording(
    meeting_data: Dict[str, Any], current_user: User = Depends(get_current_active_user)
):
    """
    Get recording URL for a virtual meeting if available.

    - **meeting_data**: Meeting data
    """
    try:
        virtual_service = VirtualTourService()
        recording_url = await virtual_service.generate_meeting_recording_url(
            meeting_data
        )

        return {"recording_url": recording_url, "available": recording_url is not None}

    except Exception as e:
        logger.error(f"Error getting meeting recording: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error",
        )


@router.post(
    "/meetings/reminders",
    response_model=SuccessResponse,
    summary="Send meeting reminders",
)
async def send_meeting_reminders(
    meeting_data: Dict[str, Any],
    participants: List[Dict[str, str]],
    reminder_type: str = "24h",
    current_user: User = Depends(get_current_active_user),
):
    """
    Send meeting reminders to participants.

    - **meeting_data**: Meeting data
    - **participants**: List of participants with email/phone
    - **reminder_type**: Type of reminder (24h, 2h, 30m)
    """
    try:
        virtual_service = VirtualTourService()
        success = await virtual_service.send_meeting_reminders(
            meeting_data, participants, reminder_type
        )

        if success:
            return SuccessResponse(message="Meeting reminders sent successfully")
        else:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to send reminders",
            )

    except Exception as e:
        logger.error(f"Error sending meeting reminders: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error",
        )


@router.post(
    "/meetings/recording/start",
    response_model=Dict[str, Any],
    summary="Start meeting recording",
)
async def start_meeting_recording(
    meeting_data: Dict[str, Any], current_user: User = Depends(get_current_active_user)
):
    """
    Start recording a virtual tour meeting.

    - **meeting_data**: Meeting data
    """
    try:
        virtual_service = VirtualTourService()
        recording_data = await virtual_service.start_recording(meeting_data)

        logger.info(
            f"Recording started for meeting {meeting_data.get('meeting_id')} by user {current_user.id}"
        )

        return recording_data

    except ValidationError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except ServiceError as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e)
        )


@router.post(
    "/meetings/recording/stop",
    response_model=Dict[str, Any],
    summary="Stop meeting recording",
)
async def stop_meeting_recording(
    meeting_data: Dict[str, Any], current_user: User = Depends(get_current_active_user)
):
    """
    Stop recording a virtual tour meeting.

    - **meeting_data**: Meeting data
    """
    try:
        virtual_service = VirtualTourService()
        recording_data = await virtual_service.stop_recording(meeting_data)

        logger.info(
            f"Recording stopped for meeting {meeting_data.get('meeting_id')} by user {current_user.id}"
        )

        return recording_data

    except ValidationError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except ServiceError as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e)
        )


@router.get(
    "/meetings/recording/status",
    response_model=Dict[str, Any],
    summary="Get recording status",
)
async def get_recording_status(
    meeting_data: Dict[str, Any], current_user: User = Depends(get_current_active_user)
):
    """
    Get recording status and available recordings.

    - **meeting_data**: Meeting data
    """
    try:
        virtual_service = VirtualTourService()
        status_data = await virtual_service.get_recording_status(meeting_data)

        return status_data

    except Exception as e:
        logger.error(f"Error getting recording status: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error",
        )


@router.post(
    "/meetings/recording/share",
    response_model=Dict[str, Any],
    summary="Share meeting recording",
)
async def share_meeting_recording(
    meeting_data: Dict[str, Any],
    recipients: List[str],
    expiry_days: int = 30,
    current_user: User = Depends(get_current_active_user),
):
    """
    Share meeting recording with specified recipients.

    - **meeting_data**: Meeting data
    - **recipients**: List of email addresses to share with
    - **expiry_days**: Number of days until sharing link expires
    """
    try:
        virtual_service = VirtualTourService()
        sharing_data = await virtual_service.share_recording(
            meeting_data, recipients, expiry_days
        )

        logger.info(
            f"Recording shared with {len(recipients)} recipients by user {current_user.id}"
        )

        return sharing_data

    except ValidationError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except ServiceError as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e)
        )


@router.get(
    "/connection/test", response_model=Dict[str, Any], summary="Test connection quality"
)
async def test_connection_quality(
    user_ip: str = None, current_user: User = Depends(get_current_active_user)
):
    """
    Test connection quality for virtual tours.

    - **user_ip**: User's IP address for location-based testing (optional)
    """
    try:
        virtual_service = VirtualTourService()
        quality_data = await virtual_service.test_connection_quality(user_ip)

        return quality_data

    except Exception as e:
        logger.error(f"Connection quality test failed: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error",
        )


@router.get(
    "/meetings/analytics",
    response_model=Dict[str, Any],
    summary="Get meeting analytics",
)
async def get_meeting_analytics(
    meeting_data: Dict[str, Any], current_user: User = Depends(get_current_active_user)
):
    """
    Get analytics for a virtual tour meeting.

    - **meeting_data**: Meeting data
    """
    try:
        virtual_service = VirtualTourService()
        analytics_data = await virtual_service.get_meeting_analytics(meeting_data)

        return analytics_data

    except Exception as e:
        logger.error(f"Error getting meeting analytics: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error",
        )
