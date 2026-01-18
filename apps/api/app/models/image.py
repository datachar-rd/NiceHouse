"""Image management models."""

import enum
from datetime import datetime
from typing import Optional

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Column,
    Enum,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import BaseModelWithSoftDelete


class ImageCategory(enum.Enum):
    """Image categories."""

    PROPERTY_MAIN = "property_main"
    PROPERTY_INTERIOR = "property_interior"
    PROPERTY_EXTERIOR = "property_exterior"
    PROPERTY_AMENITY = "property_amenity"
    PROPERTY_NEIGHBORHOOD = "property_neighborhood"
    USER_PROFILE = "user_profile"
    USER_DOCUMENT = "user_document"
    SYSTEM = "system"


class ImageStatus(enum.Enum):
    """Image processing status."""

    UPLOADING = "uploading"
    PROCESSING = "processing"
    READY = "ready"
    FAILED = "failed"


class ImageSize(enum.Enum):
    """Image size variants."""

    ORIGINAL = "original"
    LARGE = "large"
    MEDIUM = "medium"
    SMALL = "small"
    THUMBNAIL = "thumbnail"


class ImageFormat(enum.Enum):
    """Image format variants."""

    JPEG = "jpeg"
    PNG = "png"
    WEBP = "webp"
    AVIF = "avif"


class Image(BaseModelWithSoftDelete):
    """General image storage model."""

    __tablename__ = "images"

    # Basic information
    filename: Mapped[str] = mapped_column(
        String(255), nullable=False, comment="Original filename"
    )
    title: Mapped[Optional[str]] = mapped_column(
        String(200), nullable=True, comment="Image title"
    )
    alt_text: Mapped[Optional[str]] = mapped_column(
        String(255), nullable=True, comment="Alt text for accessibility"
    )
    description: Mapped[Optional[str]] = mapped_column(
        Text, nullable=True, comment="Image description"
    )

    # File information
    file_size: Mapped[int] = mapped_column(
        Integer, nullable=False, comment="File size in bytes"
    )
    mime_type: Mapped[str] = mapped_column(
        String(100), nullable=False, comment="MIME type"
    )

    # Image dimensions
    width: Mapped[int] = mapped_column(
        Integer, nullable=False, comment="Image width in pixels"
    )
    height: Mapped[int] = mapped_column(
        Integer, nullable=False, comment="Image height in pixels"
    )

    # Storage information
    storage_key: Mapped[str] = mapped_column(
        String(300),
        nullable=False,
        unique=True,
        index=True,
        comment="Storage key (S3 object key)",
    )
    storage_bucket: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        default="nicehouse-images",
        comment="Storage bucket name",
    )
    cdn_url: Mapped[Optional[str]] = mapped_column(
        String(500), nullable=True, comment="CDN URL for optimized delivery"
    )

    # Image variants (thumbnails, webp versions, etc.)
    has_thumbnail: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, comment="Has thumbnail variant"
    )
    has_webp: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, comment="Has WebP variant"
    )
    has_avif: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, comment="Has AVIF variant"
    )

    # Categorization
    category: Mapped[ImageCategory] = mapped_column(
        Enum(ImageCategory), nullable=False, index=True, comment="Image category"
    )
    tags: Mapped[Optional[str]] = mapped_column(
        String(500), nullable=True, comment="Comma-separated tags"
    )

    # Processing status
    status: Mapped[ImageStatus] = mapped_column(
        Enum(ImageStatus),
        nullable=False,
        default=ImageStatus.UPLOADING,
        index=True,
        comment="Processing status",
    )
    processing_error: Mapped[Optional[str]] = mapped_column(
        Text, nullable=True, comment="Processing error message if failed"
    )

    # Usage tracking
    usage_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        comment="Number of times image is referenced",
    )
    download_count: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, comment="Number of times downloaded"
    )

    # Owner information
    uploaded_by: Mapped[Optional[UUID]] = mapped_column(
        UUID(as_uuid=True),
        nullable=True,
        index=True,
        comment="User who uploaded the image",
    )

    # Image metadata (EXIF data, etc.)
    image_metadata: Mapped[Optional[str]] = mapped_column(
        Text, nullable=True, comment="JSON metadata (EXIF, etc.)"
    )

    # Quality metrics
    blur_score: Mapped[Optional[float]] = mapped_column(
        String(10),
        nullable=True,  # Using String to avoid precision issues
        comment="Blur detection score (0-100)",
    )
    brightness_score: Mapped[Optional[float]] = mapped_column(
        String(10), nullable=True, comment="Brightness score (0-100)"
    )

    # Constraints and indexes
    __table_args__ = (
        CheckConstraint("file_size > 0", name="positive_file_size"),
        CheckConstraint("width > 0", name="positive_width"),
        CheckConstraint("height > 0", name="positive_height"),
        CheckConstraint("usage_count >= 0", name="non_negative_usage_count"),
        CheckConstraint("download_count >= 0", name="non_negative_download_count"),
        CheckConstraint(
            "mime_type IN ('image/jpeg', 'image/png', 'image/webp', 'image/avif', 'image/heic')",
            name="valid_mime_type",
        ),
        Index("idx_images_category_status", "category", "status"),
        Index("idx_images_uploaded_by", "uploaded_by"),
        Index("idx_images_storage", "storage_bucket", "storage_key"),
        Index("idx_images_dimensions", "width", "height"),
        Index("idx_images_usage", "usage_count", "download_count"),
    )

    @property
    def aspect_ratio(self) -> float:
        """Get image aspect ratio."""
        return self.width / self.height if self.height > 0 else 1.0

    @property
    def is_landscape(self) -> bool:
        """Check if image is landscape orientation."""
        return self.width > self.height

    @property
    def is_portrait(self) -> bool:
        """Check if image is portrait orientation."""
        return self.height > self.width

    @property
    def is_square(self) -> bool:
        """Check if image is square."""
        return self.width == self.height

    @property
    def file_size_mb(self) -> float:
        """Get file size in megabytes."""
        return self.file_size / (1024 * 1024)

    @property
    def megapixels(self) -> float:
        """Get image size in megapixels."""
        return (self.width * self.height) / 1_000_000

    @property
    def storage_url(self) -> str:
        """Get full storage URL."""
        return f"s3://{self.storage_bucket}/{self.storage_key}"

    @property
    def public_url(self) -> Optional[str]:
        """Get public URL (CDN or direct)."""
        return (
            self.cdn_url
            or f"https://{self.storage_bucket}.s3.amazonaws.com/{self.storage_key}"
        )

    @property
    def is_processed(self) -> bool:
        """Check if image is fully processed."""
        return self.status == ImageStatus.READY

    @property
    def has_variants(self) -> bool:
        """Check if image has any variants."""
        return self.has_thumbnail or self.has_webp or self.has_avif

    def increment_usage(self) -> None:
        """Increment usage counter."""
        self.usage_count += 1

    def increment_downloads(self) -> None:
        """Increment download counter."""
        self.download_count += 1

    # Relationships
    variants: Mapped[list["ImageVariant"]] = relationship(
        "ImageVariant", back_populates="image", cascade="all, delete-orphan"
    )

    def get_variant_url(
        self, size: ImageSize, format: ImageFormat = ImageFormat.JPEG
    ) -> Optional[str]:
        """Get URL for specific variant."""
        for variant in self.variants:
            if variant.size == size and variant.format == format:
                return variant.public_url
        return None

    def get_best_variant_url(
        self, preferred_format: Optional[ImageFormat] = None
    ) -> str:
        """Get best available variant URL based on preference."""
        if preferred_format:
            # Look for preferred format in original size first
            for variant in self.variants:
                if (
                    variant.format == preferred_format
                    and variant.size == ImageSize.ORIGINAL
                ):
                    return variant.public_url

        # Fallback to original image public URL
        return (
            self.public_url
            or f"https://{self.storage_bucket}.s3.amazonaws.com/{self.storage_key}"
        )


class ImageVariant(BaseModelWithSoftDelete):
    """Image variants (different sizes and formats)."""

    __tablename__ = "image_variants"

    # Parent image reference
    image_id: Mapped[UUID] = mapped_column(
        ForeignKey("images.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="Parent image reference",
    )

    # Variant properties
    size: Mapped[ImageSize] = mapped_column(
        Enum(ImageSize), nullable=False, index=True, comment="Image size variant"
    )
    format: Mapped[ImageFormat] = mapped_column(
        Enum(ImageFormat), nullable=False, index=True, comment="Image format variant"
    )

    # File information
    filename: Mapped[str] = mapped_column(
        String(255), nullable=False, comment="Generated filename"
    )
    file_size: Mapped[int] = mapped_column(
        Integer, nullable=False, comment="File size in bytes"
    )
    mime_type: Mapped[str] = mapped_column(
        String(100), nullable=False, comment="MIME type"
    )

    # Dimensions
    width: Mapped[int] = mapped_column(
        Integer, nullable=False, comment="Image width in pixels"
    )
    height: Mapped[int] = mapped_column(
        Integer, nullable=False, comment="Image height in pixels"
    )

    # Storage information
    storage_key: Mapped[str] = mapped_column(
        String(300),
        nullable=False,
        unique=True,
        index=True,
        comment="Storage key (S3 object key)",
    )
    storage_bucket: Mapped[str] = mapped_column(
        String(100), nullable=False, comment="Storage bucket name"
    )
    cdn_url: Mapped[Optional[str]] = mapped_column(
        String(500), nullable=True, comment="CDN URL for optimized delivery"
    )

    # Processing status
    status: Mapped[ImageStatus] = mapped_column(
        Enum(ImageStatus),
        nullable=False,
        default=ImageStatus.PROCESSING,
        comment="Processing status",
    )
    processing_error: Mapped[Optional[str]] = mapped_column(
        Text, nullable=True, comment="Processing error message if failed"
    )

    # Quality metrics
    quality: Mapped[Optional[int]] = mapped_column(
        Integer, nullable=True, comment="Image quality setting used (1-100)"
    )

    # Relationships
    image: Mapped["Image"] = relationship("Image", back_populates="variants")

    # Constraints and indexes
    __table_args__ = (
        CheckConstraint("file_size > 0", name="variant_positive_file_size"),
        CheckConstraint("width > 0", name="variant_positive_width"),
        CheckConstraint("height > 0", name="variant_positive_height"),
        CheckConstraint(
            "quality IS NULL OR (quality >= 1 AND quality <= 100)", name="valid_quality"
        ),
        Index("idx_image_variants_image_size_format", "image_id", "size", "format"),
        Index("idx_image_variants_storage", "storage_bucket", "storage_key"),
    )

    @property
    def public_url(self) -> str:
        """Get public URL (CDN or direct)."""
        return (
            self.cdn_url
            or f"https://{self.storage_bucket}.s3.amazonaws.com/{self.storage_key}"
        )

    @property
    def aspect_ratio(self) -> float:
        """Get image aspect ratio."""
        return self.width / self.height if self.height > 0 else 1.0

    @property
    def file_size_mb(self) -> float:
        """Get file size in megabytes."""
        return self.file_size / (1024 * 1024)
