"""Tests for stats API endpoint."""

from datetime import datetime
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient


@pytest.fixture
def app_with_mocked_db():
    """Create app with mocked database dependency."""
    from app.database import get_db
    from app.main import app

    # Create a mock async session
    mock_session = AsyncMock()

    # Mock the execute results for count queries
    mock_properties_result = MagicMock()
    mock_properties_result.scalar.return_value = 42  # Mocked active properties count

    mock_users_result = MagicMock()
    mock_users_result.scalar.return_value = 100  # Mocked registered users count

    # Configure mock session to return different results for different queries
    async def mock_execute(stmt):
        # This is a simplified mock - in reality you'd check the statement
        # For now, alternate between properties and users results
        if not hasattr(mock_execute, "call_count"):
            mock_execute.call_count = 0
        mock_execute.call_count += 1

        if mock_execute.call_count % 2 == 1:
            return mock_properties_result
        else:
            return mock_users_result

    mock_session.execute = mock_execute

    # Override the get_db dependency
    async def override_get_db():
        yield mock_session

    app.dependency_overrides[get_db] = override_get_db

    yield app

    # Clean up
    app.dependency_overrides.clear()


@pytest.fixture
def client(app_with_mocked_db):
    """Test client fixture with mocked database."""
    return TestClient(app_with_mocked_db)


def test_get_public_stats_returns_correct_structure(client):
    """Test that /stats/public returns expected JSON structure"""
    response = client.get("/api/v1/stats/public")

    assert response.status_code == 200
    data = response.json()
    assert "active_properties" in data
    assert "registered_users" in data
    assert "timestamp" in data
    assert isinstance(data["active_properties"], int)
    assert isinstance(data["registered_users"], int)
    assert isinstance(data["timestamp"], str)

    # Validate timestamp format
    try:
        datetime.fromisoformat(data["timestamp"])
    except ValueError:
        pytest.fail(f"Invalid timestamp format: {data['timestamp']}")


def test_get_public_stats_returns_non_negative_counts(client):
    """Test that stats endpoint returns non-negative integer counts"""
    response = client.get("/api/v1/stats/public")
    data = response.json()

    assert data["active_properties"] >= 0
    assert data["registered_users"] >= 0


def test_get_public_stats_endpoint_performance(client):
    """Test that stats endpoint responds quickly"""
    import time

    start = time.time()
    response = client.get("/api/v1/stats/public")
    elapsed = time.time() - start

    assert response.status_code == 200
    # Endpoint should respond in less than 2 seconds
    assert elapsed < 2.0
