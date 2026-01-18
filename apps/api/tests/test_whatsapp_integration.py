"""Integration tests for WhatsApp notification system."""

import json
from datetime import datetime
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db_session
from app.main import app
from app.models.notification import Notification, NotificationCategory, NotificationType
from app.models.user import User
from app.services.whatsapp_service import whatsapp_service


@pytest.fixture
def client():
    """Create test client."""
    return TestClient(app)


@pytest.fixture
async def test_user(db_session: AsyncSession):
    """Create a test user with WhatsApp opt-in."""
    user = User(
        cognito_sub="test-whatsapp-user",
        email="whatsapp@test.com",
        first_name="Test",
        last_name="User",
        whatsapp_number="+18095551234",
        whatsapp_opt_in=True,
        whatsapp_opt_in_date=datetime.utcnow(),
        whatsapp_opt_in_source="test",
    )

    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)

    return user


@pytest.fixture
def mock_whatsapp_response():
    """Mock successful WhatsApp API response."""
    return {"success": True, "message_id": "wamid.test123456789", "status": "sent"}


class TestWhatsAppService:
    """Test WhatsApp service functionality."""

    @patch("app.services.whatsapp_service.aiohttp.ClientSession")
    async def test_send_dominican_template(self, mock_session, mock_whatsapp_response):
        """Test sending Dominican template message."""
        # Mock HTTP response
        mock_response = AsyncMock()
        mock_response.status = 200
        mock_response.json = AsyncMock(
            return_value={"messages": [{"id": "wamid.test123456789"}]}
        )

        mock_session.return_value.__aenter__.return_value.post.return_value.__aenter__.return_value = (
            mock_response
        )

        # Test sending property alert template
        result = await whatsapp_service.send_dominican_template(
            to="+18095551234",
            template_key="property_alert",
            parameters=[
                "Juan Pérez",
                "Santo Domingo Este",
                "2,500,000",
                "3",
                "2",
                "https://nicehouse.do/property/123",
            ],
        )

        assert result["success"] is True
        assert result["message_id"] == "wamid.test123456789"

        # Verify API call was made with correct parameters
        mock_session.return_value.__aenter__.return_value.post.assert_called_once()
        call_args = mock_session.return_value.__aenter__.return_value.post.call_args

        # Check URL
        assert "messages" in call_args[0][0]

        # Check payload structure
        payload = call_args[1]["json"]
        assert payload["messaging_product"] == "whatsapp"
        assert payload["type"] == "template"
        assert payload["template"]["name"] == "property_alert_dr"
        assert payload["template"]["language"]["code"] == "es"

    async def test_handle_opt_in(self, db_session: AsyncSession):
        """Test WhatsApp opt-in handling."""
        # Create user without WhatsApp opt-in
        user = User(
            cognito_sub="test-optin-user",
            email="optin@test.com",
            first_name="Test",
            last_name="User",
        )

        db_session.add(user)
        await db_session.commit()
        await db_session.refresh(user)

        # Mock WhatsApp API call for welcome message
        with patch.object(whatsapp_service, "send_dominican_template") as mock_send:
            mock_send.return_value = {"success": True, "message_id": "welcome123"}

            result = await whatsapp_service.handle_opt_in(
                user_id=str(user.id), phone_number="809-555-1234", source="web"
            )

        assert result["success"] is True
        assert result["phone_number"] == "+18095551234"
        assert result["welcome_sent"] is True

        # Verify user was updated
        await db_session.refresh(user)
        assert user.whatsapp_opt_in is True
        assert user.whatsapp_number == "+18095551234"
        assert user.whatsapp_opt_in_source == "web"
        assert user.whatsapp_opt_in_date is not None

        # Verify welcome message was sent
        mock_send.assert_called_once_with(
            to="+18095551234",
            template_key="welcome_optin",
            parameters=["Test", f"https://nicehouse.do/preferences?user_id={user.id}"],
        )

    async def test_handle_opt_out(self, test_user: User, db_session: AsyncSession):
        """Test WhatsApp opt-out handling."""
        result = await whatsapp_service.handle_opt_out(
            user_id=str(test_user.id), reason="Too many messages"
        )

        assert result["success"] is True

        # Verify user was updated
        await db_session.refresh(test_user)
        assert test_user.whatsapp_opt_in is False
        assert test_user.whatsapp_opt_out_date is not None
        assert test_user.whatsapp_opt_out_reason == "Too many messages"

    def test_format_dominican_phone(self):
        """Test Dominican phone number formatting."""
        # Test various formats
        test_cases = [
            ("809-555-1234", "+18095551234"),
            ("8095551234", "+18095551234"),
            ("555-1234", "+18095551234"),  # Default to 809
            ("5551234", "+18095551234"),
            ("+1-809-555-1234", "+18095551234"),
            ("18095551234", "+18095551234"),
            ("829-555-1234", "+18295551234"),
            ("849-555-1234", "+18495551234"),
        ]

        for input_phone, expected in test_cases:
            result = whatsapp_service.format_dominican_phone(input_phone)
            assert (
                result == expected
            ), f"Failed for {input_phone}: got {result}, expected {expected}"

    def test_verify_webhook_signature(self):
        """Test webhook signature verification."""
        # Mock app secret
        whatsapp_service.settings.whatsapp_app_secret = "test_secret"

        payload = '{"test": "data"}'

        # Generate valid signature
        import hashlib
        import hmac

        expected_signature = hmac.new(
            "test_secret".encode(), payload.encode(), hashlib.sha256
        ).hexdigest()

        # Test valid signature
        assert whatsapp_service.verify_webhook_signature(
            payload, f"sha256={expected_signature}"
        )
        assert whatsapp_service.verify_webhook_signature(payload, expected_signature)

        # Test invalid signature
        assert not whatsapp_service.verify_webhook_signature(
            payload, "invalid_signature"
        )

    async def test_process_delivery_receipt(self, db_session: AsyncSession):
        """Test processing WhatsApp delivery receipt."""
        # Create notification
        notification = Notification(
            user_id=uuid4(),
            notification_type=NotificationType.WHATSAPP,
            category=NotificationCategory.PROPERTY_ALERT,
            title="Test Notification",
            body="Test body",
            external_id="wamid.test123456789",
        )

        db_session.add(notification)
        await db_session.commit()

        # Mock webhook data for delivery receipt
        webhook_data = {
            "entry": [
                {
                    "changes": [
                        {
                            "value": {
                                "statuses": [
                                    {
                                        "id": "wamid.test123456789",
                                        "status": "delivered",
                                        "timestamp": "1234567890",
                                        "recipient_id": "18095551234",
                                    }
                                ]
                            }
                        }
                    ]
                }
            ]
        }

        result = await whatsapp_service.process_delivery_receipt(webhook_data)

        assert result["success"] is True
        assert result["message_id"] == "wamid.test123456789"
        assert result["status"] == "delivered"
        assert result["updated"] is True


class TestWhatsAppAPI:
    """Test WhatsApp API endpoints."""

    @pytest.fixture
    def auth_headers(self, test_user: User):
        """Create authentication headers for test user."""
        # Mock JWT token - in real tests, you'd generate a proper token
        return {"Authorization": "Bearer mock_token"}

    def test_opt_in_endpoint(self, client: TestClient, auth_headers: dict):
        """Test WhatsApp opt-in endpoint."""
        with patch("app.auth.dependencies.get_current_user") as mock_get_user:
            # Mock current user
            mock_user = MagicMock()
            mock_user.id = uuid4()
            mock_get_user.return_value = mock_user

            with patch.object(whatsapp_service, "handle_opt_in") as mock_opt_in:
                mock_opt_in.return_value = {
                    "success": True,
                    "phone_number": "+18095551234",
                    "welcome_sent": True,
                }

                response = client.post(
                    "/api/v1/whatsapp/opt-in",
                    json={"phone_number": "809-555-1234", "source": "web"},
                    headers=auth_headers,
                )

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["phone_number"] == "+18095551234"
        assert data["welcome_sent"] is True

    def test_opt_out_endpoint(self, client: TestClient, auth_headers: dict):
        """Test WhatsApp opt-out endpoint."""
        with patch("app.auth.dependencies.get_current_user") as mock_get_user:
            mock_user = MagicMock()
            mock_user.id = uuid4()
            mock_get_user.return_value = mock_user

            with patch.object(whatsapp_service, "handle_opt_out") as mock_opt_out:
                mock_opt_out.return_value = {"success": True}

                response = client.post(
                    "/api/v1/whatsapp/opt-out",
                    json={"reason": "Too many messages"},
                    headers=auth_headers,
                )

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True

    def test_get_status_endpoint(self, client: TestClient, auth_headers: dict):
        """Test WhatsApp status endpoint."""
        with patch("app.auth.dependencies.get_current_user") as mock_get_user:
            mock_user = MagicMock()
            mock_user.whatsapp_opt_in = True
            mock_user.whatsapp_number = "+18095551234"
            mock_user.whatsapp_opt_in_date = datetime.utcnow()
            mock_user.whatsapp_opt_in_source = "web"
            mock_user.whatsapp_opt_out_date = None
            mock_user.whatsapp_opt_out_reason = None
            mock_get_user.return_value = mock_user

            response = client.get("/api/v1/whatsapp/status", headers=auth_headers)

        assert response.status_code == 200
        data = response.json()
        assert data["opted_in"] is True
        assert data["phone_number"] == "+18095551234"
        assert data["opt_in_source"] == "web"

    def test_webhook_verification(self, client: TestClient):
        """Test WhatsApp webhook verification."""
        with patch.object(whatsapp_service, "verify_webhook") as mock_verify:
            mock_verify.return_value = "challenge_response"

            response = client.get(
                "/api/v1/whatsapp/webhook",
                params={
                    "hub.mode": "subscribe",
                    "hub.challenge": "challenge_response",
                    "hub.verify_token": "test_token",
                },
            )

        assert response.status_code == 200
        assert response.text == "challenge_response"

    def test_webhook_delivery_receipt(self, client: TestClient):
        """Test WhatsApp webhook for delivery receipts."""
        webhook_data = {
            "entry": [
                {
                    "changes": [
                        {
                            "value": {
                                "statuses": [
                                    {
                                        "id": "wamid.test123456789",
                                        "status": "delivered",
                                        "timestamp": "1234567890",
                                    }
                                ]
                            }
                        }
                    ]
                }
            ]
        }

        with patch.object(whatsapp_service, "verify_webhook_signature") as mock_verify:
            mock_verify.return_value = True

            with patch.object(
                whatsapp_service, "process_delivery_receipt"
            ) as mock_process:
                mock_process.return_value = {"success": True, "updated": True}

                response = client.post(
                    "/api/v1/whatsapp/webhook",
                    json=webhook_data,
                    headers={"X-Hub-Signature-256": "sha256=test_signature"},
                )

        assert response.status_code == 200
        assert response.text == "OK"

    def test_get_templates_endpoint(self, client: TestClient):
        """Test getting available WhatsApp templates."""
        response = client.get("/api/v1/whatsapp/templates")

        assert response.status_code == 200
        data = response.json()
        assert "templates" in data
        assert "total" in data
        assert data["total"] > 0

        # Check that Dominican templates are included
        templates = data["templates"]
        assert "property_alert" in templates
        assert "tour_reminder" in templates
        assert "price_change" in templates

        # Check template structure
        property_alert = templates["property_alert"]
        assert property_alert["name"] == "property_alert_dr"
        assert property_alert["language"] == "es"
        assert property_alert["category"] == "MARKETING"
        assert property_alert["parameter_count"] > 0


class TestWhatsAppNotificationIntegration:
    """Test integration between notification service and WhatsApp."""

    async def test_notification_service_whatsapp_integration(
        self, test_user: User, db_session: AsyncSession
    ):
        """Test that notification service properly uses WhatsApp templates."""
        from app.services.notification_service import notification_service

        # Mock WhatsApp service
        with patch.object(whatsapp_service, "send_dominican_template") as mock_send:
            mock_send.return_value = {
                "success": True,
                "message_id": "wamid.test123456789",
            }

            # Send property alert notification
            result = await notification_service.send_notification(
                user_id=test_user.id,
                template_name="property_alert_test",
                variables={
                    "user_name": test_user.first_name,
                    "property_location": "Santo Domingo Este",
                    "property_price": "2,500,000",
                    "property_bedrooms": 3,
                    "property_bathrooms": 2,
                    "property_url": "https://nicehouse.do/property/123",
                },
                notification_types=[NotificationType.WHATSAPP],
                metadata={
                    "user_name": test_user.first_name,
                    "property_location": "Santo Domingo Este",
                    "property_price": "2,500,000",
                    "property_bedrooms": 3,
                    "property_bathrooms": 2,
                    "property_url": "https://nicehouse.do/property/123",
                },
                db=db_session,
            )

        assert result["success"] is True
        assert "whatsapp" in result["results"]
        assert result["results"]["whatsapp"]["success"] is True

        # Verify WhatsApp template was called with correct parameters
        mock_send.assert_called_once()
        call_args = mock_send.call_args
        assert call_args[1]["template_key"] == "property_alert"
        assert len(call_args[1]["parameters"]) == 6  # Expected parameter count

    async def test_whatsapp_delivery_tracking(
        self, test_user: User, db_session: AsyncSession
    ):
        """Test WhatsApp delivery tracking integration."""
        # Create notification
        notification = Notification(
            user_id=test_user.id,
            notification_type=NotificationType.WHATSAPP,
            category=NotificationCategory.TOUR_REMINDER,
            title="Tour Reminder",
            body="Your tour is scheduled for tomorrow",
            external_id="wamid.test123456789",
        )

        db_session.add(notification)
        await db_session.commit()

        # Test delivery status retrieval
        result = await whatsapp_service.get_delivery_status(str(notification.id))

        assert result["success"] is True
        assert "status" in result
        status_info = result["status"]
        assert status_info["notification_id"] == str(notification.id)
        assert "status" in status_info
