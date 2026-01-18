"""Image schemas for API validation."""

from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional
from uuid import UUID

from pydantic import BaseModel, Field, validator

from ..models.image import ImageCategory, ImageFormat, ImageSize, ImageStatus
from ..utils.url_utils import generate_presigned_download_url


class ImageCategorySchema(str, Enum):
    """Image category schema."""

    PROPERTY_MAIN = "property_main"
    PROPERTY_INTERIOR = "property_interior"
    PROPERTY_EXTERIOR = "property_exterior"
    PROPERTY_AMENITY = "property_amenity"
    PROPERTY_NEIGHBORHOOD = "property_neighborhood"
    USER_PROFILE = "user_profile"
    USER_DOCUMENT = "user_document"
    SYSTEM = "system"


class ImageStatusSchema(str, Enum):
    """Image status schema."""

    UPLOADING = "uploading"
    PROCESSING = "processing"
    READY = "ready"
    FAILED = "failed"


class ImageSizeSchema(str, Enum):
    """Image size schema."""

    ORIGINAL = "original"
    LARGE = "large"
    MEDIUM = "medium"
    SMALL = "small"
    THUMBNAIL = "thumbnail"


class ImageFormatSchema(str, Enum):
    """Image format schema."""

    JPEG = "jpeg"
    PNG = "png"
    WEBP = "webp"
    AVIF = "avif"


# Base schemas
class ImageVariantBase(BaseModel):
    """Base image variant schema."""

    size: ImageSizeSchema
    format: ImageFormatSchema
    width: int = Field(..., gt=0, description="Image width in pixels")
    height: int = Field(..., gt=0, description="Image height in pixels")
    file_size: int = Field(..., gt=0, description="File size in bytes")
    mime_type: str = Field(..., description="MIME type")
    quality: Optional[int] = Field(
        None, ge=1, le=100, description="Image quality (1-100)"
    )


class ImageVariantCreate(ImageVariantBase):
    """Schema for creating image variant."""

    filename: str = Field(..., min_length=1, max_length=255)
    storage_key: str = Field(..., min_length=1, max_length=300)
    storage_bucket: str = Field(..., min_length=1, max_length=100)
    cdn_url: Optional[str] = Field(None, max_length=500)


class ImageVariantResponse(ImageVariantBase):
    """Schema for image variant response."""

    id: UUID
    image_id: UUID
    filename: str
    storage_key: str
    storage_bucket: str
    cdn_url: Optional[str]
    status: ImageStatusSchema
    processing_error: Optional[str]
    created_at: datetime
    updated_at: datetime

    # Computed properties
    public_url: str
    aspect_ratio: float
    file_size_mb: float

    class Config:
        from_attributes = True

    @validator("public_url", pre=False, always=True)
    def compute_public_url(cls, v, values):
        """Compute public URL with presigned access."""
        cdn_url = values.get("cdn_url")
        if cdn_url:
            return cdn_url

        bucket = values.get("storage_bucket", "")
        key = values.get("storage_key", "")
        if bucket and key:
            return generate_presigned_download_url(bucket, key)
        return ""

    @validator("aspect_ratio", pre=False, always=True)
    def compute_aspect_ratio(cls, v, values):
        """Compute aspect ratio."""
        height = values.get("height", 1)
        width = values.get("width", 0)
        return round(width / height, 3) if height > 0 else 1.0

    @validator("file_size_mb", pre=False, always=True)
    def compute_file_size_mb(cls, v, values):
        """Compute file size in MB."""
        file_size = values.get("file_size", 0)
        return round(file_size / (1024 * 1024), 3)


class ImageBase(BaseModel):
    """Base image schema."""

    filename: str = Field(
        ..., min_length=1, max_length=255, description="Original filename"
    )
    title: Optional[str] = Field(None, max_length=200, description="Image title")
    alt_text: Optional[str] = Field(
        None, max_length=255, description="Alt text for accessibility"
    )
    description: Optional[str] = Field(None, description="Image description")
    category: ImageCategorySchema = Field(..., description="Image category")
    tags: Optional[str] = Field(
        None, max_length=500, description="Comma-separated tags"
    )


class ImageCreate(ImageBase):
    """Schema for creating image."""

    uploaded_by: Optional[UUID] = Field(None, description="User who uploaded the image")


class ImageUpdate(BaseModel):
    """Schema for updating image."""

    title: Optional[str] = Field(None, max_length=200, description="Image title")
    alt_text: Optional[str] = Field(
        None, max_length=255, description="Alt text for accessibility"
    )
    description: Optional[str] = Field(None, description="Image description")
    tags: Optional[str] = Field(
        None, max_length=500, description="Comma-separated tags"
    )


class ImageResponse(ImageBase):
    """Schema for image response."""

    id: UUID
    file_size: int = Field(..., description="File size in bytes")
    mime_type: str = Field(..., description="MIME type")
    width: int = Field(..., description="Image width in pixels")
    height: int = Field(..., description="Image height in pixels")
    storage_key: str = Field(..., description="S3 storage key")
    storage_bucket: str = Field(..., description="S3 bucket name")
    cdn_url: Optional[str] = Field(None, description="CDN URL")
    status: ImageStatusSchema = Field(..., description="Processing status")
    processing_error: Optional[str] = Field(
        None, description="Processing error message"
    )

    # Variant flags
    has_thumbnail: bool = Field(False, description="Has thumbnail variant")
    has_webp: bool = Field(False, description="Has WebP variant")
    has_avif: bool = Field(False, description="Has AVIF variant")

    # Usage tracking
    usage_count: int = Field(0, description="Number of times referenced")
    download_count: int = Field(0, description="Number of times downloaded")

    # Metadata
    uploaded_by: Optional[UUID] = Field(None, description="User who uploaded")
    image_metadata: Optional[Dict[str, Any]] = Field(None, description="Image metadata")

    # Quality metrics
    blur_score: Optional[float] = Field(None, description="Blur detection score")
    brightness_score: Optional[float] = Field(None, description="Brightness score")

    # Timestamps
    created_at: datetime
    updated_at: datetime

    # Computed properties
    aspect_ratio: float
    is_landscape: bool
    is_portrait: bool
    is_square: bool
    file_size_mb: float
    megapixels: float
    public_url: str
    is_processed: bool
    has_variants: bool

    # Variants (optional)
    variants: Optional[List[ImageVariantResponse]] = Field(
        None, description="Image variants"
    )

    class Config:
        from_attributes = True

    @validator("aspect_ratio", pre=False, always=True)
    def compute_aspect_ratio(cls, v, values):
        """Compute aspect ratio."""
        height = values.get("height", 1)
        width = values.get("width", 0)
        return round(width / height, 3) if height > 0 else 1.0

    @validator("is_landscape", pre=False, always=True)
    def compute_is_landscape(cls, v, values):
        """Check if landscape."""
        return values.get("width", 0) > values.get("height", 0)

    @validator("is_portrait", pre=False, always=True)
    def compute_is_portrait(cls, v, values):
        """Check if portrait."""
        return values.get("height", 0) > values.get("width", 0)

    @validator("is_square", pre=False, always=True)
    def compute_is_square(cls, v, values):
        """Check if square."""
        return values.get("width", 0) == values.get("height", 0)

    @validator("file_size_mb", pre=False, always=True)
    def compute_file_size_mb(cls, v, values):
        """Compute file size in MB."""
        file_size = values.get("file_size", 0)
        return round(file_size / (1024 * 1024), 3)

    @validator("megapixels", pre=False, always=True)
    def compute_megapixels(cls, v, values):
        """Compute megapixels."""
        width = values.get("width", 0)
        height = values.get("height", 0)
        return round((width * height) / 1_000_000, 2)

    @validator("public_url", pre=False, always=True)
    def compute_public_url(cls, v, values):
        """Compute public URL with presigned access."""
        cdn_url = values.get("cdn_url")
        if cdn_url:
            return cdn_url

        bucket = values.get("storage_bucket", "")
        key = values.get("storage_key", "")
        if bucket and key:
            return generate_presigned_download_url(bucket, key)
        return ""

    @validator("is_processed", pre=False, always=True)
    def compute_is_processed(cls, v, values):
        """Check if processed."""
        return values.get("status") == ImageStatusSchema.READY

    @validator("has_variants", pre=False, always=True)
    def compute_has_variants(cls, v, values):
        """Check if has variants."""
        return any(
            [
                values.get("has_thumbnail", False),
                values.get("has_webp", False),
                values.get("has_avif", False),
            ]
        )


class ImageList(BaseModel):
    """Schema for image list response."""

    images: List[ImageResponse]
    total: int = Field(..., description="Total number of images")
    limit: int = Field(..., description="Items per page")
    offset: int = Field(..., description="Offset for pagination")
    has_next: bool = Field(..., description="Has next page")


# Upload schemas
class PresignedUploadRequest(BaseModel):
    """Schema for presigned upload request."""

    filename: str = Field(..., min_length=1, max_length=255, description="File name")
    content_type: str = Field(..., description="MIME type")
    category: ImageCategorySchema = Field(..., description="Image category")
    entity_id: Optional[UUID] = Field(None, description="Related entity ID")

    @validator("content_type")
    def validate_content_type(cls, v):
        """Validate content type."""
        allowed_types = ["image/jpeg", "image/png", "image/webp", "image/heic"]
        if v not in allowed_types:
            raise ValueError(f"Content type must be one of: {allowed_types}")
        return v

    @validator("filename")
    def validate_filename(cls, v):
        """Validate filename."""
        # Basic validation
        if not v or v.isspace():
            raise ValueError("Filename cannot be empty")

        # Check for dangerous characters
        dangerous_chars = ["<", ">", ":", '"', "|", "?", "*", "\0"]
        if any(char in v for char in dangerous_chars):
            raise ValueError("Filename contains invalid characters")

        return v


class PresignedUploadResponse(BaseModel):
    """Schema for presigned upload response."""

    upload_url: str = Field(..., description="Upload URL")
    upload_fields: Dict[str, str] = Field(..., description="Form fields for upload")
    storage_key: str = Field(..., description="S3 storage key")
    expires_in: int = Field(..., description="URL expiration in seconds")


class ProcessUploadedFileRequest(BaseModel):
    """Schema for processing uploaded file."""

    storage_key: str = Field(..., min_length=1, description="S3 storage key")
    category: ImageCategorySchema = Field(..., description="Image category")
    uploaded_by: Optional[UUID] = Field(None, description="User who uploaded")
    title: Optional[str] = Field(None, max_length=200, description="Image title")
    alt_text: Optional[str] = Field(None, max_length=255, description="Alt text")
    description: Optional[str] = Field(None, description="Image description")


# Property-specific schemas
class PropertyImageCreate(BaseModel):
    """Schema for creating property image."""

    title: Optional[str] = Field(None, max_length=200)
    alt_text: Optional[str] = Field(None, max_length=255)
    description: Optional[str] = Field(None)
    category: ImageCategorySchema = Field(default=ImageCategorySchema.PROPERTY_MAIN)
    is_primary: bool = Field(default=False, description="Is primary property image")
    display_order: int = Field(default=0, description="Display order")


class PropertyImageResponse(ImageResponse):
    """Schema for property image response."""

    property_id: UUID = Field(..., description="Property ID")
    is_primary: bool = Field(..., description="Is primary image")
    display_order: int = Field(..., description="Display order")


class PropertyImageUpdate(BaseModel):
    """Schema for updating property image."""

    title: Optional[str] = Field(None, max_length=200)
    alt_text: Optional[str] = Field(None, max_length=255)
    description: Optional[str] = Field(None)
    is_primary: Optional[bool] = Field(None)
    display_order: Optional[int] = Field(None, ge=0)


class PropertyImageReorder(BaseModel):
    """Schema for reordering property images."""

    image_orders: List[Dict[str, Any]] = Field(
        ..., description="List of {image_id: UUID, display_order: int}"
    )

    @validator("image_orders")
    def validate_image_orders(cls, v):
        """Validate image orders."""
        if not v:
            raise ValueError("At least one image order must be specified")

        for item in v:
            if not isinstance(item, dict):
                raise ValueError("Each item must be a dictionary")

            if "image_id" not in item or "display_order" not in item:
                raise ValueError("Each item must have 'image_id' and 'display_order'")

            if not isinstance(item["display_order"], int) or item["display_order"] < 0:
                raise ValueError("display_order must be a non-negative integer")

        return v


# Bulk upload schemas
class BulkUploadRequest(BaseModel):
    """Schema for bulk upload request."""

    category: ImageCategorySchema = Field(..., description="Image category")
    entity_id: Optional[UUID] = Field(None, description="Related entity ID")
    max_files: int = Field(
        default=20, ge=1, le=50, description="Maximum files to upload"
    )


class BulkUploadResponse(BaseModel):
    """Schema for bulk upload response."""

    upload_urls: List[PresignedUploadResponse] = Field(..., description="Upload URLs")
    session_id: UUID = Field(..., description="Upload session ID")
    expires_in: int = Field(..., description="URLs expiration in seconds")


# Statistics schemas
class ImageStats(BaseModel):
    """Schema for image statistics."""

    total_images: int = Field(..., description="Total images")
    total_size: int = Field(..., description="Total size in bytes")
    by_category: Dict[str, int] = Field(..., description="Images by category")
    by_status: Dict[str, int] = Field(..., description="Images by status")
    processing_queue: int = Field(..., description="Images in processing queue")
    failed_count: int = Field(..., description="Failed processing count")

    # Computed properties
    total_size_mb: float = Field(..., description="Total size in MB")
    avg_file_size: float = Field(..., description="Average file size in bytes")

    @validator("total_size_mb", pre=False, always=True)
    def compute_total_size_mb(cls, v, values):
        """Compute total size in MB."""
        total_size = values.get("total_size", 0)
        return round(total_size / (1024 * 1024), 2)

    @validator("avg_file_size", pre=False, always=True)
    def compute_avg_file_size(cls, v, values):
        """Compute average file size."""
        total_images = values.get("total_images", 1)
        total_size = values.get("total_size", 0)
        return round(total_size / total_images, 2) if total_images > 0 else 0


# Error schemas
class ImageError(BaseModel):
    """Schema for image error response."""

    error: str = Field(..., description="Error message")
    error_code: str = Field(..., description="Error code")
    details: Optional[Dict[str, Any]] = Field(None, description="Error details")
    image_id: Optional[UUID] = Field(None, description="Related image ID")
