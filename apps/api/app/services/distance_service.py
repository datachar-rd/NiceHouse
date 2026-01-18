"""Distance calculation and routing service for Dominican Republic."""

import asyncio
import logging
from decimal import Decimal
from typing import Any, Dict, List, Optional, Tuple

import aiohttp
from sqlalchemy import func
from sqlalchemy.orm import Session

from ..config import settings
from ..models.geography import DominicanMunicipality, PointOfInterest
from ..utils.exceptions import NiceHouseError
from ..utils.postgis_utils import DominicanGeographyUtils, PostGISUtils

logger = logging.getLogger(__name__)


class DistanceService:
    """Service for calculating distances and travel times in Dominican Republic."""

    def __init__(self, db: Session):
        self.db = db
        self.postgis = PostGISUtils()
        self.dr_utils = DominicanGeographyUtils()

    async def calculate_straight_line_distance(
        self,
        from_lat: float,
        from_lng: float,
        to_lat: float,
        to_lng: float,
        unit: str = "meters",
    ) -> Dict[str, Any]:
        """Calculate straight-line distance between two points."""
        try:
            # Validate coordinates
            if not (
                self.postgis.validate_dominican_coordinates(from_lat, from_lng)
                and self.postgis.validate_dominican_coordinates(to_lat, to_lng)
            ):
                raise NiceHouseError(
                    "INVALID_COORDINATES",
                    "Both coordinates must be within Dominican Republic",
                )

            # Use PostGIS for accurate calculation
            point1 = func.ST_SetSRID(func.ST_MakePoint(from_lng, from_lat), 4326)
            point2 = func.ST_SetSRID(func.ST_MakePoint(to_lng, to_lat), 4326)

            # Calculate distance using Geography type for accuracy
            distance_meters = self.db.query(
                func.ST_Distance(
                    func.cast(point1, "geography"), func.cast(point2, "geography")
                )
            ).scalar()

            distance_float = float(distance_meters)

            # Convert to requested unit
            distances = {
                "meters": distance_float,
                "kilometers": distance_float / 1000,
                "miles": distance_float * 0.000621371,
                "nautical_miles": distance_float * 0.000539957,
            }

            # Estimate travel time based on distance and terrain
            travel_times = self._estimate_travel_times(
                from_lat, from_lng, to_lat, to_lng, distance_float
            )

            return {
                "success": True,
                "data": {
                    "from": {"lat": from_lat, "lng": from_lng},
                    "to": {"lat": to_lat, "lng": to_lng},
                    "straight_line_distance": distances,
                    "primary_unit": unit,
                    "primary_distance": distances[unit],
                    "estimated_travel_times": travel_times,
                    "calculation_method": "postgis_geography",
                },
            }

        except NiceHouseError:
            raise
        except Exception as e:
            logger.error(f"Distance calculation error: {e}")
            raise NiceHouseError(
                "CALCULATION_ERROR", f"Distance calculation failed: {str(e)}"
            )

    async def calculate_distances_to_multiple_points(
        self,
        from_lat: float,
        from_lng: float,
        to_points: List[Tuple[float, float, str]],
        unit: str = "kilometers",
    ) -> Dict[str, Any]:
        """Calculate distances from one point to multiple destinations."""
        try:
            if not self.postgis.validate_dominican_coordinates(from_lat, from_lng):
                raise NiceHouseError(
                    "INVALID_COORDINATES", "Invalid origin coordinates"
                )

            results = []
            origin_point = func.ST_SetSRID(func.ST_MakePoint(from_lng, from_lat), 4326)

            for to_lat, to_lng, label in to_points:
                if not self.postgis.validate_dominican_coordinates(to_lat, to_lng):
                    results.append(
                        {
                            "label": label,
                            "coordinates": {"lat": to_lat, "lng": to_lng},
                            "error": "Invalid coordinates",
                        }
                    )
                    continue

                try:
                    dest_point = func.ST_SetSRID(
                        func.ST_MakePoint(to_lng, to_lat), 4326
                    )
                    distance_meters = self.db.query(
                        func.ST_Distance(
                            func.cast(origin_point, "geography"),
                            func.cast(dest_point, "geography"),
                        )
                    ).scalar()

                    distance_float = float(distance_meters)

                    # Convert to requested unit
                    if unit == "kilometers":
                        primary_distance = distance_float / 1000
                    elif unit == "miles":
                        primary_distance = distance_float * 0.000621371
                    else:
                        primary_distance = distance_float

                    travel_times = self._estimate_travel_times(
                        from_lat, from_lng, to_lat, to_lng, distance_float
                    )

                    results.append(
                        {
                            "label": label,
                            "coordinates": {"lat": to_lat, "lng": to_lng},
                            "distance": round(primary_distance, 2),
                            "unit": unit,
                            "distance_meters": round(distance_float, 2),
                            "estimated_travel_times": travel_times,
                        }
                    )

                except Exception as e:
                    logger.warning(f"Error calculating distance to {label}: {e}")
                    results.append(
                        {
                            "label": label,
                            "coordinates": {"lat": to_lat, "lng": to_lng},
                            "error": f"Calculation failed: {str(e)}",
                        }
                    )

            # Sort by distance
            valid_results = [r for r in results if "distance" in r]
            error_results = [r for r in results if "error" in r]
            valid_results.sort(key=lambda x: x["distance"])

            return {
                "success": True,
                "data": {
                    "origin": {"lat": from_lat, "lng": from_lng},
                    "destinations": valid_results + error_results,
                    "total_destinations": len(to_points),
                    "successful_calculations": len(valid_results),
                    "failed_calculations": len(error_results),
                    "unit": unit,
                },
            }

        except NiceHouseError:
            raise
        except Exception as e:
            logger.error(f"Multi-point distance calculation error: {e}")
            raise NiceHouseError(
                "CALCULATION_ERROR", f"Multi-point calculation failed: {str(e)}"
            )

    async def get_distances_to_major_cities(
        self, from_lat: float, from_lng: float, unit: str = "kilometers"
    ) -> Dict[str, Any]:
        """Calculate distances to major Dominican cities."""
        try:
            major_cities = [
                (18.4861, -69.9312, "Santo Domingo"),
                (19.4517, -70.6970, "Santiago"),
                (19.7930, -70.6914, "Puerto Plata"),
                (18.4273, -68.9728, "La Romana"),
                (18.5601, -68.3725, "Punta Cana"),
                (19.2056, -69.3364, "Samaná"),
                (18.2085, -71.1010, "Barahona"),
                (19.8486, -71.6556, "Monte Cristi"),
                (19.3933, -70.5256, "Moca"),
                (18.2794, -70.3314, "Baní"),
            ]

            return await self.calculate_distances_to_multiple_points(
                from_lat, from_lng, major_cities, unit
            )

        except Exception as e:
            logger.error(f"Major cities distance calculation error: {e}")
            raise NiceHouseError(
                "CALCULATION_ERROR", f"Major cities calculation failed: {str(e)}"
            )

    async def get_distances_to_airports(
        self, from_lat: float, from_lng: float, unit: str = "kilometers"
    ) -> Dict[str, Any]:
        """Calculate distances to Dominican airports."""
        try:
            airports = [
                (18.4297, -69.6689, "SDQ - Las Américas (Santo Domingo)"),
                (18.5674, -68.3634, "PUJ - Punta Cana International"),
                (19.4062, -70.6050, "STI - Cibao International (Santiago)"),
                (19.7579, -70.5703, "POP - Gregorio Luperón (Puerto Plata)"),
                (18.4508, -68.9117, "LRM - Casa de Campo (La Romana)"),
                (18.2512, -71.1395, "AZS - María Montez (Barahona)"),
                (19.2063, -69.4285, "EPS - Arroyo Barril (Samaná)"),
            ]

            result = await self.calculate_distances_to_multiple_points(
                from_lat, from_lng, airports, unit
            )

            # Add nearest airport info
            if result["data"]["destinations"]:
                nearest_airport = result["data"]["destinations"][0]
                result["data"]["nearest_airport"] = {
                    "name": nearest_airport["label"],
                    "distance": nearest_airport["distance"],
                    "unit": unit,
                    "coordinates": nearest_airport["coordinates"],
                    "estimated_drive_time": nearest_airport["estimated_travel_times"][
                        "car_minutes"
                    ],
                }

            return result

        except Exception as e:
            logger.error(f"Airport distance calculation error: {e}")
            raise NiceHouseError(
                "CALCULATION_ERROR", f"Airport calculation failed: {str(e)}"
            )

    async def find_properties_within_distance(
        self,
        from_lat: float,
        from_lng: float,
        max_distance_meters: float,
        poi_category: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Find properties within distance of a point or POI category."""
        try:
            from ..models.property import Property

            if not self.postgis.validate_dominican_coordinates(from_lat, from_lng):
                raise NiceHouseError("INVALID_COORDINATES", "Invalid coordinates")

            # If POI category specified, find properties near those POIs
            if poi_category:
                # Get POIs of the specified category
                pois = (
                    self.db.query(PointOfInterest)
                    .filter(
                        PointOfInterest.is_active == True,
                        PointOfInterest.category == poi_category,
                    )
                    .all()
                )

                if not pois:
                    return {
                        "success": True,
                        "data": {
                            "properties": [],
                            "message": f"No POIs found for category '{poi_category}'",
                        },
                    }

                # Find properties near any of these POIs
                property_ids = set()
                for poi in pois:
                    nearby_props = (
                        self.db.query(Property.id)
                        .filter(
                            Property.status == "active",
                            Property.location.isnot(None),
                            func.ST_DWithin(
                                func.cast(Property.location, "geography"),
                                func.cast(poi.location, "geography"),
                                max_distance_meters,
                            ),
                        )
                        .all()
                    )

                    property_ids.update([str(p.id) for p in nearby_props])

                properties_found = len(property_ids)

            else:
                # Find properties near the specified point
                center_point = func.ST_SetSRID(
                    func.ST_MakePoint(from_lng, from_lat), 4326
                )

                properties = self.db.query(Property).filter(
                    Property.status == "active",
                    Property.location.isnot(None),
                    func.ST_DWithin(
                        func.cast(Property.location, "geography"),
                        func.cast(center_point, "geography"),
                        max_distance_meters,
                    ),
                )

                properties_found = properties.count()

            return {
                "success": True,
                "data": {
                    "search_center": {"lat": from_lat, "lng": from_lng},
                    "max_distance_meters": max_distance_meters,
                    "max_distance_km": round(max_distance_meters / 1000, 2),
                    "poi_category": poi_category,
                    "properties_found": properties_found,
                    "message": f"Found {properties_found} properties within {max_distance_meters/1000:.1f}km",
                },
            }

        except NiceHouseError:
            raise
        except Exception as e:
            logger.error(f"Property distance search error: {e}")
            raise NiceHouseError(
                "SEARCH_ERROR", f"Property distance search failed: {str(e)}"
            )

    def _estimate_travel_times(
        self,
        from_lat: float,
        from_lng: float,
        to_lat: float,
        to_lng: float,
        distance_meters: float,
    ) -> Dict[str, int]:
        """Estimate travel times based on distance and Dominican road conditions."""

        distance_km = distance_meters / 1000

        # Determine if route involves major highways or cities
        is_major_route = self._is_major_route(from_lat, from_lng, to_lat, to_lng)
        is_urban = self._is_urban_route(from_lat, from_lng, to_lat, to_lng)

        # Base speeds (km/h) for different transport modes in DR
        if is_urban:
            # Urban/city driving
            car_speed = 25  # Traffic, lights, urban conditions
            motorcycle_speed = 35  # Can navigate traffic better
            bus_speed = 20  # Frequent stops
        elif is_major_route:
            # Major highways (Autopistas, DR-1, DR-2, etc.)
            car_speed = 80  # Good highway conditions
            motorcycle_speed = 70
            bus_speed = 60
        else:
            # Secondary roads, rural areas
            car_speed = 45  # Mixed conditions
            motorcycle_speed = 40
            bus_speed = 35

        # Calculate times in minutes
        car_minutes = round((distance_km / car_speed) * 60)
        motorcycle_minutes = round((distance_km / motorcycle_speed) * 60)
        bus_minutes = round((distance_km / bus_speed) * 60)
        walk_minutes = round((distance_km / 4) * 60)  # 4 km/h walking speed

        return {
            "car_minutes": car_minutes,
            "motorcycle_minutes": motorcycle_minutes,
            "bus_minutes": bus_minutes,
            "walking_minutes": walk_minutes,
            "car_hours": round(car_minutes / 60, 1) if car_minutes >= 60 else None,
            "route_type": (
                "urban" if is_urban else ("highway" if is_major_route else "secondary")
            ),
            "note": "Estimates based on Dominican road conditions and traffic patterns",
        }

    def _is_major_route(
        self, from_lat: float, from_lng: float, to_lat: float, to_lng: float
    ) -> bool:
        """Determine if route likely uses major highways."""

        # Major highway corridors in DR
        major_routes = [
            # Santo Domingo - Santiago corridor (DR-1)
            {"points": [(18.4861, -69.9312), (19.4517, -70.6970)], "tolerance": 0.3},
            # Santo Domingo - East corridor (DR-3 to Punta Cana)
            {"points": [(18.4861, -69.9312), (18.5601, -68.3725)], "tolerance": 0.2},
            # North coast (DR-5)
            {"points": [(19.4517, -70.6970), (19.7930, -70.6914)], "tolerance": 0.2},
            # South coast
            {"points": [(18.4861, -69.9312), (18.2085, -71.1010)], "tolerance": 0.3},
        ]

        # Check if route endpoints are near major highway corridors
        for route in major_routes:
            if self._point_near_corridor(
                from_lat, from_lng, route["points"], route["tolerance"]
            ) and self._point_near_corridor(
                to_lat, to_lng, route["points"], route["tolerance"]
            ):
                return True

        # Check if it's a long distance route (likely to use highways)
        distance_deg = ((from_lat - to_lat) ** 2 + (from_lng - to_lng) ** 2) ** 0.5
        if distance_deg > 1.0:  # Roughly > 100km
            return True

        return False

    def _is_urban_route(
        self, from_lat: float, from_lng: float, to_lat: float, to_lng: float
    ) -> bool:
        """Determine if route is within urban areas."""

        urban_areas = [
            # Greater Santo Domingo
            {"center": (18.4861, -69.9312), "radius": 0.15},
            # Santiago
            {"center": (19.4517, -70.6970), "radius": 0.10},
            # Puerto Plata
            {"center": (19.7930, -70.6914), "radius": 0.05},
            # La Romana
            {"center": (18.4273, -68.9728), "radius": 0.05},
            # San Pedro de Macorís
            {"center": (18.4617, -69.2975), "radius": 0.05},
        ]

        for urban in urban_areas:
            center_lat, center_lng = urban["center"]
            radius = urban["radius"]

            # Check if both points are within urban area
            from_distance = (
                (from_lat - center_lat) ** 2 + (from_lng - center_lng) ** 2
            ) ** 0.5
            to_distance = (
                (to_lat - center_lat) ** 2 + (to_lng - center_lng) ** 2
            ) ** 0.5

            if from_distance <= radius and to_distance <= radius:
                return True

        return False

    def _point_near_corridor(
        self,
        lat: float,
        lng: float,
        corridor_points: List[Tuple[float, float]],
        tolerance: float,
    ) -> bool:
        """Check if point is near a corridor defined by multiple points."""

        for point_lat, point_lng in corridor_points:
            distance = ((lat - point_lat) ** 2 + (lng - point_lng) ** 2) ** 0.5
            if distance <= tolerance:
                return True

        return False

    async def get_route_suggestions(
        self, from_lat: float, from_lng: float, to_lat: float, to_lng: float
    ) -> Dict[str, Any]:
        """Get route suggestions and tips for Dominican Republic."""
        try:
            # Calculate basic distance first
            distance_result = await self.calculate_straight_line_distance(
                from_lat, from_lng, to_lat, to_lng
            )

            if not distance_result["success"]:
                return distance_result

            distance_km = distance_result["data"]["straight_line_distance"][
                "kilometers"
            ]
            travel_times = distance_result["data"]["estimated_travel_times"]

            # Generate route suggestions
            suggestions = []

            # Determine major waypoints/routes
            if self._is_major_route(from_lat, from_lng, to_lat, to_lng):
                suggestions.append(
                    {
                        "route_type": "highway",
                        "description": "Use major highways (Autopistas) for faster travel",
                        "estimated_time": travel_times["car_minutes"],
                        "highways": self._get_likely_highways(
                            from_lat, from_lng, to_lat, to_lng
                        ),
                        "tips": [
                            "Highways have tolls - bring pesos or USD",
                            "Better road conditions but watch for speed limits",
                            "Gas stations available at regular intervals",
                        ],
                    }
                )

            if travel_times["car_minutes"] > 120:  # > 2 hours
                suggestions.append(
                    {
                        "route_type": "flight",
                        "description": "Consider domestic flight for long distances",
                        "note": "Check availability between major airports",
                        "airports": self._get_nearby_airports(
                            from_lat, from_lng, to_lat, to_lng
                        ),
                    }
                )

            # Add bus/public transport for common routes
            if distance_km > 50:
                suggestions.append(
                    {
                        "route_type": "bus",
                        "description": "Express bus services available on major routes",
                        "estimated_time": travel_times["bus_minutes"],
                        "tips": [
                            "Metro and Caribe Tours offer comfortable services",
                            "Book in advance for popular routes",
                            "Buses have AC and are generally reliable",
                        ],
                    }
                )

            # Add local context and warnings
            context = {
                "distance_category": self._categorize_distance(distance_km),
                "road_quality_warning": self._get_road_warnings(
                    from_lat, from_lng, to_lat, to_lng
                ),
                "best_travel_times": [
                    "Avoid rush hours in Santo Domingo (7-9 AM, 5-7 PM)",
                    "Early morning travel recommended for long distances",
                    "Avoid travel during heavy rains in mountainous areas",
                ],
                "fuel_and_services": {
                    "gas_stations": "Available in cities, plan for rural areas",
                    "tolls": "Major highways have toll booths (peajes)",
                    "emergency_services": "911 for emergencies, *120 for highway assistance",
                },
            }

            return {
                "success": True,
                "data": {
                    "origin": {"lat": from_lat, "lng": from_lng},
                    "destination": {"lat": to_lat, "lng": to_lng},
                    "straight_line_distance": distance_result["data"][
                        "straight_line_distance"
                    ],
                    "estimated_travel_times": travel_times,
                    "route_suggestions": suggestions,
                    "context": context,
                    "disclaimer": "Estimates based on general road conditions. Check current traffic and weather conditions.",
                },
            }

        except Exception as e:
            logger.error(f"Route suggestions error: {e}")
            raise NiceHouseError("ROUTE_ERROR", f"Route suggestions failed: {str(e)}")

    def _get_likely_highways(
        self, from_lat: float, from_lng: float, to_lat: float, to_lng: float
    ) -> List[str]:
        """Get likely highways for a route."""
        highways = []

        # Major highway corridors
        if abs(from_lat - 18.4861) < 0.5 and abs(to_lat - 19.4517) < 0.5:
            highways.append("Autopista Duarte (DR-1) - Santo Domingo to Santiago")

        if from_lng > -69.5 or to_lng > -69.5:
            highways.append("DR-3 - Eastern corridor to Punta Cana/La Romana")

        if from_lat > 19.0 and to_lat > 19.0:
            highways.append("DR-5 - North coast route")

        if not highways:
            highways.append("Secondary roads - check local conditions")

        return highways

    def _get_nearby_airports(
        self, from_lat: float, from_lng: float, to_lat: float, to_lng: float
    ) -> Dict[str, Any]:
        """Get airports near origin and destination."""
        airports = self.dr_utils.AIRPORTS

        nearby_origin = []
        nearby_destination = []

        for code, airport in airports.items():
            airport_lat, airport_lng = airport["coords"]

            # Check proximity to origin (within ~100km)
            from_distance = (
                (from_lat - airport_lat) ** 2 + (from_lng - airport_lng) ** 2
            ) ** 0.5
            if from_distance < 1.0:
                nearby_origin.append(f"{code} - {airport['name']}")

            # Check proximity to destination
            to_distance = (
                (to_lat - airport_lat) ** 2 + (to_lng - airport_lng) ** 2
            ) ** 0.5
            if to_distance < 1.0:
                nearby_destination.append(f"{code} - {airport['name']}")

        return {"near_origin": nearby_origin, "near_destination": nearby_destination}

    def _categorize_distance(self, distance_km: float) -> str:
        """Categorize distance for travel planning."""
        if distance_km < 20:
            return "local"
        elif distance_km < 100:
            return "regional"
        elif distance_km < 300:
            return "long_distance"
        else:
            return "cross_country"

    def _get_road_warnings(
        self, from_lat: float, from_lng: float, to_lat: float, to_lng: float
    ) -> List[str]:
        """Get road condition warnings for specific areas."""
        warnings = []

        # Mountain areas
        if (from_lat > 18.8 and from_lat < 19.5) or (to_lat > 18.8 and to_lat < 19.5):
            if (from_lng < -70.3 and from_lng > -71.5) or (
                to_lng < -70.3 and to_lng > -71.5
            ):
                warnings.append(
                    "Mountain roads - expect winding roads and elevation changes"
                )

        # Border areas
        if from_lng < -71.5 or to_lng < -71.5:
            warnings.append("Border region - check current security conditions")

        # Remote areas
        if (from_lat < 18.2 or to_lat < 18.2) or (from_lng > -68.5 or to_lng > -68.5):
            warnings.append("Remote areas - ensure vehicle is in good condition")

        if not warnings:
            warnings.append("Generally good road conditions expected")

        return warnings
