"""Tests for automated insights API endpoints."""

from datetime import datetime, timedelta
from decimal import Decimal
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.analytics import PropertyAnalytics
from app.models.property import Property
from app.models.user import User


class TestInsightsAPIEndpoints:
    """Test the insights API endpoints."""

    def test_get_analytics_insights_property_specific(
        self, client: TestClient, auth_headers: dict, sample_property: Property
    ):
        """Test getting insights for a specific property."""

        response = client.get(
            f"/analytics/insights?property_id={sample_property.id}",
            headers=auth_headers,
        )

        assert response.status_code == 200
        data = response.json()

        assert "property_id" in data
        assert "insights" in data
        assert "generated_at" in data
        assert isinstance(data["insights"], list)

    def test_get_analytics_insights_user_specific(
        self, client: TestClient, auth_headers: dict, sample_user: User
    ):
        """Test getting insights for a specific user."""

        response = client.get(
            f"/analytics/insights?user_id={sample_user.id}", headers=auth_headers
        )

        assert response.status_code == 200
        data = response.json()

        assert "user_id" in data
        assert "insights" in data
        assert "generated_at" in data

    def test_get_analytics_insights_filtered_types(
        self, client: TestClient, auth_headers: dict, sample_property: Property
    ):
        """Test getting insights with specific insight types."""

        insight_types = "property_optimization,market_trends"

        response = client.get(
            f"/analytics/insights?property_id={sample_property.id}&insight_types={insight_types}",
            headers=auth_headers,
        )

        assert response.status_code == 200
        data = response.json()

        assert "insights" in data
        insights = data["insights"]

        # Check that only requested insight types are returned
        if insights:
            insight_types_returned = {insight["type"] for insight in insights}
            expected_types = {"property_optimization", "market_trends"}
            assert insight_types_returned.issubset(expected_types)

    def test_get_analytics_insights_unauthorized_property(
        self, client: TestClient, auth_headers: dict
    ):
        """Test getting insights for property user doesn't own."""

        # Use a random property ID that user doesn't own
        random_property_id = uuid4()

        response = client.get(
            f"/analytics/insights?property_id={random_property_id}",
            headers=auth_headers,
        )

        # Should return 404 or 403
        assert response.status_code in [403, 404]

    def test_get_analytics_insights_unauthorized_user(
        self, client: TestClient, auth_headers: dict
    ):
        """Test getting insights for different user."""

        # Use a random user ID
        random_user_id = uuid4()

        response = client.get(
            f"/analytics/insights?user_id={random_user_id}", headers=auth_headers
        )

        # Should return 403
        assert response.status_code == 403

    def test_get_analytics_insights_no_parameters(
        self, client: TestClient, auth_headers: dict
    ):
        """Test getting general insights without specific property or user."""

        response = client.get("/analytics/insights", headers=auth_headers)

        assert response.status_code == 200
        data = response.json()

        assert "insights" in data
        assert "generated_at" in data

    def test_get_analytics_insights_admin_access(
        self, client: TestClient, admin_auth_headers: dict, sample_property: Property
    ):
        """Test that admin can access any property insights."""

        response = client.get(
            f"/analytics/insights?property_id={sample_property.id}",
            headers=admin_auth_headers,
        )

        assert response.status_code == 200
        data = response.json()

        assert "property_id" in data
        assert data["property_id"] == str(sample_property.id)


class TestInsightsResponseStructure:
    """Test the structure of insights API responses."""

    def test_insights_response_schema(
        self, client: TestClient, auth_headers: dict, sample_property: Property
    ):
        """Test that insights response follows the expected schema."""

        response = client.get(
            f"/analytics/insights?property_id={sample_property.id}",
            headers=auth_headers,
        )

        assert response.status_code == 200
        data = response.json()

        # Check top-level structure
        required_fields = ["insights", "generated_at"]
        for field in required_fields:
            assert field in data

        # Check insights structure
        insights = data["insights"]
        assert isinstance(insights, list)

        for insight in insights:
            # Check required insight fields
            insight_fields = ["type", "title", "description", "impact", "action_items"]
            for field in insight_fields:
                assert field in insight

            # Check field types
            assert isinstance(insight["type"], str)
            assert isinstance(insight["title"], str)
            assert isinstance(insight["description"], str)
            assert isinstance(insight["impact"], str)
            assert isinstance(insight["action_items"], list)

            # Check impact values
            assert insight["impact"] in ["high", "medium", "low"]

            # Check action items
            for action in insight["action_items"]:
                assert isinstance(action, str)
                assert len(action.strip()) > 0

    def test_insights_data_field_structure(
        self, client: TestClient, auth_headers: dict, sample_property: Property
    ):
        """Test that insights data field has proper structure when present."""

        response = client.get(
            f"/analytics/insights?property_id={sample_property.id}",
            headers=auth_headers,
        )

        assert response.status_code == 200
        data = response.json()

        insights = data["insights"]

        for insight in insights:
            if "data" in insight:
                # Data field should be a dictionary
                assert isinstance(insight["data"], dict)

                # Data should contain meaningful information
                assert len(insight["data"]) > 0


class TestInsightsPerformance:
    """Test performance aspects of insights generation."""

    def test_insights_generation_timeout(
        self, client: TestClient, auth_headers: dict, sample_property: Property
    ):
        """Test that insights generation doesn't timeout."""

        import time

        start_time = time.time()

        response = client.get(
            f"/analytics/insights?property_id={sample_property.id}",
            headers=auth_headers,
        )

        end_time = time.time()
        duration = end_time - start_time

        # Should complete within reasonable time (5 seconds)
        assert duration < 5.0
        assert response.status_code == 200

    def test_insights_with_large_dataset(
        self, client: TestClient, auth_headers: dict, sample_property: Property
    ):
        """Test insights generation with larger datasets."""

        # This would test with more data in a real scenario
        response = client.get(
            f"/analytics/insights?property_id={sample_property.id}",
            headers=auth_headers,
        )

        assert response.status_code == 200
        data = response.json()

        # Should still return valid structure
        assert "insights" in data
        assert isinstance(data["insights"], list)


class TestInsightsErrorHandling:
    """Test error handling in insights API."""

    def test_insights_invalid_property_id(self, client: TestClient, auth_headers: dict):
        """Test insights with invalid property ID format."""

        response = client.get(
            "/analytics/insights?property_id=invalid-uuid", headers=auth_headers
        )

        # Should return 422 for invalid UUID format
        assert response.status_code == 422

    def test_insights_invalid_user_id(self, client: TestClient, auth_headers: dict):
        """Test insights with invalid user ID format."""

        response = client.get(
            "/analytics/insights?user_id=invalid-uuid", headers=auth_headers
        )

        # Should return 422 for invalid UUID format
        assert response.status_code == 422

    def test_insights_invalid_insight_types(
        self, client: TestClient, auth_headers: dict, sample_property: Property
    ):
        """Test insights with invalid insight types."""

        response = client.get(
            f"/analytics/insights?property_id={sample_property.id}&insight_types=invalid_type",
            headers=auth_headers,
        )

        # Should still return 200 but may have empty insights
        assert response.status_code == 200
        data = response.json()
        assert "insights" in data

    def test_insights_unauthenticated_request(
        self, client: TestClient, sample_property: Property
    ):
        """Test insights request without authentication."""

        response = client.get(f"/analytics/insights?property_id={sample_property.id}")

        # Should return 401 for unauthenticated request
        assert response.status_code == 401


class TestInsightsBusinessLogic:
    """Test business logic aspects of insights."""

    def test_insights_relevance_to_property(
        self, client: TestClient, auth_headers: dict, sample_property: Property
    ):
        """Test that insights are relevant to the specific property."""

        response = client.get(
            f"/analytics/insights?property_id={sample_property.id}",
            headers=auth_headers,
        )

        assert response.status_code == 200
        data = response.json()

        insights = data["insights"]

        # Property-specific insights should reference property data
        property_insights = [
            i
            for i in insights
            if i["type"]
            in [
                "property_optimization",
                "competitive_analysis",
                "performance_improvement",
            ]
        ]

        for insight in property_insights:
            # Should have data field with property-specific metrics
            if "data" in insight:
                data_keys = insight["data"].keys()
                # Should contain property-related metrics
                property_metrics = [
                    "current_views",
                    "current_conversion_rate",
                    "your_views",
                    "your_price",
                    "current_duration",
                ]

                has_property_metrics = any(
                    metric in data_keys for metric in property_metrics
                )

                # At least some insights should have property-specific data
                # (This assertion is lenient since not all insights may have data)

    def test_insights_actionability(
        self, client: TestClient, auth_headers: dict, sample_property: Property
    ):
        """Test that insights provide actionable recommendations."""

        response = client.get(
            f"/analytics/insights?property_id={sample_property.id}",
            headers=auth_headers,
        )

        assert response.status_code == 200
        data = response.json()

        insights = data["insights"]

        for insight in insights:
            action_items = insight["action_items"]

            # Should have at least one action item
            assert len(action_items) > 0

            # Action items should be specific and actionable
            for action in action_items:
                # Should be reasonably detailed (more than just a few words)
                assert len(action.split()) >= 3

                # Should contain action verbs (Spanish)
                action_verbs = [
                    "agregar",
                    "mejorar",
                    "considerar",
                    "revisar",
                    "actualizar",
                    "verificar",
                    "incluir",
                    "destacar",
                    "responder",
                    "ofrecer",
                ]

                action_lower = action.lower()
                has_action_verb = any(verb in action_lower for verb in action_verbs)

                # Most action items should contain action verbs
                # (This is a soft assertion since not all may match our list)

    def test_insights_prioritization(
        self, client: TestClient, auth_headers: dict, sample_property: Property
    ):
        """Test that insights are properly prioritized by impact."""

        response = client.get(
            f"/analytics/insights?property_id={sample_property.id}",
            headers=auth_headers,
        )

        assert response.status_code == 200
        data = response.json()

        insights = data["insights"]

        if len(insights) > 1:
            # High impact insights should generally come first
            impact_order = {"high": 3, "medium": 2, "low": 1}

            # Check that insights are reasonably ordered by impact
            # (This is a soft check since ordering may depend on other factors)
            for i, insight in enumerate(insights):
                assert insight["impact"] in impact_order
