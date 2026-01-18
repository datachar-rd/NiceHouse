"""User management endpoints."""

import logging
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from ..auth.dependencies import (
    get_admin_user,
    get_current_active_user,
    get_current_user,
)
from ..database import get_db
from ..models.user import User, UserRole
from ..schemas.common import PaginatedResponse, SuccessResponse
from ..schemas.user import (
    UserProfileCreate,
    UserProfileResponse,
    UserProfileUpdate,
    UserResponse,
    UserUpdate,
)
from ..services.user_service import user_service
from ..utils.exceptions import AuthorizationError, UserNotFoundError, ValidationError

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/users", tags=["Users"])


@router.get("/me", response_model=UserResponse, summary="Get current user profile")
async def get_my_profile(current_user: User = Depends(get_current_active_user)):
    """
    Get current user's complete profile information.

    Returns:
    - User basic information
    - Account status and role
    - Profile data (if available)
    - Verification status
    """
    return current_user


@router.get("/me/can-publish", summary="Check if user can publish properties")
async def can_publish(current_user: User = Depends(get_current_active_user)):
    """
    Check if the current user has completed their profile enough to publish properties.

    Returns:
    - can_publish: boolean indicating if user can publish
    - missing_fields: list of fields that need to be completed
    """
    missing_fields = []

    if not current_user.first_name:
        missing_fields.append("first_name")
    if not current_user.last_name:
        missing_fields.append("last_name")

    has_phone = False
    if current_user.profile:
        if current_user.profile.phone_primary or current_user.profile.phone_whatsapp:
            has_phone = True

    if not has_phone:
        missing_fields.append("phone")

    return {
        "can_publish": len(missing_fields) == 0,
        "missing_fields": missing_fields,
    }


@router.put("/me", response_model=UserResponse, summary="Update current user")
async def update_my_profile(
    user_update: UserUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """
    Update current user's basic information.

    Allows updating:
    - First name
    - Last name

    Note: Email cannot be changed as it's managed by Cognito.
    """
    try:
        updated_user = await user_service.update_user(db, current_user.id, user_update)

        logger.info(f"User {current_user.id} updated their profile")
        return updated_user

    except ValidationError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        logger.error(f"Failed to update user profile: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update profile",
        )


@router.post(
    "/me/profile",
    response_model=UserProfileResponse,
    summary="Create/update user profile",
)
async def create_or_update_profile(
    profile_data: UserProfileCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """
    Create or update user profile with Dominican-specific information.

    Includes:
    - Dominican identification (cédula or passport)
    - Contact information (Dominican phone numbers)
    - Address information (Dominican provinces/cities)
    - Professional information
    - Preferences and settings
    """
    try:
        profile = await user_service.create_or_update_profile(
            db, current_user.id, profile_data
        )

        logger.info(f"User {current_user.id} updated their profile")
        return profile

    except ValidationError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        logger.error(f"Failed to create/update profile: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update profile",
        )


@router.put(
    "/me/profile", response_model=UserProfileResponse, summary="Update user profile"
)
async def update_profile(
    profile_data: UserProfileUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """
    Update specific fields in user profile.

    All fields are optional - only provided fields will be updated.
    """
    try:
        # Convert to create schema for the service
        create_data = UserProfileCreate(
            **profile_data.model_dump(exclude_unset=True, exclude_none=True)
        )

        profile = await user_service.create_or_update_profile(
            db, current_user.id, create_data
        )

        logger.info(f"User {current_user.id} updated profile fields")
        return profile

    except ValidationError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        logger.error(f"Failed to update profile: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update profile",
        )


@router.delete(
    "/me", response_model=SuccessResponse, summary="Delete current user account"
)
async def delete_my_account(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """
    Delete current user account (soft delete).

    This will:
    - Mark the user account as deleted
    - Preserve data for legal/audit purposes
    - Remove access to the account

    Note: This is a soft delete. Data is not permanently removed.
    """
    try:
        await user_service.delete_user(db, current_user.id)

        logger.info(f"User {current_user.id} deleted their account")
        return SuccessResponse(message="Account successfully deleted")

    except Exception as e:
        logger.error(f"Failed to delete user account: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete account",
        )


# Admin endpoints
@router.get("/{user_id}", response_model=UserResponse, summary="Get user by ID")
async def get_user_by_id(
    user_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_admin_user),
):
    """
    Get user by ID. Admin only.
    """
    try:
        user = await user_service.get_user_by_id(db, user_id)
        if not user:
            raise UserNotFoundError(f"User {user_id} not found")

        return user

    except UserNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="User not found"
        )
    except Exception as e:
        logger.error(f"Failed to get user {user_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get user",
        )


@router.put("/{user_id}", response_model=UserResponse, summary="Update user by ID")
async def update_user_by_id(
    user_id: UUID,
    user_update: UserUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_admin_user),
):
    """
    Update user by ID. Admin only.
    """
    try:
        updated_user = await user_service.update_user(db, user_id, user_update)

        logger.info(f"Admin {current_user.id} updated user {user_id}")
        return updated_user

    except UserNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="User not found"
        )
    except ValidationError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        logger.error(f"Failed to update user {user_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update user",
        )


@router.delete(
    "/{user_id}", response_model=SuccessResponse, summary="Delete user by ID"
)
async def delete_user_by_id(
    user_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_admin_user),
):
    """
    Delete user by ID. Admin only.
    """
    try:
        await user_service.delete_user(db, user_id)

        logger.info(f"Admin {current_user.id} deleted user {user_id}")
        return SuccessResponse(message="User successfully deleted")

    except UserNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="User not found"
        )
    except Exception as e:
        logger.error(f"Failed to delete user {user_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete user",
        )


@router.post(
    "/{user_id}/activate", response_model=UserResponse, summary="Activate user"
)
async def activate_user(
    user_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_admin_user),
):
    """
    Activate user account. Admin only.
    """
    try:
        activated_user = await user_service.activate_user(db, user_id)

        logger.info(f"Admin {current_user.id} activated user {user_id}")
        return activated_user

    except UserNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="User not found"
        )
    except Exception as e:
        logger.error(f"Failed to activate user {user_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to activate user",
        )


@router.post("/{user_id}/suspend", response_model=UserResponse, summary="Suspend user")
async def suspend_user(
    user_id: UUID,
    reason: Optional[str] = Query(None, description="Suspension reason"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_admin_user),
):
    """
    Suspend user account. Admin only.
    """
    try:
        suspended_user = await user_service.suspend_user(db, user_id, reason)

        logger.info(f"Admin {current_user.id} suspended user {user_id}: {reason}")
        return suspended_user

    except UserNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="User not found"
        )
    except Exception as e:
        logger.error(f"Failed to suspend user {user_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to suspend user",
        )


@router.get("/", response_model=PaginatedResponse[UserResponse], summary="List users")
async def list_users(
    page: int = Query(1, ge=1, description="Page number"),
    size: int = Query(20, ge=1, le=100, description="Page size"),
    role: Optional[UserRole] = Query(None, description="Filter by role"),
    search: Optional[str] = Query(None, description="Search users"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_admin_user),
):
    """
    List users with pagination and filters. Admin only.
    """
    try:
        offset = (page - 1) * size

        if search:
            users = await user_service.search_users(
                db, search, limit=size, offset=offset
            )
            # For search, we don't have an exact total count
            total_count = len(users)
        elif role:
            users, total_count = await user_service.get_users_by_role(
                db, role, limit=size, offset=offset
            )
        else:
            # Get all users (this would need to be implemented)
            users = []
            total_count = 0

        return PaginatedResponse.create(
            data=users, total=total_count, page=page, size=size
        )

    except Exception as e:
        logger.error(f"Failed to list users: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to list users",
        )


@router.get("/stats/overview", summary="Get user statistics")
async def get_user_stats(
    db: AsyncSession = Depends(get_db), current_user: User = Depends(get_admin_user)
):
    """
    Get user statistics overview. Admin only.

    Returns:
    - Total user count
    - Active user count
    - Users by role breakdown
    - Recent activity metrics
    """
    try:
        stats = await user_service.get_user_stats(db)
        return stats

    except Exception as e:
        logger.error(f"Failed to get user stats: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get user statistics",
        )
