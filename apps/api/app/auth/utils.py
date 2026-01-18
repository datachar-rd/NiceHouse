"""Authentication utilities."""

import logging
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional, Union

from jose import JWTError, jwt
from passlib.context import CryptContext

from ..config import settings

logger = logging.getLogger(__name__)

# Password hashing context
pwd_context = CryptContext(
    schemes=["bcrypt"],
    deprecated="auto",
    bcrypt__rounds=12,  # Stronger than default
)


def create_access_token(
    data: Dict[str, Any], expires_delta: Optional[timedelta] = None
) -> str:
    """
    Create JWT access token.

    Args:
        data: Token payload data
        expires_delta: Token expiration time

    Returns:
        Encoded JWT token
    """
    to_encode = data.copy()

    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(
            minutes=settings.security.access_token_expire_minutes
        )

    to_encode.update(
        {"exp": expire, "iat": datetime.now(timezone.utc), "type": "access"}
    )

    return jwt.encode(
        to_encode,
        settings.security.secret_key.get_secret_value(),
        algorithm=settings.security.algorithm,
    )


def create_refresh_token(
    data: Dict[str, Any], expires_delta: Optional[timedelta] = None
) -> str:
    """
    Create JWT refresh token.

    Args:
        data: Token payload data
        expires_delta: Token expiration time

    Returns:
        Encoded JWT token
    """
    to_encode = data.copy()

    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(
            days=settings.security.refresh_token_expire_days
        )

    to_encode.update(
        {"exp": expire, "iat": datetime.now(timezone.utc), "type": "refresh"}
    )

    return jwt.encode(
        to_encode,
        settings.security.secret_key.get_secret_value(),
        algorithm=settings.security.algorithm,
    )


def decode_token(token: str) -> Optional[Dict[str, Any]]:
    """
    Decode and verify JWT token.

    Args:
        token: JWT token to decode

    Returns:
        Token payload if valid, None otherwise
    """
    try:
        payload = jwt.decode(
            token,
            settings.security.secret_key.get_secret_value(),
            algorithms=[settings.security.algorithm],
        )

        # Check expiration
        exp = payload.get("exp")
        if exp is None:
            return None

        if datetime.fromtimestamp(exp, tz=timezone.utc) < datetime.now(timezone.utc):
            return None

        return payload

    except JWTError as e:
        logger.warning(f"JWT decode error: {e}")
        return None
    except Exception as e:
        logger.error(f"Unexpected error decoding token: {e}")
        return None


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    Verify password against hash.

    Args:
        plain_password: Plain text password
        hashed_password: Hashed password

    Returns:
        True if password matches, False otherwise
    """
    try:
        return pwd_context.verify(plain_password, hashed_password)
    except Exception as e:
        logger.error(f"Password verification error: {e}")
        return False


def get_password_hash(password: str) -> str:
    """
    Hash password using bcrypt.

    Args:
        password: Plain text password

    Returns:
        Hashed password
    """
    return pwd_context.hash(password)


def generate_password_reset_token(user_id: str) -> str:
    """
    Generate password reset token.

    Args:
        user_id: User identifier

    Returns:
        Password reset token
    """
    return create_access_token(
        data={"sub": user_id, "type": "password_reset"},
        expires_delta=timedelta(hours=1),  # 1 hour expiry
    )


def verify_password_reset_token(token: str) -> Optional[str]:
    """
    Verify password reset token and extract user ID.

    Args:
        token: Password reset token

    Returns:
        User ID if token is valid, None otherwise
    """
    payload = decode_token(token)
    if payload is None:
        return None

    if payload.get("type") != "password_reset":
        return None

    return payload.get("sub")


def generate_email_verification_token(email: str) -> str:
    """
    Generate email verification token.

    Args:
        email: Email address

    Returns:
        Email verification token
    """
    return create_access_token(
        data={"email": email, "type": "email_verification"},
        expires_delta=timedelta(hours=24),  # 24 hour expiry
    )


def verify_email_verification_token(token: str) -> Optional[str]:
    """
    Verify email verification token and extract email.

    Args:
        token: Email verification token

    Returns:
        Email address if token is valid, None otherwise
    """
    payload = decode_token(token)
    if payload is None:
        return None

    if payload.get("type") != "email_verification":
        return None

    return payload.get("email")


def is_token_blacklisted(token: str) -> bool:
    """
    Check if token is blacklisted.

    Args:
        token: JWT token to check

    Returns:
        True if blacklisted, False otherwise
    """
    # TODO: Implement token blacklisting with Redis
    # For now, return False (no blacklisting)
    return False


def blacklist_token(token: str) -> bool:
    """
    Add token to blacklist.

    Args:
        token: JWT token to blacklist

    Returns:
        True if successfully blacklisted, False otherwise
    """
    # TODO: Implement token blacklisting with Redis
    # For now, return True (no-op)
    return True


def extract_token_from_header(authorization: Optional[str]) -> Optional[str]:
    """
    Extract JWT token from Authorization header.

    Args:
        authorization: Authorization header value

    Returns:
        JWT token if found, None otherwise
    """
    if not authorization:
        return None

    # Check for "Bearer " prefix
    if not authorization.startswith("Bearer "):
        return None

    return authorization[7:]  # Remove "Bearer " prefix


def get_token_remaining_time(token: str) -> Optional[timedelta]:
    """
    Get remaining time until token expires.

    Args:
        token: JWT token

    Returns:
        Remaining time if token is valid, None otherwise
    """
    payload = decode_token(token)
    if payload is None:
        return None

    exp = payload.get("exp")
    if exp is None:
        return None

    expiry_time = datetime.fromtimestamp(exp, tz=timezone.utc)
    current_time = datetime.now(timezone.utc)

    if expiry_time <= current_time:
        return None

    return expiry_time - current_time


def is_token_expired(token: str) -> bool:
    """
    Check if token is expired.

    Args:
        token: JWT token

    Returns:
        True if expired, False otherwise
    """
    remaining_time = get_token_remaining_time(token)
    return remaining_time is None


class TokenManager:
    """Advanced token management with rate limiting and security features."""

    def __init__(self):
        self.failed_attempts: Dict[str, int] = {}
        self.attempt_timestamps: Dict[str, datetime] = {}
        self.max_attempts = 5
        self.lockout_duration = timedelta(minutes=15)

    def is_locked_out(self, identifier: str) -> bool:
        """Check if identifier is locked out due to failed attempts."""
        if identifier not in self.failed_attempts:
            return False

        attempts = self.failed_attempts[identifier]
        if attempts < self.max_attempts:
            return False

        last_attempt = self.attempt_timestamps.get(identifier)
        if not last_attempt:
            return False

        return datetime.now(timezone.utc) - last_attempt < self.lockout_duration

    def record_failed_attempt(self, identifier: str) -> None:
        """Record a failed authentication attempt."""
        self.failed_attempts[identifier] = self.failed_attempts.get(identifier, 0) + 1
        self.attempt_timestamps[identifier] = datetime.now(timezone.utc)

    def clear_failed_attempts(self, identifier: str) -> None:
        """Clear failed attempts for identifier."""
        self.failed_attempts.pop(identifier, None)
        self.attempt_timestamps.pop(identifier, None)

    def get_lockout_remaining_time(self, identifier: str) -> Optional[timedelta]:
        """Get remaining lockout time."""
        if not self.is_locked_out(identifier):
            return None

        last_attempt = self.attempt_timestamps.get(identifier)
        if not last_attempt:
            return None

        elapsed = datetime.now(timezone.utc) - last_attempt
        return self.lockout_duration - elapsed


# Global token manager instance
token_manager = TokenManager()
