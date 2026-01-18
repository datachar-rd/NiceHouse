"""
WebSocket server configuration and settings.
Centralized configuration for WebSocket functionality.
"""

from enum import Enum
from typing import Dict, List, Optional

from pydantic import BaseModel, Field

from app.config import get_settings

settings = get_settings()


class WebSocketEventType(str, Enum):
    """WebSocket event types."""

    CONNECT = "connect"
    DISCONNECT = "disconnect"
    JOIN_CONVERSATION = "join_conversation"
    LEAVE_CONVERSATION = "leave_conversation"
    SEND_MESSAGE = "send_message"
    TYPING_START = "typing_start"
    TYPING_STOP = "typing_stop"
    MARK_MESSAGES_READ = "mark_messages_read"
    GET_ONLINE_USERS = "get_online_users"


class MessageType(str, Enum):
    """Message types supported by the WebSocket server."""

    TEXT = "text"
    IMAGE = "image"
    FILE = "file"
    LOCATION = "location"
    CONTACT = "contact"
    SYSTEM = "system"


class RateLimitRule(BaseModel):
    """Rate limiting rule configuration."""

    requests: int = Field(description="Number of requests allowed")
    window: int = Field(description="Time window in seconds")
    block_duration: int = Field(
        description="Block duration in seconds after limit exceeded"
    )


class WebSocketConfig(BaseModel):
    """WebSocket server configuration."""

    # Server settings
    host: str = Field(default="0.0.0.0", description="WebSocket server host")
    port: int = Field(default=8080, description="WebSocket server port")
    path: str = Field(default="/socket.io/", description="Socket.IO path")

    # Connection limits
    max_connections_per_user: int = Field(
        default=5, description="Maximum connections per user"
    )
    max_total_connections: int = Field(
        default=10000, description="Maximum total connections"
    )
    connection_queue_size: int = Field(default=100, description="Connection queue size")

    # Timeouts
    ping_timeout: int = Field(default=60, description="Ping timeout in seconds")
    ping_interval: int = Field(default=25, description="Ping interval in seconds")
    connection_timeout: int = Field(
        default=30, description="Connection timeout in seconds"
    )
    disconnect_timeout: int = Field(
        default=5, description="Disconnect timeout in seconds"
    )

    # Message limits
    max_message_size: int = Field(
        default=4000, description="Maximum message content size in characters"
    )
    max_metadata_size: int = Field(
        default=1000, description="Maximum message metadata size in bytes"
    )
    max_http_buffer_size: int = Field(
        default=1000000, description="Maximum HTTP buffer size in bytes"
    )
    max_message_queue_size: int = Field(
        default=1000, description="Maximum message queue size per connection"
    )

    # Rate limiting rules
    rate_limits: Dict[str, RateLimitRule] = Field(
        default_factory=lambda: {
            "connection": RateLimitRule(requests=10, window=60, block_duration=300),
            "message": RateLimitRule(requests=60, window=60, block_duration=60),
            "join": RateLimitRule(requests=30, window=60, block_duration=120),
            "typing": RateLimitRule(requests=120, window=60, block_duration=30),
            "file_upload": RateLimitRule(requests=10, window=300, block_duration=600),
        }
    )

    # Security settings
    enable_compression: bool = Field(
        default=True, description="Enable message compression"
    )
    enable_cors: bool = Field(default=True, description="Enable CORS")
    allowed_origins: List[str] = Field(
        default_factory=lambda: settings.CORS_ORIGINS.split(","),
        description="Allowed CORS origins",
    )
    enable_csrf_protection: bool = Field(
        default=True, description="Enable CSRF protection"
    )
    max_auth_attempts: int = Field(
        default=5, description="Maximum authentication attempts per IP"
    )
    auth_attempt_window: int = Field(
        default=300, description="Authentication attempt window in seconds"
    )

    # Redis settings removed; using in-memory defaults

    # Logging
    enable_logging: bool = Field(default=True, description="Enable WebSocket logging")
    log_level: str = Field(default="INFO", description="WebSocket log level")
    enable_metrics: bool = Field(default=True, description="Enable metrics collection")
    metrics_interval: int = Field(
        default=60, description="Metrics collection interval in seconds"
    )

    # Features
    enable_typing_indicators: bool = Field(
        default=True, description="Enable typing indicators"
    )
    enable_online_status: bool = Field(
        default=True, description="Enable online status tracking"
    )
    enable_message_history: bool = Field(
        default=True, description="Enable message history"
    )
    enable_file_sharing: bool = Field(
        default=True, description="Enable file sharing in chat"
    )
    enable_message_encryption: bool = Field(
        default=True, description="Enable message encryption"
    )
    enable_presence_tracking: bool = Field(
        default=True, description="Enable presence tracking"
    )

    # Cleanup intervals
    cleanup_interval: int = Field(
        default=300, description="Cleanup interval in seconds"
    )
    typing_indicator_ttl: int = Field(
        default=10, description="Typing indicator TTL in seconds"
    )
    presence_ttl: int = Field(default=300, description="Presence TTL in seconds")
    message_history_ttl: int = Field(
        default=86400, description="Message history TTL in seconds"
    )

    # Scaling settings
    enable_clustering: bool = Field(
        default=True, description="Enable clustering support"
    )
    server_id: str = Field(
        default="ws-server-1", description="Server ID for clustering"
    )
    heartbeat_interval: int = Field(
        default=30, description="Server heartbeat interval in seconds"
    )

    # Admin settings
    enable_admin_endpoints: bool = Field(
        default=settings.debug, description="Enable admin endpoints"
    )
    admin_token: Optional[str] = Field(
        default=None, description="Admin authentication token"
    )
    enable_monitoring: bool = Field(
        default=True, description="Enable monitoring endpoints"
    )


class WebSocketEvents:
    """WebSocket event definitions and handlers."""

    # Client to server events
    CLIENT_EVENTS = {
        WebSocketEventType.JOIN_CONVERSATION: {
            "description": "Join a conversation room",
            "required_fields": ["conversation_id"],
            "rate_limit": "join",
        },
        WebSocketEventType.LEAVE_CONVERSATION: {
            "description": "Leave a conversation room",
            "required_fields": ["conversation_id"],
            "rate_limit": "join",
        },
        WebSocketEventType.SEND_MESSAGE: {
            "description": "Send a message to a conversation",
            "required_fields": ["conversation_id", "content"],
            "optional_fields": ["type", "metadata"],
            "rate_limit": "message",
        },
        WebSocketEventType.TYPING_START: {
            "description": "Start typing indicator",
            "required_fields": ["conversation_id"],
            "rate_limit": "typing",
        },
        WebSocketEventType.TYPING_STOP: {
            "description": "Stop typing indicator",
            "required_fields": ["conversation_id"],
            "rate_limit": "typing",
        },
        WebSocketEventType.MARK_MESSAGES_READ: {
            "description": "Mark messages as read",
            "required_fields": ["conversation_id", "message_ids"],
            "rate_limit": "message",
        },
        WebSocketEventType.GET_ONLINE_USERS: {
            "description": "Get online status of users",
            "required_fields": ["user_ids"],
            "rate_limit": "message",
        },
    }

    # Server to client events
    SERVER_EVENTS = {
        "connected": "Connection established successfully",
        "auth_error": "Authentication error",
        "rate_limit_error": "Rate limit exceeded",
        "security_error": "Security violation detected",
        "connection_error": "Connection error",
        "server_capacity_error": "Server at capacity",
        "connection_limit_error": "Connection limit exceeded",
        "force_disconnect": "Forced disconnection",
        "server_notification": "Server notification",
        "joined_conversation": "Successfully joined conversation",
        "left_conversation": "Successfully left conversation",
        "user_joined_conversation": "User joined conversation",
        "user_left_conversation": "User left conversation",
        "new_message": "New message received",
        "message_sent": "Message sent confirmation",
        "typing_start": "User started typing",
        "typing_stop": "User stopped typing",
        "messages_read": "Messages marked as read",
        "online_users_status": "Online users status",
        "user_online": "User came online",
        "user_offline": "User went offline",
        "notification": "General notification",
        "property_update": "Property update notification",
        "error": "General error",
    }


class WebSocketRooms:
    """WebSocket room naming conventions."""

    @staticmethod
    def user_room(user_id: str) -> str:
        """Get user's personal room name."""
        return f"user_{user_id}"

    @staticmethod
    def conversation_room(conversation_id: str) -> str:
        """Get conversation room name."""
        return f"conversation_{conversation_id}"

    @staticmethod
    def contacts_room(user_id: str) -> str:
        """Get user's contacts room name."""
        return f"contacts_{user_id}"

    @staticmethod
    def property_updates_room() -> str:
        """Get property updates room name."""
        return "property_updates"

    @staticmethod
    def admin_room() -> str:
        """Get admin room name."""
        return "admin"


class WebSocketMetrics:
    """WebSocket metrics and monitoring configuration."""

    TRACKED_METRICS = {
        "connections_total": "Total number of connections",
        "connections_active": "Currently active connections",
        "messages_sent": "Total messages sent",
        "messages_received": "Total messages received",
        "rate_limit_violations": "Rate limit violations",
        "authentication_failures": "Authentication failures",
        "security_violations": "Security violations",
        "typing_indicators_sent": "Typing indicators sent",
        "conversations_active": "Active conversations",
        "users_online": "Users currently online",
        "redis_operations": "Redis operations performed",
        "cleanup_operations": "Cleanup operations performed",
    }

    ALERT_THRESHOLDS = {
        "high_connection_count": 8000,  # 80% of max connections
        "high_rate_limit_violations": 100,  # per minute
        "high_authentication_failures": 50,  # per minute
        "high_security_violations": 10,  # per minute
        "redis_connection_failures": 5,  # per minute
    }


# Global configuration instance
websocket_config = WebSocketConfig()


def get_websocket_config() -> WebSocketConfig:
    """Get WebSocket configuration instance."""
    return websocket_config


def validate_message_data(
    data: dict, event_type: WebSocketEventType
) -> tuple[bool, str]:
    """Validate message data against event requirements."""
    if event_type not in WebSocketEvents.CLIENT_EVENTS:
        return False, f"Unknown event type: {event_type}"

    event_config = WebSocketEvents.CLIENT_EVENTS[event_type]

    # Check required fields
    for field in event_config.get("required_fields", []):
        if field not in data:
            return False, f"Missing required field: {field}"

        if not data[field]:
            return False, f"Empty required field: {field}"

    # Validate message type if present
    if "type" in data and data["type"] not in [t.value for t in MessageType]:
        return False, f"Invalid message type: {data['type']}"

    # Validate content length
    if (
        "content" in data
        and len(str(data["content"])) > websocket_config.max_message_size
    ):
        return False, "Message content too long"

    return True, "Valid"


def get_rate_limit_for_event(event_type: WebSocketEventType) -> Optional[str]:
    """Get rate limit rule name for event type."""
    if event_type in WebSocketEvents.CLIENT_EVENTS:
        return WebSocketEvents.CLIENT_EVENTS[event_type].get("rate_limit")
    return None
