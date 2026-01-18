"""Property management endpoints."""

import logging
from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from ..auth.dependencies import (
    get_current_active_user,
    get_dev_user_or_authenticated,
    get_property_manager_user,
    optional_auth,
)
from ..database import get_db
from ..models.property import PropertyStatus
from ..models.user import User
from ..schemas.common import PaginatedResponse, SuccessResponse
from ..schemas.property import (
    PropertyCreate,
    PropertyListResponse,
    PropertyResponse,
    PropertySearchFilters,
    PropertyUpdate,
)
from ..services.property_service import property_service
from ..utils.exceptions import (
    AuthorizationError,
    PropertyNotFoundError,
    ValidationError,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/properties", tags=["Properties"])


@router.get(
    "/",
    response_model=PaginatedResponse[PropertyListResponse],
    summary="Search properties",
)
async def search_properties(
    filters: PropertySearchFilters = Depends(),
    db: AsyncSession = Depends(get_db),
    current_user: Optional[User] = Depends(optional_auth),
):
    """
    Search and filter properties.

    Public endpoint that allows searching properties with various filters:
    - Location (province, city, sector)
    - Property type and listing type
    - Price range (sale or rent)
    - Property details (bedrooms, bathrooms, area)
    - Features and amenities
    - Text search
    - Geographic proximity search

    Returns paginated results with basic property information.
    """
    try:
        properties, total_count = await property_service.search_properties(db, filters)

        # Convert to list response format
        property_list = [
            PropertyListResponse(
                id=prop.id,
                title=prop.title,
                property_type=prop.property_type.value,
                listing_type=prop.transaction_type.value,
                status=prop.status.value,
                price_sale=prop.price_sale,
                price_rent_monthly=prop.price_rent_monthly,
                currency=prop.currency,
                bedrooms=prop.bedrooms,
                bathrooms=prop.bathrooms,
                area_total=prop.area_total,
                address_city=prop.address_city,
                address_province=prop.address_province,
                full_address=prop.full_address,
                primary_image_url=prop.primary_image_url,
                images_count=len(prop.images) if prop.images else 0,
                views_count=prop.views_count,
                featured=prop.featured,
                created_at=prop.created_at.isoformat(),
                updated_at=prop.updated_at.isoformat(),
            )
            for prop in properties
        ]

        return PaginatedResponse.create(
            data=property_list, total=total_count, page=filters.page, size=filters.size
        )

    except Exception as e:
        logger.error(f"Property search failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Property search failed",
        )


@router.get(
    "/featured",
    response_model=List[PropertyListResponse],
    summary="Get featured properties",
)
async def get_featured_properties(
    limit: int = Query(10, ge=1, le=50, description="Number of featured properties"),
    db: AsyncSession = Depends(get_db),
):
    """
    Get featured properties for homepage/highlights.

    Returns up to the specified number of featured properties
    sorted by creation date (newest first).
    """
    try:
        properties = await property_service.get_featured_properties(db, limit)

        return [
            PropertyListResponse(
                id=prop.id,
                title=prop.title,
                property_type=prop.property_type.value,
                listing_type=prop.transaction_type.value,
                status=prop.status.value,
                price_sale=prop.price_sale,
                price_rent_monthly=prop.price_rent_monthly,
                currency=prop.currency,
                bedrooms=prop.bedrooms,
                bathrooms=prop.bathrooms,
                area_total=prop.area_total,
                address_city=prop.address_city,
                address_province=prop.address_province,
                full_address=prop.full_address,
                primary_image_url=prop.primary_image_url,
                images_count=len(prop.images) if prop.images else 0,
                views_count=prop.views_count,
                featured=prop.featured,
                created_at=prop.created_at.isoformat(),
                updated_at=prop.updated_at.isoformat(),
            )
            for prop in properties
        ]

    except Exception as e:
        logger.error(f"Failed to get featured properties: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get featured properties",
        )


@router.get(
    "/nearby",
    response_model=List[PropertyListResponse],
    summary="Get nearby properties",
)
async def get_nearby_properties(
    lat: float = Query(..., ge=-90, le=90, description="Latitude"),
    lng: float = Query(..., ge=-180, le=180, description="Longitude"),
    radius: float = Query(10.0, gt=0, le=100, description="Radius in kilometers"),
    limit: int = Query(20, ge=1, le=50, description="Number of properties"),
    db: AsyncSession = Depends(get_db),
):
    """
    Get properties near a specific location.

    Uses geographic search to find properties within the specified radius
    of the given coordinates.
    """
    try:
        properties = await property_service.get_properties_near_location(
            db, lat, lng, radius, limit
        )

        return [
            PropertyListResponse(
                id=prop.id,
                title=prop.title,
                property_type=prop.property_type.value,
                listing_type=prop.transaction_type.value,
                status=prop.status.value,
                price_sale=prop.price_sale,
                price_rent_monthly=prop.price_rent_monthly,
                currency=prop.currency,
                bedrooms=prop.bedrooms,
                bathrooms=prop.bathrooms,
                area_total=prop.area_total,
                address_city=prop.address_city,
                address_province=prop.address_province,
                full_address=prop.full_address,
                primary_image_url=prop.primary_image_url,
                images_count=len(prop.images) if prop.images else 0,
                views_count=prop.views_count,
                featured=prop.featured,
                created_at=prop.created_at.isoformat(),
                updated_at=prop.updated_at.isoformat(),
            )
            for prop in properties
        ]

    except ValidationError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        logger.error(f"Failed to get nearby properties: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get nearby properties",
        )


@router.get(
    "/{property_id}", response_model=PropertyResponse, summary="Get property details"
)
async def get_property(
    property_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: Optional[User] = Depends(optional_auth),
):
    """
    Get detailed property information by ID.

    Includes:
    - Complete property details
    - All images with metadata
    - Location information
    - Engagement metrics

    Automatically increments view count for analytics.
    """
    try:
        property_obj = await property_service.get_property_by_id(
            db, property_id, include_images=True
        )

        if not property_obj:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Property not found"
            )

        # Only show active properties to non-owners
        if property_obj.status != PropertyStatus.disponible and (
            not current_user or property_obj.owner_id != current_user.id
        ):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Property not found"
            )

        # Build the response manually while session is still active to avoid DetachedInstanceError
        from ..schemas.property import PropertyImageResponse

        images_data = []
        if property_obj.images:
            for img in property_obj.images:
                # Use large_url or medium_url or original_url as image_url
                image_url = img.large_url or img.medium_url or img.original_url or ""
                images_data.append(
                    PropertyImageResponse(
                        id=img.id,
                        property_id=img.property_id,
                        image_url=image_url,
                        filename=img.filename,
                        title=img.title,
                        alt_text=img.alt_text,
                        is_primary=img.is_primary,
                        display_order=img.sort_order,  # Model uses sort_order
                        file_size=img.file_size,
                        width=img.width,
                        height=img.height,
                        mime_type=img.mime_type or "image/jpeg",
                        created_at=img.created_at,
                        updated_at=img.updated_at,
                    )
                )

        # Get address components safely (may be None)
        address_street = property_obj.address_street or ""
        address_city = property_obj.address_city or ""
        address_province = property_obj.address_province or ""

        response = PropertyResponse(
            id=property_obj.id,
            owner_id=property_obj.owner_id,
            title=property_obj.title,
            description=property_obj.description,
            property_type=property_obj.property_type.value,
            listing_type=property_obj.transaction_type.value,
            status=property_obj.status.value,
            slug=property_obj.slug,
            price_sale=property_obj.price_sale,
            price_rent_monthly=property_obj.price_rent_monthly,
            currency=property_obj.currency,
            price_usd_sale=None,  # Not in database model
            price_usd_rent_monthly=None,  # Not in database model
            bedrooms=property_obj.bedrooms,
            bathrooms=property_obj.bathrooms,
            parking_spots=property_obj.parking_spots,
            area_total=property_obj.area_total,
            area_built=property_obj.area_built,
            area_land=property_obj.area_land,
            address_street=address_street,
            address_sector=property_obj.address_sector,
            address_city=address_city,
            address_province=address_province,
            address_postal_code=property_obj.address_postal_code,
            latitude=None,  # Would need to extract from PostGIS location
            longitude=None,  # Would need to extract from PostGIS location
            features=None,  # Not in database model
            amenities=None,  # Not in database model
            year_built=property_obj.year_built,
            condition=property_obj.condition,
            furnished=property_obj.furnished,
            pets_allowed=None,  # Not in database model
            hoa_fee=property_obj.hoa_fee,
            maintenance_fee=None,  # Not in database model
            price_per_sqm_sale=property_obj.price_per_sqm_sale,
            price_per_sqm_rent=property_obj.price_per_sqm_rent,
            full_address=property_obj.full_address,
            views_count=property_obj.views_count,
            favorites_count=property_obj.favorites_count,
            featured=property_obj.featured,
            images=images_data,
            primary_image_url=property_obj.primary_image_url,
            created_at=property_obj.created_at,
            updated_at=property_obj.updated_at,
        )

        return response

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get property {property_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get property",
        )


@router.post("/", response_model=PropertyResponse, summary="Create property")
async def create_property(
    property_data: PropertyCreate,
    db: AsyncSession = Depends(get_db),
    # DEV MODE: Uses get_dev_user_or_authenticated for easier testing
    # In production (DEBUG=false), still requires authentication
    current_user: User = Depends(get_dev_user_or_authenticated),
):
    """
    Create a new property listing.

    Requires property management privileges (agent, admin, or super_admin).
    Creates property in draft status by default.
    """
    # Validate user has completed their profile for contact purposes
    if not current_user.first_name or not current_user.last_name:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Completa tu nombre y apellido en el perfil antes de publicar",
        )

    has_phone = False
    if current_user.profile:
        if current_user.profile.phone_primary or current_user.profile.phone_whatsapp:
            has_phone = True

    if not has_phone:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Agrega un teléfono de contacto en tu perfil antes de publicar",
        )

    try:
        property_obj = await property_service.create_property(
            db, property_data, current_user.id
        )

        logger.info(f"User {current_user.id} created property {property_obj.id}")

        # Manually serialize while session is still open to avoid DetachedInstanceError
        # Access all attributes needed by PropertyResponse before the session closes
        # Handle enum values that might already be strings
        def get_enum_value(val):
            return val.value if hasattr(val, "value") else val

        response_data = PropertyResponse(
            id=property_obj.id,
            title=property_obj.title,
            description=property_obj.description,
            property_type=get_enum_value(property_obj.property_type),
            listing_type=get_enum_value(property_obj.transaction_type),
            price_sale=property_obj.price_sale,
            price_rent_monthly=property_obj.price_rent_monthly,
            bedrooms=property_obj.bedrooms,
            bathrooms=property_obj.bathrooms,
            parking_spots=property_obj.parking_spots,
            area_total=property_obj.area_total,
            area_built=property_obj.area_built,
            area_land=property_obj.area_land,
            address_street=property_obj.address_street,
            address_sector=property_obj.address_sector,
            address_city=property_obj.address_city,
            address_province=property_obj.address_province,
            address_postal_code=property_obj.address_postal_code,
            latitude=None,  # Not stored in model
            longitude=None,  # Not stored in model
            year_built=property_obj.year_built,
            condition=property_obj.condition,
            furnished=property_obj.furnished,
            hoa_fee=property_obj.hoa_fee,
            owner_id=property_obj.owner_id,
            status=get_enum_value(property_obj.status),
            slug=property_obj.slug,
            price_per_sqm_sale=property_obj.price_per_sqm_sale,
            price_per_sqm_rent=property_obj.price_per_sqm_rent,
            full_address=property_obj.full_address,
            views_count=property_obj.views_count,
            favorites_count=property_obj.favorites_count,
            featured=property_obj.featured,
            images=[],  # New properties have no images yet
            primary_image_url=None,  # New properties have no images
            created_at=property_obj.created_at,
            updated_at=property_obj.updated_at,
        )
        return response_data

    except ValidationError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        logger.error(f"Failed to create property: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create property",
        )


@router.put(
    "/{property_id}", response_model=PropertyResponse, summary="Update property"
)
async def update_property(
    property_id: UUID,
    property_data: PropertyUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """
    Update property information.

    Only property owner or admin can update.
    """
    try:
        updated_property = await property_service.update_property(
            db, property_id, property_data, current_user.id
        )

        logger.info(f"User {current_user.id} updated property {property_id}")
        return updated_property

    except PropertyNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Property not found"
        )
    except AuthorizationError:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient permissions to modify this property",
        )
    except ValidationError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        logger.error(f"Failed to update property {property_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update property",
        )


@router.delete(
    "/{property_id}", response_model=SuccessResponse, summary="Delete property"
)
async def delete_property(
    property_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """
    Delete property (soft delete).

    Only property owner or admin can delete.
    """
    try:
        await property_service.delete_property(db, property_id, current_user.id)

        logger.info(f"User {current_user.id} deleted property {property_id}")
        return SuccessResponse(message="Property successfully deleted")

    except PropertyNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Property not found"
        )
    except AuthorizationError:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient permissions to delete this property",
        )
    except Exception as e:
        logger.error(f"Failed to delete property {property_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete property",
        )


@router.patch(
    "/{property_id}/status",
    response_model=PropertyResponse,
    summary="Update property status",
)
async def update_property_status(
    property_id: UUID,
    new_status: PropertyStatus,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """
    Update property status (draft, active, sold, etc.).

    Only property owner or admin can update status.
    """
    try:
        updated_property = await property_service.update_property_status(
            db, property_id, new_status, current_user.id
        )

        logger.info(
            f"User {current_user.id} updated property {property_id} status to {new_status}"
        )
        return updated_property

    except PropertyNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Property not found"
        )
    except AuthorizationError:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient permissions to modify this property",
        )
    except Exception as e:
        logger.error(f"Failed to update property status: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update property status",
        )


@router.get(
    "/my/listings",
    response_model=PaginatedResponse[PropertyListResponse],
    summary="Get my properties",
)
async def get_my_properties(
    page: int = Query(1, ge=1, description="Page number"),
    size: int = Query(20, ge=1, le=100, description="Page size"),
    status: Optional[PropertyStatus] = Query(None, description="Filter by status"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """
    Get current user's property listings.

    Returns paginated list of properties owned by the current user,
    regardless of status (including drafts and inactive listings).
    """
    try:
        offset = (page - 1) * size
        properties, total_count = await property_service.get_user_properties(
            db, current_user.id, status, size, offset
        )

        # Convert to list response format
        property_list = [
            PropertyListResponse(
                id=prop.id,
                title=prop.title,
                property_type=prop.property_type.value,
                listing_type=prop.transaction_type.value,
                status=prop.status.value,
                price_sale=prop.price_sale,
                price_rent_monthly=prop.price_rent_monthly,
                currency=prop.currency,
                bedrooms=prop.bedrooms,
                bathrooms=prop.bathrooms,
                area_total=prop.area_total,
                address_city=prop.address_city,
                address_province=prop.address_province,
                full_address=prop.full_address,
                primary_image_url=prop.primary_image_url,
                images_count=len(prop.images) if prop.images else 0,
                views_count=prop.views_count,
                featured=prop.featured,
                created_at=prop.created_at.isoformat(),
                updated_at=prop.updated_at.isoformat(),
            )
            for prop in properties
        ]

        return PaginatedResponse.create(
            data=property_list, total=total_count, page=page, size=size
        )

    except Exception as e:
        logger.error(f"Failed to get user properties: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get properties",
        )


@router.post(
    "/{property_id}/publish",
    response_model=PropertyResponse,
    summary="Publish property",
)
async def publish_property(
    property_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """
    Publish property (set status to active).

    Only property owner or admin can publish.
    """
    try:
        published_property = await property_service.update_property_status(
            db, property_id, PropertyStatus.disponible, current_user.id
        )

        logger.info(f"User {current_user.id} published property {property_id}")
        return published_property

    except PropertyNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Property not found"
        )
    except AuthorizationError:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient permissions to publish this property",
        )
    except Exception as e:
        logger.error(f"Failed to publish property {property_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to publish property",
        )


@router.post(
    "/{property_id}/favorite",
    response_model=SuccessResponse,
    summary="Toggle property favorite",
)
async def toggle_favorite(
    property_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """
    Add or remove property from user's favorites.
    """
    try:
        is_favorited = await property_service.toggle_favorite(
            db, property_id, current_user.id
        )

        action = "added to" if is_favorited else "removed from"
        logger.info(
            f"User {current_user.id} {action} favorites: property {property_id}"
        )

        return SuccessResponse(message=f"Property {action} favorites")

    except PropertyNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Property not found"
        )
    except Exception as e:
        logger.error(f"Failed to toggle favorite for property {property_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update favorites",
        )
