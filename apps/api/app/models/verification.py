"""Identity verification models for Dominican Republic documents."""

import enum
from datetime import datetime, timedelta
from typing import Any, Dict, Optional

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Column,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import BaseModelWithSoftDelete


class VerificationType(enum.Enum):
    """Types of identity verification."""

    CEDULA = "cedula"
    PASSPORT = "passport"
    DRIVER_LICENSE = "driver_license"


class VerificationStatus(enum.Enum):
    """Verification status states."""

    PENDING = "pending"
    PROCESSING = "processing"
    UNDER_REVIEW = "under_review"
    APPROVED = "approved"
    REJECTED = "rejected"
    EXPIRED = "expired"


class DocumentType(enum.Enum):
    """Document types for uploads."""

    DOCUMENT_FRONT = "document_front"
    DOCUMENT_BACK = "document_back"
    SELFIE = "selfie"
    ADDITIONAL = "additional"


class IdentityVerification(BaseModelWithSoftDelete):
    """Identity verification records for Dominican users."""

    __tablename__ = "identity_verifications"

    # User relationship
    user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="User requesting verification",
    )

    # Verification details
    verification_type: Mapped[VerificationType] = mapped_column(
        Enum(VerificationType),
        nullable=False,
        default=VerificationType.CEDULA,
        index=True,
        comment="Type of document being verified",
    )

    # Document information
    document_number: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        index=True,
        comment="Document number (cédula, passport, etc.)",
    )

    # Document images
    document_front_url: Mapped[Optional[str]] = mapped_column(
        String(500), nullable=True, comment="URL to front of document image"
    )
    document_back_url: Mapped[Optional[str]] = mapped_column(
        String(500), nullable=True, comment="URL to back of document image"
    )
    selfie_url: Mapped[Optional[str]] = mapped_column(
        String(500), nullable=True, comment="URL to selfie image"
    )

    # OCR and extracted data
    extracted_data: Mapped[Optional[Dict[str, Any]]] = mapped_column(
        JSONB, nullable=True, comment="Data extracted from document via OCR"
    )
    ocr_confidence: Mapped[Optional[float]] = mapped_column(
        String(10), nullable=True, comment="OCR confidence score (0.0-1.0)"
    )

    # Verification results
    verification_status: Mapped[VerificationStatus] = mapped_column(
        Enum(VerificationStatus),
        nullable=False,
        default=VerificationStatus.PENDING,
        index=True,
        comment="Current verification status",
    )
    verification_score: Mapped[Optional[float]] = mapped_column(
        String(10), nullable=True, comment="Automated verification confidence score"
    )

    # Manual review
    rejection_reason: Mapped[Optional[str]] = mapped_column(
        Text, nullable=True, comment="Reason for rejection if verification failed"
    )
    admin_notes: Mapped[Optional[str]] = mapped_column(
        Text, nullable=True, comment="Internal admin notes about verification"
    )

    # Review tracking
    verified_by: Mapped[Optional[UUID]] = mapped_column(
        ForeignKey("users.id"), nullable=True, comment="Admin who reviewed verification"
    )
    verified_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        comment="When verification was completed",
    )

    # Expiration
    expires_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        index=True,
        comment="When verification expires (if applicable)",
    )

    # Processing metadata
    processing_attempts: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, comment="Number of processing attempts"
    )
    last_processing_error: Mapped[Optional[str]] = mapped_column(
        Text, nullable=True, comment="Last processing error message"
    )

    # Face matching results
    face_match_score: Mapped[Optional[float]] = mapped_column(
        String(10), nullable=True, comment="Face matching confidence score"
    )
    face_match_threshold: Mapped[float] = mapped_column(
        String(10),
        nullable=False,
        default="0.8",
        comment="Required threshold for face matching",
    )

    # Relationships
    user: Mapped["User"] = relationship(
        "User", foreign_keys=[user_id], back_populates="verifications"
    )
    verified_by_admin: Mapped[Optional["User"]] = relationship(
        "User", foreign_keys=[verified_by]
    )
    documents: Mapped[list["VerificationDocument"]] = relationship(
        "VerificationDocument",
        back_populates="verification",
        cascade="all, delete-orphan",
    )

    # Constraints and indexes
    __table_args__ = (
        # Document number format validation for Dominican cédula
        CheckConstraint(
            "(verification_type = 'cedula' AND document_number ~ '^[0-9]{3}-?[0-9]{7}-?[0-9]{1}$') OR verification_type != 'cedula'",
            name="valid_cedula_format",
        ),
        # Verification completion validation
        CheckConstraint(
            "(verification_status IN ('approved', 'rejected') AND verified_by IS NOT NULL AND verified_at IS NOT NULL) OR verification_status NOT IN ('approved', 'rejected')",
            name="verification_completion_required",
        ),
        # Rejection reason validation
        CheckConstraint(
            "(verification_status = 'rejected' AND rejection_reason IS NOT NULL) OR verification_status != 'rejected'",
            name="rejection_has_reason",
        ),
        # OCR confidence validation
        CheckConstraint(
            "ocr_confidence IS NULL OR (ocr_confidence >= 0.0 AND ocr_confidence <= 1.0)",
            name="valid_ocr_confidence",
        ),
        # Face match score validation
        CheckConstraint(
            "face_match_score IS NULL OR (face_match_score >= 0.0 AND face_match_score <= 1.0)",
            name="valid_face_match_score",
        ),
        # Processing attempts validation
        CheckConstraint(
            "processing_attempts >= 0 AND processing_attempts <= 5",
            name="valid_processing_attempts",
        ),
        # One active verification per user per type (enforced via unique index below)
        # Indexes
        Index(
            "idx_identity_verifications_user_status", "user_id", "verification_status"
        ),
        Index(
            "idx_identity_verifications_status_created",
            "verification_status",
            "created_at",
        ),
        # Unique constraint for active verifications per user per type
        Index(
            "unique_active_verification_per_type",
            "user_id",
            "verification_type",
            unique=True,
            postgresql_where=text(
                "verification_status NOT IN ('approved', 'rejected', 'expired')"
            ),
        ),
        Index(
            "idx_identity_verifications_document",
            "verification_type",
            "document_number",
        ),
        Index(
            "idx_identity_verifications_expires", "expires_at", "verification_status"
        ),
        Index(
            "idx_identity_verifications_processing",
            "verification_status",
            "processing_attempts",
        ),
    )

    @property
    def is_pending_processing(self) -> bool:
        """Check if verification is pending processing."""
        return self.verification_status in (
            VerificationStatus.PENDING,
            VerificationStatus.PROCESSING,
        )

    @property
    def is_completed(self) -> bool:
        """Check if verification is completed."""
        return self.verification_status in (
            VerificationStatus.APPROVED,
            VerificationStatus.REJECTED,
        )

    @property
    def is_expired(self) -> bool:
        """Check if verification has expired."""
        if not self.expires_at:
            return False
        return datetime.utcnow() > self.expires_at.replace(tzinfo=None)

    @property
    def days_until_expiration(self) -> Optional[int]:
        """Get days until verification expires."""
        if not self.expires_at:
            return None

        now = datetime.utcnow()
        expires = self.expires_at.replace(tzinfo=None)

        if expires <= now:
            return 0

        delta = expires - now
        return delta.days

    @property
    def can_resubmit(self) -> bool:
        """Check if verification can be resubmitted."""
        return self.verification_status in (
            VerificationStatus.REJECTED,
            VerificationStatus.EXPIRED,
        ) or (
            self.verification_status == VerificationStatus.PROCESSING
            and self.processing_attempts >= 3
        )

    def calculate_expiration_date(self) -> datetime:
        """Calculate expiration date for verification (2 years for approved verifications)."""
        return datetime.utcnow() + timedelta(days=730)  # 2 years


class VerificationDocument(BaseModelWithSoftDelete):
    """Individual document files for verification."""

    __tablename__ = "verification_documents"

    # Verification relationship
    verification_id: Mapped[UUID] = mapped_column(
        ForeignKey("identity_verifications.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="Parent verification record",
    )

    # Document details
    document_type: Mapped[DocumentType] = mapped_column(
        Enum(DocumentType),
        nullable=False,
        index=True,
        comment="Type of document (front, back, selfie, additional)",
    )
    filename: Mapped[str] = mapped_column(
        String(255), nullable=False, comment="Original filename"
    )
    file_url: Mapped[str] = mapped_column(
        String(500), nullable=False, comment="Storage URL for the document"
    )
    file_size: Mapped[int] = mapped_column(
        Integer, nullable=False, comment="File size in bytes"
    )
    mime_type: Mapped[str] = mapped_column(
        String(100), nullable=False, comment="MIME type of the file"
    )

    # Image metadata
    image_width: Mapped[Optional[int]] = mapped_column(
        Integer, nullable=True, comment="Image width in pixels"
    )
    image_height: Mapped[Optional[int]] = mapped_column(
        Integer, nullable=True, comment="Image height in pixels"
    )

    # Processing status
    is_processed: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        comment="Whether document has been processed",
    )
    processing_error: Mapped[Optional[str]] = mapped_column(
        Text, nullable=True, comment="Error message if processing failed"
    )

    # OCR results
    ocr_text: Mapped[Optional[str]] = mapped_column(
        Text, nullable=True, comment="Text extracted via OCR"
    )
    ocr_confidence: Mapped[Optional[float]] = mapped_column(
        String(10), nullable=True, comment="OCR confidence score"
    )
    ocr_data: Mapped[Optional[Dict[str, Any]]] = mapped_column(
        JSONB, nullable=True, comment="Structured OCR data from AWS Textract"
    )

    # Quality checks
    quality_score: Mapped[Optional[float]] = mapped_column(
        String(10), nullable=True, comment="Image quality score (0.0-1.0)"
    )
    quality_issues: Mapped[Optional[list]] = mapped_column(
        JSONB, nullable=True, comment="List of quality issues found"
    )

    # Security scanning
    is_safe: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, comment="File passed security scanning"
    )
    scan_result: Mapped[Optional[Dict[str, Any]]] = mapped_column(
        JSONB, nullable=True, comment="Security scan results"
    )

    # Relationships
    verification: Mapped["IdentityVerification"] = relationship(
        "IdentityVerification", back_populates="documents"
    )

    # Constraints and indexes
    __table_args__ = (
        # File size validation (max 10MB)
        CheckConstraint(
            "file_size > 0 AND file_size <= 10485760", name="valid_document_file_size"
        ),
        # Image dimensions validation
        CheckConstraint(
            "(image_width IS NULL AND image_height IS NULL) OR (image_width > 0 AND image_height > 0)",
            name="valid_document_image_dimensions",
        ),
        # MIME type validation
        CheckConstraint(
            "mime_type IN ('image/jpeg', 'image/png', 'image/webp', 'application/pdf')",
            name="valid_document_mime_type",
        ),
        # Quality score validation
        CheckConstraint(
            "quality_score IS NULL OR (quality_score >= 0.0 AND quality_score <= 1.0)",
            name="valid_quality_score",
        ),
        # OCR confidence validation
        CheckConstraint(
            "ocr_confidence IS NULL OR (ocr_confidence >= 0.0 AND ocr_confidence <= 1.0)",
            name="valid_document_ocr_confidence",
        ),
        # Unique document type per verification
        UniqueConstraint(
            "verification_id",
            "document_type",
            name="unique_document_type_per_verification",
        ),
        # Indexes
        Index(
            "idx_verification_documents_verification",
            "verification_id",
            "document_type",
        ),
        Index("idx_verification_documents_processing", "is_processed", "created_at"),
        Index("idx_verification_documents_security", "is_safe", "created_at"),
    )

    @property
    def is_image(self) -> bool:
        """Check if document is an image."""
        return self.mime_type.startswith("image/")

    @property
    def display_size(self) -> str:
        """Get human-readable file size."""
        size = self.file_size
        for unit in ["B", "KB", "MB", "GB"]:
            if size < 1024:
                return f"{size:.1f} {unit}"
            size /= 1024
        return f"{size:.1f} TB"

    @property
    def needs_processing(self) -> bool:
        """Check if document needs processing."""
        return not self.is_processed and not self.processing_error


class CedulaValidation(BaseModelWithSoftDelete):
    """Dominican cédula validation results."""

    __tablename__ = "cedula_validations"

    # Verification relationship
    verification_id: Mapped[UUID] = mapped_column(
        ForeignKey("identity_verifications.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
        comment="Parent verification record",
    )

    # Cédula details
    cedula_number: Mapped[str] = mapped_column(
        String(20), nullable=False, index=True, comment="Formatted cédula number"
    )

    # Check digit validation
    check_digit_valid: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        comment="Whether check digit is mathematically valid",
    )
    expected_check_digit: Mapped[Optional[str]] = mapped_column(
        String(1), nullable=True, comment="Expected check digit from algorithm"
    )
    actual_check_digit: Mapped[Optional[str]] = mapped_column(
        String(1), nullable=True, comment="Actual check digit from document"
    )

    # Format validation
    format_valid: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, comment="Whether cédula format is valid"
    )
    format_notes: Mapped[Optional[str]] = mapped_column(
        Text, nullable=True, comment="Notes about format validation"
    )

    # Cross-reference validation (future integration with JCE)
    jce_validation_attempted: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        comment="Whether JCE validation was attempted",
    )
    jce_validation_result: Mapped[Optional[Dict[str, Any]]] = mapped_column(
        JSONB, nullable=True, comment="Results from JCE validation service"
    )

    # Extracted personal information
    extracted_name: Mapped[Optional[str]] = mapped_column(
        String(200), nullable=True, comment="Name extracted from cédula"
    )
    extracted_birth_date: Mapped[Optional[datetime]] = mapped_column(
        DateTime, nullable=True, comment="Birth date extracted from cédula"
    )
    extracted_nationality: Mapped[Optional[str]] = mapped_column(
        String(50), nullable=True, comment="Nationality extracted from cédula"
    )

    # Validation scores
    overall_validity_score: Mapped[Optional[float]] = mapped_column(
        String(10), nullable=True, comment="Overall validity score (0.0-1.0)"
    )

    # Relationships
    verification: Mapped["IdentityVerification"] = relationship("IdentityVerification")

    # Constraints and indexes
    __table_args__ = (
        # Cédula format validation
        CheckConstraint(
            "cedula_number ~ '^[0-9]{3}-?[0-9]{7}-?[0-9]{1}$'",
            name="valid_cedula_format",
        ),
        # Check digit validation
        CheckConstraint(
            "check_digit_valid = false OR (expected_check_digit IS NOT NULL AND actual_check_digit IS NOT NULL)",
            name="check_digit_details_required",
        ),
        # Score validation
        CheckConstraint(
            "overall_validity_score IS NULL OR (overall_validity_score >= 0.0 AND overall_validity_score <= 1.0)",
            name="valid_overall_score",
        ),
        # Indexes
        Index("idx_cedula_validations_cedula", "cedula_number", "check_digit_valid"),
        Index(
            "idx_cedula_validations_validity", "overall_validity_score", "format_valid"
        ),
        Index("idx_cedula_validations_jce", "jce_validation_attempted", "created_at"),
    )

    def calculate_check_digit(self, cedula_base: str) -> str:
        """Calculate check digit for Dominican cédula using modulo 11 algorithm."""
        # Remove any formatting
        digits = "".join(filter(str.isdigit, cedula_base[:10]))

        if len(digits) != 10:
            raise ValueError("Cédula must have exactly 10 digits before check digit")

        # Modulo 11 algorithm for Dominican cédula
        weights = [1, 2, 1, 2, 1, 2, 1, 2, 1, 2]
        total = 0

        for digit, weight in zip(digits, weights):
            product = int(digit) * weight
            if product >= 10:
                product = (product // 10) + (product % 10)
            total += product

        remainder = total % 10
        check_digit = (10 - remainder) % 10

        return str(check_digit)

    def validate_cedula_format(self, cedula: str) -> bool:
        """Validate Dominican cédula format and check digit."""
        import re

        # Remove formatting
        clean_cedula = re.sub(r"[-\s]", "", cedula)

        # Check length
        if len(clean_cedula) != 11:
            return False

        # Check if all digits
        if not clean_cedula.isdigit():
            return False

        # Validate check digit
        cedula_base = clean_cedula[:10]
        check_digit = clean_cedula[10]
        expected_check_digit = self.calculate_check_digit(cedula_base)

        return check_digit == expected_check_digit


class VerificationAudit(BaseModelWithSoftDelete):
    """Audit trail for verification process."""

    __tablename__ = "verification_audit"

    # Verification relationship
    verification_id: Mapped[UUID] = mapped_column(
        ForeignKey("identity_verifications.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="Verification being audited",
    )

    # Action details
    action: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        index=True,
        comment="Action performed (created, processed, approved, rejected, etc.)",
    )
    actor_id: Mapped[Optional[UUID]] = mapped_column(
        ForeignKey("users.id"),
        nullable=True,
        comment="User who performed the action (null for system)",
    )
    actor_type: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="system",
        comment="Type of actor (user, admin, system)",
    )

    # Status change tracking
    previous_status: Mapped[Optional[str]] = mapped_column(
        String(20), nullable=True, comment="Previous verification status"
    )
    new_status: Mapped[Optional[str]] = mapped_column(
        String(20), nullable=True, comment="New verification status"
    )

    # Action metadata
    details: Mapped[Optional[Dict[str, Any]]] = mapped_column(
        JSONB, nullable=True, comment="Additional details about the action"
    )
    ip_address: Mapped[Optional[str]] = mapped_column(
        String(45), nullable=True, comment="IP address of actor (for user actions)"
    )
    user_agent: Mapped[Optional[str]] = mapped_column(
        Text, nullable=True, comment="User agent of actor (for user actions)"
    )

    # Relationships
    verification: Mapped["IdentityVerification"] = relationship("IdentityVerification")
    actor: Mapped[Optional["User"]] = relationship("User", foreign_keys=[actor_id])

    # Constraints and indexes
    __table_args__ = (
        # Action validation
        CheckConstraint(
            "action IN ('created', 'document_uploaded', 'processing_started', 'processing_completed', 'processing_failed', 'under_review', 'approved', 'rejected', 'expired', 'resubmitted')",
            name="valid_audit_action",
        ),
        # Actor type validation
        CheckConstraint(
            "actor_type IN ('user', 'admin', 'system')", name="valid_actor_type"
        ),
        # User actions must have actor
        CheckConstraint(
            "(actor_type = 'system') OR (actor_id IS NOT NULL)",
            name="user_actions_have_actor",
        ),
        # Indexes
        Index("idx_verification_audit_verification", "verification_id", "created_at"),
        Index("idx_verification_audit_action", "action", "created_at"),
        Index("idx_verification_audit_actor", "actor_id", "actor_type", "created_at"),
    )
