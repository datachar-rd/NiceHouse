"""User related models."""

import enum
from datetime import datetime
from typing import List, Optional

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Column,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import ENUM, JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import BaseModelWithSoftDelete


class UserStatus(enum.Enum):
    """User account status."""

    ACTIVE = "active"
    INACTIVE = "inactive"
    SUSPENDED = "suspended"
    PENDING_VERIFICATION = "pending_verification"


class UserRole(enum.Enum):
    """User roles."""

    USER = "user"
    AGENT = "agent"
    ADMIN = "admin"
    SUPER_ADMIN = "super_admin"


class User(BaseModelWithSoftDelete):
    """User account model."""

    __tablename__ = "users"

    # Authentication fields
    cognito_sub: Mapped[str] = mapped_column(
        String(255),
        unique=True,
        nullable=False,
        index=True,
        comment="AWS Cognito user sub (unique identifier)",
    )
    google_id: Mapped[Optional[str]] = mapped_column(
        String(255),
        unique=True,
        nullable=True,
        index=True,
        comment="Google OAuth provider account ID",
    )
    email: Mapped[str] = mapped_column(
        String(255),
        unique=True,
        nullable=False,
        index=True,
        comment="User email address",
    )
    email_verified: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, comment="Email verification status"
    )

    # Basic info
    first_name: Mapped[str] = mapped_column(
        String(100), nullable=False, comment="User first name"
    )
    last_name: Mapped[str] = mapped_column(
        String(100), nullable=False, comment="User last name"
    )

    # Status and role
    status: Mapped[UserStatus] = mapped_column(
        ENUM(
            UserStatus,
            name="userstatus",
            create_type=False,
            values_callable=lambda obj: [e.value for e in obj],
        ),
        nullable=False,
        default=UserStatus.PENDING_VERIFICATION,
        comment="User account status",
    )
    role: Mapped[UserRole] = mapped_column(
        ENUM(
            UserRole,
            name="user_role",
            create_type=False,
            values_callable=lambda obj: [e.value for e in obj],
        ),
        nullable=False,
        default=UserRole.USER,
        comment="User role",
    )

    # Profile relationship
    profile: Mapped[Optional["UserProfile"]] = relationship(
        "UserProfile",
        back_populates="user",
        uselist=False,
        cascade="all, delete-orphan",
    )

    # Properties relationship
    properties: Mapped[List["Property"]] = relationship(
        "Property", back_populates="owner", lazy="select"
    )

    # Verification relationship
    verifications: Mapped[List["IdentityVerification"]] = relationship(
        "IdentityVerification",
        back_populates="user",
        lazy="select",
        primaryjoin="User.id == IdentityVerification.user_id",
    )

    # Notification relationships
    notifications: Mapped[List["Notification"]] = relationship(
        "Notification", back_populates="user", lazy="select"
    )
    notification_preferences: Mapped[Optional["NotificationPreference"]] = relationship(
        "NotificationPreference", back_populates="user", uselist=False, lazy="select"
    )
    notification_devices: Mapped[List["NotificationDevice"]] = relationship(
        "NotificationDevice", back_populates="user", lazy="select"
    )

    # Contextual notification relationships
    saved_searches: Mapped[List["SavedSearch"]] = relationship(
        "SavedSearch", back_populates="user", lazy="select"
    )
    property_alerts: Mapped[List["PropertyAlert"]] = relationship(
        "PropertyAlert", back_populates="user", lazy="select"
    )
    favorite_properties: Mapped[List["FavoriteProperty"]] = relationship(
        "FavoriteProperty", back_populates="user", lazy="select"
    )
    chat_notification_preferences: Mapped[Optional["ChatNotificationPreference"]] = (
        relationship(
            "ChatNotificationPreference",
            back_populates="user",
            uselist=False,
            lazy="select",
        )
    )

    # Portfolio tracking relationship
    portfolio_properties: Mapped[List["UserPortfolioProperty"]] = relationship(
        "UserPortfolioProperty",
        back_populates="user",
        cascade="all, delete-orphan",
        lazy="select",
    )

    # New fields for Fase 2
    is_verified: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, comment="Overall verification status"
    )
    verification_level: Mapped[Optional[str]] = mapped_column(
        String(20), nullable=True, comment="Verification level (basic, full)"
    )
    whatsapp_number: Mapped[Optional[str]] = mapped_column(
        String(20), nullable=True, comment="WhatsApp number for notifications"
    )
    notification_settings: Mapped[Optional[dict]] = mapped_column(
        JSONB,
        nullable=True,
        comment="User notification preferences (legacy JSON field)",
    )
    last_seen_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True, comment="Last time user was seen online"
    )
    is_online: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, comment="Current online status"
    )

    # WhatsApp opt-in fields
    whatsapp_opt_in: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        comment="WhatsApp notifications opt-in status",
    )
    whatsapp_opt_in_date: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        comment="Date when user opted in to WhatsApp notifications",
    )
    whatsapp_opt_in_source: Mapped[Optional[str]] = mapped_column(
        String(50),
        nullable=True,
        comment="Source of WhatsApp opt-in (web, mobile, etc.)",
    )
    whatsapp_opt_out_date: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        comment="Date when user opted out of WhatsApp notifications",
    )
    whatsapp_opt_out_reason: Mapped[Optional[str]] = mapped_column(
        String(200), nullable=True, comment="Reason for WhatsApp opt-out"
    )

    # Indexes
    __table_args__ = (
        Index("idx_users_email_status", "email", "status"),
        Index("idx_users_cognito_sub", "cognito_sub"),
        Index("idx_users_role", "role"),
        Index("idx_users_verification", "is_verified", "verification_level"),
        Index("idx_users_online", "is_online", "last_seen_at"),
        Index("idx_users_whatsapp_optin", "whatsapp_opt_in"),
        Index("idx_users_whatsapp_number", "whatsapp_number"),
        CheckConstraint(
            "email ~ '^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\\.[A-Za-z]{2,}$'",
            name="valid_email",
        ),
        CheckConstraint(
            "verification_level IS NULL OR verification_level IN ('basic', 'full')",
            name="valid_verification_level",
        ),
        CheckConstraint(
            "whatsapp_number IS NULL OR whatsapp_number ~ '^\\+1(809|829|849)[0-9]{7}$'",
            name="valid_whatsapp_number",
        ),
        CheckConstraint(
            "whatsapp_opt_in_source IS NULL OR whatsapp_opt_in_source IN ('web', 'mobile', 'api', 'admin')",
            name="valid_whatsapp_opt_in_source",
        ),
    )

    @property
    def full_name(self) -> str:
        """Get user's full name."""
        return f"{self.first_name} {self.last_name}".strip()

    @property
    def is_admin(self) -> bool:
        """Check if user is admin."""
        return self.role in (UserRole.ADMIN, UserRole.SUPER_ADMIN)

    @property
    def is_agent(self) -> bool:
        """Check if user is real estate agent."""
        return self.role == UserRole.AGENT

    def can_manage_properties(self) -> bool:
        """Check if user can manage properties."""
        return self.role in (UserRole.AGENT, UserRole.ADMIN, UserRole.SUPER_ADMIN)

    @property
    def has_basic_verification(self) -> bool:
        """Check if user has basic verification."""
        return self.verification_level in ("basic", "full")

    @property
    def has_full_verification(self) -> bool:
        """Check if user has full verification."""
        return self.verification_level == "full"

    def get_active_verification(self) -> Optional["IdentityVerification"]:
        """Get the user's active verification record."""
        from .verification import VerificationStatus

        for verification in self.verifications:
            if verification.verification_status == VerificationStatus.APPROVED:
                return verification
        return None

    def update_online_status(self, is_online: bool = True) -> None:
        """Update user's online status."""
        self.is_online = is_online
        if is_online:
            self.last_seen_at = datetime.utcnow()


class UserProfile(BaseModelWithSoftDelete):
    """User profile with Dominican-specific fields."""

    __tablename__ = "user_profiles"

    # Foreign key to user
    user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        primary_key=True,  # Changed to primary_key instead of unique
        index=True,
        comment="Reference to user",
    )

    # Dominican identification
    cedula: Mapped[Optional[str]] = mapped_column(
        String(20),  # Changed from 15 to 20 to match DB
        nullable=True,
        unique=True,
        index=True,
        comment="Dominican cedula number",
    )
    passport: Mapped[Optional[str]] = mapped_column(
        String(20),
        nullable=True,
        unique=True,
        comment="Passport number for non-residents",
    )

    # Contact information
    phone_primary: Mapped[Optional[str]] = mapped_column(
        String(20), nullable=True, comment="Primary phone number"
    )
    phone_secondary: Mapped[Optional[str]] = mapped_column(
        String(20), nullable=True, comment="Secondary phone number"
    )
    phone_whatsapp: Mapped[Optional[str]] = mapped_column(
        String(20), nullable=True, comment="WhatsApp number"
    )

    # Use existing database columns for address
    address_line_1: Mapped[Optional[str]] = mapped_column(
        String(255), nullable=True, comment="Street address line 1"
    )
    address_line_2: Mapped[Optional[str]] = mapped_column(
        String(255), nullable=True, comment="Street address line 2"
    )
    city: Mapped[Optional[str]] = mapped_column(
        String(100), nullable=True, index=True, comment="City/Municipality"
    )
    province: Mapped[Optional[str]] = mapped_column(
        String(100), nullable=True, index=True, comment="Province"
    )
    postal_code: Mapped[Optional[str]] = mapped_column(
        String(10), nullable=True, comment="Postal code"
    )
    country: Mapped[str] = mapped_column(
        String(2),
        nullable=False,
        default="DO",
        server_default="DO",
        comment="Country code (ISO 3166-1 alpha-2)",
    )
    neighborhood: Mapped[Optional[str]] = mapped_column(
        String(100), nullable=True, comment="Neighborhood/Sector"
    )

    # Professional information
    occupation: Mapped[Optional[str]] = mapped_column(
        String(100), nullable=True, comment="User occupation"
    )
    company: Mapped[Optional[str]] = mapped_column(
        String(150), nullable=True, comment="Company name"  # Changed from 100 to 150
    )

    # Bio and profile
    bio: Mapped[Optional[str]] = mapped_column(
        Text, nullable=True, comment="User biography/description"
    )

    # Relationship to user
    user: Mapped["User"] = relationship("User", back_populates="profile")

    @property
    def full_address(self) -> Optional[str]:
        """Get formatted full address."""
        parts = []
        if self.address_line_1:
            parts.append(self.address_line_1)
        if self.city:
            parts.append(self.city)
        if self.province:
            parts.append(self.province)

        return ", ".join(parts) if parts else None
