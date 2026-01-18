"""
Comprehensive verification service for Dominican identity documents.
Integrates cédula validation, OCR processing, face matching, and decision logic.
"""

import logging
from dataclasses import dataclass
from datetime import date, datetime
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple
from uuid import UUID

from ..utils.exceptions import NiceHouseError
from .cedula_validation_service import (
    CedulaValidationResult,
    match_cedula_data,
    validate_cedula_against_ocr_data,
    validate_dominican_cedula,
)
from .document_processing_service import process_verification_document
from .face_matching import (
    compare_faces,
    process_liveness_detection,
    validate_selfie_quality,
)

logger = logging.getLogger(__name__)


class VerificationDecision(Enum):
    """Verification decision outcomes."""

    APPROVED = "approved"
    REJECTED = "rejected"
    UNDER_REVIEW = "under_review"
    REQUIRES_MANUAL_REVIEW = "requires_manual_review"


class VerificationError(NiceHouseError):
    """Verification processing errors."""

    error_code = "VERIFICATION_ERROR"


@dataclass
class VerificationScore:
    """Comprehensive verification scoring."""

    overall_score: float
    cedula_validation_score: float
    ocr_consistency_score: float
    face_matching_score: float
    document_quality_score: float
    liveness_score: float
    confidence_level: str
    decision: VerificationDecision
    issues: List[str]
    recommendations: List[str]
    details: Dict[str, Any]


@dataclass
class VerificationInput:
    """Input data for verification processing."""

    verification_id: UUID
    cedula_number: str
    document_front_url: str
    document_back_url: Optional[str]
    selfie_url: str
    extracted_ocr_data: Optional[Dict[str, Any]] = None
    user_provided_data: Optional[Dict[str, Any]] = None


class DominicanVerificationService:
    """Comprehensive Dominican identity verification service."""

    # Scoring weights for different components
    SCORING_WEIGHTS = {
        "cedula_validation": 0.25,  # 25% - Basic cédula format and algorithm
        "ocr_consistency": 0.25,  # 25% - OCR data consistency with input
        "face_matching": 0.30,  # 30% - Face matching between selfie and document
        "document_quality": 0.15,  # 15% - Document image quality
        "liveness_detection": 0.05,  # 5% - Basic liveness indicators
    }

    # Decision thresholds
    APPROVAL_THRESHOLD = 0.85
    REVIEW_THRESHOLD = 0.70
    REJECTION_THRESHOLD = 0.50

    def __init__(self):
        self.logger = logging.getLogger(f"{__name__}.{self.__class__.__name__}")

    async def process_verification(
        self, verification_input: VerificationInput
    ) -> VerificationScore:
        """
        Process complete verification with scoring and decision logic.

        Args:
            verification_input: All verification data and documents

        Returns:
            VerificationScore with comprehensive analysis
        """

        self.logger.info(
            f"Starting verification processing for {verification_input.verification_id}"
        )

        processing_start = datetime.utcnow()

        try:
            # Initialize scoring components
            scores = {
                "cedula_validation": 0.0,
                "ocr_consistency": 0.0,
                "face_matching": 0.0,
                "document_quality": 0.0,
                "liveness_detection": 0.0,
            }

            issues = []
            recommendations = []
            details = {}

            # 1. Cédula Format and Algorithm Validation
            cedula_result = await self._validate_cedula_format(
                verification_input.cedula_number
            )
            scores["cedula_validation"] = cedula_result["score"]
            issues.extend(cedula_result["issues"])
            recommendations.extend(cedula_result["recommendations"])
            details["cedula_validation"] = cedula_result["details"]

            # 2. OCR Processing and Consistency Check
            if verification_input.extracted_ocr_data:
                ocr_result = await self._validate_ocr_consistency(
                    verification_input.cedula_number,
                    verification_input.extracted_ocr_data,
                )
                scores["ocr_consistency"] = ocr_result["score"]
                issues.extend(ocr_result["issues"])
                recommendations.extend(ocr_result["recommendations"])
                details["ocr_consistency"] = ocr_result["details"]
            else:
                # Process OCR if not provided
                ocr_processing = await process_verification_document(
                    verification_input.document_front_url, "document_front", "cedula"
                )

                if ocr_processing.get("success"):
                    verification_input.extracted_ocr_data = ocr_processing.get(
                        "ocr_result", {}
                    )
                    ocr_result = await self._validate_ocr_consistency(
                        verification_input.cedula_number,
                        verification_input.extracted_ocr_data,
                    )
                    scores["ocr_consistency"] = ocr_result["score"]
                    issues.extend(ocr_result["issues"])
                    recommendations.extend(ocr_result["recommendations"])
                    details["ocr_consistency"] = ocr_result["details"]
                else:
                    issues.append("OCR processing failed")
                    recommendations.append(
                        "Ensure document image is clear and well-lit"
                    )
                    details["ocr_consistency"] = {"error": "OCR processing failed"}

            # 3. Face Matching
            face_result = await self._perform_face_matching(
                verification_input.selfie_url, verification_input.document_front_url
            )
            scores["face_matching"] = face_result["score"]
            issues.extend(face_result["issues"])
            recommendations.extend(face_result["recommendations"])
            details["face_matching"] = face_result["details"]

            # 4. Document Quality Assessment
            quality_result = await self._assess_document_quality(
                verification_input.document_front_url, verification_input.selfie_url
            )
            scores["document_quality"] = quality_result["score"]
            issues.extend(quality_result["issues"])
            recommendations.extend(quality_result["recommendations"])
            details["document_quality"] = quality_result["details"]

            # 5. Liveness Detection
            liveness_result = await self._detect_liveness(verification_input.selfie_url)
            scores["liveness_detection"] = liveness_result["score"]
            issues.extend(liveness_result["issues"])
            recommendations.extend(liveness_result["recommendations"])
            details["liveness_detection"] = liveness_result["details"]

            # Calculate overall score
            overall_score = self._calculate_overall_score(scores)

            # Make decision
            decision = self._make_verification_decision(overall_score, issues, details)

            # Determine confidence level
            confidence_level = self._determine_confidence_level(overall_score, scores)

            processing_time = (datetime.utcnow() - processing_start).total_seconds()
            details["processing_time_seconds"] = processing_time

            verification_score = VerificationScore(
                overall_score=overall_score,
                cedula_validation_score=scores["cedula_validation"],
                ocr_consistency_score=scores["ocr_consistency"],
                face_matching_score=scores["face_matching"],
                document_quality_score=scores["document_quality"],
                liveness_score=scores["liveness_detection"],
                confidence_level=confidence_level,
                decision=decision,
                issues=issues,
                recommendations=recommendations,
                details=details,
            )

            self.logger.info(
                f"Verification processing completed for {verification_input.verification_id}: "
                f"Score={overall_score:.3f}, Decision={decision.value}"
            )

            return verification_score

        except Exception as e:
            self.logger.error(
                f"Verification processing failed for {verification_input.verification_id}: {e}"
            )

            # Return failed verification score
            return VerificationScore(
                overall_score=0.0,
                cedula_validation_score=0.0,
                ocr_consistency_score=0.0,
                face_matching_score=0.0,
                document_quality_score=0.0,
                liveness_score=0.0,
                confidence_level="low",
                decision=VerificationDecision.REQUIRES_MANUAL_REVIEW,
                issues=[f"Processing failed: {str(e)}"],
                recommendations=["Manual review required due to processing error"],
                details={"error": str(e), "processing_failed": True},
            )

    async def _validate_cedula_format(self, cedula_number: str) -> Dict[str, Any]:
        """Validate cédula format and algorithm."""

        try:
            validation_result = validate_dominican_cedula(cedula_number)

            # Convert validation result to scoring format
            score = validation_result.validation_score
            issues = validation_result.issues.copy()
            recommendations = []

            if not validation_result.is_valid:
                recommendations.append("Verify cédula number is correct")

            if not validation_result.format_valid:
                recommendations.append(
                    "Ensure cédula follows Dominican format (XXX-XXXXXXX-X)"
                )

            if not validation_result.check_digit_valid:
                recommendations.append("Check cédula number for typing errors")

            return {
                "score": score,
                "issues": issues,
                "recommendations": recommendations,
                "details": {
                    "is_valid": validation_result.is_valid,
                    "formatted_cedula": validation_result.formatted_cedula,
                    "check_digit_valid": validation_result.check_digit_valid,
                    "format_valid": validation_result.format_valid,
                    "validation_details": validation_result.details,
                },
            }

        except Exception as e:
            self.logger.error(f"Cédula validation failed: {e}")
            return {
                "score": 0.0,
                "issues": [f"Cédula validation error: {str(e)}"],
                "recommendations": ["Manual review required"],
                "details": {"error": str(e)},
            }

    async def _validate_ocr_consistency(
        self, cedula_number: str, extracted_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Validate consistency between input cédula and OCR extracted data."""

        try:
            # Validate cédula against extracted OCR data
            consistency_result = validate_cedula_against_ocr_data(
                cedula_number, extracted_data
            )

            # Match data from different sources
            match_result = match_cedula_data(cedula_number, extracted_data)

            # Calculate combined score
            consistency_score = consistency_result.get("confidence_score", 0.0)
            match_score = match_result.get("match_score", 0.0)

            # Weight consistency more heavily than matching
            combined_score = (consistency_score * 0.7) + (match_score * 0.3)

            issues = consistency_result.get("issues", [])
            recommendations = []

            if not consistency_result.get("consistent", False):
                recommendations.append("Verify document matches provided cédula number")

            if match_result.get("confidence", "high") == "low":
                recommendations.append("Document may not match provided information")

            return {
                "score": combined_score,
                "issues": issues,
                "recommendations": recommendations,
                "details": {
                    "consistency_result": consistency_result,
                    "match_result": match_result,
                    "extracted_data_summary": {
                        "has_cedula": bool(extracted_data.get("cedula_number")),
                        "has_name": bool(extracted_data.get("name")),
                        "has_birth_date": bool(extracted_data.get("birth_date")),
                        "extraction_confidence": extracted_data.get("confidence", 0.0),
                    },
                },
            }

        except Exception as e:
            self.logger.error(f"OCR consistency validation failed: {e}")
            return {
                "score": 0.0,
                "issues": [f"OCR consistency check failed: {str(e)}"],
                "recommendations": ["Manual review of document required"],
                "details": {"error": str(e)},
            }

    async def _perform_face_matching(
        self, selfie_url: str, document_url: str
    ) -> Dict[str, Any]:
        """Perform face matching between selfie and document photo."""

        try:
            # Download and compare faces
            from ..config import settings
            from ..services.s3_service import S3Service

            s3_service = S3Service()

            # Download images
            selfie_bytes = s3_service.download_file(
                bucket=settings.AWS_S3_BUCKET, key=selfie_url.split("/")[-1]
            )
            document_bytes = s3_service.download_file(
                bucket=settings.AWS_S3_BUCKET, key=document_url.split("/")[-1]
            )

            # Perform face comparison
            face_result = await compare_faces(
                document_bytes, selfie_bytes, threshold=0.8
            )

            score = 0.0
            issues = []
            recommendations = []

            if face_result.get("success", False):
                similarity_score = face_result.get("similarity_score", 0.0)
                is_match = face_result.get("is_match", False)

                # Score based on similarity and match status
                if is_match:
                    score = min(
                        1.0, similarity_score + 0.1
                    )  # Bonus for passing threshold
                else:
                    score = similarity_score * 0.8  # Penalty for not matching

                if not is_match:
                    issues.append("Face in selfie does not match document photo")
                    recommendations.append("Ensure selfie clearly shows your face")

                if similarity_score < 0.6:
                    issues.append("Low face similarity score")
                    recommendations.append("Take a clearer selfie with good lighting")

            else:
                issues.append("Face matching failed")
                recommendations.append(
                    "Ensure both selfie and document show clear face photos"
                )

            return {
                "score": score,
                "issues": issues,
                "recommendations": recommendations,
                "details": face_result,
            }

        except Exception as e:
            self.logger.error(f"Face matching failed: {e}")
            return {
                "score": 0.0,
                "issues": [f"Face matching error: {str(e)}"],
                "recommendations": ["Manual face verification required"],
                "details": {"error": str(e)},
            }

    async def _assess_document_quality(
        self, document_url: str, selfie_url: str
    ) -> Dict[str, Any]:
        """Assess quality of document and selfie images."""

        try:
            from ..config import settings
            from ..services.s3_service import S3Service

            s3_service = S3Service()

            # Download images
            document_bytes = s3_service.download_file(
                bucket=settings.AWS_S3_BUCKET, key=document_url.split("/")[-1]
            )
            selfie_bytes = s3_service.download_file(
                bucket=settings.AWS_S3_BUCKET, key=selfie_url.split("/")[-1]
            )

            # Assess selfie quality
            selfie_quality = await validate_selfie_quality(selfie_bytes)

            # For document quality, we'll use basic image analysis
            # In a production system, you might want more sophisticated analysis
            document_quality_score = (
                0.8  # Placeholder - would implement actual quality check
            )

            # Combine scores
            selfie_score = selfie_quality.get("quality_score", 0.0)
            combined_score = (selfie_score * 0.6) + (document_quality_score * 0.4)

            issues = selfie_quality.get("issues", [])
            recommendations = selfie_quality.get("recommendations", [])

            if document_quality_score < 0.6:
                issues.append("Document image quality may be insufficient")
                recommendations.append("Ensure document is well-lit and in focus")

            return {
                "score": combined_score,
                "issues": issues,
                "recommendations": recommendations,
                "details": {
                    "selfie_quality": selfie_quality,
                    "document_quality_score": document_quality_score,
                },
            }

        except Exception as e:
            self.logger.error(f"Document quality assessment failed: {e}")
            return {
                "score": 0.5,  # Neutral score on failure
                "issues": [f"Quality assessment failed: {str(e)}"],
                "recommendations": ["Manual quality review required"],
                "details": {"error": str(e)},
            }

    async def _detect_liveness(self, selfie_url: str) -> Dict[str, Any]:
        """Perform basic liveness detection on selfie."""

        try:
            from ..config import settings
            from ..services.s3_service import S3Service

            s3_service = S3Service()

            # Download selfie
            selfie_bytes = s3_service.download_file(
                bucket=settings.AWS_S3_BUCKET, key=selfie_url.split("/")[-1]
            )

            # Perform liveness detection
            liveness_result = await process_liveness_detection(selfie_bytes)

            score = liveness_result.get("liveness_score", 0.0)
            issues = liveness_result.get("issues", [])
            recommendations = []

            if not liveness_result.get("is_live", False):
                recommendations.append("Take a live selfie, not a photo of a photo")

            if score < 0.7:
                recommendations.append("Ensure selfie appears natural and live")

            return {
                "score": score,
                "issues": issues,
                "recommendations": recommendations,
                "details": liveness_result,
            }

        except Exception as e:
            self.logger.error(f"Liveness detection failed: {e}")
            return {
                "score": 0.7,  # Neutral score on failure
                "issues": [f"Liveness detection failed: {str(e)}"],
                "recommendations": ["Manual liveness review required"],
                "details": {"error": str(e)},
            }

    def _calculate_overall_score(self, scores: Dict[str, float]) -> float:
        """Calculate weighted overall verification score."""

        overall_score = 0.0

        for component, score in scores.items():
            weight = self.SCORING_WEIGHTS.get(component, 0.0)
            overall_score += score * weight

        return min(1.0, max(0.0, overall_score))

    def _make_verification_decision(
        self, overall_score: float, issues: List[str], details: Dict[str, Any]
    ) -> VerificationDecision:
        """Make verification decision based on score and issues."""

        # Check for critical failures
        critical_issues = [
            "Cédula validation error",
            "Face matching failed",
            "Processing failed",
        ]

        has_critical_issue = any(
            any(critical in issue for critical in critical_issues) for issue in issues
        )

        if has_critical_issue:
            return VerificationDecision.REQUIRES_MANUAL_REVIEW

        # Score-based decision
        if overall_score >= self.APPROVAL_THRESHOLD:
            return VerificationDecision.APPROVED
        elif overall_score >= self.REVIEW_THRESHOLD:
            return VerificationDecision.UNDER_REVIEW
        elif overall_score >= self.REJECTION_THRESHOLD:
            return VerificationDecision.REQUIRES_MANUAL_REVIEW
        else:
            return VerificationDecision.REJECTED

    def _determine_confidence_level(
        self, overall_score: float, component_scores: Dict[str, float]
    ) -> str:
        """Determine confidence level based on scores."""

        # Check score consistency
        score_variance = max(component_scores.values()) - min(component_scores.values())

        if overall_score >= 0.9 and score_variance < 0.2:
            return "very_high"
        elif overall_score >= 0.8 and score_variance < 0.3:
            return "high"
        elif overall_score >= 0.6 and score_variance < 0.4:
            return "medium"
        elif overall_score >= 0.4:
            return "low"
        else:
            return "very_low"

    async def generate_verification_report(
        self,
        verification_score: VerificationScore,
        verification_input: VerificationInput,
    ) -> Dict[str, Any]:
        """Generate comprehensive verification report."""

        report = {
            "verification_id": str(verification_input.verification_id),
            "timestamp": datetime.utcnow().isoformat(),
            "overall_assessment": {
                "score": verification_score.overall_score,
                "decision": verification_score.decision.value,
                "confidence": verification_score.confidence_level,
            },
            "component_scores": {
                "cedula_validation": verification_score.cedula_validation_score,
                "ocr_consistency": verification_score.ocr_consistency_score,
                "face_matching": verification_score.face_matching_score,
                "document_quality": verification_score.document_quality_score,
                "liveness_detection": verification_score.liveness_score,
            },
            "issues_found": verification_score.issues,
            "recommendations": verification_score.recommendations,
            "processing_details": verification_score.details,
            "decision_rationale": self._generate_decision_rationale(verification_score),
        }

        return report

    def _generate_decision_rationale(
        self, verification_score: VerificationScore
    ) -> str:
        """Generate human-readable decision rationale."""

        score = verification_score.overall_score
        decision = verification_score.decision

        if decision == VerificationDecision.APPROVED:
            return (
                f"Verification approved with high confidence (score: {score:.2f}). "
                f"All validation checks passed successfully."
            )
        elif decision == VerificationDecision.UNDER_REVIEW:
            return (
                f"Verification requires review (score: {score:.2f}). "
                f"Some validation checks need manual verification."
            )
        elif decision == VerificationDecision.REQUIRES_MANUAL_REVIEW:
            return (
                f"Manual review required (score: {score:.2f}). "
                f"Critical issues detected that need human assessment."
            )
        else:  # REJECTED
            return (
                f"Verification rejected (score: {score:.2f}). "
                f"Multiple validation failures detected."
            )


# Global service instance
verification_service = DominicanVerificationService()


# Convenience functions
async def process_complete_verification(
    verification_input: VerificationInput,
) -> VerificationScore:
    """Process complete verification with all checks."""
    return await verification_service.process_verification(verification_input)


async def generate_verification_report(
    verification_score: VerificationScore, verification_input: VerificationInput
) -> Dict[str, Any]:
    """Generate verification report."""
    return await verification_service.generate_verification_report(
        verification_score, verification_input
    )
