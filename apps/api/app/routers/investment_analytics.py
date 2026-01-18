"""Investment analytics API endpoints for property valuation and market insights."""

import logging
from datetime import datetime, timezone
from typing import Any, Dict, Optional

from fastapi import APIRouter, BackgroundTasks, HTTPException, Query, status
from sqlalchemy import text

from ..database import get_db_session
from ..schemas.investment import (
    AppreciationResponse,
    ComparablesResponse,
    MunicipalitiesResponse,
    PropertyAnalysisResponse,
    ProvincesResponse,
    ROIRequest,
    ROIResponse,
    SectorsResponse,
    ValuationRequest,
    ValuationResponse,
    ZoneMetricsResponse,
    ZoneRankingResponse,
)
from ..services.valuation_service import ValuationError, valuation_service

logger = logging.getLogger(__name__)

# Cache configuration
CACHE_MAX_AGE_HOURS = 168  # 7 days

router = APIRouter(
    prefix="/investment",
    tags=["Investment Analytics"],
    responses={
        400: {"description": "Bad request - invalid parameters"},
        404: {"description": "Not found - zone or data not available"},
        500: {"description": "Internal server error"},
    },
)


@router.post(
    "/valuation",
    response_model=ValuationResponse,
    summary="Estimate property value",
    description="""
    Estimate the current market value of a property based on comparable sales data.

    Uses historical transaction data from the Dominican Republic property registry
    to calculate price per m² for the specified zone and property type.

    The estimation uses a fallback hierarchy: sector → municipio → provincia
    to ensure results even in areas with limited data.
    """,
)
async def estimate_property_value(request: ValuationRequest):
    """Estimate property value based on comparables."""
    try:
        result = await valuation_service.estimate_property_value(
            provincia=request.provincia,
            municipio=request.municipio,
            sector=request.sector,
            tipo_inmueble=request.tipo_inmueble,
            area_m2=request.area_m2,
            zona=request.zona,
        )
        return ValuationResponse(**result)

    except ValuationError as e:
        logger.warning(f"Valuation error: {e.message}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=e.message,
        )
    except Exception as e:
        logger.error(f"Error estimating property value: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error processing valuation request",
        )


@router.get(
    "/zones/{provincia}/appreciation",
    response_model=AppreciationResponse,
    summary="Get zone appreciation history",
    description="""
    Calculate historical appreciation rate for a geographic zone.

    Returns year-over-year price per m² changes and calculates
    average annual appreciation over the specified period.

    Useful for understanding market trends and projecting future values.
    """,
)
async def get_zone_appreciation(
    provincia: str,
    municipio: Optional[str] = Query(None, description="Filter by municipality"),
    sector: Optional[str] = Query(None, description="Filter by sector"),
    years: int = Query(5, ge=1, le=20, description="Number of years to analyze"),
):
    """Get historical appreciation for a zone."""
    try:
        result = await valuation_service.get_zone_appreciation(
            provincia=provincia,
            municipio=municipio,
            sector=sector,
            years=years,
        )
        return AppreciationResponse(**result)

    except ValuationError as e:
        logger.warning(f"Appreciation error: {e.message}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=e.message,
        )
    except Exception as e:
        logger.error(f"Error getting zone appreciation: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error processing appreciation request",
        )


@router.post(
    "/roi",
    response_model=ROIResponse,
    summary="Calculate investment ROI",
    description="""
    Project future value and calculate ROI for a potential property investment.

    Uses historical appreciation rates from the specified zone to project
    future value over the investment horizon.

    **Note**: Past performance does not guarantee future results.
    """,
)
async def calculate_investment_roi(request: ROIRequest):
    """Calculate projected ROI for an investment."""
    try:
        result = await valuation_service.calculate_investment_roi(
            valor_compra=request.valor_compra,
            provincia=request.provincia,
            municipio=request.municipio,
            sector=request.sector,
            horizonte_anos=request.horizonte_anos,
        )
        return ROIResponse(**result)

    except ValuationError as e:
        logger.warning(f"ROI calculation error: {e.message}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=e.message,
        )
    except Exception as e:
        logger.error(f"Error calculating ROI: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error processing ROI request",
        )


@router.get(
    "/comparables",
    response_model=ComparablesResponse,
    summary="Find comparable properties",
    description="""
    Search for comparable properties based on location, type, and area.

    Returns properties within ±20% of the specified area in the same
    zone and of the same type, ordered by most recent first.
    """,
)
async def get_comparables(
    provincia: str = Query(..., description="Province name"),
    municipio: str = Query(..., description="Municipality name"),
    tipo_inmueble: str = Query(
        ..., description="Property type: Vivienda, Local Comercial, Solar"
    ),
    area_m2: float = Query(..., gt=0, description="Target area in m²"),
    sector: Optional[str] = Query(None, description="Sector name (optional)"),
    limit: int = Query(10, ge=1, le=50, description="Maximum results to return"),
):
    """Find comparable properties."""
    try:
        result = await valuation_service.get_comparables(
            provincia=provincia,
            municipio=municipio,
            sector=sector,
            tipo_inmueble=tipo_inmueble,
            area_m2=area_m2,
            limit=limit,
        )
        return ComparablesResponse(**result)

    except Exception as e:
        logger.error(f"Error getting comparables: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error processing comparables request",
        )


@router.get(
    "/zones/{provincia}/metrics",
    response_model=ZoneMetricsResponse,
    summary="Get zone market metrics",
    description="""
    Get aggregated market metrics for a geographic zone.

    Returns total properties, average prices, price ranges, and
    distribution by property type.
    """,
)
async def get_zone_metrics(
    provincia: str,
    municipio: Optional[str] = Query(None, description="Filter by municipality"),
    sector: Optional[str] = Query(None, description="Filter by sector"),
):
    """Get market metrics for a zone."""
    try:
        result = await valuation_service.get_zone_metrics(
            provincia=provincia,
            municipio=municipio,
            sector=sector,
        )
        return ZoneMetricsResponse(**result)

    except Exception as e:
        logger.error(f"Error getting zone metrics: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error processing zone metrics request",
        )


@router.get(
    "/zones/ranking",
    response_model=ZoneRankingResponse,
    summary="Get zones ranking",
    description="""
    Get a ranking of zones by different criteria:

    - **apreciacion**: Sort by annual appreciation rate (highest first)
    - **volumen**: Sort by number of properties (most active markets first)
    - **precio_m2**: Sort by price per m² (most expensive first)
    """,
)
async def get_zones_ranking(
    orden_por: str = Query(
        "apreciacion",
        description="Ranking criteria: apreciacion, volumen, precio_m2",
        pattern="^(apreciacion|volumen|precio_m2)$",
    ),
    limit: int = Query(20, ge=1, le=100, description="Maximum zones to return"),
):
    """Get ranking of zones by specified criteria."""
    try:
        result = await valuation_service.get_zones_ranking(
            orden_por=orden_por,
            limit=limit,
        )
        return ZoneRankingResponse(**result)

    except Exception as e:
        logger.error(f"Error getting zones ranking: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error processing ranking request",
        )


@router.get(
    "/geography/provinces",
    response_model=ProvincesResponse,
    summary="List provinces",
    description="Get list of all provinces with basic statistics.",
)
async def get_provinces():
    """Get list of provinces with stats."""
    try:
        result = await valuation_service.get_provinces()
        return ProvincesResponse(**result)

    except Exception as e:
        logger.error(f"Error getting provinces: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error processing provinces request",
        )


@router.get(
    "/geography/municipalities/{provincia}",
    response_model=MunicipalitiesResponse,
    summary="List municipalities",
    description="Get list of municipalities in a province with statistics.",
)
async def get_municipalities(provincia: str):
    """Get municipalities for a province."""
    try:
        result = await valuation_service.get_municipalities(provincia=provincia)
        return MunicipalitiesResponse(**result)

    except Exception as e:
        logger.error(f"Error getting municipalities: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error processing municipalities request",
        )


@router.get(
    "/geography/sectors/{provincia}/{municipio}",
    response_model=SectorsResponse,
    summary="List sectors",
    description="Get list of sectors in a municipality with statistics.",
)
async def get_sectors(provincia: str, municipio: str):
    """Get sectors for a municipality."""
    try:
        result = await valuation_service.get_sectors(
            provincia=provincia,
            municipio=municipio,
        )
        return SectorsResponse(**result)

    except Exception as e:
        logger.error(f"Error getting sectors: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error processing sectors request",
        )


@router.get(
    "/analyze/{property_id}",
    response_model=PropertyAnalysisResponse,
    summary="Unified property investment analysis",
    description="""
    Perform comprehensive investment analysis for a property in a single request.

    This endpoint first checks the pre-computed cache for fast responses. If the cache
    is fresh (less than 7 days old), it returns immediately. Otherwise, it falls back
    to real-time calculation and updates the cache in the background.

    **Performance**:
    - Cached response: ~50ms (vs 2-5 seconds for real-time calculation)
    - Cache is refreshed daily via background task

    **Benefits**:
    - Single API call instead of 5 separate calls
    - Automatic location normalization (handles "Santo Domingo Centro" → "Distrito Nacional" etc.)
    - Graceful degradation: returns partial results if some metrics fail
    - Data quality metrics included

    **Returns**:
    - valuation: Estimated property value based on comparables
    - appreciation: Historical zone appreciation trends
    - roi: Projected ROI over 5 years
    - comparables: Similar properties in the zone
    - zone_metrics: Market metrics for the zone
    - data_quality: Confidence score and data availability info
    - errors: Any partial failures (metric name → error message)
    - _cache_info: Cache metadata (only when served from cache)
    """,
)
async def analyze_property(
    property_id: str,
    background_tasks: BackgroundTasks,
    force_refresh: bool = Query(
        False,
        description="Force recalculation, bypassing cache",
    ),
):
    """Perform unified investment analysis for a property."""
    try:
        # Try to get from cache first (unless force_refresh)
        if not force_refresh:
            cached_result = await _get_cached_analytics(property_id)
            if cached_result:
                logger.debug(f"Returning cached analytics for property {property_id}")
                return PropertyAnalysisResponse(**cached_result)

        # Cache miss or stale - calculate in real-time
        logger.info(f"Cache miss for property {property_id}, calculating in real-time")
        result = await valuation_service.analyze_property(property_id=property_id)

        # Update cache in background
        background_tasks.add_task(_update_cache_async, property_id, result)

        return PropertyAnalysisResponse(**result)

    except ValuationError as e:
        logger.warning(f"Analysis error for property {property_id}: {e.message}")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=e.message,
        )
    except Exception as e:
        logger.error(f"Error analyzing property {property_id}: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error processing property analysis request",
        )


@router.post(
    "/analyze/{property_id}/refresh",
    response_model=PropertyAnalysisResponse,
    summary="Force refresh property analytics cache",
    description="""
    Force recalculation of investment analytics for a property and update the cache.

    Use this endpoint when:
    - Property data has been updated
    - You need the most current analytics
    - Cache seems stale or incorrect
    """,
)
async def refresh_property_analytics(property_id: str):
    """Force refresh and return updated analytics."""
    try:
        # Calculate fresh analytics
        result = await valuation_service.analyze_property(property_id=property_id)

        # Update cache synchronously
        await _update_cache_async(property_id, result)

        return PropertyAnalysisResponse(**result)

    except ValuationError as e:
        logger.warning(f"Analysis error for property {property_id}: {e.message}")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=e.message,
        )
    except Exception as e:
        logger.error(f"Error refreshing property {property_id}: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error refreshing property analytics",
        )


async def _get_cached_analytics(property_id: str) -> Optional[Dict[str, Any]]:
    """
    Get cached analytics for a property if fresh.

    Returns None if:
    - No cache exists
    - Cache is marked stale
    - Cache is older than CACHE_MAX_AGE_HOURS
    """
    try:
        async with get_db_session() as db:
            query = text(
                f"""
                SELECT
                    valuation, appreciation, roi, comparables, zone_metrics,
                    data_quality, errors, cached_at, cache_duration_ms, is_stale
                FROM property_investment_cache
                WHERE property_id = :property_id
                  AND is_stale = false
                  AND cached_at > NOW() - INTERVAL '{CACHE_MAX_AGE_HOURS} hours'
            """
            )

            result = await db.execute(
                query,
                {"property_id": property_id},
            )
            row = result.fetchone()

            if not row:
                return None

            # Build response from cache
            return {
                "property_id": property_id,
                "valuation": row.valuation,
                "appreciation": row.appreciation,
                "roi": row.roi,
                "comparables": row.comparables,
                "zone_metrics": row.zone_metrics,
                "data_quality": row.data_quality,
                "errors": row.errors or {},
                "_cache_info": {
                    "cached_at": row.cached_at.isoformat() if row.cached_at else None,
                    "cache_duration_ms": row.cache_duration_ms,
                    "is_stale": row.is_stale,
                    "source": "cache",
                },
            }

    except Exception as e:
        logger.warning(f"Error reading cache for property {property_id}: {e}")
        return None


async def _update_cache_async(property_id: str, analytics: Dict[str, Any]) -> None:
    """Update the cache with fresh analytics data."""
    try:
        import json
        import time

        start_time = time.time()

        # Extract summary metrics
        estimated_value = None
        confidence_score = None
        appreciation_rate_5y = None
        roi_projected_5y = None

        if analytics.get("valuation"):
            estimated_value = analytics["valuation"].get("valor_estimado")
            confidence_score = analytics["valuation"].get("confianza", 0) / 100

        if analytics.get("appreciation"):
            hist = analytics["appreciation"].get("historico", [])
            if len(hist) >= 2:
                rates = []
                for i in range(1, len(hist)):
                    prev = hist[i - 1].get("precio_por_m2", 0)
                    curr = hist[i].get("precio_por_m2", 0)
                    if prev and prev > 0:
                        rates.append((curr - prev) / prev * 100)
                if rates:
                    appreciation_rate_5y = sum(rates) / len(rates)

        if analytics.get("roi"):
            roi_projected_5y = analytics["roi"].get("roi_total")

        # Extract location
        location_normalized = analytics.get("data_quality", {}).get("location_resolved")
        provincia = municipio = sector = None
        if location_normalized:
            parts = location_normalized.split(" / ")
            if len(parts) >= 1:
                provincia = parts[0]
            if len(parts) >= 2:
                municipio = parts[1]
            if len(parts) >= 3:
                sector = parts[2]

        cache_duration_ms = int((time.time() - start_time) * 1000)

        async with get_db_session() as db:
            upsert_query = text(
                """
                INSERT INTO property_investment_cache (
                    property_id, valuation, appreciation, roi, comparables, zone_metrics,
                    data_quality, errors, location_normalized, provincia, municipio, sector,
                    cached_at, cache_duration_ms, is_stale,
                    estimated_value, confidence_score, appreciation_rate_5y, roi_projected_5y
                ) VALUES (
                    :property_id, :valuation, :appreciation, :roi, :comparables, :zone_metrics,
                    :data_quality, :errors, :location_normalized, :provincia, :municipio, :sector,
                    NOW(), :cache_duration_ms, false,
                    :estimated_value, :confidence_score, :appreciation_rate_5y, :roi_projected_5y
                )
                ON CONFLICT (property_id) DO UPDATE SET
                    valuation = EXCLUDED.valuation,
                    appreciation = EXCLUDED.appreciation,
                    roi = EXCLUDED.roi,
                    comparables = EXCLUDED.comparables,
                    zone_metrics = EXCLUDED.zone_metrics,
                    data_quality = EXCLUDED.data_quality,
                    errors = EXCLUDED.errors,
                    location_normalized = EXCLUDED.location_normalized,
                    provincia = EXCLUDED.provincia,
                    municipio = EXCLUDED.municipio,
                    sector = EXCLUDED.sector,
                    cached_at = NOW(),
                    cache_duration_ms = EXCLUDED.cache_duration_ms,
                    is_stale = false,
                    estimated_value = EXCLUDED.estimated_value,
                    confidence_score = EXCLUDED.confidence_score,
                    appreciation_rate_5y = EXCLUDED.appreciation_rate_5y,
                    roi_projected_5y = EXCLUDED.roi_projected_5y,
                    updated_at = NOW()
            """
            )

            params = {
                "property_id": property_id,
                "valuation": (
                    json.dumps(analytics.get("valuation"))
                    if analytics.get("valuation")
                    else None
                ),
                "appreciation": (
                    json.dumps(analytics.get("appreciation"))
                    if analytics.get("appreciation")
                    else None
                ),
                "roi": (
                    json.dumps(analytics.get("roi")) if analytics.get("roi") else None
                ),
                "comparables": (
                    json.dumps(analytics.get("comparables"))
                    if analytics.get("comparables")
                    else None
                ),
                "zone_metrics": (
                    json.dumps(analytics.get("zone_metrics"))
                    if analytics.get("zone_metrics")
                    else None
                ),
                "data_quality": (
                    json.dumps(analytics.get("data_quality"))
                    if analytics.get("data_quality")
                    else None
                ),
                "errors": json.dumps(analytics.get("errors", {})),
                "location_normalized": location_normalized,
                "provincia": provincia,
                "municipio": municipio,
                "sector": sector,
                "cache_duration_ms": cache_duration_ms,
                "estimated_value": estimated_value,
                "confidence_score": confidence_score,
                "appreciation_rate_5y": appreciation_rate_5y,
                "roi_projected_5y": roi_projected_5y,
            }

            await db.execute(upsert_query, params)
            await db.commit()

            logger.debug(f"Updated cache for property {property_id}")

    except Exception as e:
        logger.error(f"Failed to update cache for property {property_id}: {e}")


@router.post(
    "/cache/warm-up",
    summary="Warm up analytics cache for properties",
    description="""
    Pre-compute and cache investment analytics for properties.
    
    Use this endpoint to:
    - Warm up cache for specific properties by providing property_ids
    - Warm up cache for all properties without cached analytics (property_ids=None)
    - Refresh stale cache entries (include_stale=True)
    
    Processing is done in batches to avoid overloading the system.
    """,
)
async def warm_up_cache(
    property_ids: Optional[list[str]] = Query(
        None, description="Specific property IDs to warm up (if None, finds uncached)"
    ),
    include_stale: bool = Query(
        False, description="Include properties with stale cache"
    ),
    limit: int = Query(100, ge=1, le=500, description="Maximum properties to process"),
    background_tasks: BackgroundTasks = None,
):
    """Warm up analytics cache for properties without cached data."""
    import asyncio

    async with get_db_session() as db:
        if property_ids:
            # Use provided property IDs
            query = text(
                """
                SELECT id FROM properties 
                WHERE id = ANY(:ids) AND status = 'active'
                LIMIT :limit
            """
            )
            result = await db.execute(query, {"ids": property_ids, "limit": limit})
        else:
            # Find properties without cache or with stale cache
            if include_stale:
                query = text(
                    """
                    SELECT p.id 
                    FROM properties p
                    LEFT JOIN property_investment_cache c ON p.id = c.property_id
                    WHERE p.status = 'active'
                    AND (c.property_id IS NULL OR c.is_stale = true)
                    ORDER BY p.created_at DESC
                    LIMIT :limit
                """
                )
            else:
                query = text(
                    """
                    SELECT p.id 
                    FROM properties p
                    LEFT JOIN property_investment_cache c ON p.id = c.property_id
                    WHERE p.status = 'active'
                    AND c.property_id IS NULL
                    ORDER BY p.created_at DESC
                    LIMIT :limit
                """
                )
            result = await db.execute(query, {"limit": limit})

        rows = result.fetchall()
        target_ids = [str(row[0]) for row in rows]

    if not target_ids:
        return {
            "success": True,
            "message": "No properties need cache warm-up",
            "processed": 0,
            "succeeded": 0,
            "failed": 0,
            "property_ids": [],
        }

    # Process in batches
    batch_size = 10
    succeeded = 0
    failed = 0
    failed_ids = []

    for i in range(0, len(target_ids), batch_size):
        batch = target_ids[i : i + batch_size]

        async def process_property(prop_id: str) -> bool:
            try:
                result = await valuation_service.analyze_property(property_id=prop_id)
                await _update_cache_async(prop_id, result)
                return True
            except Exception as e:
                logger.warning(f"Failed to warm cache for {prop_id}: {e}")
                return False

        # Process batch concurrently
        results = await asyncio.gather(
            *[process_property(pid) for pid in batch], return_exceptions=True
        )

        for pid, res in zip(batch, results):
            if res is True:
                succeeded += 1
            else:
                failed += 1
                failed_ids.append(pid)

    return {
        "success": True,
        "message": f"Cache warm-up completed: {succeeded} succeeded, {failed} failed",
        "processed": len(target_ids),
        "succeeded": succeeded,
        "failed": failed,
        "failed_ids": failed_ids[:10] if failed_ids else [],  # Limit to first 10
    }
