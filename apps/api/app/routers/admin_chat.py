"""
Admin chat moderation endpoints.
Provides administrative tools for chat oversight and moderation.
"""

import logging
from datetime import datetime
from typing import Any, Dict, List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from sqlalchemy import and_, desc, func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from ..auth.dependencies import get_current_user
from ..database import get_db
from ..models.chat import ChatReport, Conversation, Message
from ..models.user import User
from ..schemas.chat import ChatReportResponse
from ..services.admin_moderation_service import (
    AdminAction,
    ReportStatus,
    admin_moderation_service,
)
from ..services.chat_moderation_service import chat_moderation_service
from ..services.user_blocking_service import user_blocking_service
from ..utils.exceptions import NiceHouseError

logger = logging.getLogger(__name__)

router = APIRouter(tags=["Admin Chat Moderation"], prefix="/admin/chat")


class AdminProcessReportRequest(BaseModel):
    """Request schema for processing reports."""

    action: str = Field(..., description="Admin action to take")
    notes: Optional[str] = Field(None, description="Admin notes")
    additional_actions: Optional[List[Dict[str, Any]]] = Field(
        None, description="Additional actions"
    )


class AdminModerationStatsResponse(BaseModel):
    """Response schema for moderation statistics."""

    reports: Dict[str, int]
    actions: Dict[str, int]
    top_admins: Dict[str, int]
    top_report_types: Dict[str, int]
    response_times: Dict[str, float]
    period_days: int


def require_admin_role(current_user: User = Depends(get_current_user)) -> User:
    """Dependency to require admin role."""
    if not current_user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Admin access required"
        )
    return current_user


@router.get("/reports/pending")
async def get_pending_reports(
    limit: int = Query(default=50, le=100),
    offset: int = Query(default=0, ge=0),
    report_type: Optional[str] = Query(default=None),
    priority: Optional[str] = Query(default=None),
    admin_user: User = Depends(require_admin_role),
    db: AsyncSession = Depends(get_db),
):
    """Get pending reports for admin review."""

    result = await admin_moderation_service.get_pending_reports(
        limit=limit, offset=offset, report_type=report_type, priority=priority, db=db
    )

    return result


@router.post("/reports/{report_id}/process")
async def process_report(
    report_id: UUID,
    request: AdminProcessReportRequest,
    admin_user: User = Depends(require_admin_role),
    db: AsyncSession = Depends(get_db),
):
    """Process a report with admin action."""

    try:
        # Validate action
        try:
            action = AdminAction(request.action)
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid action: {request.action}",
            )

        result = await admin_moderation_service.process_report(
            report_id=report_id,
            admin_id=admin_user.id,
            action=action,
            notes=request.notes,
            additional_actions=request.additional_actions,
            db=db,
        )

        return result

    except NiceHouseError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.get("/reports/{report_id}")
async def get_report_details(
    report_id: UUID,
    admin_user: User = Depends(require_admin_role),
    db: AsyncSession = Depends(get_db),
):
    """Get detailed information about a specific report."""

    # Get report with all related data
    report_result = await db.execute(
        select(ChatReport)
        .options(
            joinedload(ChatReport.reporter),
            joinedload(ChatReport.reported_user),
            joinedload(ChatReport.message),
            joinedload(ChatReport.conversation),
            joinedload(ChatReport.reviewer),
        )
        .where(ChatReport.id == report_id, ChatReport.is_deleted == False)
    )
    report = report_result.scalar_one_or_none()

    if not report:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Report not found"
        )

    # Get user moderation history
    user_history = await admin_moderation_service.get_user_moderation_history(
        report.reported_user_id, db
    )

    # Get similar reports
    similar_reports = await db.execute(
        select(ChatReport)
        .where(
            ChatReport.reported_user_id == report.reported_user_id,
            ChatReport.id != report_id,
            ChatReport.created_at >= datetime.utcnow() - timedelta(days=30),
        )
        .limit(10)
    )
    similar_reports = similar_reports.scalars().all()

    return {
        "report": ChatReportResponse.from_orm(report),
        "user_history": user_history,
        "similar_reports": [ChatReportResponse.from_orm(r) for r in similar_reports],
        "context": {
            "reporter_verified": (
                report.reporter.is_verified if report.reporter else False
            ),
            "reported_user_verified": (
                report.reported_user.is_verified if report.reported_user else False
            ),
            "conversation_message_count": 0,  # TODO: Add message count
            "report_age_hours": (datetime.utcnow() - report.created_at).total_seconds()
            / 3600,
        },
    }


@router.delete("/messages/{message_id}")
async def delete_message_admin(
    message_id: UUID,
    reason: str = Query(..., description="Reason for deletion"),
    admin_user: User = Depends(require_admin_role),
    db: AsyncSession = Depends(get_db),
):
    """Delete a message with admin override."""

    result = await admin_moderation_service.delete_message(
        message_id=message_id, admin_id=admin_user.id, reason=reason, db=db
    )

    if result["success"]:
        await db.commit()
        return JSONResponse(content=result, status_code=status.HTTP_200_OK)
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=result.get("error", "Failed to delete message"),
        )


@router.patch("/messages/{message_id}/flag")
async def flag_message_admin(
    message_id: UUID,
    reason: str = Query(..., description="Reason for flagging"),
    admin_user: User = Depends(require_admin_role),
    db: AsyncSession = Depends(get_db),
):
    """Flag a message for review."""

    result = await admin_moderation_service.flag_message(
        message_id=message_id, admin_id=admin_user.id, reason=reason, db=db
    )

    if result["success"]:
        await db.commit()
        return JSONResponse(content=result, status_code=status.HTTP_200_OK)
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=result.get("error", "Failed to flag message"),
        )


@router.post("/users/{user_id}/warn")
async def warn_user(
    user_id: UUID,
    reason: str = Query(..., description="Reason for warning"),
    admin_user: User = Depends(require_admin_role),
    db: AsyncSession = Depends(get_db),
):
    """Issue a warning to a user."""

    result = await admin_moderation_service.warn_user(
        user_id=user_id, admin_id=admin_user.id, reason=reason, db=db
    )

    return JSONResponse(content=result, status_code=status.HTTP_200_OK)


@router.post("/users/{user_id}/suspend")
async def suspend_user(
    user_id: UUID,
    duration_type: str = Query(
        default="medium", description="Suspension duration type"
    ),
    reason: str = Query(..., description="Reason for suspension"),
    admin_user: User = Depends(require_admin_role),
    db: AsyncSession = Depends(get_db),
):
    """Suspend a user from chat functionality."""

    result = await admin_moderation_service.suspend_user(
        user_id=user_id,
        admin_id=admin_user.id,
        duration_type=duration_type,
        reason=reason,
        db=db,
    )

    return JSONResponse(content=result, status_code=status.HTTP_200_OK)


@router.post("/users/{user_id}/ban")
async def ban_user(
    user_id: UUID,
    reason: str = Query(..., description="Reason for ban"),
    admin_user: User = Depends(require_admin_role),
    db: AsyncSession = Depends(get_db),
):
    """Permanently ban a user from the platform."""

    result = await admin_moderation_service.ban_user(
        user_id=user_id, admin_id=admin_user.id, reason=reason, db=db
    )

    if result["success"]:
        await db.commit()
        return JSONResponse(content=result, status_code=status.HTTP_200_OK)
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=result.get("error", "Failed to ban user"),
        )


@router.get("/users/{user_id}/history")
async def get_user_moderation_history(
    user_id: UUID,
    limit: int = Query(default=20, le=100),
    admin_user: User = Depends(require_admin_role),
    db: AsyncSession = Depends(get_db),
):
    """Get moderation history for a user."""

    history = await admin_moderation_service.get_user_moderation_history(
        user_id=user_id, db=db, limit=limit
    )

    return history


@router.get("/stats", response_model=AdminModerationStatsResponse)
async def get_moderation_stats(
    days: int = Query(default=30, ge=1, le=365),
    admin_user: User = Depends(require_admin_role),
):
    """Get comprehensive moderation statistics."""

    stats = await admin_moderation_service.get_moderation_dashboard_stats(days=days)

    return AdminModerationStatsResponse(**stats)


@router.get("/moderation-queue")
async def get_moderation_queue(
    limit: int = Query(default=20, le=100),
    offset: int = Query(default=0, ge=0),
    admin_user: User = Depends(require_admin_role),
    db: AsyncSession = Depends(get_db),
):
    """Get messages flagged for moderation review."""

    # Get flagged messages
    flagged_messages = await db.execute(
        select(Message)
        .options(joinedload(Message.sender), joinedload(Message.conversation))
        .where(
            Message.is_flagged == True,
            Message.moderated_by.is_(None),
            Message.is_deleted == False,
        )
        .order_by(desc(Message.created_at))
        .offset(offset)
        .limit(limit)
    )
    messages = flagged_messages.scalars().all()

    # Get total count
    count_result = await db.execute(
        select(func.count(Message.id)).where(
            Message.is_flagged == True,
            Message.moderated_by.is_(None),
            Message.is_deleted == False,
        )
    )
    total = count_result.scalar()

    return {
        "messages": [
            {
                "id": str(msg.id),
                "content": msg.content,
                "sender": {
                    "id": str(msg.sender.id),
                    "name": msg.sender.full_name,
                    "email": msg.sender.email,
                },
                "conversation_id": str(msg.conversation_id),
                "flagged_reason": msg.flagged_reason,
                "created_at": msg.created_at.isoformat(),
                "message_type": msg.message_type.value,
            }
            for msg in messages
        ],
        "total": total,
        "limit": limit,
        "offset": offset,
    }


@router.get("/auto-block-candidates")
async def get_auto_block_candidates(
    limit: int = Query(default=20, le=100),
    admin_user: User = Depends(require_admin_role),
    db: AsyncSession = Depends(get_db),
):
    """Get users who are candidates for auto-blocking based on reports and behavior."""

    # Get users with multiple recent reports
    candidates_query = await db.execute(
        select(
            ChatReport.reported_user_id,
            func.count(ChatReport.id).label("report_count"),
            func.max(ChatReport.created_at).label("latest_report"),
        )
        .where(
            ChatReport.created_at >= datetime.utcnow() - timedelta(days=7),
            ChatReport.status == "pending",
        )
        .group_by(ChatReport.reported_user_id)
        .having(func.count(ChatReport.id) >= 3)
        .order_by(desc(func.count(ChatReport.id)))
        .limit(limit)
    )
    candidates = candidates_query.all()

    # Enhance with user data and auto-block analysis
    enhanced_candidates = []
    for candidate in candidates:
        user_result = await db.execute(
            select(User).where(User.id == candidate.reported_user_id)
        )
        user = user_result.scalar_one_or_none()

        if user:
            # Check auto-block conditions
            auto_block_analysis = (
                await user_blocking_service.check_auto_block_conditions(user.id, db)
            )

            enhanced_candidates.append(
                {
                    "user": {
                        "id": str(user.id),
                        "name": user.full_name,
                        "email": user.email,
                        "is_verified": user.is_verified,
                        "created_at": user.created_at.isoformat(),
                    },
                    "report_count": candidate.report_count,
                    "latest_report": candidate.latest_report.isoformat(),
                    "auto_block_analysis": auto_block_analysis,
                }
            )

    return {"candidates": enhanced_candidates, "total": len(enhanced_candidates)}


@router.get("/encryption-stats")
async def get_encryption_stats(admin_user: User = Depends(require_admin_role)):
    """Get encryption usage statistics."""

    from ..services.message_encryption_service import message_encryption_service

    stats = await message_encryption_service.get_encryption_stats()
    return stats
