"""
Configuration and fixtures for E2E integration tests
"""

import asyncio
import uuid
from datetime import datetime, timedelta
from typing import Any, AsyncGenerator, Dict
from unittest.mock import AsyncMock, patch

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker

from app.config import settings
from app.database import get_db
from app.main import app
from app.models.chat import Conversation, Message
from app.models.notification import Notification
from app.models.property import Property
from app.models.tour import Tour
from app.models.user import User
from app.models.verification import IdentityVerification

# Test database URL
TEST_DATABASE_URL = "postgresql+asyncpg://test:test@localhost:5432/nicehouse_test"

# Create test engine
test_engine = create_async_engine(TEST_DATABASE_URL, echo=False)
TestSessionLocal = sessionmaker(
    test_engine, class_=AsyncSession, expire_on_commit=False
)


@pytest.fixture(scope="session")
def event_loop():
    """Create an instance of the default event loop for the test session."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture
async def db_session() -> AsyncGenerator[AsyncSession, None]:
    """Create a test database session."""
    async with TestSessionLocal() as session:
        yield session


@pytest.fixture
async def async_client(db_session: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    """Create an async HTTP client for testing."""

    async def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    async with AsyncClient(app=app, base_url="http://test") as client:
        yield client

    app.dependency_overrides.clear()


@pytest.fixture
async def test_user(db_session: AsyncSession) -> User:
    """Create a test user."""
    user = User(
        id=uuid.uuid4(),
        email="testuser@example.com",
        full_name="Test User",
        phone="+18091234567",
        is_verified=False,
        is_active=True,
        created_at=datetime.utcnow(),
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    return user


@pytest.fixture
async def test_property_owner(db_session: AsyncSession) -> User:
    """Create a test property owner."""
    owner = User(
        id=uuid.uuid4(),
        email="owner@example.com",
        full_name="Property Owner",
        phone="+18091234568",
        is_verified=True,
        verification_level="full",
        is_active=True,
        created_at=datetime.utcnow(),
    )
    db_session.add(owner)
    await db_session.commit()
    await db_session.refresh(owner)
    return owner


@pytest.fixture
async def test_property(
    db_session: AsyncSession, test_property_owner: User
) -> Property:
    """Create a test property."""
    property_data = Property(
        id=uuid.uuid4(),
        title="Test Property in Piantini",
        description="Beautiful apartment in the heart of Piantini",
        price=150000,
        property_type="apartment",
        bedrooms=2,
        bathrooms=2,
        area_sqm=120,
        location_lat=18.4861,
        location_lng=-69.9312,
        address="Calle Principal #123, Piantini",
        owner_id=test_property_owner.id,
        is_active=True,
        created_at=datetime.utcnow(),
    )
    db_session.add(property_data)
    await db_session.commit()
    await db_session.refresh(property_data)
    return property_data


@pytest.fixture
async def test_user_token(test_user: User) -> str:
    """Generate a test JWT token for the user."""
    from app.auth.utils import create_access_token

    return create_access_token(data={"sub": str(test_user.id)})


@pytest.fixture
async def test_property_owner_token(test_property_owner: User) -> str:
    """Generate a test JWT token for the property owner."""
    from app.auth.utils import create_access_token

    return create_access_token(data={"sub": str(test_property_owner.id)})


@pytest.fixture
def test_property_id(test_property: Property) -> str:
    """Get test property ID as string."""
    return str(test_property.id)


@pytest.fixture
def mock_external_services():
    """Mock all external services for testing."""
    with (
        patch("app.services.firebase_service.FirebaseService") as mock_firebase,
        patch("app.services.whatsapp_service.WhatsAppService") as mock_whatsapp,
        patch("app.services.s3_service.S3Service") as mock_s3,
        patch("app.services.ocr_service.OCRService") as mock_ocr,
        patch("app.services.location_service.LocationService") as mock_location,
    ):

        # Configure mocks
        mock_firebase.send_push_notification = AsyncMock(return_value={"success": True})
        mock_whatsapp.send_message = AsyncMock(return_value={"success": True})
        mock_s3.upload_file = AsyncMock(
            return_value="https://s3.amazonaws.com/bucket/file.jpg"
        )
        mock_ocr.extract_cedula_data = AsyncMock(
            return_value={
                "document_number": "00112345678",
                "full_name": "JUAN CARLOS RODRIGUEZ",
                "birth_date": "1990-05-15",
                "confidence_score": 0.95,
            }
        )
        mock_location.geocode = AsyncMock(
            return_value={
                "lat": 18.4861,
                "lng": -69.9312,
                "address": "Piantini, Santo Domingo",
            }
        )

        yield {
            "firebase": mock_firebase,
            "whatsapp": mock_whatsapp,
            "s3": mock_s3,
            "ocr": mock_ocr,
            "location": mock_location,
        }


@pytest.fixture
async def websocket_client():
    """Create a WebSocket client for testing."""
    from fastapi.testclient import TestClient

    from app.websocket import websocket_endpoint

    class MockWebSocketClient:
        def __init__(self):
            self.client = TestClient(app)
            self.websocket = None

        async def connect(self, url: str):
            self.websocket = self.client.websocket_connect(url)
            return self

        async def send_json(self, data: dict):
            if self.websocket:
                self.websocket.send_json(data)

        async def receive_json(self) -> dict:
            if self.websocket:
                return self.websocket.receive_json()
            return {}

        async def close(self):
            if self.websocket:
                self.websocket.close()

    return MockWebSocketClient()


@pytest.fixture
def sample_documents():
    """Provide sample document data for testing."""
    return {
        "cedula_front": {
            "filename": "sample_cedula_front.jpg",
            "content_type": "image/jpeg",
            "size": 1024 * 100,  # 100KB
        },
        "cedula_back": {
            "filename": "sample_cedula_back.jpg",
            "content_type": "image/jpeg",
            "size": 1024 * 100,
        },
        "selfie": {
            "filename": "sample_selfie.jpg",
            "content_type": "image/jpeg",
            "size": 1024 * 80,  # 80KB
        },
    }


@pytest.fixture
def mock_notification_channels():
    """Mock notification delivery channels."""
    return {
        "push_notifications": [],
        "whatsapp_messages": [],
        "in_app_notifications": [],
    }


class TestDataFactory:
    """Factory for creating test data."""

    @staticmethod
    def create_property_data(owner_id: str, **kwargs) -> Dict[str, Any]:
        """Create property test data."""
        default_data = {
            "title": "Test Property",
            "description": "Test property description",
            "price": 150000,
            "property_type": "apartment",
            "bedrooms": 2,
            "bathrooms": 2,
            "area_sqm": 120,
            "location_lat": 18.4861,
            "location_lng": -69.9312,
            "address": "Test Address, Santo Domingo",
            "owner_id": owner_id,
        }
        default_data.update(kwargs)
        return default_data

    @staticmethod
    def create_tour_data(
        property_id: str, requester_id: str, **kwargs
    ) -> Dict[str, Any]:
        """Create tour test data."""
        default_data = {
            "property_id": property_id,
            "requester_id": requester_id,
            "tour_type": "presencial",
            "preferred_date": (datetime.now() + timedelta(days=1)).isoformat(),
            "preferred_time": "14:00",
            "notes": "Test tour request",
        }
        default_data.update(kwargs)
        return default_data

    @staticmethod
    def create_chat_message_data(conversation_id: str, **kwargs) -> Dict[str, Any]:
        """Create chat message test data."""
        default_data = {
            "conversation_id": conversation_id,
            "content": "Test message",
            "message_type": "text",
        }
        default_data.update(kwargs)
        return default_data

    @staticmethod
    def create_verification_data(**kwargs) -> Dict[str, Any]:
        """Create verification test data."""
        default_data = {"verification_type": "cedula", "document_number": "00112345678"}
        default_data.update(kwargs)
        return default_data


@pytest.fixture
def test_data_factory():
    """Provide test data factory."""
    return TestDataFactory


# Performance testing utilities
class PerformanceMonitor:
    """Monitor performance during tests."""

    def __init__(self):
        self.start_time = None
        self.end_time = None
        self.memory_usage = []

    def start(self):
        """Start performance monitoring."""
        import time

        self.start_time = time.time()

    def stop(self):
        """Stop performance monitoring."""
        import time

        self.end_time = time.time()

    @property
    def elapsed_time(self) -> float:
        """Get elapsed time in seconds."""
        if self.start_time and self.end_time:
            return self.end_time - self.start_time
        return 0.0

    def assert_performance(self, max_time: float):
        """Assert that operation completed within time limit."""
        assert (
            self.elapsed_time <= max_time
        ), f"Operation took {self.elapsed_time}s, expected <= {max_time}s"


@pytest.fixture
def performance_monitor():
    """Provide performance monitor."""
    return PerformanceMonitor()


# Database cleanup utilities
@pytest.fixture(autouse=True)
async def cleanup_database(db_session: AsyncSession):
    """Clean up database after each test."""
    yield

    # Clean up test data
    await db_session.execute("DELETE FROM notifications WHERE user_id LIKE '%test%'")
    await db_session.execute(
        "DELETE FROM messages WHERE conversation_id IN (SELECT id FROM conversations WHERE property_id LIKE '%test%')"
    )
    await db_session.execute(
        "DELETE FROM conversations WHERE property_id LIKE '%test%'"
    )
    await db_session.execute("DELETE FROM tours WHERE property_id LIKE '%test%'")
    await db_session.execute(
        "DELETE FROM identity_verifications WHERE user_id LIKE '%test%'"
    )
    await db_session.execute("DELETE FROM properties WHERE title LIKE '%Test%'")
    await db_session.execute(
        "DELETE FROM users WHERE email LIKE '%test%' OR email LIKE '%example.com'"
    )
    await db_session.commit()


# Mock WebSocket for real-time testing
class MockWebSocket:
    """Mock WebSocket connection for testing."""

    def __init__(self):
        self.messages = []
        self.closed = False

    async def send_json(self, data: dict):
        """Send JSON message."""
        if not self.closed:
            self.messages.append(data)

    async def receive_json(self) -> dict:
        """Receive JSON message."""
        if self.messages:
            return self.messages.pop(0)
        return {}

    async def close(self):
        """Close connection."""
        self.closed = True


@pytest.fixture
def mock_websocket():
    """Provide mock WebSocket."""
    return MockWebSocket()


# Test environment configuration
@pytest.fixture(autouse=True)
def configure_test_environment():
    """Configure test environment settings."""
    import os

    # Set test environment variables
    os.environ["TESTING"] = "true"
    os.environ["DATABASE_URL"] = TEST_DATABASE_URL
    os.environ["JWT_SECRET_KEY"] = "test-secret-key"
    os.environ["AWS_ACCESS_KEY_ID"] = "test-access-key"
    os.environ["AWS_SECRET_ACCESS_KEY"] = "test-secret-key"
    os.environ["S3_BUCKET_NAME"] = "test-bucket"

    yield

    # Clean up environment variables
    test_vars = [
        "TESTING",
        "JWT_SECRET_KEY",
        "AWS_ACCESS_KEY_ID",
        "AWS_SECRET_ACCESS_KEY",
        "S3_BUCKET_NAME",
    ]
    for var in test_vars:
        if var in os.environ:
            del os.environ[var]
