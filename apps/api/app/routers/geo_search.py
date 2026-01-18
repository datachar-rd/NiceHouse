"""Geospatial search API endpoints for NiceHouse RD."""

import logging
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Path, Query
from sqlalchemy.orm import Session

from ..database import get_db
from ..services.distance_service import DistanceService
from ..services.geo_search_service import GeoSearchService
from ..services.geocoding_service import GeocodingService
from ..services.poi_service import POIService
from ..utils.exceptions import NiceHouseError

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/geo", tags=["Geospatial Search"])


@router.get("/search/radius")
async def search_properties_by_radius(
    center_lat: float = Query(..., description="Center point latitude", ge=-90, le=90),
    center_lng: float = Query(
        ..., description="Center point longitude", ge=-180, le=180
    ),
    radius_meters: float = Query(
        ..., description="Search radius in meters", gt=0, le=100000
    ),
    property_type: Optional[str] = Query(None, description="Filter by property type"),
    listing_type: Optional[str] = Query(
        None, description="Filter by listing type (sale/rent)"
    ),
    min_price: Optional[float] = Query(None, description="Minimum price"),
    max_price: Optional[float] = Query(None, description="Maximum price"),
    min_bedrooms: Optional[int] = Query(None, description="Minimum bedrooms", ge=0),
    max_bedrooms: Optional[int] = Query(None, description="Maximum bedrooms", le=20),
    min_bathrooms: Optional[float] = Query(None, description="Minimum bathrooms", ge=0),
    min_area: Optional[float] = Query(None, description="Minimum area in m²", gt=0),
    max_area: Optional[float] = Query(None, description="Maximum area in m²"),
    province: Optional[str] = Query(None, description="Filter by province"),
    city: Optional[str] = Query(None, description="Filter by city"),
    sector: Optional[str] = Query(None, description="Filter by sector"),
    featured_only: bool = Query(False, description="Show only featured properties"),
    limit: int = Query(100, description="Maximum results", ge=1, le=500),
    offset: int = Query(0, description="Results offset", ge=0),
    db: Session = Depends(get_db),
):
    """
    Search properties within a radius of a center point.

    Uses PostGIS ST_DWithin for accurate distance calculations in meters.
    Results are ordered by distance from center point.
    """
    try:
        service = GeoSearchService(db)

        # Build filters
        filters = {}
        if property_type:
            filters["property_type"] = property_type
        if listing_type:
            filters["listing_type"] = listing_type
        if min_price is not None:
            filters["min_price"] = min_price
        if max_price is not None:
            filters["max_price"] = max_price
        if min_bedrooms is not None:
            filters["min_bedrooms"] = min_bedrooms
        if max_bedrooms is not None:
            filters["max_bedrooms"] = max_bedrooms
        if min_bathrooms is not None:
            filters["min_bathrooms"] = min_bathrooms
        if min_area is not None:
            filters["min_area"] = min_area
        if max_area is not None:
            filters["max_area"] = max_area
        if province:
            filters["province"] = province
        if city:
            filters["city"] = city
        if sector:
            filters["sector"] = sector
        if featured_only:
            filters["featured_only"] = True

        result = await service.search_properties_by_radius(
            center_lat=center_lat,
            center_lng=center_lng,
            radius_meters=radius_meters,
            filters=filters,
            limit=limit,
            offset=offset,
        )

        return result

    except NiceHouseError as e:
        raise HTTPException(status_code=400, detail=e.message)
    except Exception as e:
        logger.error(f"Radius search error: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/search/polygon")
async def search_properties_by_polygon(
    polygon_wkt: str = Query(..., description="Polygon in WKT format"),
    property_type: Optional[str] = Query(None, description="Filter by property type"),
    listing_type: Optional[str] = Query(None, description="Filter by listing type"),
    min_price: Optional[float] = Query(None, description="Minimum price"),
    max_price: Optional[float] = Query(None, description="Maximum price"),
    min_bedrooms: Optional[int] = Query(None, description="Minimum bedrooms"),
    max_bedrooms: Optional[int] = Query(None, description="Maximum bedrooms"),
    featured_only: bool = Query(False, description="Show only featured properties"),
    limit: int = Query(100, description="Maximum results", ge=1, le=500),
    offset: int = Query(0, description="Results offset", ge=0),
    db: Session = Depends(get_db),
):
    """
    Search properties within a polygon area.

    Useful for searching within provinces, municipalities, or custom drawn areas.
    Polygon should be provided in WKT format (e.g., "POLYGON((lng1 lat1, lng2 lat2, ...))")
    """
    try:
        service = GeoSearchService(db)

        # Build filters
        filters = {}
        if property_type:
            filters["property_type"] = property_type
        if listing_type:
            filters["listing_type"] = listing_type
        if min_price is not None:
            filters["min_price"] = min_price
        if max_price is not None:
            filters["max_price"] = max_price
        if min_bedrooms is not None:
            filters["min_bedrooms"] = min_bedrooms
        if max_bedrooms is not None:
            filters["max_bedrooms"] = max_bedrooms
        if featured_only:
            filters["featured_only"] = True

        result = await service.search_properties_by_polygon(
            polygon_wkt=polygon_wkt, filters=filters, limit=limit, offset=offset
        )

        return result

    except NiceHouseError as e:
        raise HTTPException(status_code=400, detail=e.message)
    except Exception as e:
        logger.error(f"Polygon search error: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/search/bbox")
async def search_properties_by_bbox(
    north: float = Query(..., description="North boundary latitude", ge=-90, le=90),
    south: float = Query(..., description="South boundary latitude", ge=-90, le=90),
    east: float = Query(..., description="East boundary longitude", ge=-180, le=180),
    west: float = Query(..., description="West boundary longitude", ge=-180, le=180),
    property_type: Optional[str] = Query(None, description="Filter by property type"),
    listing_type: Optional[str] = Query(None, description="Filter by listing type"),
    min_price: Optional[float] = Query(None, description="Minimum price"),
    max_price: Optional[float] = Query(None, description="Maximum price"),
    featured_only: bool = Query(False, description="Show only featured properties"),
    limit: int = Query(100, description="Maximum results", ge=1, le=500),
    offset: int = Query(0, description="Results offset", ge=0),
    db: Session = Depends(get_db),
):
    """
    Search properties within a bounding box.

    Perfect for map viewport searches. Bounding box is defined by north, south, east, west coordinates.
    """
    try:
        service = GeoSearchService(db)

        # Build filters
        filters = {}
        if property_type:
            filters["property_type"] = property_type
        if listing_type:
            filters["listing_type"] = listing_type
        if min_price is not None:
            filters["min_price"] = min_price
        if max_price is not None:
            filters["max_price"] = max_price
        if featured_only:
            filters["featured_only"] = True

        result = await service.search_properties_by_bbox(
            north=north,
            south=south,
            east=east,
            west=west,
            filters=filters,
            limit=limit,
            offset=offset,
        )

        return result

    except NiceHouseError as e:
        raise HTTPException(status_code=400, detail=e.message)
    except Exception as e:
        logger.error(f"Bbox search error: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/search/near-poi")
async def search_properties_near_poi(
    poi_category: str = Query(
        ..., description="POI category (airport, beach, shopping, etc.)"
    ),
    poi_name: Optional[str] = Query(None, description="Specific POI name"),
    max_distance_meters: float = Query(
        5000, description="Maximum distance in meters", gt=0, le=50000
    ),
    center_lat: Optional[float] = Query(
        None, description="Center point latitude for POI ordering"
    ),
    center_lng: Optional[float] = Query(
        None, description="Center point longitude for POI ordering"
    ),
    property_type: Optional[str] = Query(None, description="Filter by property type"),
    listing_type: Optional[str] = Query(None, description="Filter by listing type"),
    min_price: Optional[float] = Query(None, description="Minimum price"),
    max_price: Optional[float] = Query(None, description="Maximum price"),
    featured_only: bool = Query(False, description="Show only featured properties"),
    limit: int = Query(100, description="Maximum results", ge=1, le=500),
    offset: int = Query(0, description="Results offset", ge=0),
    db: Session = Depends(get_db),
):
    """
    Search properties near Points of Interest.

    Find properties within walking/driving distance of airports, beaches, shopping centers, etc.
    """
    try:
        service = GeoSearchService(db)

        # Build filters
        filters = {}
        if property_type:
            filters["property_type"] = property_type
        if listing_type:
            filters["listing_type"] = listing_type
        if min_price is not None:
            filters["min_price"] = min_price
        if max_price is not None:
            filters["max_price"] = max_price
        if featured_only:
            filters["featured_only"] = True

        result = await service.search_properties_near_poi(
            poi_category=poi_category,
            poi_name=poi_name,
            max_distance_meters=max_distance_meters,
            center_lat=center_lat,
            center_lng=center_lng,
            filters=filters,
            limit=limit,
            offset=offset,
        )

        return result

    except NiceHouseError as e:
        raise HTTPException(status_code=400, detail=e.message)
    except Exception as e:
        logger.error(f"POI search error: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/places/autocomplete")
async def autocomplete_places(
    query: str = Query(..., description="Search query", min_length=2, max_length=100),
    limit: int = Query(10, description="Maximum suggestions", ge=1, le=50),
    db: Session = Depends(get_db),
):
    """
    Autocomplete Dominican places for search input.

    Returns suggestions for provinces, municipalities, and popular sectors.
    """
    try:
        service = GeocodingService(db)
        result = await service.autocomplete_places(query=query, limit=limit)
        return result

    except NiceHouseError as e:
        raise HTTPException(status_code=400, detail=e.message)
    except Exception as e:
        logger.error(f"Autocomplete error: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/geocode")
async def geocode_address(
    address: str = Query(..., description="Address to geocode"),
    city: Optional[str] = Query(None, description="City/Municipality"),
    province: Optional[str] = Query(None, description="Province"),
    db: Session = Depends(get_db),
):
    """
    Convert Dominican Republic address to coordinates.

    Supports addresses, sectors, municipalities, and provinces.
    """
    try:
        service = GeocodingService(db)
        result = await service.geocode_address(
            address=address, city=city, province=province
        )
        return result

    except NiceHouseError as e:
        raise HTTPException(status_code=400, detail=e.message)
    except Exception as e:
        logger.error(f"Geocoding error: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/reverse-geocode")
async def reverse_geocode(
    lat: float = Query(..., description="Latitude", ge=-90, le=90),
    lng: float = Query(..., description="Longitude", ge=-180, le=180),
    db: Session = Depends(get_db),
):
    """
    Convert coordinates to address information.

    Returns province, municipality, sector, and nearby places.
    """
    try:
        service = GeocodingService(db)
        result = await service.reverse_geocode(lat=lat, lng=lng)
        return result

    except NiceHouseError as e:
        raise HTTPException(status_code=400, detail=e.message)
    except Exception as e:
        logger.error(f"Reverse geocoding error: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/distance")
async def calculate_distance(
    from_lat: float = Query(..., description="Origin latitude", ge=-90, le=90),
    from_lng: float = Query(..., description="Origin longitude", ge=-180, le=180),
    to_lat: float = Query(..., description="Destination latitude", ge=-90, le=90),
    to_lng: float = Query(..., description="Destination longitude", ge=-180, le=180),
    unit: str = Query(
        "kilometers", description="Distance unit", pattern="^(meters|kilometers|miles)$"
    ),
    db: Session = Depends(get_db),
):
    """
    Calculate straight-line distance between two points.

    Returns accurate distance using PostGIS geography calculations.
    """
    try:
        service = DistanceService(db)
        result = await service.calculate_straight_line_distance(
            from_lat=from_lat,
            from_lng=from_lng,
            to_lat=to_lat,
            to_lng=to_lng,
            unit=unit,
        )
        return result

    except NiceHouseError as e:
        raise HTTPException(status_code=400, detail=e.message)
    except Exception as e:
        logger.error(f"Distance calculation error: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/distance/major-cities")
async def distances_to_major_cities(
    from_lat: float = Query(..., description="Origin latitude", ge=-90, le=90),
    from_lng: float = Query(..., description="Origin longitude", ge=-180, le=180),
    unit: str = Query(
        "kilometers", description="Distance unit", pattern="^(meters|kilometers|miles)$"
    ),
    db: Session = Depends(get_db),
):
    """
    Calculate distances to major Dominican cities.

    Returns distances to Santo Domingo, Santiago, Puerto Plata, etc.
    """
    try:
        service = DistanceService(db)
        result = await service.get_distances_to_major_cities(
            from_lat=from_lat, from_lng=from_lng, unit=unit
        )
        return result

    except NiceHouseError as e:
        raise HTTPException(status_code=400, detail=e.message)
    except Exception as e:
        logger.error(f"Major cities distance error: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/distance/airports")
async def distances_to_airports(
    from_lat: float = Query(..., description="Origin latitude", ge=-90, le=90),
    from_lng: float = Query(..., description="Origin longitude", ge=-180, le=180),
    unit: str = Query(
        "kilometers", description="Distance unit", pattern="^(meters|kilometers|miles)$"
    ),
    db: Session = Depends(get_db),
):
    """
    Calculate distances to Dominican Republic airports.

    Returns distances to all major airports (SDQ, PUJ, STI, POP, etc.).
    """
    try:
        service = DistanceService(db)
        result = await service.get_distances_to_airports(
            from_lat=from_lat, from_lng=from_lng, unit=unit
        )
        return result

    except NiceHouseError as e:
        raise HTTPException(status_code=400, detail=e.message)
    except Exception as e:
        logger.error(f"Airport distance error: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/route-suggestions")
async def get_route_suggestions(
    from_lat: float = Query(..., description="Origin latitude", ge=-90, le=90),
    from_lng: float = Query(..., description="Origin longitude", ge=-180, le=180),
    to_lat: float = Query(..., description="Destination latitude", ge=-90, le=90),
    to_lng: float = Query(..., description="Destination longitude", ge=-180, le=180),
    db: Session = Depends(get_db),
):
    """
    Get route suggestions for travel in Dominican Republic.

    Returns highways, estimated travel times, and local travel tips.
    """
    try:
        service = DistanceService(db)
        result = await service.get_route_suggestions(
            from_lat=from_lat, from_lng=from_lng, to_lat=to_lat, to_lng=to_lng
        )
        return result

    except NiceHouseError as e:
        raise HTTPException(status_code=400, detail=e.message)
    except Exception as e:
        logger.error(f"Route suggestions error: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/provinces")
async def get_provinces(db: Session = Depends(get_db)):
    """
    Get all Dominican Republic provinces with geographic data.

    Returns provinces with centers, regions, and market information.
    """
    try:
        service = GeoSearchService(db)
        result = await service.get_provinces()
        return {"success": True, "data": {"provinces": result, "total": len(result)}}

    except NiceHouseError as e:
        raise HTTPException(status_code=400, detail=e.message)
    except Exception as e:
        logger.error(f"Provinces error: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/municipalities/{province_id}")
async def get_municipalities_by_province(
    province_id: int = Path(..., description="Province ID"),
    db: Session = Depends(get_db),
):
    """
    Get municipalities for a specific province.

    Returns municipalities with geographic and development information.
    """
    try:
        service = GeoSearchService(db)
        result = await service.get_municipalities_by_province(province_id)
        return {
            "success": True,
            "data": {
                "municipalities": result,
                "province_id": province_id,
                "total": len(result),
            },
        }

    except NiceHouseError as e:
        raise HTTPException(status_code=400, detail=e.message)
    except Exception as e:
        logger.error(f"Municipalities error: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/pois")
async def get_poi_categories(db: Session = Depends(get_db)):
    """
    Get all available POI categories.

    Returns categories like airports, beaches, shopping, healthcare, etc.
    """
    try:
        service = POIService(db)
        result = await service.get_poi_categories()
        return result

    except NiceHouseError as e:
        raise HTTPException(status_code=400, detail=e.message)
    except Exception as e:
        logger.error(f"POI categories error: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/pois/{category}")
async def get_pois_by_category(
    category: str = Path(..., description="POI category"),
    subcategory: Optional[str] = Query(None, description="POI subcategory"),
    province: Optional[str] = Query(None, description="Filter by province"),
    municipality: Optional[str] = Query(None, description="Filter by municipality"),
    featured_only: bool = Query(False, description="Show only featured POIs"),
    limit: int = Query(100, description="Maximum results", ge=1, le=500),
    db: Session = Depends(get_db),
):
    """
    Get Points of Interest by category.

    Returns POIs with coordinates, importance levels, and detailed information.
    """
    try:
        service = POIService(db)
        result = await service.get_pois_by_category(
            category=category,
            subcategory=subcategory,
            province=province,
            municipality=municipality,
            featured_only=featured_only,
            limit=limit,
        )
        return result

    except NiceHouseError as e:
        raise HTTPException(status_code=400, detail=e.message)
    except Exception as e:
        logger.error(f"POI category error: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/pois/nearby")
async def search_pois_nearby(
    center_lat: float = Query(..., description="Center point latitude", ge=-90, le=90),
    center_lng: float = Query(
        ..., description="Center point longitude", ge=-180, le=180
    ),
    radius_meters: float = Query(
        5000, description="Search radius in meters", gt=0, le=50000
    ),
    categories: Optional[str] = Query(None, description="Comma-separated categories"),
    limit: int = Query(50, description="Maximum results", ge=1, le=200),
    db: Session = Depends(get_db),
):
    """
    Search for POIs near a location.

    Find airports, beaches, shopping centers, etc. within a radius.
    """
    try:
        service = POIService(db)

        # Parse categories
        category_list = None
        if categories:
            category_list = [cat.strip() for cat in categories.split(",")]

        result = await service.search_pois_nearby(
            center_lat=center_lat,
            center_lng=center_lng,
            radius_meters=radius_meters,
            categories=category_list,
            limit=limit,
        )
        return result

    except NiceHouseError as e:
        raise HTTPException(status_code=400, detail=e.message)
    except Exception as e:
        logger.error(f"Nearby POIs error: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/pois/featured")
async def get_featured_pois(
    limit: int = Query(20, description="Maximum results", ge=1, le=100),
    db: Session = Depends(get_db),
):
    """
    Get featured Points of Interest across all categories.

    Returns the most important POIs in Dominican Republic.
    """
    try:
        service = POIService(db)
        result = await service.get_featured_pois(limit=limit)
        return result

    except NiceHouseError as e:
        raise HTTPException(status_code=400, detail=e.message)
    except Exception as e:
        logger.error(f"Featured POIs error: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")
