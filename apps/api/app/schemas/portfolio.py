"""Pydantic schemas for portfolio property tracking API."""

from datetime import date, datetime
from decimal import Decimal
from typing import List, Optional, Union
from uuid import UUID

from pydantic import Field, field_validator

from app.models.portfolio_property import PropertyPurpose, ValuationSource

from .common import BaseSchema, TimestampMixin, UUIDMixin


class PortfolioPropertyBase(BaseSchema):
    """Base schema for portfolio property."""

    # Basic Info
    name: str = Field(
        ...,
        min_length=1,
        max_length=255,
        description="User-defined name for the property",
    )
    property_type: str = Field(
        ..., min_length=1, max_length=50, description="Type of property"
    )
    purpose: PropertyPurpose = Field(
        PropertyPurpose.INVESTMENT, description="Purpose of the property"
    )

    # Location (Dominican Republic specific)
    province: str = Field(
        ..., min_length=1, max_length=100, description="Province in Dominican Republic"
    )
    city: Optional[str] = Field(None, max_length=100, description="City/Municipality")
    sector: Optional[str] = Field(
        None, max_length=100, description="Sector/Neighborhood"
    )
    address: Optional[str] = Field(None, description="Full street address")
    latitude: Optional[Decimal] = Field(
        None,
        ge=Decimal("17.4"),
        le=Decimal("19.95"),
        description="GPS latitude coordinate",
    )
    longitude: Optional[Decimal] = Field(
        None,
        ge=Decimal("-72.0"),
        le=Decimal("-68.3"),
        description="GPS longitude coordinate",
    )

    # Purchase Details
    purchase_price: Decimal = Field(..., gt=0, description="Original purchase price")
    purchase_currency: str = Field(
        "DOP", pattern="^(DOP|USD)$", description="Currency of purchase price"
    )
    purchase_date: datetime = Field(..., description="Date of property purchase")
    closing_costs: Decimal = Field(
        Decimal("0"), ge=0, description="Total closing costs at purchase"
    )

    # Property Characteristics
    area_m2: Optional[Decimal] = Field(
        None, gt=0, description="Total area in square meters"
    )
    bedrooms: Optional[int] = Field(None, ge=0, description="Number of bedrooms")
    bathrooms: Optional[Decimal] = Field(
        None, ge=0, description="Number of bathrooms (allows half baths)"
    )
    parking_spots: Optional[int] = Field(
        None, ge=0, description="Number of parking spaces"
    )
    year_built: Optional[int] = Field(
        None, ge=1800, le=2100, description="Year the property was built"
    )

    # Rental Info
    is_rented: bool = Field(False, description="Whether property is currently rented")
    monthly_rent: Optional[Decimal] = Field(
        None, ge=0, description="Monthly rental income"
    )
    rent_currency: str = Field(
        "DOP", pattern="^(DOP|USD)$", description="Currency of rental income"
    )
    occupancy_rate: Optional[Decimal] = Field(
        None, ge=0, le=100, description="Average occupancy rate percentage (0-100)"
    )

    # Operating Expenses
    monthly_expenses: Decimal = Field(
        Decimal("0"), ge=0, description="Total monthly operating expenses"
    )
    property_tax_annual: Decimal = Field(
        Decimal("0"),
        ge=0,
        description="Annual property tax (IPI in Dominican Republic)",
    )
    insurance_annual: Decimal = Field(
        Decimal("0"), ge=0, description="Annual insurance premium"
    )
    hoa_monthly: Decimal = Field(
        Decimal("0"), ge=0, description="Monthly HOA/condo fees"
    )

    # Manual valuation (optional)
    current_estimated_value: Optional[Decimal] = Field(
        None, gt=0, description="Current estimated market value"
    )

    notes: Optional[str] = Field(None, description="User notes about the property")

    @field_validator("purchase_date", mode="before")
    @classmethod
    def parse_purchase_date(cls, v: Union[str, datetime, date]) -> datetime:
        """Parse purchase date from various formats including date strings."""
        if isinstance(v, datetime):
            return v
        if isinstance(v, date):
            return datetime.combine(v, datetime.min.time())
        if isinstance(v, str):
            # Try ISO datetime format first (2024-01-15T00:00:00)
            try:
                return datetime.fromisoformat(v.replace("Z", "+00:00"))
            except ValueError:
                pass
            # Try ISO date format (2024-01-15 from HTML date input)
            try:
                return datetime.strptime(v, "%Y-%m-%d")
            except ValueError:
                pass
            raise ValueError(
                f"Invalid date format: {v}. Expected ISO date (YYYY-MM-DD) or datetime format."
            )
        raise ValueError(f"Invalid type for purchase_date: {type(v)}")

    @field_validator("property_type")
    @classmethod
    def validate_property_type(cls, v: str) -> str:
        """Validate property type."""
        valid_types = {
            # Spanish (common in Dominican Republic)
            "casa",
            "apartamento",
            "villa",
            "penthouse",
            "estudio",
            "duplex",
            "triplex",
            "townhouse",
            "solar",
            "edificio",
            "oficina",
            "local_comercial",
            "bodega",
            "hotel",
            "resort",
            "finca",
            # English
            "house",
            "apartment",
            "condo",
            "studio",
            "land",
            "commercial",
            "office",
            "warehouse",
        }
        if v.lower() not in valid_types:
            raise ValueError(
                f"Property type must be one of: {', '.join(sorted(valid_types))}"
            )
        return v


class PortfolioPropertyCreate(PortfolioPropertyBase):
    """Schema for creating a portfolio property."""

    pass


class PortfolioPropertyUpdate(BaseSchema):
    """Schema for updating a portfolio property (all fields optional)."""

    # Basic Info
    name: Optional[str] = Field(
        None,
        min_length=1,
        max_length=255,
        description="User-defined name for the property",
    )
    property_type: Optional[str] = Field(
        None, min_length=1, max_length=50, description="Type of property"
    )
    purpose: Optional[PropertyPurpose] = Field(
        None, description="Purpose of the property"
    )

    # Location
    province: Optional[str] = Field(
        None, min_length=1, max_length=100, description="Province in Dominican Republic"
    )
    city: Optional[str] = Field(None, max_length=100, description="City/Municipality")
    sector: Optional[str] = Field(
        None, max_length=100, description="Sector/Neighborhood"
    )
    address: Optional[str] = Field(None, description="Full street address")
    latitude: Optional[Decimal] = Field(
        None,
        ge=Decimal("17.4"),
        le=Decimal("19.95"),
        description="GPS latitude coordinate",
    )
    longitude: Optional[Decimal] = Field(
        None,
        ge=Decimal("-72.0"),
        le=Decimal("-68.3"),
        description="GPS longitude coordinate",
    )

    # Purchase Details
    purchase_price: Optional[Decimal] = Field(
        None, gt=0, description="Original purchase price"
    )
    purchase_currency: Optional[str] = Field(
        None, pattern="^(DOP|USD)$", description="Currency of purchase price"
    )
    purchase_date: Optional[datetime] = Field(
        None, description="Date of property purchase"
    )
    closing_costs: Optional[Decimal] = Field(
        None, ge=0, description="Total closing costs at purchase"
    )

    # Property Characteristics
    area_m2: Optional[Decimal] = Field(
        None, gt=0, description="Total area in square meters"
    )
    bedrooms: Optional[int] = Field(None, ge=0, description="Number of bedrooms")
    bathrooms: Optional[Decimal] = Field(
        None, ge=0, description="Number of bathrooms (allows half baths)"
    )
    parking_spots: Optional[int] = Field(
        None, ge=0, description="Number of parking spaces"
    )
    year_built: Optional[int] = Field(
        None, ge=1800, le=2100, description="Year the property was built"
    )

    # Rental Info
    is_rented: Optional[bool] = Field(
        None, description="Whether property is currently rented"
    )
    monthly_rent: Optional[Decimal] = Field(
        None, ge=0, description="Monthly rental income"
    )
    rent_currency: Optional[str] = Field(
        None, pattern="^(DOP|USD)$", description="Currency of rental income"
    )
    occupancy_rate: Optional[Decimal] = Field(
        None, ge=0, le=100, description="Average occupancy rate percentage (0-100)"
    )

    # Operating Expenses
    monthly_expenses: Optional[Decimal] = Field(
        None, ge=0, description="Total monthly operating expenses"
    )
    property_tax_annual: Optional[Decimal] = Field(
        None, ge=0, description="Annual property tax (IPI in Dominican Republic)"
    )
    insurance_annual: Optional[Decimal] = Field(
        None, ge=0, description="Annual insurance premium"
    )
    hoa_monthly: Optional[Decimal] = Field(
        None, ge=0, description="Monthly HOA/condo fees"
    )

    # Valuation
    current_estimated_value: Optional[Decimal] = Field(
        None, gt=0, description="Current estimated market value"
    )

    notes: Optional[str] = Field(None, description="User notes about the property")

    @field_validator("purchase_date", mode="before")
    @classmethod
    def parse_purchase_date(
        cls, v: Optional[Union[str, datetime, date]]
    ) -> Optional[datetime]:
        """Parse purchase date from various formats including date strings."""
        if v is None:
            return None
        if isinstance(v, datetime):
            return v
        if isinstance(v, date):
            return datetime.combine(v, datetime.min.time())
        if isinstance(v, str):
            # Try ISO datetime format first (2024-01-15T00:00:00)
            try:
                return datetime.fromisoformat(v.replace("Z", "+00:00"))
            except ValueError:
                pass
            # Try ISO date format (2024-01-15 from HTML date input)
            try:
                return datetime.strptime(v, "%Y-%m-%d")
            except ValueError:
                pass
            raise ValueError(
                f"Invalid date format: {v}. Expected ISO date (YYYY-MM-DD) or datetime format."
            )
        raise ValueError(f"Invalid type for purchase_date: {type(v)}")

    @field_validator("property_type")
    @classmethod
    def validate_property_type(cls, v: Optional[str]) -> Optional[str]:
        """Validate property type if provided."""
        if v is None:
            return v
        valid_types = {
            "casa",
            "apartamento",
            "villa",
            "penthouse",
            "estudio",
            "duplex",
            "triplex",
            "townhouse",
            "solar",
            "edificio",
            "oficina",
            "local_comercial",
            "bodega",
            "hotel",
            "resort",
            "finca",
            "house",
            "apartment",
            "condo",
            "studio",
            "land",
            "commercial",
            "office",
            "warehouse",
        }
        if v.lower() not in valid_types:
            raise ValueError(
                f"Property type must be one of: {', '.join(sorted(valid_types))}"
            )
        return v


class PortfolioMetrics(BaseSchema):
    """Calculated metrics for a portfolio property."""

    # Core appreciation metrics
    appreciation_pct: float = Field(
        ..., description="Total appreciation percentage since purchase"
    )
    appreciation_absolute: float = Field(
        ..., description="Total appreciation in purchase currency"
    )
    annual_roi: float = Field(..., description="Annualized ROI percentage")

    # Rental metrics (optional - only for rented properties)
    cap_rate: Optional[float] = Field(
        None, description="Cap rate (net operating income / property value)"
    )
    cash_on_cash_return: Optional[float] = Field(
        None, description="Annual cash flow / total investment"
    )
    monthly_cash_flow: Optional[float] = Field(
        None, description="Monthly net cash flow"
    )
    payback_years: Optional[float] = Field(
        None, description="Years to recoup investment via rental income"
    )

    # Per-area metrics
    price_per_m2: Optional[float] = Field(
        None, description="Current value per square meter"
    )
    zone_avg_price_m2: Optional[float] = Field(
        None, description="Zone average price per square meter"
    )

    # Projections
    value_3yr_projection: Optional[float] = Field(
        None, description="Estimated value in 3 years"
    )
    value_5yr_projection: Optional[float] = Field(
        None, description="Estimated value in 5 years"
    )
    value_10yr_projection: Optional[float] = Field(
        None, description="Estimated value in 10 years"
    )

    # Comparison with alternatives
    vs_cdt_5yr: Optional[float] = Field(
        None, description="Percentage difference vs 5yr CDT investment"
    )
    vs_sp500_5yr: Optional[float] = Field(
        None, description="Percentage difference vs 5yr S&P500 investment"
    )
    vs_inflation_5yr: Optional[float] = Field(
        None, description="Percentage difference vs 5yr inflation"
    )

    updated_at: datetime = Field(..., description="When metrics were last calculated")


class PortfolioPropertyResponse(PortfolioPropertyBase, UUIDMixin, TimestampMixin):
    """Response schema for portfolio property with metrics."""

    user_id: UUID = Field(..., description="Owner user ID")

    # Valuation fields from database
    current_estimated_value: Optional[Decimal] = Field(
        None, description="Current estimated market value"
    )
    last_valuation_date: Optional[datetime] = Field(
        None, description="Date of last valuation update"
    )
    valuation_source: Optional[ValuationSource] = Field(
        None, description="Source of current valuation"
    )

    # Computed metrics (optional - populated by service)
    metrics: Optional[PortfolioMetrics] = Field(
        None, description="Calculated investment metrics"
    )

    # Status
    is_active: bool = Field(True, description="Whether property is active in portfolio")


class PortfolioPropertyListItem(BaseSchema):
    """Simplified portfolio property for list views."""

    id: UUID = Field(..., description="Property ID")
    name: str = Field(..., description="User-defined name")
    property_type: str = Field(..., description="Type of property")
    purpose: PropertyPurpose = Field(..., description="Purpose of the property")

    # Location summary
    province: str = Field(..., description="Province")
    city: Optional[str] = Field(None, description="City")

    # Key financial data
    purchase_price: Decimal = Field(..., description="Purchase price")
    purchase_currency: str = Field(..., description="Purchase currency")
    current_estimated_value: Optional[Decimal] = Field(
        None, description="Current estimated value"
    )

    # Key metrics
    appreciation_pct: Optional[float] = Field(
        None, description="Total appreciation percentage"
    )
    appreciation_absolute: Optional[float] = Field(
        None, description="Total appreciation absolute value"
    )
    is_rented: bool = Field(..., description="Whether rented")
    monthly_cash_flow: Optional[float] = Field(None, description="Monthly cash flow")

    # Timestamps
    created_at: datetime = Field(..., description="Creation timestamp")
    updated_at: datetime = Field(..., description="Last update timestamp")


class PortfolioSummary(BaseSchema):
    """Summary of user's entire portfolio."""

    # Portfolio composition
    total_properties: int = Field(..., description="Total number of properties")
    properties_rented: int = Field(
        ..., description="Number of properties currently rented"
    )

    # Financial summary (in user's preferred currency)
    total_invested: float = Field(
        ..., description="Total amount invested (purchase + closing costs)"
    )
    total_current_value: float = Field(
        ..., description="Total current estimated value of all properties"
    )
    total_appreciation: float = Field(
        ..., description="Total appreciation in absolute terms"
    )
    total_appreciation_pct: float = Field(
        ..., description="Total appreciation as percentage"
    )

    # Performance metrics
    avg_annual_roi: float = Field(
        ..., description="Average annualized ROI across portfolio"
    )
    total_monthly_cash_flow: Optional[float] = Field(
        None, description="Total monthly net cash flow from all properties"
    )

    # Currency info
    summary_currency: str = Field(
        "DOP", description="Currency used for summary calculations"
    )

    # Property breakdown
    properties: List[PortfolioPropertyListItem] = Field(
        ..., description="List of properties in portfolio"
    )

    # Portfolio value projections (sum of individual property projections)
    value_3yr_projection: Optional[float] = Field(
        None, description="Total portfolio value projection in 3 years"
    )
    value_5yr_projection: Optional[float] = Field(
        None, description="Total portfolio value projection in 5 years"
    )
    value_10yr_projection: Optional[float] = Field(
        None, description="Total portfolio value projection in 10 years"
    )
    projection_rate_used: Optional[float] = Field(
        None, description="The appreciation rate used for projections (percentage)"
    )

    # 10-year growth metrics (calculated from projections)
    total_growth_10yr: Optional[float] = Field(
        None,
        description="Total portfolio growth in 10 years (10yr projection - current value)",
    )
    total_growth_10yr_pct: Optional[float] = Field(
        None,
        description="Total portfolio growth percentage in 10 years",
    )


class PortfolioFilters(BaseSchema):
    """Filters for portfolio property queries."""

    purpose: Optional[PropertyPurpose] = Field(None, description="Filter by purpose")
    property_type: Optional[str] = Field(None, description="Filter by property type")
    province: Optional[str] = Field(None, description="Filter by province")
    city: Optional[str] = Field(None, description="Filter by city")
    is_rented: Optional[bool] = Field(None, description="Filter by rental status")
    min_value: Optional[Decimal] = Field(
        None, gt=0, description="Minimum current value"
    )
    max_value: Optional[Decimal] = Field(
        None, gt=0, description="Maximum current value"
    )
    sort_by: str = Field(
        "created_at",
        description="Sort field: created_at, purchase_date, current_estimated_value, appreciation_pct",
    )
    sort_order: str = Field(
        "desc", pattern="^(asc|desc)$", description="Sort direction"
    )

    @field_validator("sort_by")
    @classmethod
    def validate_sort_by(cls, v: str) -> str:
        """Validate sort field."""
        valid_fields = {
            "created_at",
            "updated_at",
            "purchase_date",
            "purchase_price",
            "current_estimated_value",
            "name",
        }
        if v not in valid_fields:
            raise ValueError(
                f"Sort field must be one of: {', '.join(sorted(valid_fields))}"
            )
        return v
