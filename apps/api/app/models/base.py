"""Base model classes with common functionality."""

import uuid
from datetime import datetime, timezone
from typing import Any, Dict, Optional

from sqlalchemy import Boolean, Column, DateTime, String, text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.ext.declarative import declared_attr
from sqlalchemy.orm import declarative_base

Base = declarative_base()


class UUIDMixin:
    """Mixin for UUID primary keys."""

    @declared_attr
    def id(cls):
        return Column(
            UUID(as_uuid=True),
            primary_key=True,
            default=uuid.uuid4,
            server_default=text("gen_random_uuid()"),
            comment="Primary key UUID",
        )


class TimestampMixin:
    """Mixin for automatic timestamp fields."""

    @declared_attr
    def created_at(cls):
        return Column(
            DateTime(timezone=True),
            nullable=False,
            default=lambda: datetime.now(timezone.utc),
            server_default=text("CURRENT_TIMESTAMP"),
            comment="Record creation timestamp",
        )

    @declared_attr
    def updated_at(cls):
        return Column(
            DateTime(timezone=True),
            nullable=False,
            default=lambda: datetime.now(timezone.utc),
            server_default=text("CURRENT_TIMESTAMP"),
            onupdate=lambda: datetime.now(timezone.utc),
            comment="Record last update timestamp",
        )


class SoftDeleteMixin:
    """Mixin for soft delete functionality."""

    @declared_attr
    def deleted_at(cls):
        return Column(
            DateTime(timezone=True), nullable=True, comment="Soft delete timestamp"
        )

    @declared_attr
    def is_deleted(cls):
        return Column(
            Boolean,
            nullable=False,
            default=False,
            server_default=text("false"),
            comment="Soft delete flag",
        )

    def soft_delete(self) -> None:
        """Mark record as soft deleted."""
        self.is_deleted = True
        self.deleted_at = datetime.now(timezone.utc)

    def restore(self) -> None:
        """Restore soft deleted record."""
        self.is_deleted = False
        self.deleted_at = None

    @property
    def is_active(self) -> bool:
        """Check if record is active (not soft deleted)."""
        return not self.is_deleted


class SoftDeleteTimestampOnlyMixin:
    """Mixin for soft delete with only deleted_at timestamp (no is_deleted flag).

    Use this for tables that only have a deleted_at column without is_deleted.
    """

    @declared_attr
    def deleted_at(cls):
        return Column(
            DateTime(timezone=True), nullable=True, comment="Soft delete timestamp"
        )

    def soft_delete(self) -> None:
        """Mark record as soft deleted."""
        self.deleted_at = datetime.now(timezone.utc)

    def restore(self) -> None:
        """Restore soft deleted record."""
        self.deleted_at = None

    @property
    def is_deleted(self) -> bool:
        """Check if record is soft deleted (computed from deleted_at)."""
        return self.deleted_at is not None

    @property
    def is_active(self) -> bool:
        """Check if record is active (not soft deleted)."""
        return self.deleted_at is None


class AuditMixin:
    """Mixin for audit trail functionality."""

    @declared_attr
    def created_by(cls):
        return Column(
            UUID(as_uuid=True), nullable=True, comment="User who created the record"
        )

    @declared_attr
    def updated_by(cls):
        return Column(
            UUID(as_uuid=True),
            nullable=True,
            comment="User who last updated the record",
        )

    @declared_attr
    def version(cls):
        return Column(
            "version",
            String(50),
            nullable=True,
            comment="Record version for optimistic locking",
        )


class BaseModel(Base, UUIDMixin, TimestampMixin):
    """Base model with UUID and timestamps."""

    __abstract__ = True

    def to_dict(self, exclude: Optional[set] = None) -> Dict[str, Any]:
        """Convert model to dictionary."""
        exclude = exclude or set()
        return {
            column.name: getattr(self, column.name)
            for column in self.__table__.columns
            if column.name not in exclude
        }

    def update_from_dict(
        self, data: Dict[str, Any], exclude: Optional[set] = None
    ) -> None:
        """Update model from dictionary."""
        exclude = exclude or {"id", "created_at", "updated_at"}
        for key, value in data.items():
            if key not in exclude and hasattr(self, key):
                setattr(self, key, value)

    def __repr__(self) -> str:
        """String representation of the model."""
        return f"<{self.__class__.__name__}(id={self.id})>"


class BaseModelWithSoftDelete(BaseModel, SoftDeleteMixin):
    """Base model with UUID, timestamps, and soft delete."""

    __abstract__ = True


class BaseModelWithSoftDeleteTimestampOnly(BaseModel, SoftDeleteTimestampOnlyMixin):
    """Base model with UUID, timestamps, and soft delete (deleted_at only, no is_deleted column).

    Use this for tables that only have a deleted_at column without is_deleted flag.
    """

    __abstract__ = True


class BaseModelWithAudit(BaseModel, AuditMixin):
    """Base model with UUID, timestamps, and audit trail."""

    __abstract__ = True


class BaseModelFull(BaseModel, SoftDeleteMixin, AuditMixin):
    """Base model with all mixins: UUID, timestamps, soft delete, and audit."""

    __abstract__ = True
