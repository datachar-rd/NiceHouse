"""Geospatial search service for NiceHouse RD."""

import logging
from decimal import Decimal
from typing import Any, Dict, List, Optional, Tuple

from geoalchemy2.functions import (
    ST_X,
    ST_Y,
    ST_Distance,
    ST_DWithin,
    ST_Intersects,
    ST_MakeEnvelope,
    ST_Within,
)
from sqlalchemy import and_, asc, desc, func, or_, text
from sqlalchemy.orm import Session

from ..models.geography import (
    DominicanMunicipality,
    DominicanProvince,
    PointOfInterest,
    PopularSector,
)
from ..models.property import Property
from ..utils.exceptions import NiceHouseError
from ..utils.postgis_utils import DominicanGeographyUtils, PostGISUtils

logger = logging.getLogger(__name__)


class GeoSearchService:
    """Service for geospatial property searches in Dominican Republic."""

    def __init__(self, db: Session):
        self.db = db
        self.postgis = PostGISUtils()
        self.dr_utils = DominicanGeographyUtils()

    async def search_properties_by_radius(
        self,
        center_lat: float,
        center_lng: float,
        radius_meters: float,
        filters: Optional[Dict[str, Any]] = None,
        limit: int = 100,
        offset: int = 0,
    ) -> Dict[str, Any]:
        """Search properties within radius of a center point."""

        try:
            # Validate coordinates
            if not self.postgis.validate_dominican_coordinates(center_lat, center_lng):
                raise NiceHouseError(
                    "INVALID_COORDINATES",
                    "Coordinates must be within Dominican Republic bounds",
                )

            # Validate radius
            if radius_meters <= 0 or radius_meters > 100000:  # Max 100km
                raise NiceHouseError(
                    "INVALID_RADIUS", "Radius must be between 1 and 100,000 meters"
                )

            logger.info(
                f"Radius search: center=({center_lat}, {center_lng}), radius={radius_meters}m"
            )

            # Build base query
            query = self.db.query(Property).filter(
                Property.status == "active", Property.location.isnot(None)
            )

            # Add spatial filter - use Geography for accurate distance
            center_point = func.ST_SetSRID(
                func.ST_MakePoint(center_lng, center_lat), 4326
            )
            query = query.filter(
                func.ST_DWithin(
                    func.cast(Property.location, "geography"),
                    func.cast(center_point, "geography"),
                    radius_meters,
                )
            )

            # Apply additional filters
            if filters:
                query = self._apply_property_filters(query, filters)

            # Add distance calculation and ordering
            distance_calc = func.ST_Distance(
                func.cast(center_point, "geography"),
                func.cast(Property.location, "geography"),
            ).label("distance_meters")

            # Get total count for pagination
            total_count = query.count()

            # Add distance, ordering, and pagination
            properties = (
                query.add_columns(distance_calc)
                .order_by(distance_calc)
                .offset(offset)
                .limit(limit)
                .all()
            )

            # Format results
            results = []
            for prop, distance in properties:
                prop_dict = {
                    "id": str(prop.id),
                    "title": prop.title,
                    "price_sale": prop.price_sale,
                    "price_rent_monthly": prop.price_rent_monthly,
                    "property_type": prop.property_type.value,
                    "listing_type": prop.transaction_type.value,
                    "bedrooms": prop.bedrooms,
                    "bathrooms": prop.bathrooms,
                    "area_total": prop.area_total,
                    "address_street": prop.address_street,
                    "address_sector": prop.address_sector,
                    "address_city": prop.address_city,
                    "address_province": prop.address_province,
                    "location": {
                        "lat": float(
                            self.db.query(
                                func.ST_Y(func.ST_Transform(prop.location, 4326))
                            ).scalar()
                        ),
                        "lng": float(
                            self.db.query(
                                func.ST_X(func.ST_Transform(prop.location, 4326))
                            ).scalar()
                        ),
                    },
                    "distance_meters": round(float(distance), 2),
                    "distance_km": round(float(distance) / 1000, 2),
                    "primary_image_url": prop.primary_image_url,
                    "created_at": prop.created_at.isoformat(),
                }
                results.append(prop_dict)

            # Get area context
            area_info = self._get_area_context(center_lat, center_lng, radius_meters)

            return {
                "success": True,
                "data": {
                    "properties": results,
                    "pagination": {
                        "total": total_count,
                        "limit": limit,
                        "offset": offset,
                        "has_more": total_count > (offset + limit),
                    },
                    "search_params": {
                        "center": {"lat": center_lat, "lng": center_lng},
                        "radius_meters": radius_meters,
                        "radius_km": round(radius_meters / 1000, 2),
                        "filters": filters or {},
                    },
                    "area_info": area_info,
                },
            }

        except NiceHouseError:
            raise
        except Exception as e:
            logger.error(f"Radius search error: {e}")
            raise NiceHouseError("SEARCH_ERROR", f"Search failed: {str(e)}")

    async def search_properties_by_polygon(
        self,
        polygon_wkt: str,
        filters: Optional[Dict[str, Any]] = None,
        limit: int = 100,
        offset: int = 0,
    ) -> Dict[str, Any]:
        """Search properties within a polygon (drawn area, province, municipality)."""

        try:
            logger.info(f"Polygon search with WKT: {polygon_wkt[:100]}...")

            # Build base query
            query = self.db.query(Property).filter(
                Property.status == "active", Property.location.isnot(None)
            )

            # Add polygon filter
            polygon_geom = func.ST_GeomFromText(polygon_wkt, 4326)
            query = query.filter(func.ST_Within(Property.location, polygon_geom))

            # Apply additional filters
            if filters:
                query = self._apply_property_filters(query, filters)

            # Get total count
            total_count = query.count()

            # Get properties with ordering
            properties = (
                query.order_by(desc(Property.created_at))
                .offset(offset)
                .limit(limit)
                .all()
            )

            # Format results
            results = []
            for prop in properties:
                prop_dict = self._format_property_result(prop)
                results.append(prop_dict)

            return {
                "success": True,
                "data": {
                    "properties": results,
                    "pagination": {
                        "total": total_count,
                        "limit": limit,
                        "offset": offset,
                        "has_more": total_count > (offset + limit),
                    },
                    "search_params": {
                        "polygon_wkt": polygon_wkt,
                        "filters": filters or {},
                    },
                },
            }

        except Exception as e:
            logger.error(f"Polygon search error: {e}")
            raise NiceHouseError("SEARCH_ERROR", f"Polygon search failed: {str(e)}")

    async def search_properties_by_bbox(
        self,
        north: float,
        south: float,
        east: float,
        west: float,
        filters: Optional[Dict[str, Any]] = None,
        limit: int = 100,
        offset: int = 0,
    ) -> Dict[str, Any]:
        """Search properties within bounding box (map viewport)."""

        try:
            logger.info(f"Bbox search: N={north}, S={south}, E={east}, W={west}")

            # Validate bounding box
            if not (south < north and west < east):
                raise NiceHouseError("INVALID_BBOX", "Invalid bounding box coordinates")

            # Build base query
            query = self.db.query(Property).filter(
                Property.status == "active", Property.location.isnot(None)
            )

            # Add bounding box filter
            bbox = func.ST_MakeEnvelope(west, south, east, north, 4326)
            query = query.filter(func.ST_Intersects(Property.location, bbox))

            # Apply additional filters
            if filters:
                query = self._apply_property_filters(query, filters)

            # Get total count
            total_count = query.count()

            # Get properties
            properties = (
                query.order_by(desc(Property.featured), desc(Property.created_at))
                .offset(offset)
                .limit(limit)
                .all()
            )

            # Format results
            results = []
            for prop in properties:
                prop_dict = self._format_property_result(prop)
                results.append(prop_dict)

            return {
                "success": True,
                "data": {
                    "properties": results,
                    "pagination": {
                        "total": total_count,
                        "limit": limit,
                        "offset": offset,
                        "has_more": total_count > (offset + limit),
                    },
                    "search_params": {
                        "bbox": {
                            "north": north,
                            "south": south,
                            "east": east,
                            "west": west,
                        },
                        "filters": filters or {},
                    },
                },
            }

        except NiceHouseError:
            raise
        except Exception as e:
            logger.error(f"Bbox search error: {e}")
            raise NiceHouseError("SEARCH_ERROR", f"Bbox search failed: {str(e)}")

    async def search_properties_near_poi(
        self,
        poi_category: str,
        poi_name: Optional[str] = None,
        max_distance_meters: float = 5000,
        center_lat: Optional[float] = None,
        center_lng: Optional[float] = None,
        filters: Optional[Dict[str, Any]] = None,
        limit: int = 100,
        offset: int = 0,
    ) -> Dict[str, Any]:
        """Search properties near points of interest."""

        try:
            logger.info(
                f"POI search: category={poi_category}, name={poi_name}, distance={max_distance_meters}m"
            )

            # Build POI query
            poi_query = self.db.query(PointOfInterest).filter(
                PointOfInterest.is_active == True,
                PointOfInterest.category == poi_category,
            )

            if poi_name:
                poi_query = poi_query.filter(
                    or_(
                        PointOfInterest.name.ilike(f"%{poi_name}%"),
                        PointOfInterest.name_normalized.ilike(f"%{poi_name.lower()}%"),
                    )
                )

            # If center point provided, order POIs by distance
            if center_lat and center_lng:
                center_point = func.ST_SetSRID(
                    func.ST_MakePoint(center_lng, center_lat), 4326
                )
                poi_distance = func.ST_Distance(
                    func.cast(center_point, "geography"),
                    func.cast(PointOfInterest.location, "geography"),
                ).label("poi_distance")

                pois = (
                    poi_query.add_columns(poi_distance)
                    .order_by(poi_distance)
                    .limit(10)
                    .all()
                )
            else:
                pois = (
                    poi_query.order_by(desc(PointOfInterest.importance_level))
                    .limit(10)
                    .all()
                )
                pois = [(poi, None) for poi in pois]

            if not pois:
                return {
                    "success": True,
                    "data": {
                        "properties": [],
                        "pagination": {
                            "total": 0,
                            "limit": limit,
                            "offset": offset,
                            "has_more": False,
                        },
                        "pois_found": [],
                        "message": f"No POIs found for category '{poi_category}'",
                    },
                }

            # Find properties near these POIs
            property_ids = set()
            poi_info = []

            for poi_data in pois:
                poi = poi_data[0] if isinstance(poi_data, tuple) else poi_data

                # Get POI coordinates
                poi_coords = self.db.query(
                    func.ST_Y(poi.location).label("lat"),
                    func.ST_X(poi.location).label("lng"),
                ).first()

                # Find properties near this POI
                poi_properties = self.db.query(Property.id).filter(
                    Property.status == "active",
                    Property.location.isnot(None),
                    func.ST_DWithin(
                        func.cast(Property.location, "geography"),
                        func.cast(poi.location, "geography"),
                        max_distance_meters,
                    ),
                )

                poi_property_ids = [str(p.id) for p in poi_properties.all()]
                property_ids.update(poi_property_ids)

                poi_info.append(
                    {
                        "id": poi.id,
                        "name": poi.name,
                        "category": poi.category,
                        "subcategory": poi.subcategory,
                        "location": {
                            "lat": float(poi_coords.lat),
                            "lng": float(poi_coords.lng),
                        },
                        "properties_nearby": len(poi_property_ids),
                    }
                )

            if not property_ids:
                return {
                    "success": True,
                    "data": {
                        "properties": [],
                        "pagination": {
                            "total": 0,
                            "limit": limit,
                            "offset": offset,
                            "has_more": False,
                        },
                        "pois_found": poi_info,
                        "message": f"No properties found near {poi_category} POIs",
                    },
                }

            # Get properties
            query = self.db.query(Property).filter(Property.id.in_(property_ids))

            # Apply additional filters
            if filters:
                query = self._apply_property_filters(query, filters)

            total_count = query.count()
            properties = (
                query.order_by(desc(Property.featured), desc(Property.created_at))
                .offset(offset)
                .limit(limit)
                .all()
            )

            # Format results
            results = []
            for prop in properties:
                prop_dict = self._format_property_result(prop)
                results.append(prop_dict)

            return {
                "success": True,
                "data": {
                    "properties": results,
                    "pagination": {
                        "total": total_count,
                        "limit": limit,
                        "offset": offset,
                        "has_more": total_count > (offset + limit),
                    },
                    "search_params": {
                        "poi_category": poi_category,
                        "poi_name": poi_name,
                        "max_distance_meters": max_distance_meters,
                        "filters": filters or {},
                    },
                    "pois_found": poi_info,
                },
            }

        except Exception as e:
            logger.error(f"POI search error: {e}")
            raise NiceHouseError("SEARCH_ERROR", f"POI search failed: {str(e)}")

    async def get_provinces(self) -> List[Dict[str, Any]]:
        """Get all Dominican provinces with basic info."""
        try:
            provinces = (
                self.db.query(DominicanProvince).order_by(DominicanProvince.name).all()
            )

            results = []
            for province in provinces:
                center_coords = self.db.query(
                    func.ST_Y(province.center_point).label("lat"),
                    func.ST_X(province.center_point).label("lng"),
                ).first()

                results.append(
                    {
                        "id": province.id,
                        "code": province.code,
                        "name": province.name,
                        "capital": province.capital,
                        "region": province.region,
                        "center": {
                            "lat": float(center_coords.lat),
                            "lng": float(center_coords.lng),
                        },
                        "population": province.population,
                        "area_km2": (
                            float(province.area_km2) if province.area_km2 else None
                        ),
                        "economic_level": (
                            province.economic_level.value
                            if province.economic_level
                            else None
                        ),
                        "market_activity": (
                            province.market_activity.value
                            if province.market_activity
                            else None
                        ),
                        "has_airport": province.has_airport,
                    }
                )

            return results

        except Exception as e:
            logger.error(f"Error getting provinces: {e}")
            raise NiceHouseError("DATA_ERROR", f"Failed to get provinces: {str(e)}")

    async def get_municipalities_by_province(
        self, province_id: int
    ) -> List[Dict[str, Any]]:
        """Get municipalities for a specific province."""
        try:
            municipalities = (
                self.db.query(DominicanMunicipality)
                .filter(DominicanMunicipality.province_id == province_id)
                .order_by(DominicanMunicipality.name)
                .all()
            )

            results = []
            for muni in municipalities:
                center_coords = self.db.query(
                    func.ST_Y(muni.center_point).label("lat"),
                    func.ST_X(muni.center_point).label("lng"),
                ).first()

                results.append(
                    {
                        "id": muni.id,
                        "code": muni.code,
                        "name": muni.name,
                        "municipality_type": muni.municipality_type,
                        "is_capital": muni.is_capital,
                        "center": {
                            "lat": float(center_coords.lat),
                            "lng": float(center_coords.lng),
                        },
                        "population": muni.population,
                        "development_level": (
                            muni.development_level.value
                            if muni.development_level
                            else None
                        ),
                        "popular_for_expats": muni.popular_for_expats,
                        "coastal": muni.coastal,
                    }
                )

            return results

        except Exception as e:
            logger.error(f"Error getting municipalities: {e}")
            raise NiceHouseError(
                "DATA_ERROR", f"Failed to get municipalities: {str(e)}"
            )

    async def calculate_distance(
        self, from_lat: float, from_lng: float, to_lat: float, to_lng: float
    ) -> Dict[str, Any]:
        """Calculate distance between two points."""
        try:
            if not (
                self.postgis.validate_dominican_coordinates(from_lat, from_lng)
                and self.postgis.validate_dominican_coordinates(to_lat, to_lng)
            ):
                raise NiceHouseError(
                    "INVALID_COORDINATES",
                    "Both coordinates must be within Dominican Republic",
                )

            # Use PostGIS for accurate distance calculation
            point1 = func.ST_SetSRID(func.ST_MakePoint(from_lng, from_lat), 4326)
            point2 = func.ST_SetSRID(func.ST_MakePoint(to_lng, to_lat), 4326)

            distance_meters = self.db.query(
                func.ST_Distance(
                    func.cast(point1, "geography"), func.cast(point2, "geography")
                )
            ).scalar()

            return {
                "success": True,
                "data": {
                    "from": {"lat": from_lat, "lng": from_lng},
                    "to": {"lat": to_lat, "lng": to_lng},
                    "distance_meters": round(float(distance_meters), 2),
                    "distance_km": round(float(distance_meters) / 1000, 2),
                    "distance_miles": round(float(distance_meters) * 0.000621371, 2),
                },
            }

        except NiceHouseError:
            raise
        except Exception as e:
            logger.error(f"Distance calculation error: {e}")
            raise NiceHouseError(
                "CALCULATION_ERROR", f"Distance calculation failed: {str(e)}"
            )

    def _apply_property_filters(self, query, filters: Dict[str, Any]):
        """Apply property filters to query."""

        if "property_type" in filters:
            query = query.filter(Property.property_type == filters["property_type"])

        if "listing_type" in filters:
            query = query.filter(Property.transaction_type == filters["listing_type"])

        if "min_price" in filters:
            if filters.get("listing_type") == "rent":
                query = query.filter(
                    Property.price_rent_monthly >= filters["min_price"]
                )
            else:
                query = query.filter(Property.price_sale >= filters["min_price"])

        if "max_price" in filters:
            if filters.get("listing_type") == "rent":
                query = query.filter(
                    Property.price_rent_monthly <= filters["max_price"]
                )
            else:
                query = query.filter(Property.price_sale <= filters["max_price"])

        if "min_bedrooms" in filters:
            query = query.filter(Property.bedrooms >= filters["min_bedrooms"])

        if "max_bedrooms" in filters:
            query = query.filter(Property.bedrooms <= filters["max_bedrooms"])

        if "min_bathrooms" in filters:
            query = query.filter(Property.bathrooms >= filters["min_bathrooms"])

        if "min_area" in filters:
            query = query.filter(Property.area_total >= filters["min_area"])

        if "max_area" in filters:
            query = query.filter(Property.area_total <= filters["max_area"])

        if "province" in filters:
            query = query.filter(Property.address_province == filters["province"])

        if "city" in filters:
            query = query.filter(Property.address_city == filters["city"])

        if "sector" in filters:
            query = query.filter(Property.address_sector == filters["sector"])

        if "featured_only" in filters and filters["featured_only"]:
            query = query.filter(Property.featured == True)

        return query

    def _format_property_result(self, prop: Property) -> Dict[str, Any]:
        """Format property for API response."""
        try:
            location_coords = self.db.query(
                func.ST_Y(func.ST_Transform(prop.location, 4326)).label("lat"),
                func.ST_X(func.ST_Transform(prop.location, 4326)).label("lng"),
            ).first()

            return {
                "id": str(prop.id),
                "title": prop.title,
                "price_sale": prop.price_sale,
                "price_rent_monthly": prop.price_rent_monthly,
                "property_type": prop.property_type.value,
                "listing_type": prop.transaction_type.value,
                "bedrooms": prop.bedrooms,
                "bathrooms": prop.bathrooms,
                "area_total": prop.area_total,
                "address_street": prop.address_street,
                "address_sector": prop.address_sector,
                "address_city": prop.address_city,
                "address_province": prop.address_province,
                "location": {
                    "lat": float(location_coords.lat),
                    "lng": float(location_coords.lng),
                },
                "primary_image_url": prop.primary_image_url,
                "featured": prop.featured,
                "created_at": prop.created_at.isoformat(),
            }
        except Exception as e:
            logger.error(f"Error formatting property {prop.id}: {e}")
            # Return basic info if coordinates fail
            return {
                "id": str(prop.id),
                "title": prop.title,
                "property_type": prop.property_type.value,
                "listing_type": prop.transaction_type.value,
                "address_city": prop.address_city,
                "address_province": prop.address_province,
                "error": "coordinate_error",
            }

    def _get_area_context(
        self, lat: float, lng: float, radius_meters: float
    ) -> Dict[str, Any]:
        """Get contextual information about the search area."""
        try:
            # Get nearest airport
            nearest_airport = self.dr_utils.get_nearest_airport(lat, lng)

            # Get tourist zone info
            tourist_zone = self.dr_utils.get_tourist_zone(lat, lng)

            # Get market category
            market_info = self.dr_utils.categorize_location_by_market(lat, lng)

            # Get nearby sectors
            nearby_sectors = (
                self.db.query(PopularSector)
                .filter(
                    func.ST_DWithin(
                        func.cast(PopularSector.center_point, "geography"),
                        func.cast(
                            func.ST_SetSRID(func.ST_MakePoint(lng, lat), 4326),
                            "geography",
                        ),
                        radius_meters,
                    )
                )
                .order_by(desc(PopularSector.popularity_score))
                .limit(3)
                .all()
            )

            sector_info = []
            for sector in nearby_sectors:
                sector_info.append(
                    {
                        "name": sector.name,
                        "socioeconomic_level": sector.socioeconomic_level.value,
                        "popularity_score": sector.popularity_score,
                        "development_stage": sector.development_stage,
                    }
                )

            return {
                "nearest_airport": nearest_airport,
                "tourist_zone": tourist_zone,
                "market_info": market_info,
                "popular_sectors_nearby": sector_info,
                "search_radius_km": round(radius_meters / 1000, 2),
            }

        except Exception as e:
            logger.warning(f"Error getting area context: {e}")
            return {"error": "context_unavailable"}
