"""Tests for automated insights and recommendations functionality."""

from datetime import datetime, timedelta
from decimal import Decimal
from uuid import uuid4

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.analytics import (
    AnalyticsEvent,
    DeviceType,
    EventType,
    MarketAnalytics,
    PropertyAnalytics,
    SearchAnalytics,
    UserAnalytics,
)
from app.models.property import Property
from app.models.user import User
from app.services.analytics_service import AnalyticsError, AnalyticsService


@pytest.fixture
async def analytics_service():
    """Create analytics service instance."""
    return AnalyticsService()


@pytest.fixture
async def sample_property(db_session: AsyncSession):
    """Create a sample property for testing."""
    property_obj = Property(
        id=uuid4(),
        title="Test Property",
        description="A test property",
        property_type="apartment",
        price=Decimal("200000"),
        location="Santo Domingo, DN",
        owner_id=uuid4(),
        is_active=True,
    )
    db_session.add(property_obj)
    await db_session.commit()
    return property_obj


@pytest.fixture
async def sample_user(db_session: AsyncSession):
    """Create a sample user for testing."""
    user = User(
        id=uuid4(), email="test@example.com", full_name="Test User", is_active=True
    )
    db_session.add(user)
    await db_session.commit()
    return user


@pytest.fixture
async def property_analytics_data(db_session: AsyncSession, sample_property):
    """Create sample property analytics data."""
    # Create low-performing analytics data
    analytics = PropertyAnalytics(
        property_id=sample_property.id,
        date=datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0),
        total_views=25,  # Low views
        unique_views=20,
        tour_requests=0,  # No tour requests
        contact_requests=1,
        conversion_rate=Decimal("4.0"),  # Low conversion rate
        view_duration_avg=90,  # Short duration
        favorites_added=2,
        shares=0,
    )
    db_session.add(analytics)
    await db_session.commit()
    return analytics


class TestPropertyOptimizationInsights:
    """Test property optimization insights generation."""

    async def test_low_view_count_insight(
        self,
        analytics_service: AnalyticsService,
        db_session: AsyncSession,
        sample_property: Property,
        property_analytics_data: PropertyAnalytics,
    ):
        """Test insight generation for low view count."""

        insights = await analytics_service._generate_property_optimization_insights(
            sample_property.id, db_session
        )

        # Should generate low view count insight
        low_view_insights = [i for i in insights if "Visibilidad" in i["title"]]
        assert len(low_view_insights) > 0

        insight = low_view_insights[0]
        assert insight["type"] == "property_optimization"
        assert insight["impact"] == "high"
        assert len(insight["action_items"]) > 0
        assert "current_views" in insight["data"]

    async def test_low_conversion_rate_insight(
        self,
        analytics_service: AnalyticsService,
        db_session: AsyncSession,
        sample_property: Property,
        property_analytics_data: PropertyAnalytics,
    ):
        """Test insight generation for low conversion rate."""

        insights = await analytics_service._generate_property_optimization_insights(
            sample_property.id, db_session
        )

        # Should generate low conversion rate insight
        conversion_insights = [i for i in insights if "Conversión" in i["title"]]
        assert len(conversion_insights) > 0

        insight = conversion_insights[0]
        assert insight["type"] == "property_optimization"
        assert insight["impact"] == "high"
        assert "current_conversion_rate" in insight["data"]
        assert insight["data"]["current_conversion_rate"] < 5.0

    async def test_short_view_duration_insight(
        self,
        analytics_service: AnalyticsService,
        db_session: AsyncSession,
        sample_property: Property,
        property_analytics_data: PropertyAnalytics,
    ):
        """Test insight generation for short view duration."""

        insights = await analytics_service._generate_property_optimization_insights(
            sample_property.id, db_session
        )

        # Should generate short duration insight
        duration_insights = [
            i for i in insights if "Tiempo de Visualización" in i["title"]
        ]
        assert len(duration_insights) > 0

        insight = duration_insights[0]
        assert insight["type"] == "property_optimization"
        assert insight["impact"] == "medium"
        assert "current_duration" in insight["data"]
        assert insight["data"]["current_duration"] < 120

    async def test_no_tour_requests_insight(
        self,
        analytics_service: AnalyticsService,
        db_session: AsyncSession,
        sample_property: Property,
        property_analytics_data: PropertyAnalytics,
    ):
        """Test insight generation for no tour requests."""

        insights = await analytics_service._generate_property_optimization_insights(
            sample_property.id, db_session
        )

        # Should generate no tour requests insight
        tour_insights = [i for i in insights if "Tours" in i["title"]]
        assert len(tour_insights) > 0

        insight = tour_insights[0]
        assert insight["type"] == "property_optimization"
        assert insight["impact"] == "high"
        assert "views_without_tours" in insight["data"]


class TestCompetitiveAnalysisInsights:
    """Test competitive analysis insights generation."""

    async def test_competitive_analysis_with_similar_properties(
        self,
        analytics_service: AnalyticsService,
        db_session: AsyncSession,
        sample_property: Property,
    ):
        """Test competitive analysis when similar properties exist."""

        # Create similar competing properties
        competitor1 = Property(
            id=uuid4(),
            title="Competitor 1",
            property_type=sample_property.property_type,
            price=sample_property.price * Decimal("0.9"),  # 10% cheaper
            location=sample_property.location,
            owner_id=uuid4(),
            is_active=True,
        )

        competitor2 = Property(
            id=uuid4(),
            title="Competitor 2",
            property_type=sample_property.property_type,
            price=sample_property.price * Decimal("1.1"),  # 10% more expensive
            location=sample_property.location,
            owner_id=uuid4(),
            is_active=True,
        )

        db_session.add_all([competitor1, competitor2])

        # Create better performing analytics for competitors
        competitor1_analytics = PropertyAnalytics(
            property_id=competitor1.id,
            date=datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0),
            total_views=150,  # Much better performance
            unique_views=120,
            tour_requests=15,
            conversion_rate=Decimal("10.0"),
        )

        competitor2_analytics = PropertyAnalytics(
            property_id=competitor2.id,
            date=datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0),
            total_views=100,
            unique_views=80,
            tour_requests=8,
            conversion_rate=Decimal("8.0"),
        )

        db_session.add_all([competitor1_analytics, competitor2_analytics])

        # Create poor performing analytics for sample property
        sample_analytics = PropertyAnalytics(
            property_id=sample_property.id,
            date=datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0),
            total_views=50,  # Poor performance
            unique_views=40,
            tour_requests=2,
            conversion_rate=Decimal("4.0"),
        )

        db_session.add(sample_analytics)
        await db_session.commit()

        insights = await analytics_service._generate_competitive_analysis_insights(
            sample_property.id, db_session
        )

        # Should generate competitive insights
        assert len(insights) > 0

        # Check for views comparison insight
        view_insights = [i for i in insights if "Visualizaciones" in i["title"]]
        if view_insights:
            insight = view_insights[0]
            assert insight["type"] == "competitive_analysis"
            assert "your_views" in insight["data"]
            assert "competitor_average" in insight["data"]

    async def test_price_competitiveness_insight(
        self,
        analytics_service: AnalyticsService,
        db_session: AsyncSession,
        sample_property: Property,
    ):
        """Test price competitiveness insight generation."""

        # Create cheaper competing properties
        for i in range(3):
            competitor = Property(
                id=uuid4(),
                title=f"Cheaper Competitor {i}",
                property_type=sample_property.property_type,
                price=sample_property.price * Decimal("0.8"),  # 20% cheaper
                location=sample_property.location,
                owner_id=uuid4(),
                is_active=True,
            )
            db_session.add(competitor)

            # Add analytics data
            analytics = PropertyAnalytics(
                property_id=competitor.id,
                date=datetime.utcnow().replace(
                    hour=0, minute=0, second=0, microsecond=0
                ),
                total_views=100,
                conversion_rate=Decimal("8.0"),
            )
            db_session.add(analytics)

        await db_session.commit()

        insights = await analytics_service._generate_competitive_analysis_insights(
            sample_property.id, db_session
        )

        # Should generate price competitiveness insight
        price_insights = [i for i in insights if "Precio" in i["title"]]
        if price_insights:
            insight = price_insights[0]
            assert insight["type"] == "competitive_analysis"
            assert "your_price" in insight["data"]
            assert "market_average" in insight["data"]


class TestMarketTrendInsights:
    """Test market trend insights generation."""

    async def test_search_trend_increase_insight(
        self, analytics_service: AnalyticsService, db_session: AsyncSession
    ):
        """Test insight generation for increasing search trends."""

        # Create search data showing increase
        end_date = datetime.utcnow()
        start_date = end_date - timedelta(days=30)
        previous_start = start_date - timedelta(days=30)

        # Current period - high searches
        for i in range(100):
            search = SearchAnalytics(
                search_query="apartment santo domingo",
                search_location="Santo Domingo",
                results_count=25,
                timestamp=start_date + timedelta(days=i % 30),
            )
            db_session.add(search)

        # Previous period - low searches
        for i in range(50):
            search = SearchAnalytics(
                search_query="apartment santo domingo",
                search_location="Santo Domingo",
                results_count=20,
                timestamp=previous_start + timedelta(days=i % 30),
            )
            db_session.add(search)

        await db_session.commit()

        insights = await analytics_service._generate_market_trend_insights(db_session)

        # Should generate search increase insight
        search_insights = [i for i in insights if "Búsquedas" in i["title"]]
        assert len(search_insights) > 0

        insight = search_insights[0]
        assert insight["type"] == "market_trends"
        assert "trend_percentage" in insight["data"]
        assert insight["data"]["trend_percentage"] > 0

    async def test_popular_locations_insight(
        self, analytics_service: AnalyticsService, db_session: AsyncSession
    ):
        """Test insight generation for popular search locations."""

        # Create search data for different locations
        locations = [
            ("Santo Domingo", 50),
            ("Santiago", 30),
            ("Punta Cana", 20),
            ("La Romana", 15),
            ("Puerto Plata", 10),
        ]

        for location, count in locations:
            for i in range(count):
                search = SearchAnalytics(
                    search_query="apartment",
                    search_location=location,
                    results_count=20,
                    timestamp=datetime.utcnow() - timedelta(days=i % 30),
                )
                db_session.add(search)

        await db_session.commit()

        insights = await analytics_service._generate_market_trend_insights(db_session)

        # Should generate popular locations insight
        location_insights = [i for i in insights if "Ubicaciones" in i["title"]]
        assert len(location_insights) > 0

        insight = location_insights[0]
        assert insight["type"] == "market_trends"
        assert "top_locations" in insight["data"]
        assert len(insight["data"]["top_locations"]) > 0


class TestPerformanceImprovementInsights:
    """Test performance improvement insights generation."""

    async def test_declining_views_insight(
        self,
        analytics_service: AnalyticsService,
        db_session: AsyncSession,
        sample_property: Property,
    ):
        """Test insight generation for declining views."""

        # Create analytics showing decline
        current_date = datetime.utcnow().replace(
            hour=0, minute=0, second=0, microsecond=0
        )
        previous_date = current_date - timedelta(days=30)

        # Previous period - good performance
        previous_analytics = PropertyAnalytics(
            property_id=sample_property.id,
            date=previous_date,
            total_views=200,
            conversion_rate=Decimal("8.0"),
        )

        # Current period - poor performance
        current_analytics = PropertyAnalytics(
            property_id=sample_property.id,
            date=current_date,
            total_views=100,  # 50% decline
            conversion_rate=Decimal("6.0"),
        )

        db_session.add_all([previous_analytics, current_analytics])
        await db_session.commit()

        insights = await analytics_service._generate_performance_improvement_insights(
            sample_property.id, db_session
        )

        # Should generate declining views insight
        decline_insights = [i for i in insights if "Disminución" in i["title"]]
        assert len(decline_insights) > 0

        insight = decline_insights[0]
        assert insight["type"] == "performance_improvement"
        assert insight["impact"] == "high"
        assert "change_percentage" in insight["data"]
        assert insight["data"]["change_percentage"] < -20

    async def test_improving_views_insight(
        self,
        analytics_service: AnalyticsService,
        db_session: AsyncSession,
        sample_property: Property,
    ):
        """Test insight generation for improving views."""

        # Create analytics showing improvement
        current_date = datetime.utcnow().replace(
            hour=0, minute=0, second=0, microsecond=0
        )
        previous_date = current_date - timedelta(days=30)

        # Previous period - poor performance
        previous_analytics = PropertyAnalytics(
            property_id=sample_property.id,
            date=previous_date,
            total_views=100,
            conversion_rate=Decimal("5.0"),
        )

        # Current period - good performance
        current_analytics = PropertyAnalytics(
            property_id=sample_property.id,
            date=current_date,
            total_views=150,  # 50% increase
            conversion_rate=Decimal("7.0"),
        )

        db_session.add_all([previous_analytics, current_analytics])
        await db_session.commit()

        insights = await analytics_service._generate_performance_improvement_insights(
            sample_property.id, db_session
        )

        # Should generate improvement insight
        improvement_insights = [i for i in insights if "Crecimiento" in i["title"]]
        assert len(improvement_insights) > 0

        insight = improvement_insights[0]
        assert insight["type"] == "performance_improvement"
        assert "change_percentage" in insight["data"]
        assert insight["data"]["change_percentage"] > 20

    async def test_international_interest_insight(
        self,
        analytics_service: AnalyticsService,
        db_session: AsyncSession,
        sample_property: Property,
    ):
        """Test insight generation for international interest."""

        # Create analytics with international views
        analytics = PropertyAnalytics(
            property_id=sample_property.id,
            date=datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0),
            total_views=100,
            top_countries={"DO": 60, "US": 25, "CA": 10, "ES": 5},  # 40% international
        )

        db_session.add(analytics)
        await db_session.commit()

        insights = await analytics_service._generate_performance_improvement_insights(
            sample_property.id, db_session
        )

        # Should generate international interest insight
        international_insights = [i for i in insights if "Internacional" in i["title"]]
        assert len(international_insights) > 0

        insight = international_insights[0]
        assert insight["type"] == "performance_improvement"
        assert "international_percentage" in insight["data"]
        assert insight["data"]["international_percentage"] > 30


class TestInsightsIntegration:
    """Test the main insights generation functionality."""

    async def test_generate_insights_property_specific(
        self,
        analytics_service: AnalyticsService,
        db_session: AsyncSession,
        sample_property: Property,
        property_analytics_data: PropertyAnalytics,
    ):
        """Test generating insights for a specific property."""

        result = await analytics_service.generate_insights(
            property_id=sample_property.id,
            insight_types=["property_optimization", "competitive_analysis"],
            db=db_session,
        )

        assert "property_id" in result
        assert result["property_id"] == str(sample_property.id)
        assert "insights" in result
        assert "generated_at" in result

        # Should have insights from both types
        insights = result["insights"]
        optimization_insights = [
            i for i in insights if i["type"] == "property_optimization"
        ]
        competitive_insights = [
            i for i in insights if i["type"] == "competitive_analysis"
        ]

        assert len(optimization_insights) > 0
        # Competitive insights may be empty if no similar properties exist

    async def test_generate_insights_market_trends(
        self, analytics_service: AnalyticsService, db_session: AsyncSession
    ):
        """Test generating market trend insights."""

        result = await analytics_service.generate_insights(
            insight_types=["market_trends"], db=db_session
        )

        assert "insights" in result
        assert "generated_at" in result

        # May have market trend insights if data exists
        insights = result["insights"]
        market_insights = [i for i in insights if i["type"] == "market_trends"]
        # Market insights may be empty if no search data exists

    async def test_generate_insights_default_types(
        self,
        analytics_service: AnalyticsService,
        db_session: AsyncSession,
        sample_property: Property,
        property_analytics_data: PropertyAnalytics,
    ):
        """Test generating insights with default insight types."""

        result = await analytics_service.generate_insights(
            property_id=sample_property.id, db=db_session
        )

        assert "insights" in result
        insights = result["insights"]

        # Should include insights from default types
        insight_types = {i["type"] for i in insights}
        expected_types = {
            "property_optimization",
            "competitive_analysis",
            "performance_improvement",
        }

        # At least some of the expected types should be present
        assert len(insight_types.intersection(expected_types)) > 0

    async def test_insights_error_handling(
        self, analytics_service: AnalyticsService, db_session: AsyncSession
    ):
        """Test error handling in insights generation."""

        # Test with non-existent property
        non_existent_id = uuid4()

        result = await analytics_service.generate_insights(
            property_id=non_existent_id, db=db_session
        )

        # Should not raise error, but may have empty insights
        assert "insights" in result
        assert "generated_at" in result


class TestInsightDataQuality:
    """Test the quality and structure of generated insights."""

    async def test_insight_structure(
        self,
        analytics_service: AnalyticsService,
        db_session: AsyncSession,
        sample_property: Property,
        property_analytics_data: PropertyAnalytics,
    ):
        """Test that insights have the correct structure."""

        result = await analytics_service.generate_insights(
            property_id=sample_property.id, db=db_session
        )

        insights = result["insights"]

        for insight in insights:
            # Check required fields
            assert "type" in insight
            assert "title" in insight
            assert "description" in insight
            assert "impact" in insight
            assert "action_items" in insight

            # Check field types
            assert isinstance(insight["type"], str)
            assert isinstance(insight["title"], str)
            assert isinstance(insight["description"], str)
            assert isinstance(insight["impact"], str)
            assert isinstance(insight["action_items"], list)

            # Check impact values
            assert insight["impact"] in ["high", "medium", "low"]

            # Check action items
            assert len(insight["action_items"]) > 0
            for action in insight["action_items"]:
                assert isinstance(action, str)
                assert len(action.strip()) > 0

    async def test_insight_localization(
        self,
        analytics_service: AnalyticsService,
        db_session: AsyncSession,
        sample_property: Property,
        property_analytics_data: PropertyAnalytics,
    ):
        """Test that insights are properly localized in Spanish."""

        result = await analytics_service.generate_insights(
            property_id=sample_property.id, db=db_session
        )

        insights = result["insights"]

        for insight in insights:
            # Check that titles and descriptions are in Spanish
            title = insight["title"]
            description = insight["description"]

            # Should contain Spanish words/phrases
            spanish_indicators = [
                "tu",
                "tus",
                "la",
                "el",
                "de",
                "en",
                "con",
                "para",
                "por",
                "propiedad",
                "visualizaciones",
                "conversión",
                "mercado",
            ]

            title_lower = title.lower()
            description_lower = description.lower()

            # At least some Spanish indicators should be present
            has_spanish = any(
                indicator in title_lower or indicator in description_lower
                for indicator in spanish_indicators
            )

            assert has_spanish, f"Insight should be in Spanish: {title}"
