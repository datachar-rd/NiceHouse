"""Portfolio property model for tracking user-owned properties."""

import enum
from datetime import datetime
from decimal import Decimal
from typing import Optional
from uuid import UUID

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
)
from sqlalchemy.dialects.postgresql import ENUM, JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import BaseModelWithSoftDelete


class PropertyPurpose(str, enum.Enum):
    """Purpose of the portfolio property."""

    PRIMARY_RESIDENCE = "primary_residence"
    INVESTMENT = "investment"
    VACATION = "vacation"
    MIXED_USE = "mixed_use"


class ValuationSource(str, enum.Enum):
    """Source of property valuation."""

    MANUAL = "manual"
    APPRAISAL = "appraisal"
    MARKET_ESTIMATE = "market_estimate"
    PURCHASE_PRICE = "purchase_price"


class UserPortfolioProperty(BaseModelWithSoftDelete):
    """Properties owned by users for portfolio tracking (not listings).

    This model tracks properties that users own for monitoring their
    plusvalia (appreciation) and rentabilidad (profitability) over time.
    These are NOT properties listed for sale or rent on the platform.
    """

    __tablename__ = "user_portfolio_properties"

    # Foreign key to user
    user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="Reference to owner user",
    )

    # Basic Info
    name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        comment="User-defined name for the property",
    )
    property_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        comment="Type of property (apartment, house, land, commercial, etc.)",
    )
    purpose: Mapped[PropertyPurpose] = mapped_column(
        ENUM(
            PropertyPurpose,
            name="portfolio_property_purpose",
            create_type=False,
            values_callable=lambda obj: [e.value for e in obj],
        ),
        nullable=False,
        default=PropertyPurpose.INVESTMENT,
        comment="Purpose of the property",
    )

    # Location (Dominican Republic specific)
    province: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        index=True,
        comment="Province in Dominican Republic",
    )
    city: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
        index=True,
        comment="City/Municipality",
    )
    sector: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
        comment="Sector/Neighborhood",
    )
    address: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        comment="Full street address",
    )
    latitude: Mapped[Optional[Decimal]] = mapped_column(
        Numeric(10, 8),
        nullable=True,
        comment="GPS latitude coordinate",
    )
    longitude: Mapped[Optional[Decimal]] = mapped_column(
        Numeric(11, 8),
        nullable=True,
        comment="GPS longitude coordinate",
    )

    # Purchase Details
    purchase_price: Mapped[Decimal] = mapped_column(
        Numeric(15, 2),
        nullable=False,
        comment="Original purchase price",
    )
    purchase_currency: Mapped[str] = mapped_column(
        String(3),
        nullable=False,
        default="DOP",
        comment="Currency of purchase price (DOP/USD)",
    )
    purchase_date: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        comment="Date of property purchase",
    )
    closing_costs: Mapped[Decimal] = mapped_column(
        Numeric(15, 2),
        nullable=False,
        default=Decimal("0"),
        comment="Total closing costs at purchase",
    )

    # Property Characteristics
    area_m2: Mapped[Optional[Decimal]] = mapped_column(
        Numeric(10, 2),
        nullable=True,
        comment="Total area in square meters",
    )
    bedrooms: Mapped[Optional[int]] = mapped_column(
        Integer,
        nullable=True,
        comment="Number of bedrooms",
    )
    bathrooms: Mapped[Optional[Decimal]] = mapped_column(
        Numeric(3, 1),
        nullable=True,
        comment="Number of bathrooms (allows half baths)",
    )
    parking_spots: Mapped[Optional[int]] = mapped_column(
        Integer,
        nullable=True,
        comment="Number of parking spaces",
    )
    year_built: Mapped[Optional[int]] = mapped_column(
        Integer,
        nullable=True,
        comment="Year the property was built",
    )

    # Rental Info (optional - for income tracking)
    is_rented: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        comment="Whether property is currently rented",
    )
    monthly_rent: Mapped[Optional[Decimal]] = mapped_column(
        Numeric(12, 2),
        nullable=True,
        comment="Monthly rental income",
    )
    rent_currency: Mapped[str] = mapped_column(
        String(3),
        nullable=False,
        default="DOP",
        comment="Currency of rental income (DOP/USD)",
    )
    occupancy_rate: Mapped[Optional[Decimal]] = mapped_column(
        Numeric(5, 2),
        nullable=True,
        comment="Average occupancy rate percentage (0-100)",
    )

    # Operating Expenses
    monthly_expenses: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False,
        default=Decimal("0"),
        comment="Total monthly operating expenses",
    )
    property_tax_annual: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False,
        default=Decimal("0"),
        comment="Annual property tax (IPI in Dominican Republic)",
    )
    insurance_annual: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False,
        default=Decimal("0"),
        comment="Annual insurance premium",
    )
    hoa_monthly: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False,
        default=Decimal("0"),
        comment="Monthly HOA/condo fees",
    )

    # Current Valuation
    current_estimated_value: Mapped[Optional[Decimal]] = mapped_column(
        Numeric(15, 2),
        nullable=True,
        comment="Current estimated market value",
    )
    last_valuation_date: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        comment="Date of last valuation update",
    )
    valuation_source: Mapped[Optional[ValuationSource]] = mapped_column(
        ENUM(
            ValuationSource,
            name="portfolio_valuation_source",
            create_type=False,
            values_callable=lambda obj: [e.value for e in obj],
        ),
        nullable=True,
        comment="Source of current valuation",
    )

    # Cached Metrics (for performance)
    metrics_cache: Mapped[Optional[dict]] = mapped_column(
        JSONB,
        nullable=True,
        default=dict,
        comment="Cached calculated metrics (ROI, appreciation, etc.)",
    )

    # Metadata
    notes: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        comment="User notes about the property",
    )

    # Relationships
    user: Mapped["User"] = relationship(
        "User",
        back_populates="portfolio_properties",
    )

    # Constraints and indexes
    __table_args__ = (
        # Currency validation
        CheckConstraint(
            "purchase_currency IN ('DOP', 'USD')",
            name="valid_purchase_currency",
        ),
        CheckConstraint(
            "rent_currency IN ('DOP', 'USD')",
            name="valid_rent_currency",
        ),
        # Value constraints
        CheckConstraint(
            "purchase_price > 0",
            name="positive_purchase_price",
        ),
        CheckConstraint(
            "closing_costs >= 0",
            name="non_negative_closing_costs",
        ),
        CheckConstraint(
            "monthly_rent IS NULL OR monthly_rent >= 0",
            name="non_negative_monthly_rent",
        ),
        CheckConstraint(
            "occupancy_rate IS NULL OR (occupancy_rate >= 0 AND occupancy_rate <= 100)",
            name="valid_occupancy_rate",
        ),
        CheckConstraint(
            "monthly_expenses >= 0",
            name="non_negative_monthly_expenses",
        ),
        CheckConstraint(
            "property_tax_annual >= 0",
            name="non_negative_property_tax",
        ),
        CheckConstraint(
            "insurance_annual >= 0",
            name="non_negative_insurance",
        ),
        CheckConstraint(
            "hoa_monthly >= 0",
            name="non_negative_hoa",
        ),
        CheckConstraint(
            "current_estimated_value IS NULL OR current_estimated_value > 0",
            name="positive_estimated_value",
        ),
        # Coordinate constraints (Dominican Republic bounds)
        CheckConstraint(
            "latitude IS NULL OR (latitude >= 17.4 AND latitude <= 19.95)",
            name="valid_latitude_dr",
        ),
        CheckConstraint(
            "longitude IS NULL OR (longitude >= -72.0 AND longitude <= -68.3)",
            name="valid_longitude_dr",
        ),
        # Year built constraint
        CheckConstraint(
            "year_built IS NULL OR (year_built >= 1800 AND year_built <= 2100)",
            name="valid_year_built",
        ),
        # Indexes for common queries
        Index("idx_portfolio_user_active", "user_id", "is_deleted"),
        Index("idx_portfolio_location", "province", "city"),
        Index("idx_portfolio_purchase_date", "purchase_date"),
        Index("idx_portfolio_purpose", "purpose"),
        Index("idx_portfolio_is_rented", "is_rented"),
    )

    @property
    def total_investment(self) -> Decimal:
        """Calculate total investment (purchase price + closing costs)."""
        return self.purchase_price + self.closing_costs

    @property
    def annual_operating_expenses(self) -> Decimal:
        """Calculate total annual operating expenses."""
        monthly_total = self.monthly_expenses + self.hoa_monthly
        annual_total = (
            (monthly_total * 12) + self.property_tax_annual + self.insurance_annual
        )
        return annual_total

    @property
    def net_annual_income(self) -> Optional[Decimal]:
        """Calculate net annual income if property is rented."""
        if not self.is_rented or self.monthly_rent is None:
            return None

        occupancy = (self.occupancy_rate or Decimal("100")) / 100
        gross_annual = self.monthly_rent * 12 * occupancy
        return gross_annual - self.annual_operating_expenses

    @property
    def appreciation(self) -> Optional[Decimal]:
        """Calculate appreciation amount if current value is set."""
        if self.current_estimated_value is None:
            return None
        return self.current_estimated_value - self.purchase_price

    @property
    def appreciation_percentage(self) -> Optional[Decimal]:
        """Calculate appreciation percentage if current value is set."""
        if self.current_estimated_value is None or self.purchase_price == 0:
            return None
        return (
            (self.current_estimated_value - self.purchase_price) / self.purchase_price
        ) * 100

    @property
    def cap_rate(self) -> Optional[Decimal]:
        """Calculate capitalization rate (cap rate) for investment analysis."""
        if (
            not self.is_rented
            or self.monthly_rent is None
            or self.current_estimated_value is None
            or self.current_estimated_value == 0
        ):
            return None

        net_income = self.net_annual_income
        if net_income is None:
            return None

        return (net_income / self.current_estimated_value) * 100

    @property
    def cash_on_cash_return(self) -> Optional[Decimal]:
        """Calculate cash-on-cash return based on initial investment."""
        if not self.is_rented or self.monthly_rent is None:
            return None

        net_income = self.net_annual_income
        if net_income is None:
            return None

        total_investment = self.total_investment
        if total_investment == 0:
            return None

        return (net_income / total_investment) * 100

    def __repr__(self) -> str:
        """String representation of the portfolio property."""
        return f"<PortfolioProperty {self.name} - {self.province}>"
