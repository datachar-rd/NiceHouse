"""Zone analytics cache model for pre-computed zone statistics.

This table stores aggregated statistics by zone (provincia + municipio + tipo_inmueble + year)
computed from the DWH data. It dramatically improves API response times by avoiding
expensive real-time aggregations against 1.46M+ records.

The cache is populated daily at 3 AM by a Celery task using Pandas for efficient
groupby operations and aggregations.
"""

from datetime import datetime, timezone
from typing import Any, Dict, Optional

from sqlalchemy import (
    Column,
    DateTime,
    Float,
    Index,
    Integer,
    String,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import UUID

from app.models.base import Base, TimestampMixin, UUIDMixin


class ZoneAnalyticsCache(Base, UUIDMixin, TimestampMixin):
    """
    Cache table for pre-computed zone analytics aggregated from DWH data.

    This table stores statistics at the zone level (provincia + municipio + tipo_inmueble + year),
    enabling fast lookups for property valuation and investment analytics.

    Aggregated metrics include:
    - Price per m2: avg, median, percentiles, min, max, std
    - Volume: transaction count, average area, average value
    - Appreciation: year-over-year and cumulative rates
    """

    __tablename__ = "zone_analytics_cache"

    # Zone dimensions (composite unique key)
    provincia = Column(
        String(100),
        nullable=False,
        index=True,
        comment="Province name from DWH",
    )

    municipio = Column(
        String(100),
        nullable=False,
        index=True,
        comment="Municipality name from DWH",
    )

    tipo_inmueble = Column(
        String(50),
        nullable=False,
        index=True,
        comment="Property type: Vivienda, Solar, Local Comercial",
    )

    year = Column(
        Integer,
        nullable=False,
        index=True,
        comment="Year of the statistics",
    )

    # Price per m2 metrics
    precio_m2_avg = Column(
        Float,
        nullable=True,
        comment="Average price per m2 in the zone",
    )

    precio_m2_median = Column(
        Float,
        nullable=True,
        comment="Median price per m2 in the zone",
    )

    precio_m2_p25 = Column(
        Float,
        nullable=True,
        comment="25th percentile price per m2",
    )

    precio_m2_p75 = Column(
        Float,
        nullable=True,
        comment="75th percentile price per m2",
    )

    precio_m2_min = Column(
        Float,
        nullable=True,
        comment="Minimum price per m2 in the zone",
    )

    precio_m2_max = Column(
        Float,
        nullable=True,
        comment="Maximum price per m2 in the zone",
    )

    precio_m2_std = Column(
        Float,
        nullable=True,
        comment="Standard deviation of price per m2",
    )

    # Volume metrics
    num_transacciones = Column(
        Integer,
        nullable=True,
        comment="Number of transactions in the zone for this year",
    )

    area_total_avg = Column(
        Float,
        nullable=True,
        comment="Average total area of properties",
    )

    valor_total_avg = Column(
        Float,
        nullable=True,
        comment="Average total value of properties",
    )

    # Appreciation metrics
    apreciacion_yoy = Column(
        Float,
        nullable=True,
        comment="Year-over-year appreciation rate (percentage)",
    )

    apreciacion_acumulada = Column(
        Float,
        nullable=True,
        comment="Cumulative appreciation from base year",
    )

    # Cache metadata
    cached_at = Column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        server_default=text("CURRENT_TIMESTAMP"),
        comment="Timestamp when the cache was last computed",
    )

    source_record_count = Column(
        Integer,
        nullable=True,
        comment="Number of DWH records used to compute this row",
    )

    # Indexes and constraints
    __table_args__ = (
        UniqueConstraint(
            "provincia",
            "municipio",
            "tipo_inmueble",
            "year",
            name="uq_zone_analytics_cache_dimensions",
        ),
        Index(
            "ix_zone_cache_lookup",
            "provincia",
            "municipio",
            "tipo_inmueble",
        ),
        Index(
            "ix_zone_cache_full_lookup",
            "provincia",
            "municipio",
            "tipo_inmueble",
            "year",
        ),
        {"comment": "Pre-computed zone analytics cache aggregated from DWH data"},
    )

    def __repr__(self) -> str:
        return (
            f"<ZoneAnalyticsCache("
            f"{self.provincia}/{self.municipio}/{self.tipo_inmueble}/{self.year}, "
            f"precio_m2_avg={self.precio_m2_avg:.2f if self.precio_m2_avg else 'N/A'})>"
        )

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for API responses."""
        return {
            "provincia": self.provincia,
            "municipio": self.municipio,
            "tipo_inmueble": self.tipo_inmueble,
            "year": self.year,
            "precio_m2": {
                "avg": self.precio_m2_avg,
                "median": self.precio_m2_median,
                "p25": self.precio_m2_p25,
                "p75": self.precio_m2_p75,
                "min": self.precio_m2_min,
                "max": self.precio_m2_max,
                "std": self.precio_m2_std,
            },
            "volume": {
                "num_transacciones": self.num_transacciones,
                "area_total_avg": self.area_total_avg,
                "valor_total_avg": self.valor_total_avg,
            },
            "appreciation": {
                "yoy": self.apreciacion_yoy,
                "cumulative": self.apreciacion_acumulada,
            },
            "metadata": {
                "cached_at": self.cached_at.isoformat() if self.cached_at else None,
                "source_record_count": self.source_record_count,
            },
        }

    @classmethod
    def get_latest_year_for_zone(
        cls,
        provincia: str,
        municipio: str,
        tipo_inmueble: str,
    ) -> Optional[int]:
        """Get the latest year with data for a zone (to be used in queries)."""
        # This is a helper hint - actual query should be done in service layer
        pass

    def get_price_range(self) -> Dict[str, float]:
        """Get price per m2 range for the zone."""
        return {
            "min": self.precio_m2_min or 0,
            "max": self.precio_m2_max or 0,
            "avg": self.precio_m2_avg or 0,
            "median": self.precio_m2_median or 0,
        }
