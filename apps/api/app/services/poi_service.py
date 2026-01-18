"""Point of Interest service for Dominican Republic."""

import logging
from typing import Any, Dict, List, Optional

from sqlalchemy import and_, desc, func, or_
from sqlalchemy.orm import Session

from ..models.geography import DominicanMunicipality, PointOfInterest
from ..utils.exceptions import NiceHouseError
from ..utils.postgis_utils import DominicanGeographyUtils, PostGISUtils

logger = logging.getLogger(__name__)


class POIService:
    """Service for managing and searching Points of Interest in Dominican Republic."""

    def __init__(self, db: Session):
        self.db = db
        self.postgis = PostGISUtils()
        self.dr_utils = DominicanGeographyUtils()

    async def get_poi_categories(self) -> Dict[str, List[str]]:
        """Get all available POI categories and subcategories."""
        try:
            # Get unique categories and subcategories
            categories = (
                self.db.query(PointOfInterest.category, PointOfInterest.subcategory)
                .filter(PointOfInterest.is_active == True)
                .distinct()
                .all()
            )

            # Group by category
            category_map = {}
            for category, subcategory in categories:
                if category not in category_map:
                    category_map[category] = []
                if subcategory and subcategory not in category_map[category]:
                    category_map[category].append(subcategory)

            # Sort subcategories
            for category in category_map:
                category_map[category].sort()

            return {
                "success": True,
                "data": {
                    "categories": category_map,
                    "total_categories": len(category_map),
                },
            }

        except Exception as e:
            logger.error(f"Error getting POI categories: {e}")
            raise NiceHouseError(
                "DATA_ERROR", f"Failed to get POI categories: {str(e)}"
            )

    async def get_pois_by_category(
        self,
        category: str,
        subcategory: Optional[str] = None,
        province: Optional[str] = None,
        municipality: Optional[str] = None,
        featured_only: bool = False,
        limit: int = 100,
    ) -> Dict[str, Any]:
        """Get POIs by category with optional filters."""
        try:
            query = self.db.query(PointOfInterest).filter(
                PointOfInterest.is_active == True, PointOfInterest.category == category
            )

            if subcategory:
                query = query.filter(PointOfInterest.subcategory == subcategory)

            if featured_only:
                query = query.filter(PointOfInterest.featured == True)

            # Filter by location if specified
            if province or municipality:
                query = query.join(DominicanMunicipality)

                if municipality:
                    query = query.filter(DominicanMunicipality.name == municipality)

                if province:
                    query = query.join(DominicanMunicipality.province).filter(
                        DominicanProvince.name == province
                    )

            # Order by importance and limit
            pois = (
                query.order_by(
                    desc(PointOfInterest.featured),
                    desc(PointOfInterest.importance_level),
                    PointOfInterest.name,
                )
                .limit(limit)
                .all()
            )

            # Format results
            results = []
            for poi in pois:
                poi_data = await self._format_poi_result(poi)
                results.append(poi_data)

            return {
                "success": True,
                "data": {
                    "pois": results,
                    "total": len(results),
                    "category": category,
                    "subcategory": subcategory,
                    "filters": {
                        "province": province,
                        "municipality": municipality,
                        "featured_only": featured_only,
                    },
                },
            }

        except Exception as e:
            logger.error(f"Error getting POIs by category: {e}")
            raise NiceHouseError("DATA_ERROR", f"Failed to get POIs: {str(e)}")

    async def search_pois_nearby(
        self,
        center_lat: float,
        center_lng: float,
        radius_meters: float = 5000,
        categories: Optional[List[str]] = None,
        limit: int = 50,
    ) -> Dict[str, Any]:
        """Search for POIs near a location."""
        try:
            if not self.postgis.validate_dominican_coordinates(center_lat, center_lng):
                raise NiceHouseError(
                    "INVALID_COORDINATES",
                    "Coordinates must be within Dominican Republic",
                )

            # Build query
            query = self.db.query(PointOfInterest).filter(
                PointOfInterest.is_active == True
            )

            # Filter by categories if specified
            if categories:
                query = query.filter(PointOfInterest.category.in_(categories))

            # Add spatial filter
            center_point = func.ST_SetSRID(
                func.ST_MakePoint(center_lng, center_lat), 4326
            )
            query = query.filter(
                func.ST_DWithin(
                    func.cast(PointOfInterest.location, "geography"),
                    func.cast(center_point, "geography"),
                    radius_meters,
                )
            )

            # Add distance calculation and ordering
            distance_calc = func.ST_Distance(
                func.cast(center_point, "geography"),
                func.cast(PointOfInterest.location, "geography"),
            ).label("distance_meters")

            pois_with_distance = (
                query.add_columns(distance_calc)
                .order_by(distance_calc)
                .limit(limit)
                .all()
            )

            # Format results
            results = []
            for poi, distance in pois_with_distance:
                poi_data = await self._format_poi_result(poi)
                poi_data["distance_meters"] = round(float(distance), 2)
                poi_data["distance_km"] = round(float(distance) / 1000, 2)
                results.append(poi_data)

            return {
                "success": True,
                "data": {
                    "pois": results,
                    "total": len(results),
                    "search_params": {
                        "center": {"lat": center_lat, "lng": center_lng},
                        "radius_meters": radius_meters,
                        "radius_km": round(radius_meters / 1000, 2),
                        "categories": categories,
                    },
                },
            }

        except NiceHouseError:
            raise
        except Exception as e:
            logger.error(f"Error searching nearby POIs: {e}")
            raise NiceHouseError("SEARCH_ERROR", f"POI search failed: {str(e)}")

    async def get_poi_by_id(self, poi_id: int) -> Dict[str, Any]:
        """Get detailed information about a specific POI."""
        try:
            poi = (
                self.db.query(PointOfInterest)
                .filter(PointOfInterest.id == poi_id, PointOfInterest.is_active == True)
                .first()
            )

            if not poi:
                raise NiceHouseError("NOT_FOUND", f"POI with ID {poi_id} not found")

            poi_data = await self._format_poi_result(poi, detailed=True)

            return {"success": True, "data": poi_data}

        except NiceHouseError:
            raise
        except Exception as e:
            logger.error(f"Error getting POI details: {e}")
            raise NiceHouseError("DATA_ERROR", f"Failed to get POI details: {str(e)}")

    async def get_featured_pois(self, limit: int = 20) -> Dict[str, Any]:
        """Get featured POIs across all categories."""
        try:
            pois = (
                self.db.query(PointOfInterest)
                .filter(
                    PointOfInterest.is_active == True, PointOfInterest.featured == True
                )
                .order_by(desc(PointOfInterest.importance_level), PointOfInterest.name)
                .limit(limit)
                .all()
            )

            # Group by category
            category_groups = {}
            for poi in pois:
                category = poi.category
                if category not in category_groups:
                    category_groups[category] = []

                poi_data = await self._format_poi_result(poi)
                category_groups[category].append(poi_data)

            return {
                "success": True,
                "data": {
                    "featured_pois_by_category": category_groups,
                    "total_featured": len(pois),
                },
            }

        except Exception as e:
            logger.error(f"Error getting featured POIs: {e}")
            raise NiceHouseError("DATA_ERROR", f"Failed to get featured POIs: {str(e)}")

    async def create_default_pois(self) -> Dict[str, Any]:
        """Create default POIs for Dominican Republic."""
        try:
            default_pois = self._get_default_poi_data()
            created_count = 0

            for poi_data in default_pois:
                # Check if POI already exists
                existing = (
                    self.db.query(PointOfInterest)
                    .filter(
                        PointOfInterest.name == poi_data["name"],
                        PointOfInterest.category == poi_data["category"],
                    )
                    .first()
                )

                if existing:
                    continue

                # Create POI
                poi = PointOfInterest(
                    name=poi_data["name"],
                    name_normalized=poi_data["name"].lower(),
                    category=poi_data["category"],
                    subcategory=poi_data.get("subcategory"),
                    location=func.ST_SetSRID(
                        func.ST_MakePoint(poi_data["lng"], poi_data["lat"]), 4326
                    ),
                    address=poi_data.get("address"),
                    importance_level=poi_data.get("importance_level", 70),
                    featured=poi_data.get("featured", False),
                    tourist_attraction=poi_data.get("tourist_attraction", False),
                    expat_relevant=poi_data.get("expat_relevant", False),
                    description=poi_data.get("description"),
                    tags=poi_data.get("tags", []),
                    coordinates_verified=True,
                )

                self.db.add(poi)
                created_count += 1

            self.db.commit()

            return {
                "success": True,
                "data": {
                    "created_pois": created_count,
                    "message": f"Successfully created {created_count} default POIs",
                },
            }

        except Exception as e:
            self.db.rollback()
            logger.error(f"Error creating default POIs: {e}")
            raise NiceHouseError(
                "DATA_ERROR", f"Failed to create default POIs: {str(e)}"
            )

    async def _format_poi_result(
        self, poi: PointOfInterest, detailed: bool = False
    ) -> Dict[str, Any]:
        """Format POI for API response."""
        try:
            # Get coordinates
            coords = self.db.query(
                func.ST_Y(poi.location).label("lat"),
                func.ST_X(poi.location).label("lng"),
            ).first()

            result = {
                "id": poi.id,
                "name": poi.name,
                "category": poi.category,
                "subcategory": poi.subcategory,
                "location": {"lat": float(coords.lat), "lng": float(coords.lng)},
                "importance_level": poi.importance_level,
                "featured": poi.featured,
                "tourist_attraction": poi.tourist_attraction,
                "expat_relevant": poi.expat_relevant,
            }

            if detailed:
                result.update(
                    {
                        "address": poi.address,
                        "description": poi.description,
                        "tags": poi.tags,
                        "phone": poi.phone,
                        "website": poi.website,
                        "operating_hours": poi.operating_hours,
                        "seasonal_operation": poi.seasonal_operation,
                        "image_url": poi.image_url,
                        "social_media": poi.social_media,
                        "radius_meters": poi.radius_meters,
                    }
                )

                # Add municipality info if available
                if poi.municipality:
                    result["municipality"] = {
                        "name": poi.municipality.name,
                        "province": (
                            poi.municipality.province.name
                            if poi.municipality.province
                            else None
                        ),
                    }

            return result

        except Exception as e:
            logger.error(f"Error formatting POI {poi.id}: {e}")
            return {
                "id": poi.id,
                "name": poi.name,
                "category": poi.category,
                "error": "formatting_error",
            }

    def _get_default_poi_data(self) -> List[Dict[str, Any]]:
        """Get default POI data for Dominican Republic."""
        return [
            # Airports
            {
                "name": "Las Américas International Airport (SDQ)",
                "category": "airport",
                "subcategory": "international",
                "lat": 18.4297,
                "lng": -69.6689,
                "address": "Santo Domingo",
                "importance_level": 95,
                "featured": True,
                "expat_relevant": True,
                "description": "Main international airport serving Santo Domingo",
                "tags": ["airport", "international", "sdq", "las americas"],
            },
            {
                "name": "Punta Cana International Airport (PUJ)",
                "category": "airport",
                "subcategory": "international",
                "lat": 18.5674,
                "lng": -68.3634,
                "address": "Punta Cana",
                "importance_level": 95,
                "featured": True,
                "tourist_attraction": True,
                "description": "Major tourism gateway to Punta Cana",
                "tags": ["airport", "international", "puj", "punta cana"],
            },
            {
                "name": "Cibao International Airport (STI)",
                "category": "airport",
                "subcategory": "international",
                "lat": 19.4062,
                "lng": -70.6050,
                "address": "Santiago",
                "importance_level": 90,
                "featured": True,
                "description": "International airport serving northern region",
                "tags": ["airport", "international", "sti", "cibao", "santiago"],
            },
            {
                "name": "Gregorio Luperón International Airport (POP)",
                "category": "airport",
                "subcategory": "international",
                "lat": 19.7579,
                "lng": -70.5703,
                "address": "Puerto Plata",
                "importance_level": 85,
                "featured": True,
                "tourist_attraction": True,
                "description": "International airport serving north coast",
                "tags": ["airport", "international", "pop", "puerto plata"],
            },
            # Beaches
            {
                "name": "Playa Bávaro",
                "category": "beach",
                "subcategory": "tourist_beach",
                "lat": 18.5667,
                "lng": -68.4167,
                "address": "Bávaro, Punta Cana",
                "importance_level": 95,
                "featured": True,
                "tourist_attraction": True,
                "expat_relevant": True,
                "description": "World-famous white sand beach in Punta Cana",
                "tags": ["beach", "bavaro", "punta cana", "white sand", "tourism"],
            },
            {
                "name": "Playa Dorada",
                "category": "beach",
                "subcategory": "tourist_beach",
                "lat": 19.7592,
                "lng": -70.6947,
                "address": "Puerto Plata",
                "importance_level": 85,
                "featured": True,
                "tourist_attraction": True,
                "description": "Golden beach with resorts and golf",
                "tags": ["beach", "playa dorada", "puerto plata", "gold coast"],
            },
            {
                "name": "Playa de Las Terrenas",
                "category": "beach",
                "subcategory": "scenic_beach",
                "lat": 19.3100,
                "lng": -69.5200,
                "address": "Las Terrenas, Samaná",
                "importance_level": 90,
                "featured": True,
                "tourist_attraction": True,
                "expat_relevant": True,
                "description": "Beautiful palm-fringed beach in Samaná",
                "tags": ["beach", "las terrenas", "samana", "palm trees", "expat"],
            },
            {
                "name": "Boca Chica",
                "category": "beach",
                "subcategory": "local_beach",
                "lat": 18.4508,
                "lng": -69.6144,
                "address": "Boca Chica",
                "importance_level": 75,
                "featured": True,
                "description": "Popular beach near Santo Domingo",
                "tags": ["beach", "boca chica", "santo domingo", "local"],
            },
            # Shopping Centers
            {
                "name": "Ágora Mall",
                "category": "shopping",
                "subcategory": "mall",
                "lat": 18.4833,
                "lng": -69.9400,
                "address": "Santiago",
                "importance_level": 85,
                "featured": True,
                "expat_relevant": True,
                "description": "Modern shopping mall in Santiago",
                "tags": ["mall", "shopping", "santiago", "agora"],
            },
            {
                "name": "Blue Mall",
                "category": "shopping",
                "subcategory": "mall",
                "lat": 18.4789,
                "lng": -69.9456,
                "address": "Piantini, Santo Domingo",
                "importance_level": 90,
                "featured": True,
                "expat_relevant": True,
                "description": "Upscale shopping mall in Piantini",
                "tags": ["mall", "shopping", "santo domingo", "piantini", "luxury"],
            },
            {
                "name": "Bella Vista Mall",
                "category": "shopping",
                "subcategory": "mall",
                "lat": 18.4656,
                "lng": -69.9378,
                "address": "Bella Vista, Santo Domingo",
                "importance_level": 80,
                "featured": True,
                "description": "Shopping center in Bella Vista",
                "tags": ["mall", "shopping", "santo domingo", "bella vista"],
            },
            # Universities
            {
                "name": "Universidad Autónoma de Santo Domingo (UASD)",
                "category": "education",
                "subcategory": "university",
                "lat": 18.4861,
                "lng": -69.9312,
                "address": "Santo Domingo",
                "importance_level": 85,
                "featured": True,
                "description": "Oldest university in the Americas",
                "tags": ["university", "uasd", "santo domingo", "education"],
            },
            {
                "name": "Pontificia Universidad Católica Madre y Maestra (PUCMM)",
                "category": "education",
                "subcategory": "university",
                "lat": 19.4517,
                "lng": -70.6970,
                "address": "Santiago",
                "importance_level": 80,
                "featured": True,
                "description": "Private Catholic university",
                "tags": ["university", "pucmm", "santiago", "private", "catholic"],
            },
            {
                "name": "Instituto Tecnológico de Santo Domingo (INTEC)",
                "category": "education",
                "subcategory": "university",
                "lat": 18.4833,
                "lng": -69.9500,
                "address": "Santo Domingo",
                "importance_level": 75,
                "featured": True,
                "description": "Technology-focused university",
                "tags": ["university", "intec", "santo domingo", "technology"],
            },
            # Hospitals
            {
                "name": "Centro Médico Punta Cana",
                "category": "healthcare",
                "subcategory": "hospital",
                "lat": 18.5601,
                "lng": -68.3725,
                "address": "Punta Cana",
                "importance_level": 80,
                "featured": True,
                "expat_relevant": True,
                "description": "Modern medical center in Punta Cana",
                "tags": ["hospital", "medical", "punta cana", "expat"],
            },
            {
                "name": "Plaza de la Salud",
                "category": "healthcare",
                "subcategory": "hospital",
                "lat": 18.4861,
                "lng": -69.9312,
                "address": "Santo Domingo",
                "importance_level": 85,
                "featured": True,
                "description": "Major medical complex in Santo Domingo",
                "tags": ["hospital", "medical", "santo domingo", "plaza salud"],
            },
            # Transportation
            {
                "name": "Estación Central Metro",
                "category": "transport",
                "subcategory": "metro",
                "lat": 18.4861,
                "lng": -69.9312,
                "address": "Santo Domingo",
                "importance_level": 75,
                "featured": True,
                "description": "Central metro station in Santo Domingo",
                "tags": ["metro", "transport", "santo domingo", "public transport"],
            },
            {
                "name": "Teleférico de Santo Domingo",
                "category": "transport",
                "subcategory": "cable_car",
                "lat": 18.4500,
                "lng": -69.9000,
                "address": "Santo Domingo",
                "importance_level": 70,
                "featured": True,
                "tourist_attraction": True,
                "description": "Cable car system in Santo Domingo",
                "tags": ["teleferico", "cable car", "santo domingo", "transport"],
            },
        ]
