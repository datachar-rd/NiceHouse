"""
Background tasks for document processing.
Handles OCR, validation, and face matching asynchronously.
"""

import asyncio
import logging
from datetime import datetime
from typing import Any, Dict, Optional
from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db_session
from ..models.verification import (
    CedulaValidation,
    DocumentType,
    IdentityVerification,
    VerificationAudit,
    VerificationDocument,
    VerificationStatus,
)
from ..services.cedula_validation_service import validate_dominican_cedula
from ..services.document_processing_service import (
    generate_processing_report,
    perform_face_matching,
    process_verification_document,
)
from ..services.verification_service import (
    VerificationDecision,
    VerificationInput,
    process_complete_verification,
)
from ..utils.exceptions import NiceHouseError

logger = logging.getLogger(__name__)


class DocumentProcessingTaskError(NiceHouseError):
    """Document processing task errors."""

    error_code = "DOCUMENT_PROCESSING_TASK_ERROR"


async def process_verification_documents_task(verification_id: UUID) -> Dict[str, Any]:
    """
    Background task to process all documents for a verification.
    This would typically be called by Celery or similar task queue.
    """

    task_start = datetime.utcnow()
    task_result = {
        "success": False,
        "verification_id": str(verification_id),
        "processing_results": {},
        "errors": [],
        "processing_time_ms": 0,
    }

    try:
        async with get_db_session() as db:
            # Get verification with documents
            verification_result = await db.execute(
                select(IdentityVerification).where(
                    IdentityVerification.id == verification_id,
                    IdentityVerification.is_deleted == False,
                )
            )
            verification = verification_result.scalar_one_or_none()

            if not verification:
                raise DocumentProcessingTaskError(
                    f"Verification {verification_id} not found"
                )

            # Update status to processing
            verification.verification_status = VerificationStatus.PROCESSING
            await db.commit()

            # Create audit entry
            audit = VerificationAudit(
                verification_id=verification_id,
                action="processing_started",
                actor_type="system",
                new_status=VerificationStatus.PROCESSING.value,
                details={"task_started_at": task_start.isoformat()},
            )
            db.add(audit)
            await db.commit()

            # Get documents
            docs_result = await db.execute(
                select(VerificationDocument).where(
                    VerificationDocument.verification_id == verification_id,
                    VerificationDocument.is_deleted == False,
                )
            )
            documents = docs_result.scalars().all()

            if not documents:
                raise DocumentProcessingTaskError("No documents found for processing")

            # Process each document
            document_results = {}
            for document in documents:
                try:
                    doc_result = await process_single_document(
                        document, verification, db
                    )
                    document_results[document.document_type.value] = doc_result
                except Exception as e:
                    logger.error(f"Failed to process document {document.id}: {e}")
                    document_results[document.document_type.value] = {
                        "success": False,
                        "error": str(e),
                    }

            task_result["processing_results"]["documents"] = document_results

            # Perform face matching if we have both selfie and document
            face_match_result = await perform_face_matching_if_possible(
                verification, documents, db
            )
            if face_match_result:
                task_result["processing_results"]["face_matching"] = face_match_result

            # Validate cédula if applicable
            cedula_validation_result = await validate_cedula_if_applicable(
                verification, db
            )
            if cedula_validation_result:
                task_result["processing_results"][
                    "cedula_validation"
                ] = cedula_validation_result

            # Use comprehensive verification service for final scoring and decision
            comprehensive_result = await process_comprehensive_verification(
                verification, documents, task_result["processing_results"], db
            )
            task_result["processing_results"][
                "comprehensive_verification"
            ] = comprehensive_result

            # Generate comprehensive processing report
            processing_report = await generate_processing_report(
                verification_id, task_result["processing_results"]
            )
            task_result["processing_results"]["report"] = processing_report

            # Update verification based on comprehensive results
            await update_verification_with_comprehensive_results(
                verification, comprehensive_result, db
            )

            task_result["success"] = True

    except Exception as e:
        logger.error(f"Document processing task failed for {verification_id}: {e}")
        task_result["errors"].append(str(e))

        # Update verification status to failed
        try:
            async with get_db_session() as db:
                await db.execute(
                    update(IdentityVerification)
                    .where(IdentityVerification.id == verification_id)
                    .values(
                        verification_status=VerificationStatus.UNDER_REVIEW,
                        last_processing_error=str(e),
                        processing_attempts=IdentityVerification.processing_attempts
                        + 1,
                    )
                )
                await db.commit()
        except Exception as update_error:
            logger.error(f"Failed to update verification status: {update_error}")

    finally:
        task_result["processing_time_ms"] = (
            datetime.utcnow() - task_start
        ).total_seconds() * 1000

    return task_result


async def process_single_document(
    document: VerificationDocument, verification: IdentityVerification, db: AsyncSession
) -> Dict[str, Any]:
    """Process a single verification document."""

    try:
        # Determine document processing type
        if document.document_type in [
            DocumentType.DOCUMENT_FRONT,
            DocumentType.DOCUMENT_BACK,
        ]:
            if verification.verification_type.value == "cedula":
                processing_type = "cedula"
            elif verification.verification_type.value == "passport":
                processing_type = "passport"
            else:
                processing_type = "generic"
        else:
            processing_type = "generic"

        # Process document
        result = await process_verification_document(
            document.file_url, document.document_type.value, processing_type
        )

        # Update document with processing results
        document.is_processed = result.get("success", False)
        document.ocr_text = result.get("ocr_result", {}).get("extracted_text", "")
        document.ocr_confidence = result.get("ocr_result", {}).get("confidence", 0.0)
        document.ocr_data = result.get("ocr_result", {}).get("textract_response", {})

        # Update quality assessment
        quality_result = result.get("quality_check", {})
        document.quality_score = quality_result.get("score", 0.0)
        document.quality_issues = quality_result.get("issues", [])

        if not result.get("success", False):
            document.processing_error = result.get("error", "Processing failed")

        await db.commit()

        logger.info(f"Document processed: {document.id}")
        return result

    except Exception as e:
        logger.error(f"Failed to process document {document.id}: {e}")

        # Update document with error
        document.is_processed = False
        document.processing_error = str(e)
        await db.commit()

        return {"success": False, "error": str(e), "document_id": str(document.id)}


async def perform_face_matching_if_possible(
    verification: IdentityVerification,
    documents: list[VerificationDocument],
    db: AsyncSession,
) -> Optional[Dict[str, Any]]:
    """Perform face matching if both selfie and document photo are available."""

    try:
        # Find selfie and document photo
        selfie_doc = None
        document_photo = None

        for doc in documents:
            if doc.document_type == DocumentType.SELFIE:
                selfie_doc = doc
            elif doc.document_type in [
                DocumentType.DOCUMENT_FRONT,
                DocumentType.DOCUMENT_BACK,
            ]:
                if (
                    not document_photo
                    or doc.document_type == DocumentType.DOCUMENT_FRONT
                ):
                    # Prefer front document for face matching
                    document_photo = doc

        if not selfie_doc or not document_photo:
            logger.info(
                f"Face matching skipped - missing required documents for {verification.id}"
            )
            return None

        # Perform face matching
        face_result = await perform_face_matching(
            selfie_doc.file_url, document_photo.file_url, threshold=0.8
        )

        # Update verification with face matching results
        if face_result.get("success", False):
            verification.face_match_score = face_result.get("similarity_score", 0.0)
            await db.commit()

        logger.info(f"Face matching completed for {verification.id}")
        return face_result

    except Exception as e:
        logger.error(f"Face matching failed for {verification.id}: {e}")
        return {"success": False, "error": str(e)}


async def validate_cedula_if_applicable(
    verification: IdentityVerification, db: AsyncSession
) -> Optional[Dict[str, Any]]:
    """Validate cédula if this is a cédula verification."""

    if verification.verification_type.value != "cedula":
        return None

    try:
        # Check if we already have a cédula validation record
        existing_validation = await db.execute(
            select(CedulaValidation).where(
                CedulaValidation.verification_id == verification.id,
                CedulaValidation.is_deleted == False,
            )
        )
        cedula_validation = existing_validation.scalar_one_or_none()

        if not cedula_validation:
            # Create new validation record
            cedula_validation = CedulaValidation(
                verification_id=verification.id,
                cedula_number=verification.document_number,
            )
            db.add(cedula_validation)

        # Perform validation
        validation_result = validate_dominican_cedula(verification.document_number)

        # Update validation record
        cedula_validation.check_digit_valid = validation_result.check_digit_valid
        cedula_validation.format_valid = validation_result.format_valid
        cedula_validation.overall_validity_score = validation_result.validation_score
        cedula_validation.format_notes = (
            "; ".join(validation_result.issues) if validation_result.issues else ""
        )

        # Extract additional data if available from OCR
        if verification.extracted_data:
            cedula_data = verification.extracted_data
            cedula_validation.extracted_name = cedula_data.get("name")

            birth_date_str = cedula_data.get("birth_date")
            if birth_date_str:
                try:
                    cedula_validation.extracted_birth_date = datetime.fromisoformat(
                        birth_date_str.replace("Z", "+00:00")
                    )
                except Exception:
                    pass

            cedula_validation.extracted_nationality = cedula_data.get("nationality")

        await db.commit()

        logger.info(f"Cédula validation completed for {verification.id}")
        return validation_result

    except Exception as e:
        logger.error(f"Cédula validation failed for {verification.id}: {e}")
        return {"success": False, "error": str(e)}


async def update_verification_status(
    verification: IdentityVerification,
    processing_report: Dict[str, Any],
    db: AsyncSession,
) -> None:
    """Update verification status based on processing results."""

    try:
        overall_status = processing_report.get("overall_status", "under_review")
        confidence_score = processing_report.get("confidence_score", 0.0)

        # Update verification fields
        verification.verification_score = confidence_score

        # Determine new status
        if overall_status == "approved" and confidence_score >= 0.8:
            verification.verification_status = VerificationStatus.APPROVED
            verification.verified_at = datetime.utcnow()
            verification.expires_at = datetime.utcnow().replace(
                year=datetime.utcnow().year + 2
            )
        elif overall_status == "rejected" or confidence_score < 0.3:
            verification.verification_status = VerificationStatus.REJECTED
            verification.rejection_reason = "Automated processing failed validation"
        else:
            verification.verification_status = VerificationStatus.UNDER_REVIEW

        # Store processing report
        verification.extracted_data = processing_report

        await db.commit()

        # Create audit entry
        audit = VerificationAudit(
            verification_id=verification.id,
            action="processing_completed",
            actor_type="system",
            new_status=verification.verification_status.value,
            details={
                "confidence_score": confidence_score,
                "overall_status": overall_status,
                "processing_completed_at": datetime.utcnow().isoformat(),
            },
        )
        db.add(audit)
        await db.commit()

        logger.info(
            f"Verification status updated: {verification.id} -> {verification.verification_status.value}"
        )

    except Exception as e:
        logger.error(f"Failed to update verification status for {verification.id}: {e}")
        raise


async def process_comprehensive_verification(
    verification: IdentityVerification,
    documents: list,
    processing_results: Dict[str, Any],
    db: AsyncSession,
) -> Dict[str, Any]:
    """
    Process comprehensive verification using the new verification service.
    """

    try:
        # Extract document URLs
        document_front_url = None
        document_back_url = None
        selfie_url = None

        for doc in documents:
            if doc.document_type == DocumentType.DOCUMENT_FRONT:
                document_front_url = doc.file_url
            elif doc.document_type == DocumentType.DOCUMENT_BACK:
                document_back_url = doc.file_url
            elif doc.document_type == DocumentType.SELFIE:
                selfie_url = doc.file_url

        if not document_front_url or not selfie_url:
            raise DocumentProcessingTaskError(
                "Missing required documents for comprehensive verification"
            )

        # Extract OCR data from processing results
        extracted_ocr_data = None
        doc_results = processing_results.get("documents", {})
        front_doc_result = doc_results.get("document_front", {})
        if front_doc_result.get("success"):
            ocr_result = front_doc_result.get("ocr_result", {})
            if ocr_result.get("success"):
                extracted_ocr_data = ocr_result.get("cedula_data", {})

        # Create verification input
        verification_input = VerificationInput(
            verification_id=verification.id,
            cedula_number=verification.document_number,
            document_front_url=document_front_url,
            document_back_url=document_back_url,
            selfie_url=selfie_url,
            extracted_ocr_data=extracted_ocr_data,
        )

        # Process comprehensive verification
        verification_score = await process_complete_verification(verification_input)

        # Convert to dictionary for storage
        result = {
            "success": True,
            "overall_score": verification_score.overall_score,
            "decision": verification_score.decision.value,
            "confidence_level": verification_score.confidence_level,
            "component_scores": {
                "cedula_validation": verification_score.cedula_validation_score,
                "ocr_consistency": verification_score.ocr_consistency_score,
                "face_matching": verification_score.face_matching_score,
                "document_quality": verification_score.document_quality_score,
                "liveness": verification_score.liveness_score,
            },
            "issues": verification_score.issues,
            "recommendations": verification_score.recommendations,
            "details": verification_score.details,
            "processed_at": datetime.utcnow().isoformat(),
        }

        logger.info(
            f"Comprehensive verification completed for {verification.id}: "
            f"Score={verification_score.overall_score:.3f}, Decision={verification_score.decision.value}"
        )

        return result

    except Exception as e:
        logger.error(f"Comprehensive verification failed for {verification.id}: {e}")
        return {
            "success": False,
            "error": str(e),
            "overall_score": 0.0,
            "decision": VerificationDecision.REQUIRES_MANUAL_REVIEW.value,
            "processed_at": datetime.utcnow().isoformat(),
        }


async def update_verification_with_comprehensive_results(
    verification: IdentityVerification,
    comprehensive_result: Dict[str, Any],
    db: AsyncSession,
):
    """
    Update verification status based on comprehensive verification results.
    """

    try:
        if not comprehensive_result.get("success"):
            # Processing failed - set to manual review
            verification.verification_status = VerificationStatus.UNDER_REVIEW
            verification.verification_score = 0.0
            verification.last_processing_error = comprehensive_result.get(
                "error", "Comprehensive verification failed"
            )
        else:
            # Update based on decision
            decision = comprehensive_result.get("decision")
            overall_score = comprehensive_result.get("overall_score", 0.0)

            verification.verification_score = overall_score

            if decision == VerificationDecision.APPROVED.value:
                verification.verification_status = VerificationStatus.APPROVED
                verification.verified_at = datetime.utcnow()
            elif decision == VerificationDecision.REJECTED.value:
                verification.verification_status = VerificationStatus.REJECTED
                verification.rejection_reason = (
                    "Automated verification failed multiple checks"
                )
            elif decision in [
                VerificationDecision.UNDER_REVIEW.value,
                VerificationDecision.REQUIRES_MANUAL_REVIEW.value,
            ]:
                verification.verification_status = VerificationStatus.UNDER_REVIEW

            # Store comprehensive results
            if not verification.extracted_data:
                verification.extracted_data = {}

            verification.extracted_data["comprehensive_verification"] = (
                comprehensive_result
            )

            # Update face matching scores if available
            face_score = comprehensive_result.get("component_scores", {}).get(
                "face_matching"
            )
            if face_score is not None:
                verification.face_match_score = face_score
                verification.face_match_threshold = 0.8  # Default threshold used

        await db.commit()

        # Create audit entry
        audit = VerificationAudit(
            verification_id=verification.id,
            action="comprehensive_verification_completed",
            actor_type="system",
            new_status=verification.verification_status.value,
            details={
                "overall_score": comprehensive_result.get("overall_score", 0.0),
                "decision": comprehensive_result.get("decision"),
                "confidence_level": comprehensive_result.get("confidence_level"),
                "issues_count": len(comprehensive_result.get("issues", [])),
                "processing_completed_at": datetime.utcnow().isoformat(),
            },
        )
        db.add(audit)
        await db.commit()

        logger.info(
            f"Verification updated with comprehensive results: {verification.id} -> "
            f"{verification.verification_status.value} (score: {verification.verification_score:.3f})"
        )

    except Exception as e:
        logger.error(
            f"Failed to update verification with comprehensive results for {verification.id}: {e}"
        )
        raise


# Convenience function for triggering background processing
async def trigger_document_processing(verification_id: UUID) -> bool:
    """
    Trigger background document processing.
    In production, this would enqueue a Celery task.
    """

    try:
        # For now, process synchronously
        # In production: celery_app.send_task('process_verification_documents', args=[str(verification_id)])

        result = await process_verification_documents_task(verification_id)
        return result.get("success", False)

    except Exception as e:
        logger.error(
            f"Failed to trigger document processing for {verification_id}: {e}"
        )
        return False


# Health check function for monitoring
async def get_processing_queue_status() -> Dict[str, Any]:
    """Get status of document processing queue."""

    try:
        async with get_db_session() as db:
            # Count verifications by status
            processing_count = await db.execute(
                select(IdentityVerification).where(
                    IdentityVerification.verification_status
                    == VerificationStatus.PROCESSING,
                    IdentityVerification.is_deleted == False,
                )
            )
            processing_verifications = len(processing_count.scalars().all())

            pending_count = await db.execute(
                select(IdentityVerification).where(
                    IdentityVerification.verification_status
                    == VerificationStatus.PENDING,
                    IdentityVerification.is_deleted == False,
                )
            )
            pending_verifications = len(pending_count.scalars().all())

            return {
                "status": "healthy",
                "processing_count": processing_verifications,
                "pending_count": pending_verifications,
                "total_queue_size": processing_verifications + pending_verifications,
                "timestamp": datetime.utcnow().isoformat(),
            }

    except Exception as e:
        logger.error(f"Failed to get processing queue status: {e}")
        return {
            "status": "error",
            "error": str(e),
            "timestamp": datetime.utcnow().isoformat(),
        }
