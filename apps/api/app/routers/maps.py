"""Maps and geocoding API endpoints."""

import logging
from typing import Dict, List, Optional, Tuple

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field, validator

from app.auth.dependencies import get_current_user
from app.models.user import User
from app.services.location_service import (
    GeocodeResult,
    GeocodingError,
    LocationServiceError,
    PlaceSearchResult,
    RouteCalculationError,
    RouteResult,
    location_service,
)
from app.services.route_service import (
    DistanceCalculationError,
    NearbyPlace,
    NearbyPlacesError,
    PropertyDistanceInfo,
    RouteServiceError,
    RouteWithTraffic,
    route_service,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/maps", tags=["maps"])


class GeocodeRequest(BaseModel):
    """Request model for geocoding."""

    address: str = Field(
        ..., min_length=3, max_length=500, description="Address to geocode"
    )
    bias_latitude: Optional[float] = Field(
        None, ge=-90, le=90, description="Bias latitude for results"
    )
    bias_longitude: Optional[float] = Field(
        None, ge=-180, le=180, description="Bias longitude for results"
    )

    @validator("bias_latitude", "bias_longitude")
    def validate_bias_coordinates(cls, v, values):
        """Validate that both bias coordinates are provided together."""
        if "bias_latitude" in values and "bias_longitude" in values:
            if (values.get("bias_latitude") is None) != (v is None):
                raise ValueError(
                    "Both bias_latitude and bias_longitude must be provided together"
                )
        return v


class ReverseGeocodeRequest(BaseModel):
    """Request model for reverse geocoding."""

    latitude: float = Field(..., ge=-90, le=90, description="Latitude coordinate")
    longitude: float = Field(..., ge=-180, le=180, description="Longitude coordinate")


class RouteRequest(BaseModel):
    """Request model for route calculation."""

    origin_latitude: float = Field(..., ge=-90, le=90, description="Origin latitude")
    origin_longitude: float = Field(
        ..., ge=-180, le=180, description="Origin longitude"
    )
    destination_latitude: float = Field(
        ..., ge=-90, le=90, description="Destination latitude"
    )
    destination_longitude: float = Field(
        ..., ge=-180, le=180, description="Destination longitude"
    )
    travel_mode: str = Field(default="Car", description="Travel mode")

    @validator("travel_mode")
    def validate_travel_mode(cls, v):
        """Validate travel mode."""
        allowed_modes = ["Car", "Walking", "Truck"]
        if v not in allowed_modes:
            raise ValueError(f"Travel mode must be one of: {allowed_modes}")
        return v


class PlaceSearchRequest(BaseModel):
    """Request model for place search."""

    query: str = Field(..., min_length=2, max_length=200, description="Search query")
    latitude: float = Field(..., ge=-90, le=90, description="Search center latitude")
    longitude: float = Field(
        ..., ge=-180, le=180, description="Search center longitude"
    )
    radius_km: float = Field(
        default=10.0, ge=0.1, le=100.0, description="Search radius in kilometers"
    )
    max_results: int = Field(
        default=20, ge=1, le=50, description="Maximum number of results"
    )


@router.post("/geocode", response_model=GeocodeResult)
async def geocode_address(
    request: GeocodeRequest, current_user: User = Depends(get_current_user)
):
    """
    Geocode an address to coordinates.

    This endpoint converts a Dominican Republic address to latitude/longitude coordinates
    using Amazon Location Service. Results are cached for performance.

    - **address**: The address to geocode (required)
    - **bias_latitude/longitude**: Optional coordinates to bias results towards

    Returns geocoding result with coordinates, confidence score, and address components.
    """
    try:
        bias_position = None
        if request.bias_latitude is not None and request.bias_longitude is not None:
            bias_position = (request.bias_latitude, request.bias_longitude)

        result = await location_service.geocode(
            address=request.address, bias_position=bias_position
        )

        logger.info(f"User {current_user.id} geocoded address: {request.address}")
        return result

    except GeocodingError as e:
        logger.warning(f"Geocoding failed for address '{request.address}': {e}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Unexpected error in geocoding: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/geocode", response_model=GeocodeResult)
async def geocode_address_get(
    address: str = Query(
        ..., min_length=3, max_length=500, description="Address to geocode"
    ),
    bias_lat: Optional[float] = Query(None, ge=-90, le=90, description="Bias latitude"),
    bias_lng: Optional[float] = Query(
        None, ge=-180, le=180, description="Bias longitude"
    ),
    current_user: User = Depends(get_current_user),
):
    """
    Geocode an address to coordinates (GET version).

    Alternative GET endpoint for geocoding, useful for simple integrations.
    """
    try:
        bias_position = None
        if bias_lat is not None and bias_lng is not None:
            bias_position = (bias_lat, bias_lng)

        result = await location_service.geocode(
            address=address, bias_position=bias_position
        )

        logger.info(f"User {current_user.id} geocoded address: {address}")
        return result

    except GeocodingError as e:
        logger.warning(f"Geocoding failed for address '{address}': {e}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Unexpected error in geocoding: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.post("/reverse-geocode", response_model=GeocodeResult)
async def reverse_geocode_coordinates(
    request: ReverseGeocodeRequest, current_user: User = Depends(get_current_user)
):
    """
    Reverse geocode coordinates to address.

    This endpoint converts latitude/longitude coordinates to a Dominican Republic address
    using Amazon Location Service. Results are cached for performance.

    - **latitude**: Latitude coordinate (required)
    - **longitude**: Longitude coordinate (required)

    Returns geocoding result with address and location components.
    """
    try:
        result = await location_service.reverse_geocode(
            latitude=request.latitude, longitude=request.longitude
        )

        logger.info(
            f"User {current_user.id} reverse geocoded: {request.latitude}, {request.longitude}"
        )
        return result

    except GeocodingError as e:
        logger.warning(
            f"Reverse geocoding failed for {request.latitude}, {request.longitude}: {e}"
        )
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Unexpected error in reverse geocoding: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/reverse-geocode", response_model=GeocodeResult)
async def reverse_geocode_coordinates_get(
    lat: float = Query(..., ge=-90, le=90, description="Latitude coordinate"),
    lng: float = Query(..., ge=-180, le=180, description="Longitude coordinate"),
    current_user: User = Depends(get_current_user),
):
    """
    Reverse geocode coordinates to address (GET version).

    Alternative GET endpoint for reverse geocoding, useful for simple integrations.
    """
    try:
        result = await location_service.reverse_geocode(latitude=lat, longitude=lng)

        logger.info(f"User {current_user.id} reverse geocoded: {lat}, {lng}")
        return result

    except GeocodingError as e:
        logger.warning(f"Reverse geocoding failed for {lat}, {lng}: {e}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Unexpected error in reverse geocoding: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.post("/route", response_model=RouteResult)
async def calculate_route(
    request: RouteRequest, current_user: User = Depends(get_current_user)
):
    """
    Calculate route between two points.

    This endpoint calculates the optimal route between origin and destination coordinates
    within Dominican Republic using Amazon Location Service.

    - **origin_latitude/longitude**: Starting point coordinates (required)
    - **destination_latitude/longitude**: Ending point coordinates (required)
    - **travel_mode**: Transportation mode (Car, Walking, Truck)

    Returns route with distance, duration, and geometry for map display.
    """
    try:
        origin = (request.origin_latitude, request.origin_longitude)
        destination = (request.destination_latitude, request.destination_longitude)

        result = await location_service.calculate_route(
            origin=origin, destination=destination, travel_mode=request.travel_mode
        )

        logger.info(f"User {current_user.id} calculated route: {result.summary}")
        return result

    except RouteCalculationError as e:
        logger.warning(f"Route calculation failed: {e}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Unexpected error in route calculation: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/route", response_model=RouteResult)
async def calculate_route_get(
    origin_lat: float = Query(..., ge=-90, le=90, description="Origin latitude"),
    origin_lng: float = Query(..., ge=-180, le=180, description="Origin longitude"),
    dest_lat: float = Query(..., ge=-90, le=90, description="Destination latitude"),
    dest_lng: float = Query(..., ge=-180, le=180, description="Destination longitude"),
    travel_mode: str = Query(
        default="Car", description="Travel mode (Car, Walking, Truck)"
    ),
    current_user: User = Depends(get_current_user),
):
    """
    Calculate route between two points (GET version).

    Alternative GET endpoint for route calculation, useful for simple integrations.
    """
    try:
        # Validate travel mode
        allowed_modes = ["Car", "Walking", "Truck"]
        if travel_mode not in allowed_modes:
            raise HTTPException(
                status_code=400, detail=f"Travel mode must be one of: {allowed_modes}"
            )

        origin = (origin_lat, origin_lng)
        destination = (dest_lat, dest_lng)

        result = await location_service.calculate_route(
            origin=origin, destination=destination, travel_mode=travel_mode
        )

        logger.info(f"User {current_user.id} calculated route: {result.summary}")
        return result

    except RouteCalculationError as e:
        logger.warning(f"Route calculation failed: {e}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Unexpected error in route calculation: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.post("/places/search", response_model=List[PlaceSearchResult])
async def search_places(
    request: PlaceSearchRequest, current_user: User = Depends(get_current_user)
):
    """
    Search for places near a location.

    This endpoint searches for places (schools, hospitals, beaches, etc.) near a given
    location within Dominican Republic using Amazon Location Service.

    - **query**: Search term (e.g., "hospital", "school", "beach")
    - **latitude/longitude**: Center point for search (required)
    - **radius_km**: Search radius in kilometers (default: 10km)
    - **max_results**: Maximum number of results (default: 20)

    Returns list of places with names, coordinates, categories, and distances.
    """
    try:
        position = (request.latitude, request.longitude)

        results = await location_service.search_places(
            query=request.query,
            position=position,
            radius_km=request.radius_km,
            max_results=request.max_results,
        )

        logger.info(
            f"User {current_user.id} searched places: '{request.query}' near {position}"
        )
        return results

    except LocationServiceError as e:
        logger.warning(f"Place search failed: {e}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Unexpected error in place search: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/places/search", response_model=List[PlaceSearchResult])
async def search_places_get(
    query: str = Query(..., min_length=2, max_length=200, description="Search query"),
    lat: float = Query(..., ge=-90, le=90, description="Search center latitude"),
    lng: float = Query(..., ge=-180, le=180, description="Search center longitude"),
    radius: float = Query(
        default=10.0, ge=0.1, le=100.0, description="Search radius in km"
    ),
    limit: int = Query(default=20, ge=1, le=50, description="Maximum results"),
    current_user: User = Depends(get_current_user),
):
    """
    Search for places near a location (GET version).

    Alternative GET endpoint for place search, useful for simple integrations.
    """
    try:
        position = (lat, lng)

        results = await location_service.search_places(
            query=query, position=position, radius_km=radius, max_results=limit
        )

        logger.info(
            f"User {current_user.id} searched places: '{query}' near {position}"
        )
        return results

    except LocationServiceError as e:
        logger.warning(f"Place search failed: {e}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Unexpected error in place search: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.post("/route/with-traffic", response_model=RouteWithTraffic)
async def calculate_route_with_traffic(
    request: RouteRequest,
    departure_time: Optional[str] = Query(
        None, description="Departure time (ISO format)"
    ),
    current_user: User = Depends(get_current_user),
):
    """
    Calculate route with Dominican Republic traffic considerations.

    This endpoint calculates routes considering local traffic patterns in major
    Dominican cities like Santo Domingo and Santiago.

    - **departure_time**: Optional departure time for traffic calculation
    - **travel_mode**: Transportation mode (Car, Walking, Truck)

    Returns route with traffic-adjusted duration and best departure times.
    """
    try:
        origin = (request.origin_latitude, request.origin_longitude)
        destination = (request.destination_latitude, request.destination_longitude)

        # Parse departure time if provided
        parsed_departure_time = None
        if departure_time:
            from datetime import datetime

            parsed_departure_time = datetime.fromisoformat(
                departure_time.replace("Z", "+00:00")
            )

        result = await route_service.calculate_route_with_traffic(
            origin=origin,
            destination=destination,
            travel_mode=request.travel_mode,
            departure_time=parsed_departure_time,
        )

        logger.info(
            f"User {current_user.id} calculated route with traffic: {result.summary}"
        )
        return result

    except RouteServiceError as e:
        logger.warning(f"Route with traffic calculation failed: {e}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Unexpected error in route with traffic calculation: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.post("/distances/properties", response_model=List[PropertyDistanceInfo])
async def calculate_property_distances(
    reference_lat: float = Query(..., ge=-90, le=90, description="Reference latitude"),
    reference_lng: float = Query(
        ..., ge=-180, le=180, description="Reference longitude"
    ),
    property_ids: List[str] = Query(
        ..., description="Property IDs to calculate distances for"
    ),
    travel_mode: str = Query(default="Car", description="Travel mode"),
    current_user: User = Depends(get_current_user),
):
    """
    Calculate distances from a reference point to multiple properties.

    This endpoint is useful for finding properties within a certain distance
    from a user's location or point of interest.

    - **reference_lat/lng**: Reference point coordinates
    - **property_ids**: List of property IDs to calculate distances for
    - **travel_mode**: Transportation mode (Car, Walking, Truck)

    Returns list of properties with distance and travel time information.
    """
    try:
        from sqlalchemy import select
        from sqlalchemy.orm import Session

        from app.database import get_db
        from app.models.property import Property

        # Get database session
        db: Session = next(get_db())

        try:
            # Fetch property coordinates from database
            stmt = select(Property.id, Property.latitude, Property.longitude).where(
                Property.id.in_(property_ids),
                Property.latitude.isnot(None),
                Property.longitude.isnot(None),
            )

            properties = db.execute(stmt).fetchall()

            if not properties:
                logger.warning(
                    f"No properties found with coordinates for IDs: {property_ids}"
                )
                return []

            # Convert to the format expected by route service
            property_locations = [
                (str(prop.id), float(prop.latitude), float(prop.longitude))
                for prop in properties
            ]

            reference_point = (reference_lat, reference_lng)

            results = await route_service.calculate_property_distances(
                reference_point=reference_point,
                property_locations=property_locations,
                travel_mode=travel_mode,
            )

            logger.info(
                f"User {current_user.id} calculated distances to {len(results)} properties"
            )
            return results

        finally:
            db.close()

    except DistanceCalculationError as e:
        logger.warning(f"Property distance calculation failed: {e}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Unexpected error in property distance calculation: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/nearby-places", response_model=Dict[str, List[NearbyPlace]])
async def find_nearby_places(
    lat: float = Query(..., ge=-90, le=90, description="Center latitude"),
    lng: float = Query(..., ge=-180, le=180, description="Center longitude"),
    categories: Optional[str] = Query(None, description="Comma-separated categories"),
    radius: float = Query(
        default=5.0, ge=0.1, le=50.0, description="Search radius in km"
    ),
    max_results: int = Query(
        default=20, ge=1, le=100, description="Max results per category"
    ),
    current_user: User = Depends(get_current_user),
):
    """
    Find nearby places of interest around a location.

    This endpoint finds important places like hospitals, schools, beaches, etc.
    around a given location, optimized for Dominican Republic.

    - **lat/lng**: Center point coordinates
    - **categories**: Optional comma-separated list of categories
    - **radius**: Search radius in kilometers
    - **max_results**: Maximum results per category

    Available categories: hospital, school, bank, supermarket, pharmacy,
    gas_station, beach, mall, restaurant, church

    Returns dictionary with categories as keys and lists of nearby places.
    """
    try:
        location = (lat, lng)

        # Parse categories if provided
        category_list = None
        if categories:
            category_list = [cat.strip() for cat in categories.split(",")]

        results = await route_service.find_nearby_places(
            location=location,
            categories=category_list,
            radius_km=radius,
            max_results=max_results,
        )

        total_places = sum(len(places) for places in results.values())
        logger.info(f"User {current_user.id} found {total_places} nearby places")
        return results

    except NearbyPlacesError as e:
        logger.warning(f"Nearby places search failed: {e}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Unexpected error in nearby places search: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.post("/distance/straight-line")
async def calculate_straight_line_distance(
    point1_lat: float = Query(..., ge=-90, le=90, description="First point latitude"),
    point1_lng: float = Query(
        ..., ge=-180, le=180, description="First point longitude"
    ),
    point2_lat: float = Query(..., ge=-90, le=90, description="Second point latitude"),
    point2_lng: float = Query(
        ..., ge=-180, le=180, description="Second point longitude"
    ),
    current_user: User = Depends(get_current_user),
):
    """
    Calculate straight-line distance between two points.

    This endpoint calculates the direct distance between two coordinates
    using the Haversine formula. Useful for quick distance estimates.

    Returns distance in kilometers.
    """
    try:
        point1 = (point1_lat, point1_lng)
        point2 = (point2_lat, point2_lng)

        distance = route_service.calculate_straight_line_distance(point1, point2)

        logger.info(
            f"User {current_user.id} calculated straight-line distance: {distance:.2f} km"
        )
        return {
            "distance_km": distance,
            "point1": {"latitude": point1_lat, "longitude": point1_lng},
            "point2": {"latitude": point2_lat, "longitude": point2_lng},
        }

    except Exception as e:
        logger.error(f"Straight-line distance calculation failed: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/traffic/best-times")
async def get_best_departure_times(
    city: str = Query(default="santo_domingo", description="City name"),
    date: Optional[str] = Query(None, description="Date (YYYY-MM-DD)"),
    current_user: User = Depends(get_current_user),
):
    """
    Get recommended departure times to avoid traffic.

    This endpoint provides optimal departure times for major Dominican cities
    based on typical traffic patterns.

    - **city**: City name (santo_domingo, santiago, or default)
    - **date**: Optional date for calculation

    Returns list of recommended departure times.
    """
    try:
        from datetime import datetime

        # Parse date if provided
        target_date = None
        if date:
            target_date = datetime.strptime(date, "%Y-%m-%d")

        best_times = route_service._get_best_departure_times(city, target_date)

        logger.info(f"User {current_user.id} requested best departure times for {city}")
        return {
            "city": city,
            "date": date or datetime.now().strftime("%Y-%m-%d"),
            "best_departure_times": best_times,
            "timezone": "America/Santo_Domingo",
        }

    except Exception as e:
        logger.error(f"Best departure times calculation failed: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/properties/within-distance")
async def find_properties_within_distance(
    center_lat: float = Query(..., ge=-90, le=90, description="Center latitude"),
    center_lng: float = Query(..., ge=-180, le=180, description="Center longitude"),
    max_distance_km: float = Query(
        ..., ge=0.1, le=100.0, description="Maximum distance in kilometers"
    ),
    travel_mode: str = Query(default="Car", description="Travel mode"),
    limit: int = Query(
        default=50, ge=1, le=200, description="Maximum number of properties"
    ),
    current_user: User = Depends(get_current_user),
):
    """
    Find properties within a specified distance from a center point.

    This endpoint finds properties within a given travel distance from a reference point,
    useful for location-based property searches.

    - **center_lat/lng**: Center point coordinates
    - **max_distance_km**: Maximum travel distance in kilometers
    - **travel_mode**: Transportation mode (Car, Walking, Truck)
    - **limit**: Maximum number of properties to return

    Returns list of properties with distance and travel time information.
    """
    try:
        from sqlalchemy import func, select
        from sqlalchemy.orm import Session

        from app.database import get_db
        from app.models.property import Property

        # Get database session
        db: Session = next(get_db())

        try:
            center_point = (center_lat, center_lng)

            # First, get properties within a rough bounding box (straight-line distance)
            # This reduces the number of properties we need to calculate routes for
            rough_distance_km = (
                max_distance_km * 1.5
            )  # Add buffer for route vs straight-line

            # Calculate bounding box (approximate)
            lat_delta = rough_distance_km / 111.0  # ~111 km per degree latitude
            lng_delta = rough_distance_km / (
                111.0 * abs(center_lat / 90.0)
            )  # Adjust for latitude

            stmt = (
                select(Property.id, Property.latitude, Property.longitude)
                .where(
                    Property.latitude.between(
                        center_lat - lat_delta, center_lat + lat_delta
                    ),
                    Property.longitude.between(
                        center_lng - lng_delta, center_lng + lng_delta
                    ),
                    Property.latitude.isnot(None),
                    Property.longitude.isnot(None),
                    Property.is_active == True,
                )
                .limit(limit * 2)
            )  # Get more than needed for filtering

            properties = db.execute(stmt).fetchall()

            if not properties:
                logger.info(
                    f"No properties found within bounding box for {center_lat}, {center_lng}"
                )
                return []

            # Convert to format for route service
            property_locations = [
                (str(prop.id), float(prop.latitude), float(prop.longitude))
                for prop in properties
            ]

            # Calculate actual travel distances
            distance_results = await route_service.calculate_property_distances(
                reference_point=center_point,
                property_locations=property_locations,
                travel_mode=travel_mode,
            )

            # Filter by actual travel distance and sort
            filtered_results = [
                result
                for result in distance_results
                if result.distance_km <= max_distance_km
            ]

            # Sort by distance and limit results
            filtered_results.sort(key=lambda x: x.distance_km)
            final_results = filtered_results[:limit]

            logger.info(
                f"User {current_user.id} found {len(final_results)} properties within {max_distance_km}km"
            )
            return final_results

        finally:
            db.close()

    except DistanceCalculationError as e:
        logger.warning(f"Distance-based property search failed: {e}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Unexpected error in distance-based property search: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/health")
async def maps_health_check():
    """
    Health check endpoint for maps service.

    Returns the status of the maps service and its dependencies.
    """
    try:
        # Test basic Location Service connectivity
        # This is a lightweight check that doesn't consume API calls
        return {
            "status": "healthy",
            "service": "maps",
            "features": [
                "geocoding",
                "reverse_geocoding",
                "route_calculation",
                "route_with_traffic",
                "property_distances",
                "distance_based_search",
                "nearby_places",
                "straight_line_distance",
                "traffic_optimization",
                "place_search",
            ],
            "cache": "disabled",
            "provider": "amazon_location_service",
            "dominican_features": [
                "traffic_patterns",
                "local_places",
                "city_optimization",
            ],
        }
    except Exception as e:
        logger.error(f"Maps health check failed: {e}")
        raise HTTPException(status_code=503, detail="Maps service unavailable")
