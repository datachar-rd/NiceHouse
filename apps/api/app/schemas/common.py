"""Common Pydantic schemas for API responses."""

from datetime import datetime
from typing import Any, Dict, Generic, List, Optional, TypeVar
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

# Generic type for paginated responses
DataT = TypeVar("DataT")


class BaseSchema(BaseModel):
    """Base schema with common configuration."""

    model_config = ConfigDict(
        from_attributes=True,
        validate_assignment=True,
        arbitrary_types_allowed=False,
        str_strip_whitespace=True,
        use_enum_values=True,
    )


class TimestampMixin(BaseModel):
    """Timestamp fields mixin."""

    created_at: datetime = Field(..., description="Creation timestamp")
    updated_at: datetime = Field(..., description="Last update timestamp")


class UUIDMixin(BaseModel):
    """UUID mixin for entities with UUID primary key."""

    id: UUID = Field(..., description="Unique identifier")


# API Response schemas
class ErrorDetail(BaseSchema):
    """Error detail schema."""

    field: Optional[str] = Field(None, description="Field that caused the error")
    message: str = Field(..., description="Error message")
    code: Optional[str] = Field(None, description="Error code")


class ErrorResponse(BaseSchema):
    """Error response schema."""

    success: bool = Field(False, description="Success status")
    message: str = Field(..., description="Error message")
    errors: Optional[List[ErrorDetail]] = Field(None, description="Detailed errors")
    request_id: Optional[str] = Field(None, description="Request ID for tracking")


class SuccessResponse(BaseSchema):
    """Generic success response schema."""

    success: bool = Field(True, description="Success status")
    message: str = Field(
        "Operation completed successfully", description="Success message"
    )
    data: Optional[Dict[str, Any]] = Field(None, description="Response data")


# Pagination schemas
class PaginationParams(BaseSchema):
    """Pagination parameters."""

    page: int = Field(1, ge=1, le=1000, description="Page number")
    size: int = Field(20, ge=1, le=100, description="Page size")

    @property
    def offset(self) -> int:
        """Calculate offset for database queries."""
        return (self.page - 1) * self.size


class PaginationMeta(BaseSchema):
    """Pagination metadata."""

    page: int = Field(..., description="Current page number")
    size: int = Field(..., description="Page size")
    total: int = Field(..., description="Total number of items")
    pages: int = Field(..., description="Total number of pages")
    has_next: bool = Field(..., description="Has next page")
    has_prev: bool = Field(..., description="Has previous page")


class PaginatedResponse(BaseSchema, Generic[DataT]):
    """Generic paginated response."""

    data: List[DataT] = Field(..., description="Paginated data")
    meta: PaginationMeta = Field(..., description="Pagination metadata")

    @classmethod
    def create(
        cls,
        data: List[DataT],
        total: int,
        page: int,
        size: int,
    ) -> "PaginatedResponse[DataT]":
        """Create paginated response with metadata."""
        pages = (total + size - 1) // size  # Ceiling division

        meta = PaginationMeta(
            page=page,
            size=size,
            total=total,
            pages=pages,
            has_next=page < pages,
            has_prev=page > 1,
        )

        return cls(data=data, meta=meta)


# Health check schema
class DatabaseStatus(BaseSchema):
    """Database status information."""

    connected: bool = Field(..., description="Database connection status")
    pool_size: Optional[int] = Field(None, description="Connection pool size")
    checked_out: Optional[int] = Field(None, description="Checked out connections")
    response_time_ms: Optional[float] = Field(
        None, description="Response time in milliseconds"
    )


# Redis removed


class S3Status(BaseSchema):
    """S3 status information."""

    connected: bool = Field(..., description="S3 connection status")
    bucket_accessible: bool = Field(..., description="Bucket accessibility")
    response_time_ms: Optional[float] = Field(
        None, description="Response time in milliseconds"
    )


class HealthCheck(BaseSchema):
    """Health check response schema."""

    status: str = Field(..., description="Overall status (healthy/degraded/unhealthy)")
    timestamp: datetime = Field(..., description="Health check timestamp")
    version: str = Field(..., description="Application version")
    environment: str = Field(..., description="Environment")
    uptime_seconds: float = Field(..., description="Application uptime in seconds")

    # Service statuses
    database: DatabaseStatus = Field(..., description="Database status")
    # Redis removed
    s3: Optional[S3Status] = Field(None, description="S3 status")

    # Performance metrics
    memory_usage_mb: Optional[float] = Field(None, description="Memory usage in MB")
    cpu_usage_percent: Optional[float] = Field(None, description="CPU usage percentage")


# Search and filter schemas
class SortOrder(BaseSchema):
    """Sort order specification."""

    field: str = Field(..., description="Field to sort by")
    direction: str = Field("asc", pattern="^(asc|desc)$", description="Sort direction")


class FilterOperator(BaseSchema):
    """Filter operator specification."""

    field: str = Field(..., description="Field to filter by")
    operator: str = Field(
        ...,
        pattern="^(eq|ne|gt|gte|lt|lte|in|nin|like|ilike)$",
        description="Filter operator",
    )
    value: Any = Field(..., description="Filter value")


# Location schemas (Dominican Republic specific)
class LocationPoint(BaseSchema):
    """Geographic point schema."""

    latitude: float = Field(..., ge=-90, le=90, description="Latitude")
    longitude: float = Field(..., ge=-180, le=180, description="Longitude")

    def __str__(self) -> str:
        return f"POINT({self.longitude} {self.latitude})"


class AddressBase(BaseSchema):
    """Base address schema for Dominican Republic."""

    street: str = Field(..., max_length=255, description="Street address")
    sector: Optional[str] = Field(
        None, max_length=100, description="Sector/Neighborhood"
    )
    city: str = Field(..., max_length=100, description="City/Municipality")
    province: str = Field(..., max_length=100, description="Province")
    postal_code: Optional[str] = Field(None, max_length=10, description="Postal code")
    country: str = Field("DOM", max_length=3, description="Country code")


# File upload schemas
class FileUpload(BaseSchema):
    """File upload information."""

    filename: str = Field(..., description="Original filename")
    content_type: str = Field(..., description="MIME type")
    size: int = Field(..., gt=0, description="File size in bytes")


class ImageDimensions(BaseSchema):
    """Image dimensions."""

    width: int = Field(..., gt=0, description="Width in pixels")
    height: int = Field(..., gt=0, description="Height in pixels")

    @property
    def aspect_ratio(self) -> float:
        """Calculate aspect ratio."""
        return self.width / self.height
