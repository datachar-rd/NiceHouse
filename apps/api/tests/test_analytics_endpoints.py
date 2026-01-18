"""Tests for analytics API endpoints."""

from datetime import datetime, timedelta
from unittest.mock import AsyncMock, patch
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.main import app
from app.models.analytics import (
    AnalyticsEvent,
    DeviceType,
    EventType,
    PropertyAnalytics,
)
from app.models.property import Property
from app.models.user import User
from app.services.analytics_service import AnalyticsService


@pytest.fixture
def client():
    """Test client fixture."""
    return TestClient(app)


@pytest.fixture
async def test_user(db_session: AsyncSession):
    """Create a test user."""
    user = User(
        id=uuid4(),
        email="test@example.com",
        username="testuser",
        full_name="Test User",
        is_active=True,
        is_verified=True,
    )
    db_session.add(user)
    await db_session.commit()
    return user


@pytest.fixture
async def admin_user(db_session: AsyncSession):
    """Create an admin user."""
    user = User(
        id=uuid4(),
        email="admin@example.com",
        username="admin",
        full_name="Admin User",
        is_active=True,
        is_verified=True,
        is_admin=True,
    )
    db_session.add(user)
    await db_session.commit()
    return user


@pytest.fixture
async def test_property(db_session: AsyncSession, test_user: User):
    """Create a test property."""
    property_obj = Property(
        id=uuid4(),
        title="Test Property",
        description="A test property",
        price=100000,
        property_type="apartment",
        bedrooms=2,
        bathrooms=1,
        area_sqm=80,
        city="Santo Domingo",
        province="Distrito Nacional",
        owner_id=test_user.id,
    )
    db_session.add(property_obj)
    await db_session.commit()
    return property_obj


@pytest.fixture
async def property_analytics(db_session: AsyncSession, test_property: Property):
    """Create test property analytics data."""
    analytics = PropertyAnalytics(
        property_id=test_property.id,
        date=datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0),
        total_views=150,
        unique_views=120,
        tour_requests=12,
        contact_requests=8,
        favorites_added=25,
        shares=5,
        conversion_rate=8.0,
        view_duration_avg=180,
        top_countries={"DO": 100, "US": 30, "CA": 20},
        top_cities={"Santo Domingo": 80, "Santiago": 40, "New York": 30},
    )
    db_session.add(analytics)
    await db_session.commit()
    return analytics


class TestPropertyPerformanceEndpoints:
    """Test property performance analytics endpoints."""

    @patch("app.auth.dependencies.get_current_active_user")
    async def test_get_property_performance_success(
        self,
        mock_get_user,
        client: TestClient,
        test_user: User,
        test_property: Property,
        property_analytics: PropertyAnalytics,
    ):
        """Test successful property performance retrieval."""
        mock_get_user.return_value = test_user

        with patch.object(
            AnalyticsService, "get_property_performance"
        ) as mock_get_performance:
            mock_get_performance.return_value = {
                "property_id": str(test_property.id),
                "period": {
                    "start_date": "2024-01-01T00:00:00",
                    "end_date": "2024-01-31T23:59:59",
                },
                "metrics": {
                    "total_views": 150,
                    "unique_views": 120,
                    "tour_requests": 12,
                    "contact_requests": 8,
                    "favorites_added": 25,
                    "shares": 5,
                    "conversion_rate": 8.0,
                    "avg_view_duration": 180,
                },
                "daily_trends": [
                    {
                        "date": "2024-01-01",
                        "views": 10,
                        "unique_views": 8,
                        "tour_requests": 1,
                        "conversion_rate": 10.0,
                    }
                ],
                "geographic_data": {
                    "top_countries": {"DO": 100, "US": 30},
                    "top_cities": {"Santo Domingo": 80, "Santiago": 40},
                },
            }

            response = client.get(
                f"/api/v1/analytics/properties/{test_property.id}/performance"
            )

            assert response.status_code == 200
            data = response.json()
            assert data["property_id"] == str(test_property.id)
            assert data["metrics"]["total_views"] == 150
            assert data["metrics"]["conversion_rate"] == 8.0
            assert len(data["daily_trends"]) == 1
            assert "top_countries" in data["geographic_data"]

    @patch("app.auth.dependencies.get_current_active_user")
    async def test_get_property_performance_forbidden(
        self, mock_get_user, client: TestClient, test_property: Property
    ):
        """Test property performance access forbidden for non-owner."""
        # Create different user
        other_user = User(
            id=uuid4(), email="other@example.com", username="other", is_active=True
        )
        mock_get_user.return_value = other_user

        response = client.get(
            f"/api/v1/analytics/properties/{test_property.id}/performance"
        )

        assert response.status_code == 403
        assert "own properties" in response.json()["detail"]

    @patch("app.auth.dependencies.get_current_active_user")
    async def test_get_property_performance_not_found(
        self, mock_get_user, client: TestClient, test_user: User
    ):
        """Test property performance for non-existent property."""
        mock_get_user.return_value = test_user

        fake_property_id = uuid4()
        response = client.get(
            f"/api/v1/analytics/properties/{fake_property_id}/performance"
        )

        assert response.status_code == 404
        assert "Property not found" in response.json()["detail"]


class TestUserEngagementEndpoints:
    """Test user engagement analytics endpoints."""

    @patch("app.auth.dependencies.get_current_active_user")
    async def test_get_user_engagement_success(
        self, mock_get_user, client: TestClient, test_user: User
    ):
        """Test successful user engagement retrieval."""
        mock_get_user.return_value = test_user

        with patch.object(
            AnalyticsService, "get_user_behavior_insights"
        ) as mock_get_insights:
            mock_get_insights.return_value = {
                "user_id": str(test_user.id),
                "period_days": 30,
                "summary": {
                    "total_sessions": 25,
                    "avg_session_duration": 300,
                    "avg_pages_per_session": 4.5,
                    "total_properties_viewed": 150,
                    "unique_properties_viewed": 75,
                    "total_searches": 20,
                    "total_tours_requested": 5,
                    "total_messages_sent": 12,
                },
                "activity_timeline": [
                    {
                        "event_type": "property_view",
                        "event_name": "property_viewed",
                        "timestamp": "2024-01-15T10:30:00",
                        "property_id": str(uuid4()),
                        "page_url": "/properties/123",
                        "device_type": "mobile",
                    }
                ],
                "behavioral_patterns": {
                    "primary_device": "mobile",
                    "device_usage": {"mobile": 70, "desktop": 30},
                    "most_active_hour": 14,
                    "most_active_day": 1,
                    "preferred_property_types": ["apartment", "house"],
                    "avg_price_range": {"min": 80000, "max": 200000},
                },
            }

            response = client.get(f"/api/v1/analytics/users/{test_user.id}/engagement")

            assert response.status_code == 200
            data = response.json()
            assert data["user_id"] == str(test_user.id)
            assert data["summary"]["total_sessions"] == 25
            assert data["behavioral_patterns"]["primary_device"] == "mobile"
            assert len(data["activity_timeline"]) == 1

    @patch("app.auth.dependencies.get_current_active_user")
    async def test_get_user_engagement_forbidden(
        self, mock_get_user, client: TestClient, test_user: User
    ):
        """Test user engagement access forbidden for different user."""
        mock_get_user.return_value = test_user

        other_user_id = uuid4()
        response = client.get(f"/api/v1/analytics/users/{other_user_id}/engagement")

        assert response.status_code == 403
        assert "your own" in response.json()["detail"]


class TestMarketInsightsEndpoints:
    """Test market insights analytics endpoints."""

    @patch("app.auth.dependencies.get_current_active_user")
    async def test_get_market_insights_success(
        self, mock_get_user, client: TestClient, test_user: User
    ):
        """Test successful market insights retrieval."""
        mock_get_user.return_value = test_user

        with patch.object(AnalyticsService, "get_market_insights") as mock_get_insights:
            mock_get_insights.return_value = {
                "period": {
                    "start_date": "2024-01-01T00:00:00",
                    "end_date": "2024-01-31T23:59:59",
                },
                "insights": [
                    {
                        "location": "Santo Domingo",
                        "location_type": "city",
                        "total_properties": 1500,
                        "new_properties": 50,
                        "avg_price": 150000.0,
                        "median_price": 120000.0,
                        "price_per_sqm_avg": 1500.0,
                        "total_views": 25000,
                        "views_per_property": 16.7,
                        "time_on_market_avg": 45,
                        "price_trend": 2.5,
                        "activity_trend": 15.0,
                        "property_type_distribution": {
                            "apartment": 60,
                            "house": 30,
                            "condo": 10,
                        },
                    }
                ],
            }

            response = client.get("/api/v1/analytics/market/insights")

            assert response.status_code == 200
            data = response.json()
            assert len(data["insights"]) == 1
            assert data["insights"][0]["location"] == "Santo Domingo"
            assert data["insights"][0]["avg_price"] == 150000.0
            assert data["insights"][0]["price_trend"] == 2.5


class TestPropertyComparisonEndpoints:
    """Test property comparison analytics endpoints."""

    @patch("app.auth.dependencies.get_current_active_user")
    async def test_compare_property_performance_success(
        self,
        mock_get_user,
        client: TestClient,
        test_user: User,
        test_property: Property,
    ):
        """Test successful property comparison."""
        mock_get_user.return_value = test_user

        with patch.object(
            AnalyticsService, "compare_property_performance"
        ) as mock_compare:
            mock_compare.return_value = {
                "target_property": {
                    "property_id": str(test_property.id),
                    "title": "Test Property",
                    "price": 100000.0,
                    "views": 150,
                    "tour_requests": 12,
                    "conversion_rate": 8.0,
                    "days_on_market": 30,
                    "performance_score": 75.5,
                },
                "similar_properties": [
                    {
                        "property_id": str(uuid4()),
                        "title": "Similar Property 1",
                        "price": 95000.0,
                        "views": 120,
                        "tour_requests": 8,
                        "conversion_rate": 6.7,
                        "days_on_market": 25,
                        "performance_score": 68.2,
                    }
                ],
                "market_averages": {
                    "avg_views": 135.0,
                    "avg_tour_requests": 10.0,
                    "avg_conversion_rate": 7.4,
                    "avg_performance_score": 71.9,
                },
            }

            response = client.get(
                f"/api/v1/analytics/properties/{test_property.id}/comparison"
            )

            assert response.status_code == 200
            data = response.json()
            assert data["target_property"]["property_id"] == str(test_property.id)
            assert data["target_property"]["performance_score"] == 75.5
            assert len(data["similar_properties"]) == 1
            assert "avg_views" in data["market_averages"]


class TestSearchAnalyticsEndpoints:
    """Test search analytics endpoints."""

    @patch("app.auth.dependencies.require_admin")
    async def test_get_search_analytics_success(
        self, mock_require_admin, client: TestClient, admin_user: User
    ):
        """Test successful search analytics retrieval."""
        mock_require_admin.return_value = admin_user

        with patch.object(
            AnalyticsService, "get_search_analytics"
        ) as mock_get_analytics:
            mock_get_analytics.return_value = {
                "period": {
                    "start_date": "2024-01-01T00:00:00",
                    "end_date": "2024-01-31T23:59:59",
                },
                "metrics": {
                    "total_searches": 5000,
                    "unique_users": 1200,
                    "avg_results_count": 25.5,
                    "avg_search_duration": 1500.0,
                    "click_through_rate": 15.5,
                    "top_queries": [
                        {
                            "query": "apartamento santo domingo",
                            "count": 150,
                            "avg_results": 30.0,
                            "total_clicks": 45,
                        }
                    ],
                    "top_locations": [{"location": "Santo Domingo", "count": 800}],
                    "popular_filters": {
                        "price_range": 300,
                        "property_type": 250,
                        "bedrooms": 200,
                        "bathrooms": 150,
                    },
                },
            }

            response = client.get("/api/v1/analytics/search/analytics")

            assert response.status_code == 200
            data = response.json()
            assert data["metrics"]["total_searches"] == 5000
            assert data["metrics"]["click_through_rate"] == 15.5
            assert len(data["metrics"]["top_queries"]) == 1
            assert len(data["metrics"]["top_locations"]) == 1


class TestConversionFunnelEndpoints:
    """Test conversion funnel analytics endpoints."""

    @patch("app.auth.dependencies.require_admin")
    async def test_get_conversion_funnel_success(
        self, mock_require_admin, client: TestClient, admin_user: User
    ):
        """Test successful conversion funnel retrieval."""
        mock_require_admin.return_value = admin_user

        with patch.object(AnalyticsService, "get_conversion_funnel") as mock_get_funnel:
            mock_get_funnel.return_value = {
                "funnel_name": "property_to_tour",
                "period": {
                    "start_date": "2024-01-01T00:00:00",
                    "end_date": "2024-01-31T23:59:59",
                },
                "total_entries": 1000,
                "total_conversions": 50,
                "overall_conversion_rate": 5.0,
                "steps": [
                    {
                        "step_name": "property_view",
                        "count": 1000,
                        "conversion_rate": None,
                        "drop_off_rate": None,
                    },
                    {
                        "step_name": "contact",
                        "count": 200,
                        "conversion_rate": 20.0,
                        "drop_off_rate": 80.0,
                    },
                    {
                        "step_name": "tour_request",
                        "count": 50,
                        "conversion_rate": 25.0,
                        "drop_off_rate": 75.0,
                    },
                ],
            }

            response = client.get("/api/v1/analytics/conversion/funnel")

            assert response.status_code == 200
            data = response.json()
            assert data["funnel_name"] == "property_to_tour"
            assert data["overall_conversion_rate"] == 5.0
            assert len(data["steps"]) == 3
            assert data["steps"][1]["conversion_rate"] == 20.0


class TestAnalyticsInsightsEndpoints:
    """Test analytics insights endpoints."""

    @patch("app.auth.dependencies.get_current_active_user")
    async def test_get_analytics_insights_success(
        self,
        mock_get_user,
        client: TestClient,
        test_user: User,
        test_property: Property,
    ):
        """Test successful analytics insights retrieval."""
        mock_get_user.return_value = test_user

        with patch.object(AnalyticsService, "generate_insights") as mock_generate:
            mock_generate.return_value = {
                "property_id": str(test_property.id),
                "user_id": None,
                "insights": [
                    {
                        "type": "performance",
                        "title": "Low Conversion Rate",
                        "description": "Your property has a 2.5% conversion rate, which is below the typical 3-5% range.",
                        "impact": "high",
                        "action_items": [
                            "Review and improve property photos",
                            "Update property description with more details",
                            "Consider adjusting the price",
                        ],
                        "data": {"current_rate": 2.5, "benchmark": 3.5},
                    }
                ],
                "generated_at": "2024-01-15T10:30:00",
            }

            response = client.get(
                f"/api/v1/analytics/insights?property_id={test_property.id}"
            )

            assert response.status_code == 200
            data = response.json()
            assert data["property_id"] == str(test_property.id)
            assert len(data["insights"]) == 1
            assert data["insights"][0]["type"] == "performance"
            assert data["insights"][0]["impact"] == "high"


class TestAnalyticsExportEndpoints:
    """Test analytics export endpoints."""

    @patch("app.auth.dependencies.get_current_active_user")
    async def test_create_export_job_success(
        self, mock_get_user, client: TestClient, test_user: User
    ):
        """Test successful export job creation."""
        mock_get_user.return_value = test_user

        with patch.object(AnalyticsService, "create_export_job") as mock_create_export:
            mock_create_export.return_value = {
                "export_id": "test-export-123",
                "status": "pending",
                "download_url": None,
                "created_at": "2024-01-15T10:30:00",
                "expires_at": None,
            }

            export_request = {
                "export_type": "property_performance",
                "start_date": "2024-01-01T00:00:00",
                "end_date": "2024-01-31T23:59:59",
                "format": "csv",
            }

            response = client.post("/api/v1/analytics/export", json=export_request)

            assert response.status_code == 200
            data = response.json()
            assert data["export_id"] == "test-export-123"
            assert data["status"] == "pending"

    @patch("app.auth.dependencies.get_current_active_user")
    async def test_get_export_status_success(
        self, mock_get_user, client: TestClient, test_user: User
    ):
        """Test successful export status retrieval."""
        mock_get_user.return_value = test_user

        with patch.object(AnalyticsService, "get_export_status") as mock_get_status:
            mock_get_status.return_value = {
                "export_id": "test-export-123",
                "status": "completed",
                "download_url": "/api/v1/analytics/export/test-export-123/download",
                "created_at": "2024-01-15T10:30:00",
                "expires_at": "2024-01-16T10:30:00",
            }

            response = client.get("/api/v1/analytics/export/test-export-123/status")

            assert response.status_code == 200
            data = response.json()
            assert data["export_id"] == "test-export-123"
            assert data["status"] == "completed"
            assert data["download_url"] is not None


class TestDashboardSummaryEndpoints:
    """Test dashboard summary endpoints."""

    @patch("app.auth.dependencies.get_current_active_user")
    async def test_get_dashboard_summary_property_owner(
        self, mock_get_user, client: TestClient, test_user: User
    ):
        """Test dashboard summary for property owner."""
        mock_get_user.return_value = test_user

        with patch.object(
            AnalyticsService, "get_dashboard_summary"
        ) as mock_get_summary:
            mock_get_summary.return_value = {
                "user_type": "property_owner",
                "summary": {
                    "total_properties": 3,
                    "total_views_30d": 450,
                    "tour_requests_30d": 25,
                    "avg_views_per_property": 150.0,
                },
                "quick_stats": {
                    "best_performing_property": None,
                    "recent_inquiries": 5,
                    "conversion_rate": 5.6,
                },
            }

            response = client.get("/api/v1/analytics/dashboard/summary")

            assert response.status_code == 200
            data = response.json()
            assert data["user_type"] == "property_owner"
            assert data["summary"]["total_properties"] == 3
            assert data["quick_stats"]["conversion_rate"] == 5.6

    @patch("app.auth.dependencies.get_current_active_user")
    async def test_get_dashboard_summary_admin(
        self, mock_get_user, client: TestClient, admin_user: User
    ):
        """Test dashboard summary for admin user."""
        mock_get_user.return_value = admin_user

        with patch.object(
            AnalyticsService, "get_dashboard_summary"
        ) as mock_get_summary:
            mock_get_summary.return_value = {
                "user_type": "admin",
                "summary": {
                    "total_properties": 1500,
                    "total_users": 500,
                    "recent_activity": 2500,
                    "platform_health": "good",
                },
                "quick_stats": {
                    "properties_this_week": 25,
                    "new_users_this_week": 15,
                    "total_views_this_week": 2500,
                },
            }

            response = client.get("/api/v1/analytics/dashboard/summary")

            assert response.status_code == 200
            data = response.json()
            assert data["user_type"] == "admin"
            assert data["summary"]["total_properties"] == 1500
            assert data["summary"]["platform_health"] == "good"


class TestAnalyticsValidation:
    """Test analytics endpoint validation."""

    @patch("app.auth.dependencies.get_current_active_user")
    async def test_invalid_export_type(
        self, mock_get_user, client: TestClient, test_user: User
    ):
        """Test validation of invalid export type."""
        mock_get_user.return_value = test_user

        export_request = {
            "export_type": "invalid_type",
            "start_date": "2024-01-01T00:00:00",
            "end_date": "2024-01-31T23:59:59",
            "format": "csv",
        }

        response = client.post("/api/v1/analytics/export", json=export_request)

        assert response.status_code == 422
        assert "export_type must be one of" in response.json()["errors"][0]["message"]

    @patch("app.auth.dependencies.get_current_active_user")
    async def test_invalid_date_range(
        self, mock_get_user, client: TestClient, test_user: User
    ):
        """Test validation of invalid date range."""
        mock_get_user.return_value = test_user

        export_request = {
            "export_type": "property_performance",
            "start_date": "2024-01-31T00:00:00",
            "end_date": "2024-01-01T23:59:59",  # End before start
            "format": "csv",
        }

        response = client.post("/api/v1/analytics/export", json=export_request)

        assert response.status_code == 422
        assert (
            "end_date must be after start_date"
            in response.json()["errors"][0]["message"]
        )


class TestAnalyticsErrorHandling:
    """Test analytics error handling."""

    @patch("app.auth.dependencies.get_current_active_user")
    async def test_analytics_service_error(
        self,
        mock_get_user,
        client: TestClient,
        test_user: User,
        test_property: Property,
    ):
        """Test handling of analytics service errors."""
        mock_get_user.return_value = test_user

        with patch.object(
            AnalyticsService, "get_property_performance"
        ) as mock_get_performance:
            from ..app.services.analytics_service import AnalyticsError

            mock_get_performance.side_effect = AnalyticsError(
                "Database connection failed"
            )

            response = client.get(
                f"/api/v1/analytics/properties/{test_property.id}/performance"
            )

            assert response.status_code == 400
            assert "Database connection failed" in response.json()["detail"]

    @patch("app.auth.dependencies.get_current_active_user")
    async def test_unexpected_error(
        self,
        mock_get_user,
        client: TestClient,
        test_user: User,
        test_property: Property,
    ):
        """Test handling of unexpected errors."""
        mock_get_user.return_value = test_user

        with patch.object(
            AnalyticsService, "get_property_performance"
        ) as mock_get_performance:
            mock_get_performance.side_effect = Exception("Unexpected error")

            response = client.get(
                f"/api/v1/analytics/properties/{test_property.id}/performance"
            )

            assert response.status_code == 500
            assert (
                "Failed to get property performance data" in response.json()["detail"]
            )
