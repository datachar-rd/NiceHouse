#!/usr/bin/env python3
"""
Script to materialize investment analytics cache for all properties.

This script pre-computes investment analytics (valuation, appreciation, ROI,
comparables, zone metrics) for all active properties and stores them in the
property_investment_cache table for fast API responses.

OPTIMIZATIONS (v2):
- Pre-fetches zone analytics for all unique locations before processing
- Uses stored procedure for O(1) zone lookups instead of O(n) DWH queries
- Processes properties in batches with shared zone data
- Expected performance: 1-3s per property (vs 30-70s before)

Usage:
    # Run with default settings (batch_size=50, only stale/missing cache)
    python scripts/materialize_investment_cache.py

    # Force refresh all properties
    python scripts/materialize_investment_cache.py --force

    # Custom batch size
    python scripts/materialize_investment_cache.py --batch-size 100

    # Refresh specific property
    python scripts/materialize_investment_cache.py --property-id <uuid>

    # Dry run (show what would be processed)
    python scripts/materialize_investment_cache.py --dry-run
"""

import argparse
import asyncio
import logging
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy import text

from app.database import get_db_session, init_database
from app.services.valuation_service import ValuationError, valuation_service

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)


async def get_properties_to_cache(
    force_refresh: bool = False,
    max_age_hours: int = 168,
    property_id: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """Get list of properties that need caching with location info."""
    async with get_db_session() as db:
        if property_id:
            query = text("""
                SELECT p.id, p.title,
                       p.province as provincia, p.city as municipio, p.neighborhood as sector,
                       p.property_type
                FROM properties p
                WHERE p.id = :property_id
                  AND p.deleted_at IS NULL
            """)
            result = await db.execute(query, {"property_id": property_id})
        elif force_refresh:
            query = text("""
                SELECT p.id, p.title,
                       p.province as provincia, p.city as municipio, p.neighborhood as sector,
                       p.property_type
                FROM properties p
                WHERE p.deleted_at IS NULL
                  AND p.status = 'disponible'
                ORDER BY p.created_at DESC
            """)
            result = await db.execute(query)
        else:
            query = text(f"""
                SELECT p.id, p.title,
                       p.province as provincia, p.city as municipio, p.neighborhood as sector,
                       p.property_type
                FROM properties p
                LEFT JOIN property_investment_cache c ON p.id = c.property_id
                WHERE p.deleted_at IS NULL
                  AND p.status = 'disponible'
                  AND (
                      c.id IS NULL
                      OR c.is_stale = true
                      OR c.cached_at < NOW() - INTERVAL '{max_age_hours} hours'
                  )
                ORDER BY c.cached_at NULLS FIRST, p.created_at DESC
            """)
            result = await db.execute(query)

        rows = result.fetchall()
        return [
            {
                "id": str(row.id),
                "title": row.title,
                "provincia": row.provincia,
                "municipio": row.municipio,
                "sector": row.sector,
                "property_type": row.property_type,
            }
            for row in rows
        ]


def get_unique_zones(properties: List[Dict[str, Any]]) -> List[Tuple[str, str, Optional[str], str]]:
    """Extract unique zone combinations from properties list."""
    type_mapping = {
        "casa": "Vivienda",
        "apartamento": "Vivienda",
        "penthouse": "Vivienda",
        "villa": "Vivienda",
        "terreno": "Solar",
        "solar": "Solar",
        "local": "Local Comercial",
        "oficina": "Local Comercial",
        "comercial": "Local Comercial",
    }

    unique_zones = set()
    for prop in properties:
        provincia = prop.get("provincia") or ""
        municipio = prop.get("municipio") or ""
        sector = prop.get("sector")
        property_type = prop.get("property_type", "casa")
        tipo_inmueble = type_mapping.get(property_type.lower() if property_type else "casa", "Vivienda")

        if provincia and municipio:
            # Normalize location
            normalized = valuation_service.normalize_location(
                province=provincia,
                city=municipio,
                sector=sector,
            )
            prov, muni, sect = normalized
            unique_zones.add((prov, muni, sect, tipo_inmueble))

    return list(unique_zones)


async def prefetch_zone_analytics(
    zones: List[Tuple[str, str, Optional[str], str]]
) -> Dict[Tuple[str, str, Optional[str], str], Dict[str, Any]]:
    """
    Pre-fetch zone analytics for all unique locations using stored procedure.

    This dramatically reduces query time by batching zone lookups instead of
    making individual queries per property.
    """
    zone_cache: Dict[Tuple[str, str, Optional[str], str], Dict[str, Any]] = {}

    if not zones:
        return zone_cache

    async with get_db_session() as db:
        for provincia, municipio, sector, tipo_inmueble in zones:
            try:
                zone_data = await valuation_service.get_zone_analytics_fast(
                    provincia=provincia,
                    municipio=municipio,
                    sector=sector,
                    tipo_inmueble=tipo_inmueble,
                    db=db,
                )
                zone_cache[(provincia, municipio, sector, tipo_inmueble)] = zone_data
            except Exception as e:
                logger.warning(f"Failed to prefetch zone {provincia}/{municipio}/{sector}: {e}")
                zone_cache[(provincia, municipio, sector, tipo_inmueble)] = {}

    return zone_cache


async def cache_property_analytics_fast(
    property_id: str,
    zone_cache: Dict[Tuple[str, str, Optional[str], str], Dict[str, Any]],
) -> Dict[str, Any]:
    """
    Compute and cache analytics for a single property using pre-fetched zone data.

    This is the optimized version that uses pre-fetched zone analytics
    instead of making individual DWH queries.
    """
    import json

    start_time = time.time()

    try:
        # Get property info to determine zone key
        async with get_db_session() as db:
            query = text("""
                SELECT province, city, neighborhood, property_type
                FROM properties WHERE id = :property_id
            """)
            result = await db.execute(query, {"property_id": property_id})
            row = result.fetchone()

            if not row:
                return {
                    "property_id": property_id,
                    "cached": False,
                    "error": "Property not found",
                }

            # Normalize location
            provincia, municipio, sector = valuation_service.normalize_location(
                province=row.province or "",
                city=row.city,
                sector=row.neighborhood,
            )

            # Map property type
            type_mapping = {
                "casa": "Vivienda",
                "apartamento": "Vivienda",
                "penthouse": "Vivienda",
                "villa": "Vivienda",
                "terreno": "Solar",
                "solar": "Solar",
                "local": "Local Comercial",
                "oficina": "Local Comercial",
                "comercial": "Local Comercial",
            }
            property_type = row.property_type or "casa"
            tipo_inmueble = type_mapping.get(property_type.lower(), "Vivienda")

            # Get pre-fetched zone data
            zone_key = (provincia, municipio, sector, tipo_inmueble)
            zone_data = zone_cache.get(zone_key, {})

            # Use fast analysis method with pre-fetched zone data
            analytics = await valuation_service.analyze_property_fast(
                property_id=property_id,
                zone_data=zone_data,
                db=db,
            )

        # Extract summary metrics
        estimated_value = None
        confidence_score = None
        appreciation_rate_5y = None
        roi_projected_5y = None

        if analytics.get("valuation"):
            estimated_value = analytics["valuation"].get("valor_estimado")
            confidence_score = analytics["valuation"].get("confianza", 0) / 100

        if analytics.get("appreciation"):
            appreciation_rate_5y = analytics["appreciation"].get("apreciacion_anual_promedio")

        if analytics.get("roi"):
            roi_projected_5y = analytics["roi"].get("roi_total")

        # Extract location
        location_normalized = analytics.get("data_quality", {}).get("location_resolved")
        loc_provincia = loc_municipio = loc_sector = None
        if location_normalized:
            parts = location_normalized.split(" / ")
            if len(parts) >= 1:
                loc_provincia = parts[0]
            if len(parts) >= 2:
                loc_municipio = parts[1]
            if len(parts) >= 3:
                loc_sector = parts[2]

        cache_duration_ms = int((time.time() - start_time) * 1000)

        # Upsert cache
        async with get_db_session() as db:
            upsert_query = text("""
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
            """)

            params = {
                "property_id": property_id,
                "valuation": json.dumps(analytics.get("valuation")) if analytics.get("valuation") else None,
                "appreciation": json.dumps(analytics.get("appreciation")) if analytics.get("appreciation") else None,
                "roi": json.dumps(analytics.get("roi")) if analytics.get("roi") else None,
                "comparables": json.dumps(analytics.get("comparables")) if analytics.get("comparables") else None,
                "zone_metrics": json.dumps(analytics.get("zone_metrics")) if analytics.get("zone_metrics") else None,
                "data_quality": json.dumps(analytics.get("data_quality")) if analytics.get("data_quality") else None,
                "errors": json.dumps(analytics.get("errors", {})),
                "location_normalized": location_normalized,
                "provincia": loc_provincia,
                "municipio": loc_municipio,
                "sector": loc_sector,
                "cache_duration_ms": cache_duration_ms,
                "estimated_value": estimated_value,
                "confidence_score": confidence_score,
                "appreciation_rate_5y": appreciation_rate_5y,
                "roi_projected_5y": roi_projected_5y,
            }

            await db.execute(upsert_query, params)
            await db.commit()

        return {
            "property_id": property_id,
            "cached": True,
            "duration_ms": cache_duration_ms,
            "location": location_normalized,
            "errors": len(analytics.get("errors", {})),
        }

    except ValuationError as e:
        logger.warning(f"Valuation error for {property_id}: {e.message}")
        return {
            "property_id": property_id,
            "cached": False,
            "error": e.message,
        }
    except Exception as e:
        logger.error(f"Error caching {property_id}: {e}")
        return {
            "property_id": property_id,
            "cached": False,
            "error": str(e),
        }


async def materialize_cache(
    batch_size: int = 50,
    force_refresh: bool = False,
    max_age_hours: int = 168,
    property_id: Optional[str] = None,
    dry_run: bool = False,
) -> Dict[str, Any]:
    """Main function to materialize the cache with zone pre-fetching."""
    # Initialize database connection
    await init_database()

    start_time = time.time()

    logger.info("=" * 60)
    logger.info("Investment Analytics Cache Materialization (v2 - Optimized)")
    logger.info("=" * 60)
    logger.info(f"  Batch size: {batch_size}")
    logger.info(f"  Force refresh: {force_refresh}")
    logger.info(f"  Max age: {max_age_hours} hours")
    logger.info(f"  Dry run: {dry_run}")
    if property_id:
        logger.info(f"  Property ID: {property_id}")
    logger.info("=" * 60)

    # Get properties to process
    properties = await get_properties_to_cache(
        force_refresh=force_refresh,
        max_age_hours=max_age_hours,
        property_id=property_id,
    )

    logger.info(f"Found {len(properties)} properties to process")

    if dry_run:
        logger.info("\n[DRY RUN] Would process the following properties:")
        for i, prop in enumerate(properties[:20]):
            logger.info(f"  {i+1}. {prop['id'][:8]}... - {prop['title'][:50] if prop['title'] else 'Unknown'}")
        if len(properties) > 20:
            logger.info(f"  ... and {len(properties) - 20} more")
        return {
            "dry_run": True,
            "total_properties": len(properties),
        }

    if not properties:
        logger.info("No properties need caching. All caches are fresh!")
        return {
            "total": 0,
            "cached": 0,
            "errors": 0,
            "elapsed_seconds": 0,
        }

    # Pre-fetch zone analytics for all unique zones
    logger.info("\n[OPTIMIZATION] Pre-fetching zone analytics...")
    prefetch_start = time.time()
    unique_zones = get_unique_zones(properties)
    logger.info(f"  Found {len(unique_zones)} unique zones")

    zone_cache = await prefetch_zone_analytics(unique_zones)
    prefetch_elapsed = time.time() - prefetch_start
    logger.info(f"  Pre-fetched {len(zone_cache)} zones in {prefetch_elapsed:.1f}s")

    # Process properties in batches
    stats = {
        "total": len(properties),
        "cached": 0,
        "errors": 0,
        "error_details": [],
        "prefetch_time": round(prefetch_elapsed, 2),
    }

    for i in range(0, len(properties), batch_size):
        batch = properties[i : i + batch_size]
        batch_num = (i // batch_size) + 1
        total_batches = (len(properties) + batch_size - 1) // batch_size

        logger.info(f"\nProcessing batch {batch_num}/{total_batches} ({len(batch)} properties)")

        for j, prop in enumerate(batch):
            prop_id = prop["id"]
            title = prop["title"][:40] if prop["title"] else "Unknown"

            result = await cache_property_analytics_fast(prop_id, zone_cache)

            if result.get("cached"):
                stats["cached"] += 1
                duration = result.get("duration_ms", 0)
                location = result.get("location", "Unknown")
                logger.info(
                    f"  [{j+1}/{len(batch)}] {prop_id[:8]}... OK ({duration}ms) - {location}"
                )
            else:
                stats["errors"] += 1
                error = result.get("error", "Unknown error")
                stats["error_details"].append(f"{prop_id}: {error}")
                logger.warning(f"  [{j+1}/{len(batch)}] {prop_id[:8]}... FAILED - {error}")

        # Progress update
        processed = min(i + batch_size, len(properties))
        elapsed = time.time() - start_time
        rate = processed / elapsed if elapsed > 0 else 0
        eta = (len(properties) - processed) / rate if rate > 0 else 0

        logger.info(
            f"  Progress: {processed}/{len(properties)} "
            f"({processed/len(properties)*100:.1f}%) - "
            f"Rate: {rate:.1f}/s - ETA: {eta:.0f}s"
        )

    # Final summary
    elapsed = time.time() - start_time
    stats["elapsed_seconds"] = round(elapsed, 2)

    logger.info("\n" + "=" * 60)
    logger.info("SUMMARY")
    logger.info("=" * 60)
    logger.info(f"  Total properties: {stats['total']}")
    logger.info(f"  Successfully cached: {stats['cached']}")
    logger.info(f"  Errors: {stats['errors']}")
    logger.info(f"  Zone prefetch time: {stats['prefetch_time']}s")
    logger.info(f"  Total elapsed time: {elapsed:.1f}s")
    if stats['total'] > 0:
        logger.info(f"  Average rate: {stats['total']/elapsed:.2f} properties/second")
        avg_per_property = (elapsed - stats['prefetch_time']) / stats['total'] if stats['total'] > 0 else 0
        logger.info(f"  Average per property: {avg_per_property*1000:.0f}ms (excluding prefetch)")

    if stats["error_details"]:
        logger.info("\nErrors encountered:")
        for error in stats["error_details"][:10]:
            logger.info(f"  - {error}")
        if len(stats["error_details"]) > 10:
            logger.info(f"  ... and {len(stats['error_details']) - 10} more errors")

    return stats


def main():
    parser = argparse.ArgumentParser(
        description="Materialize investment analytics cache for properties (v2 - Optimized)",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
    # Run with default settings
    python scripts/materialize_investment_cache.py

    # Force refresh all properties
    python scripts/materialize_investment_cache.py --force

    # Custom batch size
    python scripts/materialize_investment_cache.py --batch-size 100

    # Refresh specific property
    python scripts/materialize_investment_cache.py --property-id abc-123

    # Dry run
    python scripts/materialize_investment_cache.py --dry-run
        """,
    )

    parser.add_argument(
        "--batch-size",
        type=int,
        default=50,
        help="Number of properties to process in each batch (default: 50)",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Force refresh all properties, ignoring cache age",
    )
    parser.add_argument(
        "--max-age",
        type=int,
        default=168,
        help="Only refresh caches older than this many hours (default: 168 = 7 days)",
    )
    parser.add_argument(
        "--property-id",
        type=str,
        help="Refresh cache for a specific property ID only",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Show what would be processed without actually caching",
    )
    parser.add_argument(
        "--verbose",
        "-v",
        action="store_true",
        help="Enable verbose (debug) logging",
    )

    args = parser.parse_args()

    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)

    try:
        stats = asyncio.run(
            materialize_cache(
                batch_size=args.batch_size,
                force_refresh=args.force,
                max_age_hours=args.max_age,
                property_id=args.property_id,
                dry_run=args.dry_run,
            )
        )

        # Exit with error code if there were failures
        if stats.get("errors", 0) > 0:
            sys.exit(1)

    except KeyboardInterrupt:
        logger.info("\nInterrupted by user")
        sys.exit(130)
    except Exception as e:
        logger.error(f"Fatal error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
