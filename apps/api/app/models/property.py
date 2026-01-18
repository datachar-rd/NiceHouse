"""Property related models."""

import enum
from decimal import Decimal
from typing import List, Optional

from geoalchemy2 import Geometry
from sqlalchemy import (
    DECIMAL,
    Boolean,
    CheckConstraint,
    Column,
    Enum,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import ARRAY, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import BaseModelWithSoftDelete, BaseModelWithSoftDeleteTimestampOnly


class PropertyType(enum.Enum):
    """Property types - names must match database enum values exactly."""

    casa = "casa"
    apartamento = "apartamento"
    villa = "villa"
    penthouse = "penthouse"
    estudio = "estudio"
    duplex = "duplex"
    triplex = "triplex"
    townhouse = "townhouse"
    solar = "solar"
    edificio = "edificio"
    oficina = "oficina"
    local_comercial = "local_comercial"
    bodega = "bodega"
    hotel = "hotel"
    resort = "resort"


class PropertyStatus(enum.Enum):
    """Property listing status - names must match database enum values exactly."""

    disponible = "disponible"  # Available
    vendido = "vendido"  # Sold
    alquilado = "alquilado"  # Rented
    reservado = "reservado"  # Reserved
    en_proceso = "en_proceso"  # In process
    retirado = "retirado"  # Withdrawn
    mantenimiento = "mantenimiento"  # Under maintenance


class TransactionType(enum.Enum):
    """Transaction type - for sale or rent. Matches database 'transaction_type' enum."""

    venta = "venta"  # Sale
    alquiler = "alquiler"  # Rent
    venta_alquiler = "venta_alquiler"  # Both
    traspaso = "traspaso"  # Transfer


class Property(BaseModelWithSoftDelete):
    """Property model with Dominican-specific features."""

    __tablename__ = "properties"

    # Basic information
    title: Mapped[str] = mapped_column(
        String(200), nullable=False, index=True, comment="Property title"
    )
    description: Mapped[Optional[str]] = mapped_column(
        Text, nullable=True, comment="Property description"
    )

    # Property type and status - use existing database enum type names
    property_type: Mapped[PropertyType] = mapped_column(
        Enum(PropertyType, name="property_type", create_type=False),
        nullable=False,
        index=True,
        comment="Type of property",
    )
    transaction_type: Mapped[TransactionType] = mapped_column(
        Enum(TransactionType, name="transaction_type", create_type=False),
        nullable=False,
        index=True,
        comment="Transaction type (sale/rent/both)",
    )
    status: Mapped[PropertyStatus] = mapped_column(
        Enum(PropertyStatus, name="property_status", create_type=False),
        nullable=False,
        default=PropertyStatus.disponible,
        index=True,
        comment="Property listing status",
    )

    # Owner relationship
    owner_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="Property owner",
    )

    # Pricing - mapped to actual database columns
    price_sale: Mapped[Optional[int]] = mapped_column(
        "price", Integer, nullable=True, index=True, comment="Sale price"
    )
    price_rent_monthly: Mapped[Optional[int]] = mapped_column(
        "monthly_rent", Integer, nullable=True, index=True, comment="Monthly rent price"
    )
    currency: Mapped[Optional[str]] = mapped_column(
        String(3), nullable=True, default="DOP", comment="Currency code"
    )

    # Property details
    bedrooms: Mapped[Optional[int]] = mapped_column(
        Integer, nullable=True, index=True, comment="Number of bedrooms"
    )
    bathrooms: Mapped[Optional[Decimal]] = mapped_column(
        DECIMAL(3, 1),
        nullable=True,
        index=True,
        comment="Number of bathrooms (allows .5)",
    )
    parking_spots: Mapped[Optional[int]] = mapped_column(
        "parking_spaces",
        Integer,
        nullable=True,
        default=0,
        comment="Number of parking spots",
    )

    # Area measurements (in square meters) - mapped to actual database columns
    area_total: Mapped[Optional[int]] = mapped_column(
        "total_area",
        Integer,
        nullable=True,
        index=True,
        comment="Total area in square meters",
    )
    area_built: Mapped[Optional[int]] = mapped_column(
        "built_area", Integer, nullable=True, comment="Built area in square meters"
    )
    area_land: Mapped[Optional[int]] = mapped_column(
        "lot_area", Integer, nullable=True, comment="Land area in square meters"
    )

    # Location - mapped to actual database columns
    address_street: Mapped[Optional[str]] = mapped_column(
        "address", String(255), nullable=True, comment="Street address"
    )
    address_sector: Mapped[Optional[str]] = mapped_column(
        "neighborhood",
        String(100),
        nullable=True,
        index=True,
        comment="Sector/Neighborhood",
    )
    address_city: Mapped[Optional[str]] = mapped_column(
        "city", String(100), nullable=True, index=True, comment="City/Municipality"
    )
    address_province: Mapped[Optional[str]] = mapped_column(
        "province", String(100), nullable=True, index=True, comment="Province"
    )
    address_postal_code: Mapped[Optional[str]] = mapped_column(
        "postal_code", String(10), nullable=True, comment="Postal code"
    )

    # Geographic coordinates (using PostGIS)
    location: Mapped[Optional[str]] = mapped_column(
        Geometry("POINT", srid=4326),
        nullable=True,
        index=True,
        comment="Geographic location (lat, lng)",
    )
    # Property condition and age
    year_built: Mapped[Optional[int]] = mapped_column(
        Integer, nullable=True, comment="Year property was built"
    )
    condition: Mapped[Optional[str]] = mapped_column(
        String(50), nullable=True, comment="Property condition"
    )

    # Additional details - mapped to actual database columns
    # Note: DB has NOT NULL constraint, so we provide a default
    furnished: Mapped[bool] = mapped_column(
        "is_furnished",
        Boolean,
        nullable=False,
        default=False,
        comment="Is property furnished",
    )

    # HOA fee - mapped to actual database column
    hoa_fee: Mapped[Optional[int]] = mapped_column(
        Integer, nullable=True, comment="Monthly HOA fee"
    )

    # Listing metadata - mapped to actual database columns
    featured: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, comment="Is this a featured listing"
    )
    views_count: Mapped[int] = mapped_column(
        "view_count", Integer, nullable=False, default=0, comment="Number of views"
    )
    favorites_count: Mapped[int] = mapped_column(
        "favorite_count",
        Integer,
        nullable=False,
        default=0,
        comment="Number of times favorited",
    )

    # SEO fields
    slug: Mapped[Optional[str]] = mapped_column(
        String(300), nullable=True, unique=True, index=True, comment="URL slug for SEO"
    )
    meta_title: Mapped[Optional[str]] = mapped_column(
        String(200), nullable=True, comment="SEO meta title"
    )
    meta_description: Mapped[Optional[str]] = mapped_column(
        Text, nullable=True, comment="SEO meta description"
    )

    # Relationships
    owner: Mapped["User"] = relationship("User", back_populates="properties")
    images: Mapped[List["PropertyImage"]] = relationship(
        "PropertyImage", back_populates="property", cascade="all, delete-orphan"
    )
    investment_cache: Mapped[Optional["PropertyInvestmentCache"]] = relationship(
        "PropertyInvestmentCache",
        back_populates="property",
        uselist=False,
        cascade="all, delete-orphan",
    )

    # Table args - constraints and indexes are managed at database level
    __table_args__ = (
        # Constraints removed as column names differ between model and database
        # Database has: price, monthly_rent (not price_sale, price_rent_monthly)
        {"extend_existing": True},
    )

    @property
    def price_per_sqm_sale(self) -> Optional[Decimal]:
        """Calculate price per square meter for sale."""
        if self.price_sale and self.area_total and self.area_total > 0:
            return self.price_sale / self.area_total
        return None

    @property
    def price_per_sqm_rent(self) -> Optional[Decimal]:
        """Calculate monthly rent per square meter."""
        if self.price_rent_monthly and self.area_total and self.area_total > 0:
            return self.price_rent_monthly / self.area_total
        return None

    @property
    def full_address(self) -> str:
        """Get formatted full address."""
        parts = [self.address_street]
        if self.address_sector:
            parts.append(self.address_sector)
        parts.extend([self.address_city, self.address_province])
        return ", ".join(parts)

    @property
    def is_available(self) -> bool:
        """Check if property is available for viewing/contact."""
        return self.status == PropertyStatus.disponible

    @property
    def primary_image_url(self) -> Optional[str]:
        """Get primary image URL."""
        primary_images = [
            img for img in self.images if img.is_primary and not img.is_deleted
        ]
        if primary_images:
            img = primary_images[0]
            return img.large_url or img.medium_url or img.original_url
        return None


class PropertyImage(BaseModelWithSoftDeleteTimestampOnly):
    """Property images with metadata - matches RDS schema (uses deleted_at only, no is_deleted column)."""

    __tablename__ = "property_images"

    # Property relationship
    property_id: Mapped[UUID] = mapped_column(
        ForeignKey("properties.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="Property reference",
    )

    # File information
    filename: Mapped[str] = mapped_column(
        String(255), nullable=False, comment="Stored filename"
    )
    original_filename: Mapped[Optional[str]] = mapped_column(
        String(255), nullable=True, comment="Original upload filename"
    )
    file_path: Mapped[Optional[str]] = mapped_column(
        String(500), nullable=True, comment="File path in storage"
    )
    file_size: Mapped[Optional[int]] = mapped_column(
        Integer, nullable=True, comment="File size in bytes"
    )
    mime_type: Mapped[Optional[str]] = mapped_column(
        String(100), nullable=True, comment="MIME type"
    )

    # Image dimensions
    width: Mapped[Optional[int]] = mapped_column(
        Integer, nullable=True, comment="Image width in pixels"
    )
    height: Mapped[Optional[int]] = mapped_column(
        Integer, nullable=True, comment="Image height in pixels"
    )

    # Image URLs for different sizes
    thumbnail_url: Mapped[Optional[str]] = mapped_column(
        String(500), nullable=True, comment="Thumbnail URL"
    )
    small_url: Mapped[Optional[str]] = mapped_column(
        String(500), nullable=True, comment="Small image URL"
    )
    medium_url: Mapped[Optional[str]] = mapped_column(
        String(500), nullable=True, comment="Medium image URL"
    )
    large_url: Mapped[Optional[str]] = mapped_column(
        String(500), nullable=True, comment="Large image URL"
    )
    original_url: Mapped[Optional[str]] = mapped_column(
        String(500), nullable=True, comment="Original image URL"
    )

    # Display properties
    is_primary: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, comment="Is this the primary image"
    )
    sort_order: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, comment="Display order (0 = first)"
    )

    # Image description
    title: Mapped[Optional[str]] = mapped_column(
        String(200), nullable=True, comment="Image title/caption"
    )
    alt_text: Mapped[Optional[str]] = mapped_column(
        String(255), nullable=True, comment="Alt text for accessibility"
    )

    # Relationships
    property: Mapped["Property"] = relationship("Property", back_populates="images")

    # Table args - constraints exist in database, just extend existing
    __table_args__ = ({"extend_existing": True},)
