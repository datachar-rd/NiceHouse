"""Property-related Pydantic schemas."""

from decimal import Decimal
from typing import List, Optional
from uuid import UUID

from pydantic import ConfigDict, Field, field_validator

from .common import (
    BaseSchema,
    LocationPoint,
    PaginationParams,
    TimestampMixin,
    UUIDMixin,
)


class PropertyImageBase(BaseSchema):
    """Base property image schema."""

    image_url: str = Field(..., max_length=500, description="Image URL")
    filename: str = Field(..., max_length=255, description="Original filename")
    title: Optional[str] = Field(None, max_length=200, description="Image title")
    alt_text: Optional[str] = Field(None, max_length=255, description="Alt text")
    is_primary: bool = Field(False, description="Is primary image")
    display_order: int = Field(0, ge=0, description="Display order")


class PropertyImageResponse(PropertyImageBase, UUIDMixin, TimestampMixin):
    """Property image response schema."""

    property_id: UUID = Field(..., description="Property ID")
    file_size: Optional[int] = Field(None, description="File size in bytes")
    width: Optional[int] = Field(None, description="Image width")
    height: Optional[int] = Field(None, description="Image height")
    mime_type: str = Field(..., description="MIME type")

    model_config = ConfigDict(from_attributes=True)


class PropertyBase(BaseSchema):
    """Base property schema."""

    title: str = Field(..., max_length=200, description="Property title")
    description: Optional[str] = Field(None, description="Property description")

    # Property type and listing
    property_type: str = Field(..., description="Property type")
    listing_type: str = Field(..., description="Listing type (sale/rent/both)")

    # Pricing
    price_sale: Optional[Decimal] = Field(None, ge=0, description="Sale price in DOP")
    price_rent_monthly: Optional[Decimal] = Field(
        None, ge=0, description="Monthly rent in DOP"
    )
    price_usd_sale: Optional[Decimal] = Field(
        None, ge=0, description="Sale price in USD"
    )
    price_usd_rent_monthly: Optional[Decimal] = Field(
        None, ge=0, description="Monthly rent in USD"
    )

    # Currency
    currency: Optional[str] = Field(
        "DOP", max_length=3, description="Currency code (DOP or USD)"
    )

    # Property details
    bedrooms: Optional[int] = Field(None, ge=0, description="Number of bedrooms")
    bathrooms: Optional[Decimal] = Field(None, gt=0, description="Number of bathrooms")
    parking_spots: Optional[int] = Field(None, ge=0, description="Parking spots")

    # Areas in square meters
    area_total: Optional[Decimal] = Field(None, gt=0, description="Total area (m²)")
    area_built: Optional[Decimal] = Field(None, gt=0, description="Built area (m²)")
    area_land: Optional[Decimal] = Field(None, gt=0, description="Land area (m²)")

    # Location
    address_street: str = Field(..., max_length=255, description="Street address")
    address_sector: Optional[str] = Field(None, max_length=100, description="Sector")
    address_city: str = Field(..., max_length=100, description="City")
    address_province: str = Field(..., max_length=100, description="Province")
    address_postal_code: Optional[str] = Field(
        None, max_length=10, description="Postal code"
    )

    # Geographic coordinates
    latitude: Optional[float] = Field(None, ge=-90, le=90, description="Latitude")
    longitude: Optional[float] = Field(None, ge=-180, le=180, description="Longitude")

    # Features and amenities
    features: Optional[List[str]] = Field(None, description="Property features")
    amenities: Optional[List[str]] = Field(None, description="Amenities")

    # Additional details
    year_built: Optional[int] = Field(None, ge=1900, le=2030, description="Year built")
    condition: Optional[str] = Field(
        None, max_length=50, description="Property condition"
    )
    furnished: Optional[bool] = Field(None, description="Is furnished")
    pets_allowed: Optional[bool] = Field(None, description="Pets allowed")

    # Fees
    hoa_fee: Optional[Decimal] = Field(None, ge=0, description="HOA fee (DOP/month)")
    maintenance_fee: Optional[Decimal] = Field(
        None, ge=0, description="Maintenance fee (DOP/month)"
    )

    @field_validator("property_type")
    @classmethod
    def validate_property_type(cls, v: str) -> str:
        """Validate property type."""
        # Support both English and Spanish property types (database uses Spanish)
        valid_types = {
            # Spanish (database values)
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
            # English (for backwards compatibility)
            "house",
            "apartment",
            "condo",
            "studio",
            "land",
            "commercial",
            "office",
            "warehouse",
        }
        if v not in valid_types:
            raise ValueError(
                f"Property type must be one of: {', '.join(sorted(valid_types))}"
            )
        return v

    @field_validator("listing_type")
    @classmethod
    def validate_listing_type(cls, v: str) -> str:
        """Validate listing type."""
        # Support both English and Spanish listing types (database uses Spanish)
        valid_types = {
            # Spanish (database values)
            "venta",
            "alquiler",
            "venta_alquiler",
            "traspaso",
            # English (for backwards compatibility)
            "sale",
            "rent",
            "both",
        }
        if v not in valid_types:
            raise ValueError(
                f"Listing type must be one of: {', '.join(sorted(valid_types))}"
            )
        return v

    @field_validator("address_province")
    @classmethod
    def validate_dominican_province(cls, v: str) -> str:
        """Validate Dominican province."""
        # Accept any province string - scraped data may have variations
        # like "Santo Domingo Este", "Santo Domingo Centro", etc.
        # Full strict validation would be done at create/update time if needed
        if not v or len(v.strip()) < 2:
            raise ValueError(
                "Province name is required and must be at least 2 characters"
            )
        return v.strip()

    @field_validator("condition")
    @classmethod
    def validate_condition(cls, v: Optional[str]) -> Optional[str]:
        """Validate property condition."""
        if v is None:
            return v
        # Support both English and Spanish conditions (database may have Spanish)
        valid_conditions = {
            # English
            "excellent",
            "very_good",
            "good",
            "fair",
            "needs_renovation",
            "new_construction",
            # Spanish
            "excelente",
            "muy_buena",
            "buena",
            "regular",
            "necesita_renovacion",
            "nueva_construccion",
            "nueva",
        }
        if v not in valid_conditions:
            raise ValueError(
                f"Condition must be one of: {', '.join(sorted(valid_conditions))}"
            )
        return v

    @field_validator("listing_type")
    @classmethod
    def validate_pricing_for_listing_type(cls, v, info):
        """Validate pricing requirements based on listing type."""
        # This is a simplified validation - in practice you might want more complex logic
        return v


class PropertyCreate(PropertyBase):
    """Schema for creating a property."""

    model_config = ConfigDict(validate_assignment=True)


class PropertyUpdate(BaseSchema):
    """Schema for updating a property."""

    # All fields optional for updates
    title: Optional[str] = Field(None, max_length=200, description="Property title")
    description: Optional[str] = Field(None, description="Property description")

    property_type: Optional[str] = Field(None, description="Property type")
    listing_type: Optional[str] = Field(None, description="Listing type")
    status: Optional[str] = Field(None, description="Property status")

    # Pricing
    price_sale: Optional[Decimal] = Field(None, ge=0, description="Sale price in DOP")
    price_rent_monthly: Optional[Decimal] = Field(
        None, ge=0, description="Monthly rent in DOP"
    )
    price_usd_sale: Optional[Decimal] = Field(
        None, ge=0, description="Sale price in USD"
    )
    price_usd_rent_monthly: Optional[Decimal] = Field(
        None, ge=0, description="Monthly rent in USD"
    )

    # Currency
    currency: Optional[str] = Field(
        None, max_length=3, description="Currency code (DOP or USD)"
    )

    # Property details
    bedrooms: Optional[int] = Field(None, ge=0, description="Number of bedrooms")
    bathrooms: Optional[Decimal] = Field(None, gt=0, description="Number of bathrooms")
    parking_spots: Optional[int] = Field(None, ge=0, description="Parking spots")

    # Areas
    area_total: Optional[Decimal] = Field(None, gt=0, description="Total area (m²)")
    area_built: Optional[Decimal] = Field(None, gt=0, description="Built area (m²)")
    area_land: Optional[Decimal] = Field(None, gt=0, description="Land area (m²)")

    # Location
    address_street: Optional[str] = Field(
        None, max_length=255, description="Street address"
    )
    address_sector: Optional[str] = Field(None, max_length=100, description="Sector")
    address_city: Optional[str] = Field(None, max_length=100, description="City")
    address_province: Optional[str] = Field(
        None, max_length=100, description="Province"
    )
    address_postal_code: Optional[str] = Field(
        None, max_length=10, description="Postal code"
    )

    latitude: Optional[float] = Field(None, ge=-90, le=90, description="Latitude")
    longitude: Optional[float] = Field(None, ge=-180, le=180, description="Longitude")

    # Features and amenities
    features: Optional[List[str]] = Field(None, description="Property features")
    amenities: Optional[List[str]] = Field(None, description="Amenities")

    # Additional details
    year_built: Optional[int] = Field(None, ge=1900, le=2030, description="Year built")
    condition: Optional[str] = Field(
        None, max_length=50, description="Property condition"
    )
    furnished: Optional[bool] = Field(None, description="Is furnished")
    pets_allowed: Optional[bool] = Field(None, description="Pets allowed")

    # Fees
    hoa_fee: Optional[Decimal] = Field(None, ge=0, description="HOA fee (DOP/month)")
    maintenance_fee: Optional[Decimal] = Field(
        None, ge=0, description="Maintenance fee (DOP/month)"
    )

    # Featured status
    featured: Optional[bool] = Field(None, description="Featured listing")

    # Use same validators as base
    _validate_property_type = PropertyBase.validate_property_type
    _validate_listing_type = PropertyBase.validate_listing_type
    _validate_dominican_province = PropertyBase.validate_dominican_province
    _validate_condition = PropertyBase.validate_condition


class PropertyResponse(PropertyBase, UUIDMixin, TimestampMixin):
    """Property response schema."""

    owner_id: UUID = Field(..., description="Property owner ID")
    status: str = Field(..., description="Property status")
    slug: Optional[str] = Field(None, description="URL slug")

    # Computed fields
    price_per_sqm_sale: Optional[Decimal] = Field(
        None, description="Price per m² (sale)"
    )
    price_per_sqm_rent: Optional[Decimal] = Field(
        None, description="Price per m² (rent)"
    )
    full_address: str = Field(..., description="Formatted address")

    # Engagement metrics
    views_count: int = Field(..., description="Number of views")
    favorites_count: int = Field(..., description="Number of favorites")
    featured: bool = Field(..., description="Featured listing")

    # Images
    images: List[PropertyImageResponse] = Field([], description="Property images")
    primary_image_url: Optional[str] = Field(None, description="Primary image URL")

    model_config = ConfigDict(from_attributes=True)


class PropertyListResponse(BaseSchema):
    """Simplified property response for list views."""

    id: UUID = Field(..., description="Property ID")
    title: str = Field(..., description="Property title")
    property_type: str = Field(..., description="Property type")
    listing_type: str = Field(..., description="Listing type")
    status: str = Field(..., description="Property status")

    # Key details
    price_sale: Optional[Decimal] = Field(None, description="Sale price in DOP")
    price_rent_monthly: Optional[Decimal] = Field(
        None, description="Monthly rent in DOP"
    )
    currency: Optional[str] = Field("DOP", description="Currency code (DOP or USD)")
    bedrooms: Optional[int] = Field(None, description="Number of bedrooms")
    bathrooms: Optional[Decimal] = Field(None, description="Number of bathrooms")
    area_total: Optional[Decimal] = Field(None, description="Total area (m²)")

    # Location
    address_city: str = Field(..., description="City")
    address_province: str = Field(..., description="Province")
    full_address: str = Field(..., description="Formatted address")

    # Media and engagement
    primary_image_url: Optional[str] = Field(None, description="Primary image URL")
    images_count: int = Field(0, description="Number of images")
    views_count: int = Field(0, description="Number of views")
    featured: bool = Field(False, description="Featured listing")

    # Timestamps
    created_at: str = Field(..., description="Creation timestamp")
    updated_at: str = Field(..., description="Last update timestamp")

    model_config = ConfigDict(from_attributes=True)


class PropertySearchFilters(PaginationParams):
    """Property search and filter parameters."""

    # Basic filters
    property_type: Optional[str] = Field(None, description="Property type filter")
    listing_type: Optional[str] = Field(None, description="Listing type filter")
    status: Optional[str] = Field(None, description="Status filter")

    # Location filters
    province: Optional[str] = Field(None, description="Province filter")
    city: Optional[str] = Field(None, description="City filter")
    sector: Optional[str] = Field(None, description="Sector filter")

    # Price filters
    min_price_sale: Optional[Decimal] = Field(
        None, ge=0, description="Minimum sale price"
    )
    max_price_sale: Optional[Decimal] = Field(
        None, ge=0, description="Maximum sale price"
    )
    min_price_rent: Optional[Decimal] = Field(
        None, ge=0, description="Minimum rent price"
    )
    max_price_rent: Optional[Decimal] = Field(
        None, ge=0, description="Maximum rent price"
    )

    # Property details filters
    min_bedrooms: Optional[int] = Field(None, ge=0, description="Minimum bedrooms")
    max_bedrooms: Optional[int] = Field(None, ge=0, description="Maximum bedrooms")
    min_bathrooms: Optional[Decimal] = Field(
        None, gt=0, description="Minimum bathrooms"
    )
    max_bathrooms: Optional[Decimal] = Field(
        None, gt=0, description="Maximum bathrooms"
    )

    # Area filters
    min_area: Optional[Decimal] = Field(None, gt=0, description="Minimum area (m²)")
    max_area: Optional[Decimal] = Field(None, gt=0, description="Maximum area (m²)")

    # Feature filters
    features: Optional[List[str]] = Field(None, description="Required features")
    amenities: Optional[List[str]] = Field(None, description="Required amenities")

    # Boolean filters
    furnished: Optional[bool] = Field(None, description="Furnished filter")
    pets_allowed: Optional[bool] = Field(None, description="Pets allowed filter")
    featured_only: Optional[bool] = Field(None, description="Featured properties only")

    # Search and sort
    search: Optional[str] = Field(None, description="Text search query")
    sort_by: Optional[str] = Field("created_at", description="Sort field")
    sort_order: Optional[str] = Field(
        "desc", pattern="^(asc|desc)$", description="Sort order"
    )

    # Geographic search
    near_lat: Optional[float] = Field(
        None, ge=-90, le=90, description="Latitude for proximity search"
    )
    near_lng: Optional[float] = Field(
        None, ge=-180, le=180, description="Longitude for proximity search"
    )
    radius_km: Optional[float] = Field(
        None, gt=0, le=100, description="Search radius in km"
    )

    @field_validator("sort_by")
    @classmethod
    def validate_sort_by(cls, v: str) -> str:
        """Validate sort field."""
        valid_fields = {
            "created_at",
            "updated_at",
            "title",
            "price_sale",
            "price_rent_monthly",
            "bedrooms",
            "bathrooms",
            "area_total",
            "views_count",
            "favorites_count",
        }
        if v not in valid_fields:
            raise ValueError(f"Sort field must be one of: {', '.join(valid_fields)}")
        return v
