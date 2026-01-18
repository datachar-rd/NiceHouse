"""Contextual notifications endpoints (saved searches, favorites, etc.)."""

import logging
from datetime import datetime
from typing import Any, Dict, List, Optional
from uuid import UUID

from fastapi import APIRouter, Body, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import and_, desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from ..auth.dependencies import get_current_user
from ..database import get_db
from ..models.saved_search import (
    AlertType,
    ChatNotificationPreference,
    FavoriteProperty,
    PropertyAlert,
    SavedSearch,
    SearchFrequency,
    TourReminder,
)
from ..models.user import User
from ..services.contextual_notification_service import contextual_notification_service
from ..utils.exceptions import NiceHouseError

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/contextual-notifications", tags=["Contextual Notifications"]
)


class ContextualNotificationError(NiceHouseError):
    """Contextual notification endpoint errors."""

    pass


# Pydantic models for request/response
class SavedSearchRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=100, description="Search name")
    description: Optional[str] = Field(
        None, max_length=500, description="Search description"
    )
    search_criteria: Dict[str, Any] = Field(..., description="Search criteria")
    alert_frequency: SearchFrequency = Field(
        SearchFrequency.DAILY, description="Alert frequency"
    )
    alert_types: Optional[List[str]] = Field(
        None, description="Types of alerts to receive"
    )
    email_alerts: bool = Field(True, description="Enable email alerts")
    push_alerts: bool = Field(True, description="Enable push alerts")
    whatsapp_alerts: bool = Field(False, description="Enable WhatsApp alerts")


class SavedSearchResponse(BaseModel):
    id: str
    name: str
    description: Optional[str]
    search_criteria: Dict[str, Any]
    alert_frequency: str
    alert_types: List[str]
    email_alerts: bool
    push_alerts: bool
    whatsapp_alerts: bool
    alerts_enabled: bool
    last_alert_sent: Optional[datetime]
    total_alerts_sent: int
    created_at: datetime


class PropertyAlertResponse(BaseModel):
    id: str
    alert_type: str
    title: str
    message: str
    property_data: Dict[str, Any]
    old_price: Optional[float]
    new_price: Optional[float]
    price_change_percentage: Optional[float]
    viewed_at: Optional[datetime]
    created_at: datetime


class FavoritePropertyRequest(BaseModel):
    property_id: UUID = Field(..., description="Property ID to favorite")
    price_alerts_enabled: bool = Field(True, description="Enable price change alerts")
    status_alerts_enabled: bool = Field(True, description="Enable status change alerts")


class ChatNotificationPreferencesRequest(BaseModel):
    new_message_notifications: Optional[bool] = None
    message_preview_enabled: Optional[bool] = None
    typing_notifications: Optional[bool] = None
    mute_all_chats: Optional[bool] = None
    muted_conversations: Optional[List[str]] = None
    quiet_hours_enabled: Optional[bool] = None
    quiet_hours_start: Optional[str] = Field(
        None, pattern=r"^([01]?[0-9]|2[0-3]):[0-5][0-9]$"
    )
    quiet_hours_end: Optional[str] = Field(
        None, pattern=r"^([01]?[0-9]|2[0-3]):[0-5][0-9]$"
    )
    vip_contacts: Optional[List[str]] = None


@router.post("/saved-searches")
async def create_saved_search(
    request: SavedSearchRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Create a new saved search with alert preferences."""

    try:
        result = await contextual_notification_service.create_saved_search(
            user_id=current_user.id,
            name=request.name,
            search_criteria=request.search_criteria,
            alert_frequency=request.alert_frequency,
            alert_types=request.alert_types,
            email_alerts=request.email_alerts,
            push_alerts=request.push_alerts,
            whatsapp_alerts=request.whatsapp_alerts,
            db=db,
        )

        if result["success"]:
            return {
                "success": True,
                "saved_search_id": result["saved_search_id"],
                "message": result["message"],
            }
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=result.get("error", "Failed to create saved search"),
            )

    except Exception as e:
        logger.error(f"Failed to create saved search: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create saved search",
        )


@router.get("/saved-searches", response_model=List[SavedSearchResponse])
async def get_saved_searches(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get user's saved searches."""

    try:
        result = await db.execute(
            select(SavedSearch)
            .where(
                and_(
                    SavedSearch.user_id == current_user.id,
                    SavedSearch.is_active == True,
                )
            )
            .order_by(desc(SavedSearch.created_at))
        )
        saved_searches = result.scalars().all()

        return [
            SavedSearchResponse(
                id=str(search.id),
                name=search.name,
                description=search.description,
                search_criteria=search.search_criteria,
                alert_frequency=search.alert_frequency.value,
                alert_types=search.alert_types or [],
                email_alerts=search.email_alerts,
                push_alerts=search.push_alerts,
                whatsapp_alerts=search.whatsapp_alerts,
                alerts_enabled=search.alerts_enabled,
                last_alert_sent=search.last_alert_sent,
                total_alerts_sent=search.total_alerts_sent,
                created_at=search.created_at,
            )
            for search in saved_searches
        ]

    except Exception as e:
        logger.error(f"Failed to get saved searches: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get saved searches",
        )


@router.put("/saved-searches/{search_id}")
async def update_saved_search(
    search_id: UUID,
    request: SavedSearchRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Update a saved search."""

    try:
        # Get saved search
        result = await db.execute(
            select(SavedSearch).where(
                and_(
                    SavedSearch.id == search_id, SavedSearch.user_id == current_user.id
                )
            )
        )
        saved_search = result.scalar_one_or_none()

        if not saved_search:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Saved search not found"
            )

        # Update fields
        saved_search.name = request.name
        saved_search.description = request.description
        saved_search.search_criteria = request.search_criteria
        saved_search.alert_frequency = request.alert_frequency
        saved_search.alert_types = request.alert_types
        saved_search.email_alerts = request.email_alerts
        saved_search.push_alerts = request.push_alerts
        saved_search.whatsapp_alerts = request.whatsapp_alerts
        saved_search.updated_at = datetime.utcnow()

        await db.commit()

        return {"success": True, "message": "Saved search updated successfully"}

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to update saved search: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update saved search",
        )


@router.delete("/saved-searches/{search_id}")
async def delete_saved_search(
    search_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Delete a saved search."""

    try:
        # Get saved search
        result = await db.execute(
            select(SavedSearch).where(
                and_(
                    SavedSearch.id == search_id, SavedSearch.user_id == current_user.id
                )
            )
        )
        saved_search = result.scalar_one_or_none()

        if not saved_search:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Saved search not found"
            )

        # Soft delete
        saved_search.is_active = False
        saved_search.alerts_enabled = False
        saved_search.updated_at = datetime.utcnow()

        await db.commit()

        return {"success": True, "message": "Saved search deleted successfully"}

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to delete saved search: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete saved search",
        )


@router.get("/property-alerts", response_model=List[PropertyAlertResponse])
async def get_property_alerts(
    limit: int = Query(20, le=100, description="Number of alerts to return"),
    offset: int = Query(0, ge=0, description="Number of alerts to skip"),
    alert_type: Optional[AlertType] = Query(None, description="Filter by alert type"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get user's property alerts."""

    try:
        query = select(PropertyAlert).where(PropertyAlert.user_id == current_user.id)

        if alert_type:
            query = query.where(PropertyAlert.alert_type == alert_type)

        query = query.order_by(desc(PropertyAlert.created_at))
        query = query.offset(offset).limit(limit)

        result = await db.execute(query)
        alerts = result.scalars().all()

        return [
            PropertyAlertResponse(
                id=str(alert.id),
                alert_type=alert.alert_type.value,
                title=alert.title,
                message=alert.message,
                property_data=alert.property_data or {},
                old_price=float(alert.old_price) if alert.old_price else None,
                new_price=float(alert.new_price) if alert.new_price else None,
                price_change_percentage=(
                    float(alert.price_change_percentage)
                    if alert.price_change_percentage
                    else None
                ),
                viewed_at=alert.viewed_at,
                created_at=alert.created_at,
            )
            for alert in alerts
        ]

    except Exception as e:
        logger.error(f"Failed to get property alerts: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get property alerts",
        )


@router.patch("/property-alerts/{alert_id}/viewed")
async def mark_alert_viewed(
    alert_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Mark a property alert as viewed."""

    try:
        # Get alert
        result = await db.execute(
            select(PropertyAlert).where(
                and_(
                    PropertyAlert.id == alert_id,
                    PropertyAlert.user_id == current_user.id,
                )
            )
        )
        alert = result.scalar_one_or_none()

        if not alert:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Property alert not found"
            )

        # Mark as viewed
        alert.viewed_at = datetime.utcnow()
        await db.commit()

        return {"success": True, "message": "Alert marked as viewed"}

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to mark alert as viewed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to mark alert as viewed",
        )


@router.post("/favorites")
async def add_favorite_property(
    request: FavoritePropertyRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Add a property to favorites."""

    try:
        result = await contextual_notification_service.add_favorite_property(
            user_id=current_user.id,
            property_id=request.property_id,
            price_alerts_enabled=request.price_alerts_enabled,
            status_alerts_enabled=request.status_alerts_enabled,
            db=db,
        )

        if result["success"]:
            return {
                "success": True,
                "favorite_id": result["favorite_id"],
                "message": result["message"],
            }
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=result.get("error", "Failed to add favorite property"),
            )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to add favorite property: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to add favorite property",
        )


@router.get("/favorites")
async def get_favorite_properties(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get user's favorite properties."""

    try:
        result = await db.execute(
            select(FavoriteProperty)
            .where(FavoriteProperty.user_id == current_user.id)
            .options(selectinload(FavoriteProperty.property))
            .order_by(desc(FavoriteProperty.created_at))
        )
        favorites = result.scalars().all()

        return [
            {
                "id": str(favorite.id),
                "property_id": str(favorite.property_id),
                "property": {
                    "id": str(favorite.property.id),
                    "title": favorite.property.title,
                    "address": favorite.property.address,
                    "price": (
                        float(favorite.property.price)
                        if favorite.property.price
                        else None
                    ),
                    "property_type": favorite.property.property_type,
                    "bedrooms": favorite.property.bedrooms,
                    "bathrooms": favorite.property.bathrooms,
                },
                "price_alerts_enabled": favorite.price_alerts_enabled,
                "status_alerts_enabled": favorite.status_alerts_enabled,
                "price_at_favorite": (
                    float(favorite.price_at_favorite)
                    if favorite.price_at_favorite
                    else None
                ),
                "created_at": favorite.created_at,
            }
            for favorite in favorites
        ]

    except Exception as e:
        logger.error(f"Failed to get favorite properties: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get favorite properties",
        )


@router.delete("/favorites/{favorite_id}")
async def remove_favorite_property(
    favorite_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Remove a property from favorites."""

    try:
        # Get favorite
        result = await db.execute(
            select(FavoriteProperty).where(
                and_(
                    FavoriteProperty.id == favorite_id,
                    FavoriteProperty.user_id == current_user.id,
                )
            )
        )
        favorite = result.scalar_one_or_none()

        if not favorite:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Favorite property not found",
            )

        # Delete favorite
        await db.delete(favorite)
        await db.commit()

        return {"success": True, "message": "Property removed from favorites"}

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to remove favorite property: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to remove favorite property",
        )


@router.get("/chat-preferences")
async def get_chat_notification_preferences(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get user's chat notification preferences."""

    try:
        result = await db.execute(
            select(ChatNotificationPreference).where(
                ChatNotificationPreference.user_id == current_user.id
            )
        )
        preferences = result.scalar_one_or_none()

        if not preferences:
            # Create default preferences
            preferences = ChatNotificationPreference(user_id=current_user.id)
            db.add(preferences)
            await db.commit()

        return {
            "new_message_notifications": preferences.new_message_notifications,
            "message_preview_enabled": preferences.message_preview_enabled,
            "typing_notifications": preferences.typing_notifications,
            "mute_all_chats": preferences.mute_all_chats,
            "muted_conversations": preferences.muted_conversations or [],
            "quiet_hours_enabled": preferences.quiet_hours_enabled,
            "quiet_hours_start": preferences.quiet_hours_start,
            "quiet_hours_end": preferences.quiet_hours_end,
            "vip_contacts": preferences.vip_contacts or [],
        }

    except Exception as e:
        logger.error(f"Failed to get chat notification preferences: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get chat notification preferences",
        )


@router.patch("/chat-preferences")
async def update_chat_notification_preferences(
    request: ChatNotificationPreferencesRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Update user's chat notification preferences."""

    try:
        # Get or create preferences
        result = await db.execute(
            select(ChatNotificationPreference).where(
                ChatNotificationPreference.user_id == current_user.id
            )
        )
        preferences = result.scalar_one_or_none()

        if not preferences:
            preferences = ChatNotificationPreference(user_id=current_user.id)
            db.add(preferences)

        # Update preferences
        update_data = request.dict(exclude_unset=True)
        for field, value in update_data.items():
            setattr(preferences, field, value)

        preferences.updated_at = datetime.utcnow()
        await db.commit()

        return {"success": True, "message": "Chat notification preferences updated"}

    except Exception as e:
        logger.error(f"Failed to update chat notification preferences: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update chat notification preferences",
        )


@router.get("/tour-reminders")
async def get_tour_reminders(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get user's tour reminders."""

    try:
        result = await db.execute(
            select(TourReminder)
            .where(
                and_(
                    TourReminder.user_id == current_user.id,
                    TourReminder.is_active == True,
                )
            )
            .options(selectinload(TourReminder.tour).selectinload(Tour.property))
            .order_by(TourReminder.scheduled_at)
        )
        reminders = result.scalars().all()

        return [
            {
                "id": str(reminder.id),
                "tour_id": str(reminder.tour_id),
                "reminder_type": reminder.reminder_type,
                "scheduled_at": reminder.scheduled_at,
                "notification_sent": reminder.notification_sent,
                "sent_at": reminder.sent_at,
                "tour": {
                    "id": str(reminder.tour.id),
                    "scheduled_at": reminder.tour.scheduled_at,
                    "property": {
                        "id": str(reminder.tour.property.id),
                        "title": reminder.tour.property.title,
                        "address": reminder.tour.property.address,
                    },
                },
            }
            for reminder in reminders
        ]

    except Exception as e:
        logger.error(f"Failed to get tour reminders: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get tour reminders",
        )


@router.get("/stats")
async def get_contextual_notification_stats(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get user's contextual notification statistics."""

    try:
        # Get saved searches count
        saved_searches_result = await db.execute(
            select(func.count(SavedSearch.id)).where(
                and_(
                    SavedSearch.user_id == current_user.id,
                    SavedSearch.is_active == True,
                )
            )
        )
        saved_searches_count = saved_searches_result.scalar() or 0

        # Get active alerts count
        active_alerts_result = await db.execute(
            select(func.count(SavedSearch.id)).where(
                and_(
                    SavedSearch.user_id == current_user.id,
                    SavedSearch.is_active == True,
                    SavedSearch.alerts_enabled == True,
                )
            )
        )
        active_alerts_count = active_alerts_result.scalar() or 0

        # Get property alerts count
        property_alerts_result = await db.execute(
            select(func.count(PropertyAlert.id)).where(
                PropertyAlert.user_id == current_user.id
            )
        )
        property_alerts_count = property_alerts_result.scalar() or 0

        # Get unviewed alerts count
        unviewed_alerts_result = await db.execute(
            select(func.count(PropertyAlert.id)).where(
                and_(
                    PropertyAlert.user_id == current_user.id,
                    PropertyAlert.viewed_at.is_(None),
                )
            )
        )
        unviewed_alerts_count = unviewed_alerts_result.scalar() or 0

        # Get favorites count
        favorites_result = await db.execute(
            select(func.count(FavoriteProperty.id)).where(
                FavoriteProperty.user_id == current_user.id
            )
        )
        favorites_count = favorites_result.scalar() or 0

        return {
            "saved_searches": saved_searches_count,
            "active_alerts": active_alerts_count,
            "total_property_alerts": property_alerts_count,
            "unviewed_alerts": unviewed_alerts_count,
            "favorite_properties": favorites_count,
        }

    except Exception as e:
        logger.error(f"Failed to get contextual notification stats: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get contextual notification stats",
        )
