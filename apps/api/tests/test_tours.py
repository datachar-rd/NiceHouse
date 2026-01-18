"""Tests for tour endpoints."""

from datetime import datetime, timedelta
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.main import app
from app.models.property import Property, PropertyStatus, PropertyType, TransactionType
from app.models.tour import Tour, TourAvailability, TourFeedback, TourStatus, TourType
from app.models.user import User, UserProfile
from app.schemas.tour import TourCancellation, TourConfirmation, TourRequest


@pytest.fixture
def client():
    """Test client fixture."""
    return TestClient(app)


@pytest.fixture
def test_users(db_session: Session):
    """Create test users."""
    # Create requester user
    requester = User(
        cognito_sub="test-requester-sub",
        email="requester@test.com",
        first_name="John",
        last_name="Doe",
        email_verified=True,
    )

    # Create owner user
    owner = User(
        cognito_sub="test-owner-sub",
        email="owner@test.com",
        first_name="Jane",
        last_name="Smith",
        email_verified=True,
    )

    db_session.add_all([requester, owner])
    db_session.commit()
    db_session.refresh(requester)
    db_session.refresh(owner)

    return {"requester": requester, "owner": owner}


@pytest.fixture
def test_property(db_session: Session, test_users):
    """Create test property."""
    property_obj = Property(
        title="Test Property",
        description="A test property for tours",
        property_type=PropertyType.HOUSE,
        transaction_type=TransactionType.SALE,
        status=PropertyStatus.ACTIVE,
        owner_id=test_users["owner"].id,
        price_sale=500000,
        bedrooms=3,
        bathrooms=2,
        area_total=150,
        address_street="123 Test Street",
        address_city="Santo Domingo",
        address_province="Distrito Nacional",
    )

    db_session.add(property_obj)
    db_session.commit()
    db_session.refresh(property_obj)

    return property_obj


class TestTourEndpoints:
    """Test tour management endpoints."""

    def test_request_tour_success(
        self, client, db_session, test_users, test_property, mock_auth
    ):
        """Test successful tour request."""
        # Mock authentication for requester
        mock_auth.return_value = test_users["requester"]

        tour_data = {
            "property_id": str(test_property.id),
            "tour_type": "presencial",
            "scheduled_at": (datetime.now() + timedelta(days=1)).isoformat(),
            "duration_minutes": 60,
            "requester_notes": "Looking forward to seeing the property",
            "requester_phone": "+18091234567",
            "requester_email": "requester@test.com",
        }

        response = client.post("/api/v1/tours/", json=tour_data)

        assert response.status_code == 201
        data = response.json()
        assert data["property_id"] == str(test_property.id)
        assert data["requester_id"] == str(test_users["requester"].id)
        assert data["owner_id"] == str(test_users["owner"].id)
        assert data["status"] == "pending"
        assert data["tour_type"] == "presencial"

    def test_request_tour_own_property_fails(
        self, client, db_session, test_users, test_property, mock_auth
    ):
        """Test that requesting tour of own property fails."""
        # Mock authentication for owner (trying to tour their own property)
        mock_auth.return_value = test_users["owner"]

        tour_data = {
            "property_id": str(test_property.id),
            "tour_type": "presencial",
            "scheduled_at": (datetime.now() + timedelta(days=1)).isoformat(),
            "duration_minutes": 60,
        }

        response = client.post("/api/v1/tours/", json=tour_data)

        assert response.status_code == 400
        assert "Cannot request tour of your own property" in response.json()["detail"]

    def test_request_tour_past_date_fails(
        self, client, db_session, test_users, test_property, mock_auth
    ):
        """Test that requesting tour in the past fails."""
        mock_auth.return_value = test_users["requester"]

        tour_data = {
            "property_id": str(test_property.id),
            "tour_type": "presencial",
            "scheduled_at": (datetime.now() - timedelta(days=1)).isoformat(),
            "duration_minutes": 60,
        }

        response = client.post("/api/v1/tours/", json=tour_data)

        assert response.status_code == 422  # Validation error

    def test_get_tours(self, client, db_session, test_users, test_property, mock_auth):
        """Test getting user's tours."""
        # Create a test tour
        tour = Tour(
            property_id=test_property.id,
            requester_id=test_users["requester"].id,
            owner_id=test_users["owner"].id,
            tour_type=TourType.PRESENCIAL,
            scheduled_at=datetime.now() + timedelta(days=1),
            status=TourStatus.PENDING,
        )
        db_session.add(tour)
        db_session.commit()

        # Mock authentication for requester
        mock_auth.return_value = test_users["requester"]

        response = client.get("/api/v1/tours/")

        assert response.status_code == 200
        data = response.json()
        assert data["meta"]["total"] == 1
        assert len(data["data"]) == 1
        assert data["data"][0]["id"] == str(tour.id)

    def test_confirm_tour_success(
        self, client, db_session, test_users, test_property, mock_auth
    ):
        """Test successful tour confirmation."""
        # Create a pending tour
        tour = Tour(
            property_id=test_property.id,
            requester_id=test_users["requester"].id,
            owner_id=test_users["owner"].id,
            tour_type=TourType.PRESENCIAL,
            scheduled_at=datetime.now() + timedelta(days=1),
            status=TourStatus.PENDING,
        )
        db_session.add(tour)
        db_session.commit()

        # Mock authentication for owner
        mock_auth.return_value = test_users["owner"]

        confirmation_data = {"owner_notes": "Looking forward to showing the property"}

        response = client.post(
            f"/api/v1/tours/{tour.id}/confirm", json=confirmation_data
        )

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "confirmed"
        assert data["owner_notes"] == "Looking forward to showing the property"
        assert data["confirmed_at"] is not None

    def test_confirm_tour_unauthorized(
        self, client, db_session, test_users, test_property, mock_auth
    ):
        """Test that only owner can confirm tours."""
        # Create a pending tour
        tour = Tour(
            property_id=test_property.id,
            requester_id=test_users["requester"].id,
            owner_id=test_users["owner"].id,
            tour_type=TourType.PRESENCIAL,
            scheduled_at=datetime.now() + timedelta(days=1),
            status=TourStatus.PENDING,
        )
        db_session.add(tour)
        db_session.commit()

        # Mock authentication for requester (not owner)
        mock_auth.return_value = test_users["requester"]

        confirmation_data = {"owner_notes": "Trying to confirm as requester"}

        response = client.post(
            f"/api/v1/tours/{tour.id}/confirm", json=confirmation_data
        )

        assert (
            response.status_code == 404
        )  # Not found because user doesn't have permission

    def test_cancel_tour_success(
        self, client, db_session, test_users, test_property, mock_auth
    ):
        """Test successful tour cancellation."""
        # Create a confirmed tour
        tour = Tour(
            property_id=test_property.id,
            requester_id=test_users["requester"].id,
            owner_id=test_users["owner"].id,
            tour_type=TourType.PRESENCIAL,
            scheduled_at=datetime.now() + timedelta(days=1),
            status=TourStatus.CONFIRMED,
        )
        db_session.add(tour)
        db_session.commit()

        # Mock authentication for requester
        mock_auth.return_value = test_users["requester"]

        cancellation_data = {"cancellation_reason": "Schedule conflict"}

        response = client.post(
            f"/api/v1/tours/{tour.id}/cancel", json=cancellation_data
        )

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "cancelled"
        assert data["cancellation_reason"] == "Schedule conflict"
        assert data["cancelled_by"] == str(test_users["requester"].id)
        assert data["cancelled_at"] is not None

    def test_virtual_tour_requires_meeting_link(
        self, client, db_session, test_users, test_property, mock_auth
    ):
        """Test that virtual tours require meeting link on confirmation."""
        # Create a pending virtual tour
        tour = Tour(
            property_id=test_property.id,
            requester_id=test_users["requester"].id,
            owner_id=test_users["owner"].id,
            tour_type=TourType.VIRTUAL,
            scheduled_at=datetime.now() + timedelta(days=1),
            status=TourStatus.PENDING,
        )
        db_session.add(tour)
        db_session.commit()

        # Mock authentication for owner
        mock_auth.return_value = test_users["owner"]

        confirmation_data = {
            "owner_notes": "Virtual tour confirmed",
            "meeting_link": "https://zoom.us/j/123456789",
            "meeting_id": "123456789",
            "meeting_password": "your-password",
        }

        response = client.post(
            f"/api/v1/tours/{tour.id}/confirm", json=confirmation_data
        )

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "confirmed"
        assert data["meeting_link"] == "https://zoom.us/j/123456789"
        assert data["meeting_id"] == "123456789"


class TestTourAvailability:
    """Test tour availability endpoints."""

    def test_create_availability_success(
        self, client, db_session, test_users, mock_auth
    ):
        """Test successful availability creation."""
        mock_auth.return_value = test_users["owner"]

        availability_data = {
            "day_of_week": 1,  # Tuesday
            "start_time": "09:00:00",
            "end_time": "17:00:00",
            "is_available": True,
            "timezone": "America/Santo_Domingo",
        }

        response = client.post("/api/v1/tours/availability", json=availability_data)

        assert response.status_code == 201
        data = response.json()
        assert data["day_of_week"] == 1
        assert data["start_time"] == "09:00:00"
        assert data["end_time"] == "17:00:00"
        assert data["user_id"] == str(test_users["owner"].id)

    def test_get_availability(self, client, db_session, test_users, mock_auth):
        """Test getting user availability."""
        # Create availability slot
        availability = TourAvailability(
            user_id=test_users["owner"].id,
            day_of_week=1,
            start_time="09:00:00",
            end_time="17:00:00",
            is_available=True,
        )
        db_session.add(availability)
        db_session.commit()

        mock_auth.return_value = test_users["owner"]

        response = client.get("/api/v1/tours/availability")

        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1
        assert data[0]["day_of_week"] == 1
        assert data[0]["user_id"] == str(test_users["owner"].id)


class TestTourFeedback:
    """Test tour feedback endpoints."""

    def test_create_feedback_success(
        self, client, db_session, test_users, test_property, mock_auth
    ):
        """Test successful feedback creation."""
        # Create a completed tour
        tour = Tour(
            property_id=test_property.id,
            requester_id=test_users["requester"].id,
            owner_id=test_users["owner"].id,
            tour_type=TourType.PRESENCIAL,
            scheduled_at=datetime.now() - timedelta(days=1),
            status=TourStatus.COMPLETED,
            completed_at=datetime.now(),
        )
        db_session.add(tour)
        db_session.commit()

        mock_auth.return_value = test_users["requester"]

        feedback_data = {
            "property_rating": 5,
            "property_feedback": "Beautiful property, exactly as described",
            "tour_rating": 4,
            "tour_feedback": "Great tour, very informative",
            "interest_level": "high",
            "wants_followup": True,
            "followup_notes": "Interested in making an offer",
        }

        response = client.post(f"/api/v1/tours/{tour.id}/feedback", json=feedback_data)

        assert response.status_code == 201
        data = response.json()
        assert data["property_rating"] == 5
        assert data["tour_rating"] == 4
        assert data["interest_level"] == "high"
        assert data["wants_followup"] is True

    def test_create_feedback_not_completed_fails(
        self, client, db_session, test_users, test_property, mock_auth
    ):
        """Test that feedback can only be created for completed tours."""
        # Create a pending tour
        tour = Tour(
            property_id=test_property.id,
            requester_id=test_users["requester"].id,
            owner_id=test_users["owner"].id,
            tour_type=TourType.PRESENCIAL,
            scheduled_at=datetime.now() + timedelta(days=1),
            status=TourStatus.PENDING,
        )
        db_session.add(tour)
        db_session.commit()

        mock_auth.return_value = test_users["requester"]

        feedback_data = {"property_rating": 5, "tour_rating": 4}

        response = client.post(f"/api/v1/tours/{tour.id}/feedback", json=feedback_data)

        assert response.status_code == 400
        assert (
            "Can only provide feedback for completed tours" in response.json()["detail"]
        )


class TestTourStats:
    """Test tour statistics endpoints."""

    def test_get_tour_stats(
        self, client, db_session, test_users, test_property, mock_auth
    ):
        """Test getting tour statistics."""
        # Create various tours with different statuses
        tours = [
            Tour(
                property_id=test_property.id,
                requester_id=test_users["requester"].id,
                owner_id=test_users["owner"].id,
                tour_type=TourType.PRESENCIAL,
                scheduled_at=datetime.now() + timedelta(days=1),
                status=TourStatus.PENDING,
            ),
            Tour(
                property_id=test_property.id,
                requester_id=test_users["requester"].id,
                owner_id=test_users["owner"].id,
                tour_type=TourType.VIRTUAL,
                scheduled_at=datetime.now() + timedelta(days=2),
                status=TourStatus.CONFIRMED,
            ),
            Tour(
                property_id=test_property.id,
                requester_id=test_users["requester"].id,
                owner_id=test_users["owner"].id,
                tour_type=TourType.PRESENCIAL,
                scheduled_at=datetime.now() - timedelta(days=1),
                status=TourStatus.COMPLETED,
                completed_at=datetime.now(),
            ),
        ]

        db_session.add_all(tours)
        db_session.commit()

        mock_auth.return_value = test_users["owner"]

        response = client.get("/api/v1/tours/stats")

        assert response.status_code == 200
        data = response.json()
        assert data["total_tours"] == 3
        assert data["pending_tours"] == 1
        assert data["confirmed_tours"] == 1
        assert data["completed_tours"] == 1
        assert data["virtual_tours"] == 1
        assert data["presencial_tours"] == 2
        assert data["completion_rate"] > 0
