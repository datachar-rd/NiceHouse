"""
Integration tests for Dominican cédula verification system.
Tests the complete flow from cédula validation to face matching and decision logic.
"""

from unittest.mock import AsyncMock, Mock, patch
from uuid import uuid4

import pytest

from app.services.cedula_validation_service import validate_dominican_cedula
from app.services.document_processing_tasks import process_comprehensive_verification
from app.services.verification_service import (
    DominicanVerificationService,
    VerificationDecision,
    VerificationInput,
)


class TestVerificationIntegration:
    """Integration tests for verification system."""

    @pytest.mark.asyncio
    async def test_complete_verification_flow_success(self):
        """Test complete verification flow with successful outcome."""

        # Test data
        verification_input = VerificationInput(
            verification_id=uuid4(),
            cedula_number="00112345670",  # Valid format
            document_front_url="https://s3.amazonaws.com/bucket/doc.jpg",
            selfie_url="https://s3.amazonaws.com/bucket/selfie.jpg",
            extracted_ocr_data={
                "cedula_number": "001-1234567-0",
                "name": "JUAN CARLOS PEREZ",
                "birth_date": "1985-03-15",
                "nationality": "Dominicana",
                "confidence": 0.95,
            },
        )

        service = DominicanVerificationService()

        # Mock S3 service for image downloads
        with patch("app.services.verification_service.S3Service") as mock_s3_class:
            mock_s3 = Mock()
            mock_s3.download_file.return_value = b"fake_image_data"
            mock_s3_class.return_value = mock_s3

            # Mock face matching to return success
            with patch(
                "app.services.verification_service.compare_faces",
                new_callable=AsyncMock,
            ) as mock_face:
                mock_face.return_value = {
                    "success": True,
                    "is_match": True,
                    "similarity_score": 0.92,
                    "confidence": 0.95,
                }

                # Mock selfie quality validation
                with patch(
                    "app.services.verification_service.validate_selfie_quality",
                    new_callable=AsyncMock,
                ) as mock_quality:
                    mock_quality.return_value = {
                        "success": True,
                        "face_detected": True,
                        "quality_score": 0.9,
                        "issues": [],
                        "recommendations": [],
                    }

                    # Mock liveness detection
                    with patch(
                        "app.services.verification_service.process_liveness_detection",
                        new_callable=AsyncMock,
                    ) as mock_liveness:
                        mock_liveness.return_value = {
                            "success": True,
                            "is_live": True,
                            "liveness_score": 0.85,
                            "issues": [],
                        }

                        # Process verification
                        result = await service.process_verification(verification_input)

                        # Assertions
                        assert result.overall_score > 0.8
                        assert result.decision == VerificationDecision.APPROVED
                        assert result.confidence_level in ["high", "very_high"]
                        assert len(result.issues) == 0

                        # Check component scores
                        assert result.cedula_validation_score > 0.8
                        assert result.ocr_consistency_score > 0.8
                        assert result.face_matching_score > 0.8
                        assert result.document_quality_score > 0.8
                        assert result.liveness_score > 0.8

    @pytest.mark.asyncio
    async def test_verification_with_invalid_cedula(self):
        """Test verification with invalid cédula number."""

        verification_input = VerificationInput(
            verification_id=uuid4(),
            cedula_number="12345678901",  # Invalid format
            document_front_url="https://s3.amazonaws.com/bucket/doc.jpg",
            selfie_url="https://s3.amazonaws.com/bucket/selfie.jpg",
        )

        service = DominicanVerificationService()

        # Mock other services to return neutral results
        with patch("app.services.verification_service.S3Service") as mock_s3_class:
            mock_s3 = Mock()
            mock_s3.download_file.return_value = b"fake_image_data"
            mock_s3_class.return_value = mock_s3

            with patch(
                "app.services.verification_service.compare_faces",
                new_callable=AsyncMock,
            ) as mock_face:
                mock_face.return_value = {
                    "success": True,
                    "is_match": False,
                    "similarity_score": 0.5,
                    "confidence": 0.8,
                }

                with patch(
                    "app.services.verification_service.validate_selfie_quality",
                    new_callable=AsyncMock,
                ) as mock_quality:
                    mock_quality.return_value = {
                        "success": True,
                        "quality_score": 0.7,
                        "issues": [],
                        "recommendations": [],
                    }

                    with patch(
                        "app.services.verification_service.process_liveness_detection",
                        new_callable=AsyncMock,
                    ) as mock_liveness:
                        mock_liveness.return_value = {
                            "success": True,
                            "liveness_score": 0.7,
                            "issues": [],
                        }

                        result = await service.process_verification(verification_input)

                        # Should fail due to invalid cédula
                        assert result.overall_score < 0.7
                        assert result.decision in [
                            VerificationDecision.REJECTED,
                            VerificationDecision.REQUIRES_MANUAL_REVIEW,
                        ]
                        assert len(result.issues) > 0
                        assert any("format" in issue.lower() for issue in result.issues)

    @pytest.mark.asyncio
    async def test_verification_with_face_mismatch(self):
        """Test verification with face matching failure."""

        verification_input = VerificationInput(
            verification_id=uuid4(),
            cedula_number="00112345670",  # Valid cédula
            document_front_url="https://s3.amazonaws.com/bucket/doc.jpg",
            selfie_url="https://s3.amazonaws.com/bucket/selfie.jpg",
            extracted_ocr_data={
                "cedula_number": "001-1234567-0",
                "name": "JUAN PEREZ",
                "confidence": 0.9,
            },
        )

        service = DominicanVerificationService()

        with patch("app.services.verification_service.S3Service") as mock_s3_class:
            mock_s3 = Mock()
            mock_s3.download_file.return_value = b"fake_image_data"
            mock_s3_class.return_value = mock_s3

            # Mock face matching to return failure
            with patch(
                "app.services.verification_service.compare_faces",
                new_callable=AsyncMock,
            ) as mock_face:
                mock_face.return_value = {
                    "success": True,
                    "is_match": False,
                    "similarity_score": 0.3,  # Low similarity
                    "confidence": 0.8,
                }

                with patch(
                    "app.services.verification_service.validate_selfie_quality",
                    new_callable=AsyncMock,
                ) as mock_quality:
                    mock_quality.return_value = {
                        "success": True,
                        "quality_score": 0.8,
                        "issues": [],
                        "recommendations": [],
                    }

                    with patch(
                        "app.services.verification_service.process_liveness_detection",
                        new_callable=AsyncMock,
                    ) as mock_liveness:
                        mock_liveness.return_value = {
                            "success": True,
                            "liveness_score": 0.8,
                            "issues": [],
                        }

                        result = await service.process_verification(verification_input)

                        # Should fail due to face mismatch
                        assert result.face_matching_score < 0.5
                        assert result.decision in [
                            VerificationDecision.REJECTED,
                            VerificationDecision.REQUIRES_MANUAL_REVIEW,
                        ]
                        assert any("face" in issue.lower() for issue in result.issues)

    def test_cedula_validation_real_examples(self):
        """Test cédula validation with real Dominican examples."""

        # Test valid province codes
        valid_examples = [
            "00112345670",  # Distrito Nacional
            "02512345671",  # Santiago
            "03212345672",  # Santo Domingo
        ]

        for cedula in valid_examples:
            result = validate_dominican_cedula(cedula)

            # Should have valid format and province
            assert result.format_valid is True
            assert result.details.get("province") is not None
            assert result.validation_score > 0.5

    def test_cedula_validation_edge_cases(self):
        """Test cédula validation edge cases."""

        invalid_examples = [
            "",  # Empty
            "123",  # Too short
            "12345678901234",  # Too long
            "00000000000",  # All zeros
            "11111111111",  # All same digit
            "99912345678",  # Invalid province
            "abc12345678",  # Contains letters
        ]

        for cedula in invalid_examples:
            result = validate_dominican_cedula(cedula)
            assert result.is_valid is False
            assert len(result.issues) > 0

    @pytest.mark.asyncio
    async def test_verification_scoring_weights(self):
        """Test that verification scoring weights work correctly."""

        service = DominicanVerificationService()

        # Test with perfect scores
        perfect_scores = {
            "cedula_validation": 1.0,
            "ocr_consistency": 1.0,
            "face_matching": 1.0,
            "document_quality": 1.0,
            "liveness_detection": 1.0,
        }

        overall_score = service._calculate_overall_score(perfect_scores)
        assert overall_score == 1.0

        # Test with weighted scores
        weighted_scores = {
            "cedula_validation": 0.8,  # 25% weight
            "ocr_consistency": 0.9,  # 25% weight
            "face_matching": 0.7,  # 30% weight (most important)
            "document_quality": 0.6,  # 15% weight
            "liveness_detection": 0.5,  # 5% weight (least important)
        }

        expected = (
            (0.8 * 0.25) + (0.9 * 0.25) + (0.7 * 0.30) + (0.6 * 0.15) + (0.5 * 0.05)
        )
        actual = service._calculate_overall_score(weighted_scores)

        assert abs(actual - expected) < 0.001

        # Face matching should have the most impact
        low_face_scores = weighted_scores.copy()
        low_face_scores["face_matching"] = 0.1

        low_face_overall = service._calculate_overall_score(low_face_scores)
        assert low_face_overall < actual  # Should be significantly lower

    def test_decision_thresholds(self):
        """Test verification decision thresholds."""

        service = DominicanVerificationService()

        # Test approval threshold
        decision = service._make_verification_decision(0.9, [], {})
        assert decision == VerificationDecision.APPROVED

        # Test review threshold
        decision = service._make_verification_decision(0.75, [], {})
        assert decision == VerificationDecision.UNDER_REVIEW

        # Test manual review threshold
        decision = service._make_verification_decision(0.65, [], {})
        assert decision == VerificationDecision.REQUIRES_MANUAL_REVIEW

        # Test rejection threshold
        decision = service._make_verification_decision(0.3, [], {})
        assert decision == VerificationDecision.REJECTED

        # Test critical issue override
        decision = service._make_verification_decision(
            0.9, ["Face matching failed"], {}
        )
        assert decision == VerificationDecision.REQUIRES_MANUAL_REVIEW


if __name__ == "__main__":
    pytest.main([__file__])
