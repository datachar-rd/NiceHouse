"""Tests for notification service."""

from datetime import datetime, timedelta
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.notification import (
    Notification,
    NotificationCategory,
    NotificationDevice,
    NotificationPreference,
    NotificationPriority,
    NotificationStatus,
    NotificationTemplate,
    NotificationType,
)
from app.models.user import User
from app.services.notification_service import NotificationError, notification_service


class TestNotificationService:
    """Test notification service functionality."""

    @pytest.fixture
    async def user(self, db_session: AsyncSession) -> User:
        """Create test user."""
        user = User(
            id=uuid4(),
            email="test@example.com",
            first_name="Test",
            last_name="User",
            whatsapp_number="+18091234567",
        )
        db_session.add(user)
        await db_session.commit()
        return user

    @pytest.fixture
    async def notification_template(
        self, db_session: AsyncSession
    ) -> NotificationTemplate:
        """Create test notification template."""
        template = NotificationTemplate(
            name="test_template",
            category=NotificationCategory.SYSTEM_UPDATE,
            notification_type=NotificationType.PUSH,
            title_template="Test Notification",
            body_template="Hello {{user_name}}, this is a test notification.",
            variables=["user_name"],
        )
        db_session.add(template)
        await db_session.commit()
        return template

    @pytest.fixture
    async def notification_preferences(
        self, db_session: AsyncSession, user: User
    ) -> NotificationPreference:
        """Create test notification preferences."""
        preferences = NotificationPreference(
            user_id=user.id,
            push_enabled=True,
            email_enabled=True,
            whatsapp_enabled=True,
            system_updates=True,
        )
        db_session.add(preferences)
        await db_session.commit()
        return preferences

    @pytest.fixture
    async def notification_device(
        self, db_session: AsyncSession, user: User
    ) -> NotificationDevice:
        """Create test notification device."""
        device = NotificationDevice(
            user_id=user.id,
            device_token="test_device_token_123",
            device_type="android",
            is_active=True,
        )
        db_session.add(device)
        await db_session.commit()
        return device

    async def test_send_notification_success(
        self,
        db_session: AsyncSession,
        user: User,
        notification_template: NotificationTemplate,
        notification_preferences: NotificationPreference,
        notification_device: NotificationDevice,
    ):
        """Test successful notification sending."""

        with patch.object(
            notification_service.firebase, "send_notification"
        ) as mock_firebase:
            mock_firebase.return_value = {
                "success_count": 1,
                "failure_count": 0,
                "responses": [{"success": True, "message_id": "test_message_id"}],
            }

            result = await notification_service.send_notification(
                user_id=user.id,
                template_name="test_template",
                variables={"user_name": "Test User"},
                db=db_session,
            )

            assert result["success"] is True
            assert "notification_id" in result
            assert "results" in result

            # Check that Firebase was called
            mock_firebase.assert_called_once()

    async def test_send_notification_template_not_found(
        self, db_session: AsyncSession, user: User
    ):
        """Test notification sending with non-existent template."""

        with pytest.raises(NotificationError, match="Template 'nonexistent' not found"):
            await notification_service.send_notification(
                user_id=user.id, template_name="nonexistent", db=db_session
            )

    async def test_send_notification_user_not_found(
        self, db_session: AsyncSession, notification_template: NotificationTemplate
    ):
        """Test notification sending with non-existent user."""

        fake_user_id = uuid4()

        with pytest.raises(NotificationError, match=f"User {fake_user_id} not found"):
            await notification_service.send_notification(
                user_id=fake_user_id, template_name="test_template", db=db_session
            )

    async def test_send_notification_blocked_by_preferences(
        self,
        db_session: AsyncSession,
        user: User,
        notification_template: NotificationTemplate,
    ):
        """Test notification blocked by user preferences."""

        # Create preferences with system updates disabled
        preferences = NotificationPreference(user_id=user.id, system_updates=False)
        db_session.add(preferences)
        await db_session.commit()

        result = await notification_service.send_notification(
            user_id=user.id, template_name="test_template", db=db_session
        )

        assert result["success"] is False
        assert result["reason"] == "blocked_by_preferences"

    async def test_send_notification_quiet_hours(
        self,
        db_session: AsyncSession,
        user: User,
        notification_template: NotificationTemplate,
    ):
        """Test notification during quiet hours."""

        # Create preferences with quiet hours
        preferences = NotificationPreference(
            user_id=user.id,
            quiet_hours_start="22:00",
            quiet_hours_end="08:00",
            system_updates=True,
        )
        db_session.add(preferences)
        await db_session.commit()

        # Mock current time to be during quiet hours
        with patch("app.services.notification_service.datetime") as mock_datetime:
            mock_datetime.utcnow.return_value = datetime(2024, 1, 1, 23, 0, 0)  # 11 PM
            mock_datetime.strptime = datetime.strptime

            result = await notification_service.send_notification(
                user_id=user.id,
                template_name="test_template",
                priority=NotificationPriority.NORMAL,
                db=db_session,
            )

            assert result["success"] is False
            assert result["reason"] == "blocked_by_preferences"

    async def test_send_urgent_notification_during_quiet_hours(
        self,
        db_session: AsyncSession,
        user: User,
        notification_template: NotificationTemplate,
        notification_device: NotificationDevice,
    ):
        """Test urgent notification during quiet hours (should go through)."""

        # Create preferences with quiet hours
        preferences = NotificationPreference(
            user_id=user.id,
            quiet_hours_start="22:00",
            quiet_hours_end="08:00",
            system_updates=True,
            push_enabled=True,
        )
        db_session.add(preferences)
        await db_session.commit()

        with patch.object(
            notification_service.firebase, "send_notification"
        ) as mock_firebase:
            mock_firebase.return_value = {
                "success_count": 1,
                "failure_count": 0,
                "responses": [{"success": True, "message_id": "test_message_id"}],
            }

            # Mock current time to be during quiet hours
            with patch("app.services.notification_service.datetime") as mock_datetime:
                mock_datetime.utcnow.return_value = datetime(
                    2024, 1, 1, 23, 0, 0
                )  # 11 PM
                mock_datetime.strptime = datetime.strptime

                result = await notification_service.send_notification(
                    user_id=user.id,
                    template_name="test_template",
                    priority=NotificationPriority.URGENT,
                    db=db_session,
                )

                assert result["success"] is True

    async def test_send_whatsapp_notification(
        self,
        db_session: AsyncSession,
        user: User,
        notification_template: NotificationTemplate,
    ):
        """Test WhatsApp notification sending."""

        # Create preferences with WhatsApp enabled
        preferences = NotificationPreference(
            user_id=user.id, whatsapp_enabled=True, system_updates=True
        )
        db_session.add(preferences)
        await db_session.commit()

        with patch.object(
            notification_service.whatsapp, "send_text_message"
        ) as mock_whatsapp:
            mock_whatsapp.return_value = {
                "success": True,
                "message_id": "whatsapp_message_id",
            }

            result = await notification_service.send_notification(
                user_id=user.id,
                template_name="test_template",
                notification_types=[NotificationType.WHATSAPP],
                variables={"user_name": "Test User"},
                db=db_session,
            )

            assert result["success"] is True
            mock_whatsapp.assert_called_once()

    async def test_send_scheduled_notification(
        self,
        db_session: AsyncSession,
        user: User,
        notification_template: NotificationTemplate,
        notification_preferences: NotificationPreference,
    ):
        """Test scheduled notification."""

        future_time = datetime.utcnow() + timedelta(hours=1)

        result = await notification_service.send_notification(
            user_id=user.id,
            template_name="test_template",
            scheduled_at=future_time,
            db=db_session,
        )

        assert result["success"] is True

        # Check that notification was queued
        assert "notification_id" in result

    async def test_register_device_success(self, db_session: AsyncSession, user: User):
        """Test successful device registration."""

        result = await notification_service.register_device(
            user_id=user.id,
            device_token="new_device_token",
            device_type="ios",
            device_id="device_123",
            app_version="1.0.0",
            db=db_session,
        )

        assert result["success"] is True
        assert result["message"] == "Device registered successfully"

    async def test_register_existing_device(
        self,
        db_session: AsyncSession,
        user: User,
        notification_device: NotificationDevice,
    ):
        """Test registering an existing device (should update)."""

        result = await notification_service.register_device(
            user_id=user.id,
            device_token=notification_device.device_token,
            device_type="ios",  # Different type
            db=db_session,
        )

        assert result["success"] is True

        # Check that device was updated
        await db_session.refresh(notification_device)
        assert notification_device.device_type == "ios"

    async def test_get_user_notifications(self, db_session: AsyncSession, user: User):
        """Test getting user notifications."""

        # Create test notifications
        notification1 = Notification(
            user_id=user.id,
            notification_type=NotificationType.IN_APP,
            category=NotificationCategory.SYSTEM_UPDATE,
            title="Test Notification 1",
            body="Test body 1",
            status=NotificationStatus.DELIVERED,
        )
        notification2 = Notification(
            user_id=user.id,
            notification_type=NotificationType.IN_APP,
            category=NotificationCategory.SYSTEM_UPDATE,
            title="Test Notification 2",
            body="Test body 2",
            status=NotificationStatus.DELIVERED,
            read_at=datetime.utcnow(),
        )

        db_session.add_all([notification1, notification2])
        await db_session.commit()

        result = await notification_service.get_user_notifications(
            user_id=user.id, db=db_session
        )

        assert result["success"] is True
        assert len(result["notifications"]) == 2
        assert result["total"] == 2

    async def test_get_user_notifications_unread_only(
        self, db_session: AsyncSession, user: User
    ):
        """Test getting only unread notifications."""

        # Create test notifications
        notification1 = Notification(
            user_id=user.id,
            notification_type=NotificationType.IN_APP,
            category=NotificationCategory.SYSTEM_UPDATE,
            title="Unread Notification",
            body="Test body",
            status=NotificationStatus.DELIVERED,
        )
        notification2 = Notification(
            user_id=user.id,
            notification_type=NotificationType.IN_APP,
            category=NotificationCategory.SYSTEM_UPDATE,
            title="Read Notification",
            body="Test body",
            status=NotificationStatus.DELIVERED,
            read_at=datetime.utcnow(),
        )

        db_session.add_all([notification1, notification2])
        await db_session.commit()

        result = await notification_service.get_user_notifications(
            user_id=user.id, unread_only=True, db=db_session
        )

        assert result["success"] is True
        assert len(result["notifications"]) == 1
        assert result["notifications"][0]["title"] == "Unread Notification"

    async def test_template_rendering(
        self,
        db_session: AsyncSession,
        user: User,
        notification_template: NotificationTemplate,
        notification_preferences: NotificationPreference,
        notification_device: NotificationDevice,
    ):
        """Test template variable rendering."""

        with patch.object(
            notification_service.firebase, "send_notification"
        ) as mock_firebase:
            mock_firebase.return_value = {
                "success_count": 1,
                "failure_count": 0,
                "responses": [{"success": True, "message_id": "test_message_id"}],
            }

            result = await notification_service.send_notification(
                user_id=user.id,
                template_name="test_template",
                variables={"user_name": "John Doe"},
                db=db_session,
            )

            assert result["success"] is True

            # Check that template was rendered correctly
            call_args = mock_firebase.call_args
            assert "Hello John Doe" in call_args.kwargs["body"]

    async def test_rate_limiting(
        self,
        db_session: AsyncSession,
        user: User,
        notification_template: NotificationTemplate,
    ):
        """Test notification rate limiting."""

        # Create preferences with low limits
        preferences = NotificationPreference(
            user_id=user.id,
            max_hourly_notifications=1,
            system_updates=True,
            push_enabled=True,
        )
        db_session.add(preferences)
        await db_session.commit()

        # Create existing notification within the hour
        existing_notification = Notification(
            user_id=user.id,
            notification_type=NotificationType.PUSH,
            category=NotificationCategory.SYSTEM_UPDATE,
            title="Existing",
            body="Existing",
            status=NotificationStatus.SENT,
            created_at=datetime.utcnow() - timedelta(minutes=30),
        )
        db_session.add(existing_notification)
        await db_session.commit()

        # Try to send another notification (should be blocked)
        result = await notification_service.send_notification(
            user_id=user.id, template_name="test_template", db=db_session
        )

        assert result["success"] is False
        assert result["reason"] == "blocked_by_preferences"
