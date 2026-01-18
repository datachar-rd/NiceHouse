"""
Integration tests for notification system across all channels
"""

import asyncio
from datetime import datetime, timedelta
from unittest.mock import AsyncMock, patch

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.notification import Notification, NotificationPreference
from app.services.firebase_service import FirebaseService
from app.services.notification_service import NotificationService
from app.services.whatsapp_service import WhatsAppService


@pytest.mark.asyncio
class TestNotificationIntegration:
    """Test notification delivery across all channels"""

    async def test_multi_channel_notification_delivery(
        self,
        async_client: AsyncClient,
        db_session: AsyncSession,
        test_user_token: str,
        mock_external_services,
    ):
        """Test notifications are delivered via push, WhatsApp, and in-app"""

        # Step 1: Configure user for multi-channel notifications
        preferences_data = {
            "push_enabled": True,
            "whatsapp_enabled": True,
            "whatsapp_number": "+18091234567",
            "email_enabled": True,
            "notification_types": ["tour_confirmed", "chat_message", "price_alert"],
            "quiet_hours_start": "22:00",
            "quiet_hours_end": "08:00",
        }

        preferences_response = await async_client.put(
            "/api/v1/notifications/preferences",
            json=preferences_data,
            headers={"Authorization": f"Bearer {test_user_token}"},
        )
        assert preferences_response.status_code == 200

        # Step 2: Send a notification
        notification_data = {
            "notification_type": "tour_confirmed",
            "title": "Tour Confirmado",
            "body": "Tu tour ha sido confirmado para mañana a las 3 PM",
            "data": {"tour_id": "tour-123", "property_id": "prop-123"},
            "channels": ["push", "whatsapp", "in_app"],
        }

        notification_response = await async_client.post(
            "/api/v1/notifications/send",
            json=notification_data,
            headers={"Authorization": f"Bearer {test_user_token}"},
        )
        assert notification_response.status_code == 201
        notification_id = notification_response.json()["id"]

        # Step 3: Wait for background processing
        await asyncio.sleep(1)

        # Step 4: Verify in-app notification was created
        in_app_response = await async_client.get(
            "/api/v1/notifications/my",
            headers={"Authorization": f"Bearer {test_user_token}"},
        )
        assert in_app_response.status_code == 200
        notifications = in_app_response.json()["notifications"]

        tour_notifications = [
            n for n in notifications if n["notification_type"] == "tour_confirmed"
        ]
        assert len(tour_notifications) > 0

        # Step 5: Check delivery status
        delivery_response = await async_client.get(
            f"/api/v1/notifications/{notification_id}/delivery-status",
            headers={"Authorization": f"Bearer {test_user_token}"},
        )
        assert delivery_response.status_code == 200

        delivery_status = delivery_response.json()
        assert "push" in delivery_status["channels"]
        assert "whatsapp" in delivery_status["channels"]
        assert "in_app" in delivery_status["channels"]

    async def test_contextual_notification_triggers(
        self,
        async_client: AsyncClient,
        db_session: AsyncSession,
        test_user_token: str,
        test_property_id: str,
    ):
        """Test contextual notifications are triggered correctly"""

        # Step 1: Add property to favorites
        favorite_response = await async_client.post(
            f"/api/v1/properties/{test_property_id}/favorite",
            headers={"Authorization": f"Bearer {test_user_token}"},
        )
        assert favorite_response.status_code == 200

        # Step 2: Create a saved search
        saved_search_data = {
            "name": "Apartamentos en Piantini",
            "filters": {
                "property_type": "apartment",
                "location": "Piantini",
                "min_price": 100000,
                "max_price": 200000,
            },
            "notification_enabled": True,
        }

        search_response = await async_client.post(
            "/api/v1/saved-searches",
            json=saved_search_data,
            headers={"Authorization": f"Bearer {test_user_token}"},
        )
        assert search_response.status_code == 201

        # Step 3: Simulate price change on favorited property
        price_update_response = await async_client.patch(
            f"/api/v1/properties/{test_property_id}",
            json={"price": 140000},  # Price reduction
            headers={"Authorization": f"Bearer {test_user_token}"},
        )

        # Step 4: Wait for contextual notification processing
        await asyncio.sleep(2)

        # Step 5: Check for price change notification
        notifications_response = await async_client.get(
            "/api/v1/notifications/my",
            params={"notification_type": "price_change"},
            headers={"Authorization": f"Bearer {test_user_token}"},
        )
        assert notifications_response.status_code == 200

        price_notifications = notifications_response.json()["notifications"]
        assert len(price_notifications) > 0
        assert "precio" in price_notifications[0]["body"].lower()

    async def test_notification_preferences_respect(
        self, async_client: AsyncClient, db_session: AsyncSession, test_user_token: str
    ):
        """Test that notification preferences are respected"""

        # Step 1: Set restrictive preferences
        preferences_data = {
            "push_enabled": False,
            "whatsapp_enabled": False,
            "email_enabled": True,
            "notification_types": ["tour_confirmed"],  # Only tour confirmations
            "quiet_hours_start": "20:00",
            "quiet_hours_end": "10:00",  # Long quiet period
        }

        await async_client.put(
            "/api/v1/notifications/preferences",
            json=preferences_data,
            headers={"Authorization": f"Bearer {test_user_token}"},
        )

        # Step 2: Try to send a chat message notification (should be filtered)
        chat_notification = {
            "notification_type": "chat_message",
            "title": "Nuevo Mensaje",
            "body": "Tienes un nuevo mensaje",
            "channels": ["push", "whatsapp", "email"],
        }

        response = await async_client.post(
            "/api/v1/notifications/send",
            json=chat_notification,
            headers={"Authorization": f"Bearer {test_user_token}"},
        )

        # Should be rejected or filtered
        assert response.status_code in [
            400,
            202,
        ]  # Bad request or accepted but filtered

        # Step 3: Send allowed notification type
        tour_notification = {
            "notification_type": "tour_confirmed",
            "title": "Tour Confirmado",
            "body": "Tu tour ha sido confirmado",
            "channels": ["email"],  # Only allowed channel
        }

        response = await async_client.post(
            "/api/v1/notifications/send",
            json=tour_notification,
            headers={"Authorization": f"Bearer {test_user_token}"},
        )
        assert response.status_code == 201

        # Step 4: Verify only email channel was used
        notification_id = response.json()["id"]
        delivery_response = await async_client.get(
            f"/api/v1/notifications/{notification_id}/delivery-status",
            headers={"Authorization": f"Bearer {test_user_token}"},
        )

        delivery_status = delivery_response.json()
        assert "email" in delivery_status["channels"]
        assert "push" not in delivery_status["channels"]
        assert "whatsapp" not in delivery_status["channels"]

    async def test_notification_batching_and_rate_limiting(
        self, async_client: AsyncClient, db_session: AsyncSession, test_user_token: str
    ):
        """Test notification batching and rate limiting"""

        # Step 1: Send multiple notifications rapidly
        notifications = []
        for i in range(10):
            notification_data = {
                "notification_type": "system_update",
                "title": f"Update {i}",
                "body": f"System update message {i}",
                "channels": ["in_app"],
            }

            response = await async_client.post(
                "/api/v1/notifications/send",
                json=notification_data,
                headers={"Authorization": f"Bearer {test_user_token}"},
            )
            notifications.append(response.json()["id"])

        # Step 2: Wait for batch processing
        await asyncio.sleep(3)

        # Step 3: Check that notifications were batched/rate limited
        delivery_stats_response = await async_client.get(
            "/api/v1/notifications/delivery-stats",
            headers={"Authorization": f"Bearer {test_user_token}"},
        )
        assert delivery_stats_response.status_code == 200

        stats = delivery_stats_response.json()
        assert stats["batched_notifications"] > 0
        assert stats["rate_limited_notifications"] >= 0

    async def test_notification_retry_mechanism(
        self, async_client: AsyncClient, db_session: AsyncSession, test_user_token: str
    ):
        """Test notification retry mechanism for failed deliveries"""

        # Mock external service failure
        with patch(
            "app.services.firebase_service.FirebaseService.send_push_notification"
        ) as mock_firebase:
            mock_firebase.side_effect = Exception("Service unavailable")

            # Step 1: Send notification that will fail
            notification_data = {
                "notification_type": "test_retry",
                "title": "Test Retry",
                "body": "This notification should be retried",
                "channels": ["push"],
            }

            response = await async_client.post(
                "/api/v1/notifications/send",
                json=notification_data,
                headers={"Authorization": f"Bearer {test_user_token}"},
            )
            assert response.status_code == 201
            notification_id = response.json()["id"]

            # Step 2: Wait for initial attempt and retry
            await asyncio.sleep(5)

            # Step 3: Check retry status
            retry_response = await async_client.get(
                f"/api/v1/notifications/{notification_id}/retry-status",
                headers={"Authorization": f"Bearer {test_user_token}"},
            )
            assert retry_response.status_code == 200

            retry_status = retry_response.json()
            assert retry_status["retry_count"] > 0
            assert retry_status["status"] in ["retrying", "failed"]

    async def test_whatsapp_opt_in_workflow(
        self, async_client: AsyncClient, db_session: AsyncSession, test_user_token: str
    ):
        """Test WhatsApp opt-in workflow"""

        # Step 1: Request WhatsApp opt-in
        opt_in_response = await async_client.post(
            "/api/v1/whatsapp/opt-in",
            json={"phone_number": "+18091234567"},
            headers={"Authorization": f"Bearer {test_user_token}"},
        )
        assert opt_in_response.status_code == 200

        opt_in_data = opt_in_response.json()
        assert "verification_code" in opt_in_data

        # Step 2: Verify opt-in code
        verify_response = await async_client.post(
            "/api/v1/whatsapp/verify-opt-in",
            json={
                "phone_number": "+18091234567",
                "verification_code": opt_in_data["verification_code"],
            },
            headers={"Authorization": f"Bearer {test_user_token}"},
        )
        assert verify_response.status_code == 200

        # Step 3: Check that WhatsApp is now enabled
        preferences_response = await async_client.get(
            "/api/v1/notifications/preferences",
            headers={"Authorization": f"Bearer {test_user_token}"},
        )

        preferences = preferences_response.json()
        assert preferences["whatsapp_enabled"] is True
        assert preferences["whatsapp_number"] == "+18091234567"

        # Step 4: Send WhatsApp notification
        notification_data = {
            "notification_type": "welcome",
            "title": "Bienvenido",
            "body": "WhatsApp notifications habilitadas",
            "channels": ["whatsapp"],
        }

        response = await async_client.post(
            "/api/v1/notifications/send",
            json=notification_data,
            headers={"Authorization": f"Bearer {test_user_token}"},
        )
        assert response.status_code == 201

    async def test_notification_analytics_tracking(
        self, async_client: AsyncClient, db_session: AsyncSession, test_user_token: str
    ):
        """Test notification analytics and tracking"""

        # Step 1: Send tracked notification
        notification_data = {
            "notification_type": "promotional",
            "title": "Nueva Propiedad",
            "body": "Encontramos una propiedad que te puede interesar",
            "data": {"property_id": "prop-123"},
            "channels": ["push", "in_app"],
            "track_engagement": True,
        }

        response = await async_client.post(
            "/api/v1/notifications/send",
            json=notification_data,
            headers={"Authorization": f"Bearer {test_user_token}"},
        )
        assert response.status_code == 201
        notification_id = response.json()["id"]

        # Step 2: Simulate notification interaction
        interaction_response = await async_client.post(
            f"/api/v1/notifications/{notification_id}/interact",
            json={
                "interaction_type": "clicked",
                "timestamp": datetime.utcnow().isoformat(),
            },
            headers={"Authorization": f"Bearer {test_user_token}"},
        )
        assert interaction_response.status_code == 200

        # Step 3: Check analytics
        analytics_response = await async_client.get(
            "/api/v1/notifications/analytics",
            params={
                "notification_type": "promotional",
                "date_from": (datetime.utcnow() - timedelta(days=1)).isoformat(),
                "date_to": datetime.utcnow().isoformat(),
            },
            headers={"Authorization": f"Bearer {test_user_token}"},
        )
        assert analytics_response.status_code == 200

        analytics = analytics_response.json()
        assert analytics["total_sent"] >= 1
        assert analytics["total_delivered"] >= 1
        assert analytics["total_clicked"] >= 1
        assert analytics["click_rate"] > 0


@pytest.mark.asyncio
class TestNotificationPerformance:
    """Test notification system performance"""

    async def test_bulk_notification_performance(
        self,
        async_client: AsyncClient,
        db_session: AsyncSession,
        test_user_token: str,
        performance_monitor,
    ):
        """Test bulk notification sending performance"""

        # Create bulk notification data
        bulk_data = {
            "notification_type": "bulk_update",
            "title": "System Update",
            "body": "Important system update for all users",
            "channels": ["push", "in_app"],
            "user_segments": ["all_users"],
        }

        performance_monitor.start()

        response = await async_client.post(
            "/api/v1/notifications/send-bulk",
            json=bulk_data,
            headers={"Authorization": f"Bearer {test_user_token}"},
        )

        performance_monitor.stop()

        assert response.status_code == 202  # Accepted for processing

        # Should complete within reasonable time
        performance_monitor.assert_performance(max_time=5.0)

        # Check processing status
        job_id = response.json()["job_id"]
        status_response = await async_client.get(
            f"/api/v1/notifications/bulk-status/{job_id}",
            headers={"Authorization": f"Bearer {test_user_token}"},
        )

        assert status_response.status_code == 200
        status = status_response.json()
        assert status["status"] in ["processing", "completed"]

    async def test_notification_queue_performance(
        self, async_client: AsyncClient, db_session: AsyncSession, test_user_token: str
    ):
        """Test notification queue processing performance"""

        # Send multiple notifications concurrently
        tasks = []
        for i in range(50):
            notification_data = {
                "notification_type": "performance_test",
                "title": f"Test {i}",
                "body": f"Performance test notification {i}",
                "channels": ["in_app"],
            }

            task = async_client.post(
                "/api/v1/notifications/send",
                json=notification_data,
                headers={"Authorization": f"Bearer {test_user_token}"},
            )
            tasks.append(task)

        # Execute all requests concurrently
        responses = await asyncio.gather(*tasks)

        # Verify all were accepted
        for response in responses:
            assert response.status_code == 201

        # Wait for queue processing
        await asyncio.sleep(10)

        # Check queue metrics
        metrics_response = await async_client.get(
            "/api/v1/notifications/queue-metrics",
            headers={"Authorization": f"Bearer {test_user_token}"},
        )
        assert metrics_response.status_code == 200

        metrics = metrics_response.json()
        assert metrics["processed_count"] >= 50
        assert (
            metrics["average_processing_time"] < 1.0
        )  # Less than 1 second per notification
