"""Route calculation and distance service with Dominican Republic optimizations."""

import asyncio
import json
import logging
import math
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple

from pydantic import BaseModel, Field

from app.config import get_settings
from app.services.location_service import (
    PlaceSearchResult,
    RouteResult,
    location_service,
)
from app.utils.exceptions import NiceHouseError

logger = logging.getLogger(__name__)
settings = get_settings()


class RouteServiceError(NiceHouseError):
    """Base exception for route service errors."""

    error_code = "ROUTE_SERVICE_ERROR"


class DistanceCalculationError(RouteServiceError):
    """Exception for distance calculation errors."""

    error_code = "DISTANCE_CALCULATION_ERROR"


class NearbyPlacesError(RouteServiceError):
    """Exception for nearby places search errors."""

    error_code = "NEARBY_PLACES_ERROR"


class PropertyDistanceInfo(BaseModel):
    """Distance information for a property."""

    property_id: str
    distance_km: float
    duration_minutes: float
    travel_mode: str = "Car"
    route_summary: str
    traffic_factor: float = 1.0  # Traffic multiplier for Dominican Republic


class NearbyPlace(BaseModel):
    """Nearby place with distance information."""

    name: str
    category: str
    latitude: float
    longitude: float
    distance_km: float
    duration_minutes: Optional[float] = None
    address: Optional[str] = None
    rating: Optional[float] = None
    importance_score: float = 1.0  # Higher for more important places


class RouteWithTraffic(BaseModel):
    """Route result with Dominican Republic traffic considerations."""

    distance_km: float
    duration_minutes: float
    duration_with_traffic_minutes: float
    geometry: List[List[float]]
    summary: str
    traffic_conditions: str = "normal"  # normal, light, moderate, heavy
    best_departure_times: List[str] = []  # Recommended departure times
    alternative_routes: List[Dict[str, Any]] = []


class RouteService:
    """Service for route calculation and distance features."""

    def __init__(self):
        """Initialize the route service."""
        self.settings = get_settings()
        self.cache_ttl = 0  # Cache disabled; Redis removed

        # Dominican Republic traffic patterns
        self.traffic_patterns = {
            "santo_domingo": {
                "rush_hours": [(7, 9), (17, 19)],  # 7-9 AM, 5-7 PM
                "heavy_traffic_multiplier": 1.8,
                "moderate_traffic_multiplier": 1.4,
                "light_traffic_multiplier": 1.1,
            },
            "santiago": {
                "rush_hours": [(7, 9), (16, 18)],
                "heavy_traffic_multiplier": 1.6,
                "moderate_traffic_multiplier": 1.3,
                "light_traffic_multiplier": 1.1,
            },
            "default": {
                "rush_hours": [(7, 9), (17, 19)],
                "heavy_traffic_multiplier": 1.5,
                "moderate_traffic_multiplier": 1.2,
                "light_traffic_multiplier": 1.0,
            },
        }

        # Important place categories for Dominican Republic
        self.important_categories = {
            "hospital": {
                "weight": 10,
                "search_terms": ["hospital", "clínica", "centro médico"],
            },
            "school": {
                "weight": 8,
                "search_terms": ["escuela", "colegio", "universidad"],
            },
            "bank": {"weight": 7, "search_terms": ["banco", "cajero", "atm"]},
            "supermarket": {
                "weight": 6,
                "search_terms": ["supermercado", "colmado", "mercado"],
            },
            "pharmacy": {"weight": 6, "search_terms": ["farmacia", "botica"]},
            "gas_station": {
                "weight": 5,
                "search_terms": ["gasolinera", "estación de servicio"],
            },
            "beach": {"weight": 9, "search_terms": ["playa", "costa", "malecón"]},
            "mall": {
                "weight": 4,
                "search_terms": ["centro comercial", "mall", "plaza"],
            },
            "restaurant": {"weight": 3, "search_terms": ["restaurante", "comida"]},
            "church": {"weight": 4, "search_terms": ["iglesia", "catedral", "templo"]},
        }

    # Redis removed: no cache client

    def _get_traffic_multiplier(
        self, city: str, departure_time: datetime = None
    ) -> Tuple[float, str]:
        """Get traffic multiplier based on city and time."""
        if departure_time is None:
            departure_time = datetime.now()

        city_key = city.lower().replace(" ", "_")
        traffic_config = self.traffic_patterns.get(
            city_key, self.traffic_patterns["default"]
        )

        current_hour = departure_time.hour
        is_weekend = departure_time.weekday() >= 5

        # Weekend traffic is generally lighter
        if is_weekend:
            return traffic_config["light_traffic_multiplier"], "light"

        # Check if current time is during rush hours
        for start_hour, end_hour in traffic_config["rush_hours"]:
            if start_hour <= current_hour < end_hour:
                return traffic_config["heavy_traffic_multiplier"], "heavy"

        # Check for moderate traffic (adjacent to rush hours)
        for start_hour, end_hour in traffic_config["rush_hours"]:
            if (
                start_hour - 1 <= current_hour < start_hour
                or end_hour <= current_hour < end_hour + 1
            ):
                return traffic_config["moderate_traffic_multiplier"], "moderate"

        return traffic_config["light_traffic_multiplier"], "light"

    def _get_best_departure_times(self, city: str, date: datetime = None) -> List[str]:
        """Get recommended departure times to avoid traffic."""
        if date is None:
            date = datetime.now()

        city_key = city.lower().replace(" ", "_")
        traffic_config = self.traffic_patterns.get(
            city_key, self.traffic_patterns["default"]
        )

        best_times = []

        # Early morning (before rush hour)
        best_times.append("06:00")

        # Between rush hours
        morning_end = max(
            [end for start, end in traffic_config["rush_hours"] if start < 12]
        )
        evening_start = min(
            [start for start, end in traffic_config["rush_hours"] if start >= 12]
        )

        if evening_start - morning_end > 2:
            mid_time = morning_end + (evening_start - morning_end) // 2
            best_times.append(f"{mid_time:02d}:00")

        # Evening after rush hour
        evening_end = max(
            [end for start, end in traffic_config["rush_hours"] if start >= 12]
        )
        if evening_end < 20:
            best_times.append(f"{evening_end + 1:02d}:00")

        return best_times

    async def calculate_route_with_traffic(
        self,
        origin: Tuple[float, float],
        destination: Tuple[float, float],
        travel_mode: str = "Car",
        departure_time: Optional[datetime] = None,
    ) -> RouteWithTraffic:
        """
        Calculate route with Dominican Republic traffic considerations.

        Args:
            origin: (latitude, longitude) of origin
            destination: (latitude, longitude) of destination
            travel_mode: Travel mode (Car, Walking, Truck)
            departure_time: When to depart (for traffic calculation)

        Returns:
            RouteWithTraffic with traffic-adjusted duration
        """
        try:
            # Get base route from location service
            base_route = await location_service.calculate_route(
                origin, destination, travel_mode
            )

            # Determine city for traffic patterns
            city = self._determine_city(origin, destination)

            # Calculate traffic multiplier
            traffic_multiplier, traffic_condition = self._get_traffic_multiplier(
                city, departure_time
            )

            # Apply traffic to duration
            duration_with_traffic = base_route.duration_minutes * traffic_multiplier

            # Get best departure times
            best_times = self._get_best_departure_times(city, departure_time)

            return RouteWithTraffic(
                distance_km=base_route.distance_km,
                duration_minutes=base_route.duration_minutes,
                duration_with_traffic_minutes=duration_with_traffic,
                geometry=base_route.geometry,
                summary=f"{base_route.distance_km:.1f} km, {duration_with_traffic:.0f} min con tráfico",
                traffic_conditions=traffic_condition,
                best_departure_times=best_times,
                alternative_routes=[],  # Could be expanded with alternative routes
            )

        except Exception as e:
            logger.error(f"Route calculation with traffic failed: {e}")
            raise RouteServiceError(f"Failed to calculate route with traffic: {str(e)}")

    def _determine_city(
        self, origin: Tuple[float, float], destination: Tuple[float, float]
    ) -> str:
        """Determine the main city for the route."""
        # Santo Domingo area
        if (18.3 <= origin[0] <= 18.7 and -70.1 <= origin[1] <= -69.7) or (
            18.3 <= destination[0] <= 18.7 and -70.1 <= destination[1] <= -69.7
        ):
            return "santo_domingo"

        # Santiago area
        if (19.3 <= origin[0] <= 19.6 and -70.9 <= origin[1] <= -70.5) or (
            19.3 <= destination[0] <= 19.6 and -70.9 <= destination[1] <= -70.5
        ):
            return "santiago"

        return "default"

    async def calculate_property_distances(
        self,
        reference_point: Tuple[float, float],
        property_locations: List[Tuple[str, float, float]],
        travel_mode: str = "Car",
    ) -> List[PropertyDistanceInfo]:
        """
        Calculate distances from a reference point to multiple properties.

        Args:
            reference_point: (latitude, longitude) reference point
            property_locations: List of (property_id, latitude, longitude)
            travel_mode: Travel mode for calculations

        Returns:
            List of PropertyDistanceInfo objects
        """
        results = []

        try:
            # Process properties in batches to avoid overwhelming the API
            batch_size = 10
            for i in range(0, len(property_locations), batch_size):
                batch = property_locations[i : i + batch_size]
                batch_tasks = []

                for property_id, lat, lng in batch:
                    task = self._calculate_single_property_distance(
                        reference_point, (lat, lng), property_id, travel_mode
                    )
                    batch_tasks.append(task)

                batch_results = await asyncio.gather(
                    *batch_tasks, return_exceptions=True
                )

                for result in batch_results:
                    if isinstance(result, Exception):
                        logger.warning(
                            f"Property distance calculation failed: {result}"
                        )
                        continue
                    if result:
                        results.append(result)

                # Small delay between batches
                await asyncio.sleep(0.1)

            # Sort by distance
            results.sort(key=lambda x: x.distance_km)

            return results

        except Exception as e:
            logger.error(f"Batch property distance calculation failed: {e}")
            raise DistanceCalculationError(
                f"Failed to calculate property distances: {str(e)}"
            )

    async def _calculate_single_property_distance(
        self,
        reference_point: Tuple[float, float],
        property_location: Tuple[float, float],
        property_id: str,
        travel_mode: str,
    ) -> Optional[PropertyDistanceInfo]:
        """Calculate distance to a single property."""
        try:
            route = await location_service.calculate_route(
                reference_point, property_location, travel_mode
            )

            # Apply traffic considerations
            city = self._determine_city(reference_point, property_location)
            traffic_multiplier, _ = self._get_traffic_multiplier(city)

            return PropertyDistanceInfo(
                property_id=property_id,
                distance_km=route.distance_km,
                duration_minutes=route.duration_minutes * traffic_multiplier,
                travel_mode=travel_mode,
                route_summary=route.summary,
                traffic_factor=traffic_multiplier,
            )

        except Exception as e:
            logger.warning(
                f"Single property distance calculation failed for {property_id}: {e}"
            )
            return None

    async def find_nearby_places(
        self,
        location: Tuple[float, float],
        categories: Optional[List[str]] = None,
        radius_km: float = 5.0,
        max_results: int = 50,
    ) -> Dict[str, List[NearbyPlace]]:
        """
        Find nearby places of interest around a location.

        Args:
            location: (latitude, longitude) center point
            categories: List of categories to search for
            radius_km: Search radius in kilometers
            max_results: Maximum results per category

        Returns:
            Dictionary with category as key and list of NearbyPlace as value
        """
        if categories is None:
            categories = list(self.important_categories.keys())

        results = {}

        try:
            for category in categories:
                category_config = self.important_categories.get(category, {})
                search_terms = category_config.get("search_terms", [category])
                weight = category_config.get("weight", 1)

                category_places = []

                # Search for each term in the category
                for term in search_terms:
                    try:
                        places = await location_service.search_places(
                            query=term,
                            position=location,
                            radius_km=radius_km,
                            max_results=max_results // len(search_terms),
                        )

                        for place in places:
                            nearby_place = NearbyPlace(
                                name=place.name,
                                category=category,
                                latitude=place.latitude,
                                longitude=place.longitude,
                                distance_km=place.distance_km or 0,
                                address=place.address,
                                importance_score=weight,
                            )
                            category_places.append(nearby_place)

                    except Exception as e:
                        logger.warning(f"Search failed for term '{term}': {e}")
                        continue

                # Remove duplicates and sort by distance
                unique_places = self._remove_duplicate_places(category_places)
                unique_places.sort(key=lambda x: x.distance_km)

                # Limit results
                results[category] = unique_places[:max_results]

            return results

        except Exception as e:
            logger.error(f"Nearby places search failed: {e}")
            raise NearbyPlacesError(f"Failed to find nearby places: {str(e)}")

    def _remove_duplicate_places(self, places: List[NearbyPlace]) -> List[NearbyPlace]:
        """Remove duplicate places based on name and proximity."""
        unique_places = []
        seen_names = set()

        for place in places:
            # Simple deduplication by name
            name_key = place.name.lower().strip()
            if name_key not in seen_names:
                seen_names.add(name_key)
                unique_places.append(place)

        return unique_places

    async def get_travel_time_matrix(
        self,
        origins: List[Tuple[float, float]],
        destinations: List[Tuple[float, float]],
        travel_mode: str = "Car",
    ) -> List[List[Optional[float]]]:
        """
        Calculate travel time matrix between multiple origins and destinations.

        Args:
            origins: List of (latitude, longitude) origin points
            destinations: List of (latitude, longitude) destination points
            travel_mode: Travel mode for calculations

        Returns:
            Matrix where matrix[i][j] is travel time from origin i to destination j
        """
        matrix = []

        try:
            for origin in origins:
                row = []
                for destination in destinations:
                    try:
                        route = await location_service.calculate_route(
                            origin, destination, travel_mode
                        )

                        # Apply traffic considerations
                        city = self._determine_city(origin, destination)
                        traffic_multiplier, _ = self._get_traffic_multiplier(city)

                        travel_time = route.duration_minutes * traffic_multiplier
                        row.append(travel_time)

                    except Exception as e:
                        logger.warning(
                            f"Matrix calculation failed for {origin} -> {destination}: {e}"
                        )
                        row.append(None)

                matrix.append(row)

                # Small delay between rows
                await asyncio.sleep(0.1)

            return matrix

        except Exception as e:
            logger.error(f"Travel time matrix calculation failed: {e}")
            raise DistanceCalculationError(
                f"Failed to calculate travel time matrix: {str(e)}"
            )

    def calculate_straight_line_distance(
        self, point1: Tuple[float, float], point2: Tuple[float, float]
    ) -> float:
        """
        Calculate straight-line distance between two points using Haversine formula.

        Args:
            point1: (latitude, longitude) of first point
            point2: (latitude, longitude) of second point

        Returns:
            Distance in kilometers
        """
        lat1, lng1 = math.radians(point1[0]), math.radians(point1[1])
        lat2, lng2 = math.radians(point2[0]), math.radians(point2[1])

        dlat = lat2 - lat1
        dlng = lng2 - lng1

        a = (
            math.sin(dlat / 2) ** 2
            + math.cos(lat1) * math.cos(lat2) * math.sin(dlng / 2) ** 2
        )
        c = 2 * math.asin(math.sqrt(a))

        # Earth's radius in kilometers
        r = 6371

        return c * r

    async def close(self):
        """Close connections."""
        return None


# Global instance
route_service = RouteService()
