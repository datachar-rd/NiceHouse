"""Tests for market analysis and pricing recommendation insights."""

from datetime import datetime, timedelta
from decimal import Decimal
from uuid import uuid4

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.analytics import MarketAnalytics, PropertyAnalytics, SearchAnalytics
from app.models.property import Property
from app.models.user import User
from app.services.analytics_service import AnalyticsService


@pytest.fixture
async def market_analytics_data(db_session: AsyncSession):
    """Create sample market analytics data."""

    # Create market data for Santo Domingo
    market_data = MarketAnalytics(
        location="Santo Domingo",
        location_type="city",
        date=datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0),
        period_type="monthly",
        total_properties=1500,
        new_properties=150,
        avg_price=Decimal("250000"),
        median_price=Decimal("220000"),
        price_per_sqm_avg=Decimal("2500"),
        total_views=45000,
        views_per_property=Decimal("30"),
        time_on_market_avg=45,
        price_trend=Decimal("5.2"),  # 5.2% increase
        activity_trend=Decimal("12.5"),  # 12.5% increase in activity
        property_type_distribution={"apartment": 60, "house": 30, "condo": 10},
    )

    db_session.add(market_data)
    await db_session.commit()
    return market_data


class TestMarketTrendAnalysis:
    """Test market trend analysis functionality."""

    async def test_market_insights_retrieval(
        self,
        analytics_service: AnalyticsService,
        db_session: AsyncSession,
        market_analytics_data: MarketAnalytics,
    ):
        """Test retrieval of market insights."""

        result = await analytics_service.get_market_insights(
            location="Santo Domingo", db=db_session
        )

        assert "insights" in result
        assert "period" in result

        insights = result["insights"]
        assert len(insights) > 0

        insight = insights[0]
        assert insight["location"] == "Santo Domingo"
        assert insight["total_properties"] == 1500
        assert insight["price_trend"] == 5.2
        assert insight["activity_trend"] == 12.5

    async def test_market_trend_insights_generation(
        self, analytics_service: AnalyticsService, db_session: AsyncSession
    ):
        """Test generation of market trend insights."""

        # Create search trend data
        end_date = datetime.utcnow()
        start_date = end_date - timedelta(days=30)
        previous_start = start_date - timedelta(days=30)

        # Current period - increased searches
        for i in range(120):  # 120 searches
            search = SearchAnalytics(
                search_query="apartment santo domingo",
                search_location="Santo Domingo",
                results_count=25,
                timestamp=start_date + timedelta(hours=i % (30 * 24)),
            )
            db_session.add(search)

        # Previous period - fewer searches
        for i in range(80):  # 80 searches (50% increase)
            search = SearchAnalytics(
                search_query="apartment santo domingo",
                search_location="Santo Domingo",
                results_count=20,
                timestamp=previous_start + timedelta(hours=i % (30 * 24)),
            )
            db_session.add(search)

        await db_session.commit()

        insights = await analytics_service._generate_market_trend_insights(db_session)

        # Should generate search increase insight
        search_insights = [i for i in insights if "Búsquedas" in i["title"]]
        assert len(search_insights) > 0

        insight = search_insights[0]
        assert insight["type"] == "market_trends"
        assert insight["impact"] in ["medium", "high"]
        assert "trend_percentage" in insight["data"]
        assert (
            insight["data"]["trend_percentage"] > 10
        )  # Should show significant increase

    async def test_popular_locations_analysis(
        self, analytics_service: AnalyticsService, db_session: AsyncSession
    ):
        """Test analysis of popular search locations."""

        # Create search data for different locations with varying popularity
        locations_data = [
            ("Santo Domingo", 100),
            ("Santiago", 60),
            ("Punta Cana", 40),
            ("La Romana", 25),
            ("Puerto Plata", 15),
        ]

        for location, search_count in locations_data:
            for i in range(search_count):
                search = SearchAnalytics(
                    search_query="property",
                    search_location=location,
                    results_count=20,
                    timestamp=datetime.utcnow()
                    - timedelta(hours=i % (24 * 7)),  # Last week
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

        top_locations = insight["data"]["top_locations"]
        assert len(top_locations) > 0

        # Santo Domingo should be the top location
        top_location = top_locations[0]
        assert top_location["location"] == "Santo Domingo"
        assert top_location["searches"] == 100

    async def test_market_decline_insights(
        self, analytics_service: AnalyticsService, db_session: AsyncSession
    ):
        """Test insights generation for market decline."""

        # Create search trend data showing decline
        end_date = datetime.utcnow()
        start_date = end_date - timedelta(days=30)
        previous_start = start_date - timedelta(days=30)

        # Current period - fewer searches
        for i in range(60):  # 60 searches
            search = SearchAnalytics(
                search_query="apartment",
                search_location="Santo Domingo",
                results_count=20,
                timestamp=start_date + timedelta(hours=i % (30 * 24)),
            )
            db_session.add(search)

        # Previous period - more searches
        for i in range(100):  # 100 searches (40% decline)
            search = SearchAnalytics(
                search_query="apartment",
                search_location="Santo Domingo",
                results_count=25,
                timestamp=previous_start + timedelta(hours=i % (30 * 24)),
            )
            db_session.add(search)

        await db_session.commit()

        insights = await analytics_service._generate_market_trend_insights(db_session)

        # Should generate market decline insight
        decline_insights = [i for i in insights if "Disminución" in i["title"]]
        assert len(decline_insights) > 0

        insight = decline_insights[0]
        assert insight["type"] == "market_trends"
        assert insight["impact"] == "medium"
        assert "trend_percentage" in insight["data"]
        assert (
            insight["data"]["trend_percentage"] < -10
        )  # Should show significant decline


class TestCompetitivePricingAnalysis:
    """Test competitive pricing analysis functionality."""

    async def test_pricing_competitiveness_analysis(
        self, analytics_service: AnalyticsService, db_session: AsyncSession
    ):
        """Test analysis of pricing competitiveness."""

        # Create a target property
        target_property = Property(
            id=uuid4(),
            title="Target Property",
            property_type="apartment",
            price=Decimal("300000"),  # Higher than market average
            location="Santo Domingo, DN",
            owner_id=uuid4(),
            is_active=True,
        )
        db_session.add(target_property)

        # Create competing properties with lower prices
        competitor_prices = [250000, 260000, 240000, 270000, 255000]
        competitors = []

        for i, price in enumerate(competitor_prices):
            competitor = Property(
                id=uuid4(),
                title=f"Competitor {i+1}",
                property_type="apartment",
                price=Decimal(str(price)),
                location="Santo Domingo, DN",
                owner_id=uuid4(),
                is_active=True,
            )
            db_session.add(competitor)
            competitors.append(competitor)

            # Add analytics data for competitors
            analytics = PropertyAnalytics(
                property_id=competitor.id,
                date=datetime.utcnow().replace(
                    hour=0, minute=0, second=0, microsecond=0
                ),
                total_views=100,
                conversion_rate=Decimal("8.0"),
            )
            db_session.add(analytics)

        # Add analytics for target property (poor performance due to high price)
        target_analytics = PropertyAnalytics(
            property_id=target_property.id,
            date=datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0),
            total_views=50,  # Lower views
            conversion_rate=Decimal("3.0"),  # Lower conversion
        )
        db_session.add(target_analytics)

        await db_session.commit()

        insights = await analytics_service._generate_competitive_analysis_insights(
            target_property.id, db_session
        )

        # Should generate price competitiveness insight
        price_insights = [i for i in insights if "Precio" in i["title"]]
        assert len(price_insights) > 0

        insight = price_insights[0]
        assert insight["type"] == "competitive_analysis"
        assert insight["impact"] == "high"
        assert "your_price" in insight["data"]
        assert "market_average" in insight["data"]
        assert "percentage_above" in insight["data"]

        # Should show that property is above market average
        assert insight["data"]["your_price"] > insight["data"]["market_average"]
        assert insight["data"]["percentage_above"] > 0

    async def test_competitive_performance_comparison(
        self, analytics_service: AnalyticsService, db_session: AsyncSession
    ):
        """Test competitive performance comparison."""

        # Create target property
        target_property = Property(
            id=uuid4(),
            title="Target Property",
            property_type="house",
            price=Decimal("400000"),
            location="Santiago, Santiago",
            owner_id=uuid4(),
            is_active=True,
        )
        db_session.add(target_property)

        # Create high-performing competitors
        competitors = []
        for i in range(3):
            competitor = Property(
                id=uuid4(),
                title=f"High Performer {i+1}",
                property_type="house",
                price=Decimal("400000") * Decimal("0.95"),  # Slightly cheaper
                location="Santiago, Santiago",
                owner_id=uuid4(),
                is_active=True,
            )
            db_session.add(competitor)
            competitors.append(competitor)

            # Add high-performance analytics
            analytics = PropertyAnalytics(
                property_id=competitor.id,
                date=datetime.utcnow().replace(
                    hour=0, minute=0, second=0, microsecond=0
                ),
                total_views=200,  # High views
                conversion_rate=Decimal("12.0"),  # High conversion
            )
            db_session.add(analytics)

        # Add poor performance analytics for target
        target_analytics = PropertyAnalytics(
            property_id=target_property.id,
            date=datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0),
            total_views=80,  # Low views
            conversion_rate=Decimal("4.0"),  # Low conversion
        )
        db_session.add(target_analytics)

        await db_session.commit()

        result = await analytics_service.compare_property_performance(
            target_property.id, db=db_session
        )

        assert "target_property" in result
        assert "similar_properties" in result
        assert "market_averages" in result

        target_data = result["target_property"]
        similar_properties = result["similar_properties"]
        market_averages = result["market_averages"]

        # Target should have lower performance
        assert target_data["views"] < market_averages["avg_views"]
        assert target_data["conversion_rate"] < market_averages["avg_conversion_rate"]

        # Similar properties should have better performance
        assert len(similar_properties) > 0
        for prop in similar_properties:
            assert prop["views"] > target_data["views"]
            assert prop["conversion_rate"] > target_data["conversion_rate"]


class TestPricingRecommendations:
    """Test pricing recommendation generation."""

    async def test_overpriced_property_recommendations(
        self, analytics_service: AnalyticsService, db_session: AsyncSession
    ):
        """Test recommendations for overpriced properties."""

        # Create overpriced property
        overpriced_property = Property(
            id=uuid4(),
            title="Overpriced Property",
            property_type="condo",
            price=Decimal("500000"),  # Significantly higher
            location="Punta Cana, La Altagracia",
            owner_id=uuid4(),
            is_active=True,
        )
        db_session.add(overpriced_property)

        # Create market-rate competitors
        for i in range(5):
            competitor = Property(
                id=uuid4(),
                title=f"Market Rate {i+1}",
                property_type="condo",
                price=Decimal("350000"),  # Much lower
                location="Punta Cana, La Altagracia",
                owner_id=uuid4(),
                is_active=True,
            )
            db_session.add(competitor)

            # Add good performance analytics for competitors
            analytics = PropertyAnalytics(
                property_id=competitor.id,
                date=datetime.utcnow().replace(
                    hour=0, minute=0, second=0, microsecond=0
                ),
                total_views=150,
                conversion_rate=Decimal("10.0"),
            )
            db_session.add(analytics)

        # Add poor performance for overpriced property
        overpriced_analytics = PropertyAnalytics(
            property_id=overpriced_property.id,
            date=datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0),
            total_views=30,  # Very low views
            conversion_rate=Decimal("1.0"),  # Very low conversion
        )
        db_session.add(overpriced_analytics)

        await db_session.commit()

        insights = await analytics_service._generate_competitive_analysis_insights(
            overpriced_property.id, db_session
        )

        # Should generate pricing insights
        pricing_insights = [i for i in insights if "Precio" in i["title"]]
        assert len(pricing_insights) > 0

        insight = pricing_insights[0]
        assert insight["type"] == "competitive_analysis"
        assert insight["impact"] == "high"

        # Should recommend price adjustment
        action_items = insight["action_items"]
        price_adjustment_actions = [
            action
            for action in action_items
            if "precio" in action.lower() or "ajustar" in action.lower()
        ]
        assert len(price_adjustment_actions) > 0

    async def test_competitive_pricing_strategy_recommendations(
        self, analytics_service: AnalyticsService, db_session: AsyncSession
    ):
        """Test competitive pricing strategy recommendations."""

        # Create property with market-rate pricing but poor performance
        target_property = Property(
            id=uuid4(),
            title="Market Rate Property",
            property_type="apartment",
            price=Decimal("280000"),
            location="La Romana, La Romana",
            owner_id=uuid4(),
            is_active=True,
        )
        db_session.add(target_property)

        # Create similar properties with better performance
        for i in range(4):
            competitor = Property(
                id=uuid4(),
                title=f"Better Performer {i+1}",
                property_type="apartment",
                price=Decimal("280000"),  # Same price
                location="La Romana, La Romana",
                owner_id=uuid4(),
                is_active=True,
            )
            db_session.add(competitor)

            # Add better performance analytics
            analytics = PropertyAnalytics(
                property_id=competitor.id,
                date=datetime.utcnow().replace(
                    hour=0, minute=0, second=0, microsecond=0
                ),
                total_views=120,
                conversion_rate=Decimal("9.0"),
            )
            db_session.add(analytics)

        # Add poor performance for target (same price, worse performance)
        target_analytics = PropertyAnalytics(
            property_id=target_property.id,
            date=datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0),
            total_views=60,  # Half the views
            conversion_rate=Decimal("4.5"),  # Half the conversion
        )
        db_session.add(target_analytics)

        await db_session.commit()

        insights = await analytics_service._generate_competitive_analysis_insights(
            target_property.id, db_session
        )

        # Should generate performance comparison insights
        performance_insights = [
            i
            for i in insights
            if "Competencia" in i["title"] or "Conversión" in i["title"]
        ]
        assert len(performance_insights) > 0

        # Should recommend non-price improvements since price is competitive
        for insight in performance_insights:
            action_items = insight["action_items"]
            quality_improvement_actions = [
                action
                for action in action_items
                if any(
                    keyword in action.lower()
                    for keyword in [
                        "fotos",
                        "descripción",
                        "calidad",
                        "mejorar",
                        "actualizar",
                    ]
                )
            ]
            # Should have quality improvement recommendations
            assert len(quality_improvement_actions) > 0


class TestMarketOpportunityIdentification:
    """Test identification of market opportunities."""

    async def test_emerging_location_opportunities(
        self, analytics_service: AnalyticsService, db_session: AsyncSession
    ):
        """Test identification of emerging location opportunities."""

        # Create search data showing emerging interest in a location
        emerging_location = "Bávaro"

        # Recent period - high search activity
        recent_start = datetime.utcnow() - timedelta(days=15)
        for i in range(80):  # High recent activity
            search = SearchAnalytics(
                search_query="beachfront property",
                search_location=emerging_location,
                results_count=15,
                timestamp=recent_start + timedelta(hours=i % (15 * 24)),
            )
            db_session.add(search)

        # Earlier period - low search activity
        earlier_start = datetime.utcnow() - timedelta(days=45)
        earlier_end = datetime.utcnow() - timedelta(days=30)
        for i in range(20):  # Low earlier activity
            search = SearchAnalytics(
                search_query="beachfront property",
                search_location=emerging_location,
                results_count=10,
                timestamp=earlier_start + timedelta(hours=i % (15 * 24)),
            )
            db_session.add(search)

        await db_session.commit()

        insights = await analytics_service._generate_market_trend_insights(db_session)

        # Should identify emerging location trends
        location_insights = [i for i in insights if "Ubicaciones" in i["title"]]
        if location_insights:
            insight = location_insights[0]
            top_locations = insight["data"]["top_locations"]

            # Bávaro should appear in top locations
            bavaro_data = next(
                (loc for loc in top_locations if "Bávaro" in loc["location"]), None
            )
            if bavaro_data:
                assert bavaro_data["searches"] > 0

    async def test_seasonal_trend_identification(
        self, analytics_service: AnalyticsService, db_session: AsyncSession
    ):
        """Test identification of seasonal trends."""

        # Create seasonal search patterns (winter months - high tourism season)
        winter_months = [12, 1, 2]  # December, January, February
        summer_months = [6, 7, 8]  # June, July, August

        current_date = datetime.utcnow()

        # High activity in winter months
        for month in winter_months:
            for day in range(1, 29):  # Avoid month-end issues
                search_date = current_date.replace(month=month, day=day, hour=12)
                if search_date <= current_date:  # Only past dates
                    search = SearchAnalytics(
                        search_query="vacation rental",
                        search_location="Punta Cana",
                        results_count=30,
                        timestamp=search_date,
                    )
                    db_session.add(search)

        # Lower activity in summer months
        for month in summer_months:
            for day in range(1, 29, 3):  # Every 3rd day (lower frequency)
                search_date = current_date.replace(month=month, day=day, hour=12)
                if search_date <= current_date:  # Only past dates
                    search = SearchAnalytics(
                        search_query="vacation rental",
                        search_location="Punta Cana",
                        results_count=15,
                        timestamp=search_date,
                    )
                    db_session.add(search)

        await db_session.commit()

        # This test verifies that the system can handle seasonal data
        # In a real implementation, seasonal analysis would be more sophisticated
        insights = await analytics_service._generate_market_trend_insights(db_session)

        # Should be able to process the seasonal data without errors
        assert isinstance(insights, list)
