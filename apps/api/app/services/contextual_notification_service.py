"""Service for contextual notifications (property alerts, tour reminders, etc.)."""

import logging
from datetime import datetime, timedelta
from decimal import Decimal
from typing import Any, Dict, List, Optional
from uuid import UUID

from sqlalchemy import and_, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from ..database import get_db_session
from ..models.notification import NotificationCategory, NotificationPriority
from ..models.property import Property
from ..models.saved_search import (
    AlertType,
    ChatNotificationPreference,
    FavoriteProperty,
    PropertyAlert,
    SavedSearch,
    SearchFrequency,
    TourReminder,
)
from ..models.tour import Tour
from ..models.user import User
from ..services.notification_service import notification_service
from ..utils.exceptions import NiceHouseError

logger = logging.getLogger(__name__)


class ContextualNotificationError(NiceHouseError):
    """Contextual notification service errors."""

    pass


class ContextualNotificationService:
    """Service for managing contextual notifications."""

    def __init__(self):
        self.notification_service = notification_service

    async def create_saved_search(
        self,
        user_id: UUID,
        name: str,
        search_criteria: Dict[str, Any],
        alert_frequency: SearchFrequency = SearchFrequency.DAILY,
        alert_types: Optional[List[str]] = None,
        email_alerts: bool = True,
        push_alerts: bool = True,
        whatsapp_alerts: bool = False,
        db: Optional[AsyncSession] = None,
    ) -> Dict[str, Any]:
        """Create a new saved search with alert preferences."""

        if db is None:
            async with get_db_session() as db:
                return await self._create_saved_search_impl(
                    user_id,
                    name,
                    search_criteria,
                    alert_frequency,
                    alert_types,
                    email_alerts,
                    push_alerts,
                    whatsapp_alerts,
                    db,
                )
        else:
            return await self._create_saved_search_impl(
                user_id,
                name,
                search_criteria,
                alert_frequency,
                alert_types,
                email_alerts,
                push_alerts,
                whatsapp_alerts,
                db,
            )

    async def _create_saved_search_impl(
        self,
        user_id: UUID,
        name: str,
        search_criteria: Dict[str, Any],
        alert_frequency: SearchFrequency,
        alert_types: Optional[List[str]],
        email_alerts: bool,
        push_alerts: bool,
        whatsapp_alerts: bool,
        db: AsyncSession,
    ) -> Dict[str, Any]:
        """Internal implementation of create_saved_search."""

        try:
            # Validate user exists
            user_result = await db.execute(select(User).where(User.id == user_id))
            user = user_result.scalar_one_or_none()

            if not user:
                raise ContextualNotificationError(f"User {user_id} not found")

            # Set default alert types
            if alert_types is None:
                alert_types = ["new_property"]

            # Create saved search
            saved_search = SavedSearch(
                user_id=user_id,
                name=name,
                search_criteria=search_criteria,
                alert_frequency=alert_frequency,
                alert_types=alert_types,
                email_alerts=email_alerts,
                push_alerts=push_alerts,
                whatsapp_alerts=whatsapp_alerts,
            )

            db.add(saved_search)
            await db.commit()

            logger.info(f"Created saved search '{name}' for user {user_id}")

            return {
                "success": True,
                "saved_search_id": str(saved_search.id),
                "message": "Saved search created successfully",
            }

        except Exception as e:
            await db.rollback()
            logger.error(f"Failed to create saved search: {e}")
            raise ContextualNotificationError(f"Failed to create saved search: {e}")

    async def check_new_properties_for_searches(
        self,
        property_ids: Optional[List[UUID]] = None,
        db: Optional[AsyncSession] = None,
    ) -> Dict[str, Any]:
        """Check for new properties that match saved searches."""

        if db is None:
            async with get_db_session() as db:
                return await self._check_new_properties_for_searches_impl(
                    property_ids, db
                )
        else:
            return await self._check_new_properties_for_searches_impl(property_ids, db)

    async def _check_new_properties_for_searches_impl(
        self, property_ids: Optional[List[UUID]], db: AsyncSession
    ) -> Dict[str, Any]:
        """Internal implementation of check_new_properties_for_searches."""

        try:
            # Get active saved searches
            searches_result = await db.execute(
                select(SavedSearch)
                .where(
                    and_(
                        SavedSearch.is_active == True,
                        SavedSearch.alerts_enabled == True,
                    )
                )
                .options(selectinload(SavedSearch.user))
            )
            saved_searches = searches_result.scalars().all()

            if not saved_searches:
                return {"alerts_created": 0, "message": "No active saved searches"}

            # Get properties to check
            if property_ids:
                properties_query = select(Property).where(
                    and_(Property.id.in_(property_ids), Property.is_active == True)
                )
            else:
                # Check properties created in the last hour
                cutoff_time = datetime.utcnow() - timedelta(hours=1)
                properties_query = select(Property).where(
                    and_(Property.created_at >= cutoff_time, Property.is_active == True)
                )

            properties_result = await db.execute(properties_query)
            properties = properties_result.scalars().all()

            if not properties:
                return {"alerts_created": 0, "message": "No new properties to check"}

            alerts_created = 0

            # Check each property against each saved search
            for property in properties:
                for saved_search in saved_searches:
                    if await self._property_matches_search(property, saved_search):
                        # Check if we should send alert based on frequency
                        if await self._should_send_search_alert(saved_search, db):
                            await self._create_property_alert(
                                saved_search, property, AlertType.NEW_PROPERTY, db
                            )
                            alerts_created += 1

            await db.commit()

            logger.info(f"Created {alerts_created} property alerts for new properties")

            return {
                "alerts_created": alerts_created,
                "properties_checked": len(properties),
                "searches_checked": len(saved_searches),
            }

        except Exception as e:
            await db.rollback()
            logger.error(f"Failed to check new properties for searches: {e}")
            raise ContextualNotificationError(f"Failed to check new properties: {e}")

    async def _property_matches_search(
        self, property: Property, saved_search: SavedSearch
    ) -> bool:
        """Check if a property matches a saved search criteria."""

        criteria = saved_search.search_criteria

        # Check location
        if "location" in criteria:
            location_criteria = criteria["location"]
            if isinstance(location_criteria, str):
                # Simple text match
                if location_criteria.lower() not in (property.address or "").lower():
                    return False
            elif isinstance(location_criteria, dict):
                # Geographic bounds or specific areas
                if (
                    "bounds" in location_criteria
                    and property.latitude
                    and property.longitude
                ):
                    bounds = location_criteria["bounds"]
                    if not (
                        bounds["south"] <= property.latitude <= bounds["north"]
                        and bounds["west"] <= property.longitude <= bounds["east"]
                    ):
                        return False

        # Check price range
        if "price_range" in criteria and property.price:
            price_range = criteria["price_range"]
            if "min" in price_range and property.price < price_range["min"]:
                return False
            if "max" in price_range and property.price > price_range["max"]:
                return False

        # Check property type
        if "property_type" in criteria:
            if property.property_type != criteria["property_type"]:
                return False

        # Check bedrooms
        if "bedrooms" in criteria and property.bedrooms:
            bedrooms_criteria = criteria["bedrooms"]
            if isinstance(bedrooms_criteria, int):
                if property.bedrooms != bedrooms_criteria:
                    return False
            elif isinstance(bedrooms_criteria, dict):
                if (
                    "min" in bedrooms_criteria
                    and property.bedrooms < bedrooms_criteria["min"]
                ):
                    return False
                if (
                    "max" in bedrooms_criteria
                    and property.bedrooms > bedrooms_criteria["max"]
                ):
                    return False

        # Check bathrooms
        if "bathrooms" in criteria and property.bathrooms:
            bathrooms_criteria = criteria["bathrooms"]
            if isinstance(bathrooms_criteria, (int, float)):
                if property.bathrooms != bathrooms_criteria:
                    return False
            elif isinstance(bathrooms_criteria, dict):
                if (
                    "min" in bathrooms_criteria
                    and property.bathrooms < bathrooms_criteria["min"]
                ):
                    return False
                if (
                    "max" in bathrooms_criteria
                    and property.bathrooms > bathrooms_criteria["max"]
                ):
                    return False

        return True

    async def _should_send_search_alert(
        self, saved_search: SavedSearch, db: AsyncSession
    ) -> bool:
        """Check if we should send an alert based on frequency settings."""

        if not saved_search.last_alert_sent:
            return True

        now = datetime.utcnow()
        time_since_last = now - saved_search.last_alert_sent

        if saved_search.alert_frequency == SearchFrequency.IMMEDIATE:
            return True
        elif saved_search.alert_frequency == SearchFrequency.DAILY:
            return time_since_last >= timedelta(days=1)
        elif saved_search.alert_frequency == SearchFrequency.WEEKLY:
            return time_since_last >= timedelta(weeks=1)
        elif saved_search.alert_frequency == SearchFrequency.MONTHLY:
            return time_since_last >= timedelta(days=30)

        return False

    async def _create_property_alert(
        self,
        saved_search: SavedSearch,
        property: Property,
        alert_type: AlertType,
        db: AsyncSession,
        old_price: Optional[Decimal] = None,
        new_price: Optional[Decimal] = None,
    ) -> PropertyAlert:
        """Create a property alert and send notification."""

        # Calculate price change if applicable
        price_change_percentage = None
        if old_price and new_price and old_price != 0:
            price_change_percentage = ((new_price - old_price) / old_price) * 100

        # Create alert message
        if alert_type == AlertType.NEW_PROPERTY:
            title = "Nueva propiedad encontrada"
            message = f"Encontramos una nueva propiedad que coincide con tu búsqueda '{saved_search.name}'"
        elif alert_type == AlertType.PRICE_CHANGE:
            if new_price and old_price and new_price < old_price:
                title = "Bajó el precio de una propiedad"
                message = f"El precio de {property.title} bajó de ${old_price:,.0f} a ${new_price:,.0f}"
            else:
                title = "Subió el precio de una propiedad"
                message = f"El precio de {property.title} subió de ${old_price:,.0f} a ${new_price:,.0f}"
        else:
            title = "Actualización de propiedad"
            message = f"Hay una actualización en {property.title}"

        # Create property alert record
        property_alert = PropertyAlert(
            user_id=saved_search.user_id,
            saved_search_id=saved_search.id,
            property_id=property.id,
            alert_type=alert_type,
            title=title,
            message=message,
            property_data={
                "title": property.title,
                "address": property.address,
                "price": float(property.price) if property.price else None,
                "property_type": property.property_type,
                "bedrooms": property.bedrooms,
                "bathrooms": property.bathrooms,
            },
            old_price=old_price,
            new_price=new_price,
            price_change_percentage=price_change_percentage,
        )

        db.add(property_alert)
        await db.flush()  # Get the ID

        # Send notification
        template_name = (
            "new_property_alert"
            if alert_type == AlertType.NEW_PROPERTY
            else "price_change_alert"
        )

        variables = {
            "search_name": saved_search.name,
            "property_title": property.title,
            "location": property.address or "Ubicación no especificada",
            "price": (
                f"${property.price:,.0f}"
                if property.price
                else "Precio no especificado"
            ),
        }

        if alert_type == AlertType.PRICE_CHANGE and old_price and new_price:
            variables.update(
                {
                    "old_price": f"${old_price:,.0f}",
                    "new_price": f"${new_price:,.0f}",
                    "percentage": (
                        f"{abs(price_change_percentage):.1f}"
                        if price_change_percentage
                        else "0"
                    ),
                }
            )

        # Determine notification types based on user preferences
        notification_types = []
        if saved_search.push_alerts:
            notification_types.append("push")
        if saved_search.email_alerts:
            notification_types.append("email")
        if saved_search.whatsapp_alerts:
            notification_types.append("whatsapp")

        try:
            notification_result = await self.notification_service.send_notification(
                user_id=saved_search.user_id,
                template_name=template_name,
                variables=variables,
                notification_types=notification_types,
                priority=NotificationPriority.NORMAL,
                metadata={
                    "property_id": str(property.id),
                    "saved_search_id": str(saved_search.id),
                    "alert_type": alert_type.value,
                },
                db=db,
            )

            if notification_result["success"]:
                property_alert.notification_sent = True
                # Update saved search last alert time
                saved_search.last_alert_sent = datetime.utcnow()
                saved_search.total_alerts_sent += 1

        except Exception as e:
            logger.error(f"Failed to send property alert notification: {e}")

        return property_alert

    async def add_favorite_property(
        self,
        user_id: UUID,
        property_id: UUID,
        price_alerts_enabled: bool = True,
        status_alerts_enabled: bool = True,
        db: Optional[AsyncSession] = None,
    ) -> Dict[str, Any]:
        """Add a property to user's favorites."""

        if db is None:
            async with get_db_session() as db:
                return await self._add_favorite_property_impl(
                    user_id,
                    property_id,
                    price_alerts_enabled,
                    status_alerts_enabled,
                    db,
                )
        else:
            return await self._add_favorite_property_impl(
                user_id, property_id, price_alerts_enabled, status_alerts_enabled, db
            )

    async def _add_favorite_property_impl(
        self,
        user_id: UUID,
        property_id: UUID,
        price_alerts_enabled: bool,
        status_alerts_enabled: bool,
        db: AsyncSession,
    ) -> Dict[str, Any]:
        """Internal implementation of add_favorite_property."""

        try:
            # Check if already favorited
            existing_result = await db.execute(
                select(FavoriteProperty).where(
                    and_(
                        FavoriteProperty.user_id == user_id,
                        FavoriteProperty.property_id == property_id,
                    )
                )
            )
            existing = existing_result.scalar_one_or_none()

            if existing:
                # Update existing favorite
                existing.price_alerts_enabled = price_alerts_enabled
                existing.status_alerts_enabled = status_alerts_enabled
                existing.updated_at = datetime.utcnow()
                await db.commit()

                return {
                    "success": True,
                    "message": "Favorite property updated",
                    "favorite_id": str(existing.id),
                }

            # Get property to store current price
            property_result = await db.execute(
                select(Property).where(Property.id == property_id)
            )
            property = property_result.scalar_one_or_none()

            if not property:
                raise ContextualNotificationError(f"Property {property_id} not found")

            # Create new favorite
            favorite = FavoriteProperty(
                user_id=user_id,
                property_id=property_id,
                price_alerts_enabled=price_alerts_enabled,
                status_alerts_enabled=status_alerts_enabled,
                price_at_favorite=property.price,
                last_price_check=datetime.utcnow(),
            )

            db.add(favorite)
            await db.commit()

            logger.info(f"Added property {property_id} to favorites for user {user_id}")

            return {
                "success": True,
                "message": "Property added to favorites",
                "favorite_id": str(favorite.id),
            }

        except Exception as e:
            await db.rollback()
            logger.error(f"Failed to add favorite property: {e}")
            raise ContextualNotificationError(f"Failed to add favorite property: {e}")

    async def check_price_changes_for_favorites(
        self, db: Optional[AsyncSession] = None
    ) -> Dict[str, Any]:
        """Check for price changes on favorite properties."""

        if db is None:
            async with get_db_session() as db:
                return await self._check_price_changes_for_favorites_impl(db)
        else:
            return await self._check_price_changes_for_favorites_impl(db)

    async def _check_price_changes_for_favorites_impl(
        self, db: AsyncSession
    ) -> Dict[str, Any]:
        """Internal implementation of check_price_changes_for_favorites."""

        try:
            # Get favorites with price alerts enabled
            favorites_result = await db.execute(
                select(FavoriteProperty)
                .where(FavoriteProperty.price_alerts_enabled == True)
                .options(
                    selectinload(FavoriteProperty.user),
                    selectinload(FavoriteProperty.property),
                )
            )
            favorites = favorites_result.scalars().all()

            if not favorites:
                return {
                    "alerts_created": 0,
                    "message": "No favorites with price alerts",
                }

            alerts_created = 0

            for favorite in favorites:
                property = favorite.property

                # Check if price has changed
                if property.price and favorite.price_at_favorite:
                    if property.price != favorite.price_at_favorite:
                        # Create price change alert
                        saved_search = SavedSearch(
                            user_id=favorite.user_id,
                            name=f"Favorito: {property.title}",
                            search_criteria={},
                            alerts_enabled=True,
                            push_alerts=True,
                            email_alerts=True,
                        )

                        await self._create_property_alert(
                            saved_search,
                            property,
                            AlertType.PRICE_CHANGE,
                            db,
                            old_price=favorite.price_at_favorite,
                            new_price=property.price,
                        )

                        # Update favorite with new price
                        favorite.price_at_favorite = property.price
                        favorite.last_price_check = datetime.utcnow()

                        alerts_created += 1

                # Update last check time even if no price change
                favorite.last_price_check = datetime.utcnow()

            await db.commit()

            logger.info(f"Created {alerts_created} price change alerts for favorites")

            return {
                "alerts_created": alerts_created,
                "favorites_checked": len(favorites),
            }

        except Exception as e:
            await db.rollback()
            logger.error(f"Failed to check price changes for favorites: {e}")
            raise ContextualNotificationError(f"Failed to check price changes: {e}")

    async def create_tour_reminders(
        self, tour_id: UUID, db: Optional[AsyncSession] = None
    ) -> Dict[str, Any]:
        """Create tour reminders for a scheduled tour."""

        if db is None:
            async with get_db_session() as db:
                return await self._create_tour_reminders_impl(tour_id, db)
        else:
            return await self._create_tour_reminders_impl(tour_id, db)

    async def _create_tour_reminders_impl(
        self, tour_id: UUID, db: AsyncSession
    ) -> Dict[str, Any]:
        """Internal implementation of create_tour_reminders."""

        try:
            # Get tour details
            tour_result = await db.execute(
                select(Tour)
                .where(Tour.id == tour_id)
                .options(selectinload(Tour.user), selectinload(Tour.property))
            )
            tour = tour_result.scalar_one_or_none()

            if not tour:
                raise ContextualNotificationError(f"Tour {tour_id} not found")

            if not tour.scheduled_at:
                raise ContextualNotificationError("Tour has no scheduled time")

            reminders_created = []

            # Create confirmation reminder (immediate)
            confirmation_reminder = TourReminder(
                tour_id=tour_id,
                user_id=tour.user_id,
                reminder_type="confirmation",
                scheduled_at=datetime.utcnow(),
            )
            db.add(confirmation_reminder)
            reminders_created.append("confirmation")

            # Create 24-hour reminder
            reminder_24h_time = tour.scheduled_at - timedelta(hours=24)
            if reminder_24h_time > datetime.utcnow():
                reminder_24h = TourReminder(
                    tour_id=tour_id,
                    user_id=tour.user_id,
                    reminder_type="24h_reminder",
                    scheduled_at=reminder_24h_time,
                )
                db.add(reminder_24h)
                reminders_created.append("24h_reminder")

            # Create 1-hour reminder
            reminder_1h_time = tour.scheduled_at - timedelta(hours=1)
            if reminder_1h_time > datetime.utcnow():
                reminder_1h = TourReminder(
                    tour_id=tour_id,
                    user_id=tour.user_id,
                    reminder_type="1h_reminder",
                    scheduled_at=reminder_1h_time,
                )
                db.add(reminder_1h)
                reminders_created.append("1h_reminder")

            await db.commit()

            logger.info(
                f"Created {len(reminders_created)} tour reminders for tour {tour_id}"
            )

            return {
                "success": True,
                "reminders_created": reminders_created,
                "tour_id": str(tour_id),
            }

        except Exception as e:
            await db.rollback()
            logger.error(f"Failed to create tour reminders: {e}")
            raise ContextualNotificationError(f"Failed to create tour reminders: {e}")

    async def send_pending_tour_reminders(
        self, db: Optional[AsyncSession] = None
    ) -> Dict[str, Any]:
        """Send pending tour reminders."""

        if db is None:
            async with get_db_session() as db:
                return await self._send_pending_tour_reminders_impl(db)
        else:
            return await self._send_pending_tour_reminders_impl(db)

    async def _send_pending_tour_reminders_impl(
        self, db: AsyncSession
    ) -> Dict[str, Any]:
        """Internal implementation of send_pending_tour_reminders."""

        try:
            # Get pending reminders
            now = datetime.utcnow()
            reminders_result = await db.execute(
                select(TourReminder)
                .where(
                    and_(
                        TourReminder.is_active == True,
                        TourReminder.notification_sent == False,
                        TourReminder.scheduled_at <= now,
                    )
                )
                .options(
                    selectinload(TourReminder.tour).selectinload(Tour.property),
                    selectinload(TourReminder.user),
                )
            )
            reminders = reminders_result.scalars().all()

            if not reminders:
                return {"reminders_sent": 0, "message": "No pending tour reminders"}

            reminders_sent = 0

            for reminder in reminders:
                try:
                    tour = reminder.tour
                    property = tour.property

                    # Determine template based on reminder type
                    if reminder.reminder_type == "confirmation":
                        template_name = "tour_confirmation"
                    elif reminder.reminder_type == "24h_reminder":
                        template_name = "tour_reminder_24h"
                    elif reminder.reminder_type == "1h_reminder":
                        template_name = "tour_reminder_1h"
                    else:
                        template_name = "tour_confirmation"

                    # Prepare variables
                    variables = {
                        "property_title": property.title,
                        "property_address": property.address
                        or "Dirección por confirmar",
                        "tour_date": tour.scheduled_at.strftime("%d/%m/%Y"),
                        "tour_time": tour.scheduled_at.strftime("%I:%M %p"),
                    }

                    # Send notification
                    notification_result = (
                        await self.notification_service.send_notification(
                            user_id=reminder.user_id,
                            template_name=template_name,
                            variables=variables,
                            priority=(
                                NotificationPriority.HIGH
                                if reminder.reminder_type == "1h_reminder"
                                else NotificationPriority.NORMAL
                            ),
                            metadata={
                                "tour_id": str(tour.id),
                                "reminder_type": reminder.reminder_type,
                            },
                            db=db,
                        )
                    )

                    if notification_result["success"]:
                        reminder.notification_sent = True
                        reminder.sent_at = datetime.utcnow()
                        reminders_sent += 1

                except Exception as e:
                    logger.error(f"Failed to send tour reminder {reminder.id}: {e}")

            await db.commit()

            logger.info(f"Sent {reminders_sent} tour reminders")

            return {"reminders_sent": reminders_sent, "total_pending": len(reminders)}

        except Exception as e:
            await db.rollback()
            logger.error(f"Failed to send tour reminders: {e}")
            raise ContextualNotificationError(f"Failed to send tour reminders: {e}")

    async def send_chat_notification(
        self,
        recipient_user_id: UUID,
        sender_user_id: UUID,
        message_preview: str,
        conversation_id: UUID,
        db: Optional[AsyncSession] = None,
    ) -> Dict[str, Any]:
        """Send chat message notification."""

        if db is None:
            async with get_db_session() as db:
                return await self._send_chat_notification_impl(
                    recipient_user_id,
                    sender_user_id,
                    message_preview,
                    conversation_id,
                    db,
                )
        else:
            return await self._send_chat_notification_impl(
                recipient_user_id, sender_user_id, message_preview, conversation_id, db
            )

    async def _send_chat_notification_impl(
        self,
        recipient_user_id: UUID,
        sender_user_id: UUID,
        message_preview: str,
        conversation_id: UUID,
        db: AsyncSession,
    ) -> Dict[str, Any]:
        """Internal implementation of send_chat_notification."""

        try:
            # Get recipient and sender
            users_result = await db.execute(
                select(User).where(User.id.in_([recipient_user_id, sender_user_id]))
            )
            users = {user.id: user for user in users_result.scalars().all()}

            recipient = users.get(recipient_user_id)
            sender = users.get(sender_user_id)

            if not recipient or not sender:
                raise ContextualNotificationError("Recipient or sender not found")

            # Get chat notification preferences
            prefs_result = await db.execute(
                select(ChatNotificationPreference).where(
                    ChatNotificationPreference.user_id == recipient_user_id
                )
            )
            prefs = prefs_result.scalar_one_or_none()

            # Check if notifications are enabled
            if prefs and not prefs.new_message_notifications:
                return {"success": False, "reason": "Chat notifications disabled"}

            # Check if all chats are muted
            if prefs and prefs.mute_all_chats:
                return {"success": False, "reason": "All chats muted"}

            # Check if this conversation is muted
            if (
                prefs
                and prefs.muted_conversations
                and str(conversation_id) in prefs.muted_conversations
            ):
                return {"success": False, "reason": "Conversation muted"}

            # Check quiet hours (unless sender is VIP)
            if prefs and prefs.quiet_hours_enabled:
                if not (
                    prefs.vip_contacts and str(sender_user_id) in prefs.vip_contacts
                ):
                    if await self._is_quiet_hours_for_chat(prefs):
                        return {"success": False, "reason": "Quiet hours active"}

            # Prepare message preview
            if prefs and not prefs.message_preview_enabled:
                message_preview = "Nuevo mensaje"
            else:
                # Truncate long messages
                if len(message_preview) > 100:
                    message_preview = message_preview[:97] + "..."

            # Send notification
            variables = {
                "sender_name": sender.full_name,
                "message_preview": message_preview,
            }

            notification_result = await self.notification_service.send_notification(
                user_id=recipient_user_id,
                template_name="chat_message_preview",
                variables=variables,
                priority=NotificationPriority.NORMAL,
                metadata={
                    "conversation_id": str(conversation_id),
                    "sender_id": str(sender_user_id),
                },
                db=db,
            )

            return notification_result

        except Exception as e:
            logger.error(f"Failed to send chat notification: {e}")
            raise ContextualNotificationError(f"Failed to send chat notification: {e}")

    async def _is_quiet_hours_for_chat(self, prefs: ChatNotificationPreference) -> bool:
        """Check if current time is within chat quiet hours."""

        if not prefs.quiet_hours_start or not prefs.quiet_hours_end:
            return False

        # Get current time (in production, would use user's timezone)
        current_time = datetime.utcnow().time()

        start_time = datetime.strptime(prefs.quiet_hours_start, "%H:%M").time()
        end_time = datetime.strptime(prefs.quiet_hours_end, "%H:%M").time()

        if start_time <= end_time:
            # Same day quiet hours
            return start_time <= current_time <= end_time
        else:
            # Overnight quiet hours
            return current_time >= start_time or current_time <= end_time


# Global contextual notification service instance
contextual_notification_service = ContextualNotificationService()
