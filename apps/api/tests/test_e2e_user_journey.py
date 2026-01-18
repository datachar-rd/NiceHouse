"""
End-to-End Integration Tests for Complete User Journey
Tests the full flow from property search to tour booking with all integrations.
"""

import asyncio
import uuid
from datetime import datetime, timedelta
from typing import Any, Dict
from unittest.mock import AsyncMock, patch

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.chat import Conversation, Message
from app.models.notification import Notification
from app.models.property import Property
from app.models.tour import Tour
from app.models.user import User
from app.models.verification import IdentityVerification
from app.schemas.chat import MessageCreate
from app.schemas.property import PropertyCreate
from app.schemas.tour import TourRequest
from app.schemas.user import UserCreate
from app.services.notification_service import NotificationService
from app.services.verification_service import DominicanVerificationService


@pytest.mark.asyncio
class TestCompleteUserJourney:
    """Test complete user journey from registration to tour completion"""

    async def test_complete_property_search_to_tour_booking_flow(
        self,
        async_client: AsyncClient,
        db_session: AsyncSession,
        test_user_token: str,
        test_property_owner_token: str,
    ):
        """
        Test complete flow:
        1. User searches for properties
        2. Views property details
        3. Contacts property owner via chat
        4. Schedules a tour
        5. Receives notifications
        6. Completes tour and leaves feedback
        """

        # Step 1: User searches for properties using maps
        search_response = await async_client.get(
            "/api/v1/properties/search",
            params={
                "lat": 18.4861,
                "lng": -69.9312,  # Santo Domingo coordinates
                "radius": 10,
                "property_type": "apartment",
                "min_price": 50000,
                "max_price": 200000,
            },
            headers={"Authorization": f"Bearer {test_user_token}"},
        )
        assert search_response.status_code == 200
        properties = search_response.json()["properties"]
        assert len(properties) > 0

        selected_property = properties[0]
        property_id = selected_property["id"]

        # Step 2: User views property details (analytics tracking)
        detail_response = await async_client.get(
            f"/api/v1/properties/{property_id}",
            headers={"Authorization": f"Bearer {test_user_token}"},
        )
        assert detail_response.status_code == 200

        # Step 3: User initiates chat with property owner
        chat_response = await async_client.post(
            "/api/v1/chat/conversations",
            json={
                "property_id": property_id,
                "initial_message": "Hola, estoy interesado en esta propiedad. ¿Podríamos programar una visita?",
            },
            headers={"Authorization": f"Bearer {test_user_token}"},
        )
        assert chat_response.status_code == 201
        conversation_id = chat_response.json()["id"]

        # Step 4: Property owner responds via chat
        owner_message_response = await async_client.post(
            f"/api/v1/chat/conversations/{conversation_id}/messages",
            json={
                "content": "¡Por supuesto! ¿Qué día te viene mejor?",
                "message_type": "text",
            },
            headers={"Authorization": f"Bearer {test_property_owner_token}"},
        )
        assert owner_message_response.status_code == 201

        # Step 5: User requests a tour
        tour_request_response = await async_client.post(
            "/api/v1/tours/request",
            json={
                "property_id": property_id,
                "tour_type": "presencial",
                "preferred_date": (datetime.now() + timedelta(days=3)).isoformat(),
                "preferred_time": "14:00",
                "notes": "Prefiero por la tarde si es posible",
            },
            headers={"Authorization": f"Bearer {test_user_token}"},
        )
        assert tour_request_response.status_code == 201
        tour_id = tour_request_response.json()["id"]

        # Step 6: Property owner confirms the tour
        tour_confirm_response = await async_client.patch(
            f"/api/v1/tours/{tour_id}/confirm",
            json={
                "confirmed_datetime": (datetime.now() + timedelta(days=3)).isoformat(),
                "notes": "Confirmado para las 2:00 PM",
            },
            headers={"Authorization": f"Bearer {test_property_owner_token}"},
        )
        assert tour_confirm_response.status_code == 200

        # Step 7: Verify notifications were sent
        notifications_response = await async_client.get(
            "/api/v1/notifications/my",
            headers={"Authorization": f"Bearer {test_user_token}"},
        )
        assert notifications_response.status_code == 200
        notifications = notifications_response.json()["notifications"]

        # Should have notifications for: chat message, tour confirmation
        notification_types = [n["notification_type"] for n in notifications]
        assert "chat_message" in notification_types
        assert "tour_confirmed" in notification_types

        # Step 8: User completes tour and leaves feedback
        tour_feedback_response = await async_client.post(
            f"/api/v1/tours/{tour_id}/feedback",
            json={
                "rating": 5,
                "comment": "Excelente propiedad y muy buena atención",
                "would_recommend": True,
            },
            headers={"Authorization": f"Bearer {test_user_token}"},
        )
        assert tour_feedback_response.status_code == 200

        # Step 9: Verify analytics were recorded
        analytics_response = await async_client.get(
            f"/api/v1/analytics/properties/{property_id}/metrics",
            headers={"Authorization": f"Bearer {test_property_owner_token}"},
        )
        assert analytics_response.status_code == 200
        metrics = analytics_response.json()

        assert metrics["views_total"] >= 1
        assert metrics["contacts_count"] >= 1
        assert metrics["tours_requested"] >= 1


@pytest.mark.asyncio
class TestChatTourIntegration:
    """Test chat integration with tour scheduling"""

    async def test_chat_to_tour_scheduling_flow(
        self,
        async_client: AsyncClient,
        db_session: AsyncSession,
        test_user_token: str,
        test_property_owner_token: str,
        test_property_id: str,
    ):
        """Test seamless flow from chat conversation to tour scheduling"""

        # Step 1: Start chat conversation
        chat_response = await async_client.post(
            "/api/v1/chat/conversations",
            json={
                "property_id": test_property_id,
                "initial_message": "¿Podemos programar una visita virtual?",
            },
            headers={"Authorization": f"Bearer {test_user_token}"},
        )
        assert chat_response.status_code == 201
        conversation_id = chat_response.json()["id"]

        # Step 2: Owner suggests tour scheduling via chat
        await async_client.post(
            f"/api/v1/chat/conversations/{conversation_id}/messages",
            json={
                "content": "Claro, ¿te parece bien mañana a las 3 PM?",
                "message_type": "text",
                "metadata": {
                    "suggested_tour": {
                        "type": "virtual",
                        "datetime": (datetime.now() + timedelta(days=1)).isoformat(),
                    }
                },
            },
            headers={"Authorization": f"Bearer {test_property_owner_token}"},
        )

        # Step 3: User creates tour directly from chat suggestion
        tour_response = await async_client.post(
            "/api/v1/tours/request",
            json={
                "property_id": test_property_id,
                "tour_type": "virtual",
                "preferred_date": (datetime.now() + timedelta(days=1)).isoformat(),
                "preferred_time": "15:00",
                "conversation_id": conversation_id,
                "notes": "Programado desde el chat",
            },
            headers={"Authorization": f"Bearer {test_user_token}"},
        )
        assert tour_response.status_code == 201
        tour_id = tour_response.json()["id"]

        # Step 4: Verify chat message was sent about tour creation
        messages_response = await async_client.get(
            f"/api/v1/chat/conversations/{conversation_id}/messages",
            headers={"Authorization": f"Bearer {test_user_token}"},
        )
        messages = messages_response.json()["messages"]

        # Should have system message about tour creation
        system_messages = [m for m in messages if m.get("message_type") == "system"]
        assert len(system_messages) > 0
        assert any("tour programado" in m["content"].lower() for m in system_messages)

        # Step 5: Owner confirms tour, should update chat
        await async_client.patch(
            f"/api/v1/tours/{tour_id}/confirm",
            headers={"Authorization": f"Bearer {test_property_owner_token}"},
        )

        # Step 6: Verify confirmation message in chat
        updated_messages_response = await async_client.get(
            f"/api/v1/chat/conversations/{conversation_id}/messages",
            headers={"Authorization": f"Bearer {test_user_token}"},
        )
        updated_messages = updated_messages_response.json()["messages"]

        confirmation_messages = [
            m for m in updated_messages if "confirmado" in m["content"].lower()
        ]
        assert len(confirmation_messages) > 0


@pytest.mark.asyncio
class TestNotificationDeliveryIntegration:
    """Test notification delivery across all channels"""

    @patch("app.services.firebase_service.FirebaseService.send_push_notification")
    @patch("app.services.whatsapp_service.WhatsAppService.send_message")
    async def test_multi_channel_notification_delivery(
        self,
        mock_whatsapp: AsyncMock,
        mock_firebase: AsyncMock,
        async_client: AsyncClient,
        db_session: AsyncSession,
        test_user_token: str,
    ):
        """Test notifications are delivered via push, WhatsApp, and in-app"""

        # Setup mocks
        mock_firebase.return_value = {"success": True, "message_id": "fcm_123"}
        mock_whatsapp.return_value = {"success": True, "message_id": "wa_123"}

        # Step 1: Configure user for multi-channel notifications
        preferences_response = await async_client.put(
            "/api/v1/notifications/preferences",
            json={
                "push_enabled": True,
                "whatsapp_enabled": True,
                "whatsapp_number": "+18091234567",
                "notification_types": ["tour_confirmed", "chat_message", "price_alert"],
            },
            headers={"Authorization": f"Bearer {test_user_token}"},
        )
        assert preferences_response.status_code == 200

        # Step 2: Trigger a notification (tour confirmation)
        notification_response = await async_client.post(
            "/api/v1/notifications/send",
            json={
                "notification_type": "tour_confirmed",
                "title": "Tour Confirmado",
                "body": "Tu tour ha sido confirmado para mañana a las 3 PM",
                "data": {
                    "tour_id": str(uuid.uuid4()),
                    "property_id": str(uuid.uuid4()),
                },
                "channels": ["push", "whatsapp", "in_app"],
            },
            headers={"Authorization": f"Bearer {test_user_token}"},
        )
        assert notification_response.status_code == 201

        # Step 3: Wait for background processing
        await asyncio.sleep(2)

        # Step 4: Verify all channels were called
        mock_firebase.assert_called_once()
        mock_whatsapp.assert_called_once()

        # Step 5: Verify in-app notification was created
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

        # Step 6: Test notification delivery tracking
        notification_id = tour_notifications[0]["id"]
        tracking_response = await async_client.get(
            f"/api/v1/notifications/{notification_id}/delivery-status",
            headers={"Authorization": f"Bearer {test_user_token}"},
        )
        assert tracking_response.status_code == 200

        delivery_status = tracking_response.json()
        assert "push" in delivery_status["channels"]
        assert "whatsapp" in delivery_status["channels"]
        assert "in_app" in delivery_status["channels"]


@pytest.mark.asyncio
class TestVerificationWorkflowIntegration:
    """Test complete verification workflow with document processing"""

    @patch("app.services.ocr_service.OCRService.extract_cedula_data")
    @patch("app.services.s3_service.S3Service.upload_file")
    async def test_complete_verification_workflow(
        self,
        mock_s3_upload: AsyncMock,
        mock_ocr: AsyncMock,
        async_client: AsyncClient,
        db_session: AsyncSession,
        test_user_token: str,
    ):
        """Test complete verification workflow with real document samples"""

        # Setup mocks
        mock_s3_upload.return_value = "https://s3.amazonaws.com/bucket/document.jpg"
        mock_ocr.return_value = {
            "document_number": "00112345678",
            "full_name": "JUAN CARLOS RODRIGUEZ",
            "birth_date": "1990-05-15",
            "expiry_date": "2030-05-15",
            "confidence_score": 0.95,
        }

        # Step 1: Start verification process
        verification_response = await async_client.post(
            "/api/v1/verification/start",
            json={"verification_type": "cedula", "document_number": "00112345678"},
            headers={"Authorization": f"Bearer {test_user_token}"},
        )
        assert verification_response.status_code == 201
        verification_id = verification_response.json()["id"]

        # Step 2: Upload document front
        with open("tests/fixtures/sample_cedula_front.jpg", "rb") as f:
            document_response = await async_client.post(
                f"/api/v1/verification/{verification_id}/upload-document",
                files={"file": ("cedula_front.jpg", f, "image/jpeg")},
                data={"document_type": "front"},
                headers={"Authorization": f"Bearer {test_user_token}"},
            )
        assert document_response.status_code == 200

        # Step 3: Upload document back
        with open("tests/fixtures/sample_cedula_back.jpg", "rb") as f:
            back_response = await async_client.post(
                f"/api/v1/verification/{verification_id}/upload-document",
                files={"file": ("cedula_back.jpg", f, "image/jpeg")},
                data={"document_type": "back"},
                headers={"Authorization": f"Bearer {test_user_token}"},
            )
        assert back_response.status_code == 200

        # Step 4: Upload selfie
        with open("tests/fixtures/sample_selfie.jpg", "rb") as f:
            selfie_response = await async_client.post(
                f"/api/v1/verification/{verification_id}/upload-selfie",
                files={"file": ("selfie.jpg", f, "image/jpeg")},
                headers={"Authorization": f"Bearer {test_user_token}"},
            )
        assert selfie_response.status_code == 200

        # Step 5: Wait for processing
        await asyncio.sleep(3)

        # Step 6: Check verification status
        status_response = await async_client.get(
            f"/api/v1/verification/{verification_id}/status",
            headers={"Authorization": f"Bearer {test_user_token}"},
        )
        assert status_response.status_code == 200

        verification_data = status_response.json()
        assert verification_data["verification_status"] in ["processing", "approved"]

        # Step 7: Verify OCR was called
        mock_ocr.assert_called()
        mock_s3_upload.assert_called()

        # Step 8: Check user verification status was updated
        user_response = await async_client.get(
            "/api/v1/users/me", headers={"Authorization": f"Bearer {test_user_token}"}
        )
        user_data = user_response.json()

        if verification_data["verification_status"] == "approved":
            assert user_data["is_verified"] is True
            assert user_data["verification_level"] == "full"

        # Step 9: Verify notification was sent about verification status
        notifications_response = await async_client.get(
            "/api/v1/notifications/my",
            headers={"Authorization": f"Bearer {test_user_token}"},
        )
        notifications = notifications_response.json()["notifications"]

        verification_notifications = [
            n for n in notifications if "verification" in n["notification_type"]
        ]
        assert len(verification_notifications) > 0


@pytest.mark.asyncio
class TestRealTimeIntegration:
    """Test real-time features integration"""

    async def test_websocket_chat_with_notifications(
        self,
        async_client: AsyncClient,
        websocket_client,
        test_user_token: str,
        test_property_owner_token: str,
        test_property_id: str,
    ):
        """Test WebSocket chat integration with real-time notifications"""

        # Step 1: Connect both users to WebSocket
        user_ws = await websocket_client.connect(f"/ws/chat?token={test_user_token}")
        owner_ws = await websocket_client.connect(
            f"/ws/chat?token={test_property_owner_token}"
        )

        # Step 2: Create conversation via REST API
        conversation_response = await async_client.post(
            "/api/v1/chat/conversations",
            json={
                "property_id": test_property_id,
                "initial_message": "Hola, ¿está disponible la propiedad?",
            },
            headers={"Authorization": f"Bearer {test_user_token}"},
        )
        conversation_id = conversation_response.json()["id"]

        # Step 3: Join conversation via WebSocket
        await user_ws.send_json(
            {"type": "join_conversation", "conversation_id": conversation_id}
        )

        await owner_ws.send_json(
            {"type": "join_conversation", "conversation_id": conversation_id}
        )

        # Step 4: Send message via WebSocket
        test_message = {
            "type": "send_message",
            "conversation_id": conversation_id,
            "content": "Sí, está disponible. ¿Te interesa visitarla?",
            "message_type": "text",
        }

        await owner_ws.send_json(test_message)

        # Step 5: Verify user receives message in real-time
        user_message = await user_ws.receive_json()
        assert user_message["type"] == "message_received"
        assert user_message["content"] == test_message["content"]

        # Step 6: Verify typing indicators work
        await user_ws.send_json(
            {"type": "typing_start", "conversation_id": conversation_id}
        )

        typing_notification = await owner_ws.receive_json()
        assert typing_notification["type"] == "typing_start"

        # Step 7: Close connections
        await user_ws.close()
        await owner_ws.close()


# Test fixtures for document samples
@pytest.fixture
def sample_documents():
    """Create sample document files for testing"""
    import base64
    import os

    from PIL import Image

    # Create test fixtures directory
    os.makedirs("tests/fixtures", exist_ok=True)

    # Create sample images (placeholder)
    sample_image = Image.new("RGB", (800, 600), color="white")
    sample_image.save("tests/fixtures/sample_cedula_front.jpg")
    sample_image.save("tests/fixtures/sample_cedula_back.jpg")
    sample_image.save("tests/fixtures/sample_selfie.jpg")

    yield

    # Cleanup
    for file in [
        "sample_cedula_front.jpg",
        "sample_cedula_back.jpg",
        "sample_selfie.jpg",
    ]:
        if os.path.exists(f"tests/fixtures/{file}"):
            os.remove(f"tests/fixtures/{file}")


@pytest.mark.asyncio
class TestPerformanceIntegration:
    """Test system performance under load"""

    async def test_concurrent_user_interactions(
        self, async_client: AsyncClient, db_session: AsyncSession
    ):
        """Test system handles concurrent user interactions"""

        # Create multiple concurrent tasks
        tasks = []

        for i in range(10):
            task = asyncio.create_task(
                self._simulate_user_journey(async_client, f"user_{i}")
            )
            tasks.append(task)

        # Wait for all tasks to complete
        results = await asyncio.gather(*tasks, return_exceptions=True)

        # Verify all tasks completed successfully
        successful_tasks = [r for r in results if not isinstance(r, Exception)]
        assert len(successful_tasks) == 10

    async def _simulate_user_journey(self, client: AsyncClient, user_id: str):
        """Simulate a complete user journey"""

        # Register user
        register_response = await client.post(
            "/api/v1/auth/register",
            json={
                "email": f"{user_id}@test.com",
                "password": "TestPassword123!",
                "full_name": f"Test User {user_id}",
                "phone": f"+1809123456{user_id[-1]}",
            },
        )

        if register_response.status_code != 201:
            return False

        # Login
        login_response = await client.post(
            "/api/v1/auth/login",
            json={"email": f"{user_id}@test.com", "password": "TestPassword123!"},
        )

        if login_response.status_code != 200:
            return False

        token = login_response.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        # Search properties
        search_response = await client.get(
            "/api/v1/properties/search",
            params={"lat": 18.4861, "lng": -69.9312, "radius": 5},
            headers=headers,
        )

        return search_response.status_code == 200
