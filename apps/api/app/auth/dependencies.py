"""FastAPI authentication dependencies using NextAuth JWT."""

import hashlib
import logging
from typing import Any, Dict, Optional

import jwt
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from ..config import settings
from ..database import get_db
from ..models.user import User, UserRole, UserStatus
from ..schemas.user import UserResponse
from .utils import token_manager

logger = logging.getLogger(__name__)

# Security schemes
security = HTTPBearer()
security_optional = HTTPBearer(auto_error=False)


def verify_nextauth_token(token: str) -> Dict[str, Any]:
    """
    Verify a NextAuth JWT token and return the payload.

    Args:
        token: JWT token string

    Returns:
        Token payload dict

    Raises:
        HTTPException: If token is invalid or expired
    """
    # TODO: Remove debug logging after auth flow is verified in production
    try:
        # Debug logging for production investigation
        if settings.DEBUG:
            token_hash = hashlib.sha256(token.encode()).hexdigest()[:16]
            logger.debug(f"🔍 DEBUG Verifying JWT token (hash): {token_hash}")

        payload = jwt.decode(
            token,
            settings.NEXTAUTH_SECRET,
            algorithms=["HS256"],
        )
        if settings.DEBUG:
            logger.debug(
                f"✅ Token validated successfully. Payload keys: {list(payload.keys())}"
            )
            logger.debug(
                f"✅ User ID: {payload.get('id')}, Email: {payload.get('email')}"
            )
        return payload
    except jwt.ExpiredSignatureError:
        logger.info(f"❌ Token expired")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token expired",
            headers={"WWW-Authenticate": "Bearer"},
        )
    except jwt.InvalidTokenError as e:
        logger.info(f"❌ Invalid token: {str(e)}")
        token_hash = hashlib.sha256(token.encode()).hexdigest()[:16]
        logger.info(f"❌ Token that failed (hash): {token_hash}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token",
            headers={"WWW-Authenticate": "Bearer"},
        )


async def get_token_payload(
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> Dict[str, Any]:
    """
    Get validated token payload from request.

    Args:
        credentials: JWT credentials from NextAuth

    Returns:
        Token payload

    Raises:
        HTTPException: If token is invalid
    """
    if not credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return verify_nextauth_token(credentials.credentials)


async def get_current_user(
    db: AsyncSession = Depends(get_db),
    token_payload: Dict[str, Any] = Depends(get_token_payload),
) -> User:
    """
    Get current authenticated user.

    Verifies the NextAuth JWT and looks up the user in the database.

    Args:
        db: Database session
        token_payload: Validated token payload from NextAuth

    Returns:
        Current user (SQLAlchemy User model)

    Raises:
        HTTPException: If user not found or inactive
    """
    # Extract user identifier from token
    user_id = token_payload.get("id")
    user_email = token_payload.get("email")

    if settings.DEBUG:
        logger.debug(f"🔍 Looking up user with id: {user_id}, email: {user_email}")

    if not user_id and not user_email:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token: missing user identifier",
        )

    # Check for rate limiting using email or id
    user_identifier = user_email or user_id
    if token_manager.is_locked_out(user_identifier):
        remaining_time = token_manager.get_lockout_remaining_time(user_identifier)
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Account temporarily locked. Try again in {remaining_time}",
        )

    # Find user in database
    try:
        from uuid import UUID

        from sqlalchemy import select

        # Try to find by ID first (if it's a valid UUID), then by email
        user = None
        if user_id:
            try:
                uuid_id = UUID(str(user_id))
                stmt = select(User).where(User.id == uuid_id, User.is_deleted == False)
                result = await db.execute(stmt)
                user = result.scalar_one_or_none()
            except (ValueError, TypeError):
                # Invalid UUID, try email
                pass

        if not user and user_email:
            stmt = select(User).where(
                User.email == user_email, User.is_deleted == False
            )
            result = await db.execute(stmt)
            user = result.scalar_one_or_none()

        if not user:
            logger.warning(
                f"❌ User not found in database: id={user_id}, email={user_email}"
            )
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User account not found. Please complete registration.",
            )

        if settings.DEBUG:
            logger.debug(
                f"✅ User found: id={user.id}, email={user.email}, role={user.role}"
            )

        # Clear any failed attempts on successful authentication
        token_manager.clear_failed_attempts(user_identifier)

        return user

    except HTTPException:
        token_manager.record_failed_attempt(user_identifier)
        raise
    except Exception as e:
        logger.error(f"Error retrieving user: {e}")
        token_manager.record_failed_attempt(user_identifier)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Authentication service error",
        )


async def get_current_active_user(
    current_user: User = Depends(get_current_user),
) -> User:
    """
    Get current active user (not suspended or inactive).

    Args:
        current_user: Current authenticated user

    Returns:
        Active user

    Raises:
        HTTPException: If user is inactive or suspended
    """
    if current_user.status == UserStatus.SUSPENDED:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account suspended. Contact support for assistance.",
        )

    if current_user.status == UserStatus.INACTIVE:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account inactive. Please activate your account.",
        )

    if current_user.status == UserStatus.PENDING_VERIFICATION:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account pending verification. Please verify your email.",
        )

    return current_user


async def get_admin_user(current_user: User = Depends(get_current_active_user)) -> User:
    """
    Get current user if they have admin privileges.

    Args:
        current_user: Current active user

    Returns:
        Admin user

    Raises:
        HTTPException: If user is not admin
    """
    if not current_user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Admin privileges required"
        )

    return current_user


async def get_agent_user(current_user: User = Depends(get_current_active_user)) -> User:
    """
    Get current user if they are a real estate agent or admin.

    Args:
        current_user: Current active user

    Returns:
        Agent user

    Raises:
        HTTPException: If user is not agent or admin
    """
    if not (current_user.is_agent or current_user.is_admin):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Real estate agent privileges required",
        )

    return current_user


async def get_property_manager_user(
    current_user: User = Depends(get_current_active_user),
) -> User:
    """
    Get current user if they can manage properties.

    Args:
        current_user: Current active user

    Returns:
        User with property management privileges

    Raises:
        HTTPException: If user cannot manage properties
    """
    if not current_user.can_manage_properties():
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Property management privileges required",
        )

    return current_user


class OptionalAuth:
    """Optional authentication dependency for public endpoints with user data."""

    async def __call__(
        self,
        db: AsyncSession = Depends(get_db),
        credentials: Optional[HTTPAuthorizationCredentials] = Depends(
            security_optional
        ),
    ) -> Optional[User]:
        """
        Get current user if authenticated, None otherwise.

        Args:
            db: Database session
            credentials: Optional JWT credentials

        Returns:
            Current user if authenticated, None otherwise
        """
        if not credentials:
            return None

        try:
            # Verify token
            payload = verify_nextauth_token(credentials.credentials)

            # Get user identifier
            user_id = payload.get("id")
            user_email = payload.get("email")

            if not user_id and not user_email:
                return None

            # Find user
            from uuid import UUID

            from sqlalchemy import select

            user = None
            if user_id:
                try:
                    uuid_id = UUID(str(user_id))
                    stmt = select(User).where(
                        User.id == uuid_id,
                        User.is_deleted == False,
                        User.status == UserStatus.ACTIVE,
                    )
                    result = await db.execute(stmt)
                    user = result.scalar_one_or_none()
                except (ValueError, TypeError):
                    pass

            if not user and user_email:
                stmt = select(User).where(
                    User.email == user_email,
                    User.is_deleted == False,
                    User.status == UserStatus.ACTIVE,
                )
                result = await db.execute(stmt)
                user = result.scalar_one_or_none()

            return user

        except Exception as e:
            logger.debug(f"Optional auth failed: {e}")
            return None


# Dependency instances
optional_auth = OptionalAuth()


async def get_current_user_optional(
    db: AsyncSession = Depends(get_db),
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security_optional),
) -> Optional[User]:
    """
    Get current user if authenticated, None otherwise.

    This is a convenience function that wraps the OptionalAuth class.

    Args:
        db: Database session
        credentials: Optional JWT credentials

    Returns:
        Current user if authenticated, None otherwise
    """
    return await optional_auth(db=db, credentials=credentials)


async def get_user_from_token(
    token_payload: Dict[str, Any], db: AsyncSession
) -> Optional[User]:
    """
    Helper function to get user from token payload.

    Args:
        token_payload: JWT token payload
        db: Database session

    Returns:
        User if found, None otherwise
    """
    try:
        user_id = token_payload.get("id")
        user_email = token_payload.get("email")

        if not user_id and not user_email:
            return None

        from uuid import UUID

        from sqlalchemy import select

        user = None
        if user_id:
            try:
                uuid_id = UUID(str(user_id))
                stmt = select(User).where(User.id == uuid_id, User.is_deleted == False)
                result = await db.execute(stmt)
                user = result.scalar_one_or_none()
            except (ValueError, TypeError):
                pass

        if not user and user_email:
            stmt = select(User).where(
                User.email == user_email, User.is_deleted == False
            )
            result = await db.execute(stmt)
            user = result.scalar_one_or_none()

        return user

    except Exception as e:
        logger.error(f"Error getting user from token: {e}")
        return None


def require_roles(*roles: UserRole):
    """
    Create dependency that requires specific user roles.

    Args:
        *roles: Required user roles

    Returns:
        FastAPI dependency function
    """

    async def check_roles(
        current_user: User = Depends(get_current_active_user),
    ) -> User:
        if current_user.role not in roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Required roles: {', '.join(role.value for role in roles)}",
            )
        return current_user

    return check_roles


def require_permissions(*permissions: str):
    """
    Create dependency that requires specific permissions.

    Args:
        *permissions: Required permissions

    Returns:
        FastAPI dependency function
    """

    async def check_permissions(
        current_user: User = Depends(get_current_active_user),
    ) -> User:
        # TODO: Implement permission system
        # For now, just check if user is admin
        if not current_user.is_admin:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Required permissions: {', '.join(permissions)}",
            )
        return current_user

    return check_permissions


# =============================================================================
# DEVELOPMENT ONLY - Mock authentication for testing
# =============================================================================

# DEV_MODE: Use settings from Pydantic config which loads from .env file
DEV_MODE = settings.DEBUG


async def get_dev_user_or_authenticated(
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> User:
    """
    Development-only dependency that returns a mock user when not authenticated.

    In production (DEBUG=false), this will require real authentication.
    In development (DEBUG=true), if no token is provided, returns any existing user.

    WARNING: Only use for development/testing purposes!
    """
    from sqlalchemy import select, text

    logger.info(f"get_dev_user_or_authenticated: DEV_MODE={DEV_MODE}")

    # DEV MODE: Skip all auth checks and return an existing user
    if DEV_MODE:
        logger.warning("DEV MODE: Bypassing authentication entirely")

        # Find any existing user using raw SQL to avoid ORM schema mismatch issues
        try:
            # Simple query without is_deleted (column may not exist)
            result = await db.execute(text("SELECT id FROM users LIMIT 1"))
            row = result.fetchone()

            if row:
                user_id = row[0]
                logger.info(f"DEV MODE: Found user ID {user_id}")

                # Return a mock user object that satisfies the interface
                class DevUser:
                    def __init__(self, user_id):
                        self.id = user_id
                        self.email = "dev@nicehouse.do"
                        self.first_name = "Dev"
                        self.last_name = "User"
                        self.role = UserRole.AGENT
                        self.status = UserStatus.ACTIVE
                        self.is_deleted = False

                    def can_manage_properties(self):
                        return True

                    @property
                    def is_admin(self):
                        return False

                    @property
                    def is_agent(self):
                        return True

                return DevUser(user_id)

        except Exception as e:
            logger.error(f"DEV MODE: Error finding user: {e}")

        # No users exist - auto-create a dev user
        logger.warning("DEV MODE: No users found - creating dev user automatically")

        try:
            # Create a minimal dev user with all required fields
            import uuid

            dev_sub = f"dev-{uuid.uuid4()}"

            create_result = await db.execute(
                text(
                    """
                    INSERT INTO users (
                        cognito_sub, email, email_verified, first_name, last_name,
                        status, role, is_verified, created_at
                    ) VALUES (
                        :cognito_sub, 'dev@nicehouse.local', true, 'Dev', 'User',
                        'active', 'agente', true, NOW()
                    )
                    ON CONFLICT (email) DO UPDATE SET email = EXCLUDED.email
                    RETURNING id
                """
                ),
                {"cognito_sub": dev_sub},
            )
            await db.commit()

            new_user_row = create_result.fetchone()
            if new_user_row:
                user_id = new_user_row[0]
                logger.info(f"DEV MODE: Created dev user with ID {user_id}")

                # Return DevUser object with the new user's ID
                class DevUser:
                    def __init__(self, user_id):
                        self.id = user_id
                        self.email = "dev@nicehouse.local"
                        self.first_name = "Dev"
                        self.last_name = "User"
                        self.role = UserRole.AGENT
                        self.status = UserStatus.ACTIVE
                        self.is_deleted = False

                    def can_manage_properties(self):
                        return True

                    @property
                    def is_admin(self):
                        return False

                    @property
                    def is_agent(self):
                        return True

                return DevUser(user_id)

        except Exception as create_error:
            logger.error(f"DEV MODE: Failed to create dev user: {create_error}")
            await db.rollback()

        # Ultimate fallback - raise helpful error
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="DEV MODE: Could not find or create dev user. Check database connection.",
        )

    # PRODUCTION MODE: Require real authentication
    logger.info("Production mode - checking for credentials...")

    # Try to get credentials from Authorization header
    auth_header = request.headers.get("Authorization")
    if not auth_header or not auth_header.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token = auth_header.replace("Bearer ", "")

    try:
        payload = verify_nextauth_token(token)

        user_id = payload.get("id")
        user_email = payload.get("email")

        if not user_id and not user_email:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token payload",
                headers={"WWW-Authenticate": "Bearer"},
            )

        from uuid import UUID

        user = None
        if user_id:
            try:
                uuid_id = UUID(str(user_id))
                stmt = select(User).where(
                    User.id == uuid_id,
                    User.is_deleted == False,
                )
                result = await db.execute(stmt)
                user = result.scalar_one_or_none()
            except (ValueError, TypeError):
                pass

        if not user and user_email:
            stmt = select(User).where(
                User.email == user_email,
                User.is_deleted == False,
            )
            result = await db.execute(stmt)
            user = result.scalar_one_or_none()

        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User not found",
                headers={"WWW-Authenticate": "Bearer"},
            )

        logger.info(f"Authenticated user: {user.id}")
        return user

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Authentication error: {e}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication failed",
            headers={"WWW-Authenticate": "Bearer"},
        )


# Legacy compatibility function
def extract_user_info(token_payload: Dict[str, Any]) -> Dict[str, Any]:
    """
    Extract user info from token payload.

    This is a compatibility function for code that still uses the old interface.
    Maps NextAuth JWT fields to the expected format.

    Args:
        token_payload: JWT token payload

    Returns:
        User info dict with 'sub' key for compatibility
    """
    return {
        "sub": token_payload.get("id"),  # Map id to sub for compatibility
        "email": token_payload.get("email"),
        "name": token_payload.get("name"),
        "picture": token_payload.get("picture"),
    }
