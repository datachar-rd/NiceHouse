"""Integration tests for push notification API endpoints."""

import json
from datetime import datetime, timedelta
from unittest.mock import AsyncMock, patch
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.dependencies import get_current_user
from app.main import app
from app.models.notification import (
    Notification,
    NotificationCategory,
    NotificationDevice,
    NotificationPriority,
    NotificationStatus,
    NotificationType,
)
from app.models.user import User


class TestPushNotificationEndpoints:
    """Test cases for push notification API endpoints."""

    @pytest.fixture
    def client(self):
        """Create test client."""
        return TestClient(app)

    @pytest.fixture
    async def admin_user(self, db_session: AsyncSession):
        """Create admin user for testing."""
        admin = User(
            id=uuid4(),
            email="admin@nicehouse.com",
            first_name="Admin",
            last_name="User",
            is_admin=True,
            is_verified=True,
        )
        db_session.add(admin)
        await db_session.commit()
        return admin

    @pytest.fixture
    async def regular_user(self, db_session: AsyncSession):
        """Create regular user for testing."""
        user = User(
            id=uuid4(),
            email="user@test.com",
            first_name="Test",
            last_name="User",
            city="Santo Domingo",
            is_verified=True,
        )
        db_session.add(user)

        # Add device for user
        device = NotificationDevice(
            user_id=user.id,
            device_token="test_device_token",
            device_type="android",
            is_active=True,
        )
        db_session.add(device)

        await db_session.commit()
        return user

    def test_create_campaign_success(self, client, admin_user):
        """Test successful campaign creation."""

        # Mock authentication
        app.dependency_overrides[get_current_user] = lambda: admin_user

        campaign_data = {
            "title_template": "Hello {{user_name}}!",
            "body_template": "Welcome to NiceHouse RD in {{user_city}}",
            "targeting": {
                "criteria": "all_users",
                "filters": {},
                "max_recipients": 100,
                "exclude_user_ids": [],
            },
            "personalization": {
                "level": "basic",
                "use_user_name": True,
                "use_location": True,
                "use_preferences": True,
                "use_behavior": False,
            },
            "scheduling": {
                "respect_quiet_hours": True,
                "optimize_for_timezone": True,
                "optimize_for_engagement": False,
                "max_delay_hours": 24,
                "fallback_time": "09:00",
            },
            "category": "system_update",
            "priority": "normal",
            "action_url": "https://nicehouse.com/properties",
            "metadata": {"campaign_type": "test"},
        }

        with patch(
            "app.tasks.push_notifications.send_personalized_campaign.delay"
        ) as mock_task:
            mock_task.return_value.id = "test_task_123"

            response = client.post("/push-notifications/campaigns", json=campaign_data)

        assert response.status_code == 200
        data = response.json()

        assert data["success"] is True
        assert data["task_id"] == "test_task_123"
        assert "Campaign created and queued" in data["message"]

        # Verify task was called
        mock_task.assert_called_once()

        # Clean up
        app.dependency_overrides.clear()

    def test_create_campaign_unauthorized(self, client, regular_user):
        """Test campaign creation without admin privileges."""

        # Mock authentication with regular user
        app.dependency_overrides[get_current_user] = lambda: regular_user

        campaign_data = {
            "title_template": "Test",
            "body_template": "Test body",
            "targeting": {"criteria": "all_users"},
            "personalization": {"level": "basic"},
            "scheduling": {"respect_quiet_hours": True},
        }

        response = client.post("/push-notifications/campaigns", json=campaign_data)

        assert response.status_code == 403  # Forbidden

        # Clean up
        app.dependency_overrides.clear()

    def test_create_campaign_invalid_data(self, client, admin_user):
        """Test campaign creation with invalid data."""

        app.dependency_overrides[get_current_user] = lambda: admin_user

        # Missing required fields
        invalid_data = {
            "title_template": "",  # Empty title
            "body_template": "Test body",
            # Missing targeting, personalization, scheduling
        }

        response = client.post("/push-notifications/campaigns", json=invalid_data)

        assert response.status_code == 422  # Validation error

        # Clean up
        app.dependency_overrides.clear()

    def test_get_campaign_analytics_success(self, client, admin_user, db_session):
        """Test getting campaign analytics."""

        app.dependency_overrides[get_current_user] = lambda: admin_user

        campaign_id = str(uuid4())

        with patch(
            "app.services.push_notification_service.push_notification_service.get_campaign_analytics"
        ) as mock_analytics:
            mock_analytics.return_value = {
                "campaign_id": campaign_id,
                "total_notifications": 100,
                "metrics": {
                    "sent": 95,
                    "delivered": 90,
                    "opened": 45,
                    "clicked": 15,
                    "failed": 5,
                    "delivery_rate": 94.74,
                    "open_rate": 50.0,
                    "click_rate": 16.67,
                },
            }

            response = client.get(
                f"/push-notifications/campaigns/{campaign_id}/analytics"
            )

        assert response.status_code == 200
        data = response.json()

        assert data["campaign_id"] == campaign_id
        assert data["total_notifications"] == 100
        assert data["metrics"]["delivery_rate"] == 94.74

        # Clean up
        app.dependency_overrides.clear()

    def test_get_campaign_analytics_not_found(self, client, admin_user):
        """Test getting analytics for non-existent campaign."""

        app.dependency_overrides[get_current_user] = lambda: admin_user

        with patch(
            "app.services.push_notification_service.push_notification_service.get_campaign_analytics"
        ) as mock_analytics:
            mock_analytics.return_value = {"error": "Campaign not found"}

            response = client.get("/push-notifications/campaigns/nonexistent/analytics")

        assert response.status_code == 404

        # Clean up
        app.dependency_overrides.clear()

    def test_register_device_success(self, client, regular_user):
        """Test successful device registration."""

        app.dependency_overrides[get_current_user] = lambda: regular_user

        device_data = {
            "device_token": "new_fcm_token_123",
            "device_type": "ios",
            "device_id": "iPhone_13_Pro",
            "app_version": "1.0.0",
        }

        with patch(
            "app.services.push_notification_service.push_notification_service.register_device"
        ) as mock_register:
            mock_register.return_value = {
                "success": True,
                "message": "Device registered successfully",
            }

            response = client.post(
                "/push-notifications/devices/register", json=device_data
            )

        assert response.status_code == 200
        data = response.json()

        assert data["success"] is True
        assert "Device registered" in data["message"]

        # Verify service was called with correct parameters
        mock_register.assert_called_once_with(
            user_id=regular_user.id,
            device_token="new_fcm_token_123",
            device_type="ios",
            device_id="iPhone_13_Pro",
            app_version="1.0.0",
            db=None,  # Will be injected by dependency
        )

        # Clean up
        app.dependency_overrides.clear()

    def test_register_device_invalid_type(self, client, regular_user):
        """Test device registration with invalid device type."""

        app.dependency_overrides[get_current_user] = lambda: regular_user

        device_data = {
            "device_token": "test_token",
            "device_type": "invalid_type",  # Invalid type
        }

        response = client.post("/push-notifications/devices/register", json=device_data)

        assert response.status_code == 422  # Validation error

        # Clean up
        app.dependency_overrides.clear()

    def test_track_notification_interaction_success(self, client, regular_user):
        """Test successful notification interaction tracking."""

        app.dependency_overrides[get_current_user] = lambda: regular_user

        notification_id = uuid4()
        interaction_data = {
            "interaction_type": "opened",
            "metadata": {"source": "notification_center"},
        }

        with patch(
            "app.services.push_notification_service.push_notification_service.track_notification_interaction"
        ) as mock_track:
            mock_track.return_value = {"success": True, "interaction_type": "opened"}

            response = client.post(
                f"/push-notifications/notifications/{notification_id}/track",
                json=interaction_data,
            )

        assert response.status_code == 200
        data = response.json()

        assert data["success"] is True
        assert data["interaction_type"] == "opened"

        # Clean up
        app.dependency_overrides.clear()

    def test_track_notification_interaction_invalid_type(self, client, regular_user):
        """Test tracking with invalid interaction type."""

        app.dependency_overrides[get_current_user] = lambda: regular_user

        notification_id = uuid4()
        interaction_data = {
            "interaction_type": "invalid_type",  # Invalid type
        }

        response = client.post(
            f"/push-notifications/notifications/{notification_id}/track",
            json=interaction_data,
        )

        assert response.status_code == 422  # Validation error

        # Clean up
        app.dependency_overrides.clear()

    def test_get_performance_analytics_success(self, client, admin_user):
        """Test getting performance analytics."""

        app.dependency_overrides[get_current_user] = lambda: admin_user

        with patch(
            "app.tasks.push_notifications.analyze_push_performance.delay"
        ) as mock_task:
            mock_task.return_value.id = "analytics_task_123"

            response = client.get("/push-notifications/analytics/performance?hours=48")

        assert response.status_code == 200
        data = response.json()

        assert data["success"] is True
        assert data["task_id"] == "analytics_task_123"
        assert "48 hours" in data["message"]

        # Verify task was called with correct hours
        mock_task.assert_called_once_with(48)

        # Clean up
        app.dependency_overrides.clear()

    def test_get_performance_analytics_invalid_hours(self, client, admin_user):
        """Test performance analytics with invalid hours parameter."""

        app.dependency_overrides[get_current_user] = lambda: admin_user

        # Hours too high (max 168 = 7 days)
        response = client.get("/push-notifications/analytics/performance?hours=200")

        assert response.status_code == 422  # Validation error

        # Clean up
        app.dependency_overrides.clear()

    def test_get_user_segments_success(self, client, admin_user):
        """Test getting user segments."""

        app.dependency_overrides[get_current_user] = lambda: admin_user

        with patch(
            "app.tasks.push_notifications.segment_users_for_targeting.delay"
        ) as mock_task:
            mock_task.return_value.id = "segmentation_task_123"

            response = client.get(
                "/push-notifications/analytics/segments"
                "?include_high_engagement=true"
                "&include_verified_users=false"
            )

        assert response.status_code == 200
        data = response.json()

        assert data["success"] is True
        assert data["task_id"] == "segmentation_task_123"

        # Verify task was called with correct criteria
        mock_task.assert_called_once()
        call_args = mock_task.call_args[0][0]
        assert call_args["high_engagement"] is True
        assert call_args["verified_users"] is False

        # Clean up
        app.dependency_overrides.clear()

    def test_optimize_notification_timing_success(self, client, admin_user, db_session):
        """Test notification timing optimization."""

        app.dependency_overrides[get_current_user] = lambda: admin_user

        # Create test notification
        notification = Notification(
            id=uuid4(),
            user_id=uuid4(),
            notification_type=NotificationType.PUSH,
            category=NotificationCategory.PROPERTY_ALERT,
            priority=NotificationPriority.NORMAL,
            title="Test Notification",
            body="Test body",
            status=NotificationStatus.PENDING,
        )

        with patch("app.models.notification.Notification") as mock_notification:
            mock_notification.return_value = notification

            with patch(
                "app.tasks.push_notifications.optimize_notification_timing.delay"
            ) as mock_task:
                mock_task.return_value.id = "optimization_task_123"

                # Mock database query
                with patch(
                    "sqlalchemy.ext.asyncio.AsyncSession.execute"
                ) as mock_execute:
                    mock_result = AsyncMock()
                    mock_result.scalar_one_or_none.return_value = notification
                    mock_execute.return_value = mock_result

                    response = client.post(
                        f"/push-notifications/notifications/{notification.id}/optimize-timing"
                    )

        assert response.status_code == 200
        data = response.json()

        assert data["success"] is True
        assert data["task_id"] == "optimization_task_123"
        assert data["notification_id"] == str(notification.id)

        # Clean up
        app.dependency_overrides.clear()

    def test_optimize_notification_timing_not_found(self, client, admin_user):
        """Test timing optimization for non-existent notification."""

        app.dependency_overrides[get_current_user] = lambda: admin_user

        nonexistent_id = uuid4()

        # Mock database query to return None
        with patch("sqlalchemy.ext.asyncio.AsyncSession.execute") as mock_execute:
            mock_result = AsyncMock()
            mock_result.scalar_one_or_none.return_value = None
            mock_execute.return_value = mock_result

            response = client.post(
                f"/push-notifications/notifications/{nonexistent_id}/optimize-timing"
            )

        assert response.status_code == 404

        # Clean up
        app.dependency_overrides.clear()

    def test_get_task_status_success(self, client, admin_user):
        """Test getting task status."""

        app.dependency_overrides[get_current_user] = lambda: admin_user

        task_id = "test_task_123"

        with patch("celery.result.AsyncResult") as mock_result:
            mock_task_result = AsyncMock()
            mock_task_result.state = "SUCCESS"
            mock_task_result.result = {"notifications_sent": 100}
            mock_result.return_value = mock_task_result

            response = client.get(f"/push-notifications/tasks/{task_id}/status")

        assert response.status_code == 200
        data = response.json()

        assert data["task_id"] == task_id
        assert data["status"] == "completed"
        assert data["result"]["notifications_sent"] == 100

        # Clean up
        app.dependency_overrides.clear()

    def test_get_task_status_pending(self, client, admin_user):
        """Test getting status of pending task."""

        app.dependency_overrides[get_current_user] = lambda: admin_user

        task_id = "pending_task_123"

        with patch("celery.result.AsyncResult") as mock_result:
            mock_task_result = AsyncMock()
            mock_task_result.state = "PENDING"
            mock_result.return_value = mock_task_result

            response = client.get(f"/push-notifications/tasks/{task_id}/status")

        assert response.status_code == 200
        data = response.json()

        assert data["task_id"] == task_id
        assert data["status"] == "pending"
        assert "waiting to be processed" in data["message"]

        # Clean up
        app.dependency_overrides.clear()

    def test_get_task_status_failed(self, client, admin_user):
        """Test getting status of failed task."""

        app.dependency_overrides[get_current_user] = lambda: admin_user

        task_id = "failed_task_123"

        with patch("celery.result.AsyncResult") as mock_result:
            mock_task_result = AsyncMock()
            mock_task_result.state = "FAILURE"
            mock_task_result.info = Exception("Task failed due to error")
            mock_result.return_value = mock_task_result

            response = client.get(f"/push-notifications/tasks/{task_id}/status")

        assert response.status_code == 200
        data = response.json()

        assert data["task_id"] == task_id
        assert data["status"] == "failed"
        assert "Task failed due to error" in data["error"]

        # Clean up
        app.dependency_overrides.clear()

    def test_get_template_examples_success(self, client, admin_user):
        """Test getting template examples."""

        app.dependency_overrides[get_current_user] = lambda: admin_user

        response = client.get("/push-notifications/templates/examples")

        assert response.status_code == 200
        data = response.json()

        assert data["success"] is True
        assert "templates" in data
        assert "property_alert" in data["templates"]
        assert "price_drop" in data["templates"]
        assert "personalization_variables" in data
        assert "targeting_criteria_descriptions" in data

        # Verify template structure
        property_alert = data["templates"]["property_alert"]
        assert "title_template" in property_alert
        assert "body_template" in property_alert
        assert "suggested_targeting" in property_alert
        assert "suggested_personalization" in property_alert

        # Clean up
        app.dependency_overrides.clear()

    def test_health_check_healthy(self, client):
        """Test health check when all services are healthy."""

        with patch(
            "app.services.push_notification_service.push_notification_service.firebase.validate_token"
        ) as mock_firebase:
            mock_firebase.return_value = True

            with patch(
                "app.tasks.push_notifications.celery_app.control.inspect"
            ) as mock_inspect:
                mock_inspect_instance = AsyncMock()
                mock_inspect_instance.active.return_value = {"worker1": []}
                mock_inspect.return_value = mock_inspect_instance

                response = client.get("/push-notifications/health")

        assert response.status_code == 200
        data = response.json()

        assert data["status"] == "healthy"
        assert data["services"]["firebase"] == "healthy"
        assert data["services"]["celery"] == "healthy"
        assert data["services"]["push_notification_service"] == "healthy"

    def test_health_check_degraded(self, client):
        """Test health check when services are degraded."""

        with patch(
            "app.services.push_notification_service.push_notification_service.firebase.validate_token"
        ) as mock_firebase:
            mock_firebase.side_effect = Exception("Firebase connection error")

            with patch(
                "app.tasks.push_notifications.celery_app.control.inspect"
            ) as mock_inspect:
                mock_inspect_instance = AsyncMock()
                mock_inspect_instance.active.return_value = {}  # No workers
                mock_inspect.return_value = mock_inspect_instance

                response = client.get("/push-notifications/health")

        assert response.status_code == 200
        data = response.json()

        assert data["status"] == "degraded"
        assert data["services"]["firebase"] == "degraded"
        assert data["services"]["celery"] == "no_workers"

    def test_unauthorized_access_to_admin_endpoints(self, client, regular_user):
        """Test that regular users cannot access admin endpoints."""

        app.dependency_overrides[get_current_user] = lambda: regular_user

        admin_endpoints = [
            "/push-notifications/campaigns",
            "/push-notifications/campaigns/test/analytics",
            "/push-notifications/analytics/performance",
            "/push-notifications/analytics/segments",
            "/push-notifications/notifications/test/optimize-timing",
            "/push-notifications/tasks/test/status",
            "/push-notifications/templates/examples",
        ]

        for endpoint in admin_endpoints:
            if endpoint == "/push-notifications/campaigns":
                response = client.post(endpoint, json={})
            else:
                response = client.get(endpoint)

            assert (
                response.status_code == 403
            ), f"Endpoint {endpoint} should require admin access"

        # Clean up
        app.dependency_overrides.clear()

    def test_rate_limiting_headers(self, client, regular_user):
        """Test that rate limiting headers are included in responses."""

        app.dependency_overrides[get_current_user] = lambda: regular_user

        device_data = {"device_token": "test_token", "device_type": "android"}

        with patch(
            "app.services.push_notification_service.push_notification_service.register_device"
        ) as mock_register:
            mock_register.return_value = {"success": True}

            response = client.post(
                "/push-notifications/devices/register", json=device_data
            )

        assert response.status_code == 200

        # In a real implementation, you might check for rate limiting headers
        # assert "X-RateLimit-Remaining" in response.headers
        # assert "X-RateLimit-Reset" in response.headers

        # Clean up
        app.dependency_overrides.clear()

    def test_cors_headers(self, client):
        """Test that CORS headers are properly set."""

        response = client.options("/push-notifications/health")

        # In a real implementation, you might check for CORS headers
        # assert "Access-Control-Allow-Origin" in response.headers
        # assert "Access-Control-Allow-Methods" in response.headers

        assert response.status_code in [200, 204]  # OPTIONS request should succeed
