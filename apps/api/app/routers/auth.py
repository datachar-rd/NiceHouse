"""Authentication endpoints."""

import logging
from typing import Any, Dict

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from ..auth.dependencies import extract_user_info, get_current_user, get_token_payload
from ..database import get_db
from ..models.user import User
from ..schemas.common import SuccessResponse
from ..schemas.user import UserCreate, UserResponse
from ..services.user_service import user_service
from ..utils.exceptions import UserAlreadyExistsError, UserNotFoundError

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.get("/me", response_model=UserResponse, summary="Get current user")
async def get_current_user_info(current_user: User = Depends(get_current_user)):
    """
    Get current authenticated user information.

    Returns detailed user profile including:
    - Basic user information
    - Account status and role
    - Profile data (if available)
    - Verification status
    """
    return current_user


@router.post("/register", response_model=UserResponse, summary="Register new user")
async def register_user(
    db: AsyncSession = Depends(get_db),
    token_payload: Dict[str, Any] = Depends(get_token_payload),
):
    """
    Register a new user after successful Cognito authentication.

    This endpoint is called when a user successfully authenticates with Cognito
    but doesn't exist in our database yet. It creates a new user record with
    information from the Cognito token.

    Flow:
    1. User authenticates with Cognito (handled by frontend)
    2. Frontend calls this endpoint with Cognito token
    3. We extract user info from token and create database record
    4. Return user information
    """
    try:
        # Extract user information from Cognito token
        user_info = extract_user_info(token_payload)

        # Check if user already exists
        existing_user = await user_service.get_user_by_cognito_sub(db, user_info["sub"])

        if existing_user:
            logger.info(f"User {user_info['sub']} already registered")
            return existing_user

        # Create new user with fallbacks for missing attributes
        # ID tokens from social logins may not have all attributes
        email = user_info.get("email")
        if not email:
            # Fallback for social logins that don't provide email
            email = f"{user_info['sub']}@user.nicehouse.do"
            logger.warning(f"No email in token, using fallback: {email}")

        user_data = UserCreate(
            cognito_sub=user_info["sub"],
            email=email,
            first_name=user_info.get("given_name") or "Usuario",
            last_name=user_info.get("family_name") or "Nuevo",
            role="user",
        )

        # Log if fallback values were used
        if user_info.get("given_name") is None or user_info.get("family_name") is None:
            logger.info(f"User {user_info['sub']} registered with fallback name values")

        # Create user
        new_user = await user_service.create_user(db, user_data, user_info)

        logger.info(f"Successfully registered new user: {new_user.email}")
        return new_user

    except UserAlreadyExistsError:
        # User already exists, return existing user
        existing_user = await user_service.get_user_by_cognito_sub(db, user_info["sub"])
        return existing_user

    except HTTPException:
        raise

    except Exception as e:
        logger.error(f"Registration failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Registration failed. Please try again.",
        )


@router.post("/logout", response_model=SuccessResponse, summary="Logout user")
async def logout_user(token_payload: Dict[str, Any] = Depends(get_token_payload)):
    """
    Logout current user.

    Note: This endpoint primarily serves as a confirmation of logout.
    Actual token invalidation should be handled by Cognito on the frontend.
    In a future version, we could implement token blacklisting here.
    """
    try:
        user_info = extract_user_info(token_payload)
        logger.info(f"User logged out: {user_info.get('username')}")

        # TODO: Implement token blacklisting if needed
        # await token_manager.blacklist_token(token)

        return SuccessResponse(message="Successfully logged out")

    except Exception as e:
        logger.error(f"Logout failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Logout failed"
        )


@router.post("/refresh", summary="Refresh access token")
async def refresh_token():
    """
    Refresh access token.

    Note: Token refresh is handled by AWS Cognito. This endpoint is provided
    for API consistency but the actual refresh logic should be implemented
    on the frontend using Cognito's refresh token flow.
    """
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Token refresh is handled by AWS Cognito. Please use Cognito's refresh token flow.",
    )


@router.get("/token/verify", summary="Verify token validity")
async def verify_token(token_payload: Dict[str, Any] = Depends(get_token_payload)):
    """
    Verify if the provided token is valid.

    Returns token information if valid, otherwise raises 401.
    Useful for frontend applications to check token validity.
    """
    try:
        user_info = extract_user_info(token_payload)

        return {
            "valid": True,
            "user_id": user_info.get("sub"),
            "username": user_info.get("username"),
            "email": user_info.get("email"),
            "token_use": user_info.get("token_use"),
            "expires_at": token_payload.get("exp"),
        }

    except Exception as e:
        logger.error(f"Token verification failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token"
        )


@router.get("/profile/completion", summary="Get profile completion status")
async def get_profile_completion(current_user: User = Depends(get_current_user)):
    """
    Get user profile completion status.

    Returns information about which profile fields are complete
    and what still needs to be filled out.
    """
    try:
        completion_data = {
            "user_id": current_user.id,
            "basic_info_complete": bool(
                current_user.first_name
                and current_user.last_name
                and current_user.email
            ),
            "profile_exists": current_user.profile is not None,
            "email_verified": current_user.email_verified,
            "profile_completion": {},
        }

        if current_user.profile:
            profile = current_user.profile
            completion_data["profile_completion"] = {
                "identification": bool(profile.cedula or profile.passport),
                "phone_verified": profile.phone_verified,
                "cedula_verified": profile.cedula_verified,
                "address_complete": bool(
                    profile.address_street
                    and profile.address_city
                    and profile.address_province
                ),
                "contact_info": bool(profile.phone_primary),
                "verification_complete": profile.is_verified,
            }

        # Calculate overall completion percentage
        total_fields = 7  # Basic fields to check
        completed_fields = sum(
            [
                completion_data["basic_info_complete"],
                completion_data["email_verified"],
                completion_data["profile_completion"].get("identification", False),
                completion_data["profile_completion"].get("phone_verified", False),
                completion_data["profile_completion"].get("cedula_verified", False),
                completion_data["profile_completion"].get("address_complete", False),
                completion_data["profile_completion"].get("contact_info", False),
            ]
        )

        completion_data["completion_percentage"] = int(
            (completed_fields / total_fields) * 100
        )
        completion_data["is_complete"] = completion_data["completion_percentage"] >= 80

        return completion_data

    except Exception as e:
        logger.error(f"Error getting profile completion: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get profile completion status",
        )


# ============================================================================
# Google OAuth Authentication (NextAuth.js integration)
# ============================================================================

import uuid
from datetime import timedelta, timezone

import jwt
from pydantic import BaseModel as PydanticBaseModel


class GoogleAuthRequest(PydanticBaseModel):
    """Request model for Google OAuth authentication from mobile app."""

    id_token: str


class AuthResponse(PydanticBaseModel):
    """Response model for authentication."""

    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int  # seconds
    user: Dict[str, Any]


def create_jwt_token(user: User, picture_url: str | None = None) -> str:
    """Create JWT token for user signed with NEXTAUTH_SECRET.

    Args:
        user: The user to create a token for.
        picture_url: Optional profile picture URL. Passed directly to avoid
                     lazy loading user.profile in async context.
    """
    from datetime import datetime

    from ..config import settings

    payload = {
        "id": str(user.id),
        "email": user.email,
        "name": user.full_name,
        "picture": picture_url,
        "exp": datetime.now(timezone.utc) + timedelta(days=7),
    }
    return jwt.encode(payload, settings.NEXTAUTH_SECRET, algorithm="HS256")


@router.post(
    "/google", response_model=AuthResponse, summary="Google OAuth authentication"
)
async def google_auth(data: GoogleAuthRequest, db: AsyncSession = Depends(get_db)):
    """
    Authenticate with Google OAuth from mobile app.

    This endpoint receives a Google ID token from the mobile app,
    verifies it with Google's servers, and creates/returns a user
    with our own JWT tokens (access + refresh).

    Flow:
    1. Mobile app performs Google Sign-In and gets ID token
    2. Mobile app sends ID token to this endpoint
    3. We verify the token with Google OAuth2 servers
    4. We find or create user in our database
    5. Return user data + our JWT tokens for API authentication
    """
    from google.auth.transport import requests as google_requests
    from google.oauth2 import id_token as google_id_token
    from sqlalchemy import select

    from ..auth.utils import create_access_token, create_refresh_token
    from ..config import settings
    from ..models.user import UserRole, UserStatus

    try:
        # Verify the Google ID token
        try:
            # Verify token with Google's OAuth2 servers
            idinfo = google_id_token.verify_oauth2_token(
                data.id_token, google_requests.Request()
            )

            # Verify the token is for our application
            # Check the audience (aud) matches our Web Client ID
            if idinfo.get("aud") != settings.security.google_web_client_id:
                raise ValueError("Invalid token audience")

            # Extract user information from verified token
            google_id = idinfo.get("sub")
            email = idinfo.get("email")
            name = idinfo.get("name", "")
            email_verified = idinfo.get("email_verified", False)

            if not google_id or not email:
                raise ValueError("Missing required user information in token")

        except ValueError as e:
            logger.error(f"Google token verification failed: {e}")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid Google token",
            )

        # Find existing user by google_id or email
        result = await db.execute(
            select(User).filter((User.google_id == google_id) | (User.email == email))
        )
        user = result.scalar_one_or_none()

        if not user:
            # Create new user with Google OAuth
            # Split name into first_name and last_name
            name_parts = name.split() if name else []
            first_name = name_parts[0] if len(name_parts) > 0 else "Usuario"
            last_name = " ".join(name_parts[1:]) if len(name_parts) > 1 else "Google"

            user = User(
                cognito_sub=f"google_{google_id}",  # Compatibility field
                google_id=google_id,
                email=email,
                first_name=first_name,
                last_name=last_name,
                role=UserRole.USER,
                status=UserStatus.ACTIVE,
                email_verified=email_verified,
                is_verified=email_verified,
            )
            db.add(user)
            await db.commit()
            await db.refresh(user)
            logger.info(f"Created new user via Google OAuth: {user.email}")
        else:
            # Update google_id if not set and this is a Google login
            if not user.google_id:
                user.google_id = google_id
                await db.commit()
                logger.info(f"Updated google_id for existing user: {user.email}")

        # Create JWT tokens for our API
        token_data = {
            "sub": str(user.id),
            "email": user.email,
            "role": user.role.value,
        }

        access_token = create_access_token(token_data)
        refresh_token = create_refresh_token(token_data)

        # Get expiration time from settings (convert minutes to seconds)
        expires_in = settings.security.access_token_expire_minutes * 60

        return AuthResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            token_type="bearer",
            expires_in=expires_in,
            user={
                "id": str(user.id),
                "email": user.email,
                "first_name": user.first_name,
                "last_name": user.last_name,
                "role": user.role.value,
                "status": user.status.value,
            },
        )

    except HTTPException:
        raise

    except Exception as e:
        logger.error(f"Google authentication failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Authentication failed. Please try again.",
        )
