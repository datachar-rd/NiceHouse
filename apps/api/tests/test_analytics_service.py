"""Tests for analytics service."""

from datetime import datetime, timedelta
from decimal import Decimal
from unittest.mock import AsyncMock, patch
from uuid import uuid4

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.analytics import (
    AnalyticsEvent,
    DeviceType,
    EventType,
    PropertyAnalytics,
    SearchAnalytics,
    UserAnalytics,
)
from app.models.property import Property
from app.models.tour import Tour
from app.models.user import User
from app.services.analytics_service import AnalyticsError, analytics_service


class TestAnalyticsService:
    """Test analytics service functionality."""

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
            is_active=True,
        )
        db_session.add(property)
        await db_session.commit()
        return property

    async def test_track_event_success(
        self, db_session: AsyncSession, user: User, property: Property
    ):
        """Test successful event tracking."""

        with patch.object(analytics_service, "_send_to_elasticsearch") as mock_es:
            mock_es.return_value = None

            result = await analytics_service.track_event(
                event_type=EventType.PROPERTY_VIEW,
                event_name="property_viewed",
                user_id=user.id,
                session_id="test_session_123",
                property_id=property.id,
                event_data={"view_source": "search"},
                page_url="https://nicehouse.com/properties/123",
                device_type=DeviceType.MOBILE,
                browser="Chrome",
                os="Android",
                country="DO",
                city="Santo Domingo",
                duration=30000,
                db=db_session,
            )

            assert result["success"] is True
            assert "event_id" in result
            assert "timestamp" in result

            # Verify event was created in database
            events_result = await db_session.execute(
                select(AnalyticsEvent).where(
                    AnalyticsEvent.session_id == "test_session_123"
                )
            )
            event = events_result.scalar_one()

            assert event.event_type == EventType.PROPERTY_VIEW
            assert event.user_id == user.id
            assert event.property_id == property.id
            assert event.device_type == DeviceType.MOBILE
            assert event.event_data["view_source"] == "search"

    async def test_track_property_view(
        self, db_session: AsyncSession, user: User, property: Property
    ):
        """Test tracking property view."""

        with patch.object(analytics_service, "_send_to_elasticsearch") as mock_es:
            mock_es.return_value = None

            result = await analytics_service.track_property_view(
                property_id=property.id,
                user_id=user.id,
                session_id="test_session_123",
                referrer_url="https://nicehouse.com/search",
                device_type=DeviceType.MOBILE,
                duration=45000,
                db=db_session,
            )

            assert result["success"] is True

            # Verify event was created
            events_result = await db_session.execute(
                select(AnalyticsEvent).where(
                    and_(
                        AnalyticsEvent.property_id == property.id,
                        AnalyticsEvent.event_type == EventType.PROPERTY_VIEW,
                    )
                )
            )
            event = events_result.scalar_one()

            assert event.user_id == user.id
            assert event.duration == 45000
            assert event.referrer_url == "https://nicehouse.com/search"

    async def test_track_search(self, db_session: AsyncSession, user: User):
        """Test tracking search event."""

        with patch.object(analytics_service, "_send_to_elasticsearch") as mock_es:
            mock_es.return_value = None

            search_filters = {
                "property_type": "apartment",
                "bedrooms": 2,
                "price_range": {"min": 100000, "max": 200000},
            }

            result = await analytics_service.track_search(
                search_query="apartamento 2 habitaciones",
                search_filters=search_filters,
                search_location="Santo Domingo",
                results_count=25,
                user_id=user.id,
                session_id="test_session_123",
                search_duration=1200,
                user_location={"lat": 18.4861, "lng": -69.9312},
                db=db_session,
            )

            assert result["success"] is True
            assert "search_id" in result

            # Verify search analytics was created
            search_result = await db_session.execute(
                select(SearchAnalytics).where(
                    SearchAnalytics.search_query == "apartamento 2 habitaciones"
                )
            )
            search = search_result.scalar_one()

            assert search.user_id == user.id
            assert search.results_count == 25
            assert search.search_filters["property_type"] == "apartment"
            assert search.user_location["lat"] == 18.4861

    async def test_update_property_analytics(
        self, db_session: AsyncSession, user: User, property: Property
    ):
        """Test updating property analytics."""

        # Create some events first
        events = [
            AnalyticsEvent(
                event_type=EventType.PROPERTY_VIEW,
                event_name="property_viewed",
                user_id=user.id,
                property_id=property.id,
                session_id=f"session_{i}",
                device_type=DeviceType.MOBILE if i % 2 else DeviceType.DESKTOP,
                duration=30000 + (i * 1000),
                country="DO",
                city="Santo Domingo",
            )
            for i in range(5)
        ]

        # Add engagement events
        events.extend(
            [
                AnalyticsEvent(
                    event_type=EventType.PROPERTY_FAVORITE,
                    event_name="property_favorited",
                    user_id=user.id,
                    property_id=property.id,
                    session_id="fav_session",
                ),
                AnalyticsEvent(
                    event_type=EventType.TOUR_REQUEST,
                    event_name="tour_requested",
                    user_id=user.id,
                    property_id=property.id,
                    session_id="tour_session",
                ),
            ]
        )

        for event in events:
            db_session.add(event)

        await db_session.commit()

        # Update analytics
        result = await analytics_service.update_property_analytics(
            property_id=property.id, db=db_session
        )

        assert result["success"] is True
        assert result["total_views"] == 5
        assert result["conversion_rate"] > 0

        # Verify analytics record was created/updated
        analytics_result = await db_session.execute(
            select(PropertyAnalytics).where(
                PropertyAnalytics.property_id == property.id
            )
        )
        analytics = analytics_result.scalar_one()

        assert analytics.total_views == 5
        assert analytics.unique_views == 5  # 5 different sessions
        assert analytics.favorites_added == 1
        assert analytics.tour_requests == 1
        assert analytics.mobile_views == 3  # 3 mobile events (indexes 1, 3, 5)
        assert analytics.desktop_views == 2  # 2 desktop events (indexes 0, 2, 4)

    async def test_get_property_performance(
        self, db_session: AsyncSession, property: Property
    ):
        """Test getting property performance metrics."""

        # Create property analytics data
        date = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)

        analytics_records = [
            PropertyAnalytics(
                property_id=property.id,
                date=date - timedelta(days=i),
                total_views=100 - (i * 5),
                unique_views=80 - (i * 4),
                tour_requests=10 - i,
                contact_requests=5 - i,
                conversion_rate=Decimal(str(8.0 - (i * 0.5))),
                top_countries={"DO": 80, "US": 15, "CA": 5},
                top_cities={"Santo Domingo": 60, "Santiago": 20},
            )
            for i in range(7)  # 7 days of data
        ]

        for analytics in analytics_records:
            db_session.add(analytics)

        await db_session.commit()

        # Get performance data
        result = await analytics_service.get_property_performance(
            property_id=property.id,
            start_date=date - timedelta(days=6),
            end_date=date,
            db=db_session,
        )

        assert "property_id" in result
        assert "metrics" in result
        assert "daily_trends" in result
        assert "geographic_data" in result

        metrics = result["metrics"]
        assert metrics["total_views"] == sum(100 - (i * 5) for i in range(7))
        assert metrics["tour_requests"] == sum(10 - i for i in range(7))
        assert len(result["daily_trends"]) == 7

    async def test_get_user_behavior_insights(
        self, db_session: AsyncSession, user: User, property: Property
    ):
        """Test getting user behavior insights."""

        # Create user analytics data
        date = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)

        user_analytics = UserAnalytics(
            user_id=user.id,
            date=date,
            sessions=8,
            session_duration_avg=1800,  # 30 minutes
            pages_per_session=Decimal("12.5"),
            properties_viewed=45,
            unique_properties_viewed=35,
            searches_performed=12,
            tours_requested=3,
            messages_sent=25,
            primary_device=DeviceType.MOBILE,
            device_usage={"mobile": 70, "desktop": 30},
            most_active_hour=14,
            preferred_property_types=["apartment", "house"],
        )

        db_session.add(user_analytics)

        # Create some recent events
        recent_events = [
            AnalyticsEvent(
                event_type=EventType.PROPERTY_VIEW,
                event_name="property_viewed",
                user_id=user.id,
                property_id=property.id,
                session_id=f"recent_session_{i}",
                timestamp=datetime.utcnow() - timedelta(hours=i),
            )
            for i in range(3)
        ]

        for event in recent_events:
            db_session.add(event)

        await db_session.commit()

        # Get behavior insights
        result = await analytics_service.get_user_behavior_insights(
            user_id=user.id, days=30, db=db_session
        )

        assert "user_id" in result
        assert "summary" in result
        assert "behavioral_patterns" in result
        assert "recent_activity" in result

        summary = result["summary"]
        assert summary["total_sessions"] == 8
        assert summary["avg_session_duration"] == 1800
        assert summary["total_properties_viewed"] == 45

        patterns = result["behavioral_patterns"]
        assert patterns["primary_device"] == "mobile"
        assert patterns["device_usage"]["mobile"] == 70
        assert patterns["most_active_hour"] == 14

        assert len(result["recent_activity"]) == 3

    async def test_event_category_mapping(self):
        """Test event category mapping."""

        # Test category mapping for different event types
        test_cases = [
            (EventType.PAGE_VIEW, "navigation"),
            (EventType.PROPERTY_VIEW, "property"),
            (EventType.PROPERTY_SEARCH, "search"),
            (EventType.PROPERTY_FAVORITE, "engagement"),
            (EventType.TOUR_REQUEST, "conversion"),
            (EventType.CHAT_START, "communication"),
            (EventType.USER_REGISTER, "user"),
            (EventType.VERIFICATION_START, "verification"),
        ]

        for event_type, expected_category in test_cases:
            category = analytics_service._get_event_category(event_type)
            assert category == expected_category

    async def test_elasticsearch_integration(
        self, db_session: AsyncSession, user: User
    ):
        """Test Elasticsearch integration."""

        with patch.object(
            analytics_service.elasticsearch, "index_document"
        ) as mock_index:
            mock_index.return_value = {"result": "created"}

            result = await analytics_service.track_event(
                event_type=EventType.PROPERTY_VIEW,
                event_name="property_viewed",
                user_id=user.id,
                session_id="test_session",
                event_data={"test": "data"},
                db=db_session,
            )

            assert result["success"] is True

            # Verify Elasticsearch was called
            mock_index.assert_called_once()
            call_args = mock_index.call_args

            # Check document structure
            document = call_args.kwargs["document"]
            assert document["event_type"] == "property_view"
            assert document["user_id"] == str(user.id)
            assert document["event_data"]["test"] == "data"

    async def test_elasticsearch_failure_handling(
        self, db_session: AsyncSession, user: User
    ):
        """Test handling Elasticsearch failures gracefully."""

        with patch.object(
            analytics_service.elasticsearch, "index_document"
        ) as mock_index:
            mock_index.side_effect = Exception("Elasticsearch connection failed")

            # Should not raise error even if Elasticsearch fails
            result = await analytics_service.track_event(
                event_type=EventType.PROPERTY_VIEW,
                event_name="property_viewed",
                user_id=user.id,
                session_id="test_session",
                db=db_session,
            )

            assert result["success"] is True

            # Verify event was still saved to database
            events_result = await db_session.execute(
                select(AnalyticsEvent).where(
                    AnalyticsEvent.session_id == "test_session"
                )
            )
            event = events_result.scalar_one()
            assert event is not None

    async def test_property_analytics_aggregation(
        self, db_session: AsyncSession, user: User, property: Property
    ):
        """Test property analytics aggregation logic."""

        # Create events for a specific hour
        target_date = datetime.utcnow().replace(minute=0, second=0, microsecond=0)

        # Create multiple view events
        view_events = []
        for i in range(10):
            event = AnalyticsEvent(
                event_type=EventType.PROPERTY_VIEW,
                event_name="property_viewed",
                user_id=user.id if i < 7 else None,  # 7 authenticated, 3 anonymous
                property_id=property.id,
                session_id=f"session_{i}",
                device_type=DeviceType.MOBILE if i < 6 else DeviceType.DESKTOP,
                timestamp=target_date + timedelta(minutes=i * 5),
                duration=(30 + i) * 1000,  # Varying durations
                country="DO",
                city="Santo Domingo" if i < 8 else "Santiago",
            )
            view_events.append(event)
            db_session.add(event)

        # Create engagement events
        engagement_events = [
            AnalyticsEvent(
                event_type=EventType.PROPERTY_FAVORITE,
                event_name="property_favorited",
                user_id=user.id,
                property_id=property.id,
                session_id="fav_session_1",
                timestamp=target_date + timedelta(minutes=15),
            ),
            AnalyticsEvent(
                event_type=EventType.PROPERTY_FAVORITE,
                event_name="property_favorited",
                user_id=user.id,
                property_id=property.id,
                session_id="fav_session_2",
                timestamp=target_date + timedelta(minutes=25),
            ),
            AnalyticsEvent(
                event_type=EventType.TOUR_REQUEST,
                event_name="tour_requested",
                user_id=user.id,
                property_id=property.id,
                session_id="tour_session",
                timestamp=target_date + timedelta(minutes=35),
            ),
        ]

        for event in engagement_events:
            db_session.add(event)

        await db_session.commit()

        # Update analytics
        result = await analytics_service.update_property_analytics(
            property_id=property.id,
            date=target_date,
            hour=target_date.hour,
            db=db_session,
        )

        assert result["success"] is True
        assert result["total_views"] == 10

        # Verify analytics record
        analytics_result = await db_session.execute(
            select(PropertyAnalytics).where(
                and_(
                    PropertyAnalytics.property_id == property.id,
                    PropertyAnalytics.date == target_date,
                    PropertyAnalytics.hour == target_date.hour,
                )
            )
        )
        analytics = analytics_result.scalar_one()

        assert analytics.total_views == 10
        assert analytics.unique_views == 10  # 10 different sessions
        assert analytics.authenticated_views == 7
        assert analytics.anonymous_views == 3
        assert analytics.mobile_views == 6
        assert analytics.desktop_views == 4
        assert analytics.favorites_added == 2
        assert analytics.tour_requests == 1
        assert analytics.conversion_rate > 0

        # Check geographic data
        assert analytics.top_cities["Santo Domingo"] == 8
        assert analytics.top_cities["Santiago"] == 2

    async def test_get_event_category(self):
        """Test event category determination."""

        test_cases = [
            (EventType.PAGE_VIEW, "navigation"),
            (EventType.PROPERTY_VIEW, "property"),
            (EventType.PROPERTY_SEARCH, "search"),
            (EventType.PROPERTY_FAVORITE, "engagement"),
            (EventType.TOUR_REQUEST, "conversion"),
            (EventType.CHAT_START, "communication"),
            (EventType.USER_REGISTER, "user"),
            (EventType.VERIFICATION_START, "verification"),
        ]

        for event_type, expected_category in test_cases:
            category = analytics_service._get_event_category(event_type)
            assert category == expected_category

    async def test_analytics_with_anonymous_user(
        self, db_session: AsyncSession, property: Property
    ):
        """Test analytics tracking for anonymous users."""

        with patch.object(analytics_service, "_send_to_elasticsearch") as mock_es:
            mock_es.return_value = None

            result = await analytics_service.track_event(
                event_type=EventType.PROPERTY_VIEW,
                event_name="property_viewed",
                user_id=None,  # Anonymous user
                session_id="anonymous_session_123",
                anonymous_id="anonymous_123",
                property_id=property.id,
                device_type=DeviceType.MOBILE,
                db=db_session,
            )

            assert result["success"] is True

            # Verify event was created for anonymous user
            events_result = await db_session.execute(
                select(AnalyticsEvent).where(
                    AnalyticsEvent.anonymous_id == "anonymous_123"
                )
            )
            event = events_result.scalar_one()

            assert event.user_id is None
            assert event.anonymous_id == "anonymous_123"
            assert event.property_id == property.id
