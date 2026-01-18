"""Tests for analytics models."""

from datetime import datetime, timedelta
from decimal import Decimal
from uuid import uuid4

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.analytics import (
    AnalyticsEvent,
    ConversionFunnel,
    DeviceType,
    EventType,
    MarketAnalytics,
    PropertyAnalytics,
    SearchAnalytics,
    UserAnalytics,
)
from app.models.property import Property
from app.models.tour import Tour
from app.models.user import User


class TestAnalyticsModels:
    """Test analytics model functionality."""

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

    async def test_analytics_event_creation(
        self, db_session: AsyncSession, user: User, property: Property
    ):
        """Test creating an analytics event."""

        event = AnalyticsEvent(
            event_type=EventType.PROPERTY_VIEW,
            event_name="property_viewed",
            event_category="property",
            user_id=user.id,
            session_id="test_session_123",
            property_id=property.id,
            event_data={"view_source": "search_results"},
            page_url="https://nicehouse.com/properties/123",
            referrer_url="https://nicehouse.com/search",
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            ip_address="192.168.1.1",
            device_type=DeviceType.DESKTOP,
            browser="Chrome",
            os="Windows",
            country="DO",
            city="Santo Domingo",
            duration=30000,
        )

        db_session.add(event)
        await db_session.commit()

        assert event.id is not None
        assert event.event_type == EventType.PROPERTY_VIEW
        assert event.event_name == "property_viewed"
        assert event.user_id == user.id
        assert event.property_id == property.id
        assert event.event_data["view_source"] == "search_results"
        assert event.timestamp is not None

    async def test_property_analytics_creation(
        self, db_session: AsyncSession, property: Property
    ):
        """Test creating property analytics."""

        date = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)

        analytics = PropertyAnalytics(
            property_id=property.id,
            date=date,
            hour=None,  # Daily analytics
            total_views=150,
            unique_views=120,
            authenticated_views=80,
            anonymous_views=70,
            favorites_added=15,
            shares=5,
            contact_requests=8,
            tour_requests=12,
            desktop_views=90,
            mobile_views=50,
            tablet_views=10,
            top_countries={"DO": 120, "US": 20, "CA": 10},
            top_cities={"Santo Domingo": 80, "Santiago": 30, "New York": 15},
            view_duration_avg=45,
            conversion_rate=Decimal("8.0"),
        )

        db_session.add(analytics)
        await db_session.commit()

        assert analytics.id is not None
        assert analytics.property_id == property.id
        assert analytics.total_views == 150
        assert analytics.unique_views == 120
        assert analytics.conversion_rate == Decimal("8.0")
        assert analytics.top_countries["DO"] == 120
        assert analytics.created_at is not None

    async def test_user_analytics_creation(self, db_session: AsyncSession, user: User):
        """Test creating user analytics."""

        date = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)

        analytics = UserAnalytics(
            user_id=user.id,
            date=date,
            sessions=5,
            session_duration_avg=1200,  # 20 minutes
            pages_per_session=Decimal("8.5"),
            properties_viewed=25,
            unique_properties_viewed=20,
            searches_performed=8,
            favorites_added=3,
            tours_requested=2,
            messages_sent=15,
            conversations_started=3,
            primary_device=DeviceType.MOBILE,
            device_usage={"mobile": 70, "desktop": 30},
            most_active_hour=14,  # 2 PM
            most_active_day=1,  # Tuesday
            preferred_property_types=["apartment", "house"],
            avg_price_range={"min": 100000, "max": 300000},
        )

        db_session.add(analytics)
        await db_session.commit()

        assert analytics.id is not None
        assert analytics.user_id == user.id
        assert analytics.sessions == 5
        assert analytics.session_duration_avg == 1200
        assert analytics.primary_device == DeviceType.MOBILE
        assert analytics.device_usage["mobile"] == 70
        assert analytics.preferred_property_types == ["apartment", "house"]

    async def test_search_analytics_creation(
        self, db_session: AsyncSession, user: User
    ):
        """Test creating search analytics."""

        search = SearchAnalytics(
            search_query="apartamento 2 habitaciones",
            search_filters={
                "property_type": "apartment",
                "bedrooms": 2,
                "price_range": {"min": 100000, "max": 200000},
                "location": "Santo Domingo",
            },
            search_location="Santo Domingo",
            results_count=45,
            results_clicked=3,
            first_click_position=2,
            user_id=user.id,
            session_id="test_session_123",
            search_duration=850,  # milliseconds
            user_location={"lat": 18.4861, "lng": -69.9312},
        )

        db_session.add(search)
        await db_session.commit()

        assert search.id is not None
        assert search.search_query == "apartamento 2 habitaciones"
        assert search.search_filters["property_type"] == "apartment"
        assert search.results_count == 45
        assert search.results_clicked == 3
        assert search.user_location["lat"] == 18.4861

    async def test_market_analytics_creation(self, db_session: AsyncSession):
        """Test creating market analytics."""

        date = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)

        market = MarketAnalytics(
            location="Santo Domingo",
            location_type="city",
            date=date,
            period_type="daily",
            total_properties=1250,
            new_properties=15,
            sold_properties=8,
            price_changes=25,
            avg_price=Decimal("185000.00"),
            median_price=Decimal("165000.00"),
            min_price=Decimal("75000.00"),
            max_price=Decimal("850000.00"),
            price_per_sqm_avg=Decimal("1850.00"),
            total_views=5420,
            total_searches=890,
            total_tours=125,
            views_per_property=Decimal("4.34"),
            tours_per_property=Decimal("0.10"),
            time_on_market_avg=45,
            property_type_distribution={
                "apartment": 60,
                "house": 30,
                "townhouse": 8,
                "penthouse": 2,
            },
            price_trend=Decimal("2.5"),  # 2.5% increase
            activity_trend=Decimal("15.3"),  # 15.3% increase in views
            inventory_trend=Decimal("-1.2"),  # 1.2% decrease in inventory
        )

        db_session.add(market)
        await db_session.commit()

        assert market.id is not None
        assert market.location == "Santo Domingo"
        assert market.total_properties == 1250
        assert market.avg_price == Decimal("185000.00")
        assert market.property_type_distribution["apartment"] == 60
        assert market.price_trend == Decimal("2.5")

    async def test_conversion_funnel_creation(self, db_session: AsyncSession):
        """Test creating conversion funnel analytics."""

        date = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)

        funnel = ConversionFunnel(
            funnel_name="property_to_tour",
            funnel_steps=[
                "property_view",
                "contact_form",
                "tour_request",
                "tour_complete",
            ],
            date=date,
            step_counts={
                "property_view": 1000,
                "contact_form": 150,
                "tour_request": 80,
                "tour_complete": 45,
            },
            step_conversion_rates={
                "contact_form": 15.0,  # 15% of views lead to contact
                "tour_request": 53.3,  # 53.3% of contacts lead to tour request
                "tour_complete": 56.25,  # 56.25% of requests lead to completed tour
            },
            segment_type="device",
            segment_value="mobile",
            total_entries=1000,
            total_conversions=45,
            overall_conversion_rate=Decimal("4.5"),
        )

        db_session.add(funnel)
        await db_session.commit()

        assert funnel.id is not None
        assert funnel.funnel_name == "property_to_tour"
        assert len(funnel.funnel_steps) == 4
        assert funnel.step_counts["property_view"] == 1000
        assert funnel.step_conversion_rates["contact_form"] == 15.0
        assert funnel.overall_conversion_rate == Decimal("4.5")

    async def test_analytics_event_relationships(
        self, db_session: AsyncSession, user: User, property: Property, tour: Tour
    ):
        """Test analytics event relationships."""

        event = AnalyticsEvent(
            event_type=EventType.TOUR_REQUEST,
            event_name="tour_requested",
            user_id=user.id,
            property_id=property.id,
            tour_id=tour.id,
            session_id="test_session_123",
        )

        db_session.add(event)
        await db_session.commit()

        # Test relationships
        await db_session.refresh(event, ["user", "property", "tour"])

        assert event.user is not None
        assert event.user.id == user.id
        assert event.user.email == "test@example.com"

        assert event.property is not None
        assert event.property.id == property.id
        assert event.property.title == "Test Property"

        assert event.tour is not None
        assert event.tour.id == tour.id

    async def test_property_analytics_relationships(
        self, db_session: AsyncSession, property: Property
    ):
        """Test property analytics relationships."""

        analytics = PropertyAnalytics(
            property_id=property.id, date=datetime.utcnow(), total_views=100
        )

        db_session.add(analytics)
        await db_session.commit()

        # Test relationship
        await db_session.refresh(analytics, ["property"])

        assert analytics.property is not None
        assert analytics.property.id == property.id
        assert analytics.property.title == "Test Property"

    async def test_user_analytics_relationships(
        self, db_session: AsyncSession, user: User
    ):
        """Test user analytics relationships."""

        analytics = UserAnalytics(user_id=user.id, date=datetime.utcnow(), sessions=5)

        db_session.add(analytics)
        await db_session.commit()

        # Test relationship
        await db_session.refresh(analytics, ["user"])

        assert analytics.user is not None
        assert analytics.user.id == user.id
        assert analytics.user.email == "test@example.com"

    async def test_search_analytics_relationships(
        self, db_session: AsyncSession, user: User
    ):
        """Test search analytics relationships."""

        search = SearchAnalytics(
            search_query="test search", user_id=user.id, results_count=10
        )

        db_session.add(search)
        await db_session.commit()

        # Test relationship
        await db_session.refresh(search, ["user"])

        assert search.user is not None
        assert search.user.id == user.id
        assert search.user.email == "test@example.com"

    async def test_analytics_event_enum_values(self, db_session: AsyncSession):
        """Test analytics event enum values."""

        # Test all event types
        event_types = [
            EventType.PAGE_VIEW,
            EventType.PROPERTY_VIEW,
            EventType.PROPERTY_SEARCH,
            EventType.PROPERTY_FAVORITE,
            EventType.TOUR_REQUEST,
            EventType.CHAT_START,
            EventType.USER_REGISTER,
            EventType.VERIFICATION_START,
        ]

        for event_type in event_types:
            event = AnalyticsEvent(
                event_type=event_type,
                event_name=f"test_{event_type.value}",
                session_id="test_session",
            )

            db_session.add(event)

        await db_session.commit()

        # Verify all events were created
        result = await db_session.execute(
            select(AnalyticsEvent).where(AnalyticsEvent.session_id == "test_session")
        )
        events = result.scalars().all()

        assert len(events) == len(event_types)

        # Verify event types
        created_types = {event.event_type for event in events}
        expected_types = set(event_types)
        assert created_types == expected_types

    async def test_device_type_enum_values(self, db_session: AsyncSession):
        """Test device type enum values."""

        device_types = [DeviceType.DESKTOP, DeviceType.MOBILE, DeviceType.TABLET]

        for device_type in device_types:
            event = AnalyticsEvent(
                event_type=EventType.PAGE_VIEW,
                event_name=f"test_{device_type.value}",
                device_type=device_type,
                session_id=f"session_{device_type.value}",
            )

            db_session.add(event)

        await db_session.commit()

        # Verify all events were created with correct device types
        for device_type in device_types:
            result = await db_session.execute(
                select(AnalyticsEvent).where(
                    AnalyticsEvent.session_id == f"session_{device_type.value}"
                )
            )
            event = result.scalar_one()
            assert event.device_type == device_type

    async def test_analytics_indexes_performance(
        self, db_session: AsyncSession, user: User, property: Property
    ):
        """Test that analytics indexes work correctly."""

        # Create multiple events for testing indexes
        events = []
        for i in range(10):
            event = AnalyticsEvent(
                event_type=EventType.PROPERTY_VIEW,
                event_name=f"test_event_{i}",
                user_id=user.id,
                property_id=property.id,
                session_id=f"session_{i}",
                timestamp=datetime.utcnow() - timedelta(hours=i),
            )
            events.append(event)
            db_session.add(event)

        await db_session.commit()

        # Test user_id index
        result = await db_session.execute(
            select(AnalyticsEvent).where(AnalyticsEvent.user_id == user.id)
        )
        user_events = result.scalars().all()
        assert len(user_events) == 10

        # Test property_id index
        result = await db_session.execute(
            select(AnalyticsEvent).where(AnalyticsEvent.property_id == property.id)
        )
        property_events = result.scalars().all()
        assert len(property_events) == 10

        # Test timestamp index (recent events first)
        result = await db_session.execute(
            select(AnalyticsEvent)
            .where(AnalyticsEvent.user_id == user.id)
            .order_by(AnalyticsEvent.timestamp.desc())
            .limit(3)
        )
        recent_events = result.scalars().all()
        assert len(recent_events) == 3

        # Verify ordering (most recent first)
        for i in range(len(recent_events) - 1):
            assert recent_events[i].timestamp >= recent_events[i + 1].timestamp
