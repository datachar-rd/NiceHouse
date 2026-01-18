"""Pydantic schemas for identity verification system."""

from datetime import datetime
from typing import Any, Dict, List, Optional
from uuid import UUID

from pydantic import BaseModel, Field, field_validator

from ..models.verification import DocumentType, VerificationStatus, VerificationType


# Base schemas
class VerificationBase(BaseModel):
    """Base verification schema."""

    verification_type: VerificationType = Field(default=VerificationType.CEDULA)
    document_number: str = Field(..., min_length=1, max_length=20)


# Create schemas
class VerificationStartRequest(VerificationBase):
    """Schema for starting a verification."""

    @field_validator("document_number")
    @classmethod
    def validate_document_number(cls, v, info):
        """Validate document number format."""
        verification_type = info.data.get("verification_type", VerificationType.CEDULA)

        if verification_type == VerificationType.CEDULA:
            # Validate Dominican cédula format
            import re

            clean_cedula = re.sub(r"[-\s]", "", v)
            if not re.match(r"^\d{11}$", clean_cedula):
                raise ValueError("Cédula must be 11 digits (XXX-XXXXXXX-X format)")

        return v


# Document schemas
class VerificationDocumentResponse(BaseModel):
    """Response schema for verification documents."""

    id: UUID
    document_type: DocumentType
    filename: str
    file_size: int
    mime_type: str
    image_width: Optional[int] = None
    image_height: Optional[int] = None
    is_processed: bool
    ocr_confidence: Optional[float] = None
    quality_score: Optional[float] = None
    quality_issues: Optional[List[str]] = None
    is_safe: bool
    created_at: datetime

    @property
    def is_image(self) -> bool:
        return self.mime_type.startswith("image/")

    @property
    def display_size(self) -> str:
        size = self.file_size
        for unit in ["B", "KB", "MB", "GB"]:
            if size < 1024:
                return f"{size:.1f} {unit}"
            size /= 1024
        return f"{size:.1f} TB"

    class Config:
        from_attributes = True


class CedulaValidationResponse(BaseModel):
    """Response schema for cédula validation."""

    id: UUID
    cedula_number: str
    check_digit_valid: bool
    format_valid: bool
    extracted_name: Optional[str] = None
    extracted_birth_date: Optional[datetime] = None
    extracted_nationality: Optional[str] = None
    overall_validity_score: Optional[float] = None
    jce_validation_attempted: bool
    created_at: datetime

    class Config:
        from_attributes = True


class VerificationResponse(BaseModel):
    """Response schema for verification."""

    id: UUID
    user_id: UUID
    verification_type: VerificationType
    document_number: str
    verification_status: VerificationStatus
    verification_score: Optional[float] = None
    rejection_reason: Optional[str] = None
    verified_at: Optional[datetime] = None
    expires_at: Optional[datetime] = None
    processing_attempts: int
    face_match_score: Optional[float] = None
    created_at: datetime
    updated_at: datetime

    # Related data
    documents: Optional[List[VerificationDocumentResponse]] = None
    cedula_validation: Optional[CedulaValidationResponse] = None

    @property
    def is_pending_processing(self) -> bool:
        return self.verification_status in [
            VerificationStatus.PENDING,
            VerificationStatus.PROCESSING,
        ]

    @property
    def is_completed(self) -> bool:
        return self.verification_status in [
            VerificationStatus.APPROVED,
            VerificationStatus.REJECTED,
        ]

    @property
    def can_resubmit(self) -> bool:
        return self.verification_status in [
            VerificationStatus.REJECTED,
            VerificationStatus.EXPIRED,
        ] or (
            self.verification_status == VerificationStatus.PROCESSING
            and self.processing_attempts >= 3
        )

    @property
    def progress_percentage(self) -> int:
        """Calculate verification progress as percentage."""
        if self.verification_status == VerificationStatus.PENDING:
            return 10
        elif self.verification_status == VerificationStatus.PROCESSING:
            return 50
        elif self.verification_status == VerificationStatus.UNDER_REVIEW:
            return 80
        elif self.verification_status == VerificationStatus.APPROVED:
            return 100
        elif self.verification_status in [
            VerificationStatus.REJECTED,
            VerificationStatus.EXPIRED,
        ]:
            return 0
        return 0

    @property
    def status_display(self) -> str:
        """Get user-friendly status display."""
        status_map = {
            VerificationStatus.PENDING: "Pendiente - Esperando documentos",
            VerificationStatus.PROCESSING: "Procesando - Validando documentos",
            VerificationStatus.UNDER_REVIEW: "En revisión - Validación manual",
            VerificationStatus.APPROVED: "Aprobado - Identidad verificada",
            VerificationStatus.REJECTED: "Rechazado - Documentos no válidos",
            VerificationStatus.EXPIRED: "Expirado - Requiere renovación",
        }
        return status_map.get(self.verification_status, "Estado desconocido")

    class Config:
        from_attributes = True


class VerificationListResponse(BaseModel):
    """List of verifications with pagination."""

    verifications: List[VerificationResponse]
    total: int
    limit: int
    offset: int


# Document upload schemas
class DocumentUploadResponse(BaseModel):
    """Response for document upload."""

    success: bool
    message: str
    document_id: UUID
    processing_triggered: bool


# Processing result schemas
class OCRResult(BaseModel):
    """OCR processing result."""

    text: str
    confidence: float
    structured_data: Dict[str, Any]
    processing_time_ms: int


class FaceMatchResult(BaseModel):
    """Face matching result."""

    score: float
    is_match: bool
    threshold_used: float
    processing_time_ms: int


class DocumentQualityResult(BaseModel):
    """Document quality assessment result."""

    score: float
    issues: List[str]
    is_acceptable: bool
    recommendations: List[str]


# Background processing schemas
class ProcessingTaskResult(BaseModel):
    """Result from background processing task."""

    success: bool
    processing_type: str
    verification_id: UUID
    error_message: Optional[str] = None
    result_data: Optional[Dict[str, Any]] = None
    processing_time_ms: int


# Admin schemas
class AdminVerificationAction(BaseModel):
    """Schema for admin verification actions."""

    action: str = Field(..., description="Action to perform")
    reason: Optional[str] = Field(None, description="Reason for action")
    notes: Optional[str] = Field(None, description="Admin notes")

    @field_validator("action")
    @classmethod
    def validate_action(cls, v):
        allowed_actions = [
            "approve",
            "reject",
            "request_additional_docs",
            "flag_for_review",
        ]
        if v not in allowed_actions:
            raise ValueError(f"Action must be one of: {allowed_actions}")
        return v


class VerificationStatsResponse(BaseModel):
    """Verification statistics for admin dashboard."""

    total_verifications: int
    pending_count: int
    processing_count: int
    under_review_count: int
    approved_count: int
    rejected_count: int
    expired_count: int
    approval_rate: float
    average_processing_time_hours: float
    growth_rate: Optional[float] = None
    period_days: int = 30

    @property
    def completion_rate(self) -> float:
        """Calculate completion rate (approved + rejected / total)."""
        if self.total_verifications == 0:
            return 0.0
        return (
            (self.approved_count + self.rejected_count) / self.total_verifications * 100
        )


# WebSocket event schemas for verification updates
class VerificationUpdateEvent(BaseModel):
    """WebSocket event for verification status updates."""

    verification_id: UUID
    user_id: UUID
    previous_status: VerificationStatus
    new_status: VerificationStatus
    message: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class DocumentProcessingEvent(BaseModel):
    """WebSocket event for document processing updates."""

    verification_id: UUID
    document_id: UUID
    document_type: DocumentType
    processing_status: str
    success: bool
    error_message: Optional[str] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)
