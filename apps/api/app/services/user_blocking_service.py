"""
User blocking and reporting service.
Handles user blocking, unblocking, and report management.
"""

import logging
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Dict, List, Optional, Set
from uuid import UUID

from sqlalchemy import and_, delete, desc, func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from ..config import get_settings
from ..models.chat import ChatReport, Conversation, ConversationStatus, Message
from ..models.user import User
from ..utils.exceptions import NiceHouseError

logger = logging.getLogger(__name__)
settings = get_settings()


class BlockType(Enum):
    """Types of user blocks."""

    CONVERSATION = "conversation"  # Block in specific conversation
    GLOBAL = "global"  # Block user completely
    TEMPORARY = "temporary"  # Temporary block with expiration


class BlockReason(Enum):
    """Reasons for blocking users."""

    SPAM = "spam"
    HARASSMENT = "harassment"
    INAPPROPRIATE_CONTENT = "inappropriate_content"
    SCAM_ATTEMPT = "scam_attempt"
    FAKE_LISTING = "fake_listing"
    ABUSIVE_BEHAVIOR = "abusive_behavior"
    OTHER = "other"


class UserBlockingService:
    """Service for managing user blocking and reporting."""

    def __init__(self):
        self.redis_client: Optional[object] = None

        # Block duration settings (in seconds)
        self.block_durations = {
            "temporary": 86400,  # 24 hours
            "short_term": 604800,  # 7 days
            "medium_term": 2592000,  # 30 days
            "long_term": 7776000,  # 90 days
        }

        # Auto-block thresholds
        self.auto_block_thresholds = {
            "reports_per_day": 5,
            "reports_per_week": 10,
            "spam_messages_per_hour": 20,
            "conversations_blocked_per_day": 10,
        }

    async def get_redis_client(self):
        """Redis removed: return a no-op client to keep interfaces intact."""
        if self.redis_client is None:

            class _NoopRedis:
                async def hset(self, *args, **kwargs):
                    return 0

                async def expire(self, *args, **kwargs):
                    return True

                async def keys(self, *args, **kwargs):
                    return []

                async def delete(self, *args, **kwargs):
                    return 0

                async def sadd(self, *args, **kwargs):
                    return 0

                async def srem(self, *args, **kwargs):
                    return 0

                async def smembers(self, *args, **kwargs):
                    return []

                async def expireat(self, *args, **kwargs):
                    return True

                async def hgetall(self, *args, **kwargs):
                    return {}

                async def hincrby(self, *args, **kwargs):
                    return 0

            self.redis_client = _NoopRedis()
        return self.redis_client

    async def block_user_in_conversation(
        self,
        blocker_id: UUID,
        blocked_id: UUID,
        conversation_id: UUID,
        reason: BlockReason,
        notes: Optional[str] = None,
        db: AsyncSession = None,
    ) -> Dict[str, Any]:
        """
        Block a user in a specific conversation.

        Args:
            blocker_id: ID of user doing the blocking
            blocked_id: ID of user being blocked
            conversation_id: ID of conversation to block in
            reason: Reason for blocking
            notes: Optional notes about the block
            db: Database session

        Returns:
            Dict with block details
        """
        try:
            # Verify conversation exists and user has access
            conv_result = await db.execute(
                select(Conversation).where(
                    Conversation.id == conversation_id,
                    Conversation.is_deleted == False,
                    or_(
                        Conversation.participant_1_id == blocker_id,
                        Conversation.participant_2_id == blocker_id,
                    ),
                )
            )
            conversation = conv_result.scalar_one_or_none()

            if not conversation:
                raise NiceHouseError("Conversation not found or access denied")

            # Verify the blocked user is in the conversation
            if blocked_id not in (
                conversation.participant_1_id,
                conversation.participant_2_id,
            ):
                raise NiceHouseError("User is not a participant in this conversation")

            # Can't block yourself
            if blocker_id == blocked_id:
                raise NiceHouseError("Cannot block yourself")

            # Update conversation status
            await db.execute(
                update(Conversation)
                .where(Conversation.id == conversation_id)
                .values(
                    status=ConversationStatus.BLOCKED,
                    blocked_by=blocker_id,
                    blocked_at=datetime.utcnow(),
                )
            )

            # Store block information in Redis
            redis_client = await self.get_redis_client()
            block_key = (
                f"conversation_block:{conversation_id}:{blocker_id}:{blocked_id}"
            )
            block_data = {
                "blocker_id": str(blocker_id),
                "blocked_id": str(blocked_id),
                "conversation_id": str(conversation_id),
                "reason": reason.value,
                "notes": notes or "",
                "blocked_at": datetime.utcnow().isoformat(),
                "type": BlockType.CONVERSATION.value,
            }

            await redis_client.hset(block_key, mapping=block_data)
            await redis_client.expire(block_key, 86400 * 365)  # 1 year expiration

            # Add to user's blocked list
            await redis_client.sadd(f"user_blocks:{blocker_id}", str(blocked_id))

            # Update block statistics
            await redis_client.hincrby(
                "block_stats", f"user:{blocker_id}:blocks_made", 1
            )
            await redis_client.hincrby(
                "block_stats", f"user:{blocked_id}:blocks_received", 1
            )
            await redis_client.hincrby("block_stats", f"reason:{reason.value}", 1)

            await db.commit()

            logger.info(
                f"User {blocked_id} blocked by {blocker_id} in conversation {conversation_id}"
            )

            return {
                "success": True,
                "block_id": block_key,
                "blocked_user_id": str(blocked_id),
                "conversation_id": str(conversation_id),
                "reason": reason.value,
                "blocked_at": datetime.utcnow().isoformat(),
            }

        except Exception as e:
            logger.error(f"Error blocking user in conversation: {e}")
            await db.rollback()
            raise NiceHouseError(f"Failed to block user: {str(e)}")

    async def unblock_user_in_conversation(
        self,
        blocker_id: UUID,
        blocked_id: UUID,
        conversation_id: UUID,
        db: AsyncSession = None,
    ) -> Dict[str, Any]:
        """
        Unblock a user in a specific conversation.

        Args:
            blocker_id: ID of user doing the unblocking
            blocked_id: ID of user being unblocked
            conversation_id: ID of conversation to unblock in
            db: Database session

        Returns:
            Dict with unblock details
        """
        try:
            # Verify conversation exists and is blocked by this user
            conv_result = await db.execute(
                select(Conversation).where(
                    Conversation.id == conversation_id,
                    Conversation.is_deleted == False,
                    Conversation.status == ConversationStatus.BLOCKED,
                    Conversation.blocked_by == blocker_id,
                )
            )
            conversation = conv_result.scalar_one_or_none()

            if not conversation:
                raise NiceHouseError("Conversation not found or not blocked by you")

            # Update conversation status
            await db.execute(
                update(Conversation)
                .where(Conversation.id == conversation_id)
                .values(
                    status=ConversationStatus.ACTIVE, blocked_by=None, blocked_at=None
                )
            )

            # Remove block information from Redis
            redis_client = await self.get_redis_client()
            block_key = (
                f"conversation_block:{conversation_id}:{blocker_id}:{blocked_id}"
            )
            await redis_client.delete(block_key)

            # Remove from user's blocked list if no other blocks exist
            other_blocks = await redis_client.keys(
                f"conversation_block:*:{blocker_id}:{blocked_id}"
            )
            if len(other_blocks) <= 1:  # Only the one we just deleted
                await redis_client.srem(f"user_blocks:{blocker_id}", str(blocked_id))

            # Update unblock statistics
            await redis_client.hincrby(
                "block_stats", f"user:{blocker_id}:unblocks_made", 1
            )

            await db.commit()

            logger.info(
                f"User {blocked_id} unblocked by {blocker_id} in conversation {conversation_id}"
            )

            return {
                "success": True,
                "unblocked_user_id": str(blocked_id),
                "conversation_id": str(conversation_id),
                "unblocked_at": datetime.utcnow().isoformat(),
            }

        except Exception as e:
            logger.error(f"Error unblocking user in conversation: {e}")
            await db.rollback()
            raise NiceHouseError(f"Failed to unblock user: {str(e)}")

    async def block_user_globally(
        self,
        blocker_id: UUID,
        blocked_id: UUID,
        reason: BlockReason,
        duration_type: str = "permanent",
        notes: Optional[str] = None,
        db: AsyncSession = None,
    ) -> Dict[str, Any]:
        """
        Block a user globally (all interactions).

        Args:
            blocker_id: ID of user doing the blocking
            blocked_id: ID of user being blocked
            reason: Reason for blocking
            duration_type: Type of block duration
            notes: Optional notes about the block
            db: Database session

        Returns:
            Dict with block details
        """
        try:
            # Can't block yourself
            if blocker_id == blocked_id:
                raise NiceHouseError("Cannot block yourself")

            # Verify both users exist
            users_result = await db.execute(
                select(User).where(
                    User.id.in_([blocker_id, blocked_id]), User.is_deleted == False
                )
            )
            users = users_result.scalars().all()

            if len(users) != 2:
                raise NiceHouseError("One or both users not found")

            # Calculate expiration if temporary
            expires_at = None
            if duration_type in self.block_durations:
                expires_at = datetime.utcnow() + timedelta(
                    seconds=self.block_durations[duration_type]
                )

            # Store global block in Redis
            redis_client = await self.get_redis_client()
            block_key = f"global_block:{blocker_id}:{blocked_id}"
            block_data = {
                "blocker_id": str(blocker_id),
                "blocked_id": str(blocked_id),
                "reason": reason.value,
                "notes": notes or "",
                "blocked_at": datetime.utcnow().isoformat(),
                "expires_at": expires_at.isoformat() if expires_at else "",
                "type": BlockType.GLOBAL.value,
                "duration_type": duration_type,
            }

            await redis_client.hset(block_key, mapping=block_data)

            # Set expiration if temporary
            if expires_at:
                await redis_client.expireat(block_key, int(expires_at.timestamp()))
            else:
                await redis_client.expire(
                    block_key, 86400 * 365 * 10
                )  # 10 years for "permanent"

            # Add to user's global blocked list
            await redis_client.sadd(f"user_global_blocks:{blocker_id}", str(blocked_id))
            if expires_at:
                await redis_client.expire(
                    f"user_global_blocks:{blocker_id}", int(expires_at.timestamp())
                )

            # Block all existing conversations between users
            await db.execute(
                update(Conversation)
                .where(
                    or_(
                        and_(
                            Conversation.participant_1_id == blocker_id,
                            Conversation.participant_2_id == blocked_id,
                        ),
                        and_(
                            Conversation.participant_1_id == blocked_id,
                            Conversation.participant_2_id == blocker_id,
                        ),
                    ),
                    Conversation.is_deleted == False,
                    Conversation.status != ConversationStatus.BLOCKED,
                )
                .values(
                    status=ConversationStatus.BLOCKED,
                    blocked_by=blocker_id,
                    blocked_at=datetime.utcnow(),
                )
            )

            # Update statistics
            await redis_client.hincrby(
                "block_stats", f"user:{blocker_id}:global_blocks_made", 1
            )
            await redis_client.hincrby(
                "block_stats", f"user:{blocked_id}:global_blocks_received", 1
            )

            await db.commit()

            logger.info(
                f"User {blocked_id} globally blocked by {blocker_id} ({duration_type})"
            )

            return {
                "success": True,
                "block_id": block_key,
                "blocked_user_id": str(blocked_id),
                "reason": reason.value,
                "duration_type": duration_type,
                "expires_at": expires_at.isoformat() if expires_at else None,
                "blocked_at": datetime.utcnow().isoformat(),
            }

        except Exception as e:
            logger.error(f"Error globally blocking user: {e}")
            await db.rollback()
            raise NiceHouseError(f"Failed to block user globally: {str(e)}")

    async def unblock_user_globally(
        self, blocker_id: UUID, blocked_id: UUID, db: AsyncSession = None
    ) -> Dict[str, Any]:
        """
        Unblock a user globally.

        Args:
            blocker_id: ID of user doing the unblocking
            blocked_id: ID of user being unblocked
            db: Database session

        Returns:
            Dict with unblock details
        """
        try:
            redis_client = await self.get_redis_client()

            # Check if global block exists
            block_key = f"global_block:{blocker_id}:{blocked_id}"
            block_exists = await redis_client.exists(block_key)

            if not block_exists:
                raise NiceHouseError("No global block found for this user")

            # Remove global block
            await redis_client.delete(block_key)
            await redis_client.srem(f"user_global_blocks:{blocker_id}", str(blocked_id))

            # Unblock conversations that were blocked due to global block
            await db.execute(
                update(Conversation)
                .where(
                    or_(
                        and_(
                            Conversation.participant_1_id == blocker_id,
                            Conversation.participant_2_id == blocked_id,
                        ),
                        and_(
                            Conversation.participant_1_id == blocked_id,
                            Conversation.participant_2_id == blocker_id,
                        ),
                    ),
                    Conversation.blocked_by == blocker_id,
                    Conversation.status == ConversationStatus.BLOCKED,
                )
                .values(
                    status=ConversationStatus.ACTIVE, blocked_by=None, blocked_at=None
                )
            )

            # Update statistics
            await redis_client.hincrby(
                "block_stats", f"user:{blocker_id}:global_unblocks_made", 1
            )

            await db.commit()

            logger.info(f"User {blocked_id} globally unblocked by {blocker_id}")

            return {
                "success": True,
                "unblocked_user_id": str(blocked_id),
                "unblocked_at": datetime.utcnow().isoformat(),
            }

        except Exception as e:
            logger.error(f"Error globally unblocking user: {e}")
            await db.rollback()
            raise NiceHouseError(f"Failed to unblock user globally: {str(e)}")

    async def is_user_blocked(
        self, user_id: UUID, other_user_id: UUID, conversation_id: Optional[UUID] = None
    ) -> Dict[str, Any]:
        """
        Check if a user is blocked by another user.

        Args:
            user_id: ID of user to check
            other_user_id: ID of other user
            conversation_id: Optional conversation ID to check

        Returns:
            Dict with block status and details
        """
        try:
            redis_client = await self.get_redis_client()

            # Check global block first
            global_block_key = f"global_block:{user_id}:{other_user_id}"
            global_block = await redis_client.hgetall(global_block_key)

            if global_block:
                # Check if temporary block has expired
                expires_at = global_block.get("expires_at")
                if (
                    expires_at
                    and datetime.fromisoformat(expires_at) <= datetime.utcnow()
                ):
                    # Block has expired, remove it
                    await redis_client.delete(global_block_key)
                    await redis_client.srem(
                        f"user_global_blocks:{user_id}", str(other_user_id)
                    )
                else:
                    return {
                        "is_blocked": True,
                        "block_type": "global",
                        "reason": global_block.get("reason"),
                        "blocked_at": global_block.get("blocked_at"),
                        "expires_at": expires_at,
                    }

            # Check conversation-specific block if conversation_id provided
            if conversation_id:
                conv_block_key = (
                    f"conversation_block:{conversation_id}:{user_id}:{other_user_id}"
                )
                conv_block = await redis_client.hgetall(conv_block_key)

                if conv_block:
                    return {
                        "is_blocked": True,
                        "block_type": "conversation",
                        "conversation_id": str(conversation_id),
                        "reason": conv_block.get("reason"),
                        "blocked_at": conv_block.get("blocked_at"),
                    }

            return {"is_blocked": False, "block_type": None}

        except Exception as e:
            logger.error(f"Error checking if user is blocked: {e}")
            return {"is_blocked": False, "block_type": None, "error": str(e)}

    async def get_user_blocked_list(
        self,
        user_id: UUID,
        block_type: Optional[BlockType] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> Dict[str, Any]:
        """
        Get list of users blocked by a user.

        Args:
            user_id: ID of user
            block_type: Type of blocks to retrieve
            limit: Maximum number of results
            offset: Offset for pagination

        Returns:
            Dict with blocked users list
        """
        try:
            redis_client = await self.get_redis_client()
            blocked_users = []

            # Get global blocks
            if block_type is None or block_type == BlockType.GLOBAL:
                global_blocks = await redis_client.smembers(
                    f"user_global_blocks:{user_id}"
                )

                for blocked_id in global_blocks:
                    block_key = f"global_block:{user_id}:{blocked_id}"
                    block_data = await redis_client.hgetall(block_key)

                    if block_data:
                        # Check if expired
                        expires_at = block_data.get("expires_at")
                        if (
                            expires_at
                            and datetime.fromisoformat(expires_at) <= datetime.utcnow()
                        ):
                            # Remove expired block
                            await redis_client.delete(block_key)
                            await redis_client.srem(
                                f"user_global_blocks:{user_id}", blocked_id
                            )
                            continue

                        blocked_users.append(
                            {
                                "user_id": blocked_id,
                                "block_type": "global",
                                "reason": block_data.get("reason"),
                                "blocked_at": block_data.get("blocked_at"),
                                "expires_at": expires_at,
                                "notes": block_data.get("notes"),
                            }
                        )

            # Get conversation blocks
            if block_type is None or block_type == BlockType.CONVERSATION:
                conv_block_keys = await redis_client.keys(
                    f"conversation_block:*:{user_id}:*"
                )

                for block_key in conv_block_keys:
                    block_data = await redis_client.hgetall(block_key)

                    if block_data:
                        blocked_users.append(
                            {
                                "user_id": block_data.get("blocked_id"),
                                "block_type": "conversation",
                                "conversation_id": block_data.get("conversation_id"),
                                "reason": block_data.get("reason"),
                                "blocked_at": block_data.get("blocked_at"),
                                "notes": block_data.get("notes"),
                            }
                        )

            # Apply pagination
            total = len(blocked_users)
            blocked_users = blocked_users[offset : offset + limit]

            return {
                "blocked_users": blocked_users,
                "total": total,
                "limit": limit,
                "offset": offset,
            }

        except Exception as e:
            logger.error(f"Error getting user blocked list: {e}")
            return {
                "blocked_users": [],
                "total": 0,
                "limit": limit,
                "offset": offset,
                "error": str(e),
            }

    async def check_auto_block_conditions(
        self, user_id: UUID, db: AsyncSession = None
    ) -> Dict[str, Any]:
        """
        Check if user should be auto-blocked based on reports and behavior.

        Args:
            user_id: ID of user to check
            db: Database session

        Returns:
            Dict with auto-block recommendation
        """
        try:
            redis_client = await self.get_redis_client()
            now = datetime.utcnow()

            # Check reports in last 24 hours
            reports_today = await db.execute(
                select(func.count(ChatReport.id)).where(
                    ChatReport.reported_user_id == user_id,
                    ChatReport.created_at >= now - timedelta(days=1),
                )
            )
            reports_today = reports_today.scalar() or 0

            # Check reports in last week
            reports_week = await db.execute(
                select(func.count(ChatReport.id)).where(
                    ChatReport.reported_user_id == user_id,
                    ChatReport.created_at >= now - timedelta(days=7),
                )
            )
            reports_week = reports_week.scalar() or 0

            # Check spam messages in last hour
            spam_hour = await redis_client.get(
                f"spam_count:hour:{user_id}:{int(now.timestamp() // 3600)}"
            )
            spam_hour = int(spam_hour) if spam_hour else 0

            # Check conversations blocked today
            blocks_today = await redis_client.get(
                f"blocks_made:day:{user_id}:{int(now.timestamp() // 86400)}"
            )
            blocks_today = int(blocks_today) if blocks_today else 0

            # Determine if auto-block is recommended
            should_auto_block = False
            reasons = []

            if reports_today >= self.auto_block_thresholds["reports_per_day"]:
                should_auto_block = True
                reasons.append(f"Too many reports today ({reports_today})")

            if reports_week >= self.auto_block_thresholds["reports_per_week"]:
                should_auto_block = True
                reasons.append(f"Too many reports this week ({reports_week})")

            if spam_hour >= self.auto_block_thresholds["spam_messages_per_hour"]:
                should_auto_block = True
                reasons.append(f"Too many spam messages this hour ({spam_hour})")

            if (
                blocks_today
                >= self.auto_block_thresholds["conversations_blocked_per_day"]
            ):
                should_auto_block = True
                reasons.append(f"Too many conversations blocked today ({blocks_today})")

            return {
                "should_auto_block": should_auto_block,
                "reasons": reasons,
                "stats": {
                    "reports_today": reports_today,
                    "reports_week": reports_week,
                    "spam_hour": spam_hour,
                    "blocks_today": blocks_today,
                },
                "recommended_duration": "temporary" if should_auto_block else None,
            }

        except Exception as e:
            logger.error(f"Error checking auto-block conditions: {e}")
            return {
                "should_auto_block": False,
                "reasons": [],
                "stats": {},
                "error": str(e),
            }

    async def get_blocking_statistics(self, days: int = 30) -> Dict[str, Any]:
        """Get blocking statistics for the specified period."""
        try:
            redis_client = await self.get_redis_client()

            # Get all block statistics
            all_stats = await redis_client.hgetall("block_stats")

            stats = {
                "total_blocks": 0,
                "total_unblocks": 0,
                "global_blocks": 0,
                "conversation_blocks": 0,
                "blocks_by_reason": {},
                "top_blockers": {},
                "top_blocked": {},
                "period_days": days,
            }

            for key, value in all_stats.items():
                try:
                    count = int(value)

                    if key.startswith("reason:"):
                        reason = key.split(":", 1)[1]
                        stats["blocks_by_reason"][reason] = count
                        stats["total_blocks"] += count

                    elif key.endswith(":blocks_made"):
                        user_id = key.split(":")[1]
                        stats["top_blockers"][user_id] = count

                    elif key.endswith(":blocks_received"):
                        user_id = key.split(":")[1]
                        stats["top_blocked"][user_id] = count

                    elif key.endswith(":global_blocks_made"):
                        stats["global_blocks"] += count

                    elif key.endswith(":unblocks_made"):
                        stats["total_unblocks"] += count

                except (ValueError, IndexError):
                    continue

            # Calculate conversation blocks
            stats["conversation_blocks"] = (
                stats["total_blocks"] - stats["global_blocks"]
            )

            # Sort top lists
            stats["top_blockers"] = dict(
                sorted(stats["top_blockers"].items(), key=lambda x: x[1], reverse=True)[
                    :10
                ]
            )

            stats["top_blocked"] = dict(
                sorted(stats["top_blocked"].items(), key=lambda x: x[1], reverse=True)[
                    :10
                ]
            )

            return stats

        except Exception as e:
            logger.error(f"Error getting blocking statistics: {e}")
            return {
                "total_blocks": 0,
                "total_unblocks": 0,
                "global_blocks": 0,
                "conversation_blocks": 0,
                "blocks_by_reason": {},
                "top_blockers": {},
                "top_blocked": {},
                "period_days": days,
                "error": str(e),
            }


# Global instance
user_blocking_service = UserBlockingService()
