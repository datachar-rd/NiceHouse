"""Property service for business logic operations."""

import logging
from decimal import Decimal
from typing import Any, Dict, List, Optional, Tuple
from uuid import UUID

from geoalchemy2.functions import ST_DWithin, ST_GeogFromText
from sqlalchemy import and_, func, or_, select, text, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from ..models import Property, PropertyImage, PropertyStatus, PropertyType, User
from ..models.property import TransactionType
from ..schemas.property import (
    PropertyCreate,
    PropertyListResponse,
    PropertyResponse,
    PropertySearchFilters,
    PropertyUpdate,
)
from ..utils.exceptions import (
    AuthorizationError,
    PropertyNotFoundError,
    ServiceError,
    ValidationError,
)

logger = logging.getLogger(__name__)


class PropertyService:
    """Service for property-related operations."""

    async def create_property(
        self, db: AsyncSession, property_data: PropertyCreate, owner_id: UUID
    ) -> Property:
        """
        Create a new property.

        Args:
            db: Database session
            property_data: Property creation data
            owner_id: Property owner ID

        Returns:
            Created property
        """
        try:
            # Create location from coordinates
            location = None
            if property_data.latitude and property_data.longitude:
                location_wkt = (
                    f"POINT({property_data.longitude} {property_data.latitude})"
                )
                location = location_wkt

            # Create property - exclude fields that don't exist in the model
            # Schema has extra fields for API convenience that don't map to model columns
            property_dict = property_data.model_dump(
                exclude={
                    "latitude",
                    "longitude",
                    "price_usd_sale",
                    "price_usd_rent_monthly",
                    "features",
                    "amenities",
                    "pets_allowed",
                    "maintenance_fee",
                }
            )

            # Map listing_type to transaction_type (schema uses listing_type, model uses transaction_type)
            if "listing_type" in property_dict:
                property_dict["transaction_type"] = property_dict.pop("listing_type")

            # Handle furnished field - DB has NOT NULL constraint, default to False
            if property_dict.get("furnished") is None:
                property_dict["furnished"] = False

            # Build property kwargs
            property_kwargs = {
                **property_dict,
                "owner_id": owner_id,
                "status": PropertyStatus.disponible,
                "slug": await self._generate_slug(property_data.title),
            }

            # Only add location if coordinates are provided
            if location is not None:
                property_kwargs["location"] = location

            property_obj = Property(**property_kwargs)

            db.add(property_obj)
            await db.flush()  # Flush to get the ID without committing

            # Store the ID before commit (it's still bound to session during flush)
            property_id = property_obj.id

            await db.commit()

            # Reload the property from DB to get all computed fields
            result = await db.execute(
                select(Property)
                .where(Property.id == property_id)
                .options(selectinload(Property.images))
            )
            created_property = result.scalar_one()

            logger.info(f"Created property {created_property.id} for owner {owner_id}")
            return created_property

        except Exception as e:
            logger.error(f"Error creating property: {e}")
            await db.rollback()
            raise ServiceError(f"Failed to create property: {str(e)}")

    async def get_property_by_id(
        self,
        db: AsyncSession,
        property_id: UUID,
        include_images: bool = True,
        include_owner: bool = False,
    ) -> Optional[Property]:
        """
        Get property by ID.

        Args:
            db: Database session
            property_id: Property ID
            include_images: Whether to include images
            include_owner: Whether to include owner info

        Returns:
            Property if found, None otherwise
        """
        try:
            query = select(Property).where(
                Property.id == property_id, Property.is_deleted == False
            )

            # Add joins based on options
            if include_images:
                query = query.options(selectinload(Property.images))
            if include_owner:
                query = query.options(selectinload(Property.owner))

            result = await db.execute(query)
            return result.scalar_one_or_none()

        except Exception as e:
            logger.error(f"Error getting property {property_id}: {e}")
            raise ServiceError(f"Failed to get property: {str(e)}")

    async def get_property_by_slug(
        self, db: AsyncSession, slug: str, include_images: bool = True
    ) -> Optional[Property]:
        """
        Get property by slug.

        Args:
            db: Database session
            slug: Property slug
            include_images: Whether to include images

        Returns:
            Property if found, None otherwise
        """
        try:
            query = select(Property).where(
                Property.slug == slug,
                Property.is_deleted == False,
                Property.status == PropertyStatus.disponible,
            )

            if include_images:
                query = query.options(selectinload(Property.images))

            result = await db.execute(query)
            return result.scalar_one_or_none()

        except Exception as e:
            logger.error(f"Error getting property by slug {slug}: {e}")
            raise ServiceError(f"Failed to get property: {str(e)}")

    async def update_property(
        self,
        db: AsyncSession,
        property_id: UUID,
        property_data: PropertyUpdate,
        user_id: UUID,
    ) -> Property:
        """
        Update property.

        Args:
            db: Database session
            property_id: Property ID
            property_data: Update data
            user_id: User making the update

        Returns:
            Updated property
        """
        try:
            property_obj = await self.get_property_by_id(db, property_id)
            if not property_obj:
                raise PropertyNotFoundError(f"Property {property_id} not found")

            # Check authorization
            if not await self._can_modify_property(db, property_obj, user_id):
                raise AuthorizationError(
                    "Insufficient permissions to modify this property"
                )

            # Update fields
            update_data = property_data.model_dump(exclude_unset=True)

            # Handle coordinates separately
            if "latitude" in update_data and "longitude" in update_data:
                lat, lng = update_data.pop("latitude"), update_data.pop("longitude")
                if lat and lng:
                    location_wkt = f"POINT({lng} {lat})"
                    property_obj.location = location_wkt
                else:
                    property_obj.location = None

            # Update other fields
            for field, value in update_data.items():
                if hasattr(property_obj, field):
                    setattr(property_obj, field, value)

            # Update slug if title changed
            if "title" in update_data:
                property_obj.slug = await self._generate_slug(update_data["title"])

            await db.commit()
            await db.refresh(property_obj)

            logger.info(f"Updated property {property_id}")
            return property_obj

        except (PropertyNotFoundError, AuthorizationError):
            raise
        except Exception as e:
            logger.error(f"Error updating property {property_id}: {e}")
            await db.rollback()
            raise ServiceError(f"Failed to update property: {str(e)}")

    async def delete_property(
        self, db: AsyncSession, property_id: UUID, user_id: UUID
    ) -> bool:
        """
        Soft delete property.

        Args:
            db: Database session
            property_id: Property ID
            user_id: User making the deletion

        Returns:
            True if deleted successfully
        """
        try:
            property_obj = await self.get_property_by_id(db, property_id)
            if not property_obj:
                raise PropertyNotFoundError(f"Property {property_id} not found")

            # Check authorization
            if not await self._can_modify_property(db, property_obj, user_id):
                raise AuthorizationError(
                    "Insufficient permissions to delete this property"
                )

            property_obj.soft_delete()
            await db.commit()

            logger.info(f"Deleted property {property_id}")
            return True

        except (PropertyNotFoundError, AuthorizationError):
            raise
        except Exception as e:
            logger.error(f"Error deleting property {property_id}: {e}")
            await db.rollback()
            raise ServiceError(f"Failed to delete property: {str(e)}")

    async def search_properties(
        self, db: AsyncSession, filters: PropertySearchFilters
    ) -> Tuple[List[Property], int]:
        """
        Search properties with filters.

        Args:
            db: Database session
            filters: Search filters

        Returns:
            Tuple of (properties, total_count)
        """
        try:
            # Base query
            query = select(Property).where(
                Property.is_deleted == False,
                Property.status == PropertyStatus.disponible,
            )

            # Apply filters
            query = self._apply_filters(query, filters)

            # Get total count
            count_query = select(func.count(Property.id)).select_from(query.subquery())
            total_result = await db.execute(count_query)
            total_count = total_result.scalar()

            # Apply sorting
            query = self._apply_sorting(query, filters.sort_by, filters.sort_order)

            # Apply pagination
            query = query.offset(filters.offset).limit(filters.size)

            # Include images for list view
            query = query.options(selectinload(Property.images))

            # Execute query
            result = await db.execute(query)
            properties = result.scalars().all()

            return list(properties), total_count

        except Exception as e:
            logger.error(f"Error searching properties: {e}")
            raise ServiceError(f"Property search failed: {str(e)}")

    async def get_user_properties(
        self,
        db: AsyncSession,
        user_id: UUID,
        status: Optional[PropertyStatus] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> Tuple[List[Property], int]:
        """
        Get properties owned by a user.

        Args:
            db: Database session
            user_id: User ID
            status: Optional status filter
            limit: Maximum number of properties
            offset: Offset for pagination

        Returns:
            Tuple of (properties, total_count)
        """
        try:
            query = select(Property).where(
                Property.owner_id == user_id, Property.is_deleted == False
            )

            if status:
                query = query.where(Property.status == status)

            # Get count
            count_query = select(func.count(Property.id)).select_from(query.subquery())
            total_result = await db.execute(count_query)
            total_count = total_result.scalar()

            # Get properties
            query = (
                query.options(selectinload(Property.images))
                .order_by(Property.created_at.desc())
                .offset(offset)
                .limit(limit)
            )

            result = await db.execute(query)
            properties = result.scalars().all()

            return list(properties), total_count

        except Exception as e:
            logger.error(f"Error getting user properties: {e}")
            raise ServiceError(f"Failed to get user properties: {str(e)}")

    async def update_property_status(
        self, db: AsyncSession, property_id: UUID, status: PropertyStatus, user_id: UUID
    ) -> Property:
        """
        Update property status.

        Args:
            db: Database session
            property_id: Property ID
            status: New status
            user_id: User making the change

        Returns:
            Updated property
        """
        try:
            property_obj = await self.get_property_by_id(db, property_id)
            if not property_obj:
                raise PropertyNotFoundError(f"Property {property_id} not found")

            # Check authorization
            if not await self._can_modify_property(db, property_obj, user_id):
                raise AuthorizationError(
                    "Insufficient permissions to modify this property"
                )

            property_obj.status = status
            await db.commit()
            await db.refresh(property_obj)

            logger.info(f"Updated property {property_id} status to {status}")
            return property_obj

        except (PropertyNotFoundError, AuthorizationError):
            raise
        except Exception as e:
            logger.error(f"Error updating property status: {e}")
            await db.rollback()
            raise ServiceError(f"Failed to update property status: {str(e)}")

    async def increment_views(self, db: AsyncSession, property_id: UUID) -> None:
        """
        Increment property view count.

        Args:
            db: Database session
            property_id: Property ID
        """
        try:
            stmt = (
                update(Property)
                .where(Property.id == property_id)
                .values(views_count=Property.views_count + 1)
            )
            await db.execute(stmt)
            await db.commit()

        except Exception as e:
            logger.warning(f"Failed to increment views for property {property_id}: {e}")

    async def get_featured_properties(
        self, db: AsyncSession, limit: int = 10
    ) -> List[Property]:
        """
        Get featured properties.

        Args:
            db: Database session
            limit: Maximum number of properties

        Returns:
            List of featured properties
        """
        try:
            query = (
                select(Property)
                .where(
                    Property.is_deleted == False,
                    Property.status == PropertyStatus.disponible,
                    Property.featured == True,
                )
                .options(selectinload(Property.images))
                .order_by(Property.created_at.desc())
                .limit(limit)
            )

            result = await db.execute(query)
            return result.scalars().all()

        except Exception as e:
            logger.error(f"Error getting featured properties: {e}")
            raise ServiceError(f"Failed to get featured properties: {str(e)}")

    async def get_properties_near_location(
        self,
        db: AsyncSession,
        latitude: float,
        longitude: float,
        radius_km: float = 10.0,
        limit: int = 20,
    ) -> List[Property]:
        """
        Get properties near a location.

        Args:
            db: Database session
            latitude: Center latitude
            longitude: Center longitude
            radius_km: Search radius in kilometers
            limit: Maximum number of properties

        Returns:
            List of nearby properties
        """
        try:
            # Create point for center location
            center_point = f"SRID=4326;POINT({longitude} {latitude})"

            query = (
                select(Property)
                .where(
                    Property.is_deleted == False,
                    Property.status == PropertyStatus.disponible,
                    Property.location.isnot(None),
                    ST_DWithin(
                        Property.location,
                        ST_GeogFromText(center_point),
                        radius_km * 1000,  # Convert km to meters
                    ),
                )
                .options(selectinload(Property.images))
                .order_by(Property.created_at.desc())
                .limit(limit)
            )

            result = await db.execute(query)
            return result.scalars().all()

        except Exception as e:
            logger.error(f"Error getting properties near location: {e}")
            raise ServiceError(f"Failed to get nearby properties: {str(e)}")

    def _apply_filters(self, query, filters: PropertySearchFilters):
        """Apply search filters to query."""

        # Property type filter
        if filters.property_type:
            query = query.where(Property.property_type == filters.property_type)

        # Transaction type filter (listing type)
        if filters.listing_type:
            query = query.where(Property.transaction_type == filters.listing_type)

        # Location filters - support both slug and full name
        if filters.province:
            # Normalize slug to name format: "santo-domingo" -> "Santo Domingo"
            province_normalized = filters.province.replace("-", " ").title()
            query = query.where(
                or_(
                    Property.address_province == filters.province,
                    Property.address_province.ilike(province_normalized),
                    func.lower(func.replace(Property.address_province, " ", "-"))
                    == filters.province.lower(),
                )
            )
        if filters.city:
            city_normalized = filters.city.replace("-", " ").title()
            query = query.where(
                or_(
                    Property.address_city == filters.city,
                    Property.address_city.ilike(city_normalized),
                    func.lower(func.replace(Property.address_city, " ", "-"))
                    == filters.city.lower(),
                )
            )
        if filters.sector:
            sector_normalized = filters.sector.replace("-", " ").title()
            query = query.where(
                or_(
                    Property.address_sector == filters.sector,
                    Property.address_sector.ilike(sector_normalized),
                    func.lower(func.replace(Property.address_sector, " ", "-"))
                    == filters.sector.lower(),
                )
            )

        # Price filters
        if filters.min_price_sale:
            query = query.where(Property.price_sale >= filters.min_price_sale)
        if filters.max_price_sale:
            query = query.where(Property.price_sale <= filters.max_price_sale)
        if filters.min_price_rent:
            query = query.where(Property.price_rent_monthly >= filters.min_price_rent)
        if filters.max_price_rent:
            query = query.where(Property.price_rent_monthly <= filters.max_price_rent)

        # Property details filters
        if filters.min_bedrooms:
            query = query.where(Property.bedrooms >= filters.min_bedrooms)
        if filters.max_bedrooms:
            query = query.where(Property.bedrooms <= filters.max_bedrooms)
        if filters.min_bathrooms:
            query = query.where(Property.bathrooms >= filters.min_bathrooms)
        if filters.max_bathrooms:
            query = query.where(Property.bathrooms <= filters.max_bathrooms)

        # Area filters
        if filters.min_area:
            query = query.where(Property.area_total >= filters.min_area)
        if filters.max_area:
            query = query.where(Property.area_total <= filters.max_area)

        # Feature filters
        if filters.features:
            for feature in filters.features:
                query = query.where(Property.features.contains([feature]))
        if filters.amenities:
            for amenity in filters.amenities:
                query = query.where(Property.amenities.contains([amenity]))

        # Boolean filters
        if filters.furnished is not None:
            query = query.where(Property.furnished == filters.furnished)
        if filters.pets_allowed is not None:
            query = query.where(Property.pets_allowed == filters.pets_allowed)
        if filters.featured_only:
            query = query.where(Property.featured == True)

        # Text search
        if filters.search:
            search_term = f"%{filters.search}%"
            query = query.where(
                or_(
                    Property.title.ilike(search_term),
                    Property.description.ilike(search_term),
                    Property.address_street.ilike(search_term),
                    Property.address_city.ilike(search_term),
                    Property.address_sector.ilike(search_term),
                )
            )

        # Geographic search
        if filters.near_lat and filters.near_lng and filters.radius_km:
            center_point = f"SRID=4326;POINT({filters.near_lng} {filters.near_lat})"
            query = query.where(
                Property.location.isnot(None),
                ST_DWithin(
                    Property.location,
                    ST_GeogFromText(center_point),
                    filters.radius_km * 1000,
                ),
            )

        return query

    def _apply_sorting(self, query, sort_by: str, sort_order: str):
        """Apply sorting to query."""

        sort_column = getattr(Property, sort_by, Property.created_at)

        if sort_order == "asc":
            query = query.order_by(sort_column.asc())
        else:
            query = query.order_by(sort_column.desc())

        # Secondary sort by creation date
        if sort_by != "created_at":
            query = query.order_by(Property.created_at.desc())

        return query

    async def _can_modify_property(
        self, db: AsyncSession, property_obj: Property, user_id: UUID
    ) -> bool:
        """Check if user can modify property."""

        # Owner can always modify
        if property_obj.owner_id == user_id:
            return True

        # Check if user is admin
        user_query = select(User).where(User.id == user_id)
        user_result = await db.execute(user_query)
        user = user_result.scalar_one_or_none()

        if user and user.is_admin:
            return True

        return False

    async def _generate_slug(self, title: str) -> str:
        """Generate URL slug from title."""
        import re
        import unicodedata

        # Remove accents and normalize
        slug = unicodedata.normalize("NFKD", title)
        slug = slug.encode("ascii", "ignore").decode("ascii")

        # Convert to lowercase and replace spaces/special chars
        slug = re.sub(r"[^\w\s-]", "", slug.lower())
        slug = re.sub(r"[-\s]+", "-", slug).strip("-")

        # Add random suffix to ensure uniqueness
        import uuid

        unique_suffix = str(uuid.uuid4())[:8]

        return f"{slug}-{unique_suffix}"

    async def toggle_favorite(
        self, db: AsyncSession, property_id: UUID, user_id: UUID
    ) -> bool:
        """
        Toggle property favorite status for user.

        Args:
            db: Database session
            property_id: Property ID
            user_id: User ID

        Returns:
            True if favorited, False if unfavorited
        """
        try:
            # Check if property exists
            property_obj = await self.get_property_by_id(
                db, property_id, include_images=False
            )
            if not property_obj:
                raise PropertyNotFoundError(f"Property {property_id} not found")

            # For now, just increment/decrement favorites count
            # In a full implementation, you would have a favorites table
            # and track individual user favorites

            # This is a simplified version - you'd want to implement
            # a proper favorites relationship table
            from sqlalchemy import select

            # Simulate toggle by checking current count and user interaction
            # In real implementation, check UserFavorites table
            is_favorited = True  # This would be determined by checking favorites table

            if is_favorited:
                # Remove favorite (decrement count)
                property_obj.favorites_count = max(0, property_obj.favorites_count - 1)
                await db.commit()
                return False
            else:
                # Add favorite (increment count)
                property_obj.favorites_count += 1
                await db.commit()
                return True

        except PropertyNotFoundError:
            raise
        except Exception as e:
            logger.error(f"Error toggling favorite for property {property_id}: {e}")
            await db.rollback()
            raise ServiceError(f"Failed to toggle favorite: {str(e)}")


# Global service instance
property_service = PropertyService()
