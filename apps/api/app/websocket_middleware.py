"""
WebSocket middleware for authentication, rate limiting, and security.
Enhanced middleware components for the WebSocket server.
"""

import asyncio
import json
import logging
import time
from collections import defaultdict
from datetime import datetime, timedelta
from typing import Any, Callable, Dict, List, Optional

from app.auth.dependencies import get_current_user
from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


class WebSocketRateLimiter:
    """Advanced rate limiter for WebSocket connections with Redis backend."""

    def __init__(self, redis_client=None):
        self.requests: Dict[str, List[float]] = defaultdict(list)
        self.blocked_until: Dict[str, float] = {}
        self.redis_client = redis_client

        # Rate limiting rules with enhanced configuration
        self.rules = {
            "connection": {
                "limit": 10,
                "window": 60,
                "block_duration": 300,
            },  # 5 min block
            "message": {"limit": 60, "window": 60, "block_duration": 60},  # 1 min block
            "join": {"limit": 30, "window": 60, "block_duration": 120},  # 2 min block
            "typing": {
                "limit": 120,
                "window": 60,
                "block_duration": 30,
            },  # 30 sec block
            "file_upload": {
                "limit": 10,
                "window": 300,
                "block_duration": 600,
            },  # 10 min block
            "admin": {
                "limit": 100,
                "window": 60,
                "block_duration": 300,
            },  # Admin actions
        }

    def is_blocked(self, identifier: str) -> bool:
        """Check if identifier is currently blocked."""
        if identifier in self.blocked_until:
            if time.time() < self.blocked_until[identifier]:
                return True
            else:
                # Block expired, remove it
                del self.blocked_until[identifier]
        return False

    async def check_rate_limit_redis(self, identifier: str, rule_type: str) -> bool:
        """Check rate limit using Redis for distributed rate limiting."""
        if not self.redis_client:
            return self.check_rate_limit(identifier, rule_type)

        if rule_type not in self.rules:
            logger.warning(f"Unknown rate limit rule: {rule_type}")
            return False

        rule = self.rules[rule_type]
        now = time.time()
        key = f"rate_limit:{identifier}:{rule_type}"
        block_key = f"blocked:{identifier}"

        try:
            # Check if blocked
            blocked_until = await self.redis_client.get(block_key)
            if blocked_until and float(blocked_until) > now:
                return False

            # Use Redis sliding window
            pipe = self.redis_client.pipeline()
            pipe.zremrangebyscore(key, 0, now - rule["window"])
            pipe.zcard(key)
            pipe.zadd(key, {str(now): now})
            pipe.expire(key, rule["window"])

            results = await pipe.execute()
            current_count = results[1]

            if current_count >= rule["limit"]:
                # Block the identifier
                await self.redis_client.setex(
                    block_key, rule["block_duration"], str(now + rule["block_duration"])
                )
                logger.warning(
                    f"Rate limit exceeded for {identifier} ({rule_type}), blocked for {rule['block_duration']}s"
                )
                return False

            return True

        except Exception as e:
            logger.error(f"Redis rate limiting error: {e}")
            # Fallback to local rate limiting
            return self.check_rate_limit(identifier, rule_type)

    def check_rate_limit(self, identifier: str, rule_type: str) -> bool:
        """Check if request is within rate limits (local fallback)."""
        if self.is_blocked(identifier):
            return False

        if rule_type not in self.rules:
            logger.warning(f"Unknown rate limit rule: {rule_type}")
            return False

        rule = self.rules[rule_type]
        now = time.time()

        # Clean old requests
        requests = self.requests[f"{identifier}:{rule_type}"]
        requests[:] = [
            req_time for req_time in requests if now - req_time < rule["window"]
        ]

        # Check limit
        if len(requests) >= rule["limit"]:
            # Block the identifier
            self.blocked_until[identifier] = now + rule["block_duration"]
            logger.warning(
                f"Rate limit exceeded for {identifier} ({rule_type}), blocked for {rule['block_duration']}s"
            )
            return False

        # Add current request
        requests.append(now)
        return True

    def get_remaining_requests(self, identifier: str, rule_type: str) -> int:
        """Get remaining requests for identifier and rule type."""
        if self.is_blocked(identifier):
            return 0

        if rule_type not in self.rules:
            return 0

        rule = self.rules[rule_type]
        now = time.time()

        requests = self.requests[f"{identifier}:{rule_type}"]
        recent_requests = [req for req in requests if now - req < rule["window"]]

        return max(0, rule["limit"] - len(recent_requests))

    def cleanup_expired_data(self):
        """Clean up expired rate limiting data."""
        now = time.time()

        # Clean up expired blocks
        expired_blocks = [k for k, v in self.blocked_until.items() if now > v]
        for key in expired_blocks:
            del self.blocked_until[key]

        # Clean up old request records
        for key, requests in list(self.requests.items()):
            # Keep only requests from the last hour
            requests[:] = [req for req in requests if now - req < 3600]
            if not requests:
                del self.requests[key]


class WebSocketSecurityMiddleware:
    """Security middleware for WebSocket connections."""

    def __init__(self):
        self.suspicious_ips: Dict[str, Dict[str, Any]] = {}
        self.failed_auth_attempts: Dict[str, List[float]] = defaultdict(list)
        self.blocked_ips: set = set()

        # Security thresholds
        self.max_failed_auth = 5  # Max failed auth attempts per IP
        self.auth_window = 300  # 5 minutes
        self.suspicious_threshold = 100  # Events per minute
        self.auto_block_duration = 3600  # 1 hour

    def is_ip_blocked(self, ip_address: str) -> bool:
        """Check if IP address is blocked."""
        return ip_address in self.blocked_ips

    def record_failed_auth(self, ip_address: str) -> bool:
        """Record failed authentication attempt."""
        now = time.time()
        attempts = self.failed_auth_attempts[ip_address]

        # Clean old attempts
        attempts[:] = [
            attempt for attempt in attempts if now - attempt < self.auth_window
        ]

        # Add current attempt
        attempts.append(now)

        # Check if should block
        if len(attempts) >= self.max_failed_auth:
            self.blocked_ips.add(ip_address)
            logger.warning(
                f"IP {ip_address} blocked due to {len(attempts)} failed auth attempts"
            )
            return True

        return False

    def record_suspicious_activity(self, ip_address: str, activity_type: str):
        """Record suspicious activity from IP."""
        now = time.time()

        if ip_address not in self.suspicious_ips:
            self.suspicious_ips[ip_address] = {
                "activities": defaultdict(list),
                "first_seen": now,
                "total_events": 0,
            }

        ip_data = self.suspicious_ips[ip_address]
        ip_data["activities"][activity_type].append(now)
        ip_data["total_events"] += 1

        # Check for suspicious patterns
        recent_events = sum(
            len([event for event in events if now - event < 60])
            for events in ip_data["activities"].values()
        )

        if recent_events > self.suspicious_threshold:
            self.blocked_ips.add(ip_address)
            logger.warning(
                f"IP {ip_address} auto-blocked due to suspicious activity: {recent_events} events/min"
            )

    def validate_message_content(
        self, content: str, message_type: str
    ) -> tuple[bool, str]:
        """Validate message content for security issues."""
        if not content:
            return False, "Empty content"

        # Length checks
        if len(content) > 10000:  # 10KB limit
            return False, "Content too long"

        # Basic XSS prevention for text messages
        if message_type == "text":
            suspicious_patterns = [
                "<script",
                "javascript:",
                "onload=",
                "onerror=",
                "eval(",
                "document.cookie",
                "window.location",
            ]

            content_lower = content.lower()
            for pattern in suspicious_patterns:
                if pattern in content_lower:
                    return False, f"Suspicious content detected: {pattern}"

        # Check for excessive special characters (potential injection)
        special_char_ratio = sum(
            1 for c in content if not c.isalnum() and not c.isspace()
        ) / len(content)
        if special_char_ratio > 0.5:
            return False, "Excessive special characters"

        return True, "Valid"

    def cleanup_expired_data(self):
        """Clean up expired security data."""
        now = time.time()

        # Clean up old failed auth attempts
        for ip, attempts in list(self.failed_auth_attempts.items()):
            attempts[:] = [
                attempt for attempt in attempts if now - attempt < self.auth_window
            ]
            if not attempts:
                del self.failed_auth_attempts[ip]

        # Clean up old suspicious activity data
        for ip, data in list(self.suspicious_ips.items()):
            # Remove activities older than 1 hour
            for activity_type, events in data["activities"].items():
                events[:] = [event for event in events if now - event < 3600]

            # Remove IPs with no recent activity
            total_recent = sum(len(events) for events in data["activities"].values())
            if total_recent == 0 and now - data["first_seen"] > 3600:
                del self.suspicious_ips[ip]


class WebSocketAuthMiddleware:
    """Authentication middleware for WebSocket connections."""

    def __init__(self):
        self.token_cache: Dict[str, Dict[str, Any]] = {}
        self.cache_ttl = 300  # 5 minutes

    async def authenticate_token(self, token: str) -> Optional[Dict[str, Any]]:
        """Authenticate token with caching."""
        now = time.time()

        # Check cache first
        if token in self.token_cache:
            cached_data = self.token_cache[token]
            if now - cached_data["cached_at"] < self.cache_ttl:
                return cached_data["user_data"]
            else:
                # Cache expired
                del self.token_cache[token]

        # Authenticate with database
        try:
            # Note: get_current_user expects a dependency injection context,
            # this may need adjustment based on your auth implementation
            user = await get_current_user(token)
            if user:
                user_data = {
                    "id": str(user.id),
                    "email": user.email,
                    "is_verified": getattr(user, "is_verified", False),
                    "roles": getattr(user, "roles", []),
                }

                # Cache the result
                self.token_cache[token] = {"user_data": user_data, "cached_at": now}

                return user_data
        except Exception as e:
            logger.error(f"Token authentication error: {e}")

        return None

    def cleanup_expired_cache(self):
        """Clean up expired token cache entries."""
        now = time.time()
        expired_tokens = [
            token
            for token, data in self.token_cache.items()
            if now - data["cached_at"] > self.cache_ttl
        ]

        for token in expired_tokens:
            del self.token_cache[token]


class WebSocketMiddlewareManager:
    """Manager for all WebSocket middleware components."""

    def __init__(self):
        self.rate_limiter = WebSocketRateLimiter()
        self.security_middleware = WebSocketSecurityMiddleware()
        self.auth_middleware = WebSocketAuthMiddleware()

        # Cleanup task (started when event loop is available)
        self._cleanup_task = None

    def _start_cleanup_task(self):
        """Start background cleanup task."""
        try:

            async def cleanup_loop():
                while True:
                    try:
                        await asyncio.sleep(300)  # Run every 5 minutes
                        self.cleanup_all()
                    except Exception as e:
                        logger.error(f"Cleanup task error: {e}")

            self._cleanup_task = asyncio.create_task(cleanup_loop())
        except RuntimeError:
            # No event loop running, task will be started later
            pass

    def cleanup_all(self):
        """Clean up all middleware components."""
        self.rate_limiter.cleanup_expired_data()
        self.security_middleware.cleanup_expired_data()
        self.auth_middleware.cleanup_expired_cache()
        logger.debug("WebSocket middleware cleanup completed")

    async def stop(self):
        """Stop the middleware manager."""
        if self._cleanup_task:
            self._cleanup_task.cancel()
            try:
                await self._cleanup_task
            except asyncio.CancelledError:
                pass


# Global middleware manager instance
middleware_manager = WebSocketMiddlewareManager()


# Middleware decorator functions
def rate_limit(rule_type: str):
    """Decorator for rate limiting WebSocket events."""

    def decorator(func: Callable) -> Callable:
        async def wrapper(sid: str, *args, **kwargs):
            # Get user ID from session (assuming it's stored)
            from app.websocket_server import user_sessions

            user_id = user_sessions.get(sid)

            if user_id and not middleware_manager.rate_limiter.check_rate_limit(
                user_id, rule_type
            ):
                # Import here to avoid circular imports
                from app.websocket_server import sio

                await sio.emit(
                    "rate_limit_error",
                    {
                        "message": f"Rate limit exceeded for {rule_type}",
                        "rule_type": rule_type,
                        "retry_after": 60,
                    },
                    room=sid,
                )
                return

            return await func(sid, *args, **kwargs)

        return wrapper

    return decorator


def security_check():
    """Decorator for security validation of WebSocket events."""

    def decorator(func: Callable) -> Callable:
        async def wrapper(sid: str, data: dict = None, *args, **kwargs):
            # Get connection metadata
            from app.websocket_server import connection_metadata

            metadata = connection_metadata.get(sid, {})
            ip_address = metadata.get("ip", "unknown")

            # Check if IP is blocked
            if middleware_manager.security_middleware.is_ip_blocked(ip_address):
                from app.websocket_server import sio

                await sio.emit(
                    "security_error",
                    {"message": "Access denied", "reason": "blocked_ip"},
                    room=sid,
                )
                await sio.disconnect(sid)
                return

            # Validate message content if present
            if data and "content" in data:
                message_type = data.get("type", "text")
                is_valid, reason = (
                    middleware_manager.security_middleware.validate_message_content(
                        data["content"], message_type
                    )
                )

                if not is_valid:
                    from app.websocket_server import sio

                    await sio.emit(
                        "security_error",
                        {
                            "message": f"Invalid content: {reason}",
                            "reason": "content_validation_failed",
                        },
                        room=sid,
                    )

                    # Record suspicious activity
                    middleware_manager.security_middleware.record_suspicious_activity(
                        ip_address, "invalid_content"
                    )
                    return

            return await func(sid, data, *args, **kwargs)

        return wrapper

    return decorator


async def authenticate_connection(
    token: str, ip_address: str
) -> Optional[Dict[str, Any]]:
    """Authenticate WebSocket connection."""
    # Check if IP is blocked
    if middleware_manager.security_middleware.is_ip_blocked(ip_address):
        return None

    # Authenticate token
    user_data = await middleware_manager.auth_middleware.authenticate_token(token)

    if not user_data:
        # Record failed authentication
        middleware_manager.security_middleware.record_failed_auth(ip_address)

    return user_data
