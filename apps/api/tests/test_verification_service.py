"""
Tests for comprehensive verification service.
"""

from datetime import datetime
from unittest.mock import AsyncMock, Mock, patch
from uuid import uuid4

import pytest

from app.services.cedula_validation_service import CedulaValidationResult
from app.services.verification_service import (
    DominicanVerificationService,
    VerificationDecision,
    VerificationInput,
    VerificationScore,
    generate_verification_report,
    process_complete_verification,
)


class TestDominicanVerificationService:
    """Test Dominican verification service."""

    @pytest.fixture
    def service(self):
        """Create service instance."""
        return DominicanVerificationService()

    @pytest.fixture
    def sample_verification_input(self):
        """Create sample verification input."""
        return VerificationInput(
            verification_id=uuid4(),
            cedula_number="00112345678",
            document_front_url="https://s3.amazonaws.com/bucket/doc_front.jpg",
            document_back_url="https://s3.amazonaws.com/bucket/doc_back.jpg",
            selfie_url="https://s3.amazonaws.com/bucket/selfie.jpg",
            extracted_ocr_data={
                "cedula_number": "001-1234567-8",
                "name": "JUAN CARLOS PEREZ",
                "birth_date": "1985-03-15",
                "nationality": "Dominicana",
                "confidence": 0.95,
            },
        )

    @pytest.fixture
    def mock_cedula_validation_result(self):
        """Mock cédula validation result."""
        return CedulaValidationResult(
            is_valid=True,
            cedula_number="00112345678",
            formatted_cedula="001-1234567-8",
            check_digit_valid=True,
            format_valid=True,
            expected_check_digit="8",
            actual_check_digit="8",
            validation_score=1.0,
            issues=[],
            details={
                "province": {"code": "001", "name": "Distrito Nacional"},
                "format_valid": True,
                "check_digit_validation": {"valid": True},
            },
        )

    @pytest.mark.asyncio
    async def test_validate_cedula_format_valid(
        self, service, mock_cedula_validation_result
    ):
        """Test cédula format validation with valid cédula."""

        with patch(
            "app.services.verification_service.validate_dominican_cedula"
        ) as mock_validate:
            mock_validate.return_value = mock_cedula_validation_result

            result = await service._validate_cedula_format("00112345678")

            assert result["score"] == 1.0
            assert len(result["issues"]) == 0
            assert result["details"]["is_valid"] is True
            assert result["details"]["formatted_cedula"] == "001-1234567-8"

    @pytest.mark.asyncio
    async def test_validate_cedula_format_invalid(self, service):
        """Test cédula format validation with invalid cédula."""

        invalid_result = CedulaValidationResult(
            is_valid=False,
            cedula_number="12345678901",
            formatted_cedula="12345678901",
            check_digit_valid=False,
            format_valid=False,
            expected_check_digit="5",
            actual_check_digit="1",
            validation_score=0.2,
            issues=["Invalid cédula format", "Invalid check digit"],
            details={"format_valid": False},
        )

        with patch(
            "app.services.verification_service.validate_dominican_cedula"
        ) as mock_validate:
            mock_validate.return_value = invalid_result

            result = await service._validate_cedula_format("12345678901")

            assert result["score"] == 0.2
            assert len(result["issues"]) == 2
            assert "Invalid cédula format" in result["issues"]
            assert result["details"]["is_valid"] is False

    @pytest.mark.asyncio
    async def test_validate_ocr_consistency_consistent(self, service):
        """Test OCR consistency validation with consistent data."""

        extracted_data = {
            "cedula_number": "001-1234567-8",
            "name": "JUAN CARLOS PEREZ",
            "birth_date": "1985-03-15",
            "confidence": 0.95,
        }

        with patch(
            "app.services.verification_service.validate_cedula_against_ocr_data"
        ) as mock_validate:
            mock_validate.return_value = {
                "consistent": True,
                "confidence_score": 0.95,
                "issues": [],
                "checks_performed": ["cedula_number_match", "name_format"],
            }

            with patch(
                "app.services.verification_service.match_cedula_data"
            ) as mock_match:
                mock_match.return_value = {
                    "match_score": 1.0,
                    "confidence": "high",
                    "matches": {"cedula_number": True},
                }

                result = await service._validate_ocr_consistency(
                    "00112345678", extracted_data
                )

                assert result["score"] > 0.9
                assert len(result["issues"]) == 0
                assert result["details"]["consistency_result"]["consistent"] is True

    @pytest.mark.asyncio
    async def test_validate_ocr_consistency_inconsistent(self, service):
        """Test OCR consistency validation with inconsistent data."""

        extracted_data = {
            "cedula_number": "002-1234567-9",  # Different cédula
            "name": "DIFFERENT NAME",
            "confidence": 0.8,
        }

        with patch(
            "app.services.verification_service.validate_cedula_against_ocr_data"
        ) as mock_validate:
            mock_validate.return_value = {
                "consistent": False,
                "confidence_score": 0.3,
                "issues": ["Cédula number mismatch"],
                "checks_performed": ["cedula_number_match"],
            }

            with patch(
                "app.services.verification_service.match_cedula_data"
            ) as mock_match:
                mock_match.return_value = {
                    "match_score": 0.2,
                    "confidence": "low",
                    "discrepancies": {"cedula_number": {"similarity": 0.2}},
                }

                result = await service._validate_ocr_consistency(
                    "00112345678", extracted_data
                )

                assert result["score"] < 0.5
                assert len(result["issues"]) > 0
                assert "mismatch" in result["issues"][0].lower()

    @pytest.mark.asyncio
    async def test_perform_face_matching_success(self, service):
        """Test successful face matching."""

        mock_face_result = {
            "success": True,
            "is_match": True,
            "similarity_score": 0.92,
            "confidence": 0.95,
            "face_detected_in_document": True,
            "face_detected_in_selfie": True,
        }

        with patch(
            "app.services.verification_service.compare_faces", new_callable=AsyncMock
        ) as mock_compare:
            mock_compare.return_value = mock_face_result

            with patch("app.services.verification_service.S3Service") as mock_s3_class:
                mock_s3 = Mock()
                mock_s3.download_file.return_value = b"fake_image_data"
                mock_s3_class.return_value = mock_s3

                result = await service._perform_face_matching(
                    "selfie.jpg", "document.jpg"
                )

                assert result["score"] > 0.9
                assert len(result["issues"]) == 0
                assert result["details"]["is_match"] is True

    @pytest.mark.asyncio
    async def test_perform_face_matching_no_match(self, service):
        """Test face matching with no match."""

        mock_face_result = {
            "success": True,
            "is_match": False,
            "similarity_score": 0.45,
            "confidence": 0.8,
            "face_detected_in_document": True,
            "face_detected_in_selfie": True,
        }

        with patch(
            "app.services.verification_service.compare_faces", new_callable=AsyncMock
        ) as mock_compare:
            mock_compare.return_value = mock_face_result

            with patch("app.services.verification_service.S3Service") as mock_s3_class:
                mock_s3 = Mock()
                mock_s3.download_file.return_value = b"fake_image_data"
                mock_s3_class.return_value = mock_s3

                result = await service._perform_face_matching(
                    "selfie.jpg", "document.jpg"
                )

                assert result["score"] < 0.5
                assert len(result["issues"]) > 0
                assert "does not match" in result["issues"][0]

    @pytest.mark.asyncio
    async def test_assess_document_quality_good(self, service):
        """Test document quality assessment with good quality."""

        mock_selfie_quality = {
            "success": True,
            "face_detected": True,
            "quality_score": 0.9,
            "issues": [],
            "recommendations": [],
        }

        with patch(
            "app.services.verification_service.validate_selfie_quality",
            new_callable=AsyncMock,
        ) as mock_quality:
            mock_quality.return_value = mock_selfie_quality

            with patch("app.services.verification_service.S3Service") as mock_s3_class:
                mock_s3 = Mock()
                mock_s3.download_file.return_value = b"fake_image_data"
                mock_s3_class.return_value = mock_s3

                result = await service._assess_document_quality(
                    "document.jpg", "selfie.jpg"
                )

                assert result["score"] > 0.8
                assert len(result["issues"]) == 0

    @pytest.mark.asyncio
    async def test_assess_document_quality_poor(self, service):
        """Test document quality assessment with poor quality."""

        mock_selfie_quality = {
            "success": True,
            "face_detected": True,
            "quality_score": 0.3,
            "issues": ["Poor lighting", "Image not sharp enough"],
            "recommendations": ["Use better lighting", "Hold camera steady"],
        }

        with patch(
            "app.services.verification_service.validate_selfie_quality",
            new_callable=AsyncMock,
        ) as mock_quality:
            mock_quality.return_value = mock_selfie_quality

            with patch("app.services.verification_service.S3Service") as mock_s3_class:
                mock_s3 = Mock()
                mock_s3.download_file.return_value = b"fake_image_data"
                mock_s3_class.return_value = mock_s3

                result = await service._assess_document_quality(
                    "document.jpg", "selfie.jpg"
                )

                assert result["score"] < 0.5
                assert len(result["issues"]) > 0
                assert "Poor lighting" in result["issues"]

    @pytest.mark.asyncio
    async def test_detect_liveness_live(self, service):
        """Test liveness detection with live selfie."""

        mock_liveness_result = {
            "success": True,
            "is_live": True,
            "liveness_score": 0.85,
            "confidence": 0.9,
            "issues": [],
        }

        with patch(
            "app.services.verification_service.process_liveness_detection",
            new_callable=AsyncMock,
        ) as mock_liveness:
            mock_liveness.return_value = mock_liveness_result

            with patch("app.services.verification_service.S3Service") as mock_s3_class:
                mock_s3 = Mock()
                mock_s3.download_file.return_value = b"fake_image_data"
                mock_s3_class.return_value = mock_s3

                result = await service._detect_liveness("selfie.jpg")

                assert result["score"] == 0.85
                assert len(result["issues"]) == 0

    @pytest.mark.asyncio
    async def test_detect_liveness_not_live(self, service):
        """Test liveness detection with non-live selfie."""

        mock_liveness_result = {
            "success": True,
            "is_live": False,
            "liveness_score": 0.4,
            "confidence": 0.7,
            "issues": ["Uniform lighting detected", "Very static pose"],
        }

        with patch(
            "app.services.verification_service.process_liveness_detection",
            new_callable=AsyncMock,
        ) as mock_liveness:
            mock_liveness.return_value = mock_liveness_result

            with patch("app.services.verification_service.S3Service") as mock_s3_class:
                mock_s3 = Mock()
                mock_s3.download_file.return_value = b"fake_image_data"
                mock_s3_class.return_value = mock_s3

                result = await service._detect_liveness("selfie.jpg")

                assert result["score"] == 0.4
                assert len(result["issues"]) > 0
                assert "Take a live selfie" in result["recommendations"][0]

    def test_calculate_overall_score(self, service):
        """Test overall score calculation."""

        scores = {
            "cedula_validation": 1.0,
            "ocr_consistency": 0.9,
            "face_matching": 0.85,
            "document_quality": 0.8,
            "liveness_detection": 0.75,
        }

        overall_score = service._calculate_overall_score(scores)

        # Expected: 1.0*0.25 + 0.9*0.25 + 0.85*0.30 + 0.8*0.15 + 0.75*0.05
        expected = 0.25 + 0.225 + 0.255 + 0.12 + 0.0375

        assert abs(overall_score - expected) < 0.001

    def test_make_verification_decision_approved(self, service):
        """Test verification decision for approval."""

        decision = service._make_verification_decision(0.9, [], {})
        assert decision == VerificationDecision.APPROVED

    def test_make_verification_decision_under_review(self, service):
        """Test verification decision for review."""

        decision = service._make_verification_decision(0.75, ["Minor issue"], {})
        assert decision == VerificationDecision.UNDER_REVIEW

    def test_make_verification_decision_manual_review(self, service):
        """Test verification decision for manual review."""

        decision = service._make_verification_decision(
            0.65, ["Face matching failed"], {}
        )
        assert decision == VerificationDecision.REQUIRES_MANUAL_REVIEW

    def test_make_verification_decision_rejected(self, service):
        """Test verification decision for rejection."""

        decision = service._make_verification_decision(0.3, ["Multiple failures"], {})
        assert decision == VerificationDecision.REJECTED

    def test_determine_confidence_level(self, service):
        """Test confidence level determination."""

        # Very high confidence
        scores = {"a": 0.95, "b": 0.93, "c": 0.97, "d": 0.94, "e": 0.96}
        confidence = service._determine_confidence_level(0.95, scores)
        assert confidence == "very_high"

        # High confidence
        scores = {"a": 0.85, "b": 0.80, "c": 0.88, "d": 0.82, "e": 0.86}
        confidence = service._determine_confidence_level(0.84, scores)
        assert confidence == "high"

        # Medium confidence
        scores = {"a": 0.70, "b": 0.65, "c": 0.75, "d": 0.60, "e": 0.68}
        confidence = service._determine_confidence_level(0.68, scores)
        assert confidence == "medium"

        # Low confidence
        scores = {"a": 0.50, "b": 0.45, "c": 0.55, "d": 0.40, "e": 0.48}
        confidence = service._determine_confidence_level(0.48, scores)
        assert confidence == "low"

        # Very low confidence
        scores = {"a": 0.30, "b": 0.25, "c": 0.35, "d": 0.20, "e": 0.28}
        confidence = service._determine_confidence_level(0.28, scores)
        assert confidence == "very_low"

    @pytest.mark.asyncio
    async def test_process_verification_complete_success(
        self, service, sample_verification_input
    ):
        """Test complete verification processing with successful outcome."""

        # Mock all validation methods
        with patch.object(
            service, "_validate_cedula_format", new_callable=AsyncMock
        ) as mock_cedula:
            mock_cedula.return_value = {
                "score": 1.0,
                "issues": [],
                "recommendations": [],
                "details": {},
            }

            with patch.object(
                service, "_validate_ocr_consistency", new_callable=AsyncMock
            ) as mock_ocr:
                mock_ocr.return_value = {
                    "score": 0.95,
                    "issues": [],
                    "recommendations": [],
                    "details": {},
                }

                with patch.object(
                    service, "_perform_face_matching", new_callable=AsyncMock
                ) as mock_face:
                    mock_face.return_value = {
                        "score": 0.9,
                        "issues": [],
                        "recommendations": [],
                        "details": {},
                    }

                    with patch.object(
                        service, "_assess_document_quality", new_callable=AsyncMock
                    ) as mock_quality:
                        mock_quality.return_value = {
                            "score": 0.85,
                            "issues": [],
                            "recommendations": [],
                            "details": {},
                        }

                        with patch.object(
                            service, "_detect_liveness", new_callable=AsyncMock
                        ) as mock_liveness:
                            mock_liveness.return_value = {
                                "score": 0.8,
                                "issues": [],
                                "recommendations": [],
                                "details": {},
                            }

                            result = await service.process_verification(
                                sample_verification_input
                            )

                            assert isinstance(result, VerificationScore)
                            assert result.overall_score > 0.85
                            assert result.decision == VerificationDecision.APPROVED
                            assert result.confidence_level in ["high", "very_high"]
                            assert len(result.issues) == 0

    @pytest.mark.asyncio
    async def test_process_verification_with_issues(
        self, service, sample_verification_input
    ):
        """Test verification processing with some issues."""

        # Mock validation methods with some issues
        with patch.object(
            service, "_validate_cedula_format", new_callable=AsyncMock
        ) as mock_cedula:
            mock_cedula.return_value = {
                "score": 0.8,
                "issues": ["Minor format issue"],
                "recommendations": [],
                "details": {},
            }

            with patch.object(
                service, "_validate_ocr_consistency", new_callable=AsyncMock
            ) as mock_ocr:
                mock_ocr.return_value = {
                    "score": 0.7,
                    "issues": ["OCR confidence low"],
                    "recommendations": [],
                    "details": {},
                }

                with patch.object(
                    service, "_perform_face_matching", new_callable=AsyncMock
                ) as mock_face:
                    mock_face.return_value = {
                        "score": 0.6,
                        "issues": ["Low similarity"],
                        "recommendations": [],
                        "details": {},
                    }

                    with patch.object(
                        service, "_assess_document_quality", new_callable=AsyncMock
                    ) as mock_quality:
                        mock_quality.return_value = {
                            "score": 0.7,
                            "issues": ["Poor lighting"],
                            "recommendations": [],
                            "details": {},
                        }

                        with patch.object(
                            service, "_detect_liveness", new_callable=AsyncMock
                        ) as mock_liveness:
                            mock_liveness.return_value = {
                                "score": 0.6,
                                "issues": ["Static pose"],
                                "recommendations": [],
                                "details": {},
                            }

                            result = await service.process_verification(
                                sample_verification_input
                            )

                            assert isinstance(result, VerificationScore)
                            assert result.overall_score < 0.8
                            assert result.decision in [
                                VerificationDecision.UNDER_REVIEW,
                                VerificationDecision.REQUIRES_MANUAL_REVIEW,
                            ]
                            assert len(result.issues) > 0

    @pytest.mark.asyncio
    async def test_process_verification_failure(
        self, service, sample_verification_input
    ):
        """Test verification processing with critical failure."""

        # Mock a critical failure
        with patch.object(
            service, "_validate_cedula_format", new_callable=AsyncMock
        ) as mock_cedula:
            mock_cedula.side_effect = Exception("Critical validation error")

            result = await service.process_verification(sample_verification_input)

            assert isinstance(result, VerificationScore)
            assert result.overall_score == 0.0
            assert result.decision == VerificationDecision.REQUIRES_MANUAL_REVIEW
            assert "Processing failed" in result.issues[0]

    @pytest.mark.asyncio
    async def test_generate_verification_report(
        self, service, sample_verification_input
    ):
        """Test verification report generation."""

        verification_score = VerificationScore(
            overall_score=0.85,
            cedula_validation_score=0.9,
            ocr_consistency_score=0.8,
            face_matching_score=0.85,
            document_quality_score=0.8,
            liveness_score=0.75,
            confidence_level="high",
            decision=VerificationDecision.APPROVED,
            issues=[],
            recommendations=[],
            details={},
        )

        report = await service.generate_verification_report(
            verification_score, sample_verification_input
        )

        assert report["verification_id"] == str(
            sample_verification_input.verification_id
        )
        assert report["overall_assessment"]["score"] == 0.85
        assert report["overall_assessment"]["decision"] == "approved"
        assert report["overall_assessment"]["confidence"] == "high"
        assert "component_scores" in report
        assert "decision_rationale" in report

    def test_generate_decision_rationale(self, service):
        """Test decision rationale generation."""

        # Test approved rationale
        score = VerificationScore(
            overall_score=0.9,
            cedula_validation_score=0.9,
            ocr_consistency_score=0.9,
            face_matching_score=0.9,
            document_quality_score=0.9,
            liveness_score=0.9,
            confidence_level="high",
            decision=VerificationDecision.APPROVED,
            issues=[],
            recommendations=[],
            details={},
        )
        rationale = service._generate_decision_rationale(score)
        assert "approved with high confidence" in rationale.lower()

        # Test rejected rationale
        score.overall_score = 0.3
        score.decision = VerificationDecision.REJECTED
        rationale = service._generate_decision_rationale(score)
        assert "rejected" in rationale.lower()
        assert "validation failures" in rationale.lower()


class TestConvenienceFunctions:
    """Test convenience functions."""

    @pytest.mark.asyncio
    async def test_process_complete_verification(self):
        """Test process_complete_verification function."""

        verification_input = VerificationInput(
            verification_id=uuid4(),
            cedula_number="00112345678",
            document_front_url="doc.jpg",
            selfie_url="selfie.jpg",
        )

        with patch(
            "app.services.verification_service.verification_service"
        ) as mock_service:
            mock_service.process_verification = AsyncMock()
            mock_service.process_verification.return_value = Mock(
                spec=VerificationScore
            )

            result = await process_complete_verification(verification_input)

            mock_service.process_verification.assert_called_once_with(
                verification_input
            )
            assert result is not None

    @pytest.mark.asyncio
    async def test_generate_verification_report_function(self):
        """Test generate_verification_report function."""

        verification_score = Mock(spec=VerificationScore)
        verification_input = Mock(spec=VerificationInput)

        with patch(
            "app.services.verification_service.verification_service"
        ) as mock_service:
            mock_service.generate_verification_report = AsyncMock()
            mock_service.generate_verification_report.return_value = {"report": "data"}

            result = await generate_verification_report(
                verification_score, verification_input
            )

            mock_service.generate_verification_report.assert_called_once_with(
                verification_score, verification_input
            )
            assert result == {"report": "data"}


class TestRealWorldScenarios:
    """Test real-world verification scenarios."""

    @pytest.fixture
    def service(self):
        return DominicanVerificationService()

    @pytest.mark.asyncio
    async def test_perfect_verification_scenario(self, service):
        """Test perfect verification scenario."""

        verification_input = VerificationInput(
            verification_id=uuid4(),
            cedula_number="00112345678",
            document_front_url="perfect_doc.jpg",
            selfie_url="perfect_selfie.jpg",
            extracted_ocr_data={
                "cedula_number": "001-1234567-8",
                "name": "JUAN CARLOS PEREZ RODRIGUEZ",
                "birth_date": "1985-03-15",
                "nationality": "Dominicana",
                "confidence": 0.98,
            },
        )

        # Mock perfect results for all components
        with patch.object(
            service, "_validate_cedula_format", new_callable=AsyncMock
        ) as mock_cedula:
            mock_cedula.return_value = {
                "score": 1.0,
                "issues": [],
                "recommendations": [],
                "details": {"is_valid": True},
            }

            with patch.object(
                service, "_validate_ocr_consistency", new_callable=AsyncMock
            ) as mock_ocr:
                mock_ocr.return_value = {
                    "score": 0.98,
                    "issues": [],
                    "recommendations": [],
                    "details": {},
                }

                with patch.object(
                    service, "_perform_face_matching", new_callable=AsyncMock
                ) as mock_face:
                    mock_face.return_value = {
                        "score": 0.95,
                        "issues": [],
                        "recommendations": [],
                        "details": {},
                    }

                    with patch.object(
                        service, "_assess_document_quality", new_callable=AsyncMock
                    ) as mock_quality:
                        mock_quality.return_value = {
                            "score": 0.92,
                            "issues": [],
                            "recommendations": [],
                            "details": {},
                        }

                        with patch.object(
                            service, "_detect_liveness", new_callable=AsyncMock
                        ) as mock_liveness:
                            mock_liveness.return_value = {
                                "score": 0.88,
                                "issues": [],
                                "recommendations": [],
                                "details": {},
                            }

                            result = await service.process_verification(
                                verification_input
                            )

                            assert result.overall_score > 0.9
                            assert result.decision == VerificationDecision.APPROVED
                            assert result.confidence_level in ["very_high", "high"]
                            assert len(result.issues) == 0

    @pytest.mark.asyncio
    async def test_borderline_verification_scenario(self, service):
        """Test borderline verification scenario."""

        verification_input = VerificationInput(
            verification_id=uuid4(),
            cedula_number="00112345678",
            document_front_url="borderline_doc.jpg",
            selfie_url="borderline_selfie.jpg",
            extracted_ocr_data={
                "cedula_number": "001-1234567-8",
                "name": "JUAN PEREZ",  # Shorter name
                "birth_date": "1985-03-15",
                "confidence": 0.75,  # Lower confidence
            },
        )

        # Mock borderline results
        with patch.object(
            service, "_validate_cedula_format", new_callable=AsyncMock
        ) as mock_cedula:
            mock_cedula.return_value = {
                "score": 0.85,
                "issues": [],
                "recommendations": [],
                "details": {},
            }

            with patch.object(
                service, "_validate_ocr_consistency", new_callable=AsyncMock
            ) as mock_ocr:
                mock_ocr.return_value = {
                    "score": 0.72,
                    "issues": ["Lower OCR confidence"],
                    "recommendations": [],
                    "details": {},
                }

                with patch.object(
                    service, "_perform_face_matching", new_callable=AsyncMock
                ) as mock_face:
                    mock_face.return_value = {
                        "score": 0.78,
                        "issues": [],
                        "recommendations": [],
                        "details": {},
                    }

                    with patch.object(
                        service, "_assess_document_quality", new_callable=AsyncMock
                    ) as mock_quality:
                        mock_quality.return_value = {
                            "score": 0.68,
                            "issues": ["Lighting could be better"],
                            "recommendations": [],
                            "details": {},
                        }

                        with patch.object(
                            service, "_detect_liveness", new_callable=AsyncMock
                        ) as mock_liveness:
                            mock_liveness.return_value = {
                                "score": 0.75,
                                "issues": [],
                                "recommendations": [],
                                "details": {},
                            }

                            result = await service.process_verification(
                                verification_input
                            )

                            assert 0.7 <= result.overall_score <= 0.85
                            assert result.decision == VerificationDecision.UNDER_REVIEW
                            assert len(result.issues) > 0

    @pytest.mark.asyncio
    async def test_failed_verification_scenario(self, service):
        """Test failed verification scenario."""

        verification_input = VerificationInput(
            verification_id=uuid4(),
            cedula_number="00112345678",
            document_front_url="bad_doc.jpg",
            selfie_url="bad_selfie.jpg",
            extracted_ocr_data={
                "cedula_number": "002-9876543-1",  # Different cédula
                "name": "DIFFERENT PERSON",
                "confidence": 0.4,  # Low confidence
            },
        )

        # Mock failed results
        with patch.object(
            service, "_validate_cedula_format", new_callable=AsyncMock
        ) as mock_cedula:
            mock_cedula.return_value = {
                "score": 0.3,
                "issues": ["Invalid check digit"],
                "recommendations": [],
                "details": {},
            }

            with patch.object(
                service, "_validate_ocr_consistency", new_callable=AsyncMock
            ) as mock_ocr:
                mock_ocr.return_value = {
                    "score": 0.2,
                    "issues": ["Cédula mismatch", "Name mismatch"],
                    "recommendations": [],
                    "details": {},
                }

                with patch.object(
                    service, "_perform_face_matching", new_callable=AsyncMock
                ) as mock_face:
                    mock_face.return_value = {
                        "score": 0.1,
                        "issues": ["Face matching failed"],
                        "recommendations": [],
                        "details": {},
                    }

                    with patch.object(
                        service, "_assess_document_quality", new_callable=AsyncMock
                    ) as mock_quality:
                        mock_quality.return_value = {
                            "score": 0.3,
                            "issues": ["Poor image quality"],
                            "recommendations": [],
                            "details": {},
                        }

                        with patch.object(
                            service, "_detect_liveness", new_callable=AsyncMock
                        ) as mock_liveness:
                            mock_liveness.return_value = {
                                "score": 0.2,
                                "issues": ["Not live"],
                                "recommendations": [],
                                "details": {},
                            }

                            result = await service.process_verification(
                                verification_input
                            )

                            assert result.overall_score < 0.5
                            assert result.decision in [
                                VerificationDecision.REJECTED,
                                VerificationDecision.REQUIRES_MANUAL_REVIEW,
                            ]
                            assert len(result.issues) > 3


if __name__ == "__main__":
    pytest.main([__file__])
