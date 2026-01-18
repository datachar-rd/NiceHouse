"""User service for business logic operations."""

import logging
from typing import Any, Dict, List, Optional, Tuple
from uuid import UUID

from sqlalchemy import and_, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from ..models.user import User, UserProfile, UserRole, UserStatus
from ..schemas.user import UserCreate, UserProfileCreate, UserProfileUpdate, UserUpdate
from ..utils.exceptions import (
    ServiceError,
    UserAlreadyExistsError,
    UserNotFoundError,
    ValidationError,
)

logger = logging.getLogger(__name__)


class UserService:
    """Service for user-related operations."""

    async def create_user(
        self,
        db: AsyncSession,
        user_data: UserCreate,
        user_info: Optional[Dict[str, Any]] = None,
    ) -> User:
        """
        Create a new user.

        Args:
            db: Database session
            user_data: User creation data
            user_info: Additional user info from Cognito

        Returns:
            Created user

        Raises:
            UserAlreadyExistsError: If user already exists
            ValidationError: If data is invalid
        """
        try:
            # Check if user already exists
            existing_user = await self.get_user_by_cognito_sub(
                db, user_data.cognito_sub
            )
            if existing_user:
                raise UserAlreadyExistsError(
                    f"User with Cognito sub {user_data.cognito_sub} already exists"
                )

            # Check email uniqueness
            existing_email = await self.get_user_by_email(db, user_data.email)
            if existing_email:
                raise UserAlreadyExistsError(
                    f"User with email {user_data.email} already exists"
                )

            # Create user
            user = User(
                cognito_sub=user_data.cognito_sub,
                email=user_data.email.lower(),
                first_name=user_data.first_name.strip(),
                last_name=user_data.last_name.strip(),
                role=UserRole(user_data.role) if user_data.role else UserRole.USER,
                status=UserStatus.PENDING_VERIFICATION,
                email_verified=(
                    user_info.get("email_verified", False) if user_info else False
                ),
            )

            db.add(user)
            await db.commit()
            await db.refresh(user)

            logger.info(f"Created user {user.id} with email {user.email}")
            return user

        except (UserAlreadyExistsError, ValidationError):
            raise
        except Exception as e:
            logger.error(f"Error creating user: {e}")
            await db.rollback()
            raise ServiceError(f"Failed to create user: {str(e)}")

    async def get_user_by_id(
        self, db: AsyncSession, user_id: UUID, include_profile: bool = True
    ) -> Optional[User]:
        """
        Get user by ID.

        Args:
            db: Database session
            user_id: User ID
            include_profile: Whether to include user profile

        Returns:
            User if found, None otherwise
        """
        try:
            query = select(User).where(User.id == user_id, User.is_deleted == False)

            if include_profile:
                query = query.options(selectinload(User.profile))

            result = await db.execute(query)
            return result.scalar_one_or_none()

        except Exception as e:
            logger.error(f"Error getting user by ID {user_id}: {e}")
            raise ServiceError(f"Failed to get user: {str(e)}")

    async def get_user_by_email(
        self, db: AsyncSession, email: str, include_profile: bool = True
    ) -> Optional[User]:
        """
        Get user by email.

        Args:
            db: Database session
            email: User email
            include_profile: Whether to include user profile

        Returns:
            User if found, None otherwise
        """
        try:
            query = select(User).where(
                User.email == email.lower(), User.is_deleted == False
            )

            if include_profile:
                query = query.options(selectinload(User.profile))

            result = await db.execute(query)
            return result.scalar_one_or_none()

        except Exception as e:
            logger.error(f"Error getting user by email {email}: {e}")
            raise ServiceError(f"Failed to get user: {str(e)}")

    async def get_user_by_cognito_sub(
        self, db: AsyncSession, cognito_sub: str, include_profile: bool = True
    ) -> Optional[User]:
        """
        Get user by Cognito sub.

        Args:
            db: Database session
            cognito_sub: Cognito user sub
            include_profile: Whether to include user profile

        Returns:
            User if found, None otherwise
        """
        try:
            query = select(User).where(
                User.cognito_sub == cognito_sub, User.is_deleted == False
            )

            if include_profile:
                query = query.options(selectinload(User.profile))

            result = await db.execute(query)
            return result.scalar_one_or_none()

        except Exception as e:
            logger.error(f"Error getting user by Cognito sub {cognito_sub}: {e}")
            raise ServiceError(f"Failed to get user: {str(e)}")

    async def update_user(
        self, db: AsyncSession, user_id: UUID, user_data: UserUpdate
    ) -> User:
        """
        Update user.

        Args:
            db: Database session
            user_id: User ID
            user_data: Update data

        Returns:
            Updated user

        Raises:
            UserNotFoundError: If user not found
        """
        try:
            user = await self.get_user_by_id(db, user_id)
            if not user:
                raise UserNotFoundError(f"User {user_id} not found")

            # Update fields
            update_data = user_data.model_dump(exclude_unset=True)
            for field, value in update_data.items():
                if hasattr(user, field):
                    setattr(user, field, value)

            await db.commit()
            await db.refresh(user)

            logger.info(f"Updated user {user_id}")
            return user

        except UserNotFoundError:
            raise
        except Exception as e:
            logger.error(f"Error updating user {user_id}: {e}")
            await db.rollback()
            raise ServiceError(f"Failed to update user: {str(e)}")

    async def delete_user(self, db: AsyncSession, user_id: UUID) -> bool:
        """
        Soft delete user.

        Args:
            db: Database session
            user_id: User ID

        Returns:
            True if deleted successfully

        Raises:
            UserNotFoundError: If user not found
        """
        try:
            user = await self.get_user_by_id(db, user_id)
            if not user:
                raise UserNotFoundError(f"User {user_id} not found")

            user.soft_delete()
            await db.commit()

            logger.info(f"Deleted user {user_id}")
            return True

        except UserNotFoundError:
            raise
        except Exception as e:
            logger.error(f"Error deleting user {user_id}: {e}")
            await db.rollback()
            raise ServiceError(f"Failed to delete user: {str(e)}")

    async def activate_user(self, db: AsyncSession, user_id: UUID) -> User:
        """
        Activate user account.

        Args:
            db: Database session
            user_id: User ID

        Returns:
            Activated user
        """
        try:
            user = await self.get_user_by_id(db, user_id)
            if not user:
                raise UserNotFoundError(f"User {user_id} not found")

            user.status = UserStatus.ACTIVE
            await db.commit()
            await db.refresh(user)

            logger.info(f"Activated user {user_id}")
            return user

        except UserNotFoundError:
            raise
        except Exception as e:
            logger.error(f"Error activating user {user_id}: {e}")
            await db.rollback()
            raise ServiceError(f"Failed to activate user: {str(e)}")

    async def suspend_user(
        self, db: AsyncSession, user_id: UUID, reason: str = None
    ) -> User:
        """
        Suspend user account.

        Args:
            db: Database session
            user_id: User ID
            reason: Suspension reason

        Returns:
            Suspended user
        """
        try:
            user = await self.get_user_by_id(db, user_id)
            if not user:
                raise UserNotFoundError(f"User {user_id} not found")

            user.status = UserStatus.SUSPENDED
            await db.commit()
            await db.refresh(user)

            logger.info(f"Suspended user {user_id}: {reason}")
            return user

        except UserNotFoundError:
            raise
        except Exception as e:
            logger.error(f"Error suspending user {user_id}: {e}")
            await db.rollback()
            raise ServiceError(f"Failed to suspend user: {str(e)}")

    # Profile operations
    async def create_or_update_profile(
        self, db: AsyncSession, user_id: UUID, profile_data: UserProfileCreate
    ) -> UserProfile:
        """
        Create or update user profile.

        Args:
            db: Database session
            user_id: User ID
            profile_data: Profile data

        Returns:
            User profile
        """
        try:
            user = await self.get_user_by_id(db, user_id, include_profile=True)
            if not user:
                raise UserNotFoundError(f"User {user_id} not found")

            if user.profile:
                # Update existing profile
                update_data = profile_data.model_dump(exclude_unset=True)
                for field, value in update_data.items():
                    if hasattr(user.profile, field):
                        setattr(user.profile, field, value)
                profile = user.profile
            else:
                # Create new profile
                profile = UserProfile(
                    user_id=user_id, **profile_data.model_dump(exclude_unset=True)
                )
                db.add(profile)

            await db.commit()
            await db.refresh(profile)

            logger.info(f"Updated profile for user {user_id}")
            return profile

        except UserNotFoundError:
            raise
        except Exception as e:
            logger.error(f"Error updating profile for user {user_id}: {e}")
            await db.rollback()
            raise ServiceError(f"Failed to update profile: {str(e)}")

    async def get_users_by_role(
        self, db: AsyncSession, role: UserRole, limit: int = 100, offset: int = 0
    ) -> Tuple[List[User], int]:
        """
        Get users by role.

        Args:
            db: Database session
            role: User role
            limit: Maximum number of users
            offset: Offset for pagination

        Returns:
            Tuple of (users, total_count)
        """
        try:
            query = (
                select(User)
                .where(User.role == role, User.is_deleted == False)
                .options(selectinload(User.profile))
                .limit(limit)
                .offset(offset)
            )

            result = await db.execute(query)
            users = result.scalars().all()

            # Get total count
            count_query = select(func.count(User.id)).where(
                User.role == role, User.is_deleted == False
            )
            count_result = await db.execute(count_query)
            total = count_result.scalar()

            return list(users), total

        except Exception as e:
            logger.error(f"Error getting users by role {role}: {e}")
            raise ServiceError(f"Failed to get users: {str(e)}")

    async def search_users(
        self, db: AsyncSession, query_text: str, limit: int = 50, offset: int = 0
    ) -> List[User]:
        """
        Search users by name or email.

        Args:
            db: Database session
            query_text: Search query
            limit: Maximum number of results
            offset: Offset for pagination

        Returns:
            List of matching users
        """
        try:
            from sqlalchemy import func, or_

            search_term = f"%{query_text.lower()}%"

            query = (
                select(User)
                .where(
                    and_(
                        User.is_deleted == False,
                        or_(
                            func.lower(User.first_name).like(search_term),
                            func.lower(User.last_name).like(search_term),
                            func.lower(User.email).like(search_term),
                        ),
                    )
                )
                .options(selectinload(User.profile))
                .limit(limit)
                .offset(offset)
            )

            result = await db.execute(query)
            return result.scalars().all()

        except Exception as e:
            logger.error(f"Error searching users: {e}")
            raise ServiceError(f"Failed to search users: {str(e)}")

    async def get_user_stats(self, db: AsyncSession) -> Dict[str, int]:
        """
        Get user statistics.

        Args:
            db: Database session

        Returns:
            Dictionary with user statistics
        """
        try:
            from sqlalchemy import func

            # Total users
            total_query = select(func.count(User.id)).where(User.is_deleted == False)
            total_result = await db.execute(total_query)
            total_users = total_result.scalar()

            # Active users
            active_query = select(func.count(User.id)).where(
                User.is_deleted == False, User.status == UserStatus.ACTIVE
            )
            active_result = await db.execute(active_query)
            active_users = active_result.scalar()

            # Users by role
            role_stats = {}
            for role in UserRole:
                role_query = select(func.count(User.id)).where(
                    User.is_deleted == False, User.role == role
                )
                role_result = await db.execute(role_query)
                role_stats[role.value] = role_result.scalar()

            return {
                "total_users": total_users,
                "active_users": active_users,
                "pending_verification": total_users - active_users,
                **role_stats,
            }

        except Exception as e:
            logger.error(f"Error getting user stats: {e}")
            raise ServiceError(f"Failed to get user statistics: {str(e)}")


# Global service instance
user_service = UserService()
