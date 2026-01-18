"""
End-to-End Integration tests for verification workflow with real document processing
"""

import asyncio
import uuid
from datetime import datetime
from io import BytesIO
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.models.verification import IdentityVerification, VerificationStatus
from app.services.document_processing_service import DocumentProcessor
from app.services.ocr_service import OCRService
from app.services.verification_service import DominicanVerificationService


@pytest.mark.asyncio
class TestVerificationWorkflowIntegration:
    """Test complete verification workflow with document processing"""

    async def test_complete_cedula_verification_workflow(
        self,
        async_client: AsyncClient,
        db_session: AsyncSession,
        test_user_token: str,
        sample_documents,
        mock_external_services,
    ):
        """Test complete Dominican cedula verification workflow"""

        # Mock OCR service responses
        mock_external_services["ocr"].extract_cedula_data.return_value = {
            "document_number": "00112345678",
            "full_name": "JUAN CARLOS RODRIGUEZ",
            "birth_date": "1990-05-15",
            "expiry_date": "2030-05-15",
            "nationality": "DOMINICANA",
            "confidence_score": 0.95,
            "extracted_fields": {
                "address": "CALLE PRINCIPAL #123, PIANTINI",
                "civil_status": "SOLTERO",
                "occupation": "INGENIERO",
            },
        }

        # Mock face matching service
        with patch(
            "app.services.face_matching.FaceMatchingService.compare_faces"
        ) as mock_face_match:
            mock_face_match.return_value = {
                "match_confidence": 0.92,
                "is_match": True,
                "liveness_score": 0.88,
            }

            # Step 1: Start verification process
            verification_response = await async_client.post(
                "/api/v1/verification/start",
                json={"verification_type": "cedula", "document_number": "00112345678"},
                headers={"Authorization": f"Bearer {test_user_token}"},
            )
            assert verification_response.status_code == 201
            verification_id = verification_response.json()["id"]

            # Step 2: Upload document front
            front_file = BytesIO(b"fake_cedula_front_image_data")
            front_file.name = "cedula_front.jpg"

            document_response = await async_client.post(
                f"/api/v1/verification/{verification_id}/upload-document",
                files={"file": ("cedula_front.jpg", front_file, "image/jpeg")},
                data={"document_type": "front"},
                headers={"Authorization": f"Bearer {test_user_token}"},
            )
            assert document_response.status_code == 200

            # Step 3: Upload document back
            back_file = BytesIO(b"fake_cedula_back_image_data")
            back_file.name = "cedula_back.jpg"

            back_response = await async_client.post(
                f"/api/v1/verification/{verification_id}/upload-document",
                files={"file": ("cedula_back.jpg", back_file, "image/jpeg")},
                data={"document_type": "back"},
                headers={"Authorization": f"Bearer {test_user_token}"},
            )
            assert back_response.status_code == 200

            # Step 4: Upload selfie
            selfie_file = BytesIO(b"fake_selfie_image_data")
            selfie_file.name = "selfie.jpg"

            selfie_response = await async_client.post(
                f"/api/v1/verification/{verification_id}/upload-selfie",
                files={"file": ("selfie.jpg", selfie_file, "image/jpeg")},
                headers={"Authorization": f"Bearer {test_user_token}"},
            )
            assert selfie_response.status_code == 200

            # Step 5: Wait for processing
            await asyncio.sleep(3)

            # Step 6: Check verification status
            status_response = await async_client.get(
                f"/api/v1/verification/{verification_id}/status",
                headers={"Authorization": f"Bearer {test_user_token}"},
            )
            assert status_response.status_code == 200

            verification_data = status_response.json()
            assert verification_data["verification_status"] in [
                "processing",
                "approved",
            ]
            assert (
                verification_data["extracted_data"]["document_number"] == "00112345678"
            )
            assert (
                verification_data["extracted_data"]["full_name"]
                == "JUAN CARLOS RODRIGUEZ"
            )

            # Step 7: Verify user status was updated
            user_response = await async_client.get(
                "/api/v1/users/me",
                headers={"Authorization": f"Bearer {test_user_token}"},
            )
            user_data = user_response.json()

            if verification_data["verification_status"] == "approved":
                assert user_data["is_verified"] is True
                assert user_data["verification_level"] == "full"

            # Step 8: Verify notification was sent
            notifications_response = await async_client.get(
                "/api/v1/notifications/my",
                headers={"Authorization": f"Bearer {test_user_token}"},
            )
            notifications = notifications_response.json()["notifications"]

            verification_notifications = [
                n for n in notifications if "verification" in n["notification_type"]
            ]
            assert len(verification_notifications) > 0

    async def test_verification_with_document_quality_issues(
        self,
        async_client: AsyncClient,
        db_session: AsyncSession,
        test_user_token: str,
        mock_external_services,
    ):
        """Test verification workflow with poor quality documents"""

        # Mock OCR service with low confidence
        mock_external_services["ocr"].extract_cedula_data.return_value = {
            "document_number": "00112345678",
            "full_name": "JUAN CARLOS RODRIGUEZ",
            "confidence_score": 0.45,  # Low confidence
            "quality_issues": ["blurry_image", "poor_lighting", "partial_occlusion"],
        }

        # Start verification
        verification_response = await async_client.post(
            "/api/v1/verification/start",
            json={"verification_type": "cedula", "document_number": "00112345678"},
            headers={"Authorization": f"Bearer {test_user_token}"},
        )
        verification_id = verification_response.json()["id"]

        # Upload poor quality document
        poor_quality_file = BytesIO(b"poor_quality_image_data")
        poor_quality_file.name = "poor_cedula.jpg"

        document_response = await async_client.post(
            f"/api/v1/verification/{verification_id}/upload-document",
            files={"file": ("poor_cedula.jpg", poor_quality_file, "image/jpeg")},
            data={"document_type": "front"},
            headers={"Authorization": f"Bearer {test_user_token}"},
        )

        # Should request re-upload due to quality issues
        assert document_response.status_code == 400
        response_data = document_response.json()
        assert "quality" in response_data["detail"].lower()
        assert "quality_issues" in response_data

        # Verify quality feedback is provided
        quality_issues = response_data["quality_issues"]
        assert "blurry_image" in quality_issues
        assert "poor_lighting" in quality_issues

    async def test_verification_fraud_detection(
        self,
        async_client: AsyncClient,
        db_session: AsyncSession,
        test_user_token: str,
        mock_external_services,
    ):
        """Test verification fraud detection mechanisms"""

        # Mock OCR with suspicious data
        mock_external_services["ocr"].extract_cedula_data.return_value = {
            "document_number": "00112345678",
            "full_name": "JUAN CARLOS RODRIGUEZ",
            "confidence_score": 0.95,
            "fraud_indicators": [
                "document_tampering_detected",
                "inconsistent_fonts",
                "digital_manipulation_signs",
            ],
        }

        # Mock face matching with low confidence
        with patch(
            "app.services.face_matching.FaceMatchingService.compare_faces"
        ) as mock_face_match:
            mock_face_match.return_value = {
                "match_confidence": 0.35,  # Very low confidence
                "is_match": False,
                "liveness_score": 0.20,
                "fraud_indicators": ["deepfake_detected", "photo_of_photo"],
            }

            # Start verification
            verification_response = await async_client.post(
                "/api/v1/verification/start",
                json={"verification_type": "cedula", "document_number": "00112345678"},
                headers={"Authorization": f"Bearer {test_user_token}"},
            )
            verification_id = verification_response.json()["id"]

            # Upload documents
            document_file = BytesIO(b"suspicious_document_data")
            await async_client.post(
                f"/api/v1/verification/{verification_id}/upload-document",
                files={"file": ("cedula.jpg", document_file, "image/jpeg")},
                data={"document_type": "front"},
                headers={"Authorization": f"Bearer {test_user_token}"},
            )

            selfie_file = BytesIO(b"suspicious_selfie_data")
            await async_client.post(
                f"/api/v1/verification/{verification_id}/upload-selfie",
                files={"file": ("selfie.jpg", selfie_file, "image/jpeg")},
                headers={"Authorization": f"Bearer {test_user_token}"},
            )

            # Wait for processing
            await asyncio.sleep(3)

            # Check verification status - should be flagged for manual review
            status_response = await async_client.get(
                f"/api/v1/verification/{verification_id}/status",
                headers={"Authorization": f"Bearer {test_user_token}"},
            )

            verification_data = status_response.json()
            assert verification_data["verification_status"] == "manual_review"
            assert "fraud_indicators" in verification_data
            assert len(verification_data["fraud_indicators"]) > 0

    async def test_verification_admin_review_workflow(
        self,
        async_client: AsyncClient,
        db_session: AsyncSession,
        test_user_token: str,
        test_property_owner_token: str,  # Use as admin token
        mock_external_services,
    ):
        """Test admin manual review workflow"""

        # Create verification that requires manual review
        verification_response = await async_client.post(
            "/api/v1/verification/start",
            json={"verification_type": "cedula", "document_number": "00112345678"},
            headers={"Authorization": f"Bearer {test_user_token}"},
        )
        verification_id = verification_response.json()["id"]

        # Upload documents
        document_file = BytesIO(b"document_data")
        await async_client.post(
            f"/api/v1/verification/{verification_id}/upload-document",
            files={"file": ("cedula.jpg", document_file, "image/jpeg")},
            data={"document_type": "front"},
            headers={"Authorization": f"Bearer {test_user_token}"},
        )

        # Force manual review status
        await async_client.patch(
            f"/api/v1/admin/verification/{verification_id}/status",
            json={"status": "manual_review"},
            headers={"Authorization": f"Bearer {test_property_owner_token}"},
        )

        # Admin reviews verification
        admin_review_response = await async_client.get(
            f"/api/v1/admin/verification/{verification_id}",
            headers={"Authorization": f"Bearer {test_property_owner_token}"},
        )
        assert admin_review_response.status_code == 200

        review_data = admin_review_response.json()
        assert "extracted_data" in review_data
        assert "document_urls" in review_data

        # Admin approves verification
        approval_response = await async_client.post(
            f"/api/v1/admin/verification/{verification_id}/approve",
            json={
                "notes": "Manual review completed - documents verified",
                "verified_data": {
                    "document_number": "00112345678",
                    "full_name": "JUAN CARLOS RODRIGUEZ",
                },
            },
            headers={"Authorization": f"Bearer {test_property_owner_token}"},
        )
        assert approval_response.status_code == 200

        # Verify user status updated
        user_response = await async_client.get(
            "/api/v1/users/me", headers={"Authorization": f"Bearer {test_user_token}"}
        )
        user_data = user_response.json()
        assert user_data["is_verified"] is True

        # Verify approval notification sent
        notifications_response = await async_client.get(
            "/api/v1/notifications/my",
            headers={"Authorization": f"Bearer {test_user_token}"},
        )
        notifications = notifications_response.json()["notifications"]

        approval_notifications = [
            n for n in notifications if "aprobada" in n["body"].lower()
        ]
        assert len(approval_notifications) > 0

    async def test_verification_expiry_and_renewal(
        self,
        async_client: AsyncClient,
        db_session: AsyncSession,
        test_user_token: str,
        mock_external_services,
    ):
        """Test verification expiry and renewal process"""

        # Create an expired verification
        expired_verification = IdentityVerification(
            id=uuid.uuid4(),
            user_id=uuid.uuid4(),  # Will be replaced with actual user ID
            verification_type="cedula",
            document_number="00112345678",
            verification_status=VerificationStatus.APPROVED,
            verified_at=datetime.utcnow(),
            expires_at=datetime.utcnow(),  # Already expired
            extracted_data={
                "document_number": "00112345678",
                "full_name": "JUAN CARLOS RODRIGUEZ",
            },
        )

        db_session.add(expired_verification)
        await db_session.commit()

        # Check verification status - should show as expired
        status_response = await async_client.get(
            "/api/v1/verification/status",
            headers={"Authorization": f"Bearer {test_user_token}"},
        )
        assert status_response.status_code == 200

        status_data = status_response.json()
        assert status_data["verification_status"] == "expired"
        assert status_data["requires_renewal"] is True

        # Start renewal process
        renewal_response = await async_client.post(
            "/api/v1/verification/renew",
            json={"verification_type": "cedula", "document_number": "00112345678"},
            headers={"Authorization": f"Bearer {test_user_token}"},
        )
        assert renewal_response.status_code == 201

        renewal_id = renewal_response.json()["id"]

        # Upload updated documents for renewal
        document_file = BytesIO(b"updated_document_data")
        await async_client.post(
            f"/api/v1/verification/{renewal_id}/upload-document",
            files={"file": ("cedula_updated.jpg", document_file, "image/jpeg")},
            data={"document_type": "front"},
            headers={"Authorization": f"Bearer {test_user_token}"},
        )

        # Verify renewal is processed
        await asyncio.sleep(2)

        renewal_status_response = await async_client.get(
            f"/api/v1/verification/{renewal_id}/status",
            headers={"Authorization": f"Bearer {test_user_token}"},
        )

        renewal_data = renewal_status_response.json()
        assert renewal_data["verification_status"] in ["processing", "approved"]
        assert renewal_data["is_renewal"] is True

    async def test_verification_analytics_and_reporting(
        self,
        async_client: AsyncClient,
        db_session: AsyncSession,
        test_property_owner_token: str,  # Admin token
    ):
        """Test verification analytics and reporting"""

        # Get verification analytics
        analytics_response = await async_client.get(
            "/api/v1/admin/verification/analytics",
            params={"date_from": "2024-01-01", "date_to": "2024-12-31"},
            headers={"Authorization": f"Bearer {test_property_owner_token}"},
        )
        assert analytics_response.status_code == 200

        analytics = analytics_response.json()
        assert "total_verifications" in analytics
        assert "approval_rate" in analytics
        assert "average_processing_time" in analytics
        assert "fraud_detection_rate" in analytics

        # Get verification trends
        trends_response = await async_client.get(
            "/api/v1/admin/verification/trends",
            params={"period": "monthly"},
            headers={"Authorization": f"Bearer {test_property_owner_token}"},
        )
        assert trends_response.status_code == 200

        trends = trends_response.json()
        assert "monthly_trends" in trends
        assert len(trends["monthly_trends"]) > 0

        # Export verification report
        export_response = await async_client.post(
            "/api/v1/admin/verification/export",
            json={
                "format": "csv",
                "date_from": "2024-01-01",
                "date_to": "2024-12-31",
                "include_fields": ["user_id", "status", "created_at", "verified_at"],
            },
            headers={"Authorization": f"Bearer {test_property_owner_token}"},
        )
        assert export_response.status_code == 200

        export_data = export_response.json()
        assert "download_url" in export_data
        assert "expires_at" in export_data


@pytest.mark.asyncio
class TestVerificationPerformance:
    """Test verification system performance"""

    async def test_concurrent_verification_processing(
        self, async_client: AsyncClient, db_session: AsyncSession, performance_monitor
    ):
        """Test system handles concurrent verification requests"""

        # Create multiple verification requests concurrently
        tasks = []
        for i in range(10):
            # Create test user token for each request
            user_data = {
                "email": f"testuser{i}@example.com",
                "password": "TestPassword123!",
                "full_name": f"Test User {i}",
                "phone": f"+1809123456{i}",
            }

            task = async_client.post("/api/v1/auth/register", json=user_data)
            tasks.append(task)

        # Register all users
        registration_responses = await asyncio.gather(*tasks)

        # Start verification for all users
        verification_tasks = []
        for i, response in enumerate(registration_responses):
            if response.status_code == 201:
                # Login to get token
                login_response = await async_client.post(
                    "/api/v1/auth/login",
                    json={
                        "email": f"testuser{i}@example.com",
                        "password": "TestPassword123!",
                    },
                )

                if login_response.status_code == 200:
                    token = login_response.json()["access_token"]

                    verification_task = async_client.post(
                        "/api/v1/verification/start",
                        json={
                            "verification_type": "cedula",
                            "document_number": f"0011234567{i}",
                        },
                        headers={"Authorization": f"Bearer {token}"},
                    )
                    verification_tasks.append(verification_task)

        performance_monitor.start()

        # Execute all verification requests
        verification_responses = await asyncio.gather(*verification_tasks)

        performance_monitor.stop()

        # Verify all requests were processed successfully
        successful_verifications = [
            r for r in verification_responses if r.status_code == 201
        ]
        assert len(successful_verifications) >= 8  # Allow for some failures

        # Should complete within reasonable time
        performance_monitor.assert_performance(max_time=10.0)

    async def test_document_processing_performance(
        self,
        async_client: AsyncClient,
        db_session: AsyncSession,
        test_user_token: str,
        performance_monitor,
    ):
        """Test document processing performance with large files"""

        # Create large document file (simulate high-resolution image)
        large_document = BytesIO(b"x" * (5 * 1024 * 1024))  # 5MB file
        large_document.name = "large_cedula.jpg"

        # Start verification
        verification_response = await async_client.post(
            "/api/v1/verification/start",
            json={"verification_type": "cedula", "document_number": "00112345678"},
            headers={"Authorization": f"Bearer {test_user_token}"},
        )
        verification_id = verification_response.json()["id"]

        performance_monitor.start()

        # Upload large document
        upload_response = await async_client.post(
            f"/api/v1/verification/{verification_id}/upload-document",
            files={"file": ("large_cedula.jpg", large_document, "image/jpeg")},
            data={"document_type": "front"},
            headers={"Authorization": f"Bearer {test_user_token}"},
        )

        performance_monitor.stop()

        # Should handle large files within reasonable time
        performance_monitor.assert_performance(max_time=30.0)

        # Verify upload was successful or properly rejected
        assert upload_response.status_code in [200, 413]  # Success or file too large
