"""Amazon Location Service integration for maps and geocoding."""

import asyncio
import json
import logging
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple

import boto3
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError
from pydantic import BaseModel, Field

from app.config import get_settings
from app.utils.exceptions import NiceHouseError

logger = logging.getLogger(__name__)
settings = get_settings()


class LocationServiceError(NiceHouseError):
    """Base exception for Location Service errors."""

    error_code = "LOCATION_SERVICE_ERROR"


class GeocodingError(LocationServiceError):
    """Exception for geocoding errors."""

    error_code = "GEOCODING_ERROR"


class RouteCalculationError(LocationServiceError):
    """Exception for route calculation errors."""

    error_code = "ROUTE_CALCULATION_ERROR"


class GeocodeResult(BaseModel):
    """Geocoding result model."""

    address: str
    latitude: float
    longitude: float
    confidence: float = Field(ge=0.0, le=1.0)
    place_id: Optional[str] = None
    country: str = "DO"  # Dominican Republic
    region: Optional[str] = None
    municipality: Optional[str] = None
    postal_code: Optional[str] = None
    street_number: Optional[str] = None
    street_name: Optional[str] = None


class RouteResult(BaseModel):
    """Route calculation result model."""

    distance_km: float
    duration_minutes: float
    geometry: List[List[float]]  # List of [lng, lat] coordinates
    summary: str
    legs: List[Dict[str, Any]] = []


class PlaceSearchResult(BaseModel):
    """Place search result model."""

    name: str
    latitude: float
    longitude: float
    category: str
    address: Optional[str] = None
    distance_km: Optional[float] = None


class LocationServiceClient:
    """Amazon Location Service client with caching and error handling."""

    def __init__(self):
        """Initialize the Location Service client."""
        self.settings = get_settings()

        # Configure boto3 client with enhanced retries and error handling
        config = Config(
            region_name=self.settings.aws.location_region,
            retries={
                "max_attempts": 5,  # Increased for better reliability
                "mode": "adaptive",
                "total_max_attempts": 5,
            },
            max_pool_connections=50,
            connect_timeout=10,
            read_timeout=30,
            parameter_validation=True,
        )

        # Initialize AWS clients with proper error handling
        try:
            self.location_client = boto3.client(
                "location",
                aws_access_key_id=self.settings.aws.access_key_id,
                aws_secret_access_key=(
                    self.settings.aws.secret_access_key.get_secret_value()
                    if self.settings.aws.secret_access_key
                    else None
                ),
                region_name=self.settings.aws.location_region,
                config=config,
            )

            # Validate client configuration
            self._validate_client_configuration()

        except Exception as e:
            logger.error(f"Failed to initialize Location Service client: {e}")
            raise LocationServiceError(
                f"Location Service initialization failed: {str(e)}"
            )

        # Cache disabled (Redis removed)
        self.cache_ttl = 0

        # Dominican Republic bounds for validation
        self.dr_bounds = {
            "min_lat": 17.5,
            "max_lat": 19.9,
            "min_lng": -72.0,
            "max_lng": -68.3,
        }

    def _validate_client_configuration(self):
        """Validate that the Location Service client is properly configured."""
        try:
            # Verify required settings are present
            if not self.settings.aws.location_map_name:
                raise LocationServiceError("AWS_LOCATION_MAP_NAME is not configured")
            if not self.settings.aws.location_place_index:
                raise LocationServiceError("AWS_LOCATION_PLACE_INDEX is not configured")
            if not self.settings.aws.location_route_calculator:
                raise LocationServiceError(
                    "AWS_LOCATION_ROUTE_CALCULATOR is not configured"
                )
            if not self.settings.aws.location_region:
                raise LocationServiceError("AWS_LOCATION_REGION is not configured")

            # Test basic connectivity (this doesn't consume API calls)
            try:
                # This is a lightweight operation that validates credentials and region
                self.location_client.list_maps(MaxResults=1)
                logger.info(
                    "Location Service client configuration validated successfully"
                )
            except ClientError as e:
                error_code = e.response["Error"]["Code"]
                if error_code in [
                    "UnauthorizedOperation",
                    "InvalidUserID.NotFound",
                    "AccessDenied",
                ]:
                    logger.warning(
                        f"Location Service authentication issue: {error_code}"
                    )
                    # Don't fail initialization for auth issues - they might be resolved later
                else:
                    logger.warning(
                        f"Location Service connectivity test failed: {error_code}"
                    )
            except Exception as e:
                logger.warning(f"Location Service connectivity test failed: {e}")

        except Exception as e:
            logger.error(f"Location Service configuration validation failed: {e}")
            raise

    async def _get_redis_client(self):
        """Redis removed: no cache client."""
        return None

    def _is_in_dominican_republic(self, lat: float, lng: float) -> bool:
        """Check if coordinates are within Dominican Republic bounds."""
        return (
            self.dr_bounds["min_lat"] <= lat <= self.dr_bounds["max_lat"]
            and self.dr_bounds["min_lng"] <= lng <= self.dr_bounds["max_lng"]
        )

    def _validate_dominican_address(self, address: str) -> bool:
        """Validate if address appears to be Dominican with enhanced validation."""
        dominican_keywords = [
            # Major cities
            "santo domingo",
            "santiago",
            "puerto plata",
            "la romana",
            "san pedro de macoris",
            "barahona",
            "moca",
            "san francisco de macoris",
            "higüey",
            "bonao",
            "azua",
            "bani",
            "mao",
            "nagua",
            "monte cristi",
            "san cristóbal",
            "la vega",
            "constanza",
            "jarabacoa",
            "samaná",
            "sosúa",
            "cabarete",
            "bávaro",
            "punta cana",
            "cap cana",
            # Provinces
            "distrito nacional",
            "santo domingo este",
            "santo domingo oeste",
            "santo domingo norte",
            "santiago rodriguez",
            "valverde",
            "monte plata",
            "san josé de ocoa",
            "peravia",
            "san juan",
            "elías piña",
            "dajabón",
            "montecristi",
            "puerto plata",
            "espaillat",
            "hermanas mirabal",
            "duarte",
            "maría trinidad sánchez",
            "samaná",
            "la altagracia",
            "el seibo",
            "hato mayor",
            "san pedro de macorís",
            "la romana",
            "independencia",
            "baoruco",
            "barahona",
            "pedernales",
            "azua",
            "san juan",
            "elías piña",
            "la vega",
            "monseñor nouel",
            "sánchez ramírez",
            # Common sectors and neighborhoods
            "zona colonial",
            "piantini",
            "naco",
            "bella vista",
            "gazcue",
            "los cacicazgos",
            "serrallés",
            "mirador sur",
            "mirador norte",
            "los prados",
            "arroyo hondo",
            "los jardines",
            "los ríos",
            "ensanche ozama",
            "villa mella",
            "los alcarrizos",
            "pedro brand",
            "boca chica",
            "juan dolio",
            "guayacanes",
            "villa hermosa",
            "villa francisca",
            "ciudad nueva",
            "san carlos",
            "villa consuelo",
            "villa juana",
            "ensanche luperón",
            "ensanche quisqueya",
            "los mina",
            "villa duarte",
            "invivienda",
            "villa agrícola",
            # Country identifiers
            "república dominicana",
            "dominican republic",
            "rd",
            "do",
            "dom",
            # Common street types in DR
            "calle",
            "avenida",
            "autopista",
            "malecón",
            "carretera",
            "paseo",
            "plaza",
            "parque",
            "sector",
            "urbanización",
            "residencial",
            "conjunto",
            "villa",
            "ensanche",
        ]

        address_lower = address.lower()

        # Remove accents for better matching
        accent_map = {
            "á": "a",
            "é": "e",
            "í": "i",
            "ó": "o",
            "ú": "u",
            "ñ": "n",
            "ü": "u",
            "ç": "c",
        }
        for accented, plain in accent_map.items():
            address_lower = address_lower.replace(accented, plain)

        # Check for Dominican keywords
        keyword_matches = sum(
            1 for keyword in dominican_keywords if keyword in address_lower
        )

        # Enhanced validation logic
        if keyword_matches >= 2:  # Multiple Dominican indicators
            return True
        elif keyword_matches == 1:
            # Single match - check for additional Dominican patterns
            dominican_patterns = [
                r"\b(calle|ave|avenida)\s+[a-z\s]+\d*",  # Street patterns
                r"\bsector\s+[a-z\s]+",  # Sector patterns
                r"\burb\s+[a-z\s]+",  # Urbanization patterns
                r"\d{5}",  # Dominican postal codes (5 digits)
                r"\b(norte|sur|este|oeste)\b",  # Cardinal directions
            ]

            import re

            for pattern in dominican_patterns:
                if re.search(pattern, address_lower):
                    return True

        return keyword_matches > 0

    async def _cache_get(self, key: str) -> Optional[str]:
        return None

    async def _cache_set(self, key: str, value: str, ttl: int = None) -> None:
        return None

    async def _cache_get_multiple(self, keys: List[str]) -> Dict[str, Optional[str]]:
        return {key: None for key in keys}

    async def _get_cache_stats(self) -> Dict[str, Any]:
        return {
            "requests_today": 0,
            "requests_yesterday": 0,
            "cache_ttl": self.cache_ttl,
        }

    async def geocode(
        self, address: str, bias_position: Optional[Tuple[float, float]] = None
    ) -> GeocodeResult:
        """
        Geocode an address to coordinates with enhanced Dominican Republic validation.

        Args:
            address: Address to geocode
            bias_position: Optional (lat, lng) to bias results towards

        Returns:
            GeocodeResult with coordinates and metadata

        Raises:
            GeocodingError: If geocoding fails
        """
        # Validate Dominican address format
        if not self._validate_dominican_address(address):
            logger.warning(f"Address does not appear to be Dominican: {address}")
            # Still proceed but with lower confidence expectation

        # Normalize address for better caching
        normalized_address = self._normalize_address_for_cache(address)

        # Enhanced cache key with bias position
        bias_key = (
            f"{bias_position[0]:.4f},{bias_position[1]:.4f}"
            if bias_position
            else "no_bias"
        )
        cache_key = f"geocode:v2:{hash(normalized_address)}:{bias_key}"

        # Check cache first
        cached_result = await self._cache_get(cache_key)
        if cached_result:
            try:
                data = json.loads(cached_result)
                logger.debug(f"Cache hit for geocoding: {address[:50]}...")
                return GeocodeResult(**data)
            except Exception as e:
                logger.warning(f"Cache parse error: {e}")

        try:
            # Prepare search parameters with enhanced Dominican focus
            search_params = {
                "IndexName": self.settings.aws.location_place_index,
                "Text": address,
                "MaxResults": 3,  # Get multiple results for better validation
                "FilterCountries": ["DOM"],  # Dominican Republic ISO code
            }

            # Add bias position if provided (prefer Dominican cities)
            if bias_position:
                search_params["BiasPosition"] = [
                    bias_position[1],
                    bias_position[0],
                ]  # [lng, lat]
            else:
                # Default bias towards Santo Domingo
                search_params["BiasPosition"] = [-69.9312, 18.4861]

            # Call Amazon Location Service with retry logic
            max_retries = 3
            response = None
            for attempt in range(max_retries):
                try:
                    response = self.location_client.search_place_index_for_text(
                        **search_params
                    )
                    break
                except ClientError as e:
                    error_code = e.response["Error"]["Code"]
                    if (
                        error_code in ["Throttling", "ThrottlingException"]
                        and attempt < max_retries - 1
                    ):
                        # Exponential backoff for throttling
                        wait_time = (2**attempt) * 0.5
                        logger.warning(
                            f"Geocoding throttled, retrying in {wait_time}s (attempt {attempt + 1})"
                        )
                        await asyncio.sleep(wait_time)
                        continue
                    else:
                        raise

            if not response or not response.get("Results"):
                raise GeocodingError(f"No results found for address: {address}")

            # Select best result with Dominican validation
            best_result = self._select_best_dominican_result(
                response["Results"], address
            )
            place = best_result["Place"]

            # Extract coordinates
            geometry = place["Geometry"]["Point"]
            lng, lat = geometry[0], geometry[1]

            # Validate coordinates are in Dominican Republic
            if not self._is_in_dominican_republic(lat, lng):
                logger.warning(f"Geocoded coordinates outside DR bounds: {lat}, {lng}")
                # Still proceed but mark with lower confidence
                confidence = min(0.5, best_result.get("Relevance", 0.0))
            else:
                confidence = best_result.get("Relevance", 0.0)

            # Build result with enhanced metadata
            geocode_result = GeocodeResult(
                address=place.get("Label", address),
                latitude=lat,
                longitude=lng,
                confidence=confidence,
                place_id=place.get("PlaceId"),
                country="DO",
                region=place.get("Region"),
                municipality=place.get("Municipality"),
                postal_code=place.get("PostalCode"),
                street_number=place.get("AddressNumber"),
                street_name=place.get("Street"),
            )

            # Cache the result with appropriate TTL
            cache_ttl = self._get_cache_ttl_for_result(geocode_result)
            await self._cache_set(
                cache_key, geocode_result.model_dump_json(), ttl=cache_ttl
            )

            logger.info(
                f"Geocoded address '{address}' to {lat}, {lng} (confidence: {confidence:.2f})"
            )
            return geocode_result

        except ClientError as e:
            error_code = e.response["Error"]["Code"]
            error_message = e.response["Error"]["Message"]
            logger.error(f"AWS Location Service error: {error_code} - {error_message}")
            raise GeocodingError(f"Geocoding failed: {error_message}")
        except Exception as e:
            logger.error(f"Unexpected geocoding error: {e}")
            raise GeocodingError(f"Geocoding failed: {str(e)}")

    def _normalize_address_for_cache(self, address: str) -> str:
        """Normalize address for consistent caching."""
        # Convert to lowercase and remove extra spaces
        normalized = " ".join(address.lower().split())

        # Remove common variations that don't affect geocoding
        replacements = {
            "república dominicana": "rd",
            "dominican republic": "rd",
            "santo domingo de guzmán": "santo domingo",
            "santiago de los caballeros": "santiago",
            "san pedro de macorís": "san pedro de macoris",
            "san francisco de macorís": "san francisco de macoris",
        }

        for old, new in replacements.items():
            normalized = normalized.replace(old, new)

        return normalized

    def _select_best_dominican_result(
        self, results: List[Dict], original_address: str
    ) -> Dict:
        """Select the best result for Dominican Republic addresses."""
        if len(results) == 1:
            return results[0]

        # Score results based on Dominican relevance
        scored_results = []
        for result in results:
            place = result["Place"]
            score = result.get("Relevance", 0.0)

            # Boost score for results within DR bounds
            geometry = place["Geometry"]["Point"]
            lng, lat = geometry[0], geometry[1]
            if self._is_in_dominican_republic(lat, lng):
                score += 0.2

            # Boost score for Dominican administrative divisions
            if place.get("Region") in [
                "Distrito Nacional",
                "Santo Domingo",
                "Santiago",
            ]:
                score += 0.1

            # Boost score for complete address information
            if place.get("Street") and place.get("Municipality"):
                score += 0.1

            scored_results.append((score, result))

        # Return highest scoring result
        scored_results.sort(key=lambda x: x[0], reverse=True)
        return scored_results[0][1]

    def _get_cache_ttl_for_result(self, result: GeocodeResult) -> int:
        """Get appropriate cache TTL based on result quality."""
        base_ttl = self.cache_ttl

        # High confidence results cache longer
        if result.confidence >= 0.9:
            return base_ttl * 2  # 2 hours
        elif result.confidence >= 0.7:
            return base_ttl  # 1 hour
        else:
            return base_ttl // 2  # 30 minutes

        return base_ttl

    async def reverse_geocode(self, latitude: float, longitude: float) -> GeocodeResult:
        """
        Reverse geocode coordinates to address with enhanced Dominican Republic support.

        Args:
            latitude: Latitude coordinate
            longitude: Longitude coordinate

        Returns:
            GeocodeResult with address and metadata

        Raises:
            GeocodingError: If reverse geocoding fails
        """
        # Validate coordinates with enhanced error message
        if not self._is_in_dominican_republic(latitude, longitude):
            raise GeocodingError(
                f"Coordinates ({latitude}, {longitude}) are outside Dominican Republic bounds. "
                f"Valid range: lat {self.dr_bounds['min_lat']}-{self.dr_bounds['max_lat']}, "
                f"lng {self.dr_bounds['min_lng']}-{self.dr_bounds['max_lng']}"
            )

        # Enhanced cache key with precision
        cache_key = f"reverse_geocode:v2:{latitude:.6f},{longitude:.6f}"

        # Check cache first
        cached_result = await self._cache_get(cache_key)
        if cached_result:
            try:
                data = json.loads(cached_result)
                logger.debug(
                    f"Cache hit for reverse geocoding: {latitude}, {longitude}"
                )
                return GeocodeResult(**data)
            except Exception as e:
                logger.warning(f"Cache parse error: {e}")

        try:
            # Call Amazon Location Service with multiple results for better accuracy
            response = self.location_client.search_place_index_for_position(
                IndexName=self.settings.aws.location_place_index,
                Position=[longitude, latitude],  # [lng, lat]
                MaxResults=3,  # Get multiple results for better selection
            )

            if not response.get("Results"):
                # Try with a slightly larger search radius by adjusting precision
                logger.warning(
                    f"No exact address found for {latitude}, {longitude}, trying nearby search"
                )

                # Fallback: search for nearby places
                nearby_places = await self._find_nearby_address_fallback(
                    latitude, longitude
                )
                if nearby_places:
                    return nearby_places

                raise GeocodingError(
                    f"No address found for coordinates: {latitude}, {longitude}"
                )

            # Select best result for Dominican context
            best_result = self._select_best_reverse_geocode_result(
                response["Results"], latitude, longitude
            )
            place = best_result["Place"]

            # Build enhanced result with Dominican context
            formatted_address = self._format_dominican_address(place)

            geocode_result = GeocodeResult(
                address=formatted_address,
                latitude=latitude,
                longitude=longitude,
                confidence=best_result.get("Relevance", 0.0),
                place_id=place.get("PlaceId"),
                country="DO",
                region=place.get("Region"),
                municipality=place.get("Municipality"),
                postal_code=place.get("PostalCode"),
                street_number=place.get("AddressNumber"),
                street_name=place.get("Street"),
            )

            # Cache with appropriate TTL based on result quality
            cache_ttl = self._get_cache_ttl_for_result(geocode_result)
            await self._cache_set(
                cache_key, geocode_result.model_dump_json(), ttl=cache_ttl
            )

            logger.info(
                f"Reverse geocoded {latitude}, {longitude} to '{geocode_result.address}' (confidence: {geocode_result.confidence:.2f})"
            )
            return geocode_result

        except ClientError as e:
            error_code = e.response["Error"]["Code"]
            error_message = e.response["Error"]["Message"]
            logger.error(f"AWS Location Service error: {error_code} - {error_message}")
            raise GeocodingError(f"Reverse geocoding failed: {error_message}")
        except Exception as e:
            logger.error(f"Unexpected reverse geocoding error: {e}")
            raise GeocodingError(f"Reverse geocoding failed: {str(e)}")

    def _select_best_reverse_geocode_result(
        self, results: List[Dict], lat: float, lng: float
    ) -> Dict:
        """Select the best reverse geocoding result for Dominican context."""
        if len(results) == 1:
            return results[0]

        scored_results = []
        for result in results:
            place = result["Place"]
            score = result.get("Relevance", 0.0)

            # Prefer results with street-level information
            if place.get("Street"):
                score += 0.3
            if place.get("AddressNumber"):
                score += 0.2

            # Prefer results with complete administrative info
            if place.get("Municipality"):
                score += 0.2
            if place.get("Region"):
                score += 0.1

            # Prefer results in major Dominican cities
            municipality = place.get("Municipality", "").lower()
            if any(
                city in municipality
                for city in ["santo domingo", "santiago", "puerto plata"]
            ):
                score += 0.1

            scored_results.append((score, result))

        scored_results.sort(key=lambda x: x[0], reverse=True)
        return scored_results[0][1]

    def _format_dominican_address(self, place: Dict) -> str:
        """Format address in Dominican Republic style."""
        components = []

        # Street address
        if place.get("Street"):
            street = place["Street"]
            if place.get("AddressNumber"):
                street = f"{street} {place['AddressNumber']}"
            components.append(street)

        # Municipality
        if place.get("Municipality"):
            components.append(place["Municipality"])

        # Region/Province
        if place.get("Region"):
            region = place["Region"]
            # Don't repeat if municipality already contains region info
            if not components or region.lower() not in components[-1].lower():
                components.append(region)

        # Always add country
        components.append("República Dominicana")

        return ", ".join(components)

    async def _find_nearby_address_fallback(
        self, lat: float, lng: float
    ) -> Optional[GeocodeResult]:
        """Fallback method to find nearby address when exact reverse geocoding fails."""
        try:
            # Search for nearby places as a fallback
            nearby_results = await self.search_places(
                query="",  # Empty query to get general places
                position=(lat, lng),
                radius_km=0.5,  # Very small radius
                max_results=1,
            )

            if nearby_results:
                nearest = nearby_results[0]
                return GeocodeResult(
                    address=f"Near {nearest.name}, {nearest.address or 'República Dominicana'}",
                    latitude=lat,
                    longitude=lng,
                    confidence=0.3,  # Lower confidence for fallback
                    country="DO",
                )

        except Exception as e:
            logger.warning(f"Nearby address fallback failed: {e}")

        return None

    async def calculate_route(
        self,
        origin: Tuple[float, float],
        destination: Tuple[float, float],
        travel_mode: str = "Car",
    ) -> RouteResult:
        """
        Calculate route between two points.

        Args:
            origin: (latitude, longitude) of origin
            destination: (latitude, longitude) of destination
            travel_mode: Travel mode (Car, Walking, Truck)

        Returns:
            RouteResult with distance, duration, and geometry

        Raises:
            RouteCalculationError: If route calculation fails
        """
        # Validate coordinates
        if not self._is_in_dominican_republic(origin[0], origin[1]):
            raise RouteCalculationError(
                "Origin coordinates are outside Dominican Republic"
            )
        if not self._is_in_dominican_republic(destination[0], destination[1]):
            raise RouteCalculationError(
                "Destination coordinates are outside Dominican Republic"
            )

        # Check cache first
        cache_key = f"route:{origin[0]:.6f},{origin[1]:.6f}:{destination[0]:.6f},{destination[1]:.6f}:{travel_mode}"
        cached_result = await self._cache_get(cache_key)
        if cached_result:
            try:
                data = json.loads(cached_result)
                return RouteResult(**data)
            except Exception as e:
                logger.warning(f"Cache parse error: {e}")

        try:
            # Call Amazon Location Service
            response = self.location_client.calculate_route(
                CalculatorName=self.settings.aws.location_route_calculator,
                DeparturePosition=[origin[1], origin[0]],  # [lng, lat]
                DestinationPosition=[destination[1], destination[0]],  # [lng, lat]
                TravelMode=travel_mode,
                IncludeLegGeometry=True,
                DistanceUnit="Kilometers",
                DurationUnit="Minutes",
            )

            if not response.get("Routes"):
                raise RouteCalculationError(
                    "No route found between the specified points"
                )

            route = response["Routes"][0]
            summary = route["Summary"]

            # Extract geometry
            geometry = []
            for leg in route.get("Legs", []):
                if "Geometry" in leg and "LineString" in leg["Geometry"]:
                    geometry.extend(leg["Geometry"]["LineString"])

            # Build result
            route_result = RouteResult(
                distance_km=summary["Distance"],
                duration_minutes=summary["DurationSeconds"] / 60,
                geometry=geometry,
                summary=f"{summary['Distance']:.1f} km, {summary['DurationSeconds'] // 60} min",
                legs=[
                    {
                        "distance_km": leg["Distance"],
                        "duration_minutes": leg["DurationSeconds"] / 60,
                        "start_position": leg["StartPosition"],
                        "end_position": leg["EndPosition"],
                    }
                    for leg in route.get("Legs", [])
                ],
            )

            # Cache the result (shorter TTL for routes due to traffic changes)
            await self._cache_set(
                cache_key, route_result.model_dump_json(), ttl=1800
            )  # 30 minutes

            logger.info(f"Calculated route: {route_result.summary}")
            return route_result

        except ClientError as e:
            error_code = e.response["Error"]["Code"]
            error_message = e.response["Error"]["Message"]
            logger.error(f"AWS Location Service error: {error_code} - {error_message}")
            raise RouteCalculationError(f"Route calculation failed: {error_message}")
        except Exception as e:
            logger.error(f"Unexpected route calculation error: {e}")
            raise RouteCalculationError(f"Route calculation failed: {str(e)}")

    async def search_places(
        self,
        query: str,
        position: Tuple[float, float],
        radius_km: float = 10.0,
        max_results: int = 20,
    ) -> List[PlaceSearchResult]:
        """
        Search for places near a position.

        Args:
            query: Search query (e.g., "hospital", "school", "beach")
            position: (latitude, longitude) center point
            radius_km: Search radius in kilometers
            max_results: Maximum number of results

        Returns:
            List of PlaceSearchResult objects

        Raises:
            LocationServiceError: If search fails
        """
        # Validate position
        if not self._is_in_dominican_republic(position[0], position[1]):
            raise LocationServiceError("Search position is outside Dominican Republic")

        # Check cache first
        cache_key = (
            f"places:{hash(query)}:{position[0]:.6f},{position[1]:.6f}:{radius_km}"
        )
        cached_result = await self._cache_get(cache_key)
        if cached_result:
            try:
                data = json.loads(cached_result)
                return [PlaceSearchResult(**item) for item in data]
            except Exception as e:
                logger.warning(f"Cache parse error: {e}")

        try:
            # Call Amazon Location Service
            response = self.location_client.search_place_index_for_text(
                IndexName=self.settings.aws.location_place_index,
                Text=query,
                BiasPosition=[position[1], position[0]],  # [lng, lat]
                FilterBBox=[
                    position[1] - radius_km / 111,  # Rough conversion to degrees
                    position[0] - radius_km / 111,
                    position[1] + radius_km / 111,
                    position[0] + radius_km / 111,
                ],
                FilterCountries=["DOM"],
                MaxResults=max_results,
            )

            results = []
            for result in response.get("Results", []):
                place = result["Place"]
                geometry = place["Geometry"]["Point"]
                lng, lat = geometry[0], geometry[1]

                # Calculate distance
                distance_km = self._calculate_distance(
                    position[0], position[1], lat, lng
                )

                place_result = PlaceSearchResult(
                    name=place.get("Label", "Unknown"),
                    latitude=lat,
                    longitude=lng,
                    category=(
                        place.get("Categories", ["Unknown"])[0]
                        if place.get("Categories")
                        else "Unknown"
                    ),
                    address=place.get("Label"),
                    distance_km=distance_km,
                )
                results.append(place_result)

            # Sort by distance
            results.sort(key=lambda x: x.distance_km or float("inf"))

            # Cache the results
            cache_data = [result.model_dump() for result in results]
            await self._cache_set(cache_key, json.dumps(cache_data))

            logger.info(f"Found {len(results)} places for query '{query}'")
            return results

        except ClientError as e:
            error_code = e.response["Error"]["Code"]
            error_message = e.response["Error"]["Message"]
            logger.error(f"AWS Location Service error: {error_code} - {error_message}")
            raise LocationServiceError(f"Place search failed: {error_message}")
        except Exception as e:
            logger.error(f"Unexpected place search error: {e}")
            raise LocationServiceError(f"Place search failed: {str(e)}")

    def _calculate_distance(
        self, lat1: float, lng1: float, lat2: float, lng2: float
    ) -> float:
        """Calculate distance between two points using Haversine formula."""
        import math

        # Convert to radians
        lat1, lng1, lat2, lng2 = map(math.radians, [lat1, lng1, lat2, lng2])

        # Haversine formula
        dlat = lat2 - lat1
        dlng = lng2 - lng1
        a = (
            math.sin(dlat / 2) ** 2
            + math.cos(lat1) * math.cos(lat2) * math.sin(dlng / 2) ** 2
        )
        c = 2 * math.asin(math.sqrt(a))

        # Earth radius in kilometers
        r = 6371

        return c * r

    async def close(self):
        """Close connections."""
        if self.redis_client:
            await self.redis_client.close()


# Global instance
location_service = LocationServiceClient()
