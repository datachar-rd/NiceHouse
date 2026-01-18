"""Identity verification API endpoints for Dominican documents."""

import logging
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from fastapi.responses import JSONResponse
from sqlalchemy import and_, desc, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload, selectinload

from ..auth.dependencies import get_current_user
from ..database import get_db
from ..models.user import User
from ..models.verification import (
    CedulaValidation,
    DocumentType,
    IdentityVerification,
    VerificationAudit,
    VerificationDocument,
    VerificationStatus,
    VerificationType,
)
from ..schemas.verification import (
    CedulaValidationResponse,
    VerificationDocumentResponse,
    VerificationListResponse,
    VerificationResponse,
    VerificationStartRequest,
)
from ..services.face_matching import compare_faces
from ..services.file_upload import upload_verification_document
from ..services.ocr_service import process_cedula_ocr, validate_cedula_data
from ..utils.exceptions import NiceHouseError

logger = logging.getLogger(__name__)

router = APIRouter(tags=["Verification"])


class VerificationError(NiceHouseError):
    """Verification-specific errors."""

    pass


class VerificationNotFoundError(VerificationError):
    """Verification not found."""

    error_code = "VERIFICATION_NOT_FOUND"


class VerificationAlreadyExistsError(VerificationError):
    """Active verification already exists."""

    error_code = "VERIFICATION_ALREADY_EXISTS"


class DocumentProcessingError(VerificationError):
    """Document processing failed."""

    error_code = "DOCUMENT_PROCESSING_FAILED"


@router.post("/verification/start", response_model=VerificationResponse)
async def start_verification(
    verification_data: VerificationStartRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Start a new identity verification process."""

    # Check if user already has an active verification
    existing_result = await db.execute(
        select(IdentityVerification).where(
            IdentityVerification.user_id == current_user.id,
            IdentityVerification.verification_type
            == verification_data.verification_type,
            IdentityVerification.verification_status.not_in(
                [
                    VerificationStatus.APPROVED,
                    VerificationStatus.REJECTED,
                    VerificationStatus.EXPIRED,
                ]
            ),
            IdentityVerification.is_deleted == False,
        )
    )
    existing_verification = existing_result.scalar_one_or_none()

    if existing_verification:
        raise VerificationAlreadyExistsError(
            f"Active {verification_data.verification_type.value} verification already exists"
        )

    # Create new verification
    verification = IdentityVerification(
        user_id=current_user.id,
        verification_type=verification_data.verification_type,
        document_number=verification_data.document_number,
        expires_at=datetime.utcnow() + timedelta(days=730),  # 2 years
    )

    db.add(verification)
    await db.commit()
    await db.refresh(verification)

    # Create audit entry
    audit = VerificationAudit(
        verification_id=verification.id,
        action="created",
        actor_id=current_user.id,
        actor_type="user",
        new_status=VerificationStatus.PENDING.value,
        details={"verification_type": verification_data.verification_type.value},
    )
    db.add(audit)
    await db.commit()

    logger.info(f"Verification started: {verification.id} for user {current_user.id}")

    return VerificationResponse.from_orm(verification)


@router.post("/verification/{verification_id}/upload-document")
async def upload_verification_document_endpoint(
    verification_id: UUID,
    document_type: DocumentType = Form(...),
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Upload a document for verification."""

    # Verify verification exists and belongs to user
    verification_result = await db.execute(
        select(IdentityVerification).where(
            IdentityVerification.id == verification_id,
            IdentityVerification.user_id == current_user.id,
            IdentityVerification.is_deleted == False,
        )
    )
    verification = verification_result.scalar_one_or_none()

    if not verification:
        raise VerificationNotFoundError("Verification not found or access denied")

    if verification.verification_status not in [
        VerificationStatus.PENDING,
        VerificationStatus.UNDER_REVIEW,
    ]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot upload documents to completed verification",
        )

    # Upload file
    try:
        file_info = await upload_verification_document(
            file, current_user.id, document_type.value
        )
    except Exception as e:
        logger.error(f"Document upload failed: {e}")
        raise DocumentProcessingError(f"Failed to upload document: {str(e)}")

    # Check if document of this type already exists
    existing_doc = await db.execute(
        select(VerificationDocument).where(
            VerificationDocument.verification_id == verification_id,
            VerificationDocument.document_type == document_type,
            VerificationDocument.is_deleted == False,
        )
    )
    existing_document = existing_doc.scalar_one_or_none()

    if existing_document:
        # Update existing document
        existing_document.filename = file_info["filename"]
        existing_document.file_url = file_info["file_url"]
        existing_document.file_size = file_info["file_size"]
        existing_document.mime_type = file_info["mime_type"]
        existing_document.image_width = file_info.get("image_width")
        existing_document.image_height = file_info.get("image_height")
        existing_document.is_processed = False
        existing_document.updated_at = datetime.utcnow()

        document = existing_document
    else:
        # Create new document
        document = VerificationDocument(
            verification_id=verification_id,
            document_type=document_type,
            filename=file_info["filename"],
            file_url=file_info["file_url"],
            file_size=file_info["file_size"],
            mime_type=file_info["mime_type"],
            image_width=file_info.get("image_width"),
            image_height=file_info.get("image_height"),
        )
        db.add(document)

    # Update verification URL fields
    if document_type == DocumentType.DOCUMENT_FRONT:
        verification.document_front_url = file_info["file_url"]
    elif document_type == DocumentType.DOCUMENT_BACK:
        verification.document_back_url = file_info["file_url"]
    elif document_type == DocumentType.SELFIE:
        verification.selfie_url = file_info["file_url"]

    await db.commit()
    await db.refresh(document)

    # Create audit entry
    audit = VerificationAudit(
        verification_id=verification_id,
        action="document_uploaded",
        actor_id=current_user.id,
        actor_type="user",
        details={
            "document_type": document_type.value,
            "filename": file_info["filename"],
        },
    )
    db.add(audit)
    await db.commit()

    # Trigger background processing if all required documents are uploaded
    await check_and_trigger_processing(verification, db)

    logger.info(f"Document uploaded: {document.id} for verification {verification_id}")

    return JSONResponse(
        content={
            "success": True,
            "message": "Document uploaded successfully",
            "document_id": str(document.id),
            "processing_triggered": verification.verification_status
            == VerificationStatus.PROCESSING,
        },
        status_code=status.HTTP_201_CREATED,
    )


async def check_and_trigger_processing(
    verification: IdentityVerification, db: AsyncSession
):
    """Check if verification has all required documents and trigger processing."""

    # Get uploaded documents
    docs_result = await db.execute(
        select(VerificationDocument).where(
            VerificationDocument.verification_id == verification.id,
            VerificationDocument.is_deleted == False,
        )
    )
    documents = docs_result.scalars().all()

    # Check required documents based on verification type
    required_docs = []
    if verification.verification_type == VerificationType.CEDULA:
        required_docs = [DocumentType.DOCUMENT_FRONT, DocumentType.SELFIE]
        # Back is optional for cédula
    elif verification.verification_type == VerificationType.PASSPORT:
        required_docs = [DocumentType.DOCUMENT_FRONT, DocumentType.SELFIE]

    uploaded_types = {doc.document_type for doc in documents}
    has_all_required = all(doc_type in uploaded_types for doc_type in required_docs)

    if (
        has_all_required
        and verification.verification_status == VerificationStatus.PENDING
    ):
        # Trigger processing
        verification.verification_status = VerificationStatus.PROCESSING
        verification.processing_attempts += 1

        # Create audit entry
        audit = VerificationAudit(
            verification_id=verification.id,
            action="processing_started",
            actor_type="system",
            previous_status=VerificationStatus.PENDING.value,
            new_status=VerificationStatus.PROCESSING.value,
        )
        db.add(audit)
        await db.commit()

        # Trigger background processing
        from ..services.document_processing_tasks import trigger_document_processing

        processing_triggered = await trigger_document_processing(verification.id)

        if not processing_triggered:
            logger.error(
                f"Failed to trigger background processing for {verification.id}"
            )
            # Revert status if processing failed to start
            verification.verification_status = VerificationStatus.UNDER_REVIEW
            verification.last_processing_error = "Failed to start background processing"
            await db.commit()
        else:
            logger.info(
                f"Background processing triggered for verification {verification.id}"
            )


@router.get("/verification/status", response_model=Optional[VerificationResponse])
async def get_verification_status(
    verification_type: Optional[VerificationType] = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get current verification status for user."""

    query = select(IdentityVerification).where(
        IdentityVerification.user_id == current_user.id,
        IdentityVerification.is_deleted == False,
    )

    if verification_type:
        query = query.where(IdentityVerification.verification_type == verification_type)

    # Get most recent verification
    query = query.order_by(desc(IdentityVerification.created_at))

    result = await db.execute(query)
    verification = result.scalar_one_or_none()

    if not verification:
        return None

    # Load related documents
    await db.refresh(verification, ["documents"])

    return VerificationResponse.from_orm(verification)


@router.get("/verification/{verification_id}", response_model=VerificationResponse)
async def get_verification(
    verification_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get specific verification details."""

    result = await db.execute(
        select(IdentityVerification)
        .where(
            IdentityVerification.id == verification_id,
            IdentityVerification.user_id == current_user.id,
            IdentityVerification.is_deleted == False,
        )
        .options(selectinload(IdentityVerification.documents))
    )
    verification = result.scalar_one_or_none()

    if not verification:
        raise VerificationNotFoundError("Verification not found or access denied")

    return VerificationResponse.from_orm(verification)


@router.get(
    "/verification/{verification_id}/cedula-validation",
    response_model=Optional[CedulaValidationResponse],
)
async def get_cedula_validation(
    verification_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get cédula validation details."""

    # Verify verification access
    verification_result = await db.execute(
        select(IdentityVerification).where(
            IdentityVerification.id == verification_id,
            IdentityVerification.user_id == current_user.id,
            IdentityVerification.verification_type == VerificationType.CEDULA,
            IdentityVerification.is_deleted == False,
        )
    )
    verification = verification_result.scalar_one_or_none()

    if not verification:
        raise VerificationNotFoundError(
            "Cédula verification not found or access denied"
        )

    # Get cédula validation
    validation_result = await db.execute(
        select(CedulaValidation).where(
            CedulaValidation.verification_id == verification_id,
            CedulaValidation.is_deleted == False,
        )
    )
    validation = validation_result.scalar_one_or_none()

    if not validation:
        return None

    return CedulaValidationResponse.from_orm(validation)


@router.get("/verification/{verification_id}/processing-status")
async def get_processing_status(
    verification_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get detailed processing status for a verification."""

    # Verify verification access
    verification_result = await db.execute(
        select(IdentityVerification)
        .where(
            IdentityVerification.id == verification_id,
            IdentityVerification.user_id == current_user.id,
            IdentityVerification.is_deleted == False,
        )
        .options(selectinload(IdentityVerification.documents))
    )
    verification = verification_result.scalar_one_or_none()

    if not verification:
        raise VerificationNotFoundError("Verification not found or access denied")

    # Get processing details
    processing_status = {
        "verification_id": str(verification_id),
        "status": verification.verification_status.value,
        "processing_attempts": verification.processing_attempts,
        "verification_score": verification.verification_score,
        "last_processing_error": verification.last_processing_error,
        "created_at": verification.created_at,
        "updated_at": verification.updated_at,
        "documents": [],
    }

    # Add document processing status
    for doc in verification.documents:
        doc_status = {
            "document_type": doc.document_type.value,
            "filename": doc.filename,
            "is_processed": doc.is_processed,
            "ocr_confidence": doc.ocr_confidence,
            "quality_score": doc.quality_score,
            "quality_issues": doc.quality_issues,
            "processing_error": doc.processing_error,
            "uploaded_at": doc.created_at,
        }
        processing_status["documents"].append(doc_status)

    # Add face matching results if available
    if verification.face_match_score is not None:
        processing_status["face_matching"] = {
            "similarity_score": verification.face_match_score,
            "threshold": verification.face_match_threshold,
            "is_match": verification.face_match_score
            >= verification.face_match_threshold,
        }

    # Add extracted data summary if available
    if verification.extracted_data:
        processing_status["extracted_data_summary"] = {
            "has_cedula_number": bool(
                verification.extracted_data.get("cedula_data", {}).get("cedula_number")
            ),
            "has_name": bool(
                verification.extracted_data.get("cedula_data", {}).get("name")
            ),
            "has_birth_date": bool(
                verification.extracted_data.get("cedula_data", {}).get("birth_date")
            ),
            "parsing_confidence": verification.extracted_data.get(
                "cedula_data", {}
            ).get("parsing_confidence", 0),
        }

    return processing_status


@router.post(
    "/verification/{verification_id}/resubmit", response_model=VerificationResponse
)
async def resubmit_verification(
    verification_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Resubmit a rejected or expired verification."""

    # Get verification
    verification_result = await db.execute(
        select(IdentityVerification).where(
            IdentityVerification.id == verification_id,
            IdentityVerification.user_id == current_user.id,
            IdentityVerification.is_deleted == False,
        )
    )
    verification = verification_result.scalar_one_or_none()

    if not verification:
        raise VerificationNotFoundError("Verification not found or access denied")

    # Check if verification can be resubmitted
    if not verification.can_resubmit:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Verification cannot be resubmitted in current status",
        )

    # Reset verification status
    previous_status = verification.verification_status
    verification.verification_status = VerificationStatus.PENDING
    verification.rejection_reason = None
    verification.admin_notes = None
    verification.verified_by = None
    verification.verified_at = None
    verification.processing_attempts = 0
    verification.last_processing_error = None

    # Extend expiration
    verification.expires_at = datetime.utcnow() + timedelta(days=730)

    await db.commit()

    # Create audit entry
    audit = VerificationAudit(
        verification_id=verification_id,
        action="resubmitted",
        actor_id=current_user.id,
        actor_type="user",
        previous_status=previous_status.value,
        new_status=VerificationStatus.PENDING.value,
    )
    db.add(audit)
    await db.commit()

    logger.info(
        f"Verification resubmitted: {verification_id} by user {current_user.id}"
    )

    return VerificationResponse.from_orm(verification)


# Admin endpoints
@router.get("/admin/verification/pending", response_model=VerificationListResponse)
async def get_pending_verifications(
    limit: int = 20,
    offset: int = 0,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get pending verifications for admin review."""

    if not current_user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Admin access required"
        )

    # Get pending verifications
    query = (
        select(IdentityVerification)
        .where(
            IdentityVerification.verification_status == VerificationStatus.UNDER_REVIEW,
            IdentityVerification.is_deleted == False,
        )
        .order_by(desc(IdentityVerification.created_at))
    )

    query = query.offset(offset).limit(limit)
    query = query.options(joinedload(IdentityVerification.user))

    result = await db.execute(query)
    verifications = result.scalars().all()

    # Get total count
    count_result = await db.execute(
        select(func.count(IdentityVerification.id)).where(
            IdentityVerification.verification_status == VerificationStatus.UNDER_REVIEW,
            IdentityVerification.is_deleted == False,
        )
    )
    total = count_result.scalar()

    return VerificationListResponse(
        verifications=[VerificationResponse.from_orm(v) for v in verifications],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.post("/admin/verification/{verification_id}/approve")
async def approve_verification(
    verification_id: UUID,
    admin_notes: Optional[str] = Form(None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Approve a verification (admin only)."""

    if not current_user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Admin access required"
        )

    # Get verification
    verification_result = await db.execute(
        select(IdentityVerification).where(
            IdentityVerification.id == verification_id,
            IdentityVerification.is_deleted == False,
        )
    )
    verification = verification_result.scalar_one_or_none()

    if not verification:
        raise VerificationNotFoundError("Verification not found")

    # Update verification
    previous_status = verification.verification_status
    verification.verification_status = VerificationStatus.APPROVED
    verification.verified_by = current_user.id
    verification.verified_at = datetime.utcnow()
    verification.admin_notes = admin_notes

    # Update user verification status
    if verification.verification_type == VerificationType.CEDULA:
        user_profile_result = await db.execute(
            select(User).where(User.id == verification.user_id)
        )
        user = user_profile_result.scalar_one()
        if user.profile:
            user.profile.cedula_verified = True

    await db.commit()

    # Create audit entry
    audit = VerificationAudit(
        verification_id=verification_id,
        action="approved",
        actor_id=current_user.id,
        actor_type="admin",
        previous_status=previous_status.value,
        new_status=VerificationStatus.APPROVED.value,
        details={"admin_notes": admin_notes},
    )
    db.add(audit)
    await db.commit()

    logger.info(f"Verification approved: {verification_id} by admin {current_user.id}")

    return JSONResponse(
        content={"success": True, "message": "Verification approved"},
        status_code=status.HTTP_200_OK,
    )


@router.post("/admin/verification/{verification_id}/reject")
async def reject_verification(
    verification_id: UUID,
    rejection_reason: str = Form(...),
    admin_notes: Optional[str] = Form(None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Reject a verification (admin only)."""

    if not current_user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Admin access required"
        )

    # Get verification
    verification_result = await db.execute(
        select(IdentityVerification).where(
            IdentityVerification.id == verification_id,
            IdentityVerification.is_deleted == False,
        )
    )
    verification = verification_result.scalar_one_or_none()

    if not verification:
        raise VerificationNotFoundError("Verification not found")

    # Update verification
    previous_status = verification.verification_status
    verification.verification_status = VerificationStatus.REJECTED
    verification.verified_by = current_user.id
    verification.verified_at = datetime.utcnow()
    verification.rejection_reason = rejection_reason
    verification.admin_notes = admin_notes

    await db.commit()

    # Create audit entry
    audit = VerificationAudit(
        verification_id=verification_id,
        action="rejected",
        actor_id=current_user.id,
        actor_type="admin",
        previous_status=previous_status.value,
        new_status=VerificationStatus.REJECTED.value,
        details={"rejection_reason": rejection_reason, "admin_notes": admin_notes},
    )
    db.add(audit)
    await db.commit()

    logger.info(f"Verification rejected: {verification_id} by admin {current_user.id}")

    return JSONResponse(
        content={"success": True, "message": "Verification rejected"},
        status_code=status.HTTP_200_OK,
    )


@router.get("/verification/processing-queue/status")
async def get_processing_queue_status_endpoint(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get processing queue status (admin only)."""

    if not current_user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Admin access required"
        )

    from ..services.document_processing_tasks import get_processing_queue_status

    status_info = await get_processing_queue_status()
    return status_info


@router.post("/verification/{verification_id}/reprocess")
async def reprocess_verification(
    verification_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Manually trigger reprocessing of a verification (admin only)."""

    if not current_user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Admin access required"
        )

    # Get verification
    verification_result = await db.execute(
        select(IdentityVerification).where(
            IdentityVerification.id == verification_id,
            IdentityVerification.is_deleted == False,
        )
    )
    verification = verification_result.scalar_one_or_none()

    if not verification:
        raise VerificationNotFoundError("Verification not found")

    # Reset processing status
    verification.verification_status = VerificationStatus.PROCESSING
    verification.processing_attempts += 1
    verification.last_processing_error = None

    await db.commit()

    # Trigger background processing
    from ..services.document_processing_tasks import trigger_document_processing

    processing_triggered = await trigger_document_processing(verification_id)

    if not processing_triggered:
        verification.verification_status = VerificationStatus.UNDER_REVIEW
        verification.last_processing_error = "Failed to trigger reprocessing"
        await db.commit()

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to trigger reprocessing",
        )

    # Create audit entry
    audit = VerificationAudit(
        verification_id=verification_id,
        action="reprocessing_triggered",
        actor_id=current_user.id,
        actor_type="admin",
        new_status=VerificationStatus.PROCESSING.value,
        details={"triggered_by": current_user.full_name},
    )
    db.add(audit)
    await db.commit()

    logger.info(
        f"Reprocessing triggered for verification {verification_id} by admin {current_user.id}"
    )

    return JSONResponse(
        content={"success": True, "message": "Reprocessing triggered successfully"},
        status_code=status.HTTP_200_OK,
    )
