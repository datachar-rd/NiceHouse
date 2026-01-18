"""Investment analytics cache model for pre-computed property analytics."""

from datetime import datetime, timezone
from typing import Any, Dict, Optional

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import relationship

from app.models.base import Base, TimestampMixin, UUIDMixin


class PropertyInvestmentCache(Base, UUIDMixin, TimestampMixin):
    """
    Cache table for pre-computed investment analytics per property.

    This table stores materialized results from the ValuationService.analyze_property()
    method to avoid expensive real-time calculations. A background task periodically
    updates this cache for all active properties.

    The cache includes:
    - Valuation: Estimated property value based on comparables
    - Appreciation: Historical appreciation rates for the zone
    - ROI: Return on investment projections
    - Comparables: Similar properties in the area
    - Zone Metrics: Aggregate statistics for the zone
    """

    __tablename__ = "property_investment_cache"

    # Foreign key to properties table
    property_id = Column(
        UUID(as_uuid=True),
        ForeignKey("properties.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
        comment="Reference to the cached property",
    )

    # Cached analytics data (stored as JSONB for flexibility)
    valuation = Column(
        JSONB,
        nullable=True,
        comment="Cached valuation result with estimated value and confidence",
    )

    appreciation = Column(
        JSONB,
        nullable=True,
        comment="Cached appreciation history with year-over-year rates",
    )

    roi = Column(
        JSONB,
        nullable=True,
        comment="Cached ROI calculation with projections",
    )

    comparables = Column(
        JSONB,
        nullable=True,
        comment="Cached list of comparable properties",
    )

    zone_metrics = Column(
        JSONB,
        nullable=True,
        comment="Cached zone aggregate statistics",
    )

    # Data quality information
    data_quality = Column(
        JSONB,
        nullable=True,
        comment="Data quality metadata including confidence scores",
    )

    # Errors encountered during caching
    errors = Column(
        JSONB,
        nullable=True,
        default={},
        comment="Errors encountered during analytics calculation",
    )

    # Location information (denormalized for quick access)
    location_normalized = Column(
        String(255),
        nullable=True,
        comment="Normalized location string (provincia / municipio / sector)",
    )

    provincia = Column(
        String(100),
        nullable=True,
        index=True,
        comment="Normalized provincia name",
    )

    municipio = Column(
        String(100),
        nullable=True,
        comment="Normalized municipio name",
    )

    sector = Column(
        String(100),
        nullable=True,
        comment="Normalized sector name",
    )

    # Cache metadata
    cached_at = Column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        server_default=text("CURRENT_TIMESTAMP"),
        comment="Timestamp when the cache was last computed",
    )

    cache_duration_ms = Column(
        Integer,
        nullable=True,
        comment="Time taken to compute the cache in milliseconds",
    )

    is_stale = Column(
        Boolean,
        nullable=False,
        default=False,
        server_default=text("false"),
        comment="Flag indicating if cache needs refresh",
    )

    # Summary metrics for quick filtering/sorting (denormalized)
    estimated_value = Column(
        Float,
        nullable=True,
        index=True,
        comment="Estimated property value from valuation (for quick sorting)",
    )

    confidence_score = Column(
        Float,
        nullable=True,
        comment="Overall confidence score (0-1)",
    )

    appreciation_rate_5y = Column(
        Float,
        nullable=True,
        comment="5-year average appreciation rate",
    )

    roi_projected_5y = Column(
        Float,
        nullable=True,
        comment="Projected 5-year ROI percentage",
    )

    # Relationship to property
    property = relationship(
        "Property",
        back_populates="investment_cache",
        lazy="joined",
    )

    # Indexes for common queries
    __table_args__ = (
        Index("ix_investment_cache_cached_at", "cached_at"),
        Index("ix_investment_cache_is_stale", "is_stale"),
        Index("ix_investment_cache_provincia_municipio", "provincia", "municipio"),
        {"comment": "Cache table for pre-computed investment analytics per property"},
    )

    def __repr__(self) -> str:
        return (
            f"<PropertyInvestmentCache("
            f"property_id={self.property_id}, "
            f"cached_at={self.cached_at}, "
            f"is_stale={self.is_stale})>"
        )

    def mark_stale(self) -> None:
        """Mark this cache entry as stale, requiring refresh."""
        self.is_stale = True

    def is_fresh(self, max_age_hours: int = 168) -> bool:
        """
        Check if the cache is fresh (not stale and within max age).

        Args:
            max_age_hours: Maximum age in hours (default 168 = 7 days)

        Returns:
            True if cache is fresh and usable
        """
        if self.is_stale:
            return False

        if not self.cached_at:
            return False

        age = datetime.now(timezone.utc) - self.cached_at.replace(tzinfo=timezone.utc)
        return age.total_seconds() < (max_age_hours * 3600)

    def to_analytics_response(self) -> Dict[str, Any]:
        """
        Convert cache to the same format as ValuationService.analyze_property().

        Returns:
            Dictionary matching the analyze_property response format
        """
        return {
            "property_id": str(self.property_id),
            "valuation": self.valuation,
            "appreciation": self.appreciation,
            "roi": self.roi,
            "comparables": self.comparables,
            "zone_metrics": self.zone_metrics,
            "data_quality": self.data_quality,
            "errors": self.errors or {},
            "_cache_info": {
                "cached_at": self.cached_at.isoformat() if self.cached_at else None,
                "cache_duration_ms": self.cache_duration_ms,
                "is_stale": self.is_stale,
            },
        }
