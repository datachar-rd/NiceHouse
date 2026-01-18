"""Geography models for Dominican Republic."""

import enum
from datetime import date, datetime
from decimal import Decimal
from typing import List, Optional

from geoalchemy2 import Geography, Geometry
from sqlalchemy import (
    DECIMAL,
    BigInteger,
    Boolean,
    CheckConstraint,
    Column,
    Date,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
)
from sqlalchemy.dialects.postgresql import ARRAY, JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import BaseModel


class EconomicLevel(enum.Enum):
    """Economic development levels."""

    HIGH = "high"
    MEDIUM_HIGH = "medium-high"
    MEDIUM = "medium"
    MEDIUM_LOW = "medium-low"
    LOW = "low"


class MarketActivity(enum.Enum):
    """Real estate market activity levels."""

    VERY_ACTIVE = "very_active"
    ACTIVE = "active"
    MODERATE = "moderate"
    SLOW = "slow"
    MINIMAL = "minimal"


class DevelopmentLevel(enum.Enum):
    """Development stage levels."""

    VERY_HIGH = "very_high"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    VERY_LOW = "very_low"


class SocioeconomicLevel(enum.Enum):
    """Socioeconomic classification levels."""

    ALTO = "alto"
    MEDIO_ALTO = "medio_alto"
    MEDIO = "medio"
    MEDIO_BAJO = "medio_bajo"
    BAJO = "bajo"


class DominicanProvince(BaseModel):
    """Dominican Republic provinces with geographic and market data."""

    __tablename__ = "dominican_provinces"

    # Basic information
    code: Mapped[str] = mapped_column(
        String(2),
        nullable=False,
        unique=True,
        index=True,
        comment="ISO 3166-2:DO province codes",
    )
    name: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        unique=True,
        index=True,
        comment="Official province name",
    )
    name_normalized: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        index=True,
        comment="Normalized name for search (lowercase, no accents)",
    )
    capital: Mapped[str] = mapped_column(
        String(50), nullable=False, comment="Province capital city"
    )
    region: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        index=True,
        comment="Geographic region (Norte, Sur, Este, Oeste, Central)",
    )

    # Geographic data
    area_km2: Mapped[Optional[Decimal]] = mapped_column(
        DECIMAL(8, 2), nullable=True, comment="Area in square kilometers"
    )
    population: Mapped[Optional[int]] = mapped_column(
        Integer, nullable=True, comment="Latest census population"
    )
    population_year: Mapped[Optional[int]] = mapped_column(
        Integer, nullable=True, comment="Year of population data"
    )

    # Geographic boundaries and center
    boundary: Mapped[Optional[str]] = mapped_column(
        Geometry("POLYGON", srid=4326),
        nullable=True,
        index=True,
        comment="Province boundary polygon",
    )
    center_point: Mapped[str] = mapped_column(
        Geometry("POINT", srid=4326),
        nullable=False,
        index=True,
        comment="Geographic center point",
    )
    bbox_north: Mapped[Optional[Decimal]] = mapped_column(
        DECIMAL(10, 6), nullable=True, comment="Bounding box north coordinate"
    )
    bbox_south: Mapped[Optional[Decimal]] = mapped_column(
        DECIMAL(10, 6), nullable=True, comment="Bounding box south coordinate"
    )
    bbox_east: Mapped[Optional[Decimal]] = mapped_column(
        DECIMAL(10, 6), nullable=True, comment="Bounding box east coordinate"
    )
    bbox_west: Mapped[Optional[Decimal]] = mapped_column(
        DECIMAL(10, 6), nullable=True, comment="Bounding box west coordinate"
    )

    # Economic and real estate context
    economic_level: Mapped[Optional[EconomicLevel]] = mapped_column(
        Enum(EconomicLevel),
        nullable=True,
        index=True,
        comment="Economic development level",
    )
    tourism_level: Mapped[Optional[str]] = mapped_column(
        String(15), nullable=True, comment="Tourism development level"
    )
    avg_property_price_dop: Mapped[Optional[int]] = mapped_column(
        BigInteger, nullable=True, comment="Average property price in DOP"
    )
    price_per_m2_dop: Mapped[Optional[int]] = mapped_column(
        Integer, nullable=True, comment="Average price per square meter in DOP"
    )
    market_activity: Mapped[Optional[MarketActivity]] = mapped_column(
        Enum(MarketActivity),
        nullable=True,
        index=True,
        comment="Real estate market activity level",
    )

    # Infrastructure and connectivity
    has_airport: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        comment="Has international or domestic airport",
    )
    has_seaport: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, comment="Has commercial seaport"
    )
    main_highways: Mapped[Optional[List[str]]] = mapped_column(
        ARRAY(String(10)), nullable=True, comment="Main highway connections"
    )
    distance_to_capital_km: Mapped[Optional[int]] = mapped_column(
        Integer, nullable=True, comment="Distance to Santo Domingo in kilometers"
    )
    internet_coverage: Mapped[Optional[str]] = mapped_column(
        String(10), nullable=True, comment="Internet coverage quality"
    )
    electricity_reliability: Mapped[Optional[str]] = mapped_column(
        String(10), nullable=True, comment="Electricity reliability level"
    )

    # Metadata
    coordinates_verified: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, comment="Coordinates accuracy verified"
    )
    data_source: Mapped[Optional[str]] = mapped_column(
        String(50), nullable=True, comment="Source of geographic data"
    )
    last_updated: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True, comment="Last data update timestamp"
    )
    extra_metadata: Mapped[Optional[dict]] = mapped_column(
        JSONB, nullable=True, comment="Additional metadata in JSON format"
    )

    # Relationships
    municipalities: Mapped[List["DominicanMunicipality"]] = relationship(
        "DominicanMunicipality", back_populates="province", cascade="all, delete-orphan"
    )


class DominicanMunicipality(BaseModel):
    """Dominican Republic municipalities with detailed information."""

    __tablename__ = "dominican_municipalities"

    # Basic information
    province_id: Mapped[int] = mapped_column(
        ForeignKey("dominican_provinces.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="Province reference",
    )
    code: Mapped[str] = mapped_column(
        String(5), nullable=False, unique=True, index=True, comment="Municipal code"
    )
    name: Mapped[str] = mapped_column(
        String(50), nullable=False, index=True, comment="Municipality name"
    )
    name_normalized: Mapped[str] = mapped_column(
        String(50), nullable=False, index=True, comment="Normalized name for search"
    )
    municipality_type: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        index=True,
        comment="Municipality type (municipality, district, municipal_district)",
    )
    is_capital: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        index=True,
        comment="Is province capital",
    )

    # Geographic information
    center_point: Mapped[str] = mapped_column(
        Geometry("POINT", srid=4326),
        nullable=False,
        index=True,
        comment="Geographic center point",
    )
    boundary: Mapped[Optional[str]] = mapped_column(
        Geometry("POLYGON", srid=4326),
        nullable=True,
        index=True,
        comment="Municipality boundary",
    )
    area_km2: Mapped[Optional[Decimal]] = mapped_column(
        DECIMAL(8, 2), nullable=True, comment="Area in square kilometers"
    )
    altitude_m: Mapped[Optional[int]] = mapped_column(
        Integer, nullable=True, comment="Altitude in meters above sea level"
    )
    coastal: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, comment="Located on the coast"
    )
    mountainous: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, comment="Mountainous terrain"
    )

    # Demographics
    population: Mapped[Optional[int]] = mapped_column(
        Integer, nullable=True, comment="Population count"
    )
    population_year: Mapped[Optional[int]] = mapped_column(
        Integer, nullable=True, comment="Year of population data"
    )
    population_density: Mapped[Optional[Decimal]] = mapped_column(
        DECIMAL(10, 2), nullable=True, comment="Population density per km2"
    )
    urban_percentage: Mapped[Optional[Decimal]] = mapped_column(
        DECIMAL(5, 2), nullable=True, comment="Percentage of urban vs rural population"
    )

    # Economic indicators
    economic_activity: Mapped[Optional[str]] = mapped_column(
        String(20), nullable=True, comment="Primary economic activity"
    )
    development_level: Mapped[Optional[DevelopmentLevel]] = mapped_column(
        Enum(DevelopmentLevel),
        nullable=True,
        index=True,
        comment="Overall development level",
    )
    avg_property_price_dop: Mapped[Optional[int]] = mapped_column(
        BigInteger, nullable=True, comment="Average property price in DOP"
    )
    price_per_m2_dop: Mapped[Optional[int]] = mapped_column(
        Integer, nullable=True, comment="Average price per m2 in DOP"
    )
    rental_market: Mapped[Optional[str]] = mapped_column(
        String(15), nullable=True, comment="Rental market activity level"
    )

    # Infrastructure
    has_hospital: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        comment="Has hospital or major medical facility",
    )
    has_university: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        comment="Has university or higher education",
    )
    has_shopping_center: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, comment="Has shopping center or mall"
    )
    has_bank_branch: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, comment="Has bank branches"
    )
    public_transport: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, comment="Has public transportation"
    )
    taxi_uber_available: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        comment="Taxi and ride-sharing services available",
    )

    # Real estate context
    popular_for_expats: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        index=True,
        comment="Popular with expat residents",
    )
    vacation_rental_market: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, comment="Active vacation rental market"
    )
    investment_potential: Mapped[Optional[str]] = mapped_column(
        String(10), nullable=True, index=True, comment="Investment potential rating"
    )
    safety_level: Mapped[Optional[str]] = mapped_column(
        String(10), nullable=True, comment="Safety level assessment"
    )

    # Additional metadata
    timezone: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="America/Santo_Domingo",
        comment="Timezone identifier",
    )
    postal_codes: Mapped[Optional[List[str]]] = mapped_column(
        ARRAY(String(10)), nullable=True, comment="Postal codes used in municipality"
    )
    area_codes: Mapped[Optional[List[str]]] = mapped_column(
        ARRAY(String(3)), nullable=True, comment="Phone area codes"
    )
    coordinates_verified: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, comment="Coordinates accuracy verified"
    )
    extra_metadata: Mapped[Optional[dict]] = mapped_column(
        JSONB, nullable=True, comment="Additional metadata"
    )

    # Relationships
    province: Mapped[DominicanProvince] = relationship(
        "DominicanProvince", back_populates="municipalities"
    )
    sectors: Mapped[List["PopularSector"]] = relationship(
        "PopularSector", back_populates="municipality", cascade="all, delete-orphan"
    )


class PopularSector(BaseModel):
    """Popular neighborhoods and sectors in Dominican Republic."""

    __tablename__ = "popular_sectors"

    # Basic information
    municipality_id: Mapped[int] = mapped_column(
        ForeignKey("dominican_municipalities.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="Municipality reference",
    )
    name: Mapped[str] = mapped_column(
        String(100), nullable=False, index=True, comment="Sector name"
    )
    name_normalized: Mapped[str] = mapped_column(
        String(100), nullable=False, index=True, comment="Normalized name for search"
    )
    sector_type: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        index=True,
        comment="Sector type (residencial, comercial, industrial, mixto, turistico)",
    )
    aliases: Mapped[Optional[List[str]]] = mapped_column(
        ARRAY(String(50)), nullable=True, comment="Alternative names and aliases"
    )

    # Geographic information
    center_point: Mapped[str] = mapped_column(
        Geometry("POINT", srid=4326),
        nullable=False,
        index=True,
        comment="Geographic center point",
    )
    boundary: Mapped[Optional[str]] = mapped_column(
        Geometry("POLYGON", srid=4326),
        nullable=True,
        index=True,
        comment="Sector boundary polygon",
    )
    approximate_area_km2: Mapped[Optional[Decimal]] = mapped_column(
        DECIMAL(6, 3), nullable=True, comment="Approximate area in square kilometers"
    )

    # Characteristics and classification
    socioeconomic_level: Mapped[SocioeconomicLevel] = mapped_column(
        Enum(SocioeconomicLevel),
        nullable=False,
        index=True,
        comment="Socioeconomic classification",
    )
    property_type_focus: Mapped[Optional[str]] = mapped_column(
        String(20), nullable=True, comment="Primary property type focus"
    )
    development_stage: Mapped[str] = mapped_column(
        String(15),
        nullable=False,
        index=True,
        comment="Development stage (established, developing, emerging, planned)",
    )
    popularity_score: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=50,
        index=True,
        comment="Popularity score (1-100)",
    )

    # Real estate market data
    avg_property_price_dop: Mapped[Optional[int]] = mapped_column(
        BigInteger, nullable=True, comment="Average property price in DOP"
    )
    price_per_m2_dop: Mapped[Optional[int]] = mapped_column(
        Integer, nullable=True, comment="Average price per m2 in DOP"
    )
    price_trend: Mapped[Optional[str]] = mapped_column(
        String(10), nullable=True, comment="Price trend (rising, stable, falling)"
    )
    market_activity: Mapped[str] = mapped_column(
        String(15),
        nullable=False,
        default="moderate",
        index=True,
        comment="Market activity level",
    )
    rental_yield_percent: Mapped[Optional[Decimal]] = mapped_column(
        DECIMAL(5, 2), nullable=True, comment="Average rental yield percentage"
    )
    vacation_rental_popular: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, comment="Popular for vacation rentals"
    )

    # Infrastructure and amenities
    public_transport_access: Mapped[str] = mapped_column(
        String(10),
        nullable=False,
        default="fair",
        comment="Public transport access quality",
    )
    road_quality: Mapped[str] = mapped_column(
        String(10), nullable=False, default="fair", comment="Road quality assessment"
    )
    parking_availability: Mapped[str] = mapped_column(
        String(10), nullable=False, default="fair", comment="Parking availability"
    )
    walkability_score: Mapped[Optional[int]] = mapped_column(
        Integer, nullable=True, comment="Walkability score (1-100)"
    )
    safety_score: Mapped[Optional[int]] = mapped_column(
        Integer, nullable=True, comment="Safety score (1-100)"
    )
    noise_level: Mapped[Optional[str]] = mapped_column(
        String(10), nullable=True, comment="Noise level assessment"
    )

    # Nearby amenities (within 1km)
    schools_nearby: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, comment="Schools within 1km"
    )
    hospitals_nearby: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, comment="Hospitals within 1km"
    )
    shopping_nearby: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, comment="Shopping centers within 1km"
    )
    restaurants_nearby: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, comment="Restaurants within 1km"
    )
    banks_nearby: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, comment="Banks within 1km"
    )
    parks_nearby: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, comment="Parks within 1km"
    )
    beach_nearby: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, comment="Beach within 1km"
    )
    nightlife_nearby: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, comment="Nightlife venues within 1km"
    )

    # Target demographics
    popular_with_families: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, comment="Popular with families"
    )
    popular_with_young_professionals: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        comment="Popular with young professionals",
    )
    popular_with_retirees: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, comment="Popular with retirees"
    )
    popular_with_expats: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        index=True,
        comment="Popular with expats",
    )
    popular_with_investors: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        index=True,
        comment="Popular with investors",
    )

    # Business and investment context
    commercial_activity: Mapped[str] = mapped_column(
        String(15),
        nullable=False,
        default="moderate",
        comment="Commercial activity level",
    )
    business_friendly: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, comment="Business-friendly environment"
    )
    growth_potential: Mapped[str] = mapped_column(
        String(10),
        nullable=False,
        default="medium",
        comment="Growth potential assessment",
    )
    gentrification_stage: Mapped[Optional[str]] = mapped_column(
        String(15), nullable=True, comment="Gentrification stage"
    )

    # Special characteristics
    gated_communities: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, comment="Has gated communities"
    )
    luxury_developments: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, comment="Has luxury developments"
    )
    historic_area: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, comment="Historic area designation"
    )
    tourist_area: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, comment="Tourist area designation"
    )
    business_district: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, comment="Business district"
    )
    university_area: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, comment="University area"
    )
    industrial_area: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, comment="Industrial area"
    )

    # Additional metadata
    featured: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        index=True,
        comment="Featured in search and marketing",
    )
    search_keywords: Mapped[Optional[List[str]]] = mapped_column(
        ARRAY(String(30)), nullable=True, comment="Additional search keywords"
    )
    description: Mapped[Optional[str]] = mapped_column(
        Text, nullable=True, comment="Marketing description"
    )
    coordinates_verified: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, comment="Coordinates accuracy verified"
    )
    data_last_updated: Mapped[Optional[date]] = mapped_column(
        Date, nullable=True, comment="Last data update date"
    )
    extra_metadata: Mapped[Optional[dict]] = mapped_column(
        JSONB, nullable=True, comment="Additional metadata"
    )

    # Relationships
    municipality: Mapped[DominicanMunicipality] = relationship(
        "DominicanMunicipality", back_populates="sectors"
    )


class PointOfInterest(BaseModel):
    """Points of interest in Dominican Republic for proximity searches."""

    __tablename__ = "points_of_interest"

    # Basic information
    name: Mapped[str] = mapped_column(
        String(100), nullable=False, index=True, comment="POI name"
    )
    name_normalized: Mapped[str] = mapped_column(
        String(100), nullable=False, index=True, comment="Normalized name for search"
    )
    category: Mapped[str] = mapped_column(
        String(30), nullable=False, index=True, comment="POI category"
    )
    subcategory: Mapped[Optional[str]] = mapped_column(
        String(30), nullable=True, index=True, comment="POI subcategory"
    )

    # Location
    location: Mapped[str] = mapped_column(
        Geometry("POINT", srid=4326),
        nullable=False,
        index=True,
        comment="Geographic location",
    )
    address: Mapped[Optional[str]] = mapped_column(
        String(255), nullable=True, comment="Street address"
    )
    municipality_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("dominican_municipalities.id"),
        nullable=True,
        index=True,
        comment="Municipality reference",
    )

    # POI details
    importance_level: Mapped[int] = mapped_column(
        Integer, nullable=False, default=50, comment="Importance level (1-100)"
    )
    radius_meters: Mapped[Optional[int]] = mapped_column(
        Integer,
        nullable=True,
        comment="Effective radius in meters for proximity searches",
    )

    # Operational information
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        comment="Is POI currently active/operational",
    )
    operating_hours: Mapped[Optional[dict]] = mapped_column(
        JSONB, nullable=True, comment="Operating hours in JSON format"
    )
    seasonal_operation: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        comment="Has seasonal operation patterns",
    )

    # Contact and web presence
    phone: Mapped[Optional[str]] = mapped_column(
        String(20), nullable=True, comment="Contact phone number"
    )
    website: Mapped[Optional[str]] = mapped_column(
        String(255), nullable=True, comment="Website URL"
    )
    social_media: Mapped[Optional[dict]] = mapped_column(
        JSONB, nullable=True, comment="Social media links"
    )

    # Search and classification
    tags: Mapped[Optional[List[str]]] = mapped_column(
        ARRAY(String(30)), nullable=True, comment="Search tags"
    )
    featured: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, index=True, comment="Featured POI"
    )
    tourist_attraction: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, comment="Is tourist attraction"
    )
    expat_relevant: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, comment="Relevant for expat community"
    )

    # Metadata
    description: Mapped[Optional[str]] = mapped_column(
        Text, nullable=True, comment="Description"
    )
    image_url: Mapped[Optional[str]] = mapped_column(
        String(500), nullable=True, comment="Representative image URL"
    )
    data_source: Mapped[Optional[str]] = mapped_column(
        String(50), nullable=True, comment="Data source"
    )
    coordinates_verified: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, comment="Coordinates accuracy verified"
    )
    extra_metadata: Mapped[Optional[dict]] = mapped_column(
        JSONB, nullable=True, comment="Additional metadata"
    )

    # Relationships
    municipality: Mapped[Optional[DominicanMunicipality]] = relationship(
        "DominicanMunicipality"
    )
