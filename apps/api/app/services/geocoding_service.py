"""Geocoding service for Dominican Republic addresses."""

import logging
import re
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy import and_, desc, func, or_
from sqlalchemy.orm import Session

from ..models.geography import DominicanMunicipality, DominicanProvince, PopularSector
from ..utils.exceptions import NiceHouseError
from ..utils.postgis_utils import DominicanGeographyUtils, PostGISUtils

logger = logging.getLogger(__name__)


class GeocodingService:
    """Service for geocoding Dominican Republic addresses and place names."""

    def __init__(self, db: Session):
        self.db = db
        self.postgis = PostGISUtils()
        self.dr_utils = DominicanGeographyUtils()

        # Common street type abbreviations
        self.street_types = {
            "ave": "avenida",
            "av": "avenida",
            "avenida": "avenida",
            "calle": "calle",
            "c": "calle",
            "cl": "calle",
            "autopista": "autopista",
            "autop": "autopista",
            "malecón": "malecon",
            "malecon": "malecon",
            "carretera": "carretera",
            "carr": "carretera",
            "sector": "sector",
            "sect": "sector",
            "urbanización": "urbanizacion",
            "urb": "urbanizacion",
            "residencial": "residencial",
            "res": "residencial",
            "paseo": "paseo",
            "plaza": "plaza",
            "parque": "parque",
        }

        # Common address patterns in DR
        self.address_patterns = [
            r"(?P<street_type>ave|avenida|calle|c|cl)\s+(?P<street_name>[^,]+)",
            r"(?P<street_name>[^,]+)\s+(?P<street_number>\d+)",
            r"(?P<sector>sector|sect)\s+(?P<sector_name>[^,]+)",
            r"(?P<urbanization>urbanización|urb)\s+(?P<urb_name>[^,]+)",
        ]

    async def geocode_address(
        self, address: str, city: Optional[str] = None, province: Optional[str] = None
    ) -> Dict[str, Any]:
        """Geocode a Dominican Republic address."""
        try:
            logger.info(f"Geocoding address: '{address}' in {city}, {province}")

            # Clean and normalize address
            normalized_address = self._normalize_address(address)

            # Parse address components
            components = self._parse_address_components(normalized_address)

            # Try different geocoding strategies
            results = []

            # Strategy 1: Exact sector match
            if components.get("sector"):
                sector_results = await self._geocode_by_sector(
                    components["sector"], city, province
                )
                results.extend(sector_results)

            # Strategy 2: Municipality/city match
            if city:
                city_results = await self._geocode_by_city(city, province)
                results.extend(city_results)

            # Strategy 3: Province match
            if province:
                province_results = await self._geocode_by_province(province)
                results.extend(province_results)

            # Strategy 4: Fuzzy search
            fuzzy_results = await self._fuzzy_geocode(
                normalized_address, city, province
            )
            results.extend(fuzzy_results)

            # Remove duplicates and rank results
            unique_results = self._deduplicate_results(results)
            ranked_results = self._rank_geocoding_results(unique_results, components)

            if not ranked_results:
                return {
                    "success": False,
                    "message": f"Could not geocode address: '{address}'",
                    "suggestions": await self._get_geocoding_suggestions(
                        address, city, province
                    ),
                }

            return {
                "success": True,
                "data": {
                    "input": {"address": address, "city": city, "province": province},
                    "results": ranked_results[:5],  # Top 5 results
                    "components_found": components,
                    "total_matches": len(ranked_results),
                },
            }

        except Exception as e:
            logger.error(f"Geocoding error: {e}")
            raise NiceHouseError("GEOCODING_ERROR", f"Geocoding failed: {str(e)}")

    async def reverse_geocode(self, lat: float, lng: float) -> Dict[str, Any]:
        """Reverse geocode coordinates to address information."""
        try:
            if not self.postgis.validate_dominican_coordinates(lat, lng):
                raise NiceHouseError(
                    "INVALID_COORDINATES",
                    "Coordinates must be within Dominican Republic",
                )

            logger.info(f"Reverse geocoding: {lat}, {lng}")

            point = func.ST_SetSRID(func.ST_MakePoint(lng, lat), 4326)

            # Find containing administrative areas
            results = {
                "coordinates": {"lat": lat, "lng": lng},
                "province": None,
                "municipality": None,
                "sector": None,
                "nearest_places": [],
            }

            # Find province
            province = (
                self.db.query(DominicanProvince)
                .filter(func.ST_Contains(DominicanProvince.boundary, point))
                .first()
            )

            if province:
                results["province"] = {
                    "id": province.id,
                    "name": province.name,
                    "code": province.code,
                    "region": province.region,
                }

                # Find municipality within province
                municipality = (
                    self.db.query(DominicanMunicipality)
                    .filter(
                        DominicanMunicipality.province_id == province.id,
                        func.ST_Contains(DominicanMunicipality.boundary, point),
                    )
                    .first()
                )

                if municipality:
                    results["municipality"] = {
                        "id": municipality.id,
                        "name": municipality.name,
                        "type": municipality.municipality_type,
                        "is_capital": municipality.is_capital,
                    }

                    # Find sector within municipality
                    sector = (
                        self.db.query(PopularSector)
                        .filter(
                            PopularSector.municipality_id == municipality.id,
                            func.ST_Contains(PopularSector.boundary, point),
                        )
                        .first()
                    )

                    if sector:
                        results["sector"] = {
                            "id": sector.id,
                            "name": sector.name,
                            "type": sector.sector_type,
                            "socioeconomic_level": sector.socioeconomic_level.value,
                        }

            # Find nearest places if no exact containment
            if not results["sector"]:
                nearest_places = await self._find_nearest_places(lat, lng)
                results["nearest_places"] = nearest_places

            # Get area context
            context = self._get_area_context(lat, lng)
            results["context"] = context

            return {"success": True, "data": results}

        except NiceHouseError:
            raise
        except Exception as e:
            logger.error(f"Reverse geocoding error: {e}")
            raise NiceHouseError(
                "REVERSE_GEOCODING_ERROR", f"Reverse geocoding failed: {str(e)}"
            )

    async def autocomplete_places(self, query: str, limit: int = 10) -> Dict[str, Any]:
        """Autocomplete place names in Dominican Republic."""
        try:
            if len(query) < 2:
                return {
                    "success": True,
                    "data": {
                        "suggestions": [],
                        "message": "Query too short - minimum 2 characters",
                    },
                }

            normalized_query = query.lower().strip()
            suggestions = []

            # Search provinces
            provinces = (
                self.db.query(DominicanProvince)
                .filter(
                    or_(
                        DominicanProvince.name.ilike(f"%{query}%"),
                        DominicanProvince.name_normalized.ilike(
                            f"%{normalized_query}%"
                        ),
                    )
                )
                .limit(5)
                .all()
            )

            for province in provinces:
                center_coords = self.db.query(
                    func.ST_Y(province.center_point).label("lat"),
                    func.ST_X(province.center_point).label("lng"),
                ).first()

                suggestions.append(
                    {
                        "name": province.name,
                        "type": "province",
                        "full_name": f"{province.name}, {province.region}",
                        "location": {
                            "lat": float(center_coords.lat),
                            "lng": float(center_coords.lng),
                        },
                        "importance": 90,
                    }
                )

            # Search municipalities
            municipalities = (
                self.db.query(DominicanMunicipality)
                .filter(
                    or_(
                        DominicanMunicipality.name.ilike(f"%{query}%"),
                        DominicanMunicipality.name_normalized.ilike(
                            f"%{normalized_query}%"
                        ),
                    )
                )
                .limit(10)
                .all()
            )

            for muni in municipalities:
                center_coords = self.db.query(
                    func.ST_Y(muni.center_point).label("lat"),
                    func.ST_X(muni.center_point).label("lng"),
                ).first()

                suggestions.append(
                    {
                        "name": muni.name,
                        "type": "municipality",
                        "full_name": f"{muni.name}, {muni.province.name}",
                        "location": {
                            "lat": float(center_coords.lat),
                            "lng": float(center_coords.lng),
                        },
                        "importance": 80 if muni.is_capital else 70,
                    }
                )

            # Search popular sectors
            sectors = (
                self.db.query(PopularSector)
                .filter(
                    or_(
                        PopularSector.name.ilike(f"%{query}%"),
                        PopularSector.name_normalized.ilike(f"%{normalized_query}%"),
                    )
                )
                .order_by(desc(PopularSector.popularity_score))
                .limit(15)
                .all()
            )

            for sector in sectors:
                center_coords = self.db.query(
                    func.ST_Y(sector.center_point).label("lat"),
                    func.ST_X(sector.center_point).label("lng"),
                ).first()

                suggestions.append(
                    {
                        "name": sector.name,
                        "type": "sector",
                        "full_name": f"{sector.name}, {sector.municipality.name}, {sector.municipality.province.name}",
                        "location": {
                            "lat": float(center_coords.lat),
                            "lng": float(center_coords.lng),
                        },
                        "importance": sector.popularity_score,
                    }
                )

            # Sort by importance and limit
            suggestions.sort(key=lambda x: x["importance"], reverse=True)
            final_suggestions = suggestions[:limit]

            return {
                "success": True,
                "data": {
                    "query": query,
                    "suggestions": final_suggestions,
                    "total_found": len(suggestions),
                },
            }

        except Exception as e:
            logger.error(f"Autocomplete error: {e}")
            raise NiceHouseError("AUTOCOMPLETE_ERROR", f"Autocomplete failed: {str(e)}")

    def _normalize_address(self, address: str) -> str:
        """Normalize Dominican address format."""
        # Remove extra spaces and standardize
        normalized = re.sub(r"\s+", " ", address.strip().lower())

        # Standardize street types
        for abbrev, full in self.street_types.items():
            pattern = r"\b" + re.escape(abbrev) + r"\b"
            normalized = re.sub(pattern, full, normalized)

        # Remove common noise words
        noise_words = ["de", "del", "la", "el", "los", "las"]
        for word in noise_words:
            pattern = r"\b" + word + r"\s+"
            normalized = re.sub(pattern, " ", normalized)

        # Remove accents for search
        accent_map = {
            "á": "a",
            "é": "e",
            "í": "i",
            "ó": "o",
            "ú": "u",
            "ñ": "n",
            "ü": "u",
        }
        for accented, plain in accent_map.items():
            normalized = normalized.replace(accented, plain)

        return normalized.strip()

    def _parse_address_components(self, address: str) -> Dict[str, str]:
        """Parse address components using regex patterns."""
        components = {}

        for pattern in self.address_patterns:
            match = re.search(pattern, address, re.IGNORECASE)
            if match:
                components.update(match.groupdict())

        # Extract numbers
        numbers = re.findall(r"\d+", address)
        if numbers:
            components["numbers"] = numbers

        return components

    async def _geocode_by_sector(
        self,
        sector_name: str,
        city: Optional[str] = None,
        province: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """Geocode by sector/neighborhood name."""
        query = self.db.query(PopularSector).filter(
            or_(
                PopularSector.name.ilike(f"%{sector_name}%"),
                PopularSector.name_normalized.ilike(f"%{sector_name.lower()}%"),
            )
        )

        if city:
            query = query.join(DominicanMunicipality).filter(
                DominicanMunicipality.name.ilike(f"%{city}%")
            )

        if province:
            query = (
                query.join(DominicanMunicipality)
                .join(DominicanProvince)
                .filter(DominicanProvince.name.ilike(f"%{province}%"))
            )

        sectors = query.order_by(desc(PopularSector.popularity_score)).limit(3).all()

        results = []
        for sector in sectors:
            center_coords = self.db.query(
                func.ST_Y(sector.center_point).label("lat"),
                func.ST_X(sector.center_point).label("lng"),
            ).first()

            results.append(
                {
                    "location": {
                        "lat": float(center_coords.lat),
                        "lng": float(center_coords.lng),
                    },
                    "formatted_address": f"{sector.name}, {sector.municipality.name}, {sector.municipality.province.name}",
                    "components": {
                        "sector": sector.name,
                        "municipality": sector.municipality.name,
                        "province": sector.municipality.province.name,
                    },
                    "accuracy": "sector",
                    "confidence": 0.9,
                    "match_type": "sector_exact",
                }
            )

        return results

    async def _geocode_by_city(
        self, city: str, province: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """Geocode by city/municipality name."""
        query = self.db.query(DominicanMunicipality).filter(
            or_(
                DominicanMunicipality.name.ilike(f"%{city}%"),
                DominicanMunicipality.name_normalized.ilike(f"%{city.lower()}%"),
            )
        )

        if province:
            query = query.join(DominicanProvince).filter(
                DominicanProvince.name.ilike(f"%{province}%")
            )

        municipalities = query.limit(3).all()

        results = []
        for muni in municipalities:
            center_coords = self.db.query(
                func.ST_Y(muni.center_point).label("lat"),
                func.ST_X(muni.center_point).label("lng"),
            ).first()

            results.append(
                {
                    "location": {
                        "lat": float(center_coords.lat),
                        "lng": float(center_coords.lng),
                    },
                    "formatted_address": f"{muni.name}, {muni.province.name}",
                    "components": {
                        "municipality": muni.name,
                        "province": muni.province.name,
                    },
                    "accuracy": "municipality",
                    "confidence": 0.8,
                    "match_type": "municipality_exact",
                }
            )

        return results

    async def _geocode_by_province(self, province: str) -> List[Dict[str, Any]]:
        """Geocode by province name."""
        province_obj = (
            self.db.query(DominicanProvince)
            .filter(
                or_(
                    DominicanProvince.name.ilike(f"%{province}%"),
                    DominicanProvince.name_normalized.ilike(f"%{province.lower()}%"),
                )
            )
            .first()
        )

        if not province_obj:
            return []

        center_coords = self.db.query(
            func.ST_Y(province_obj.center_point).label("lat"),
            func.ST_X(province_obj.center_point).label("lng"),
        ).first()

        return [
            {
                "location": {
                    "lat": float(center_coords.lat),
                    "lng": float(center_coords.lng),
                },
                "formatted_address": f"{province_obj.name}, Dominican Republic",
                "components": {
                    "province": province_obj.name,
                    "country": "Dominican Republic",
                },
                "accuracy": "province",
                "confidence": 0.7,
                "match_type": "province_exact",
            }
        ]

    async def _fuzzy_geocode(
        self, address: str, city: Optional[str] = None, province: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """Fuzzy geocoding using similarity matching."""
        # This is a simplified fuzzy search
        # In production, you might use more sophisticated fuzzy matching

        results = []

        # Try partial matches on sectors
        words = address.split()
        if len(words) >= 2:
            for word in words:
                if len(word) > 3:  # Skip short words
                    sectors = (
                        self.db.query(PopularSector)
                        .filter(PopularSector.name_normalized.ilike(f"%{word}%"))
                        .limit(2)
                        .all()
                    )

                    for sector in sectors:
                        center_coords = self.db.query(
                            func.ST_Y(sector.center_point).label("lat"),
                            func.ST_X(sector.center_point).label("lng"),
                        ).first()

                        results.append(
                            {
                                "location": {
                                    "lat": float(center_coords.lat),
                                    "lng": float(center_coords.lng),
                                },
                                "formatted_address": f"{sector.name}, {sector.municipality.name}, {sector.municipality.province.name}",
                                "components": {
                                    "sector": sector.name,
                                    "municipality": sector.municipality.name,
                                    "province": sector.municipality.province.name,
                                },
                                "accuracy": "sector",
                                "confidence": 0.6,
                                "match_type": "fuzzy_partial",
                                "matched_word": word,
                            }
                        )

        return results

    def _deduplicate_results(
        self, results: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """Remove duplicate geocoding results."""
        seen = set()
        unique_results = []

        for result in results:
            key = (
                round(result["location"]["lat"], 4),
                round(result["location"]["lng"], 4),
                result["formatted_address"],
            )

            if key not in seen:
                seen.add(key)
                unique_results.append(result)

        return unique_results

    def _rank_geocoding_results(
        self, results: List[Dict[str, Any]], components: Dict[str, str]
    ) -> List[Dict[str, Any]]:
        """Rank geocoding results by relevance and confidence."""
        for result in results:
            score = result["confidence"]

            # Boost score for exact component matches
            if components.get("sector") and "sector" in result["components"]:
                if (
                    components["sector"].lower()
                    in result["components"]["sector"].lower()
                ):
                    score += 0.2

            # Boost for high-quality match types
            match_type_scores = {
                "sector_exact": 0.3,
                "municipality_exact": 0.2,
                "province_exact": 0.1,
                "fuzzy_partial": -0.1,
            }
            score += match_type_scores.get(result["match_type"], 0)

            result["final_score"] = min(1.0, score)  # Cap at 1.0

        # Sort by final score
        return sorted(results, key=lambda x: x["final_score"], reverse=True)

    async def _get_geocoding_suggestions(
        self, address: str, city: Optional[str] = None, province: Optional[str] = None
    ) -> List[str]:
        """Get suggestions when geocoding fails."""
        suggestions = [
            "Try using more specific location names",
            "Include sector or neighborhood name",
            "Check spelling of place names",
        ]

        # Suggest popular sectors in the city/province
        if city or province:
            popular_query = (
                self.db.query(PopularSector)
                .filter(PopularSector.featured == True)
                .order_by(desc(PopularSector.popularity_score))
            )

            if city:
                popular_query = popular_query.join(DominicanMunicipality).filter(
                    DominicanMunicipality.name.ilike(f"%{city}%")
                )

            if province:
                popular_query = (
                    popular_query.join(DominicanMunicipality)
                    .join(DominicanProvince)
                    .filter(DominicanProvince.name.ilike(f"%{province}%"))
                )

            popular_sectors = popular_query.limit(3).all()

            if popular_sectors:
                suggestions.append("Popular areas nearby:")
                for sector in popular_sectors:
                    suggestions.append(f"  • {sector.name}, {sector.municipality.name}")

        return suggestions

    async def _find_nearest_places(
        self, lat: float, lng: float, radius_km: float = 5.0
    ) -> List[Dict[str, Any]]:
        """Find nearest places to coordinates."""
        point = func.ST_SetSRID(func.ST_MakePoint(lng, lat), 4326)
        radius_meters = radius_km * 1000

        # Find nearest sectors
        sectors = (
            self.db.query(PopularSector)
            .filter(
                func.ST_DWithin(
                    func.cast(PopularSector.center_point, "geography"),
                    func.cast(point, "geography"),
                    radius_meters,
                )
            )
            .order_by(
                func.ST_Distance(
                    func.cast(PopularSector.center_point, "geography"),
                    func.cast(point, "geography"),
                )
            )
            .limit(5)
            .all()
        )

        nearest_places = []
        for sector in sectors:
            distance_meters = self.db.query(
                func.ST_Distance(
                    func.cast(point, "geography"),
                    func.cast(sector.center_point, "geography"),
                )
            ).scalar()

            nearest_places.append(
                {
                    "name": sector.name,
                    "type": "sector",
                    "municipality": sector.municipality.name,
                    "province": sector.municipality.province.name,
                    "distance_km": round(float(distance_meters) / 1000, 2),
                }
            )

        return nearest_places

    def _get_area_context(self, lat: float, lng: float) -> Dict[str, Any]:
        """Get contextual information about the area."""
        # Get tourist zone
        tourist_zone = self.dr_utils.get_tourist_zone(lat, lng)

        # Get market category
        market_info = self.dr_utils.categorize_location_by_market(lat, lng)

        # Get nearest airport
        nearest_airport = self.dr_utils.get_nearest_airport(lat, lng)

        return {
            "tourist_zone": tourist_zone,
            "market_category": market_info,
            "nearest_airport": nearest_airport,
        }
