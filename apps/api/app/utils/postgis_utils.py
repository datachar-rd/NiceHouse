"""PostGIS utility functions for geospatial operations."""

import logging
from decimal import Decimal
from typing import Any, Dict, List, Optional, Tuple, Union

from geoalchemy2 import Geography, Geometry
from geoalchemy2.functions import (
    ST_X,
    ST_Y,
    ST_AsText,
    ST_Distance,
    ST_DWithin,
    ST_Intersects,
    ST_MakeEnvelope,
    ST_MakePoint,
    ST_SetSRID,
    ST_Transform,
    ST_Within,
)
from sqlalchemy import func, text
from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)


class PostGISUtils:
    """Utility class for PostGIS operations in NiceHouse RD."""

    @staticmethod
    def create_point(lat: float, lng: float, srid: int = 4326) -> str:
        """Create a PostGIS POINT from latitude and longitude."""
        return f"ST_SetSRID(ST_MakePoint({lng}, {lat}), {srid})"

    @staticmethod
    def create_point_wkt(lat: float, lng: float) -> str:
        """Create a WKT POINT string."""
        return f"POINT({lng} {lat})"

    @staticmethod
    def parse_coordinates(location_str: str) -> Tuple[float, float]:
        """Parse coordinates from various string formats."""
        try:
            # Handle "lat,lng" format
            if "," in location_str:
                parts = location_str.strip().split(",")
                lat = float(parts[0].strip())
                lng = float(parts[1].strip())
                return lat, lng

            # Handle "lat lng" format (space separated)
            parts = location_str.strip().split()
            if len(parts) == 2:
                lat = float(parts[0])
                lng = float(parts[1])
                return lat, lng

            raise ValueError("Invalid coordinate format")

        except (ValueError, IndexError) as e:
            raise ValueError(f"Cannot parse coordinates '{location_str}': {e}")

    @staticmethod
    def validate_dominican_coordinates(lat: float, lng: float) -> bool:
        """Validate that coordinates are within Dominican Republic bounds."""
        # Dominican Republic approximate bounds
        DR_BOUNDS = {
            "north": 19.9516,  # Northernmost point
            "south": 17.5447,  # Southernmost point
            "east": -68.3191,  # Easternmost point
            "west": -72.0133,  # Westernmost point
        }

        return (
            DR_BOUNDS["south"] <= lat <= DR_BOUNDS["north"]
            and DR_BOUNDS["west"] <= lng <= DR_BOUNDS["east"]
        )

    @staticmethod
    def calculate_bounding_box(
        center_lat: float, center_lng: float, radius_km: float
    ) -> Dict[str, float]:
        """Calculate bounding box for a given center point and radius."""
        # Approximate degrees per kilometer (varies by latitude)
        # At DR's latitude (~18-20°N), roughly:
        lat_deg_per_km = 1 / 111.32  # More consistent
        lng_deg_per_km = 1 / (
            111.32 * abs(center_lat * 0.017453)
        )  # Adjust for latitude

        lat_offset = radius_km * lat_deg_per_km
        lng_offset = radius_km * lng_deg_per_km

        return {
            "north": center_lat + lat_offset,
            "south": center_lat - lat_offset,
            "east": center_lng + lng_offset,
            "west": center_lng - lng_offset,
        }

    @classmethod
    def distance_query(
        cls,
        from_point_lat: float,
        from_point_lng: float,
        to_column: str,
        use_geography: bool = True,
    ) -> str:
        """Generate SQL for distance calculation between point and column."""
        if use_geography:
            # Use Geography for accurate distance in meters
            from_point = f"ST_SetSRID(ST_MakePoint({from_point_lng}, {from_point_lat}), 4326)::geography"
            return f"ST_Distance({from_point}, {to_column}::geography)"
        else:
            # Use Geometry for faster approximate distance in degrees
            from_point = (
                f"ST_SetSRID(ST_MakePoint({from_point_lng}, {from_point_lat}), 4326)"
            )
            return f"ST_Distance({from_point}, {to_column})"

    @classmethod
    def dwithin_query(
        cls,
        from_point_lat: float,
        from_point_lng: float,
        to_column: str,
        distance_meters: float,
        use_geography: bool = True,
    ) -> str:
        """Generate SQL for ST_DWithin query."""
        if use_geography:
            from_point = f"ST_SetSRID(ST_MakePoint({from_point_lng}, {from_point_lat}), 4326)::geography"
            return (
                f"ST_DWithin({from_point}, {to_column}::geography, {distance_meters})"
            )
        else:
            # Convert meters to approximate degrees for geometry
            degree_distance = distance_meters / 111320  # Rough conversion
            from_point = (
                f"ST_SetSRID(ST_MakePoint({from_point_lng}, {from_point_lat}), 4326)"
            )
            return f"ST_DWithin({from_point}, {to_column}, {degree_distance})"

    @classmethod
    def within_polygon_query(cls, polygon_wkt: str, point_column: str) -> str:
        """Generate SQL for ST_Within polygon query."""
        return f"ST_Within({point_column}, ST_GeomFromText('{polygon_wkt}', 4326))"

    @classmethod
    def intersects_polygon_query(cls, polygon_wkt: str, geometry_column: str) -> str:
        """Generate SQL for ST_Intersects polygon query."""
        return (
            f"ST_Intersects({geometry_column}, ST_GeomFromText('{polygon_wkt}', 4326))"
        )

    @classmethod
    def bbox_query(
        cls, north: float, south: float, east: float, west: float, geometry_column: str
    ) -> str:
        """Generate SQL for bounding box query."""
        envelope = f"ST_MakeEnvelope({west}, {south}, {east}, {north}, 4326)"
        return f"ST_Intersects({geometry_column}, {envelope})"

    @staticmethod
    def optimize_spatial_query_order() -> List[str]:
        """Return optimal order for spatial query conditions."""
        return [
            "bounding_box",  # Fastest - uses spatial index
            "administrative",  # Fast - indexed lookups
            "dwithin",  # Medium - spatial index with distance
            "distance_calc",  # Slowest - calculation intensive
            "complex_geometry",  # Slowest - complex geometric operations
        ]

    @staticmethod
    def get_spatial_reference_systems() -> Dict[str, Dict]:
        """Get common spatial reference systems used in Dominican Republic."""
        return {
            "WGS84": {
                "srid": 4326,
                "name": "WGS 84",
                "description": "World Geodetic System 1984",
                "units": "degrees",
                "use_case": "GPS coordinates, web mapping",
            },
            "UTM_19N": {
                "srid": 32619,
                "name": "WGS 84 / UTM zone 19N",
                "description": "Universal Transverse Mercator Zone 19 North",
                "units": "meters",
                "use_case": "Accurate distance/area calculations in DR",
            },
            "WGS84_GEOGRAPHY": {
                "srid": 4326,
                "name": "WGS 84 Geography",
                "description": "WGS 84 with geography type for accurate distances",
                "units": "meters",
                "use_case": "Accurate distance calculations without projection",
            },
        }

    @classmethod
    def estimate_query_performance(
        cls, query_type: str, result_estimate: int
    ) -> Dict[str, Any]:
        """Estimate query performance characteristics."""
        performance_profiles = {
            "radius_search": {
                "index_usage": "GIST spatial index",
                "complexity": "O(log n)",
                "memory": "low",
                "typical_ms": 10 + (result_estimate * 0.1),
            },
            "polygon_search": {
                "index_usage": "GIST spatial index + geometry calculation",
                "complexity": "O(log n * polygon_complexity)",
                "memory": "medium",
                "typical_ms": 20 + (result_estimate * 0.2),
            },
            "bbox_search": {
                "index_usage": "GIST spatial index",
                "complexity": "O(log n)",
                "memory": "low",
                "typical_ms": 5 + (result_estimate * 0.05),
            },
            "distance_calculation": {
                "index_usage": "Full table scan if no spatial filter",
                "complexity": "O(n)",
                "memory": "medium",
                "typical_ms": 100 + (result_estimate * 1.0),
            },
            "nearest_neighbor": {
                "index_usage": "GIST spatial index with KNN",
                "complexity": "O(log n)",
                "memory": "low",
                "typical_ms": 15 + (result_estimate * 0.1),
            },
        }

        return performance_profiles.get(
            query_type,
            {
                "index_usage": "unknown",
                "complexity": "unknown",
                "memory": "unknown",
                "typical_ms": result_estimate * 0.5,
            },
        )

    @staticmethod
    def generate_spatial_index_sql(
        table_name: str, geometry_column: str, index_name: Optional[str] = None
    ) -> str:
        """Generate SQL to create spatial index."""
        if not index_name:
            index_name = f"idx_{table_name}_{geometry_column}_gist"

        return f"""
        CREATE INDEX CONCURRENTLY IF NOT EXISTS {index_name}
        ON {table_name} USING GIST ({geometry_column});
        """

    @staticmethod
    def generate_analyze_sql(table_name: str) -> str:
        """Generate SQL to analyze table for better query planning."""
        return f"ANALYZE {table_name};"

    @staticmethod
    def convert_meters_to_degrees(meters: float, latitude: float) -> float:
        """Convert meters to degrees at given latitude (approximate)."""
        # At the equator: 1 degree ≈ 111,320 meters
        # Longitude degrees get smaller as you move away from equator
        lat_factor = abs(latitude * 0.017453)  # Convert to radians
        meters_per_degree = 111320 * abs(latitude)

        return meters / meters_per_degree

    @staticmethod
    def convert_degrees_to_meters(degrees: float, latitude: float) -> float:
        """Convert degrees to meters at given latitude (approximate)."""
        lat_factor = abs(latitude * 0.017453)
        meters_per_degree = 111320 * abs(latitude)

        return degrees * meters_per_degree

    @classmethod
    def build_proximity_search_sql(
        cls,
        base_table: str,
        geometry_column: str,
        center_lat: float,
        center_lng: float,
        radius_meters: float,
        additional_filters: Optional[List[str]] = None,
        order_by_distance: bool = True,
        limit: Optional[int] = None,
    ) -> str:
        """Build complete proximity search SQL."""

        # Validate coordinates
        if not cls.validate_dominican_coordinates(center_lat, center_lng):
            raise ValueError("Coordinates outside Dominican Republic bounds")

        # Build distance and within clauses
        distance_calc = cls.distance_query(center_lat, center_lng, geometry_column)
        dwithin_clause = cls.dwithin_query(
            center_lat, center_lng, geometry_column, radius_meters
        )

        # Start building query
        sql_parts = [
            f"SELECT *",
            f"  , ({distance_calc}) as distance_meters" if order_by_distance else "",
            f"FROM {base_table}",
            f"WHERE {dwithin_clause}",
        ]

        # Add additional filters
        if additional_filters:
            for filter_clause in additional_filters:
                sql_parts.append(f"  AND {filter_clause}")

        # Add ordering
        if order_by_distance:
            sql_parts.append("ORDER BY distance_meters ASC")

        # Add limit
        if limit:
            sql_parts.append(f"LIMIT {limit}")

        return "\n".join(part for part in sql_parts if part)


class DominicanGeographyUtils:
    """Dominican Republic specific geography utilities."""

    # Major cities and their coordinates
    MAJOR_CITIES = {
        "santo_domingo": (18.4861, -69.9312),
        "santiago": (19.4517, -70.6970),
        "puerto_plata": (19.7930, -70.6914),
        "la_romana": (18.4273, -68.9728),
        "punta_cana": (18.5601, -68.3725),
        "samana": (19.2056, -69.3364),
        "barahona": (18.2085, -71.1010),
        "monte_cristi": (19.8486, -71.6556),
    }

    # Dominican airports with codes and coordinates
    AIRPORTS = {
        "SDQ": {
            "name": "Las Américas International Airport",
            "coords": (18.4297, -69.6689),
            "city": "Santo Domingo",
        },
        "STI": {
            "name": "Cibao International Airport",
            "coords": (19.4062, -70.6050),
            "city": "Santiago",
        },
        "POP": {
            "name": "Gregorio Luperón International Airport",
            "coords": (19.7579, -70.5703),
            "city": "Puerto Plata",
        },
        "PUJ": {
            "name": "Punta Cana International Airport",
            "coords": (18.5674, -68.3634),
            "city": "Punta Cana",
        },
        "LRM": {
            "name": "Casa de Campo International Airport",
            "coords": (18.4508, -68.9117),
            "city": "La Romana",
        },
        "AZS": {
            "name": "María Montez International Airport",
            "coords": (18.2512, -71.1395),
            "city": "Barahona",
        },
        "EPS": {
            "name": "Arroyo Barril Airport",
            "coords": (19.2063, -69.4285),
            "city": "Samaná",
        },
    }

    # Tourist zones and their typical radius for searches
    TOURIST_ZONES = {
        "punta_cana_bavaro": {"center": (18.5601, -68.3725), "radius_km": 15},
        "puerto_plata_costa_dorada": {"center": (19.7930, -70.6914), "radius_km": 20},
        "samana_peninsula": {"center": (19.2056, -69.3364), "radius_km": 25},
        "santo_domingo_colonial": {"center": (18.4739, -69.8817), "radius_km": 5},
        "la_romana_casa_campo": {"center": (18.4273, -68.9728), "radius_km": 10},
        "barahona_south": {"center": (18.2085, -71.1010), "radius_km": 30},
    }

    @classmethod
    def get_nearest_airport(cls, lat: float, lng: float) -> Dict[str, Any]:
        """Find nearest airport to given coordinates."""
        min_distance = float("inf")
        nearest_airport = None

        for code, airport_info in cls.AIRPORTS.items():
            airport_lat, airport_lng = airport_info["coords"]
            # Simple distance calculation (not great circle, but sufficient for DR)
            distance = ((lat - airport_lat) ** 2 + (lng - airport_lng) ** 2) ** 0.5

            if distance < min_distance:
                min_distance = distance
                nearest_airport = {
                    "code": code,
                    "name": airport_info["name"],
                    "city": airport_info["city"],
                    "coords": airport_info["coords"],
                    "approximate_distance_deg": distance,
                }

        return nearest_airport

    @classmethod
    def get_tourist_zone(
        cls, lat: float, lng: float, tolerance_km: float = 5.0
    ) -> Optional[Dict[str, Any]]:
        """Determine if coordinates fall within a known tourist zone."""
        for zone_name, zone_info in cls.TOURIST_ZONES.items():
            center_lat, center_lng = zone_info["center"]
            zone_radius = zone_info["radius_km"]

            # Simple distance check (approximate)
            distance_deg = ((lat - center_lat) ** 2 + (lng - center_lng) ** 2) ** 0.5
            distance_km = distance_deg * 111.32  # Rough conversion

            if distance_km <= (zone_radius + tolerance_km):
                return {
                    "zone": zone_name,
                    "center": zone_info["center"],
                    "radius_km": zone_radius,
                    "distance_from_center_km": distance_km,
                }

        return None

    @staticmethod
    def get_province_search_priority() -> List[str]:
        """Get provinces in order of real estate search priority."""
        return [
            "Distrito Nacional",  # Santo Domingo city
            "Santo Domingo",  # Santo Domingo province
            "Santiago",  # Second largest city
            "La Altagracia",  # Punta Cana area
            "Puerto Plata",  # North coast tourism
            "La Romana",  # Casa de Campo area
            "San Cristóbal",  # Close to capital
            "Samaná",  # Peninsula tourism
            "La Vega",  # Central valley
            "San Pedro de Macorís",  # East region
            "Peravia",  # Baní area
            "Duarte",  # San Francisco de Macorís
            "Espaillat",  # Moca area
            "María Trinidad Sánchez",  # Nagua area
            "Barahona",  # Southwest coast
            "Monte Cristi",  # Northwest
            "Azua",  # South-central
            "Valverde",  # Mao area
            "Monseñor Nouel",  # Bonao area
            "Hermanas Mirabal",  # Salcedo area
            "Sánchez Ramírez",  # Cotuí area
            "Hato Mayor",  # Eastern interior
            "El Seibo",  # Eastern region
            "Monte Plata",  # Eastern region
            "San José de Ocoa",  # Southern mountains
            "San Juan",  # Western region
            "Elías Piña",  # Western border
            "Dajabón",  # Northwestern border
            "Santiago Rodríguez",  # Northwestern interior
            "Independencia",  # Southwestern border
            "Baoruco",  # Southern region
            "Pedernales",  # Southwestern tip
        ]

    @classmethod
    def categorize_location_by_market(cls, lat: float, lng: float) -> Dict[str, str]:
        """Categorize location by real estate market characteristics."""

        # Check tourist zones first
        tourist_zone = cls.get_tourist_zone(lat, lng)
        if tourist_zone:
            return {
                "market_type": "tourism",
                "category": "high_tourism",
                "characteristics": "Vacation rentals, expat-friendly, tourism-driven economy",
            }

        # Check proximity to major cities
        for city_name, (city_lat, city_lng) in cls.MAJOR_CITIES.items():
            distance_deg = ((lat - city_lat) ** 2 + (lng - city_lng) ** 2) ** 0.5
            distance_km = distance_deg * 111.32

            if distance_km <= 10:  # Within 10km of major city
                if city_name == "santo_domingo":
                    return {
                        "market_type": "urban_capital",
                        "category": "metropolitan",
                        "characteristics": "Business district, high density, diverse property types",
                    }
                elif city_name == "santiago":
                    return {
                        "market_type": "urban_secondary",
                        "category": "major_city",
                        "characteristics": "Regional center, business opportunities, growing market",
                    }
                else:
                    return {
                        "market_type": "urban_regional",
                        "category": "regional_center",
                        "characteristics": "Regional market, mixed residential/commercial",
                    }

        # Default to rural/suburban
        return {
            "market_type": "rural_suburban",
            "category": "emerging",
            "characteristics": "Developing area, lower prices, growth potential",
        }
