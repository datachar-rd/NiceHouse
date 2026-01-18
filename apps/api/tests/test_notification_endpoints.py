"""Tests for notification endpoints."""

from datetime import datetime, timedelta
from unittest.mock import patch
from uuid import uuid4

import pytest
from fastapi import status
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.notification import (
    Notification,
    NotificationCategory,
    NotificationDevice,
    NotificationPreference,
    NotificationStatus,
    NotificationTemplate,
    NotificationType,
)
from app.models.user import User


class TestNotificationEndpoints:
    """Test notification API endpoints."""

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

    async def test_register_device_success(self, client: AsyncClient, user: User):
        """Test successful device registration."""

        with patch("app.auth.dependencies.get_current_user", return_value=user):
            response = await client.post(
                "/api/v1/notifications/register-device",
                json={
                    "device_token": "test_device_token_123",
                    "device_type": "android",
                    "device_id": "device_123",
                    "app_version": "1.0.0",
                },
            )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["success"] is True
        assert data["message"] == "Device registered successfully"

    async def test_register_device_invalid_data(self, client: AsyncClient, user: User):
        """Test device registration with invalid data."""

        with patch("app.auth.dependencies.get_current_user", return_value=user):
            response = await client.post(
                "/api/v1/notifications/register-device",
                json={
                    "device_type": "android"
                    # Missing required device_token
                },
            )

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    async def test_unregister_device_success(
        self, client: AsyncClient, user: User, db_session: AsyncSession
    ):
        """Test successful device unregistration."""

        # Create device
        device = NotificationDevice(
            user_id=user.id,
            device_token="test_device_token",
            device_type="android",
            is_active=True,
        )
        db_session.add(device)
        await db_session.commit()

        with patch("app.auth.dependencies.get_current_user", return_value=user):
            response = await client.delete(
                f"/api/v1/notifications/devices/{device.device_token}"
            )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["success"] is True

    async def test_unregister_device_not_found(self, client: AsyncClient, user: User):
        """Test unregistering non-existent device."""

        with patch("app.auth.dependencies.get_current_user", return_value=user):
            response = await client.delete(
                "/api/v1/notifications/devices/nonexistent_token"
            )

        assert response.status_code == status.HTTP_404_NOT_FOUND

    async def test_get_notifications_success(
        self, client: AsyncClient, user: User, db_session: AsyncSession
    ):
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

        with patch("app.auth.dependencies.get_current_user", return_value=user):
            response = await client.get("/api/v1/notifications/")

        assert response.status_code == status.HTTP_200_OK
        data = response.json()

        assert len(data["notifications"]) == 2
        assert data["total"] == 2
        assert data["unread_count"] == 1

    async def test_get_notifications_unread_only(
        self, client: AsyncClient, user: User, db_session: AsyncSession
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

        with patch("app.auth.dependencies.get_current_user", return_value=user):
            response = await client.get(
                "/api/v1/notifications/", params={"unread_only": True}
            )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()

        assert len(data["notifications"]) == 1
        assert data["notifications"][0]["title"] == "Unread Notification"

    async def test_mark_notification_read(
        self, client: AsyncClient, user: User, db_session: AsyncSession
    ):
        """Test marking notification as read."""

        # Create unread notification
        notification = Notification(
            user_id=user.id,
            notification_type=NotificationType.IN_APP,
            category=NotificationCategory.SYSTEM_UPDATE,
            title="Test Notification",
            body="Test body",
            status=NotificationStatus.DELIVERED,
        )
        db_session.add(notification)
        await db_session.commit()

        with patch("app.auth.dependencies.get_current_user", return_value=user):
            response = await client.patch(
                f"/api/v1/notifications/{notification.id}/read"
            )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["success"] is True

        # Check that notification was marked as read
        await db_session.refresh(notification)
        assert notification.read_at is not None

    async def test_mark_notification_read_not_found(
        self, client: AsyncClient, user: User
    ):
        """Test marking non-existent notification as read."""

        fake_id = uuid4()

        with patch("app.auth.dependencies.get_current_user", return_value=user):
            response = await client.patch(f"/api/v1/notifications/{fake_id}/read")

        assert response.status_code == status.HTTP_404_NOT_FOUND

    async def test_mark_all_notifications_read(
        self, client: AsyncClient, user: User, db_session: AsyncSession
    ):
        """Test marking all notifications as read."""

        # Create unread notifications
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
        )

        db_session.add_all([notification1, notification2])
        await db_session.commit()

        with patch("app.auth.dependencies.get_current_user", return_value=user):
            response = await client.patch("/api/v1/notifications/mark-all-read")

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["success"] is True

        # Check that all notifications were marked as read
        await db_session.refresh(notification1)
        await db_session.refresh(notification2)
        assert notification1.read_at is not None
        assert notification2.read_at is not None

    async def test_get_notification_preferences_default(
        self, client: AsyncClient, user: User
    ):
        """Test getting default notification preferences."""

        with patch("app.auth.dependencies.get_current_user", return_value=user):
            response = await client.get("/api/v1/notifications/preferences")

        assert response.status_code == status.HTTP_200_OK
        data = response.json()

        # Check default values
        assert data["push_enabled"] is True
        assert data["email_enabled"] is True
        assert data["system_updates"] is True

    async def test_get_notification_preferences_existing(
        self, client: AsyncClient, user: User, db_session: AsyncSession
    ):
        """Test getting existing notification preferences."""

        # Create preferences
        preferences = NotificationPreference(
            user_id=user.id, push_enabled=False, email_enabled=True, marketing=True
        )
        db_session.add(preferences)
        await db_session.commit()

        with patch("app.auth.dependencies.get_current_user", return_value=user):
            response = await client.get("/api/v1/notifications/preferences")

        assert response.status_code == status.HTTP_200_OK
        data = response.json()

        assert data["push_enabled"] is False
        assert data["email_enabled"] is True
        assert data["marketing"] is True

    async def test_update_notification_preferences(
        self, client: AsyncClient, user: User, db_session: AsyncSession
    ):
        """Test updating notification preferences."""

        with patch("app.auth.dependencies.get_current_user", return_value=user):
            response = await client.patch(
                "/api/v1/notifications/preferences",
                json={
                    "push_enabled": False,
                    "marketing": True,
                    "quiet_hours_start": "22:00",
                    "quiet_hours_end": "08:00",
                },
            )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["success"] is True

    async def test_update_notification_preferences_invalid_time(
        self, client: AsyncClient, user: User
    ):
        """Test updating preferences with invalid time format."""

        with patch("app.auth.dependencies.get_current_user", return_value=user):
            response = await client.patch(
                "/api/v1/notifications/preferences",
                json={"quiet_hours_start": "25:00"},  # Invalid time
            )

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    async def test_get_notification_templates(
        self,
        client: AsyncClient,
        user: User,
        notification_template: NotificationTemplate,
    ):
        """Test getting notification templates."""

        with patch("app.auth.dependencies.get_current_user", return_value=user):
            response = await client.get("/api/v1/notifications/templates")

        assert response.status_code == status.HTTP_200_OK
        data = response.json()

        assert len(data["templates"]) >= 1
        template = data["templates"][0]
        assert "name" in template
        assert "category" in template
        assert "variables" in template

    async def test_get_notification_templates_filtered(
        self,
        client: AsyncClient,
        user: User,
        notification_template: NotificationTemplate,
    ):
        """Test getting filtered notification templates."""

        with patch("app.auth.dependencies.get_current_user", return_value=user):
            response = await client.get(
                "/api/v1/notifications/templates", params={"category": "SYSTEM_UPDATE"}
            )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()

        assert len(data["templates"]) >= 1
        for template in data["templates"]:
            assert template["category"] == "SYSTEM_UPDATE"

    async def test_send_notification_success(
        self,
        client: AsyncClient,
        user: User,
        notification_template: NotificationTemplate,
    ):
        """Test sending notification via API."""

        with patch(
            "app.services.notification_service.notification_service.send_notification"
        ) as mock_send:
            mock_send.return_value = {
                "success": True,
                "notification_id": str(uuid4()),
                "results": {"push": {"success": True}},
            }

            with patch("app.auth.dependencies.get_current_user", return_value=user):
                response = await client.post(
                    "/api/v1/notifications/send",
                    json={
                        "template_name": "test_template",
                        "variables": {"user_name": "Test User"},
                    },
                )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["success"] is True
        assert "notification_id" in data

    async def test_send_notification_invalid_template(
        self, client: AsyncClient, user: User
    ):
        """Test sending notification with invalid template."""

        with patch(
            "app.services.notification_service.notification_service.send_notification"
        ) as mock_send:
            mock_send.side_effect = Exception("Template not found")

            with patch("app.auth.dependencies.get_current_user", return_value=user):
                response = await client.post(
                    "/api/v1/notifications/send",
                    json={"template_name": "nonexistent_template"},
                )

        assert response.status_code == status.HTTP_500_INTERNAL_SERVER_ERROR

    async def test_get_notification_stats(
        self, client: AsyncClient, user: User, db_session: AsyncSession
    ):
        """Test getting notification statistics."""

        # Create test data
        notification = Notification(
            user_id=user.id,
            notification_type=NotificationType.IN_APP,
            category=NotificationCategory.SYSTEM_UPDATE,
            title="Test",
            body="Test",
            status=NotificationStatus.DELIVERED,
        )
        device = NotificationDevice(
            user_id=user.id,
            device_token="test_token",
            device_type="android",
            is_active=True,
        )

        db_session.add_all([notification, device])
        await db_session.commit()

        with patch("app.auth.dependencies.get_current_user", return_value=user):
            response = await client.get("/api/v1/notifications/stats")

        assert response.status_code == status.HTTP_200_OK
        data = response.json()

        assert "total_notifications" in data
        assert "unread_count" in data
        assert "active_devices" in data
        assert "status_counts" in data

        assert data["total_notifications"] >= 1
        assert data["active_devices"] >= 1

    async def test_endpoints_require_authentication(self, client: AsyncClient):
        """Test that notification endpoints require authentication."""

        endpoints = [
            ("POST", "/api/v1/notifications/register-device"),
            ("GET", "/api/v1/notifications/"),
            ("GET", "/api/v1/notifications/preferences"),
            ("PATCH", "/api/v1/notifications/preferences"),
            ("GET", "/api/v1/notifications/templates"),
            ("POST", "/api/v1/notifications/send"),
            ("GET", "/api/v1/notifications/stats"),
        ]

        for method, endpoint in endpoints:
            if method == "GET":
                response = await client.get(endpoint)
            elif method == "POST":
                response = await client.post(endpoint, json={})
            elif method == "PATCH":
                response = await client.patch(endpoint, json={})

            assert response.status_code in [
                status.HTTP_401_UNAUTHORIZED,
                status.HTTP_403_FORBIDDEN,
            ]
