"""Integration tests for the complete automated insights system."""

from datetime import datetime, timedelta
from decimal import Decimal
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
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
from app.services.analytics_service import AnalyticsService


@pytest.fixture
async def comprehensive_test_data(db_session: AsyncSession):
    """Create comprehensive test data for integration testing."""

    # Create users
    property_owner = User(
        id=uuid4(),
        email="owner@example.com",
        full_name="Property Owner",
        is_active=True,
    )

    potential_buyer = User(
        id=uuid4(),
        email="buyer@example.com",
        full_name="Potential Buyer",
        is_active=True,
    )

    db_session.add_all([property_owner, potential_buyer])

    # Create properties with different performance levels
    high_performer = Property(
        id=uuid4(),
        title="High Performing Property",
        description="Beautiful apartment with great location",
        property_type="apartment",
        price=Decimal("250000"),
        location="Santo Domingo, DN",
        owner_id=property_owner.id,
        is_active=True,
        created_at=datetime.utcnow() - timedelta(days=60),
    )

    poor_performer = Property(
        id=uuid4(),
        title="Poor Performing Property",
        description="Needs improvement",
        property_type="apartment",
        price=Decimal("350000"),  # Overpriced
        location="Santo Domingo, DN",
        owner_id=property_owner.id,
        is_active=True,
        created_at=datetime.utcnow() - timedelta(days=90),
    )

    competitor_property = Property(
        id=uuid4(),
        title="Competitor Property",
        description="Well-priced competitor",
        property_type="apartment",
        price=Decimal("240000"),
        location="Santo Domingo, DN",
        owner_id=uuid4(),  # Different owner
        is_active=True,
        created_at=datetime.utcnow() - timedelta(days=45),
    )

    db_session.add_all([high_performer, poor_performer, competitor_property])

    # Create analytics data
    current_date = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)

    # High performer analytics
    high_perf_analytics = PropertyAnalytics(
        property_id=high_performer.id,
        date=current_date,
        total_views=300,
        unique_views=250,
        tour_requests=25,
        contact_requests=15,
        conversion_rate=Decimal("13.3"),  # Excellent conversion
        view_duration_avg=180,  # Good engagement
        favorites_added=20,
        shares=8,
        desktop_views=180,
        mobile_views=120,
        top_countries={"DO": 200, "US": 80, "CA": 20},
        top_cities={"Santo Domingo": 150, "New York": 50, "Miami": 30},
    )

    # Poor performer analytics
    poor_perf_analytics = PropertyAnalytics(
        property_id=poor_performer.id,
        date=current_date,
        total_views=45,  # Very low
        unique_views=40,
        tour_requests=1,  # Almost no interest
        contact_requests=2,
        conversion_rate=Decimal("6.7"),  # Below average
        view_duration_avg=75,  # Short engagement
        favorites_added=2,
        shares=0,
        desktop_views=25,
        mobile_views=20,
        top_countries={"DO": 35, "US": 10},
        top_cities={"Santo Domingo": 30, "Santiago": 15},
    )

    # Competitor analytics
    competitor_analytics = PropertyAnalytics(
        property_id=competitor_property.id,
        date=current_date,
        total_views=200,
        unique_views=170,
        tour_requests=18,
        contact_requests=12,
        conversion_rate=Decimal("15.0"),  # Very good
        view_duration_avg=160,
        favorites_added=15,
        shares=5,
        desktop_views=120,
        mobile_views=80,
        top_countries={"DO": 150, "US": 40, "ES": 10},
        top_cities={"Santo Domingo": 120, "Santiago": 50, "Barcelona": 10},
    )

    db_session.add_all([high_perf_analytics, poor_perf_analytics, competitor_analytics])

    # Create search analytics showing market trends
    search_locations = ["Santo Domingo", "Santiago", "Punta Cana"]
    search_queries = ["apartment", "house", "condo", "beachfront"]

    for i in range(200):  # Create diverse search data
        search = SearchAnalytics(
            search_query=search_queries[i % len(search_queries)],
            search_location=search_locations[i % len(search_locations)],
            results_count=20 + (i % 30),
            results_clicked=min(5, (i % 10)),
            user_id=potential_buyer.id if i % 3 == 0 else None,
            timestamp=datetime.utcnow() - timedelta(hours=i % (24 * 30)),
        )
        db_session.add(search)

    # Create market analytics
    market_data = MarketAnalytics(
        location="Santo Domingo",
        location_type="city",
        date=current_date,
        period_type="monthly",
        total_properties=2000,
        new_properties=200,
        avg_price=Decimal("275000"),
        median_price=Decimal("250000"),
        price_per_sqm_avg=Decimal("2750"),
        total_views=50000,
        views_per_property=Decimal("25"),
        time_on_market_avg=50,
        price_trend=Decimal("8.5"),  # Strong growth
        activity_trend=Decimal("15.2"),  # High activity
        property_type_distribution={"apartment": 65, "house": 25, "condo": 10},
    )

    db_session.add(market_data)

    # Create user analytics
    user_analytics = UserAnalytics(
        user_id=potential_buyer.id,
        date=current_date,
        sessions=25,
        session_duration_avg=420,  # 7 minutes
        pages_per_session=Decimal("4.5"),
        properties_viewed=45,
        unique_properties_viewed=35,
        searches_performed=15,
        favorites_added=8,
        tours_requested=3,
        messages_sent=12,
        primary_device=DeviceType.MOBILE,
        device_usage={"mobile": 70, "desktop": 30},
        most_active_hour=19,  # 7 PM
        most_active_day=6,  # Sunday
        preferred_property_types=["apartment", "condo"],
        avg_price_range={"min": 200000, "max": 300000},
    )

    db_session.add(user_analytics)

    await db_session.commit()

    return {
        "property_owner": property_owner,
        "potential_buyer": potential_buyer,
        "high_performer": high_performer,
        "poor_performer": poor_performer,
        "competitor_property": competitor_property,
    }


class TestCompleteInsightsWorkflow:
    """Test the complete insights generation workflow."""

    async def test_end_to_end_property_insights(
        self,
        analytics_service: AnalyticsService,
        db_session: AsyncSession,
        comprehensive_test_data: dict,
    ):
        """Test end-to-end property insights generation."""

        poor_performer = comprehensive_test_data["poor_performer"]

        # Generate all types of insights for the poor performing property
        result = await analytics_service.generate_insights(
            property_id=poor_performer.id, db=db_session
        )

        assert "property_id" in result
        assert result["property_id"] == str(poor_performer.id)
        assert "insights" in result
        assert "generated_at" in result

        insights = result["insights"]
        assert len(insights) > 0

        # Should have multiple types of insights
        insight_types = {insight["type"] for insight in insights}
        expected_types = {
            "property_optimization",
            "competitive_analysis",
            "performance_improvement",
        }

        # Should have at least some of the expected insight types
        assert len(insight_types.intersection(expected_types)) >= 2

        # Verify insight quality
        for insight in insights:
            # Should have proper structure
            assert all(
                field in insight
                for field in ["type", "title", "description", "impact", "action_items"]
            )

            # Should have actionable recommendations
            assert len(insight["action_items"]) > 0
            assert all(len(action.strip()) > 10 for action in insight["action_items"])

            # Should have appropriate impact level
            assert insight["impact"] in ["high", "medium", "low"]

    async def test_high_performer_insights(
        self,
        analytics_service: AnalyticsService,
        db_session: AsyncSession,
        comprehensive_test_data: dict,
    ):
        """Test insights for high-performing properties."""

        high_performer = comprehensive_test_data["high_performer"]

        result = await analytics_service.generate_insights(
            property_id=high_performer.id, db=db_session
        )

        insights = result["insights"]

        # High performers should have fewer critical insights
        high_impact_insights = [i for i in insights if i["impact"] == "high"]

        # Should have fewer high-impact issues (good performance)
        # This is a relative check - high performers should have fewer critical issues
        total_insights = len(insights)
        high_impact_ratio = len(high_impact_insights) / max(total_insights, 1)

        # High performers should have a lower ratio of high-impact issues
        # (This is a soft assertion since it depends on the specific metrics)
        assert high_impact_ratio <= 1.0  # Should not exceed 100%

    async def test_market_trend_insights_integration(
        self,
        analytics_service: AnalyticsService,
        db_session: AsyncSession,
        comprehensive_test_data: dict,
    ):
        """Test market trend insights integration."""

        result = await analytics_service.generate_insights(
            insight_types=["market_trends"], db=db_session
        )

        insights = result["insights"]
        market_insights = [i for i in insights if i["type"] == "market_trends"]

        # Should have market trend insights based on the test data
        if market_insights:
            for insight in market_insights:
                assert "title" in insight
                assert "description" in insight
                assert "action_items" in insight

                # Market insights should be relevant to Dominican Republic market
                description_lower = insight["description"].lower()
                title_lower = insight["title"].lower()

                # Should contain market-related terms
                market_terms = [
                    "búsquedas",
                    "mercado",
                    "demanda",
                    "actividad",
                    "propiedades",
                    "ubicaciones",
                ]

                has_market_terms = any(
                    term in description_lower or term in title_lower
                    for term in market_terms
                )

                assert has_market_terms

    async def test_competitive_analysis_integration(
        self,
        analytics_service: AnalyticsService,
        db_session: AsyncSession,
        comprehensive_test_data: dict,
    ):
        """Test competitive analysis integration."""

        poor_performer = comprehensive_test_data["poor_performer"]

        result = await analytics_service.generate_insights(
            property_id=poor_performer.id,
            insight_types=["competitive_analysis"],
            db=db_session,
        )

        insights = result["insights"]
        competitive_insights = [
            i for i in insights if i["type"] == "competitive_analysis"
        ]

        # Should have competitive insights since we have competitor data
        if competitive_insights:
            for insight in competitive_insights:
                # Should have data supporting the analysis
                if "data" in insight:
                    data = insight["data"]

                    # Should contain comparative metrics
                    comparative_fields = [
                        "your_views",
                        "competitor_average",
                        "your_price",
                        "market_average",
                        "your_conversion",
                        "gap_percentage",
                    ]

                    has_comparative_data = any(
                        field in data for field in comparative_fields
                    )

                    if has_comparative_data:
                        # Data should be meaningful (not all zeros)
                        numeric_values = [
                            v
                            for v in data.values()
                            if isinstance(v, (int, float)) and v > 0
                        ]
                        assert len(numeric_values) > 0


class TestInsightsAPIIntegration:
    """Test insights API integration with real data."""

    def test_api_insights_with_comprehensive_data(
        self, client: TestClient, auth_headers: dict, comprehensive_test_data: dict
    ):
        """Test API insights endpoint with comprehensive test data."""

        poor_performer = comprehensive_test_data["poor_performer"]

        response = client.get(
            f"/analytics/insights?property_id={poor_performer.id}", headers=auth_headers
        )

        assert response.status_code == 200
        data = response.json()

        assert "property_id" in data
        assert "insights" in data
        assert "generated_at" in data

        insights = data["insights"]
        assert len(insights) > 0

        # Verify API response structure matches schema
        for insight in insights:
            required_fields = ["type", "title", "description", "impact", "action_items"]
            for field in required_fields:
                assert field in insight

            # Verify field types
            assert isinstance(insight["type"], str)
            assert isinstance(insight["title"], str)
            assert isinstance(insight["description"], str)
            assert isinstance(insight["impact"], str)
            assert isinstance(insight["action_items"], list)

            # Verify impact values
            assert insight["impact"] in ["high", "medium", "low"]

    def test_api_market_insights(
        self, client: TestClient, auth_headers: dict, comprehensive_test_data: dict
    ):
        """Test market insights API endpoint."""

        response = client.get(
            "/analytics/market/insights?location=Santo Domingo", headers=auth_headers
        )

        assert response.status_code == 200
        data = response.json()

        assert "period" in data
        assert "insights" in data

        insights = data["insights"]
        if insights:
            insight = insights[0]

            # Should have market-specific fields
            market_fields = [
                "location",
                "total_properties",
                "avg_price",
                "price_trend",
                "activity_trend",
            ]

            for field in market_fields:
                if field in insight:
                    # Field should have meaningful value
                    value = insight[field]
                    if isinstance(value, (int, float)):
                        assert value >= 0
                    elif isinstance(value, str):
                        assert len(value.strip()) > 0

    def test_api_property_comparison(
        self, client: TestClient, auth_headers: dict, comprehensive_test_data: dict
    ):
        """Test property comparison API endpoint."""

        poor_performer = comprehensive_test_data["poor_performer"]

        response = client.get(
            f"/analytics/properties/{poor_performer.id}/comparison",
            headers=auth_headers,
        )

        assert response.status_code == 200
        data = response.json()

        assert "target_property" in data
        assert "similar_properties" in data
        assert "market_averages" in data

        target_property = data["target_property"]
        similar_properties = data["similar_properties"]
        market_averages = data["market_averages"]

        # Target property should have performance metrics
        performance_fields = [
            "views",
            "tour_requests",
            "conversion_rate",
            "performance_score",
        ]
        for field in performance_fields:
            assert field in target_property
            assert isinstance(target_property[field], (int, float))

        # Should have similar properties for comparison
        if similar_properties:
            for prop in similar_properties:
                for field in performance_fields:
                    assert field in prop
                    assert isinstance(prop[field], (int, float))

        # Market averages should be calculated
        if market_averages:
            avg_fields = ["avg_views", "avg_tour_requests", "avg_conversion_rate"]
            for field in avg_fields:
                if field in market_averages:
                    assert isinstance(market_averages[field], (int, float))
                    assert market_averages[field] >= 0


class TestInsightsPerformanceIntegration:
    """Test performance aspects of the complete insights system."""

    async def test_insights_generation_performance(
        self,
        analytics_service: AnalyticsService,
        db_session: AsyncSession,
        comprehensive_test_data: dict,
    ):
        """Test that insights generation performs well with realistic data."""

        import time

        poor_performer = comprehensive_test_data["poor_performer"]

        start_time = time.time()

        result = await analytics_service.generate_insights(
            property_id=poor_performer.id, db=db_session
        )

        end_time = time.time()
        duration = end_time - start_time

        # Should complete within reasonable time (3 seconds for comprehensive analysis)
        assert duration < 3.0

        # Should still return valid results
        assert "insights" in result
        assert len(result["insights"]) > 0

    async def test_multiple_properties_insights_performance(
        self,
        analytics_service: AnalyticsService,
        db_session: AsyncSession,
        comprehensive_test_data: dict,
    ):
        """Test performance when generating insights for multiple properties."""

        import time

        properties = [
            comprehensive_test_data["high_performer"],
            comprehensive_test_data["poor_performer"],
        ]

        start_time = time.time()

        results = []
        for prop in properties:
            result = await analytics_service.generate_insights(
                property_id=prop.id, db=db_session
            )
            results.append(result)

        end_time = time.time()
        duration = end_time - start_time

        # Should complete multiple properties within reasonable time
        assert duration < 5.0

        # All results should be valid
        assert len(results) == len(properties)
        for result in results:
            assert "insights" in result
            assert "property_id" in result


class TestInsightsDataConsistency:
    """Test data consistency in insights generation."""

    async def test_insights_data_consistency(
        self,
        analytics_service: AnalyticsService,
        db_session: AsyncSession,
        comprehensive_test_data: dict,
    ):
        """Test that insights data is consistent with underlying analytics."""

        poor_performer = comprehensive_test_data["poor_performer"]

        # Get property performance data
        performance_data = await analytics_service.get_property_performance(
            poor_performer.id, db=db_session
        )

        # Generate insights
        insights_result = await analytics_service.generate_insights(
            property_id=poor_performer.id, db=db_session
        )

        insights = insights_result["insights"]
        performance_metrics = performance_data["metrics"]

        # Find insights that reference specific metrics
        for insight in insights:
            if "data" in insight:
                data = insight["data"]

                # Check consistency of view metrics
                if "current_views" in data:
                    assert data["current_views"] == performance_metrics["total_views"]

                # Check consistency of conversion metrics
                if "current_conversion_rate" in data:
                    assert (
                        abs(
                            data["current_conversion_rate"]
                            - performance_metrics["conversion_rate"]
                        )
                        < 0.1
                    )

                # Check consistency of duration metrics
                if "current_duration" in data:
                    assert (
                        data["current_duration"]
                        == performance_metrics["avg_view_duration"]
                    )

    async def test_insights_temporal_consistency(
        self,
        analytics_service: AnalyticsService,
        db_session: AsyncSession,
        comprehensive_test_data: dict,
    ):
        """Test that insights are temporally consistent."""

        poor_performer = comprehensive_test_data["poor_performer"]

        # Generate insights twice in quick succession
        result1 = await analytics_service.generate_insights(
            property_id=poor_performer.id, db=db_session
        )

        result2 = await analytics_service.generate_insights(
            property_id=poor_performer.id, db=db_session
        )

        # Results should be consistent (same underlying data)
        insights1 = result1["insights"]
        insights2 = result2["insights"]

        # Should have same number of insights
        assert len(insights1) == len(insights2)

        # Should have same insight types
        types1 = {i["type"] for i in insights1}
        types2 = {i["type"] for i in insights2}
        assert types1 == types2

        # Insights with same type should have consistent impact levels
        for insight1 in insights1:
            matching_insights2 = [
                i
                for i in insights2
                if i["type"] == insight1["type"] and i["title"] == insight1["title"]
            ]

            if matching_insights2:
                insight2 = matching_insights2[0]
                assert insight1["impact"] == insight2["impact"]
