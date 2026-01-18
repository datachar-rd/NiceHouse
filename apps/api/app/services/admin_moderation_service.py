"""
Admin moderation service for chat oversight and management.
Provides tools for administrators to moderate chat content and users.
"""

import json
import logging
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Dict, List, Optional, Set, Tuple
from uuid import UUID

from sqlalchemy import and_, desc, func, or_, select, text, update
from sqlalchemy.ext.asyncio import AsyncSession

from ..config import get_settings
from ..models.chat import (
    ChatReport,
    Conversation,
    ConversationStatus,
    Message,
    MessageAttachment,
    MessageType,
)
from ..models.user import User
from ..utils.exceptions import NiceHouseError
from .chat_moderation_service import ModerationAction, SpamType
from .user_blocking_service import BlockReason, BlockType

logger = logging.getLogger(__name__)
settings = get_settings()


class AdminAction(Enum):
    """Admin moderation actions."""

    APPROVE = "approve"
    REJECT = "reject"
    DELETE_MESSAGE = "delete_message"
    FLAG_MESSAGE = "flag_message"
    WARN_USER = "warn_user"
    SUSPEND_USER = "suspend_user"
    BAN_USER = "ban_user"
    RESTORE_MESSAGE = "restore_message"
    ESCALATE = "escalate"


class ReportStatus(Enum):
    """Report processing status."""

    PENDING = "pending"
    REVIEWING = "reviewing"
    RESOLVED = "resolved"
    DISMISSED = "dismissed"
    ESCALATED = "escalated"


class UserSuspensionType(Enum):
    """Types of user suspensions."""

    CHAT_ONLY = "chat_only"
    PLATFORM_WIDE = "platform_wide"
    TEMPORARY = "temporary"
    PERMANENT = "permanent"


class AdminModerationService:
    """Service for admin moderation tools and oversight."""

    def __init__(self):
        self.redis_client: Optional[object] = None

        # Suspension durations (in seconds)
        self.suspension_durations = {
            "warning": 0,  # No suspension, just warning
            "short": 3600,  # 1 hour
            "medium": 86400,  # 24 hours
            "long": 604800,  # 7 days
            "extended": 2592000,  # 30 days
            "permanent": 0,  # Permanent (no expiration)
        }

        # Auto-escalation thresholds
        self.escalation_thresholds = {
            "reports_per_user": 10,
            "similar_reports_count": 5,
            "high_confidence_flags": 3,
            "repeat_offender_reports": 3,
        }

    async def get_redis_client(self):
        """Redis removed: return a no-op client to keep interfaces intact."""
        if self.redis_client is None:

            class _NoopRedis:
                async def get(self, *args, **kwargs):
                    return None

                async def hgetall(self, *args, **kwargs):
                    return {}

                async def hset(self, *args, **kwargs):
                    return 0

                async def hincrby(self, *args, **kwargs):
                    return 0

                async def lpush(self, *args, **kwargs):
                    return 0

                async def ltrim(self, *args, **kwargs):
                    return 0

                async def expire(self, *args, **kwargs):
                    return True

                async def set(self, *args, **kwargs):
                    return True

            self.redis_client = _NoopRedis()
        return self.redis_client

    async def get_pending_reports(
        self,
        limit: int = 50,
        offset: int = 0,
        report_type: Optional[str] = None,
        priority: Optional[str] = None,
        db: AsyncSession = None,
    ) -> Dict[str, Any]:
        """
        Get pending reports for admin review.

        Args:
            limit: Maximum number of reports to return
            offset: Offset for pagination
            report_type: Filter by report type
            priority: Filter by priority level
            db: Database session

        Returns:
            Dict with reports and metadata
        """
        try:
            # Build query
            query = select(ChatReport).where(
                ChatReport.status.in_(
                    [ReportStatus.PENDING.value, ReportStatus.REVIEWING.value]
                ),
                ChatReport.is_deleted == False,
            )

            if report_type:
                query = query.where(ChatReport.report_type == report_type)

            # Add priority ordering (high priority first)
            redis_client = await self.get_redis_client()

            # Get reports with enhanced data
            query = query.options(
                joinedload(ChatReport.reporter),
                joinedload(ChatReport.reported_user),
                joinedload(ChatReport.message),
                joinedload(ChatReport.conversation),
            )

            # Order by priority and creation date
            query = query.order_by(desc(ChatReport.created_at))
            query = query.offset(offset).limit(limit)

            result = await db.execute(query)
            reports = result.scalars().all()

            # Enhance reports with additional data
            enhanced_reports = []
            for report in reports:
                # Get priority score from Redis
                priority_score = await redis_client.get(f"report_priority:{report.id}")
                priority_score = float(priority_score) if priority_score else 0.0

                # Get similar reports count
                similar_count = await redis_client.get(
                    f"similar_reports:{report.reported_user_id}"
                )
                similar_count = int(similar_count) if similar_count else 0

                # Get user history
                user_history = await self.get_user_moderation_history(
                    report.reported_user_id, db
                )

                enhanced_report = {
                    "id": str(report.id),
                    "reporter": {
                        "id": str(report.reporter.id),
                        "name": report.reporter.full_name,
                        "email": report.reporter.email,
                    },
                    "reported_user": {
                        "id": str(report.reported_user.id),
                        "name": report.reported_user.full_name,
                        "email": report.reported_user.email,
                        "is_verified": report.reported_user.is_verified,
                    },
                    "report_type": report.report_type,
                    "description": report.description,
                    "status": report.status,
                    "created_at": report.created_at.isoformat(),
                    "priority_score": priority_score,
                    "similar_reports_count": similar_count,
                    "user_history": user_history,
                    "message": None,
                    "conversation": None,
                }

                # Add message data if available
                if report.message:
                    enhanced_report["message"] = {
                        "id": str(report.message.id),
                        "content": report.message.content,
                        "message_type": report.message.message_type.value,
                        "created_at": report.message.created_at.isoformat(),
                        "is_flagged": report.message.is_flagged,
                        "flagged_reason": report.message.flagged_reason,
                    }

                # Add conversation data if available
                if report.conversation:
                    enhanced_report["conversation"] = {
                        "id": str(report.conversation.id),
                        "property_id": str(report.conversation.property_id),
                        "status": report.conversation.status.value,
                        "created_at": report.conversation.created_at.isoformat(),
                    }

                enhanced_reports.append(enhanced_report)

            # Get total count
            count_query = select(func.count(ChatReport.id)).where(
                ChatReport.status.in_(
                    [ReportStatus.PENDING.value, ReportStatus.REVIEWING.value]
                ),
                ChatReport.is_deleted == False,
            )

            if report_type:
                count_query = count_query.where(ChatReport.report_type == report_type)

            total_result = await db.execute(count_query)
            total = total_result.scalar()

            return {
                "reports": enhanced_reports,
                "total": total,
                "limit": limit,
                "offset": offset,
                "has_more": offset + len(enhanced_reports) < total,
            }

        except Exception as e:
            logger.error(f"Error getting pending reports: {e}")
            return {
                "reports": [],
                "total": 0,
                "limit": limit,
                "offset": offset,
                "has_more": False,
                "error": str(e),
            }

    async def process_report(
        self,
        report_id: UUID,
        admin_id: UUID,
        action: AdminAction,
        notes: Optional[str] = None,
        additional_actions: Optional[List[Dict[str, Any]]] = None,
        db: AsyncSession = None,
    ) -> Dict[str, Any]:
        """
        Process a report with admin action.

        Args:
            report_id: ID of report to process
            admin_id: ID of admin processing the report
            action: Action to take
            notes: Admin notes
            additional_actions: Additional actions to perform
            db: Database session

        Returns:
            Dict with processing results
        """
        try:
            # Get report with related data
            report_result = await db.execute(
                select(ChatReport)
                .options(
                    joinedload(ChatReport.message),
                    joinedload(ChatReport.reported_user),
                    joinedload(ChatReport.conversation),
                )
                .where(ChatReport.id == report_id, ChatReport.is_deleted == False)
            )
            report = report_result.scalar_one_or_none()

            if not report:
                raise NiceHouseError("Report not found")

            # Update report status
            new_status = ReportStatus.RESOLVED.value
            if action == AdminAction.ESCALATE:
                new_status = ReportStatus.ESCALATED.value
            elif action == AdminAction.REJECT:
                new_status = ReportStatus.DISMISSED.value

            await db.execute(
                update(ChatReport)
                .where(ChatReport.id == report_id)
                .values(
                    status=new_status,
                    reviewed_by=admin_id,
                    reviewed_at=datetime.utcnow(),
                    admin_notes=notes,
                    action_taken=action.value,
                )
            )

            # Apply the main action
            action_results = []

            if action == AdminAction.DELETE_MESSAGE and report.message:
                result = await self.delete_message(
                    report.message.id, admin_id, "Admin action from report", db
                )
                action_results.append({"action": "delete_message", "result": result})

            elif action == AdminAction.FLAG_MESSAGE and report.message:
                result = await self.flag_message(
                    report.message.id,
                    admin_id,
                    f"Flagged due to report: {report.report_type}",
                    db,
                )
                action_results.append({"action": "flag_message", "result": result})

            elif action == AdminAction.WARN_USER:
                result = await self.warn_user(
                    report.reported_user_id,
                    admin_id,
                    f"Warning due to report: {report.report_type}",
                    db,
                )
                action_results.append({"action": "warn_user", "result": result})

            elif action == AdminAction.SUSPEND_USER:
                result = await self.suspend_user(
                    report.reported_user_id,
                    admin_id,
                    "medium",
                    f"Suspended due to report: {report.report_type}",
                    db,
                )
                action_results.append({"action": "suspend_user", "result": result})

            elif action == AdminAction.BAN_USER:
                result = await self.ban_user(
                    report.reported_user_id,
                    admin_id,
                    f"Banned due to report: {report.report_type}",
                    db,
                )
                action_results.append({"action": "ban_user", "result": result})

            # Apply additional actions if specified
            if additional_actions:
                for add_action in additional_actions:
                    try:
                        if add_action["type"] == "delete_related_messages":
                            result = await self.delete_user_messages_in_conversation(
                                report.reported_user_id,
                                add_action.get("conversation_id"),
                                admin_id,
                                db,
                            )
                            action_results.append(
                                {"action": "delete_related_messages", "result": result}
                            )

                        elif add_action["type"] == "block_user_globally":
                            # This would integrate with user_blocking_service
                            pass

                    except Exception as e:
                        logger.error(f"Error applying additional action: {e}")
                        action_results.append(
                            {
                                "action": add_action["type"],
                                "result": {"success": False, "error": str(e)},
                            }
                        )

            # Log admin action
            await self.log_admin_action(
                admin_id, report_id, action, notes, action_results
            )

            # Update statistics
            redis_client = await self.get_redis_client()
            await redis_client.hincrby(
                "admin_stats", f"admin:{admin_id}:reports_processed", 1
            )
            await redis_client.hincrby("admin_stats", f"action:{action.value}", 1)

            await db.commit()

            logger.info(
                f"Report {report_id} processed by admin {admin_id} with action {action.value}"
            )

            return {
                "success": True,
                "report_id": str(report_id),
                "action": action.value,
                "new_status": new_status,
                "action_results": action_results,
                "processed_at": datetime.utcnow().isoformat(),
            }

        except Exception as e:
            logger.error(f"Error processing report: {e}")
            await db.rollback()
            raise NiceHouseError(f"Failed to process report: {str(e)}")

    async def delete_message(
        self, message_id: UUID, admin_id: UUID, reason: str, db: AsyncSession = None
    ) -> Dict[str, Any]:
        """Delete a message with admin override."""
        try:
            # Soft delete the message
            await db.execute(
                update(Message)
                .where(Message.id == message_id)
                .values(
                    is_deleted=True,
                    is_flagged=True,
                    flagged_reason=reason,
                    moderated_by=admin_id,
                    moderated_at=datetime.utcnow(),
                )
            )

            # Log the deletion
            redis_client = await self.get_redis_client()
            await redis_client.lpush(
                "admin_deletions",
                json.dumps(
                    {
                        "message_id": str(message_id),
                        "admin_id": str(admin_id),
                        "reason": reason,
                        "deleted_at": datetime.utcnow().isoformat(),
                    }
                ),
            )

            return {"success": True, "message_id": str(message_id)}

        except Exception as e:
            logger.error(f"Error deleting message: {e}")
            return {"success": False, "error": str(e)}

    async def flag_message(
        self, message_id: UUID, admin_id: UUID, reason: str, db: AsyncSession = None
    ) -> Dict[str, Any]:
        """Flag a message for review."""
        try:
            await db.execute(
                update(Message)
                .where(Message.id == message_id)
                .values(
                    is_flagged=True,
                    flagged_reason=reason,
                    moderated_by=admin_id,
                    moderated_at=datetime.utcnow(),
                )
            )

            return {"success": True, "message_id": str(message_id)}

        except Exception as e:
            logger.error(f"Error flagging message: {e}")
            return {"success": False, "error": str(e)}

    async def warn_user(
        self, user_id: UUID, admin_id: UUID, reason: str, db: AsyncSession = None
    ) -> Dict[str, Any]:
        """Issue a warning to a user."""
        try:
            redis_client = await self.get_redis_client()

            # Store warning
            warning_data = {
                "user_id": str(user_id),
                "admin_id": str(admin_id),
                "reason": reason,
                "warned_at": datetime.utcnow().isoformat(),
                "type": "warning",
            }

            await redis_client.lpush(
                f"user_warnings:{user_id}", json.dumps(warning_data)
            )
            await redis_client.expire(f"user_warnings:{user_id}", 86400 * 365)  # 1 year

            # Update warning count
            await redis_client.hincrby(
                "user_moderation_counts", f"{user_id}:warnings", 1
            )

            return {"success": True, "user_id": str(user_id), "action": "warned"}

        except Exception as e:
            logger.error(f"Error warning user: {e}")
            return {"success": False, "error": str(e)}

    async def suspend_user(
        self,
        user_id: UUID,
        admin_id: UUID,
        duration_type: str,
        reason: str,
        db: AsyncSession = None,
    ) -> Dict[str, Any]:
        """Suspend a user from chat functionality."""
        try:
            redis_client = await self.get_redis_client()

            # Calculate suspension end time
            duration_seconds = self.suspension_durations.get(duration_type, 86400)
            expires_at = None
            if duration_seconds > 0:
                expires_at = datetime.utcnow() + timedelta(seconds=duration_seconds)

            # Store suspension
            suspension_data = {
                "user_id": str(user_id),
                "admin_id": str(admin_id),
                "reason": reason,
                "duration_type": duration_type,
                "suspended_at": datetime.utcnow().isoformat(),
                "expires_at": expires_at.isoformat() if expires_at else None,
                "type": "suspension",
            }

            suspension_key = f"user_suspension:{user_id}"
            await redis_client.hset(suspension_key, mapping=suspension_data)

            if expires_at:
                await redis_client.expireat(suspension_key, int(expires_at.timestamp()))

            # Update suspension count
            await redis_client.hincrby(
                "user_moderation_counts", f"{user_id}:suspensions", 1
            )

            return {
                "success": True,
                "user_id": str(user_id),
                "action": "suspended",
                "duration_type": duration_type,
                "expires_at": expires_at.isoformat() if expires_at else None,
            }

        except Exception as e:
            logger.error(f"Error suspending user: {e}")
            return {"success": False, "error": str(e)}

    async def ban_user(
        self, user_id: UUID, admin_id: UUID, reason: str, db: AsyncSession = None
    ) -> Dict[str, Any]:
        """Permanently ban a user from the platform."""
        try:
            # Update user record
            await db.execute(
                update(User)
                .where(User.id == user_id)
                .values(is_active=False, updated_at=datetime.utcnow())
            )

            # Store ban record
            redis_client = await self.get_redis_client()
            ban_data = {
                "user_id": str(user_id),
                "admin_id": str(admin_id),
                "reason": reason,
                "banned_at": datetime.utcnow().isoformat(),
                "type": "ban",
            }

            await redis_client.hset(f"user_ban:{user_id}", mapping=ban_data)
            await redis_client.hincrby("user_moderation_counts", f"{user_id}:bans", 1)

            return {"success": True, "user_id": str(user_id), "action": "banned"}

        except Exception as e:
            logger.error(f"Error banning user: {e}")
            return {"success": False, "error": str(e)}

    async def get_user_moderation_history(
        self, user_id: UUID, db: AsyncSession = None, limit: int = 20
    ) -> Dict[str, Any]:
        """Get moderation history for a user."""
        try:
            redis_client = await self.get_redis_client()

            history = {
                "warnings": [],
                "suspensions": [],
                "bans": [],
                "reports_against": 0,
                "messages_flagged": 0,
                "messages_deleted": 0,
            }

            # Get warnings
            warnings = await redis_client.lrange(
                f"user_warnings:{user_id}", 0, limit - 1
            )
            for warning_str in warnings:
                try:
                    warning = json.loads(warning_str)
                    history["warnings"].append(warning)
                except json.JSONDecodeError:
                    continue

            # Get suspensions (check current and past)
            current_suspension = await redis_client.hgetall(
                f"user_suspension:{user_id}"
            )
            if current_suspension:
                history["suspensions"].append(current_suspension)

            # Get ban status
            ban_data = await redis_client.hgetall(f"user_ban:{user_id}")
            if ban_data:
                history["bans"].append(ban_data)

            # Get counts from database
            if db:
                # Reports against user
                reports_count = await db.execute(
                    select(func.count(ChatReport.id)).where(
                        ChatReport.reported_user_id == user_id
                    )
                )
                history["reports_against"] = reports_count.scalar() or 0

                # Flagged messages
                flagged_count = await db.execute(
                    select(func.count(Message.id)).where(
                        Message.sender_id == user_id, Message.is_flagged == True
                    )
                )
                history["messages_flagged"] = flagged_count.scalar() or 0

                # Deleted messages
                deleted_count = await db.execute(
                    select(func.count(Message.id)).where(
                        Message.sender_id == user_id, Message.is_deleted == True
                    )
                )
                history["messages_deleted"] = deleted_count.scalar() or 0

            return history

        except Exception as e:
            logger.error(f"Error getting user moderation history: {e}")
            return {
                "warnings": [],
                "suspensions": [],
                "bans": [],
                "reports_against": 0,
                "messages_flagged": 0,
                "messages_deleted": 0,
                "error": str(e),
            }

    async def get_moderation_dashboard_stats(self, days: int = 30) -> Dict[str, Any]:
        """Get comprehensive moderation statistics for admin dashboard."""
        try:
            redis_client = await self.get_redis_client()

            # Get basic stats from Redis
            admin_stats = await redis_client.hgetall("admin_stats")

            stats = {
                "reports": {
                    "pending": 0,
                    "reviewing": 0,
                    "resolved": 0,
                    "dismissed": 0,
                    "total": 0,
                },
                "actions": {
                    "messages_deleted": 0,
                    "messages_flagged": 0,
                    "users_warned": 0,
                    "users_suspended": 0,
                    "users_banned": 0,
                },
                "top_admins": {},
                "top_report_types": {},
                "response_times": {"avg_hours": 0, "median_hours": 0},
                "period_days": days,
            }

            # Process admin stats
            for key, value in admin_stats.items():
                try:
                    count = int(value)

                    if key.startswith("admin:") and key.endswith(":reports_processed"):
                        admin_id = key.split(":")[1]
                        stats["top_admins"][admin_id] = count

                    elif key.startswith("action:"):
                        action = key.split(":", 1)[1]
                        if action in stats["actions"]:
                            stats["actions"][action] = count

                except (ValueError, IndexError):
                    continue

            # Sort top admins
            stats["top_admins"] = dict(
                sorted(stats["top_admins"].items(), key=lambda x: x[1], reverse=True)[
                    :10
                ]
            )

            return stats

        except Exception as e:
            logger.error(f"Error getting moderation dashboard stats: {e}")
            return {
                "reports": {
                    "pending": 0,
                    "reviewing": 0,
                    "resolved": 0,
                    "dismissed": 0,
                    "total": 0,
                },
                "actions": {
                    "messages_deleted": 0,
                    "messages_flagged": 0,
                    "users_warned": 0,
                    "users_suspended": 0,
                    "users_banned": 0,
                },
                "top_admins": {},
                "top_report_types": {},
                "response_times": {"avg_hours": 0, "median_hours": 0},
                "period_days": days,
                "error": str(e),
            }

    async def log_admin_action(
        self,
        admin_id: UUID,
        target_id: UUID,
        action: AdminAction,
        notes: Optional[str],
        results: List[Dict[str, Any]],
    ):
        """Log admin action for audit trail."""
        try:
            redis_client = await self.get_redis_client()

            log_entry = {
                "admin_id": str(admin_id),
                "target_id": str(target_id),
                "action": action.value,
                "notes": notes or "",
                "results": results,
                "timestamp": datetime.utcnow().isoformat(),
            }

            # Store in audit log
            await redis_client.lpush("admin_audit_log", json.dumps(log_entry))
            await redis_client.ltrim(
                "admin_audit_log", 0, 9999
            )  # Keep last 10k entries

            logger.info(
                f"Admin action logged: {action.value} by {admin_id} on {target_id}"
            )

        except Exception as e:
            logger.error(f"Error logging admin action: {e}")

    async def delete_user_messages_in_conversation(
        self,
        user_id: UUID,
        conversation_id: Optional[UUID],
        admin_id: UUID,
        db: AsyncSession = None,
    ) -> Dict[str, Any]:
        """Delete all messages from a user in a specific conversation or all conversations."""
        try:
            query = update(Message).where(
                Message.sender_id == user_id, Message.is_deleted == False
            )

            if conversation_id:
                query = query.where(Message.conversation_id == conversation_id)

            query = query.values(
                is_deleted=True,
                is_flagged=True,
                flagged_reason="Bulk deletion by admin",
                moderated_by=admin_id,
                moderated_at=datetime.utcnow(),
            )

            result = await db.execute(query)
            deleted_count = result.rowcount

            return {
                "success": True,
                "deleted_count": deleted_count,
                "user_id": str(user_id),
                "conversation_id": str(conversation_id) if conversation_id else "all",
            }

        except Exception as e:
            logger.error(f"Error deleting user messages: {e}")
            return {"success": False, "error": str(e)}


# Global instance
admin_moderation_service = AdminModerationService()
