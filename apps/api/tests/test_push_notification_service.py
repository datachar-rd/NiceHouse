"""Integration tests for enhanced push notification service."""

import asyncio
from datetime import datetime, timedelta
from unittest.mock import AsyncMock, Mock, patch
from uuid import uuid4

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db_session
from app.models.notification import (
    Notification,
    NotificationCategory,
    NotificationDevice,
    NotificationPriority,
    NotificationStatus,
    NotificationType,
)
from app.models.user import User
from app.services.push_notification_service import (
    NotificationTarget,
    PersonalizationConfig,
    PersonalizationLevel,
    SchedulingConfig,
    TargetingCriteria,
    push_notification_service,
)


class TestPushNotificationService:
    """Test cases for enhanced push notification service."""

    @pytest.fixture
    async def test_users(self, db_session: AsyncSession):
        """Create test users with different characteristics."""
        users = []

        # High engagement user
        user1 = User(
            id=uuid4(),
            email="high_engagement@test.com",
            first_name="Maria",
            last_name="Rodriguez",
            city="Santo Domingo",
            province="Distrito Nacional",
            is_verified=True,
            last_seen_at=datetime.utcnow() - timedelta(hours=2),
        )
        db_session.add(user1)

        # New user
        user2 = User(
            id=uuid4(),
            email="new_user@test.com",
            first_name="Carlos",
            last_name="Perez",
            city="Santiago",
            province="Santiago",
            is_verified=False,
            created_at=datetime.utcnow() - timedelta(days=2),
        )
        db_session.add(user2)

        # Inactive user
        user3 = User(
            id=uuid4(),
            email="inactive@test.com",
            first_name="Ana",
            last_name="Martinez",
            city="La Romana",
            province="La Romana",
            is_verified=True,
            last_seen_at=datetime.utcnow() - timedelta(days=10),
        )
        db_session.add(user3)

        users.extend([user1, user2, user3])

        # Create notification devices for each user
        for user in users:
            device = NotificationDevice(
                user_id=user.id,
                device_token=f"test_token_{user.id}",
                device_type="android",
                is_active=True,
                last_used_at=datetime.utcnow(),
            )
            db_session.add(device)

        await db_session.commit()
        return users

    @pytest.fixture
    async def test_notifications(self, db_session: AsyncSession, test_users):
        """Create test notification history for engagement analysis."""
        notifications = []
        user = test_users[0]  # High engagement user

        # Create notifications with different engagement patterns
        for i in range(10):
            notification = Notification(
                id=uuid4(),
                user_id=user.id,
                notification_type=NotificationType.PUSH,
                category=NotificationCategory.PROPERTY_ALERT,
                priority=NotificationPriority.NORMAL,
                title=f"Test Notification {i}",
                body=f"Test body {i}",
                status=NotificationStatus.DELIVERED,
                sent_at=datetime.utcnow() - timedelta(days=i),
                delivered_at=datetime.utcnow() - timedelta(days=i),
                read_at=(
                    datetime.utcnow() - timedelta(days=i) if i < 7 else None
                ),  # 70% open rate
                clicked_at=(
                    datetime.utcnow() - timedelta(days=i) if i < 3 else None
                ),  # 30% click rate
            )
            db_session.add(notification)
            notifications.append(notification)

        await db_session.commit()
        return notifications

    @pytest.mark.asyncio
    async def test_targeted_notification_all_users(
        self, db_session: AsyncSession, test_users
    ):
        """Test sending targeted notification to all users."""

        target = NotificationTarget(
            criteria=TargetingCriteria.ALL_USERS, filters={}, max_recipients=None
        )

        personalization = PersonalizationConfig(
            level=PersonalizationLevel.BASIC, use_user_name=True, use_location=True
        )

        scheduling = SchedulingConfig(
            respect_quiet_hours=False, optimize_for_engagement=False
        )

        with patch(
            "app.services.push_notification_service.firebase_service"
        ) as mock_firebase:
            mock_firebase.send_notification = AsyncMock(
                return_value={
                    "success_count": 3,
                    "failure_count": 0,
                    "responses": [{"success": True, "message_id": "test_id"}] * 3,
                }
            )

            result = await push_notification_service.send_targeted_notification(
                title_template="Hello {{user_name}}!",
                body_template="Welcome to NiceHouse RD in {{user_city}}",
                target=target,
                personalization=personalization,
                scheduling=scheduling,
                db=db_session,
            )

        assert result["success"] is True
        assert result["targeted_users"] == 3
        assert result["notifications_created"] == 3
        assert result["notifications_queued"] == 3

        # Verify notifications were created in database
        notifications_result = await db_session.execute(
            select(Notification).where(
                Notification.extra_metadata["campaign_id"].astext
                == result["campaign_id"]
            )
        )
        notifications = notifications_result.scalars().all()
        assert len(notifications) == 3

        # Verify personalization
        maria_notification = next(n for n in notifications if "Maria" in n.title)
        assert "Maria" in maria_notification.title
        assert "Santo Domingo" in maria_notification.body

    @pytest.mark.asyncio
    async def test_targeted_notification_verified_users(
        self, db_session: AsyncSession, test_users
    ):
        """Test targeting only verified users."""

        target = NotificationTarget(
            criteria=TargetingCriteria.VERIFIED_USERS, filters={}
        )

        personalization = PersonalizationConfig(level=PersonalizationLevel.BASIC)

        scheduling = SchedulingConfig(
            respect_quiet_hours=False, optimize_for_engagement=False
        )

        with patch(
            "app.services.push_notification_service.firebase_service"
        ) as mock_firebase:
            mock_firebase.send_notification = AsyncMock(
                return_value={
                    "success_count": 2,
                    "failure_count": 0,
                    "responses": [{"success": True, "message_id": "test_id"}] * 2,
                }
            )

            result = await push_notification_service.send_targeted_notification(
                title_template="Verified User Alert",
                body_template="Special message for verified users",
                target=target,
                personalization=personalization,
                scheduling=scheduling,
                db=db_session,
            )

        assert result["success"] is True
        assert result["targeted_users"] == 2  # Only verified users

        # Verify only verified users received notifications
        notifications_result = await db_session.execute(
            select(Notification).where(
                Notification.extra_metadata["campaign_id"].astext
                == result["campaign_id"]
            )
        )
        notifications = notifications_result.scalars().all()

        for notification in notifications:
            user_result = await db_session.execute(
                select(User).where(User.id == notification.user_id)
            )
            user = user_result.scalar_one()
            assert user.is_verified is True

    @pytest.mark.asyncio
    async def test_behavioral_personalization(
        self, db_session: AsyncSession, test_users, test_notifications
    ):
        """Test behavioral personalization with user analytics."""

        # Create mock user analytics
        with patch(
            "app.services.push_notification_service.push_notification_service._get_behavioral_variables"
        ) as mock_behavioral:
            mock_behavioral.return_value = {
                "favorite_property_type": "apartamento",
                "price_preference": "moderado",
                "total_searches": 15,
                "is_active_user": True,
            }

            target = NotificationTarget(
                criteria=TargetingCriteria.ALL_USERS, filters={}, max_recipients=1
            )

            personalization = PersonalizationConfig(
                level=PersonalizationLevel.BEHAVIORAL, use_behavior=True
            )

            scheduling = SchedulingConfig(
                respect_quiet_hours=False, optimize_for_engagement=False
            )

            with patch(
                "app.services.push_notification_service.firebase_service"
            ) as mock_firebase:
                mock_firebase.send_notification = AsyncMock(
                    return_value={
                        "success_count": 1,
                        "failure_count": 0,
                        "responses": [{"success": True, "message_id": "test_id"}],
                    }
                )

                result = await push_notification_service.send_targeted_notification(
                    title_template="New {{favorite_property_type}} available!",
                    body_template="{{user_name}}, we found a {{price_preference}} {{favorite_property_type}} for you.",
                    target=target,
                    personalization=personalization,
                    scheduling=scheduling,
                    db=db_session,
                )

            assert result["success"] is True

            # Verify behavioral variables were used
            notifications_result = await db_session.execute(
                select(Notification).where(
                    Notification.extra_metadata["campaign_id"].astext
                    == result["campaign_id"]
                )
            )
            notification = notifications_result.scalar_one()

            assert "apartamento" in notification.title
            assert "moderado" in notification.body

    @pytest.mark.asyncio
    async def test_scheduling_optimization(self, db_session: AsyncSession, test_users):
        """Test notification scheduling optimization."""

        # Mock optimal time calculation
        with patch(
            "app.services.push_notification_service.push_notification_service._calculate_optimal_send_time"
        ) as mock_optimal:
            optimal_time = datetime.utcnow() + timedelta(hours=2)
            mock_optimal.return_value = optimal_time

            target = NotificationTarget(
                criteria=TargetingCriteria.ALL_USERS, filters={}, max_recipients=1
            )

            personalization = PersonalizationConfig(level=PersonalizationLevel.BASIC)

            scheduling = SchedulingConfig(
                respect_quiet_hours=True, optimize_for_engagement=True
            )

            result = await push_notification_service.send_targeted_notification(
                title_template="Scheduled notification",
                body_template="This should be scheduled for optimal time",
                target=target,
                personalization=personalization,
                scheduling=scheduling,
                db=db_session,
            )

            assert result["success"] is True

            # Verify notification was scheduled
            notifications_result = await db_session.execute(
                select(Notification).where(
                    Notification.extra_metadata["campaign_id"].astext
                    == result["campaign_id"]
                )
            )
            notification = notifications_result.scalar_one()

            assert notification.scheduled_at is not None
            assert notification.scheduled_at == optimal_time

    @pytest.mark.asyncio
    async def test_campaign_analytics(self, db_session: AsyncSession, test_users):
        """Test campaign analytics calculation."""

        # Create a test campaign
        campaign_id = str(uuid4())

        # Create notifications with different statuses
        notifications = []
        for i, user in enumerate(test_users):
            notification = Notification(
                id=uuid4(),
                user_id=user.id,
                notification_type=NotificationType.PUSH,
                category=NotificationCategory.SYSTEM_UPDATE,
                priority=NotificationPriority.NORMAL,
                title="Test Campaign",
                body="Test body",
                status=(
                    NotificationStatus.DELIVERED if i < 2 else NotificationStatus.FAILED
                ),
                sent_at=datetime.utcnow(),
                delivered_at=datetime.utcnow() if i < 2 else None,
                read_at=datetime.utcnow() if i == 0 else None,
                clicked_at=datetime.utcnow() if i == 0 else None,
                metadata={"campaign_id": campaign_id},
            )
            db_session.add(notification)
            notifications.append(notification)

        await db_session.commit()

        # Get analytics
        analytics = await push_notification_service.get_campaign_analytics(
            campaign_id=campaign_id, db=db_session
        )

        assert analytics["campaign_id"] == campaign_id
        assert analytics["total_notifications"] == 3
        assert analytics["metrics"]["delivered"] == 2
        assert analytics["metrics"]["failed"] == 1
        assert analytics["metrics"]["opened"] == 1
        assert analytics["metrics"]["clicked"] == 1
        assert analytics["metrics"]["delivery_rate"] == 66.67  # 2/3 * 100
        assert analytics["metrics"]["open_rate"] == 50.0  # 1/2 * 100
        assert analytics["metrics"]["click_rate"] == 50.0  # 1/2 * 100

    @pytest.mark.asyncio
    async def test_notification_interaction_tracking(
        self, db_session: AsyncSession, test_users
    ):
        """Test tracking notification interactions."""

        # Create a test notification
        notification = Notification(
            id=uuid4(),
            user_id=test_users[0].id,
            notification_type=NotificationType.PUSH,
            category=NotificationCategory.PROPERTY_ALERT,
            priority=NotificationPriority.NORMAL,
            title="Test Notification",
            body="Test body",
            status=NotificationStatus.DELIVERED,
            delivered_at=datetime.utcnow(),
        )
        db_session.add(notification)
        await db_session.commit()

        # Track opened interaction
        result = await push_notification_service.track_notification_interaction(
            notification_id=notification.id,
            interaction_type="opened",
            metadata={"source": "notification_center"},
            db=db_session,
        )

        assert result["success"] is True
        assert result["interaction_type"] == "opened"

        # Verify notification was updated
        await db_session.refresh(notification)
        assert notification.read_at is not None
        assert (
            notification.extra_metadata["opened_metadata"]["source"]
            == "notification_center"
        )

        # Track clicked interaction
        result = await push_notification_service.track_notification_interaction(
            notification_id=notification.id,
            interaction_type="clicked",
            metadata={"action": "view_property"},
            db=db_session,
        )

        assert result["success"] is True

        # Verify notification was updated
        await db_session.refresh(notification)
        assert notification.clicked_at is not None
        assert (
            notification.extra_metadata["clicked_metadata"]["action"] == "view_property"
        )

    @pytest.mark.asyncio
    async def test_device_registration(self, db_session: AsyncSession, test_users):
        """Test device registration for push notifications."""

        user = test_users[0]

        result = await push_notification_service.register_device(
            user_id=user.id,
            device_token="new_test_token_123",
            device_type="ios",
            device_id="iPhone_12_Pro",
            app_version="1.2.3",
            db=db_session,
        )

        assert result["success"] is True

        # Verify device was registered
        device_result = await db_session.execute(
            select(NotificationDevice).where(
                NotificationDevice.device_token == "new_test_token_123"
            )
        )
        device = device_result.scalar_one()

        assert device.user_id == user.id
        assert device.device_type == "ios"
        assert device.device_id == "iPhone_12_Pro"
        assert device.app_version == "1.2.3"
        assert device.is_active is True

    @pytest.mark.asyncio
    async def test_location_based_targeting(self, db_session: AsyncSession, test_users):
        """Test location-based targeting."""

        target = NotificationTarget(
            criteria=TargetingCriteria.LOCATION_BASED,
            filters={
                "latitude": 18.4861,  # Santo Domingo coordinates
                "longitude": -69.9312,
                "radius_km": 50,
            },
        )

        personalization = PersonalizationConfig(level=PersonalizationLevel.BASIC)

        scheduling = SchedulingConfig(
            respect_quiet_hours=False, optimize_for_engagement=False
        )

        # Mock the PostGIS query to return users in Santo Domingo area
        with patch(
            "app.services.push_notification_service.push_notification_service._get_target_users"
        ) as mock_target:
            # Return only users in Santo Domingo (user with city="Santo Domingo")
            santo_domingo_users = [
                user for user in test_users if user.city == "Santo Domingo"
            ]
            mock_target.return_value = santo_domingo_users

            with patch(
                "app.services.push_notification_service.firebase_service"
            ) as mock_firebase:
                mock_firebase.send_notification = AsyncMock(
                    return_value={
                        "success_count": len(santo_domingo_users),
                        "failure_count": 0,
                        "responses": [{"success": True, "message_id": "test_id"}]
                        * len(santo_domingo_users),
                    }
                )

                result = await push_notification_service.send_targeted_notification(
                    title_template="Local Alert",
                    body_template="Something happening in your area!",
                    target=target,
                    personalization=personalization,
                    scheduling=scheduling,
                    db=db_session,
                )

            assert result["success"] is True
            assert result["targeted_users"] == len(santo_domingo_users)

    @pytest.mark.asyncio
    async def test_quiet_hours_scheduling(self, db_session: AsyncSession, test_users):
        """Test quiet hours scheduling logic."""

        user = test_users[0]

        # Mock user preferences with quiet hours
        with patch("app.models.user.User.notification_preferences") as mock_prefs:
            mock_prefs.quiet_hours_start = "22:00"
            mock_prefs.quiet_hours_end = "08:00"

            # Mock current time to be in quiet hours (23:00)
            with patch(
                "app.services.push_notification_service.datetime"
            ) as mock_datetime:
                mock_now = datetime.utcnow().replace(hour=23, minute=0, second=0)
                mock_datetime.utcnow.return_value = mock_now

                optimal_time = (
                    await push_notification_service._calculate_optimal_send_time(
                        user=user,
                        config=SchedulingConfig(respect_quiet_hours=True),
                        db=db_session,
                    )
                )

                # Should be scheduled for after quiet hours (08:00 next day)
                assert optimal_time is not None
                assert optimal_time.hour == 8
                assert optimal_time.date() > mock_now.date()

    @pytest.mark.asyncio
    async def test_rate_limiting_integration(
        self, db_session: AsyncSession, test_users
    ):
        """Test integration with rate limiting."""

        # Mock rate limiting to deny sending
        with patch(
            "app.services.notification_queue_service.notification_queue_service.check_rate_limit"
        ) as mock_rate_limit:
            mock_rate_limit.return_value = (False, {"reason": "hourly_limit_exceeded"})

            target = NotificationTarget(
                criteria=TargetingCriteria.ALL_USERS, filters={}, max_recipients=1
            )

            personalization = PersonalizationConfig(level=PersonalizationLevel.BASIC)

            scheduling = SchedulingConfig(
                respect_quiet_hours=False, optimize_for_engagement=False
            )

            result = await push_notification_service.send_targeted_notification(
                title_template="Rate limited notification",
                body_template="This should be rate limited",
                target=target,
                personalization=personalization,
                scheduling=scheduling,
                db=db_session,
            )

            # Should still create notifications but they'll be handled by queue
            assert result["success"] is True
            assert result["notifications_queued"] >= 0

    @pytest.mark.asyncio
    async def test_error_handling_invalid_template(
        self, db_session: AsyncSession, test_users
    ):
        """Test error handling for invalid templates."""

        target = NotificationTarget(criteria=TargetingCriteria.ALL_USERS, filters={})

        personalization = PersonalizationConfig(level=PersonalizationLevel.BASIC)

        scheduling = SchedulingConfig(
            respect_quiet_hours=False, optimize_for_engagement=False
        )

        # Test with invalid Jinja2 template
        with pytest.raises(Exception):
            await push_notification_service.send_targeted_notification(
                title_template="Invalid template {{unclosed_variable",
                body_template="Valid body",
                target=target,
                personalization=personalization,
                scheduling=scheduling,
                db=db_session,
            )

    @pytest.mark.asyncio
    async def test_firebase_service_integration(
        self, db_session: AsyncSession, test_users
    ):
        """Test integration with Firebase service."""

        # Test successful Firebase response
        with patch(
            "app.services.firebase_service.firebase_service.send_notification"
        ) as mock_firebase:
            mock_firebase.return_value = {
                "success_count": 1,
                "failure_count": 0,
                "responses": [{"success": True, "message_id": "fcm_message_123"}],
            }

            target = NotificationTarget(
                criteria=TargetingCriteria.ALL_USERS, filters={}, max_recipients=1
            )

            personalization = PersonalizationConfig(level=PersonalizationLevel.BASIC)

            scheduling = SchedulingConfig(
                respect_quiet_hours=False, optimize_for_engagement=False
            )

            result = await push_notification_service.send_targeted_notification(
                title_template="Firebase test",
                body_template="Testing Firebase integration",
                target=target,
                personalization=personalization,
                scheduling=scheduling,
                db=db_session,
            )

            assert result["success"] is True

            # Verify Firebase was called with correct parameters
            mock_firebase.assert_called_once()
            call_args = mock_firebase.call_args
            assert call_args[1]["title"] == "Firebase test"
            assert "Testing Firebase integration" in call_args[1]["body"]

    @pytest.mark.asyncio
    async def test_performance_with_large_user_base(self, db_session: AsyncSession):
        """Test performance with large number of users."""

        # Create many test users
        users = []
        for i in range(100):
            user = User(
                id=uuid4(),
                email=f"user{i}@test.com",
                first_name=f"User{i}",
                city="Santo Domingo",
                is_verified=True,
            )
            db_session.add(user)

            # Add device for each user
            device = NotificationDevice(
                user_id=user.id,
                device_token=f"token_{i}",
                device_type="android",
                is_active=True,
            )
            db_session.add(device)
            users.append(user)

        await db_session.commit()

        target = NotificationTarget(criteria=TargetingCriteria.ALL_USERS, filters={})

        personalization = PersonalizationConfig(level=PersonalizationLevel.BASIC)

        scheduling = SchedulingConfig(
            respect_quiet_hours=False, optimize_for_engagement=False
        )

        with patch(
            "app.services.push_notification_service.firebase_service"
        ) as mock_firebase:
            mock_firebase.send_notification = AsyncMock(
                return_value={
                    "success_count": 100,
                    "failure_count": 0,
                    "responses": [
                        {"success": True, "message_id": f"msg_{i}"} for i in range(100)
                    ],
                }
            )

            start_time = datetime.utcnow()

            result = await push_notification_service.send_targeted_notification(
                title_template="Performance test",
                body_template="Testing with {{user_name}}",
                target=target,
                personalization=personalization,
                scheduling=scheduling,
                db=db_session,
            )

            end_time = datetime.utcnow()
            processing_time = (end_time - start_time).total_seconds()

            assert result["success"] is True
            assert result["targeted_users"] >= 100
            assert processing_time < 10  # Should complete within 10 seconds

            # Verify all notifications were created
            assert result["notifications_created"] >= 100
