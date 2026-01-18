"""
Tests for verification API endpoints.
"""

from io import BytesIO
from unittest.mock import AsyncMock, Mock, patch

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.database import get_db
from app.main import app
from app.models.user import User
from app.models.verification import IdentityVerification, VerificationDocument


@pytest.fixture
def test_user():
    return User(
        id="test-user-id",
        email="test@example.com",
        username="testuser",
        full_name="Test User",
        is_verified=True,
        is_active=True,
    )


@pytest.fixture
def test_verification(test_user):
    return IdentityVerification(
        id="test-verification-id",
        user_id=test_user.id,
        verification_type="cedula_dominicana",
        status="pending",
        purpose="real_estate_platform",
    )


@pytest.fixture
def authenticated_client():
    """Client with mocked authentication"""
    client = TestClient(app)

    def mock_get_current_user():
        return User(
            id="test-user-id",
            email="test@example.com",
            username="testuser",
            full_name="Test User",
            is_verified=True,
            is_active=True,
        )

    app.dependency_overrides[get_current_user] = mock_get_current_user

    yield client

    app.dependency_overrides.clear()


class TestVerificationEndpoints:

    def test_start_verification_success(self, authenticated_client):
        """Test successful verification initiation"""
        verification_data = {
            "verification_type": "cedula_dominicana",
            "purpose": "real_estate_platform",
        }

        with patch("app.routers.verification.get_db") as mock_db:
            mock_session = Mock(spec=Session)
            mock_db.return_value = mock_session

            mock_session.add.return_value = None
            mock_session.commit.return_value = None
            mock_session.refresh.return_value = None

            response = authenticated_client.post(
                "/api/v1/verification/start", json=verification_data
            )

        assert response.status_code == 201
        data = response.json()
        assert data["success"] is True
        assert "verification_id" in data

    def test_start_verification_invalid_type(self, authenticated_client):
        """Test verification with invalid type"""
        verification_data = {
            "verification_type": "invalid_type",
            "purpose": "real_estate_platform",
        }

        response = authenticated_client.post(
            "/api/v1/verification/start", json=verification_data
        )

        assert response.status_code == 422
        data = response.json()
        assert data["success"] is False

    @patch("app.services.ocr_service.process_cedula_ocr")
    @patch("app.routers.verification.upload_file_to_s3")
    def test_upload_documents_success(
        self, mock_s3_upload, mock_ocr, authenticated_client
    ):
        """Test successful document upload"""
        # Mock S3 upload
        mock_s3_upload.return_value = {
            "file_url": "https://s3.amazonaws.com/bucket/cedula_front.jpg",
            "file_size": 1024,
        }

        # Mock OCR processing
        mock_ocr.return_value = {
            "cedula_number": "12345678901",
            "full_name": "Test User",
            "date_of_birth": "1990-01-01",
            "place_of_birth": "Santo Domingo",
            "confidence": 0.95,
        }

        # Create test file
        test_file = BytesIO(b"fake image content")
        test_file.name = "cedula_front.jpg"

        with patch("app.routers.verification.get_db") as mock_db:
            mock_session = Mock(spec=Session)
            mock_db.return_value = mock_session

            # Mock verification exists
            mock_verification = Mock(spec=IdentityVerification)
            mock_verification.id = "test-verification-id"
            mock_verification.status = "pending"
            mock_session.query.return_value.filter.return_value.first.return_value = (
                mock_verification
            )

            response = authenticated_client.post(
                "/api/v1/verification/test-verification-id/upload",
                files={"files": ("cedula_front.jpg", test_file, "image/jpeg")},
                data={"document_types": "cedula_front"},
            )

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "documents" in data

        # Verify OCR was triggered
        mock_ocr.assert_called_once()

    def test_upload_documents_invalid_file_type(self, authenticated_client):
        """Test upload with invalid file type"""
        # Create test file with invalid type
        test_file = BytesIO(b"fake content")
        test_file.name = "document.txt"

        with patch("app.routers.verification.get_db") as mock_db:
            mock_session = Mock(spec=Session)
            mock_db.return_value = mock_session

            mock_verification = Mock(spec=IdentityVerification)
            mock_verification.id = "test-verification-id"
            mock_verification.status = "pending"
            mock_session.query.return_value.filter.return_value.first.return_value = (
                mock_verification
            )

            response = authenticated_client.post(
                "/api/v1/verification/test-verification-id/upload",
                files={"files": ("document.txt", test_file, "text/plain")},
                data={"document_types": "cedula_front"},
            )

        assert response.status_code == 400
        data = response.json()
        assert data["success"] is False
        assert "tipo de archivo" in data["message"].lower()

    def test_get_verification_status_success(self, authenticated_client):
        """Test getting verification status"""
        with patch("app.routers.verification.get_db") as mock_db:
            mock_session = Mock(spec=Session)
            mock_db.return_value = mock_session

            # Mock verification with documents
            mock_verification = Mock(spec=IdentityVerification)
            mock_verification.id = "test-verification-id"
            mock_verification.status = "under_review"
            mock_verification.user_id = "test-user-id"
            mock_verification.documents = []

            mock_session.query.return_value.filter.return_value.first.return_value = (
                mock_verification
            )

            response = authenticated_client.get(
                "/api/v1/verification/test-verification-id/status"
            )

        assert response.status_code == 200
        data = response.json()
        assert data["id"] == "test-verification-id"
        assert data["status"] == "under_review"

    def test_get_verification_status_not_found(self, authenticated_client):
        """Test getting status for non-existent verification"""
        with patch("app.routers.verification.get_db") as mock_db:
            mock_session = Mock(spec=Session)
            mock_db.return_value = mock_session

            mock_session.query.return_value.filter.return_value.first.return_value = (
                None
            )

            response = authenticated_client.get(
                "/api/v1/verification/nonexistent-id/status"
            )

        assert response.status_code == 404
        data = response.json()
        assert data["success"] is False

    def test_unauthorized_access(self):
        """Test access without authentication"""
        client = TestClient(app)

        response = client.post("/api/v1/verification/start", json={})

        assert response.status_code == 401
        data = response.json()
        assert data["success"] is False


class TestVerificationServices:
    """Test verification service functions"""

    @patch("app.services.ocr_service.textract_client.analyze_document")
    async def test_cedula_ocr_processing(self, mock_textract):
        """Test cédula OCR processing"""
        from app.services.ocr_service import process_cedula_ocr

        # Mock Textract response
        mock_textract.return_value = {
            "Blocks": [
                {
                    "BlockType": "LINE",
                    "Text": "12345678901",  # Cédula number
                    "Confidence": 95.5,
                },
                {
                    "BlockType": "LINE",
                    "Text": "JUAN PEREZ GARCIA",  # Full name
                    "Confidence": 98.2,
                },
            ]
        }

        result = await process_cedula_ocr(
            s3_bucket="test-bucket", s3_key="cedula_front.jpg"
        )

        assert result["cedula_number"] == "12345678901"
        assert result["full_name"] == "JUAN PEREZ GARCIA"
        assert result["confidence"] > 0.9

    @patch("app.services.face_matching.rekognition_client.compare_faces")
    async def test_face_matching(self, mock_rekognition):
        """Test face matching between selfie and cédula"""
        from app.services.face_matching import compare_faces

        # Mock Rekognition response
        mock_rekognition.return_value = {
            "FaceMatches": [{"Similarity": 95.5, "Face": {"Confidence": 99.9}}]
        }

        result = await compare_faces(
            selfie_s3_key="selfie.jpg",
            cedula_s3_key="cedula_front.jpg",
            s3_bucket="test-bucket",
        )

        assert result["similarity"] == 95.5
        assert result["is_match"] is True
        assert result["confidence"] == 99.9

    def test_cedula_check_digit_validation(self):
        """Test Dominican cédula check digit validation"""
        from app.services.ocr_service import validate_cedula_check_digit

        # Valid cédula numbers with correct check digits
        valid_cedulas = [
            "00112345674",  # Example with check digit 4
            "40267890123",  # Example with check digit 3
        ]

        # Invalid cédula numbers
        invalid_cedulas = [
            "00112345675",  # Wrong check digit
            "1234567890",  # Too short
            "123456789012",  # Too long
        ]

        for cedula in valid_cedulas:
            assert validate_cedula_check_digit(cedula) is True

        for cedula in invalid_cedulas:
            assert validate_cedula_check_digit(cedula) is False
