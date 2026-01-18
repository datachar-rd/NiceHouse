"""
WebSocket server with Socket.IO for real-time communication.
Handles chat messages, notifications, and live updates.
Enhanced with authentication, rate limiting, and scaling support.
"""

import asyncio
import hashlib
import ipaddress
import json
import logging
import time
import weakref
from collections import defaultdict
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Set

import socketio
import uvicorn

# Redis removed: single-instance in-memory manager
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware

from app.auth.dependencies import get_current_user
from app.config import get_settings
from app.database import get_db
from app.models.user import User
from app.services.chat_moderation_service import (
    ModerationAction,
    chat_moderation_service,
)
from app.services.user_blocking_service import user_blocking_service
from app.services.websocket_optimization_service import websocket_optimization_service
from app.websocket_config import (
    WebSocketEventType,
    get_rate_limit_for_event,
    get_websocket_config,
    validate_message_data,
)
from app.websocket_middleware import (
    authenticate_connection,
    middleware_manager,
    rate_limit,
    security_check,
)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

settings = get_settings()
ws_config = get_websocket_config()

# Redis-based scaling removed; using in-memory client manager
mgr = None

# Create Socket.IO server with enhanced configuration
sio = socketio.AsyncServer(
    async_mode="asgi",
    cors_allowed_origins=ws_config.allowed_origins,
    client_manager=mgr,
    logger=ws_config.enable_logging,
    engineio_logger=ws_config.enable_logging,
    ping_timeout=ws_config.ping_timeout,
    ping_interval=ws_config.ping_interval,
    max_http_buffer_size=ws_config.max_http_buffer_size,
    allow_upgrades=True,
    compression=ws_config.enable_compression,
)

# Create FastAPI app for WebSocket server
app = FastAPI(
    title="NiceHouse WebSocket Server",
    version="1.0.0",
    description="Real-time WebSocket server for NiceHouse RD",
)

# Add security middleware
app.add_middleware(
    TrustedHostMiddleware,
    allowed_hosts=(
        ["*"] if settings.debug else ["nicehouse.do", "*.nicehouse.do", "localhost"]
    ),
)

# Add CORS middleware with enhanced security
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS.split(","),
    allow_credentials=True,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
    expose_headers=["X-Request-ID"],
    max_age=86400,  # 24 hours
)

# Mount Socket.IO app
socket_app = socketio.ASGIApp(sio, app)

# Enhanced connection management with weak references for memory efficiency
active_connections: Dict[str, Dict[str, str]] = {}  # {user_id: {session_id: room}}
user_sessions: Dict[str, str] = {}  # {session_id: user_id}
conversation_participants: Dict[str, Set[str]] = defaultdict(
    set
)  # {conversation_id: {user_ids}}
connection_metadata: Dict[str, Dict[str, Any]] = (
    {}
)  # {session_id: {ip, user_agent, connected_at}}

# In-memory state replacing Redis
user_online_status: Dict[str, Dict[str, Any]] = {}
typing_state: Dict[str, Dict[str, Any]] = {}
conversation_activity: Dict[str, str] = {}
message_stats_user: Dict[str, int] = defaultdict(int)
message_stats_conversation: Dict[str, int] = defaultdict(int)


# Enhanced rate limiting with multiple tiers
class RateLimitTier:
    def __init__(self, requests: int, window: int, name: str):
        self.requests = requests
        self.window = window
        self.name = name


# Rate limiting tiers
RATE_LIMITS = {
    "connection": RateLimitTier(10, 60, "connection"),  # 10 connections per minute
    "message": RateLimitTier(60, 60, "message"),  # 60 messages per minute
    "join": RateLimitTier(30, 60, "join"),  # 30 room joins per minute
    "typing": RateLimitTier(120, 60, "typing"),  # 120 typing events per minute
}

rate_limit_storage: Dict[str, Dict[str, List[float]]] = defaultdict(
    lambda: defaultdict(list)
)

# Connection limits per user (from config)
MAX_CONNECTIONS_PER_USER = ws_config.max_connections_per_user
MAX_TOTAL_CONNECTIONS = ws_config.max_total_connections

# Security settings
BLOCKED_IPS: Set[str] = set()
SUSPICIOUS_ACTIVITY_THRESHOLD = 100  # events per minute


# Redis client removed
async def get_redis_client():
    return None


async def close_redis_client():
    return None


def check_rate_limit(user_id: str, limit_type: str = "message") -> bool:
    """Enhanced rate limiting with multiple tiers and IP-based blocking."""
    if limit_type not in RATE_LIMITS:
        logger.warning(f"Unknown rate limit type: {limit_type}")
        return False

    rate_limit = RATE_LIMITS[limit_type]
    now = time.time()
    user_requests = rate_limit_storage[user_id][limit_type]

    # Remove old requests outside the window
    user_requests[:] = [
        req_time for req_time in user_requests if now - req_time < rate_limit.window
    ]

    # Check if under limit
    if len(user_requests) >= rate_limit.requests:
        logger.warning(f"Rate limit exceeded for user {user_id}, type {limit_type}")
        return False

    # Add current request
    user_requests.append(now)
    return True


def check_ip_rate_limit(ip_address: str, limit_type: str = "connection") -> bool:
    """Check rate limits by IP address for additional security."""
    if ip_address in BLOCKED_IPS:
        return False

    # Use IP address as identifier for rate limiting
    return check_rate_limit(f"ip:{ip_address}", limit_type)


def get_client_ip(environ: dict) -> str:
    """Extract client IP address from environment."""
    # Check for forwarded headers (behind proxy)
    forwarded_for = environ.get("HTTP_X_FORWARDED_FOR")
    if forwarded_for:
        # Take the first IP in the chain
        return forwarded_for.split(",")[0].strip()

    real_ip = environ.get("HTTP_X_REAL_IP")
    if real_ip:
        return real_ip

    # Fallback to remote address
    return environ.get("REMOTE_ADDR", "unknown")


def is_suspicious_activity(user_id: str) -> bool:
    """Detect suspicious activity patterns."""
    now = time.time()
    total_requests = 0

    # Count all requests across all types in the last minute
    for limit_type in RATE_LIMITS:
        user_requests = rate_limit_storage[user_id][limit_type]
        recent_requests = [req for req in user_requests if now - req < 60]
        total_requests += len(recent_requests)

    return total_requests > SUSPICIOUS_ACTIVITY_THRESHOLD


async def validate_conversation_access(user_id: str, conversation_id: str) -> bool:
    """Validate if user has access to conversation."""
    try:
        # TODO: Implement proper conversation access validation
        # For now, allow access if user is in conversation_participants
        return user_id in conversation_participants.get(conversation_id, set())
    except Exception as e:
        logger.error(f"Error validating conversation access: {e}")
        return False


def sanitize_message_content(content: str) -> str:
    """Sanitize message content to prevent XSS and other attacks."""
    # Basic sanitization - remove HTML tags and limit length
    import re

    content = re.sub(r"<[^>]+>", "", content)  # Remove HTML tags
    content = content.strip()[:1000]  # Limit length
    return content


@sio.event
async def connect(sid: str, environ: dict, auth: Optional[dict] = None):
    """Enhanced connection handler with comprehensive security checks."""
    client_ip = get_client_ip(environ)
    user_agent = environ.get("HTTP_USER_AGENT", "unknown")

    try:
        # Check if IP is blocked
        if client_ip in BLOCKED_IPS:
            logger.warning(f"Connection {sid} rejected: Blocked IP {client_ip}")
            await sio.disconnect(sid)
            return False

        # Check IP-based rate limiting
        if not check_ip_rate_limit(client_ip, "connection"):
            logger.warning(
                f"Connection {sid} rejected: IP rate limit exceeded for {client_ip}"
            )
            await sio.disconnect(sid)
            return False

        # Check total connection limit
        total_connections = sum(
            len(sessions) for sessions in active_connections.values()
        )
        if total_connections >= MAX_TOTAL_CONNECTIONS:
            logger.warning(
                f"Connection {sid} rejected: Server at capacity ({total_connections})"
            )
            await sio.emit(
                "server_capacity_error", {"message": "Server at capacity"}, room=sid
            )
            await sio.disconnect(sid)
            return False

        # Check for authentication
        if not auth or "token" not in auth:
            logger.warning(
                f"Connection {sid} rejected: No authentication token from {client_ip}"
            )
            await sio.emit(
                "auth_error", {"message": "Authentication required"}, room=sid
            )
            await sio.disconnect(sid)
            return False

        # Verify token and get user using middleware
        token = auth["token"]
        user_data = await authenticate_connection(token, client_ip)
        if not user_data:
            logger.warning(
                f"Connection {sid} rejected: Authentication failed from {client_ip}"
            )
            await sio.emit("auth_error", {"message": "Authentication failed"}, room=sid)
            await sio.disconnect(sid)
            return False

        user_id = user_data["id"]

        # Check user-specific rate limiting
        if not check_rate_limit(user_id, "connection"):
            logger.warning(
                f"Connection {sid} rejected: User rate limit exceeded for {user_id}"
            )
            await sio.emit(
                "rate_limit_error", {"message": "Too many connections"}, room=sid
            )
            await sio.disconnect(sid)
            return False

        # Check per-user connection limit
        user_connection_count = len(active_connections.get(user_id, {}))
        if user_connection_count >= MAX_CONNECTIONS_PER_USER:
            logger.warning(
                f"Connection {sid} rejected: User {user_id} has too many connections ({user_connection_count})"
            )
            await sio.emit(
                "connection_limit_error",
                {"message": "Too many active sessions"},
                room=sid,
            )
            await sio.disconnect(sid)
            return False

        # Check for suspicious activity
        if is_suspicious_activity(user_id):
            logger.warning(
                f"Connection {sid} rejected: Suspicious activity detected for user {user_id}"
            )
            await sio.emit(
                "security_error", {"message": "Suspicious activity detected"}, room=sid
            )
            await sio.disconnect(sid)
            return False

        # Store connection mapping and metadata
        user_sessions[sid] = user_id
        if user_id not in active_connections:
            active_connections[user_id] = {}
        active_connections[user_id][sid] = "general"

        # Store connection metadata
        connection_metadata[sid] = {
            "ip": client_ip,
            "user_agent": user_agent,
            "connected_at": datetime.utcnow().isoformat(),
            "user_id": user_id,
        }

        # Join user to their personal room
        await sio.enter_room(sid, f"user_{user_id}")

        # Update user online status in-memory
        user_online_status[user_id] = {
            "status": "online",
            "last_seen": datetime.utcnow().isoformat(),
            "session_count": len(active_connections[user_id]),
            "last_ip": client_ip,
            "last_user_agent": user_agent[:100],
        }

        logger.info(f"User {user_id} connected with session {sid} from {client_ip}")

        # Send connection confirmation with server info
        await sio.emit(
            "connected",
            {
                "user_id": user_id,
                "session_id": sid,
                "timestamp": datetime.utcnow().isoformat(),
                "server_info": {
                    "version": "1.0.0",
                    "features": ["chat", "notifications", "typing_indicators"],
                },
            },
            room=sid,
        )

        # Notify user's contacts about online status (if first session)
        if len(active_connections[user_id]) == 1:
            await sio.emit(
                "user_online",
                {"user_id": user_id, "timestamp": datetime.utcnow().isoformat()},
                room=f"contacts_{user_id}",
            )

        return True

    except Exception as e:
        logger.error(f"Error during connection {sid} from {client_ip}: {e}")
        await sio.emit("connection_error", {"message": "Connection failed"}, room=sid)
        await sio.disconnect(sid)
        return False


@sio.event
async def disconnect(sid: str):
    """Enhanced disconnection handler with comprehensive cleanup."""
    try:
        # Get connection metadata
        metadata = connection_metadata.pop(sid, {})
        client_ip = metadata.get("ip", "unknown")

        # Get user_id from session mapping
        user_id = user_sessions.pop(sid, None)

        if user_id:
            # Remove from active connections
            if user_id in active_connections and sid in active_connections[user_id]:
                del active_connections[user_id][sid]

                redis_conn = await get_redis_client()

                # If no more sessions for this user, mark as offline
                if not active_connections[user_id]:
                    del active_connections[user_id]

                    # Update user offline status in Redis
                    await redis_conn.hset(
                        "user_online_status",
                        user_id,
                        json.dumps(
                            {
                                "status": "offline",
                                "last_seen": datetime.utcnow().isoformat(),
                                "session_count": 0,
                                "last_ip": client_ip,
                            }
                        ),
                    )

                    # Clean up typing indicators
                    typing_keys = await redis_conn.keys(f"typing:*:{user_id}")
                    if typing_keys:
                        await redis_conn.delete(*typing_keys)

                    # Notify user's contacts about offline status
                    await sio.emit(
                        "user_offline",
                        {
                            "user_id": user_id,
                            "timestamp": datetime.utcnow().isoformat(),
                        },
                        room=f"contacts_{user_id}",
                    )

                    logger.info(
                        f"User {user_id} went offline (session {sid}) from {client_ip}"
                    )
                else:
                    # Update session count in-memory
                    user_online_status[user_id] = {
                        "status": "online",
                        "last_seen": datetime.utcnow().isoformat(),
                        "session_count": len(active_connections[user_id]),
                        "last_ip": client_ip,
                    }

                    logger.info(
                        f"User {user_id} disconnected session {sid} from {client_ip} (still has {len(active_connections[user_id])} sessions)"
                    )
                # No cross-server tracking in-memory

            # Clean up conversation participants (only if user has no other sessions)
            if user_id not in active_connections:
                for conv_id, participants in list(conversation_participants.items()):
                    if user_id in participants:
                        participants.discard(user_id)
                        # Notify remaining participants
                        if participants:
                            await sio.emit(
                                "user_left_conversation",
                                {
                                    "conversation_id": conv_id,
                                    "user_id": user_id,
                                    "timestamp": datetime.utcnow().isoformat(),
                                },
                                room=f"conversation_{conv_id}",
                            )
                        else:
                            # Clean up empty conversation
                            del conversation_participants[conv_id]

        else:
            logger.info(
                f"Session {sid} disconnected from {client_ip} (no user mapping found)"
            )

        # Clean up any remaining metadata
        if sid in connection_metadata:
            del connection_metadata[sid]

    except Exception as e:
        logger.error(f"Error during disconnection {sid}: {e}")


@sio.event
@rate_limit("join")
@security_check()
async def join_conversation(sid: str, data: dict):
    """Enhanced conversation joining with proper validation and rate limiting."""
    try:
        user_id = user_sessions.get(sid)
        if not user_id:
            await sio.emit("error", {"message": "Authentication required"}, room=sid)
            return

        conversation_id = data.get("conversation_id")
        if not conversation_id:
            await sio.emit("error", {"message": "conversation_id required"}, room=sid)
            return

        # Validate conversation_id format (basic UUID check)
        try:
            import uuid

            uuid.UUID(conversation_id)
        except ValueError:
            await sio.emit(
                "error", {"message": "Invalid conversation_id format"}, room=sid
            )
            return

        # Check rate limiting for joining rooms
        if not check_rate_limit(user_id, "join"):
            await sio.emit(
                "rate_limit_error", {"message": "Too many join requests"}, room=sid
            )
            return

        # Validate conversation access
        # TODO: Implement proper database validation
        # For now, add user to conversation participants
        conversation_participants[conversation_id].add(user_id)

        # Join conversation room
        await sio.enter_room(sid, f"conversation_{conversation_id}")

        # Get current participants for the response
        current_participants = list(conversation_participants[conversation_id])

        # Notify user of successful join with participant info
        await sio.emit(
            "joined_conversation",
            {
                "conversation_id": conversation_id,
                "participants": current_participants,
                "timestamp": datetime.utcnow().isoformat(),
            },
            room=sid,
        )

        # Notify other participants that user joined
        await sio.emit(
            "user_joined_conversation",
            {
                "conversation_id": conversation_id,
                "user_id": user_id,
                "participant_count": len(current_participants),
                "timestamp": datetime.utcnow().isoformat(),
            },
            room=f"conversation_{conversation_id}",
            skip_sid=sid,
        )

        logger.info(
            f"User {user_id} (session {sid}) joined conversation {conversation_id}"
        )

    except Exception as e:
        logger.error(f"Error joining conversation: {e}")
        await sio.emit("error", {"message": "Failed to join conversation"}, room=sid)


@sio.event
async def leave_conversation(sid: str, data: dict):
    """Leave a conversation room with proper cleanup."""
    try:
        user_id = user_sessions.get(sid)
        if not user_id:
            return

        conversation_id = data.get("conversation_id")
        if not conversation_id:
            return

        # Leave conversation room
        await sio.leave_room(sid, f"conversation_{conversation_id}")

        # Remove from participants if no other sessions
        user_has_other_sessions = any(
            other_sid != sid
            and other_sid in user_sessions
            and user_sessions[other_sid] == user_id
            for other_sid in user_sessions
        )

        if not user_has_other_sessions:
            conversation_participants[conversation_id].discard(user_id)
            if not conversation_participants[conversation_id]:
                del conversation_participants[conversation_id]

        # Notify user of successful leave
        await sio.emit(
            "left_conversation",
            {
                "conversation_id": conversation_id,
                "timestamp": datetime.utcnow().isoformat(),
            },
            room=sid,
        )

        # Notify other participants that user left
        await sio.emit(
            "user_left_conversation",
            {
                "conversation_id": conversation_id,
                "user_id": user_id,
                "timestamp": datetime.utcnow().isoformat(),
            },
            room=f"conversation_{conversation_id}",
        )

        logger.info(
            f"User {user_id} (session {sid}) left conversation {conversation_id}"
        )

    except Exception as e:
        logger.error(f"Error leaving conversation: {e}")


@sio.event
@rate_limit("message")
@security_check()
async def send_message(sid: str, data: dict):
    """Enhanced message sending with comprehensive validation and security."""
    try:
        user_id = user_sessions.get(sid)
        if not user_id:
            await sio.emit("error", {"message": "Authentication required"}, room=sid)
            return

        conversation_id = data.get("conversation_id")
        message_content = data.get("content")
        message_type = data.get("type", "text")
        metadata = data.get("metadata", {})

        # Validate required fields
        if not conversation_id or not message_content:
            await sio.emit(
                "error", {"message": "conversation_id and content required"}, room=sid
            )
            return

        # Validate conversation_id format
        try:
            import uuid

            uuid.UUID(conversation_id)
        except ValueError:
            await sio.emit(
                "error", {"message": "Invalid conversation_id format"}, room=sid
            )
            return

        # Check message rate limiting
        if not check_rate_limit(user_id, "message"):
            await sio.emit(
                "rate_limit_error", {"message": "Too many messages"}, room=sid
            )
            return

        # Validate conversation access
        if not await validate_conversation_access(user_id, conversation_id):
            await sio.emit(
                "error", {"message": "Access denied to conversation"}, room=sid
            )
            return

        # Check if user is blocked
        other_participants = conversation_participants.get(conversation_id, set()) - {
            user_id
        }
        for other_user in other_participants:
            block_status = await user_blocking_service.is_user_blocked(
                other_user, user_id, conversation_id
            )
            if block_status["is_blocked"]:
                await sio.emit(
                    "error", {"message": "You are blocked by this user"}, room=sid
                )
                return

        # Validate message type
        allowed_types = ["text", "image", "file", "location", "contact"]
        if message_type not in allowed_types:
            await sio.emit(
                "error",
                {"message": f"Invalid message type. Allowed: {allowed_types}"},
                room=sid,
            )
            return

        # Validate message content length
        if len(message_content) > 4000:  # 4KB limit
            await sio.emit("error", {"message": "Message content too long"}, room=sid)
            return

        # Moderate message content
        try:
            from app.models.chat import MessageType

            msg_type = MessageType.TEXT
            if message_type == "image":
                msg_type = MessageType.IMAGE
            elif message_type == "file":
                msg_type = MessageType.FILE

            moderation_result = await chat_moderation_service.moderate_message(
                content=message_content,
                user_id=user_id,
                conversation_id=conversation_id,
                message_type=msg_type,
                metadata=metadata,
            )

            # Handle moderation actions
            if moderation_result.action == ModerationAction.BLOCK:
                await sio.emit(
                    "message_blocked",
                    {
                        "message": f"Message blocked: {'; '.join(moderation_result.reasons)}",
                        "reasons": moderation_result.reasons,
                    },
                    room=sid,
                )
                return

            elif moderation_result.action == ModerationAction.QUARANTINE:
                await sio.emit(
                    "message_quarantined",
                    {
                        "message": "Message quarantined for review",
                        "temp_id": temp_message_id,
                    },
                    room=sid,
                )
                # Don't broadcast quarantined messages
                return

        except Exception as e:
            logger.error(f"Error moderating WebSocket message: {e}")
            # Continue with message if moderation fails

        # Sanitize message content
        sanitized_content = sanitize_message_content(message_content)
        if not sanitized_content and message_type == "text":
            await sio.emit("error", {"message": "Invalid message content"}, room=sid)
            return

        # Validate metadata size
        if len(json.dumps(metadata)) > 1000:  # 1KB metadata limit
            await sio.emit("error", {"message": "Message metadata too large"}, room=sid)
            return

        # Generate temporary message ID (will be replaced by database ID)
        temp_message_id = str(uuid.uuid4())
        timestamp = datetime.utcnow().isoformat()

        # TODO: Save message to database and get real ID
        # For now, use temporary data
        message_data = {
            "id": temp_message_id,
            "conversation_id": conversation_id,
            "sender_id": user_id,
            "content": sanitized_content,
            "type": message_type,
            "metadata": metadata,
            "created_at": timestamp,
            "is_read": False,
            "edited": False,
        }

        # Store message in-memory for temporary persistence
        # Note: in-memory only for single-instance dev; no TTL enforcement
        conversation_activity[conversation_id] = timestamp

        # Broadcast message to conversation room
        await sio.emit(
            "new_message", message_data, room=f"conversation_{conversation_id}"
        )

        # Send delivery confirmation to sender
        await sio.emit(
            "message_sent",
            {
                "temp_id": temp_message_id,
                "message_id": temp_message_id,  # Will be real ID from database
                "conversation_id": conversation_id,
                "timestamp": timestamp,
                "status": "delivered",
            },
            room=sid,
        )

        # Update message statistics (in-memory)
        message_stats_user[user_id] += 1
        message_stats_conversation[conversation_id] += 1

        logger.info(
            f"Message ({message_type}) sent by user {user_id} to conversation {conversation_id}"
        )

    except Exception as e:
        logger.error(f"Error sending message: {e}")
        await sio.emit("error", {"message": "Failed to send message"}, room=sid)


@sio.event
@rate_limit("typing")
@security_check()
async def typing_start(sid: str, data: dict):
    """Enhanced typing start indicator with rate limiting and validation."""
    try:
        user_id = user_sessions.get(sid)
        if not user_id:
            return

        conversation_id = data.get("conversation_id")
        if not conversation_id:
            return

        # Validate conversation_id format
        try:
            import uuid

            uuid.UUID(conversation_id)
        except ValueError:
            return

        # Check typing rate limiting (more lenient than messages)
        if not check_rate_limit(user_id, "typing"):
            return

        # Validate conversation access
        if not await validate_conversation_access(user_id, conversation_id):
            return

        # Check if user is already typing (avoid spam)
        key = f"{conversation_id}:{user_id}"
        existing = typing_state.get(key)
        now_ts = time.time()
        if existing and existing.get("expires_at", 0) > now_ts:
            typing_state[key]["expires_at"] = now_ts + 10
            return

        typing_data = {
            "conversation_id": conversation_id,
            "user_id": user_id,
            "timestamp": datetime.utcnow().isoformat(),
        }

        # Broadcast to other participants in conversation
        await sio.emit(
            "typing_start",
            typing_data,
            room=f"conversation_{conversation_id}",
            skip_sid=sid,
        )

        # Store typing state in-memory with expiration
        typing_state[key] = {
            "started_at": datetime.utcnow().isoformat(),
            "session_id": sid,
            "expires_at": now_ts + 10,
        }

    except Exception as e:
        logger.error(f"Error handling typing start: {e}")


@sio.event
@rate_limit("typing")
@security_check()
async def typing_stop(sid: str, data: dict):
    """Enhanced typing stop indicator with validation."""
    try:
        user_id = user_sessions.get(sid)
        if not user_id:
            return

        conversation_id = data.get("conversation_id")
        if not conversation_id:
            return

        # Validate conversation_id format
        try:
            import uuid

            uuid.UUID(conversation_id)
        except ValueError:
            return

        # Validate conversation access
        if not await validate_conversation_access(user_id, conversation_id):
            return

        # Check if user was actually typing
        key = f"{conversation_id}:{user_id}"
        if key not in typing_state:
            return  # User wasn't typing

        typing_data = {
            "conversation_id": conversation_id,
            "user_id": user_id,
            "timestamp": datetime.utcnow().isoformat(),
        }

        # Broadcast to other participants in conversation
        await sio.emit(
            "typing_stop",
            typing_data,
            room=f"conversation_{conversation_id}",
            skip_sid=sid,
        )

        # Remove typing state in-memory
        typing_state.pop(key, None)

    except Exception as e:
        logger.error(f"Error handling typing stop: {e}")


@sio.event
async def mark_messages_read(sid: str, data: dict):
    """Mark messages as read in a conversation."""
    try:
        user_id = user_sessions.get(sid)
        if not user_id:
            await sio.emit("error", {"message": "Authentication required"}, room=sid)
            return

        conversation_id = data.get("conversation_id")
        message_ids = data.get("message_ids", [])

        if not conversation_id:
            await sio.emit("error", {"message": "conversation_id required"}, room=sid)
            return

        # Validate conversation access
        if not await validate_conversation_access(user_id, conversation_id):
            await sio.emit(
                "error", {"message": "Access denied to conversation"}, room=sid
            )
            return

        # TODO: Update message read status in database

        # Notify other participants about read status
        read_data = {
            "conversation_id": conversation_id,
            "user_id": user_id,
            "message_ids": message_ids,
            "timestamp": datetime.utcnow().isoformat(),
        }

        await sio.emit(
            "messages_read",
            read_data,
            room=f"conversation_{conversation_id}",
            skip_sid=sid,
        )

        logger.info(
            f"User {user_id} marked {len(message_ids)} messages as read in conversation {conversation_id}"
        )

    except Exception as e:
        logger.error(f"Error marking messages as read: {e}")
        await sio.emit(
            "error", {"message": "Failed to mark messages as read"}, room=sid
        )


@sio.event
async def get_online_users(sid: str, data: dict):
    """Get online status of users."""
    try:
        user_id = user_sessions.get(sid)
        if not user_id:
            await sio.emit("error", {"message": "Authentication required"}, room=sid)
            return

        user_ids = data.get("user_ids", [])
        if not user_ids:
            await sio.emit("error", {"message": "user_ids required"}, room=sid)
            return

        # Get online status from in-memory store
        online_status = {}
        for uid in user_ids:
            online_status[uid] = user_online_status.get(
                uid, {"status": "offline", "last_seen": None}
            )

        await sio.emit(
            "online_users_status",
            {"users": online_status, "timestamp": datetime.utcnow().isoformat()},
            room=sid,
        )

    except Exception as e:
        logger.error(f"Error getting online users: {e}")
        await sio.emit("error", {"message": "Failed to get online users"}, room=sid)


async def send_notification_to_user(user_id: str, notification: dict):
    """Send notification to specific user."""
    try:
        await sio.emit("notification", notification, room=f"user_{user_id}")
        logger.info(f"Notification sent to user {user_id}")
    except Exception as e:
        logger.error(f"Error sending notification to user {user_id}: {e}")


async def broadcast_to_conversation(conversation_id: str, event: str, data: dict):
    """Broadcast event to conversation participants."""
    try:
        await sio.emit(event, data, room=f"conversation_{conversation_id}")
        logger.info(f"Event '{event}' broadcasted to conversation {conversation_id}")
    except Exception as e:
        logger.error(f"Error broadcasting to conversation {conversation_id}: {e}")


async def broadcast_property_update(property_id: str, update_data: dict):
    """Broadcast property updates to interested users."""
    try:
        await sio.emit(
            "property_update",
            {"property_id": property_id, "data": update_data},
            room="property_updates",
        )
        logger.info(f"Property update broadcasted for {property_id}")
    except Exception as e:
        logger.error(f"Error broadcasting property update: {e}")


async def get_conversation_participants_online_status(conversation_id: str) -> dict:
    """Get online status of conversation participants."""
    try:
        participants = conversation_participants.get(conversation_id, set())
        online_status = {}

        for user_id in participants:
            online_status[user_id] = user_online_status.get(
                user_id, {"status": "offline", "last_seen": None}
            )

        return online_status
    except Exception as e:
        logger.error(f"Error getting participants online status: {e}")
        return {}


async def cleanup_expired_typing_indicators():
    """Clean up expired typing indicators from memory."""
    now_ts = time.time()
    removed = 0
    for key, val in list(typing_state.items()):
        if val.get("expires_at", 0) <= now_ts:
            typing_state.pop(key, None)
            removed += 1
    if removed:
        logger.info(f"Cleaned up {removed} expired typing indicators")


async def get_server_stats() -> dict:
    """Get current server statistics."""
    try:
        total_connections = sum(
            len(sessions) for sessions in active_connections.values()
        )
        total_users = len(active_connections)
        total_conversations = len(conversation_participants)

        return {
            "total_connections": total_connections,
            "total_users": total_users,
            "total_conversations": total_conversations,
            "redis_memory": "removed",
            "server_uptime": datetime.utcnow().isoformat(),
            "rate_limit_storage_size": len(rate_limit_storage),
        }
    except Exception as e:
        logger.error(f"Error getting server stats: {e}")
        return {}


async def broadcast_server_maintenance(message: str, delay_seconds: int = 60):
    """Broadcast server maintenance notification to all connected users."""
    try:
        maintenance_data = {
            "type": "server_maintenance",
            "message": message,
            "delay_seconds": delay_seconds,
            "timestamp": datetime.utcnow().isoformat(),
        }

        # Broadcast to all connected users
        await sio.emit("server_notification", maintenance_data)

        logger.info(f"Server maintenance notification sent: {message}")

    except Exception as e:
        logger.error(f"Error broadcasting maintenance notification: {e}")


async def force_disconnect_user(user_id: str, reason: str = "Administrative action"):
    """Force disconnect all sessions for a specific user."""
    try:
        if user_id not in active_connections:
            return False

        sessions = list(active_connections[user_id].keys())

        for session_id in sessions:
            await sio.emit(
                "force_disconnect",
                {"reason": reason, "timestamp": datetime.utcnow().isoformat()},
                room=session_id,
            )

            await sio.disconnect(session_id)

        logger.info(
            f"Force disconnected user {user_id} ({len(sessions)} sessions): {reason}"
        )
        return True

    except Exception as e:
        logger.error(f"Error force disconnecting user {user_id}: {e}")
        return False


# Enhanced health check endpoint
@app.get("/health")
async def health_check():
    """Comprehensive health check endpoint."""
    # Redis removed; consider service healthy if process is running
    redis_healthy = True

    # Get basic stats
    total_connections = sum(len(sessions) for sessions in active_connections.values())

    health_status = {
        "status": "healthy",
        "service": "websocket",
        "version": "1.0.0",
        "timestamp": datetime.utcnow().isoformat(),
        "checks": {
            "redis": "removed",
            "connections": (
                "healthy"
                if total_connections < MAX_TOTAL_CONNECTIONS * 0.9
                else "warning"
            ),
        },
        "metrics": {
            "active_connections": total_connections,
            "active_users": len(active_connections),
            "max_connections": MAX_TOTAL_CONNECTIONS,
        },
    }

    return health_status


# Enhanced WebSocket info endpoint
@app.get("/ws/info")
async def websocket_info():
    """Get comprehensive WebSocket server information."""
    stats = await get_server_stats()

    return {
        "server_info": {
            "version": "1.0.0",
            "features": ["chat", "notifications", "typing_indicators", "rate_limiting"],
            "limits": {
                "max_connections_per_user": MAX_CONNECTIONS_PER_USER,
                "max_total_connections": MAX_TOTAL_CONNECTIONS,
                "rate_limits": {
                    name: {"requests": limit.requests, "window": limit.window}
                    for name, limit in RATE_LIMITS.items()
                },
            },
        },
        "current_stats": stats,
    }


# Admin endpoint for server statistics
@app.get("/ws/admin/stats")
async def admin_stats():
    """Get detailed server statistics (admin only)."""
    # TODO: Add admin authentication

    stats = await get_server_stats()

    # Add more detailed information
    detailed_stats = {
        **stats,
        "connection_details": {
            "users_by_connection_count": {},
            "top_active_conversations": [],
            "rate_limit_violations": {},
        },
    }

    # Analyze connection patterns
    connection_counts = {}
    for user_id, sessions in active_connections.items():
        count = len(sessions)
        connection_counts[count] = connection_counts.get(count, 0) + 1

    detailed_stats["connection_details"][
        "users_by_connection_count"
    ] = connection_counts

    return detailed_stats


# Admin endpoint for maintenance operations
@app.post("/ws/admin/maintenance")
async def admin_maintenance(request: Request):
    """Trigger maintenance operations (admin only)."""
    # TODO: Add admin authentication

    body = await request.json()
    action = body.get("action")

    if action == "cleanup_typing":
        await cleanup_expired_typing_indicators()
        return {"status": "success", "action": "cleanup_typing"}

    elif action == "broadcast_message":
        message = body.get("message", "Server maintenance notification")
        delay = body.get("delay_seconds", 60)
        await broadcast_server_maintenance(message, delay)
        return {"status": "success", "action": "broadcast_message"}

    elif action == "disconnect_user":
        user_id = body.get("user_id")
        reason = body.get("reason", "Administrative action")
        if user_id:
            success = await force_disconnect_user(user_id, reason)
            return {
                "status": "success" if success else "failed",
                "action": "disconnect_user",
            }

    return {"status": "error", "message": "Unknown action"}


# Startup and shutdown events
@app.on_event("startup")
async def startup_event():
    """Initialize WebSocket server on startup."""
    logger.info("WebSocket server starting up...")

    # No Redis to initialize; clean any in-memory state if needed
    active_connections.clear()
    user_sessions.clear()
    conversation_participants.clear()
    connection_metadata.clear()


@app.on_event("shutdown")
async def shutdown_event():
    """Clean up WebSocket server on shutdown."""
    logger.info("WebSocket server shutting down...")

    # Notify all connected users
    try:
        await broadcast_server_maintenance("Server is shutting down for maintenance", 0)
        await asyncio.sleep(1)  # Give time for notifications to be sent
    except Exception as e:
        logger.error(f"Error notifying users of shutdown: {e}")

    # Stop middleware manager
    try:
        await middleware_manager.stop()
        logger.info("WebSocket middleware stopped")
    except Exception as e:
        logger.error(f"Error stopping middleware: {e}")

    # No Redis connections to close

    logger.info("WebSocket server shutdown complete")


if __name__ == "__main__":
    uvicorn.run(
        "app.websocket_server:socket_app",
        host="0.0.0.0",
        port=8080,
        reload=settings.DEBUG,
        log_level="info",
    )
