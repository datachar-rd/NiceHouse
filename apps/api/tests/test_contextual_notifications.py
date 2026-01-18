"""Tests for contextual notification service."""

from datetime import datetime, timedelta
from decimal import Decimal
from unittest.mock import AsyncMock, patch
from uuid import uuid4

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.property import Property
from app.models.saved_search import (
    AlertType,
    ChatNotificationPreference,
    FavoriteProperty,
    PropertyAlert,
    SavedSearch,
    SearchFrequency,
    TourReminder,
)
from app.models.tour import Tour
from app.models.user import User
from app.services.contextual_notification_service import (
    ContextualNotificationError,
    contextual_notification_service,
)


class TestContextualNotificationService:
    """Test contextual notification service functionality."""

    @pytest.fixture
    async def user(self, db_session: AsyncSession) -> User:
        """Create test user."""
        user = User(
            id=uuid4(), email="test@example.com", first_name="Test", last_name="User"
        )
        db_session.add(user)
        await db_session.commit()
        return user

    @pytest.fixture
    async def property(self, db_session: AsyncSession) -> Property:
        """Create test property."""
        property = Property(
            id=uuid4(),
            title="Test Property",
            address="123 Test Street, Santo Domingo",
            price=Decimal("150000.00"),
            property_type="apartment",
            bedrooms=2,
            bathrooms=2,
            latitude=18.4861,
            longitude=-69.9312,
            is_active=True,
        )
        db_session.add(property)
        await db_session.commit()
        return property

    @pytest.fixture
    async def tour(
        self, db_session: AsyncSession, user: User, property: Property
    ) -> Tour:
        """Create test tour."""
        tour = Tour(
            id=uuid4(),
            user_id=user.id,
            property_id=property.id,
            scheduled_at=datetime.utcnow() + timedelta(days=1),
            status="confirmed",
        )
        db_session.add(tour)
        await db_session.commit()
        return tour

    async def test_create_saved_search_success(
        self, db_session: AsyncSession, user: User
    ):
        """Test successful saved search creation."""

        search_criteria = {
            "location": "Santo Domingo",
            "price_range": {"min": 100000, "max": 200000},
            "property_type": "apartment",
            "bedrooms": {"min": 2},
        }

        result = await contextual_notification_service.create_saved_search(
            user_id=user.id,
            name="Test Search",
            search_criteria=search_criteria,
            alert_frequency=SearchFrequency.DAILY,
            db=db_session,
        )

        assert result["success"] is True
        assert "saved_search_id" in result
        assert result["message"] == "Saved search created successfully"

    async def test_create_saved_search_user_not_found(self, db_session: AsyncSession):
        """Test saved search creation with non-existent user."""

        fake_user_id = uuid4()

        with pytest.raises(
            ContextualNotificationError, match=f"User {fake_user_id} not found"
        ):
            await contextual_notification_service.create_saved_search(
                user_id=fake_user_id,
                name="Test Search",
                search_criteria={},
                db=db_session,
            )

    async def test_property_matches_search_location(
        self, db_session: AsyncSession, user: User, property: Property
    ):
        """Test property matching based on location."""

        # Create saved search with location criteria
        saved_search = SavedSearch(
            user_id=user.id,
            name="Santo Domingo Search",
            search_criteria={"location": "Santo Domingo"},
            alert_frequency=SearchFrequency.DAILY,
        )

        # Test matching
        matches = await contextual_notification_service._property_matches_search(
            property, saved_search
        )

        assert matches is True

        # Test non-matching location
        saved_search.search_criteria = {"location": "Santiago"}
        matches = await contextual_notification_service._property_matches_search(
            property, saved_search
        )

        assert matches is False

    async def test_property_matches_search_price_range(
        self, db_session: AsyncSession, user: User, property: Property
    ):
        """Test property matching based on price range."""

        # Create saved search with price range
        saved_search = SavedSearch(
            user_id=user.id,
            name="Price Range Search",
            search_criteria={"price_range": {"min": 100000, "max": 200000}},
            alert_frequency=SearchFrequency.DAILY,
        )

        # Test matching (property price is 150000)
        matches = await contextual_notification_service._property_matches_search(
            property, saved_search
        )

        assert matches is True

        # Test non-matching price range
        saved_search.search_criteria = {"price_range": {"min": 200000, "max": 300000}}
        matches = await contextual_notification_service._property_matches_search(
            property, saved_search
        )

        assert matches is False

    async def test_property_matches_search_property_type(
        self, db_session: AsyncSession, user: User, property: Property
    ):
        """Test property matching based on property type."""

        # Create saved search with property type
        saved_search = SavedSearch(
            user_id=user.id,
            name="Apartment Search",
            search_criteria={"property_type": "apartment"},
            alert_frequency=SearchFrequency.DAILY,
        )

        # Test matching
        matches = await contextual_notification_service._property_matches_search(
            property, saved_search
        )

        assert matches is True

        # Test non-matching property type
        saved_search.search_criteria = {"property_type": "house"}
        matches = await contextual_notification_service._property_matches_search(
            property, saved_search
        )

        assert matches is False

    async def test_should_send_search_alert_frequency(
        self, db_session: AsyncSession, user: User
    ):
        """Test alert frequency logic."""

        # Test immediate frequency
        saved_search = SavedSearch(
            user_id=user.id,
            name="Immediate Search",
            search_criteria={},
            alert_frequency=SearchFrequency.IMMEDIATE,
            last_alert_sent=datetime.utcnow() - timedelta(minutes=1),
        )

        should_send = await contextual_notification_service._should_send_search_alert(
            saved_search, db_session
        )
        assert should_send is True

        # Test daily frequency - too soon
        saved_search.alert_frequency = SearchFrequency.DAILY
        saved_search.last_alert_sent = datetime.utcnow() - timedelta(hours=12)

        should_send = await contextual_notification_service._should_send_search_alert(
            saved_search, db_session
        )
        assert should_send is False

        # Test daily frequency - ready
        saved_search.last_alert_sent = datetime.utcnow() - timedelta(days=1, hours=1)

        should_send = await contextual_notification_service._should_send_search_alert(
            saved_search, db_session
        )
        assert should_send is True

    async def test_check_new_properties_for_searches(
        self, db_session: AsyncSession, user: User, property: Property
    ):
        """Test checking new properties against saved searches."""

        # Create saved search that matches the property
        saved_search = SavedSearch(
            user_id=user.id,
            name="Test Search",
            search_criteria={"location": "Santo Domingo"},
            alert_frequency=SearchFrequency.IMMEDIATE,
            alerts_enabled=True,
            is_active=True,
        )
        db_session.add(saved_search)
        await db_session.commit()

        with patch.object(
            contextual_notification_service.notification_service, "send_notification"
        ) as mock_send:
            mock_send.return_value = {"success": True, "notification_id": str(uuid4())}

            result = (
                await contextual_notification_service.check_new_properties_for_searches(
                    property_ids=[property.id], db=db_session
                )
            )

            assert result["alerts_created"] == 1
            assert result["properties_checked"] == 1
            assert result["searches_checked"] == 1

            # Verify notification was sent
            mock_send.assert_called_once()

    async def test_add_favorite_property_success(
        self, db_session: AsyncSession, user: User, property: Property
    ):
        """Test adding property to favorites."""

        result = await contextual_notification_service.add_favorite_property(
            user_id=user.id,
            property_id=property.id,
            price_alerts_enabled=True,
            status_alerts_enabled=True,
            db=db_session,
        )

        assert result["success"] is True
        assert "favorite_id" in result
        assert result["message"] == "Property added to favorites"

    async def test_add_favorite_property_already_exists(
        self, db_session: AsyncSession, user: User, property: Property
    ):
        """Test adding property that's already favorited."""

        # Create existing favorite
        existing_favorite = FavoriteProperty(
            user_id=user.id, property_id=property.id, price_alerts_enabled=False
        )
        db_session.add(existing_favorite)
        await db_session.commit()

        result = await contextual_notification_service.add_favorite_property(
            user_id=user.id,
            property_id=property.id,
            price_alerts_enabled=True,
            db=db_session,
        )

        assert result["success"] is True
        assert result["message"] == "Favorite property updated"

        # Verify the favorite was updated
        await db_session.refresh(existing_favorite)
        assert existing_favorite.price_alerts_enabled is True

    async def test_check_price_changes_for_favorites(
        self, db_session: AsyncSession, user: User, property: Property
    ):
        """Test checking price changes for favorite properties."""

        # Create favorite with different price
        favorite = FavoriteProperty(
            user_id=user.id,
            property_id=property.id,
            price_alerts_enabled=True,
            price_at_favorite=Decimal("140000.00"),  # Property current price is 150000
        )
        db_session.add(favorite)
        await db_session.commit()

        with patch.object(
            contextual_notification_service.notification_service, "send_notification"
        ) as mock_send:
            mock_send.return_value = {"success": True, "notification_id": str(uuid4())}

            result = (
                await contextual_notification_service.check_price_changes_for_favorites(
                    db=db_session
                )
            )

            assert result["alerts_created"] == 1
            assert result["favorites_checked"] == 1

            # Verify notification was sent
            mock_send.assert_called_once()

            # Verify favorite price was updated
            await db_session.refresh(favorite)
            assert favorite.price_at_favorite == property.price

    async def test_create_tour_reminders_success(
        self, db_session: AsyncSession, tour: Tour
    ):
        """Test creating tour reminders."""

        result = await contextual_notification_service.create_tour_reminders(
            tour_id=tour.id, db=db_session
        )

        assert result["success"] is True
        assert "confirmation" in result["reminders_created"]
        assert "24h_reminder" in result["reminders_created"]
        assert "1h_reminder" in result["reminders_created"]

    async def test_create_tour_reminders_tour_not_found(self, db_session: AsyncSession):
        """Test creating reminders for non-existent tour."""

        fake_tour_id = uuid4()

        with pytest.raises(
            ContextualNotificationError, match=f"Tour {fake_tour_id} not found"
        ):
            await contextual_notification_service.create_tour_reminders(
                tour_id=fake_tour_id, db=db_session
            )

    async def test_send_pending_tour_reminders(
        self, db_session: AsyncSession, user: User, tour: Tour
    ):
        """Test sending pending tour reminders."""

        # Create pending reminder
        reminder = TourReminder(
            tour_id=tour.id,
            user_id=user.id,
            reminder_type="confirmation",
            scheduled_at=datetime.utcnow() - timedelta(minutes=1),  # Past due
            is_active=True,
            notification_sent=False,
        )
        db_session.add(reminder)
        await db_session.commit()

        with patch.object(
            contextual_notification_service.notification_service, "send_notification"
        ) as mock_send:
            mock_send.return_value = {"success": True, "notification_id": str(uuid4())}

            result = await contextual_notification_service.send_pending_tour_reminders(
                db=db_session
            )

            assert result["reminders_sent"] == 1
            assert result["total_pending"] == 1

            # Verify notification was sent
            mock_send.assert_called_once()

            # Verify reminder was marked as sent
            await db_session.refresh(reminder)
            assert reminder.notification_sent is True
            assert reminder.sent_at is not None

    async def test_send_chat_notification_success(
        self, db_session: AsyncSession, user: User
    ):
        """Test sending chat notification."""

        sender_user = User(
            id=uuid4(),
            email="sender@example.com",
            first_name="Sender",
            last_name="User",
        )
        db_session.add(sender_user)
        await db_session.commit()

        with patch.object(
            contextual_notification_service.notification_service, "send_notification"
        ) as mock_send:
            mock_send.return_value = {"success": True, "notification_id": str(uuid4())}

            result = await contextual_notification_service.send_chat_notification(
                recipient_user_id=user.id,
                sender_user_id=sender_user.id,
                message_preview="Hello, how are you?",
                conversation_id=uuid4(),
                db=db_session,
            )

            assert result["success"] is True

            # Verify notification was sent with correct variables
            mock_send.assert_called_once()
            call_args = mock_send.call_args
            assert call_args.kwargs["variables"]["sender_name"] == "Sender User"
            assert (
                call_args.kwargs["variables"]["message_preview"]
                == "Hello, how are you?"
            )

    async def test_send_chat_notification_disabled(
        self, db_session: AsyncSession, user: User
    ):
        """Test chat notification when disabled by user."""

        sender_user = User(
            id=uuid4(),
            email="sender@example.com",
            first_name="Sender",
            last_name="User",
        )
        db_session.add(sender_user)

        # Create chat preferences with notifications disabled
        chat_prefs = ChatNotificationPreference(
            user_id=user.id, new_message_notifications=False
        )
        db_session.add(chat_prefs)
        await db_session.commit()

        result = await contextual_notification_service.send_chat_notification(
            recipient_user_id=user.id,
            sender_user_id=sender_user.id,
            message_preview="Hello",
            conversation_id=uuid4(),
            db=db_session,
        )

        assert result["success"] is False
        assert result["reason"] == "Chat notifications disabled"

    async def test_send_chat_notification_muted_conversation(
        self, db_session: AsyncSession, user: User
    ):
        """Test chat notification for muted conversation."""

        sender_user = User(
            id=uuid4(),
            email="sender@example.com",
            first_name="Sender",
            last_name="User",
        )
        db_session.add(sender_user)

        conversation_id = uuid4()

        # Create chat preferences with conversation muted
        chat_prefs = ChatNotificationPreference(
            user_id=user.id,
            new_message_notifications=True,
            muted_conversations=[str(conversation_id)],
        )
        db_session.add(chat_prefs)
        await db_session.commit()

        result = await contextual_notification_service.send_chat_notification(
            recipient_user_id=user.id,
            sender_user_id=sender_user.id,
            message_preview="Hello",
            conversation_id=conversation_id,
            db=db_session,
        )

        assert result["success"] is False
        assert result["reason"] == "Conversation muted"

    async def test_send_chat_notification_quiet_hours_vip(
        self, db_session: AsyncSession, user: User
    ):
        """Test chat notification during quiet hours with VIP sender."""

        sender_user = User(
            id=uuid4(), email="sender@example.com", first_name="VIP", last_name="Sender"
        )
        db_session.add(sender_user)

        # Create chat preferences with quiet hours and VIP sender
        chat_prefs = ChatNotificationPreference(
            user_id=user.id,
            new_message_notifications=True,
            quiet_hours_enabled=True,
            quiet_hours_start="22:00",
            quiet_hours_end="08:00",
            vip_contacts=[str(sender_user.id)],
        )
        db_session.add(chat_prefs)
        await db_session.commit()

        with patch.object(
            contextual_notification_service.notification_service, "send_notification"
        ) as mock_send:
            mock_send.return_value = {"success": True, "notification_id": str(uuid4())}

            # Mock time to be during quiet hours
            with patch(
                "app.services.contextual_notification_service.datetime"
            ) as mock_datetime:
                mock_datetime.utcnow.return_value = datetime(
                    2024, 1, 1, 23, 0, 0
                )  # 11 PM
                mock_datetime.strptime = datetime.strptime

                result = await contextual_notification_service.send_chat_notification(
                    recipient_user_id=user.id,
                    sender_user_id=sender_user.id,
                    message_preview="Urgent message",
                    conversation_id=uuid4(),
                    db=db_session,
                )

                # Should succeed because sender is VIP
                assert result["success"] is True
                mock_send.assert_called_once()

    async def test_message_preview_truncation(
        self, db_session: AsyncSession, user: User
    ):
        """Test message preview truncation for long messages."""

        sender_user = User(
            id=uuid4(),
            email="sender@example.com",
            first_name="Sender",
            last_name="User",
        )
        db_session.add(sender_user)
        await db_session.commit()

        long_message = "This is a very long message that should be truncated because it exceeds the maximum length allowed for message previews in notifications."

        with patch.object(
            contextual_notification_service.notification_service, "send_notification"
        ) as mock_send:
            mock_send.return_value = {"success": True, "notification_id": str(uuid4())}

            result = await contextual_notification_service.send_chat_notification(
                recipient_user_id=user.id,
                sender_user_id=sender_user.id,
                message_preview=long_message,
                conversation_id=uuid4(),
                db=db_session,
            )

            assert result["success"] is True

            # Verify message was truncated
            call_args = mock_send.call_args
            preview = call_args.kwargs["variables"]["message_preview"]
            assert len(preview) <= 100
            assert preview.endswith("...")

    async def test_message_preview_disabled(self, db_session: AsyncSession, user: User):
        """Test chat notification with message preview disabled."""

        sender_user = User(
            id=uuid4(),
            email="sender@example.com",
            first_name="Sender",
            last_name="User",
        )
        db_session.add(sender_user)

        # Create chat preferences with preview disabled
        chat_prefs = ChatNotificationPreference(
            user_id=user.id,
            new_message_notifications=True,
            message_preview_enabled=False,
        )
        db_session.add(chat_prefs)
        await db_session.commit()

        with patch.object(
            contextual_notification_service.notification_service, "send_notification"
        ) as mock_send:
            mock_send.return_value = {"success": True, "notification_id": str(uuid4())}

            result = await contextual_notification_service.send_chat_notification(
                recipient_user_id=user.id,
                sender_user_id=sender_user.id,
                message_preview="Secret message",
                conversation_id=uuid4(),
                db=db_session,
            )

            assert result["success"] is True

            # Verify generic message was used
            call_args = mock_send.call_args
            preview = call_args.kwargs["variables"]["message_preview"]
            assert preview == "Nuevo mensaje"
