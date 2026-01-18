"""Integration tests for virtual tour functionality."""

import asyncio
from datetime import datetime, timedelta
from unittest.mock import Mock, patch
from uuid import uuid4

import pytest

from app.services.virtual_tour_service import VirtualTourService
from app.utils.exceptions import ServiceError, ValidationError


class TestVirtualTourIntegration:
    """Integration tests for virtual tour service."""

    @pytest.fixture
    def virtual_service(self):
        """Create virtual tour service instance."""
        return VirtualTourService()

    @pytest.fixture
    def sample_tour_data(self):
        """Sample tour data for testing."""
        return {
            "tour_id": uuid4(),
            "scheduled_at": datetime.now() + timedelta(hours=24),
            "duration_minutes": 60,
            "provider": "jitsi",
        }

    @pytest.mark.asyncio
    async def test_create_jitsi_meeting_success(
        self, virtual_service, sample_tour_data
    ):
        """Test successful Jitsi meeting creation."""

        meeting_data = await virtual_service.create_virtual_meeting(
            sample_tour_data["tour_id"],
            sample_tour_data["scheduled_at"],
            sample_tour_data["duration_minutes"],
            "jitsi",
        )

        # Verify meeting data structure
        assert meeting_data["provider"] == "jitsi"
        assert "meeting_id" in meeting_data
        assert "meeting_link" in meeting_data
        assert "meeting_password" in meeting_data
        assert "room_name" in meeting_data
        assert meeting_data["duration_minutes"] == 60

        # Verify security features
        assert meeting_data["security"]["password_required"] is True
        assert meeting_data["security"]["lobby_enabled"] is True

        # Verify quality controls
        assert "quality_monitoring" in meeting_data
        assert "fallback_options" in meeting_data
        assert "pre_meeting_checks" in meeting_data

    @pytest.mark.asyncio
    async def test_create_zoom_meeting_without_credentials(
        self, virtual_service, sample_tour_data
    ):
        """Test Zoom meeting creation without API credentials."""

        with pytest.raises(ServiceError, match="Zoom API credentials not configured"):
            await virtual_service.create_virtual_meeting(
                sample_tour_data["tour_id"],
                sample_tour_data["scheduled_at"],
                sample_tour_data["duration_minutes"],
                "zoom",
            )

    @pytest.mark.asyncio
    async def test_create_meeting_with_past_date(
        self, virtual_service, sample_tour_data
    ):
        """Test meeting creation with past scheduled date."""

        past_date = datetime.now() - timedelta(hours=1)

        with pytest.raises(
            ValidationError, match="Tour must be scheduled in the future"
        ):
            await virtual_service.create_virtual_meeting(
                sample_tour_data["tour_id"],
                past_date,
                sample_tour_data["duration_minutes"],
            )

    @pytest.mark.asyncio
    async def test_create_meeting_with_custom_quality_settings(
        self, virtual_service, sample_tour_data
    ):
        """Test meeting creation with custom quality settings."""

        quality_settings = {
            "hd_video": True,
            "chat_enabled": False,
            "focus_mode": True,
            "file_transfer": False,
        }

        meeting_data = await virtual_service.create_virtual_meeting(
            sample_tour_data["tour_id"],
            sample_tour_data["scheduled_at"],
            sample_tour_data["duration_minutes"],
            "jitsi",
            recording_enabled=True,
            quality_settings=quality_settings,
        )

        assert meeting_data["quality_settings"] == quality_settings
        assert meeting_data["recording_enabled"] is True
        assert meeting_data["features"]["chat"] is False

    @pytest.mark.asyncio
    async def test_fallback_to_jitsi_on_zoom_failure(
        self, virtual_service, sample_tour_data
    ):
        """Test fallback to Jitsi when Zoom fails."""

        # Mock Zoom failure but allow Jitsi to succeed
        with patch.object(
            virtual_service,
            "_create_zoom_meeting",
            side_effect=Exception("Zoom API error"),
        ):
            meeting_data = await virtual_service.create_virtual_meeting(
                sample_tour_data["tour_id"],
                sample_tour_data["scheduled_at"],
                sample_tour_data["duration_minutes"],
                "zoom",  # Request Zoom but expect Jitsi fallback
            )

            assert meeting_data["provider"] == "jitsi"
            assert meeting_data["is_fallback"] is True
            assert meeting_data["original_provider"] == "zoom"

    @pytest.mark.asyncio
    async def test_update_meeting_success(self, virtual_service, sample_tour_data):
        """Test successful meeting update."""

        # Create initial meeting
        meeting_data = await virtual_service.create_virtual_meeting(
            sample_tour_data["tour_id"],
            sample_tour_data["scheduled_at"],
            sample_tour_data["duration_minutes"],
        )

        # Update meeting
        new_scheduled_at = sample_tour_data["scheduled_at"] + timedelta(hours=1)
        updated_data = await virtual_service.update_virtual_meeting(
            meeting_data, scheduled_at=new_scheduled_at, duration_minutes=90
        )

        assert updated_data["scheduled_at"] == new_scheduled_at.isoformat()
        assert updated_data["duration_minutes"] == 90

    @pytest.mark.asyncio
    async def test_delete_meeting_success(self, virtual_service, sample_tour_data):
        """Test successful meeting deletion."""

        # Create meeting
        meeting_data = await virtual_service.create_virtual_meeting(
            sample_tour_data["tour_id"],
            sample_tour_data["scheduled_at"],
            sample_tour_data["duration_minutes"],
        )

        # Delete meeting
        success = await virtual_service.delete_virtual_meeting(meeting_data)
        assert success is True

    @pytest.mark.asyncio
    async def test_get_meeting_status(self, virtual_service, sample_tour_data):
        """Test getting meeting status."""

        # Create meeting
        meeting_data = await virtual_service.create_virtual_meeting(
            sample_tour_data["tour_id"],
            sample_tour_data["scheduled_at"],
            sample_tour_data["duration_minutes"],
        )

        # Get status
        status = await virtual_service.get_meeting_status(meeting_data)

        assert "status" in status
        assert "provider" in status
        assert status["provider"] == meeting_data["provider"]

    @pytest.mark.asyncio
    async def test_recording_workflow(self, virtual_service, sample_tour_data):
        """Test complete recording workflow."""

        # Create meeting with recording enabled
        meeting_data = await virtual_service.create_virtual_meeting(
            sample_tour_data["tour_id"],
            sample_tour_data["scheduled_at"],
            sample_tour_data["duration_minutes"],
            recording_enabled=True,
        )

        # Start recording
        start_result = await virtual_service.start_recording(meeting_data)
        assert start_result["status"] == "recording_started"

        # Stop recording
        stop_result = await virtual_service.stop_recording(meeting_data)
        assert stop_result["status"] == "recording_stopped"

        # Get recording status
        status = await virtual_service.get_recording_status(meeting_data)
        assert "status" in status

    @pytest.mark.asyncio
    async def test_share_recording(self, virtual_service, sample_tour_data):
        """Test recording sharing functionality."""

        # Create meeting
        meeting_data = await virtual_service.create_virtual_meeting(
            sample_tour_data["tour_id"],
            sample_tour_data["scheduled_at"],
            sample_tour_data["duration_minutes"],
            recording_enabled=True,
        )

        # Mock recording as available
        with patch.object(
            virtual_service,
            "get_recording_status",
            return_value={
                "status": "available",
                "download_url": "https://example.com/recording",
            },
        ):
            recipients = ["user1@example.com", "user2@example.com"]
            sharing_data = await virtual_service.share_recording(
                meeting_data, recipients, expiry_days=7
            )

            assert len(sharing_data["sharing_links"]) == 2
            assert sharing_data["recipients"] == recipients
            assert "expiry_date" in sharing_data

    @pytest.mark.asyncio
    async def test_connection_quality_test(self, virtual_service):
        """Test connection quality testing."""

        quality_data = await virtual_service.test_connection_quality()

        assert "quality_score" in quality_data
        assert "quality_rating" in quality_data
        assert "recommendations" in quality_data
        assert "network_info" in quality_data
        assert "device_compatibility" in quality_data
        assert "tested_at" in quality_data

    @pytest.mark.asyncio
    async def test_meeting_analytics(self, virtual_service, sample_tour_data):
        """Test meeting analytics generation."""

        # Create meeting
        meeting_data = await virtual_service.create_virtual_meeting(
            sample_tour_data["tour_id"],
            sample_tour_data["scheduled_at"],
            sample_tour_data["duration_minutes"],
        )

        # Get analytics
        analytics = await virtual_service.get_meeting_analytics(meeting_data)

        assert "meeting_id" in analytics
        assert "provider" in analytics
        assert "participants" in analytics
        assert "quality_metrics" in analytics
        assert "features_used" in analytics
        assert "generated_at" in analytics

    def test_get_supported_providers(self, virtual_service):
        """Test getting supported providers."""

        providers = virtual_service.get_supported_providers()

        assert len(providers) >= 1  # At least Jitsi should be available

        jitsi_provider = next((p for p in providers if p["id"] == "jitsi"), None)
        assert jitsi_provider is not None
        assert jitsi_provider["available"] is True
        assert "features" in jitsi_provider
        assert "quality_features" in jitsi_provider

    def test_validate_meeting_data(self, virtual_service):
        """Test meeting data validation."""

        # Valid meeting data
        valid_data = {
            "provider": "jitsi",
            "meeting_id": "test-room-123",
            "meeting_link": "https://meet.jit.si/test-room-123",
        }

        assert virtual_service.validate_meeting_data(valid_data) is True

        # Invalid meeting data - missing required fields
        invalid_data = {
            "provider": "jitsi"
            # missing meeting_id and meeting_link
        }

        assert virtual_service.validate_meeting_data(invalid_data) is False

        # Invalid provider
        invalid_provider_data = {
            "provider": "invalid_provider",
            "meeting_id": "test-room-123",
            "meeting_link": "https://example.com/meeting",
        }

        assert virtual_service.validate_meeting_data(invalid_provider_data) is False

    @pytest.mark.asyncio
    async def test_send_meeting_reminders(self, virtual_service, sample_tour_data):
        """Test sending meeting reminders."""

        # Create meeting
        meeting_data = await virtual_service.create_virtual_meeting(
            sample_tour_data["tour_id"],
            sample_tour_data["scheduled_at"],
            sample_tour_data["duration_minutes"],
        )

        participants = [
            {"email": "user1@example.com", "name": "User One"},
            {"email": "user2@example.com", "name": "User Two"},
        ]

        # Send reminders
        success = await virtual_service.send_meeting_reminders(
            meeting_data, participants, "24h"
        )

        assert success is True

    def test_generate_meeting_password(self, virtual_service):
        """Test meeting password generation."""

        password = virtual_service._generate_meeting_password(8)

        assert len(password) == 8
        assert password.isalnum()  # Should be alphanumeric

        # Test different length
        long_password = virtual_service._generate_meeting_password(16)
        assert len(long_password) == 16

        # Passwords should be different
        password2 = virtual_service._generate_meeting_password(8)
        assert password != password2

    def test_get_default_quality_settings(self, virtual_service):
        """Test default quality settings."""

        settings = virtual_service._get_default_quality_settings()

        required_settings = [
            "hd_video",
            "chat_enabled",
            "file_transfer",
            "focus_mode",
            "bandwidth_optimization",
            "noise_suppression",
            "echo_cancellation",
            "auto_gain_control",
        ]

        for setting in required_settings:
            assert setting in settings
            assert isinstance(settings[setting], bool)


class TestVirtualTourErrorHandling:
    """Test error handling in virtual tour service."""

    @pytest.fixture
    def virtual_service(self):
        return VirtualTourService()

    @pytest.mark.asyncio
    async def test_unsupported_provider_error(self, virtual_service):
        """Test error handling for unsupported provider."""

        with pytest.raises(ValidationError, match="Unsupported virtual tour provider"):
            await virtual_service.create_virtual_meeting(
                uuid4(), datetime.now() + timedelta(hours=1), 60, "unsupported_provider"
            )

    @pytest.mark.asyncio
    async def test_recording_not_supported_error(self, virtual_service):
        """Test error handling when recording is not supported."""

        invalid_meeting_data = {
            "provider": "unsupported_provider",
            "meeting_id": "test",
        }

        with pytest.raises(
            ValidationError, match="Recording not supported for provider"
        ):
            await virtual_service.start_recording(invalid_meeting_data)

    @pytest.mark.asyncio
    async def test_share_recording_without_available_recording(self, virtual_service):
        """Test error when trying to share unavailable recording."""

        meeting_data = {"provider": "jitsi", "meeting_id": "test"}

        with patch.object(
            virtual_service,
            "get_recording_status",
            return_value={"status": "not_available"},
        ):
            with pytest.raises(
                ValidationError, match="Recording is not available for sharing"
            ):
                await virtual_service.share_recording(
                    meeting_data, ["test@example.com"]
                )


class TestVirtualTourPerformance:
    """Performance tests for virtual tour service."""

    @pytest.fixture
    def virtual_service(self):
        return VirtualTourService()

    @pytest.mark.asyncio
    async def test_concurrent_meeting_creation(self, virtual_service):
        """Test creating multiple meetings concurrently."""

        async def create_meeting(tour_id):
            return await virtual_service.create_virtual_meeting(
                tour_id, datetime.now() + timedelta(hours=1), 60
            )

        # Create 5 meetings concurrently
        tour_ids = [uuid4() for _ in range(5)]
        tasks = [create_meeting(tour_id) for tour_id in tour_ids]

        results = await asyncio.gather(*tasks)

        assert len(results) == 5
        for result in results:
            assert "meeting_id" in result
            assert "meeting_link" in result

    @pytest.mark.asyncio
    async def test_meeting_creation_performance(self, virtual_service):
        """Test meeting creation performance."""

        start_time = datetime.now()

        await virtual_service.create_virtual_meeting(
            uuid4(), datetime.now() + timedelta(hours=1), 60
        )

        end_time = datetime.now()
        duration = (end_time - start_time).total_seconds()

        # Meeting creation should be fast (under 1 second)
        assert duration < 1.0
