"""
Chat moderation and security service.
Handles spam detection, content filtering, and security measures.
"""

import asyncio
import hashlib
import json
import logging
import re
import time
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Dict, List, Optional, Set, Tuple

from sqlalchemy import and_, desc, func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from ..config import get_settings
from ..models.chat import ChatReport, Conversation, Message, MessageType
from ..models.user import User
from ..utils.exceptions import NiceHouseError

logger = logging.getLogger(__name__)
settings = get_settings()


class ModerationAction(Enum):
    """Moderation actions that can be taken."""

    ALLOW = "allow"
    FLAG = "flag"
    BLOCK = "block"
    QUARANTINE = "quarantine"
    AUTO_DELETE = "auto_delete"


class SpamType(Enum):
    """Types of spam detection."""

    REPETITIVE_CONTENT = "repetitive_content"
    EXCESSIVE_FREQUENCY = "excessive_frequency"
    SUSPICIOUS_LINKS = "suspicious_links"
    INAPPROPRIATE_CONTENT = "inappropriate_content"
    FAKE_CONTACT_INFO = "fake_contact_info"
    SCAM_PATTERNS = "scam_patterns"


@dataclass
class ModerationResult:
    """Result of content moderation."""

    action: ModerationAction
    confidence: float  # 0.0 to 1.0
    reasons: List[str]
    spam_types: List[SpamType]
    metadata: Dict[str, Any]


@dataclass
class UserRiskProfile:
    """User risk assessment profile."""

    user_id: str
    risk_score: float  # 0.0 to 1.0
    spam_count: int
    report_count: int
    account_age_days: int
    verification_status: str
    recent_violations: List[Dict[str, Any]]
    last_updated: datetime


class ChatModerationService:
    """Service for chat moderation and security."""

    def __init__(self):
        self.redis_client: Optional[object] = None

        # Spam detection patterns
        self.spam_patterns = {
            # Dominican Republic specific scam patterns
            "scam_phrases": [
                r"envía\s+dinero\s+urgente",
                r"transferencia\s+inmediata",
                r"necesito\s+dinero\s+prestado",
                r"oportunidad\s+única",
                r"inversión\s+garantizada",
                r"gana\s+dinero\s+fácil",
                r"trabajo\s+desde\s+casa\s+\$\d+",
                r"préstamo\s+sin\s+garantía",
                r"herencia\s+millonaria",
                r"lotería\s+internacional",
            ],
            # Suspicious contact patterns
            "contact_spam": [
                r"whatsapp\s*:?\s*\+?1?\s*\d{3}[-.\s]?\d{3}[-.\s]?\d{4}",
                r"telegram\s*:?\s*@\w+",
                r"llama\s+al\s+\d{3}[-.\s]?\d{3}[-.\s]?\d{4}",
                r"contacta\s+por\s+email",
                r"escríbeme\s+al\s+\d+",
            ],
            # Fake listing indicators
            "fake_listing": [
                r"precio\s+negociable\s+urgente",
                r"vendo\s+por\s+viaje",
                r"oportunidad\s+única\s+hoy",
                r"precio\s+especial\s+por\s+hoy",
                r"solo\s+efectivo\s+hoy",
            ],
            # Inappropriate content
            "inappropriate": [
                r"\b(sexo|sexual|xxx|porn|porno)\b",
                r"\b(drogas|marihuana|cocaína)\b",
                r"\b(armas|pistola|revólver)\b",
            ],
            # Repetitive patterns
            "repetitive": [
                r"(.{10,})\1{2,}",  # Same text repeated 3+ times
                r"([!?]{3,})",  # Excessive punctuation
                r"([A-Z]{10,})",  # Excessive caps
            ],
        }

        # Suspicious domains and URLs
        self.suspicious_domains = {
            "bit.ly",
            "tinyurl.com",
            "t.co",
            "goo.gl",
            "ow.ly",
            "short.link",
            "tiny.cc",
            "is.gd",
            "buff.ly",
        }

        # Rate limiting thresholds
        self.rate_limits = {
            "messages_per_minute": 10,
            "messages_per_hour": 100,
            "identical_messages_per_day": 3,
            "reports_threshold": 5,
            "conversations_per_hour": 20,
        }

        # Risk scoring weights
        self.risk_weights = {
            "spam_count": 0.3,
            "report_count": 0.4,
            "account_age": 0.1,
            "verification_status": 0.2,
        }

    async def get_redis_client(self):
        """Redis removed: return a no-op client to keep interfaces intact."""
        if self.redis_client is None:

            class _NoopRedis:
                async def hget(self, *args, **kwargs):
                    return None

                async def hset(self, *args, **kwargs):
                    return 0

                async def hincrby(self, *args, **kwargs):
                    return 0

                async def get(self, *args, **kwargs):
                    return None

                async def setex(self, *args, **kwargs):
                    return True

                async def expire(self, *args, **kwargs):
                    return True

            self.redis_client = _NoopRedis()
        return self.redis_client

    async def moderate_message(
        self,
        content: str,
        user_id: str,
        conversation_id: str,
        message_type: MessageType = MessageType.TEXT,
        metadata: Optional[Dict[str, Any]] = None,
        db: Optional[AsyncSession] = None,
    ) -> ModerationResult:
        """
        Moderate a message for spam and inappropriate content.

        Args:
            content: Message content to moderate
            user_id: ID of user sending message
            conversation_id: ID of conversation
            message_type: Type of message
            metadata: Additional message metadata
            db: Database session

        Returns:
            ModerationResult with action and details
        """
        try:
            reasons = []
            spam_types = []
            confidence = 0.0
            action = ModerationAction.ALLOW

            # Get user risk profile
            user_risk = await self.get_user_risk_profile(user_id, db)

            # Check rate limiting
            rate_limit_result = await self.check_rate_limits(user_id, conversation_id)
            if rate_limit_result["exceeded"]:
                reasons.append(f"Rate limit exceeded: {rate_limit_result['type']}")
                spam_types.append(SpamType.EXCESSIVE_FREQUENCY)
                confidence += 0.8
                action = ModerationAction.BLOCK

            # Content-based moderation for text messages
            if message_type == MessageType.TEXT and content:
                content_result = await self.moderate_text_content(content, user_risk)
                reasons.extend(content_result["reasons"])
                spam_types.extend(content_result["spam_types"])
                confidence = max(confidence, content_result["confidence"])

                if content_result["action"] != ModerationAction.ALLOW:
                    action = content_result["action"]

            # Check for repetitive content
            repetitive_result = await self.check_repetitive_content(
                content, user_id, conversation_id
            )
            if repetitive_result["is_repetitive"]:
                reasons.append("Repetitive content detected")
                spam_types.append(SpamType.REPETITIVE_CONTENT)
                confidence += 0.6
                if action == ModerationAction.ALLOW:
                    action = ModerationAction.FLAG

            # File-based moderation
            if message_type in (MessageType.IMAGE, MessageType.FILE) and metadata:
                file_result = await self.moderate_file_content(metadata, user_risk)
                reasons.extend(file_result["reasons"])
                confidence = max(confidence, file_result["confidence"])

                if file_result["action"] != ModerationAction.ALLOW:
                    action = file_result["action"]

            # Apply user risk scoring
            if user_risk.risk_score > 0.7:
                reasons.append("High-risk user profile")
                confidence += 0.3
                if action == ModerationAction.ALLOW:
                    action = ModerationAction.FLAG

            # Determine final action based on confidence
            if confidence >= 0.9:
                action = ModerationAction.AUTO_DELETE
            elif confidence >= 0.7:
                action = ModerationAction.QUARANTINE
            elif confidence >= 0.5:
                action = ModerationAction.FLAG

            # Log moderation decision
            await self.log_moderation_decision(
                user_id, conversation_id, content, action, confidence, reasons
            )

            return ModerationResult(
                action=action,
                confidence=min(confidence, 1.0),
                reasons=reasons,
                spam_types=spam_types,
                metadata={
                    "user_risk_score": user_risk.risk_score,
                    "message_type": message_type.value,
                    "timestamp": datetime.utcnow().isoformat(),
                },
            )

        except Exception as e:
            logger.error(f"Error moderating message: {e}")
            return ModerationResult(
                action=ModerationAction.ALLOW,
                confidence=0.0,
                reasons=["Moderation error - allowing by default"],
                spam_types=[],
                metadata={"error": str(e)},
            )

    async def moderate_text_content(
        self, content: str, user_risk: UserRiskProfile
    ) -> Dict[str, Any]:
        """Moderate text content for spam and inappropriate material."""
        reasons = []
        spam_types = []
        confidence = 0.0
        action = ModerationAction.ALLOW

        content_lower = content.lower()

        # Check scam patterns
        for pattern in self.spam_patterns["scam_phrases"]:
            if re.search(pattern, content_lower, re.IGNORECASE):
                reasons.append("Scam pattern detected")
                spam_types.append(SpamType.SCAM_PATTERNS)
                confidence += 0.8
                action = ModerationAction.QUARANTINE
                break

        # Check suspicious contact sharing
        contact_matches = 0
        for pattern in self.spam_patterns["contact_spam"]:
            if re.search(pattern, content, re.IGNORECASE):
                contact_matches += 1

        if contact_matches >= 2:
            reasons.append("Multiple contact methods shared")
            spam_types.append(SpamType.FAKE_CONTACT_INFO)
            confidence += 0.6
            if action == ModerationAction.ALLOW:
                action = ModerationAction.FLAG

        # Check fake listing patterns
        fake_listing_score = 0
        for pattern in self.spam_patterns["fake_listing"]:
            if re.search(pattern, content_lower, re.IGNORECASE):
                fake_listing_score += 1

        if fake_listing_score >= 2:
            reasons.append("Fake listing indicators")
            spam_types.append(SpamType.SCAM_PATTERNS)
            confidence += 0.7
            action = ModerationAction.FLAG

        # Check inappropriate content
        for pattern in self.spam_patterns["inappropriate"]:
            if re.search(pattern, content_lower, re.IGNORECASE):
                reasons.append("Inappropriate content detected")
                spam_types.append(SpamType.INAPPROPRIATE_CONTENT)
                confidence += 0.9
                action = ModerationAction.QUARANTINE
                break

        # Check repetitive patterns
        for pattern in self.spam_patterns["repetitive"]:
            if re.search(pattern, content, re.IGNORECASE):
                reasons.append("Repetitive text pattern")
                spam_types.append(SpamType.REPETITIVE_CONTENT)
                confidence += 0.4
                if action == ModerationAction.ALLOW:
                    action = ModerationAction.FLAG
                break

        # Check suspicious URLs
        url_pattern = r"http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+"
        urls = re.findall(url_pattern, content)

        for url in urls:
            domain = self.extract_domain(url)
            if domain in self.suspicious_domains:
                reasons.append("Suspicious URL detected")
                spam_types.append(SpamType.SUSPICIOUS_LINKS)
                confidence += 0.6
                if action == ModerationAction.ALLOW:
                    action = ModerationAction.FLAG

        # Adjust confidence based on user risk
        if user_risk.risk_score > 0.5:
            confidence += user_risk.risk_score * 0.3

        return {
            "action": action,
            "confidence": confidence,
            "reasons": reasons,
            "spam_types": spam_types,
        }

    async def moderate_file_content(
        self, metadata: Dict[str, Any], user_risk: UserRiskProfile
    ) -> Dict[str, Any]:
        """Moderate file uploads for security and appropriateness."""
        reasons = []
        confidence = 0.0
        action = ModerationAction.ALLOW

        file_info = metadata.get("file_info", {})
        mime_type = file_info.get("mime_type", "")
        file_size = file_info.get("file_size", 0)
        filename = file_info.get("filename", "")

        # Check file size limits
        max_size = 10 * 1024 * 1024  # 10MB
        if file_size > max_size:
            reasons.append("File size exceeds limit")
            confidence += 0.8
            action = ModerationAction.BLOCK

        # Check suspicious file types
        suspicious_extensions = {".exe", ".bat", ".cmd", ".scr", ".pif", ".com"}
        file_ext = filename.lower().split(".")[-1] if "." in filename else ""

        if f".{file_ext}" in suspicious_extensions:
            reasons.append("Suspicious file type")
            confidence += 0.9
            action = ModerationAction.QUARANTINE

        # Check for executable disguised as image
        if mime_type.startswith("image/") and file_ext in ["exe", "bat", "cmd"]:
            reasons.append("Executable disguised as image")
            confidence += 1.0
            action = ModerationAction.AUTO_DELETE

        # Apply user risk factor
        if user_risk.risk_score > 0.7:
            confidence += 0.2
            if action == ModerationAction.ALLOW:
                action = ModerationAction.FLAG

        return {"action": action, "confidence": confidence, "reasons": reasons}

    async def check_rate_limits(
        self, user_id: str, conversation_id: str
    ) -> Dict[str, Any]:
        """Check if user is exceeding rate limits."""
        redis_client = await self.get_redis_client()
        now = time.time()

        # Check messages per minute
        minute_key = f"rate_limit:messages:minute:{user_id}:{int(now // 60)}"
        minute_count = await redis_client.incr(minute_key)
        await redis_client.expire(minute_key, 60)

        if minute_count > self.rate_limits["messages_per_minute"]:
            return {
                "exceeded": True,
                "type": "messages_per_minute",
                "count": minute_count,
            }

        # Check messages per hour
        hour_key = f"rate_limit:messages:hour:{user_id}:{int(now // 3600)}"
        hour_count = await redis_client.incr(hour_key)
        await redis_client.expire(hour_key, 3600)

        if hour_count > self.rate_limits["messages_per_hour"]:
            return {"exceeded": True, "type": "messages_per_hour", "count": hour_count}

        # Check conversations per hour
        conv_hour_key = f"rate_limit:conversations:hour:{user_id}:{int(now // 3600)}"
        await redis_client.sadd(conv_hour_key, conversation_id)
        await redis_client.expire(conv_hour_key, 3600)
        conv_count = await redis_client.scard(conv_hour_key)

        if conv_count > self.rate_limits["conversations_per_hour"]:
            return {
                "exceeded": True,
                "type": "conversations_per_hour",
                "count": conv_count,
            }

        return {"exceeded": False, "type": None, "count": 0}

    async def check_repetitive_content(
        self, content: str, user_id: str, conversation_id: str
    ) -> Dict[str, bool]:
        """Check if content is repetitive or spam."""
        redis_client = await self.get_redis_client()

        # Create content hash
        content_hash = hashlib.md5(content.encode()).hexdigest()

        # Check identical messages in last 24 hours
        day_key = f"content_hash:day:{user_id}:{int(time.time() // 86400)}"
        identical_count = await redis_client.hincrby(day_key, content_hash, 1)
        await redis_client.expire(day_key, 86400)

        if identical_count > self.rate_limits["identical_messages_per_day"]:
            return {"is_repetitive": True, "type": "identical_content"}

        # Check similar content in conversation
        conv_key = f"conversation_content:{conversation_id}"
        recent_messages = await redis_client.lrange(conv_key, 0, 9)  # Last 10 messages

        similar_count = 0
        for msg in recent_messages:
            if self.calculate_similarity(content, msg) > 0.8:
                similar_count += 1

        # Store current message
        await redis_client.lpush(conv_key, content)
        await redis_client.ltrim(conv_key, 0, 19)  # Keep last 20 messages
        await redis_client.expire(conv_key, 3600)  # 1 hour

        if similar_count >= 3:
            return {"is_repetitive": True, "type": "similar_content"}

        return {"is_repetitive": False, "type": None}

    async def get_user_risk_profile(
        self, user_id: str, db: Optional[AsyncSession] = None
    ) -> UserRiskProfile:
        """Get or calculate user risk profile."""
        redis_client = await self.get_redis_client()

        # Try to get cached profile
        cached_profile = await redis_client.get(f"user_risk_profile:{user_id}")
        if cached_profile:
            try:
                profile_data = json.loads(cached_profile)
                return UserRiskProfile(**profile_data)
            except (json.JSONDecodeError, TypeError):
                pass

        # Calculate fresh profile
        if db is None:
            # Return default low-risk profile if no DB access
            return UserRiskProfile(
                user_id=user_id,
                risk_score=0.1,
                spam_count=0,
                report_count=0,
                account_age_days=30,
                verification_status="unverified",
                recent_violations=[],
                last_updated=datetime.utcnow(),
            )

        try:
            # Get user data
            user_result = await db.execute(select(User).where(User.id == user_id))
            user = user_result.scalar_one_or_none()

            if not user:
                return UserRiskProfile(
                    user_id=user_id,
                    risk_score=1.0,  # High risk for non-existent users
                    spam_count=0,
                    report_count=0,
                    account_age_days=0,
                    verification_status="unknown",
                    recent_violations=[],
                    last_updated=datetime.utcnow(),
                )

            # Calculate account age
            account_age = (datetime.utcnow() - user.created_at).days

            # Get spam/report counts
            spam_count = await db.execute(
                select(func.count(Message.id)).where(
                    Message.sender_id == user_id,
                    Message.is_flagged == True,
                    Message.created_at >= datetime.utcnow() - timedelta(days=30),
                )
            )
            spam_count = spam_count.scalar() or 0

            report_count = await db.execute(
                select(func.count(ChatReport.id)).where(
                    ChatReport.reported_user_id == user_id,
                    ChatReport.created_at >= datetime.utcnow() - timedelta(days=30),
                )
            )
            report_count = report_count.scalar() or 0

            # Calculate risk score
            risk_score = self.calculate_user_risk_score(
                spam_count, report_count, account_age, user.is_verified
            )

            profile = UserRiskProfile(
                user_id=user_id,
                risk_score=risk_score,
                spam_count=spam_count,
                report_count=report_count,
                account_age_days=account_age,
                verification_status="verified" if user.is_verified else "unverified",
                recent_violations=[],
                last_updated=datetime.utcnow(),
            )

            # Cache profile for 1 hour
            await redis_client.setex(
                f"user_risk_profile:{user_id}",
                3600,
                json.dumps(profile.__dict__, default=str),
            )

            return profile

        except Exception as e:
            logger.error(f"Error calculating user risk profile: {e}")
            return UserRiskProfile(
                user_id=user_id,
                risk_score=0.5,  # Medium risk on error
                spam_count=0,
                report_count=0,
                account_age_days=1,
                verification_status="unknown",
                recent_violations=[],
                last_updated=datetime.utcnow(),
            )

    def calculate_user_risk_score(
        self,
        spam_count: int,
        report_count: int,
        account_age_days: int,
        is_verified: bool,
    ) -> float:
        """Calculate user risk score based on various factors."""
        risk_score = 0.0

        # Spam count factor (0-1)
        spam_factor = min(spam_count / 10, 1.0)
        risk_score += spam_factor * self.risk_weights["spam_count"]

        # Report count factor (0-1)
        report_factor = min(report_count / 5, 1.0)
        risk_score += report_factor * self.risk_weights["report_count"]

        # Account age factor (newer accounts are riskier)
        age_factor = max(0, 1.0 - (account_age_days / 365))
        risk_score += age_factor * self.risk_weights["account_age"]

        # Verification status factor
        verification_factor = 0.0 if is_verified else 1.0
        risk_score += verification_factor * self.risk_weights["verification_status"]

        return min(risk_score, 1.0)

    def calculate_similarity(self, text1: str, text2: str) -> float:
        """Calculate similarity between two texts using simple algorithm."""
        if not text1 or not text2:
            return 0.0

        # Simple word-based similarity
        words1 = set(text1.lower().split())
        words2 = set(text2.lower().split())

        if not words1 or not words2:
            return 0.0

        intersection = words1.intersection(words2)
        union = words1.union(words2)

        return len(intersection) / len(union) if union else 0.0

    def extract_domain(self, url: str) -> str:
        """Extract domain from URL."""
        try:
            from urllib.parse import urlparse

            parsed = urlparse(url)
            return parsed.netloc.lower()
        except Exception:
            return ""

    async def log_moderation_decision(
        self,
        user_id: str,
        conversation_id: str,
        content: str,
        action: ModerationAction,
        confidence: float,
        reasons: List[str],
    ):
        """Log moderation decision for audit and improvement."""
        redis_client = await self.get_redis_client()

        log_entry = {
            "user_id": user_id,
            "conversation_id": conversation_id,
            "content_hash": hashlib.md5(content.encode()).hexdigest(),
            "action": action.value,
            "confidence": confidence,
            "reasons": reasons,
            "timestamp": datetime.utcnow().isoformat(),
        }

        # Store in Redis list for audit
        await redis_client.lpush("moderation_log", json.dumps(log_entry))
        await redis_client.ltrim("moderation_log", 0, 9999)  # Keep last 10k entries

        # Update user moderation stats
        if action != ModerationAction.ALLOW:
            await redis_client.hincrby("user_moderation_stats", f"{user_id}:flagged", 1)

        logger.info(
            f"Moderation decision: {action.value} for user {user_id} (confidence: {confidence:.2f})"
        )

    async def apply_moderation_action(
        self,
        message_id: str,
        action: ModerationAction,
        reasons: List[str],
        moderator_id: Optional[str] = None,
        db: Optional[AsyncSession] = None,
    ) -> bool:
        """Apply moderation action to a message."""
        if not db:
            return False

        try:
            if action == ModerationAction.FLAG:
                await db.execute(
                    update(Message)
                    .where(Message.id == message_id)
                    .values(
                        is_flagged=True,
                        flagged_reason="; ".join(reasons),
                        moderated_by=moderator_id,
                        moderated_at=datetime.utcnow(),
                    )
                )

            elif action in (ModerationAction.QUARANTINE, ModerationAction.AUTO_DELETE):
                await db.execute(
                    update(Message)
                    .where(Message.id == message_id)
                    .values(
                        is_deleted=True,
                        is_flagged=True,
                        flagged_reason="; ".join(reasons),
                        moderated_by=moderator_id,
                        moderated_at=datetime.utcnow(),
                    )
                )

            await db.commit()
            return True

        except Exception as e:
            logger.error(f"Error applying moderation action: {e}")
            await db.rollback()
            return False

    async def get_moderation_stats(self, days: int = 30) -> Dict[str, Any]:
        """Get moderation statistics for the specified period."""
        redis_client = await self.get_redis_client()

        # Get recent moderation logs
        logs = await redis_client.lrange("moderation_log", 0, -1)

        stats = {
            "total_moderated": 0,
            "actions": {action.value: 0 for action in ModerationAction},
            "spam_types": {spam_type.value: 0 for spam_type in SpamType},
            "avg_confidence": 0.0,
            "top_reasons": {},
            "period_days": days,
        }

        cutoff_date = datetime.utcnow() - timedelta(days=days)
        valid_logs = []

        for log_str in logs:
            try:
                log_entry = json.loads(log_str)
                log_date = datetime.fromisoformat(log_entry["timestamp"])

                if log_date >= cutoff_date:
                    valid_logs.append(log_entry)
            except (json.JSONDecodeError, KeyError, ValueError):
                continue

        if valid_logs:
            stats["total_moderated"] = len(valid_logs)

            # Count actions
            for log_entry in valid_logs:
                action = log_entry.get("action", "allow")
                if action in stats["actions"]:
                    stats["actions"][action] += 1

            # Calculate average confidence
            confidences = [log_entry.get("confidence", 0.0) for log_entry in valid_logs]
            stats["avg_confidence"] = (
                sum(confidences) / len(confidences) if confidences else 0.0
            )

            # Count reasons
            for log_entry in valid_logs:
                for reason in log_entry.get("reasons", []):
                    stats["top_reasons"][reason] = (
                        stats["top_reasons"].get(reason, 0) + 1
                    )

        return stats


# Global instance
chat_moderation_service = ChatModerationService()
