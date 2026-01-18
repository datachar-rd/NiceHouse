"""API endpoints for enhanced push notification service."""

import logging
from datetime import datetime
from typing import Any, Dict, List, Optional
from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from ..auth.dependencies import get_admin_user, get_current_user
from ..database import get_db
from ..models.notification import NotificationCategory, NotificationPriority
from ..models.user import User
from ..services.push_notification_service import (
    NotificationTarget,
    PersonalizationConfig,
    PersonalizationLevel,
    SchedulingConfig,
    TargetingCriteria,
    push_notification_service,
)
from ..tasks.push_notifications import (
    analyze_push_performance,
    optimize_notification_timing,
    segment_users_for_targeting,
    send_personalized_campaign,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/push-notifications", tags=["Push Notifications"])


# Pydantic models for request/response
class TargetingConfigRequest(BaseModel):
    """Request model for targeting configuration."""

    criteria: TargetingCriteria
    filters: Dict[str, Any] = Field(default_factory=dict)
    max_recipients: Optional[int] = None
    exclude_user_ids: List[str] = Field(default_factory=list)


class PersonalizationConfigRequest(BaseModel):
    """Request model for personalization configuration."""

    level: PersonalizationLevel
    use_user_name: bool = True
    use_location: bool = True
    use_preferences: bool = True
    use_behavior: bool = False
    custom_variables: Optional[Dict[str, Any]] = None


class SchedulingConfigRequest(BaseModel):
    """Request model for scheduling configuration."""

    respect_quiet_hours: bool = True
    optimize_for_timezone: bool = True
    optimize_for_engagement: bool = True
    max_delay_hours: int = 24
    fallback_time: Optional[str] = "09:00"


class CampaignRequest(BaseModel):
    """Request model for push notification campaign."""

    title_template: str = Field(..., min_length=1, max_length=200)
    body_template: str = Field(..., min_length=1, max_length=500)
    targeting: TargetingConfigRequest
    personalization: PersonalizationConfigRequest
    scheduling: SchedulingConfigRequest
    category: NotificationCategory = NotificationCategory.SYSTEM_UPDATE
    priority: NotificationPriority = NotificationPriority.NORMAL
    action_url: Optional[str] = None
    image_url: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None


class DeviceRegistrationRequest(BaseModel):
    """Request model for device registration."""

    device_token: str = Field(..., min_length=1)
    device_type: str = Field(..., pattern="^(ios|android|web)$")
    device_id: Optional[str] = None
    app_version: Optional[str] = None


class NotificationInteractionRequest(BaseModel):
    """Request model for tracking notification interactions."""

    interaction_type: str = Field(..., pattern="^(opened|clicked|dismissed)$")
    metadata: Optional[Dict[str, Any]] = None


@router.post("/campaigns", response_model=Dict[str, Any])
async def create_campaign(
    campaign: CampaignRequest,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_admin_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Create and send a personalized push notification campaign.

    Requires admin privileges.
    """
    try:
        # Convert request models to service objects
        targeting_config = {
            "criteria": campaign.targeting.criteria.value,
            "filters": campaign.targeting.filters,
            "max_recipients": campaign.targeting.max_recipients,
            "exclude_user_ids": campaign.targeting.exclude_user_ids,
        }

        personalization_config = {
            "level": campaign.personalization.level.value,
            "use_user_name": campaign.personalization.use_user_name,
            "use_location": campaign.personalization.use_location,
            "use_preferences": campaign.personalization.use_preferences,
            "use_behavior": campaign.personalization.use_behavior,
            "custom_variables": campaign.personalization.custom_variables,
        }

        scheduling_config = {
            "respect_quiet_hours": campaign.scheduling.respect_quiet_hours,
            "optimize_for_timezone": campaign.scheduling.optimize_for_timezone,
            "optimize_for_engagement": campaign.scheduling.optimize_for_engagement,
            "max_delay_hours": campaign.scheduling.max_delay_hours,
            "fallback_time": campaign.scheduling.fallback_time,
        }

        # Add campaign metadata
        metadata = campaign.metadata or {}
        metadata.update(
            {
                "created_by": str(current_user.id),
                "created_by_email": current_user.email,
                "created_at": datetime.utcnow().isoformat(),
            }
        )

        # Send campaign asynchronously
        task = send_personalized_campaign.delay(
            title_template=campaign.title_template,
            body_template=campaign.body_template,
            targeting_config=targeting_config,
            personalization_config=personalization_config,
            scheduling_config=scheduling_config,
            category=campaign.category.value,
            priority=campaign.priority.value,
            action_url=campaign.action_url,
            image_url=campaign.image_url,
            metadata=metadata,
        )

        logger.info(
            f"Push notification campaign created by {current_user.email}, task ID: {task.id}"
        )

        return {
            "success": True,
            "message": "Campaign created and queued for processing",
            "task_id": task.id,
            "estimated_processing_time": "1-5 minutes",
        }

    except Exception as e:
        logger.error(f"Failed to create push notification campaign: {e}")
        raise HTTPException(
            status_code=500, detail=f"Failed to create campaign: {str(e)}"
        )


@router.get("/campaigns/{campaign_id}/analytics", response_model=Dict[str, Any])
async def get_campaign_analytics(
    campaign_id: str,
    current_user: User = Depends(get_admin_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Get analytics for a specific push notification campaign.

    Requires admin privileges.
    """
    try:
        analytics = await push_notification_service.get_campaign_analytics(
            campaign_id=campaign_id, db=db
        )

        if "error" in analytics:
            raise HTTPException(status_code=404, detail=analytics["error"])

        return analytics

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get campaign analytics: {e}")
        raise HTTPException(
            status_code=500, detail=f"Failed to get analytics: {str(e)}"
        )


@router.post("/devices/register", response_model=Dict[str, Any])
async def register_device(
    device_data: DeviceRegistrationRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Register a device for push notifications.
    """
    try:
        result = await push_notification_service.register_device(
            user_id=current_user.id,
            device_token=device_data.device_token,
            device_type=device_data.device_type,
            device_id=device_data.device_id,
            app_version=device_data.app_version,
            db=db,
        )

        if not result["success"]:
            raise HTTPException(status_code=400, detail=result["error"])

        logger.info(
            f"Device registered for user {current_user.id}: {device_data.device_type}"
        )

        return result

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to register device: {e}")
        raise HTTPException(
            status_code=500, detail=f"Failed to register device: {str(e)}"
        )


@router.post("/notifications/{notification_id}/track", response_model=Dict[str, Any])
async def track_notification_interaction(
    notification_id: UUID,
    interaction: NotificationInteractionRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Track user interaction with a push notification.
    """
    try:
        result = await push_notification_service.track_notification_interaction(
            notification_id=notification_id,
            interaction_type=interaction.interaction_type,
            metadata=interaction.metadata,
            db=db,
        )

        if not result["success"]:
            raise HTTPException(status_code=400, detail=result["error"])

        return result

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to track notification interaction: {e}")
        raise HTTPException(
            status_code=500, detail=f"Failed to track interaction: {str(e)}"
        )


@router.get("/analytics/performance", response_model=Dict[str, Any])
async def get_performance_analytics(
    background_tasks: BackgroundTasks,
    hours: int = Query(
        24, ge=1, le=168, description="Time period in hours (max 7 days)"
    ),
    current_user: User = Depends(get_admin_user),
):
    """
    Get push notification performance analytics.

    Requires admin privileges.
    """
    try:
        # Run analysis in background and return task ID for polling
        task = analyze_push_performance.delay(hours)

        return {
            "success": True,
            "message": f"Performance analysis started for {hours} hours period",
            "task_id": task.id,
            "estimated_completion_time": "30-60 seconds",
        }

    except Exception as e:
        logger.error(f"Failed to start performance analysis: {e}")
        raise HTTPException(
            status_code=500, detail=f"Failed to start analysis: {str(e)}"
        )


@router.get("/analytics/segments", response_model=Dict[str, Any])
async def get_user_segments(
    background_tasks: BackgroundTasks,
    include_high_engagement: bool = Query(
        True, description="Include high engagement users"
    ),
    include_property_searchers: bool = Query(
        True, description="Include active property searchers"
    ),
    include_verified_users: bool = Query(True, description="Include verified users"),
    include_inactive_users: bool = Query(True, description="Include inactive users"),
    include_new_users: bool = Query(True, description="Include new users"),
    current_user: User = Depends(get_admin_user),
):
    """
    Get user segmentation for targeted campaigns.

    Requires admin privileges.
    """
    try:
        segmentation_criteria = {
            "high_engagement": include_high_engagement,
            "property_searchers": include_property_searchers,
            "verified_users": include_verified_users,
            "inactive_users": include_inactive_users,
            "new_users": include_new_users,
        }

        # Run segmentation in background
        task = segment_users_for_targeting.delay(segmentation_criteria)

        return {
            "success": True,
            "message": "User segmentation analysis started",
            "task_id": task.id,
            "estimated_completion_time": "30-60 seconds",
        }

    except Exception as e:
        logger.error(f"Failed to start user segmentation: {e}")
        raise HTTPException(
            status_code=500, detail=f"Failed to start segmentation: {str(e)}"
        )


@router.post(
    "/notifications/{notification_id}/optimize-timing", response_model=Dict[str, Any]
)
async def optimize_notification_timing(
    notification_id: UUID,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_admin_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Optimize timing for a specific notification based on user behavior.

    Requires admin privileges.
    """
    try:
        # Get notification to verify it exists and get user_id
        from sqlalchemy import select

        from ..models.notification import Notification

        result = await db.execute(
            select(Notification).where(Notification.id == notification_id)
        )
        notification = result.scalar_one_or_none()

        if not notification:
            raise HTTPException(status_code=404, detail="Notification not found")

        # Run optimization in background
        task = optimize_notification_timing.delay(
            str(notification.user_id), str(notification_id)
        )

        return {
            "success": True,
            "message": "Timing optimization started",
            "task_id": task.id,
            "notification_id": str(notification_id),
            "estimated_completion_time": "10-30 seconds",
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to optimize notification timing: {e}")
        raise HTTPException(
            status_code=500, detail=f"Failed to optimize timing: {str(e)}"
        )


@router.get("/tasks/{task_id}/status", response_model=Dict[str, Any])
async def get_task_status(task_id: str, current_user: User = Depends(get_admin_user)):
    """
    Get status of a background task.

    Requires admin privileges.
    """
    try:
        from celery.result import AsyncResult

        from ..tasks.push_notifications import celery_app

        # Get task result
        task_result = AsyncResult(task_id, app=celery_app)

        if task_result.state == "PENDING":
            response = {
                "task_id": task_id,
                "status": "pending",
                "message": "Task is waiting to be processed",
            }
        elif task_result.state == "PROGRESS":
            response = {
                "task_id": task_id,
                "status": "in_progress",
                "message": "Task is being processed",
                "progress": task_result.info,
            }
        elif task_result.state == "SUCCESS":
            response = {
                "task_id": task_id,
                "status": "completed",
                "message": "Task completed successfully",
                "result": task_result.result,
            }
        elif task_result.state == "FAILURE":
            response = {
                "task_id": task_id,
                "status": "failed",
                "message": "Task failed",
                "error": str(task_result.info),
            }
        else:
            response = {
                "task_id": task_id,
                "status": task_result.state.lower(),
                "message": f"Task is in {task_result.state} state",
            }

        return response

    except Exception as e:
        logger.error(f"Failed to get task status: {e}")
        raise HTTPException(
            status_code=500, detail=f"Failed to get task status: {str(e)}"
        )


@router.get("/templates/examples", response_model=Dict[str, Any])
async def get_template_examples(current_user: User = Depends(get_admin_user)):
    """
    Get example templates for push notifications.

    Requires admin privileges.
    """
    try:
        examples = {
            "property_alert": {
                "title_template": "¡Nueva propiedad en {{user_city}}!",
                "body_template": "{{time_greeting}} {{user_name}}, encontramos un {{favorite_property_type}} que podría interesarte en {{user_city}}.",
                "suggested_targeting": {
                    "criteria": "active_searchers",
                    "filters": {"min_searches": 3},
                },
                "suggested_personalization": {
                    "level": "behavioral",
                    "use_behavior": True,
                },
            },
            "price_drop": {
                "title_template": "¡Precio reducido en tu propiedad favorita!",
                "body_template": "{{user_name}}, la propiedad que guardaste en favoritos ahora tiene un precio más bajo. ¡No te la pierdas!",
                "suggested_targeting": {
                    "criteria": "behavior_based",
                    "filters": {"has_favorites": True},
                },
                "suggested_personalization": {"level": "contextual"},
            },
            "tour_reminder": {
                "title_template": "Recordatorio: Tour programado",
                "body_template": "{{user_name}}, tienes un tour programado para mañana. ¿Estás listo para ver tu próximo hogar?",
                "suggested_targeting": {
                    "criteria": "custom_segment",
                    "filters": {"has_scheduled_tour": True},
                },
                "suggested_personalization": {"level": "basic"},
            },
            "welcome_new_user": {
                "title_template": "¡Bienvenido a NiceHouse RD!",
                "body_template": "{{time_greeting}} {{user_name}}, gracias por unirte. Comienza a explorar propiedades en {{user_city}} ahora.",
                "suggested_targeting": {"criteria": "new_users"},
                "suggested_personalization": {"level": "basic", "use_location": True},
            },
            "re_engagement": {
                "title_template": "Te extrañamos, {{user_name}}",
                "body_template": "Han llegado nuevas propiedades {{day_context}}. ¿Quieres ver qué hay disponible en {{user_city}}?",
                "suggested_targeting": {"criteria": "inactive_users"},
                "suggested_personalization": {
                    "level": "contextual",
                    "use_location": True,
                },
            },
        }

        return {
            "success": True,
            "templates": examples,
            "personalization_variables": {
                "basic": ["user_name", "full_name", "user_city", "user_province"],
                "behavioral": [
                    "favorite_property_type",
                    "price_preference",
                    "total_searches",
                    "is_active_user",
                ],
                "contextual": ["time_greeting", "day_context", "activity_context"],
                "custom": "Any variables passed in custom_variables field",
            },
            "targeting_criteria_descriptions": {
                "all_users": "All users with active push notification devices",
                "verified_users": "Users who have completed identity verification",
                "property_owners": "Users who have listed properties",
                "active_searchers": "Users who have searched recently",
                "location_based": "Users in specific geographic areas",
                "behavior_based": "Users based on app usage patterns",
                "custom_segment": "Custom user segments based on specific criteria",
            },
        }

    except Exception as e:
        logger.error(f"Failed to get template examples: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get examples: {str(e)}")


@router.get("/health", response_model=Dict[str, Any])
async def health_check():
    """
    Health check endpoint for push notification service.
    """
    try:
        # Check Firebase connection
        firebase_status = "healthy"
        try:
            # Simple validation check
            await push_notification_service.firebase.validate_token("test_token")
        except Exception:
            firebase_status = "degraded"

        # Check Celery workers
        from ..tasks.push_notifications import celery_app

        celery_status = "healthy"
        try:
            inspect = celery_app.control.inspect()
            active_workers = inspect.active()
            if not active_workers:
                celery_status = "no_workers"
        except Exception:
            celery_status = "unavailable"

        overall_status = "healthy"
        if firebase_status != "healthy" or celery_status not in ["healthy", "degraded"]:
            overall_status = "degraded"

        return {
            "status": overall_status,
            "timestamp": datetime.utcnow().isoformat(),
            "services": {
                "firebase": firebase_status,
                "celery": celery_status,
                "push_notification_service": "healthy",
            },
        }

    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return {
            "status": "unhealthy",
            "timestamp": datetime.utcnow().isoformat(),
            "error": str(e),
        }
