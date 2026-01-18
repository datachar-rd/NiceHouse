"""Admin verification management endpoints."""

import logging
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import and_, case, desc, func, select, update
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
    AdminVerificationAction,
    VerificationListResponse,
    VerificationResponse,
    VerificationStatsResponse,
)
from ..utils.exceptions import NiceHouseError

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/admin/verification", tags=["Admin Verification"])


class AdminVerificationError(NiceHouseError):
    """Admin verification errors."""

    pass


class InsufficientPermissionsError(AdminVerificationError):
    """User lacks admin permissions."""

    error_code = "INSUFFICIENT_PERMISSIONS"


def require_admin(current_user: User = Depends(get_current_user)) -> User:
    """Require admin permissions."""
    if not current_user.is_admin:
        raise InsufficientPermissionsError("Admin access required")
    return current_user


@router.get("/stats", response_model=VerificationStatsResponse)
async def get_verification_stats(
    days: int = Query(30, description="Number of days to analyze"),
    admin_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    """Get verification statistics for admin dashboard."""

    # Date range for analysis
    end_date = datetime.utcnow()
    start_date = end_date - timedelta(days=days)

    # Total verifications
    total_result = await db.execute(
        select(func.count(IdentityVerification.id)).where(
            IdentityVerification.is_deleted == False
        )
    )
    total_verifications = total_result.scalar() or 0

    # Status counts
    status_counts_result = await db.execute(
        select(
            IdentityVerification.verification_status,
            func.count(IdentityVerification.id),
        )
        .where(IdentityVerification.is_deleted == False)
        .group_by(IdentityVerification.verification_status)
    )

    status_counts = {status.value: 0 for status in VerificationStatus}
    for status, count in status_counts_result:
        status_counts[status.value] = count

    # Calculate approval rate
    completed_verifications = (
        status_counts[VerificationStatus.APPROVED.value]
        + status_counts[VerificationStatus.REJECTED.value]
    )
    approval_rate = (
        (
            status_counts[VerificationStatus.APPROVED.value]
            / completed_verifications
            * 100
        )
        if completed_verifications > 0
        else 0
    )

    # Average processing time for completed verifications
    processing_time_result = await db.execute(
        select(
            func.avg(
                func.extract(
                    "epoch",
                    IdentityVerification.verified_at - IdentityVerification.created_at,
                )
                / 3600
            )
        ).where(
            and_(
                IdentityVerification.verified_at.is_not(None),
                IdentityVerification.created_at >= start_date,
                IdentityVerification.is_deleted == False,
            )
        )
    )
    avg_processing_time = processing_time_result.scalar() or 0

    # Recent trends (compare with previous period)
    previous_start = start_date - timedelta(days=days)
    previous_total_result = await db.execute(
        select(func.count(IdentityVerification.id)).where(
            and_(
                IdentityVerification.created_at >= previous_start,
                IdentityVerification.created_at < start_date,
                IdentityVerification.is_deleted == False,
            )
        )
    )
    previous_total = previous_total_result.scalar() or 0

    # Calculate growth rate
    growth_rate = (
        ((total_verifications - previous_total) / previous_total * 100)
        if previous_total > 0
        else 0
    )

    return VerificationStatsResponse(
        total_verifications=total_verifications,
        pending_count=status_counts[VerificationStatus.PENDING.value],
        processing_count=status_counts[VerificationStatus.PROCESSING.value],
        under_review_count=status_counts[VerificationStatus.UNDER_REVIEW.value],
        approved_count=status_counts[VerificationStatus.APPROVED.value],
        rejected_count=status_counts[VerificationStatus.REJECTED.value],
        expired_count=status_counts[VerificationStatus.EXPIRED.value],
        approval_rate=approval_rate,
        average_processing_time_hours=avg_processing_time,
        growth_rate=growth_rate,
        period_days=days,
    )


@router.get("/pending", response_model=VerificationListResponse)
async def get_pending_verifications(
    status: Optional[VerificationStatus] = Query(None, description="Filter by status"),
    priority: Optional[str] = Query(None, description="Filter by priority"),
    verification_type: Optional[VerificationType] = Query(
        None, description="Filter by type"
    ),
    limit: int = Query(20, le=100),
    offset: int = Query(0, ge=0),
    admin_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    """Get verifications pending admin review."""

    # Build query
    query = select(IdentityVerification).where(IdentityVerification.is_deleted == False)

    # Apply filters
    if status:
        query = query.where(IdentityVerification.verification_status == status)
    else:
        # Default to verifications needing attention
        query = query.where(
            IdentityVerification.verification_status.in_(
                [VerificationStatus.UNDER_REVIEW, VerificationStatus.PROCESSING]
            )
        )

    if verification_type:
        query = query.where(IdentityVerification.verification_type == verification_type)

    # Add priority calculation (based on processing time and risk factors)
    query = query.add_columns(
        case(
            (
                and_(
                    IdentityVerification.created_at
                    < datetime.utcnow() - timedelta(hours=24),
                    IdentityVerification.processing_attempts >= 2,
                ),
                "high",
            ),
            (
                IdentityVerification.created_at
                < datetime.utcnow() - timedelta(hours=12),
                "medium",
            ),
            else_="low",
        ).label("priority")
    )

    # Order by priority and creation date
    query = query.order_by(
        case(("high", 1), ("medium", 2), ("low", 3)),
        desc(IdentityVerification.created_at),
    )

    # Add pagination
    query = query.offset(offset).limit(limit)

    # Include related data
    query = query.options(
        joinedload(IdentityVerification.user),
        selectinload(IdentityVerification.documents),
    )

    result = await db.execute(query)
    verifications_with_priority = result.all()

    # Get total count
    count_query = select(func.count(IdentityVerification.id)).where(
        IdentityVerification.is_deleted == False
    )
    if status:
        count_query = count_query.where(
            IdentityVerification.verification_status == status
        )
    else:
        count_query = count_query.where(
            IdentityVerification.verification_status.in_(
                [VerificationStatus.UNDER_REVIEW, VerificationStatus.PROCESSING]
            )
        )

    if verification_type:
        count_query = count_query.where(
            IdentityVerification.verification_type == verification_type
        )

    count_result = await db.execute(count_query)
    total = count_result.scalar() or 0

    # Format response
    verifications = []
    for verification, priority in verifications_with_priority:
        verification_dict = VerificationResponse.from_orm(verification).dict()
        verification_dict["priority"] = priority
        verification_dict["user_name"] = verification.user.full_name
        verification_dict["user_email"] = verification.user.email
        verifications.append(verification_dict)

    return VerificationListResponse(
        verifications=verifications, total=total, limit=limit, offset=offset
    )


@router.get("/{verification_id}/details")
async def get_verification_details(
    verification_id: UUID,
    admin_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    """Get detailed verification information for admin review."""

    # Get verification with all related data
    result = await db.execute(
        select(IdentityVerification)
        .where(
            and_(
                IdentityVerification.id == verification_id,
                IdentityVerification.is_deleted == False,
            )
        )
        .options(
            joinedload(IdentityVerification.user),
            selectinload(IdentityVerification.documents),
            joinedload(IdentityVerification.verified_by_admin),
        )
    )
    verification = result.scalar_one_or_none()

    if not verification:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Verification not found"
        )

    # Get cédula validation if available
    cedula_validation = None
    if verification.verification_type == VerificationType.CEDULA:
        cedula_result = await db.execute(
            select(CedulaValidation).where(
                and_(
                    CedulaValidation.verification_id == verification_id,
                    CedulaValidation.is_deleted == False,
                )
            )
        )
        cedula_validation = cedula_result.scalar_one_or_none()

    # Get audit trail
    audit_result = await db.execute(
        select(VerificationAudit)
        .where(VerificationAudit.verification_id == verification_id)
        .options(joinedload(VerificationAudit.actor))
        .order_by(desc(VerificationAudit.created_at))
    )
    audit_trail = audit_result.scalars().all()

    # Calculate risk score based on various factors
    risk_score = calculate_risk_score(verification)

    # Format response
    response = {
        "verification": VerificationResponse.from_orm(verification).dict(),
        "user": {
            "id": verification.user.id,
            "name": verification.user.full_name,
            "email": verification.user.email,
            "created_at": verification.user.created_at,
            "verification_history_count": len(verification.user.verifications),
        },
        "cedula_validation": cedula_validation.dict() if cedula_validation else None,
        "audit_trail": [
            {
                "action": audit.action,
                "actor_name": audit.actor.full_name if audit.actor else "System",
                "actor_type": audit.actor_type,
                "previous_status": audit.previous_status,
                "new_status": audit.new_status,
                "details": audit.details,
                "created_at": audit.created_at,
            }
            for audit in audit_trail
        ],
        "risk_assessment": {
            "risk_score": risk_score,
            "risk_level": get_risk_level(risk_score),
            "risk_factors": get_risk_factors(verification),
        },
    }

    return response


@router.post("/{verification_id}/approve")
async def approve_verification(
    verification_id: UUID,
    action: AdminVerificationAction,
    admin_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    """Approve a verification."""

    # Get verification
    result = await db.execute(
        select(IdentityVerification).where(
            and_(
                IdentityVerification.id == verification_id,
                IdentityVerification.is_deleted == False,
            )
        )
    )
    verification = result.scalar_one_or_none()

    if not verification:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Verification not found"
        )

    if verification.verification_status == VerificationStatus.APPROVED:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Verification already approved",
        )

    # Update verification
    previous_status = verification.verification_status
    verification.verification_status = VerificationStatus.APPROVED
    verification.verified_by = admin_user.id
    verification.verified_at = datetime.utcnow()
    verification.admin_notes = action.notes
    verification.expires_at = datetime.utcnow() + timedelta(days=730)  # 2 years

    # Update user verification status
    user_result = await db.execute(select(User).where(User.id == verification.user_id))
    user = user_result.scalar_one()
    user.is_verified = True
    user.verification_level = "full"

    await db.commit()

    # Create audit entry
    audit = VerificationAudit(
        verification_id=verification_id,
        action="approved",
        actor_id=admin_user.id,
        actor_type="admin",
        previous_status=previous_status.value,
        new_status=VerificationStatus.APPROVED.value,
        details={"admin_notes": action.notes, "approved_by": admin_user.full_name},
    )
    db.add(audit)
    await db.commit()

    logger.info(f"Verification approved: {verification_id} by admin {admin_user.id}")

    return {"success": True, "message": "Verification approved successfully"}


@router.post("/{verification_id}/reject")
async def reject_verification(
    verification_id: UUID,
    action: AdminVerificationAction,
    admin_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    """Reject a verification."""

    if not action.reason:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Rejection reason is required",
        )

    # Get verification
    result = await db.execute(
        select(IdentityVerification).where(
            and_(
                IdentityVerification.id == verification_id,
                IdentityVerification.is_deleted == False,
            )
        )
    )
    verification = result.scalar_one_or_none()

    if not verification:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Verification not found"
        )

    if verification.verification_status == VerificationStatus.REJECTED:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Verification already rejected",
        )

    # Update verification
    previous_status = verification.verification_status
    verification.verification_status = VerificationStatus.REJECTED
    verification.verified_by = admin_user.id
    verification.verified_at = datetime.utcnow()
    verification.rejection_reason = action.reason
    verification.admin_notes = action.notes

    await db.commit()

    # Create audit entry
    audit = VerificationAudit(
        verification_id=verification_id,
        action="rejected",
        actor_id=admin_user.id,
        actor_type="admin",
        previous_status=previous_status.value,
        new_status=VerificationStatus.REJECTED.value,
        details={
            "rejection_reason": action.reason,
            "admin_notes": action.notes,
            "rejected_by": admin_user.full_name,
        },
    )
    db.add(audit)
    await db.commit()

    logger.info(f"Verification rejected: {verification_id} by admin {admin_user.id}")

    return {"success": True, "message": "Verification rejected successfully"}


@router.post("/{verification_id}/request-additional")
async def request_additional_documents(
    verification_id: UUID,
    action: AdminVerificationAction,
    admin_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    """Request additional documents from user."""

    # Get verification
    result = await db.execute(
        select(IdentityVerification).where(
            and_(
                IdentityVerification.id == verification_id,
                IdentityVerification.is_deleted == False,
            )
        )
    )
    verification = result.scalar_one_or_none()

    if not verification:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Verification not found"
        )

    # Update verification status
    previous_status = verification.verification_status
    verification.verification_status = VerificationStatus.PENDING
    verification.admin_notes = action.notes
    verification.processing_attempts += 1

    await db.commit()

    # Create audit entry
    audit = VerificationAudit(
        verification_id=verification_id,
        action="additional_documents_requested",
        actor_id=admin_user.id,
        actor_type="admin",
        previous_status=previous_status.value,
        new_status=VerificationStatus.PENDING.value,
        details={
            "reason": action.reason,
            "admin_notes": action.notes,
            "requested_by": admin_user.full_name,
        },
    )
    db.add(audit)
    await db.commit()

    logger.info(
        f"Additional documents requested: {verification_id} by admin {admin_user.id}"
    )

    return {"success": True, "message": "Additional documents requested"}


def calculate_risk_score(verification: IdentityVerification) -> float:
    """Calculate risk score for verification."""

    risk_score = 0.0

    # Face match score factor
    if verification.face_match_score:
        if verification.face_match_score < 0.6:
            risk_score += 0.4
        elif verification.face_match_score < 0.8:
            risk_score += 0.2
    else:
        risk_score += 0.3  # No face match available

    # OCR confidence factor
    if verification.documents:
        avg_ocr_confidence = sum(
            doc.ocr_confidence or 0 for doc in verification.documents
        ) / len(verification.documents)

        if avg_ocr_confidence < 0.6:
            risk_score += 0.3
        elif avg_ocr_confidence < 0.8:
            risk_score += 0.1

    # Processing attempts factor
    if verification.processing_attempts > 2:
        risk_score += 0.2
    elif verification.processing_attempts > 1:
        risk_score += 0.1

    # Time factor (old submissions might be suspicious)
    days_old = (datetime.utcnow() - verification.created_at).days
    if days_old > 30:
        risk_score += 0.1

    return min(1.0, risk_score)


def get_risk_level(risk_score: float) -> str:
    """Get risk level from score."""
    if risk_score < 0.3:
        return "low"
    elif risk_score < 0.7:
        return "medium"
    else:
        return "high"


def get_risk_factors(verification: IdentityVerification) -> List[str]:
    """Get list of risk factors for verification."""

    factors = []

    # Face match issues
    if verification.face_match_score:
        if verification.face_match_score < 0.6:
            factors.append("Low face match confidence")
        elif verification.face_match_score < 0.8:
            factors.append("Moderate face match confidence")
    else:
        factors.append("Face matching not completed")

    # Document quality issues
    if verification.documents:
        low_quality_docs = [
            doc
            for doc in verification.documents
            if doc.quality_score and doc.quality_score < 0.6
        ]
        if low_quality_docs:
            factors.append(f"{len(low_quality_docs)} document(s) with low quality")

        low_ocr_docs = [
            doc
            for doc in verification.documents
            if doc.ocr_confidence and doc.ocr_confidence < 0.6
        ]
        if low_ocr_docs:
            factors.append(f"{len(low_ocr_docs)} document(s) with low OCR confidence")

    # Processing issues
    if verification.processing_attempts > 2:
        factors.append("Multiple processing attempts")

    # Time factors
    days_old = (datetime.utcnow() - verification.created_at).days
    if days_old > 30:
        factors.append("Old verification submission")

    return factors


@router.get("/audit")
async def get_audit_trail(
    verification_id: Optional[UUID] = Query(
        None, description="Filter by verification ID"
    ),
    action: Optional[str] = Query(None, description="Filter by action type"),
    actor_type: Optional[str] = Query(None, description="Filter by actor type"),
    date_range: str = Query("7d", description="Date range filter"),
    limit: int = Query(50, le=100),
    offset: int = Query(0, ge=0),
    admin_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    """Get audit trail for verification activities."""

    # Calculate date range
    end_date = datetime.utcnow()
    if date_range == "1d":
        start_date = end_date - timedelta(days=1)
    elif date_range == "7d":
        start_date = end_date - timedelta(days=7)
    elif date_range == "30d":
        start_date = end_date - timedelta(days=30)
    elif date_range == "90d":
        start_date = end_date - timedelta(days=90)
    else:  # all
        start_date = datetime(2020, 1, 1)  # Far back date

    # Build query
    query = select(VerificationAudit).where(VerificationAudit.created_at >= start_date)

    # Apply filters
    if verification_id:
        query = query.where(VerificationAudit.verification_id == verification_id)

    if action:
        query = query.where(VerificationAudit.action == action)

    if actor_type:
        query = query.where(VerificationAudit.actor_type == actor_type)

    # Order by creation date (newest first)
    query = query.order_by(desc(VerificationAudit.created_at))

    # Add pagination
    query = query.offset(offset).limit(limit)

    # Include actor information
    query = query.options(joinedload(VerificationAudit.actor))

    result = await db.execute(query)
    audit_entries = result.scalars().all()

    # Get total count
    count_query = select(func.count(VerificationAudit.id)).where(
        VerificationAudit.created_at >= start_date
    )
    if verification_id:
        count_query = count_query.where(
            VerificationAudit.verification_id == verification_id
        )
    if action:
        count_query = count_query.where(VerificationAudit.action == action)
    if actor_type:
        count_query = count_query.where(VerificationAudit.actor_type == actor_type)

    count_result = await db.execute(count_query)
    total = count_result.scalar() or 0

    # Format response
    entries = []
    for audit in audit_entries:
        entries.append(
            {
                "id": audit.id,
                "verificationId": audit.verification_id,
                "action": audit.action,
                "actorName": audit.actor.full_name if audit.actor else "Sistema",
                "actorType": audit.actor_type,
                "previousStatus": audit.previous_status,
                "newStatus": audit.new_status,
                "details": audit.details or {},
                "createdAt": audit.created_at.isoformat(),
            }
        )

    return {"entries": entries, "total": total, "limit": limit, "offset": offset}


@router.get("/audit/export")
async def export_audit_trail(
    format: str = Query("csv", description="Export format (csv, pdf)"),
    verification_id: Optional[UUID] = Query(
        None, description="Filter by verification ID"
    ),
    action: Optional[str] = Query(None, description="Filter by action type"),
    actor_type: Optional[str] = Query(None, description="Filter by actor type"),
    date_range: str = Query("30d", description="Date range filter"),
    admin_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    """Export audit trail data."""

    # This would implement CSV/PDF export functionality
    # For now, return a placeholder response
    from fastapi.responses import Response

    if format == "csv":
        # Generate CSV content
        csv_content = "ID,Verification ID,Action,Actor,Actor Type,Previous Status,New Status,Created At\n"

        # Add audit entries (simplified for demo)
        csv_content += "sample-id,sample-verification-id,approved,Admin User,admin,under_review,approved,2024-01-01T00:00:00\n"

        return Response(
            content=csv_content,
            media_type="text/csv",
            headers={"Content-Disposition": "attachment; filename=audit-trail.csv"},
        )

    # For PDF format, would use a PDF generation library
    return {"message": "PDF export not implemented yet"}


@router.get("/analytics")
async def get_verification_analytics(
    period: str = Query("30d", description="Analysis period"),
    admin_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    """Get comprehensive verification analytics."""

    # Calculate date range
    end_date = datetime.utcnow()
    if period == "7d":
        start_date = end_date - timedelta(days=7)
        previous_start = start_date - timedelta(days=7)
    elif period == "30d":
        start_date = end_date - timedelta(days=30)
        previous_start = start_date - timedelta(days=30)
    elif period == "90d":
        start_date = end_date - timedelta(days=90)
        previous_start = start_date - timedelta(days=90)
    else:  # 1y
        start_date = end_date - timedelta(days=365)
        previous_start = start_date - timedelta(days=365)

    # Overview metrics
    total_result = await db.execute(
        select(func.count(IdentityVerification.id)).where(
            and_(
                IdentityVerification.created_at >= start_date,
                IdentityVerification.is_deleted == False,
            )
        )
    )
    total_verifications = total_result.scalar() or 0

    # Previous period for comparison
    previous_total_result = await db.execute(
        select(func.count(IdentityVerification.id)).where(
            and_(
                IdentityVerification.created_at >= previous_start,
                IdentityVerification.created_at < start_date,
                IdentityVerification.is_deleted == False,
            )
        )
    )
    previous_total = previous_total_result.scalar() or 0

    growth_rate = (
        ((total_verifications - previous_total) / previous_total * 100)
        if previous_total > 0
        else 0
    )

    # Status counts
    status_counts_result = await db.execute(
        select(
            IdentityVerification.verification_status,
            func.count(IdentityVerification.id),
        )
        .where(
            and_(
                IdentityVerification.created_at >= start_date,
                IdentityVerification.is_deleted == False,
            )
        )
        .group_by(IdentityVerification.verification_status)
    )

    status_counts = {status.value: 0 for status in VerificationStatus}
    for status, count in status_counts_result:
        status_counts[status.value] = count

    # Calculate approval rate
    completed_verifications = (
        status_counts[VerificationStatus.APPROVED.value]
        + status_counts[VerificationStatus.REJECTED.value]
    )
    approval_rate = (
        (
            status_counts[VerificationStatus.APPROVED.value]
            / completed_verifications
            * 100
        )
        if completed_verifications > 0
        else 0
    )

    # Average processing time
    processing_time_result = await db.execute(
        select(
            func.avg(
                func.extract(
                    "epoch",
                    IdentityVerification.verified_at - IdentityVerification.created_at,
                )
                / 3600
            )
        ).where(
            and_(
                IdentityVerification.verified_at.is_not(None),
                IdentityVerification.created_at >= start_date,
                IdentityVerification.is_deleted == False,
            )
        )
    )
    avg_processing_time = processing_time_result.scalar() or 0

    # Daily trends (last 30 days)
    daily_trends = []
    for i in range(30):
        day_start = end_date - timedelta(days=i + 1)
        day_end = end_date - timedelta(days=i)

        day_stats_result = await db.execute(
            select(
                func.count(
                    case(
                        (
                            IdentityVerification.verification_status
                            == VerificationStatus.PENDING,
                            1,
                        )
                    )
                ).label("submitted"),
                func.count(
                    case(
                        (
                            IdentityVerification.verification_status
                            == VerificationStatus.APPROVED,
                            1,
                        )
                    )
                ).label("approved"),
                func.count(
                    case(
                        (
                            IdentityVerification.verification_status
                            == VerificationStatus.REJECTED,
                            1,
                        )
                    )
                ).label("rejected"),
            ).where(
                and_(
                    IdentityVerification.created_at >= day_start,
                    IdentityVerification.created_at < day_end,
                    IdentityVerification.is_deleted == False,
                )
            )
        )

        day_stats = day_stats_result.first()
        daily_trends.append(
            {
                "date": day_start.isoformat(),
                "submitted": day_stats.submitted or 0,
                "approved": day_stats.approved or 0,
                "rejected": day_stats.rejected or 0,
            }
        )

    # Performance by type
    type_performance_result = await db.execute(
        select(
            IdentityVerification.verification_type,
            func.avg(
                func.extract(
                    "epoch",
                    IdentityVerification.verified_at - IdentityVerification.created_at,
                )
                / 3600
            ).label("avg_hours"),
            func.count(
                case(
                    (
                        IdentityVerification.verification_status
                        == VerificationStatus.APPROVED,
                        1,
                    )
                )
            ).label("approved"),
            func.count(IdentityVerification.id).label("total"),
        )
        .where(
            and_(
                IdentityVerification.created_at >= start_date,
                IdentityVerification.verified_at.is_not(None),
                IdentityVerification.is_deleted == False,
            )
        )
        .group_by(IdentityVerification.verification_type)
    )

    type_performance = []
    approval_rates_by_type = []
    for row in type_performance_result:
        type_performance.append(
            {"type": row.verification_type.value, "averageHours": row.avg_hours or 0}
        )
        approval_rates_by_type.append(
            {
                "type": row.verification_type.value,
                "approvalRate": (
                    (row.approved / row.total * 100) if row.total > 0 else 0
                ),
                "totalCount": row.total,
            }
        )

    # Rejection reasons
    rejection_reasons_result = await db.execute(
        select(
            IdentityVerification.rejection_reason,
            func.count(IdentityVerification.id).label("count"),
        )
        .where(
            and_(
                IdentityVerification.verification_status == VerificationStatus.REJECTED,
                IdentityVerification.created_at >= start_date,
                IdentityVerification.rejection_reason.is_not(None),
                IdentityVerification.is_deleted == False,
            )
        )
        .group_by(IdentityVerification.rejection_reason)
        .order_by(desc(func.count(IdentityVerification.id)))
    )

    total_rejections = status_counts[VerificationStatus.REJECTED.value]
    rejection_reasons = []
    for reason, count in rejection_reasons_result:
        rejection_reasons.append(
            {
                "reason": reason,
                "count": count,
                "percentage": (
                    (count / total_rejections * 100) if total_rejections > 0 else 0
                ),
            }
        )

    # Risk distribution (simplified calculation)
    risk_distribution = {
        "low": int(total_verifications * 0.6),  # Assume 60% low risk
        "medium": int(total_verifications * 0.3),  # 30% medium risk
        "high": int(total_verifications * 0.1),  # 10% high risk
    }

    # SLA compliance (assume 24h SLA)
    sla_compliance_result = await db.execute(
        select(
            func.count(
                case(
                    (
                        func.extract(
                            "epoch",
                            IdentityVerification.verified_at
                            - IdentityVerification.created_at,
                        )
                        <= 86400,
                        1,
                    )
                )
            ).label("within_sla"),
            func.count(IdentityVerification.id).label("total"),
        ).where(
            and_(
                IdentityVerification.verified_at.is_not(None),
                IdentityVerification.created_at >= start_date,
                IdentityVerification.is_deleted == False,
            )
        )
    )

    sla_stats = sla_compliance_result.first()
    sla_compliance = (
        (sla_stats.within_sla / sla_stats.total * 100) if sla_stats.total > 0 else 100
    )

    # Overdue verifications
    overdue_result = await db.execute(
        select(func.count(IdentityVerification.id)).where(
            and_(
                IdentityVerification.verification_status.in_(
                    [
                        VerificationStatus.PENDING,
                        VerificationStatus.PROCESSING,
                        VerificationStatus.UNDER_REVIEW,
                    ]
                ),
                IdentityVerification.created_at
                < datetime.utcnow() - timedelta(hours=24),
                IdentityVerification.is_deleted == False,
            )
        )
    )
    overdue_verifications = overdue_result.scalar() or 0

    return {
        "overview": {
            "totalVerifications": total_verifications,
            "approvalRate": approval_rate,
            "averageProcessingTime": avg_processing_time,
            "pendingCount": status_counts[VerificationStatus.PENDING.value]
            + status_counts[VerificationStatus.PROCESSING.value]
            + status_counts[VerificationStatus.UNDER_REVIEW.value],
            "growthRate": growth_rate,
        },
        "trends": {
            "daily": daily_trends,
            "weekly": [],  # Could implement weekly aggregation
            "monthly": [],  # Could implement monthly aggregation
        },
        "performance": {
            "averageProcessingTimeByType": type_performance,
            "approvalRateByType": approval_rates_by_type,
            "rejectionReasons": rejection_reasons,
        },
        "compliance": {
            "slaCompliance": sla_compliance,
            "overdueVerifications": overdue_verifications,
            "riskDistribution": risk_distribution,
        },
    }


@router.get("/reports/{report_type}")
async def generate_verification_report(
    report_type: str,
    period: str = Query("30d", description="Report period"),
    format: str = Query("pdf", description="Report format"),
    admin_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    """Generate verification reports."""

    # This would implement report generation functionality
    # For now, return a placeholder response
    from fastapi.responses import Response

    if format == "pdf":
        # Generate PDF content (placeholder)
        pdf_content = b"PDF report content would go here"

        return Response(
            content=pdf_content,
            media_type="application/pdf",
            headers={
                "Content-Disposition": f"attachment; filename=verification-{report_type}-report.pdf"
            },
        )

    return {"message": f"Report generation for {report_type} not implemented yet"}
