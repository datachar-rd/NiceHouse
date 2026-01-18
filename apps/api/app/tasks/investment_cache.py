"""Celery tasks for investment analytics cache materialization.

This module provides tasks to pre-compute and cache investment analytics
for all active properties, dramatically improving API response times.

The main task `materialize_investment_cache` iterates through all active
properties and computes their investment analytics (valuation, appreciation,
ROI, comparables, zone metrics) storing the results in the
property_investment_cache table.

Usage:
    # Trigger manually from Python
    from app.tasks.investment_cache import materialize_investment_cache
    materialize_investment_cache.delay()

    # Or trigger a single property refresh
    from app.tasks.investment_cache import refresh_property_cache
    refresh_property_cache.delay(property_id="uuid-here")
"""

import logging
import time
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db_session
from ..services.valuation_service import ValuationService, valuation_service

logger = logging.getLogger(__name__)

# Use the same Celery app from notifications
from .notifications import celery_app


@celery_app.task(bind=True, max_retries=3)
def materialize_investment_cache(
    self,
    batch_size: int = 50,
    force_refresh: bool = False,
    max_age_hours: int = 168,
):
    """
    Materialize investment analytics cache for all active properties.

    This task iterates through all active properties and computes their
    investment analytics, storing the results in property_investment_cache.

    Args:
        batch_size: Number of properties to process in each batch
        force_refresh: If True, refresh all properties regardless of cache age
        max_age_hours: Only refresh properties with cache older than this (default 7 days)

    Returns:
        Dict with statistics about the refresh operation
    """
    try:
        import asyncio

        return asyncio.run(
            _materialize_investment_cache_async(
                batch_size=batch_size,
                force_refresh=force_refresh,
                max_age_hours=max_age_hours,
            )
        )
    except Exception as e:
        logger.error(f"Failed to materialize investment cache: {e}")
        raise self.retry(countdown=300, exc=e)


@celery_app.task(bind=True, max_retries=3)
def refresh_property_cache(self, property_id: str):
    """
    Refresh investment cache for a single property.

    Args:
        property_id: UUID of the property to refresh

    Returns:
        Dict with the cached analytics data
    """
    try:
        import asyncio

        return asyncio.run(_refresh_single_property_async(property_id))
    except Exception as e:
        logger.error(f"Failed to refresh property cache for {property_id}: {e}")
        raise self.retry(countdown=60, exc=e)


@celery_app.task(bind=True, max_retries=3)
def mark_property_cache_stale(self, property_id: str):
    """
    Mark a property's cache as stale (needs refresh).

    This is useful when a property is updated and its analytics
    should be recalculated on next access.

    Args:
        property_id: UUID of the property to mark stale
    """
    try:
        import asyncio

        return asyncio.run(_mark_stale_async(property_id))
    except Exception as e:
        logger.error(f"Failed to mark cache stale for {property_id}: {e}")
        raise self.retry(countdown=30, exc=e)


async def _materialize_investment_cache_async(
    batch_size: int = 50,
    force_refresh: bool = False,
    max_age_hours: int = 168,
) -> Dict[str, Any]:
    """Async implementation of cache materialization."""
    async with get_db_session() as db:
        start_time = datetime.now(timezone.utc)
        stats = {
            "total_properties": 0,
            "processed": 0,
            "cached": 0,
            "skipped": 0,
            "errors": 0,
            "error_details": [],
        }

        try:
            logger.info(
                f"Starting investment cache materialization "
                f"(batch_size={batch_size}, force={force_refresh}, max_age={max_age_hours}h)"
            )

            # Get all active properties that need caching
            if force_refresh:
                # Get all active properties
                query = text(
                    """
                    SELECT p.id, p.title
                    FROM properties p
                    WHERE p.deleted_at IS NULL
                      AND p.status = 'disponible'
                    ORDER BY p.created_at DESC
                """
                )
            else:
                # Get properties with stale or missing cache
                query = text(
                    """
                    SELECT p.id, p.title
                    FROM properties p
                    LEFT JOIN property_investment_cache c ON p.id = c.property_id
                    WHERE p.deleted_at IS NULL
                      AND p.status = 'disponible'
                      AND (
                          c.id IS NULL
                          OR c.is_stale = true
                          OR c.cached_at < NOW() - INTERVAL ':max_age hours'
                      )
                    ORDER BY c.cached_at NULLS FIRST, p.created_at DESC
                """
                )

            result = await db.execute(
                query, {"max_age": max_age_hours} if not force_refresh else {}
            )
            properties = result.fetchall()
            stats["total_properties"] = len(properties)

            logger.info(f"Found {len(properties)} properties to process")

            # Process in batches
            for i in range(0, len(properties), batch_size):
                batch = properties[i : i + batch_size]
                batch_num = (i // batch_size) + 1
                total_batches = (len(properties) + batch_size - 1) // batch_size

                logger.info(
                    f"Processing batch {batch_num}/{total_batches} "
                    f"({len(batch)} properties)"
                )

                for prop in batch:
                    property_id = str(prop.id)
                    try:
                        await _cache_property_analytics(db, property_id)
                        stats["cached"] += 1
                        stats["processed"] += 1
                    except Exception as e:
                        stats["errors"] += 1
                        stats["processed"] += 1
                        error_msg = f"{property_id}: {str(e)}"
                        stats["error_details"].append(error_msg)
                        logger.warning(f"Failed to cache property {property_id}: {e}")

                # Commit after each batch
                await db.commit()

            elapsed = (datetime.now(timezone.utc) - start_time).total_seconds()
            stats["elapsed_seconds"] = round(elapsed, 2)
            stats["properties_per_second"] = (
                round(stats["processed"] / elapsed, 2) if elapsed > 0 else 0
            )

            logger.info(
                f"Investment cache materialization completed in {elapsed:.1f}s: "
                f"{stats['cached']} cached, {stats['skipped']} skipped, "
                f"{stats['errors']} errors"
            )

            return stats

        except Exception as e:
            await db.rollback()
            logger.error(f"Error in cache materialization: {e}")
            raise


async def _refresh_single_property_async(property_id: str) -> Dict[str, Any]:
    """Refresh cache for a single property."""
    async with get_db_session() as db:
        try:
            result = await _cache_property_analytics(db, property_id)
            await db.commit()
            return result
        except Exception as e:
            await db.rollback()
            logger.error(f"Error refreshing property {property_id}: {e}")
            raise


async def _mark_stale_async(property_id: str) -> Dict[str, Any]:
    """Mark a property's cache as stale."""
    async with get_db_session() as db:
        try:
            query = text(
                """
                UPDATE property_investment_cache
                SET is_stale = true, updated_at = NOW()
                WHERE property_id = :property_id
            """
            )
            result = await db.execute(query, {"property_id": property_id})
            await db.commit()

            return {
                "property_id": property_id,
                "marked_stale": result.rowcount > 0,
            }
        except Exception as e:
            await db.rollback()
            raise


async def _cache_property_analytics(
    db: AsyncSession,
    property_id: str,
) -> Dict[str, Any]:
    """
    Compute and cache investment analytics for a single property.

    Args:
        db: Database session
        property_id: UUID of the property

    Returns:
        Dict with the cached analytics data
    """
    start_time = time.time()

    try:
        # Compute analytics using the existing service
        analytics = await valuation_service.analyze_property(property_id, db)

        # Extract summary metrics for quick filtering
        estimated_value = None
        confidence_score = None
        appreciation_rate_5y = None
        roi_projected_5y = None

        if analytics.get("valuation"):
            estimated_value = analytics["valuation"].get("valor_estimado")
            confidence_score = analytics["valuation"].get("confianza", 0) / 100

        if analytics.get("appreciation"):
            # Calculate average appreciation over 5 years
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

        # Extract location info
        location_normalized = analytics.get("data_quality", {}).get("location_resolved")
        provincia = None
        municipio = None
        sector = None

        if location_normalized:
            parts = location_normalized.split(" / ")
            if len(parts) >= 1:
                provincia = parts[0]
            if len(parts) >= 2:
                municipio = parts[1]
            if len(parts) >= 3:
                sector = parts[2]

        # Calculate cache duration
        cache_duration_ms = int((time.time() - start_time) * 1000)

        # Prepare the cache record
        cache_data = {
            "property_id": property_id,
            "valuation": analytics.get("valuation"),
            "appreciation": analytics.get("appreciation"),
            "roi": analytics.get("roi"),
            "comparables": analytics.get("comparables"),
            "zone_metrics": analytics.get("zone_metrics"),
            "data_quality": analytics.get("data_quality"),
            "errors": analytics.get("errors", {}),
            "location_normalized": location_normalized,
            "provincia": provincia,
            "municipio": municipio,
            "sector": sector,
            "cached_at": datetime.now(timezone.utc),
            "cache_duration_ms": cache_duration_ms,
            "is_stale": False,
            "estimated_value": estimated_value,
            "confidence_score": confidence_score,
            "appreciation_rate_5y": appreciation_rate_5y,
            "roi_projected_5y": roi_projected_5y,
        }

        # Upsert the cache record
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
                :cached_at, :cache_duration_ms, :is_stale,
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
                cached_at = EXCLUDED.cached_at,
                cache_duration_ms = EXCLUDED.cache_duration_ms,
                is_stale = EXCLUDED.is_stale,
                estimated_value = EXCLUDED.estimated_value,
                confidence_score = EXCLUDED.confidence_score,
                appreciation_rate_5y = EXCLUDED.appreciation_rate_5y,
                roi_projected_5y = EXCLUDED.roi_projected_5y,
                updated_at = NOW()
            RETURNING id
        """
        )

        # Convert JSONB fields to proper format
        import json

        params = {
            **cache_data,
            "valuation": (
                json.dumps(cache_data["valuation"]) if cache_data["valuation"] else None
            ),
            "appreciation": (
                json.dumps(cache_data["appreciation"])
                if cache_data["appreciation"]
                else None
            ),
            "roi": json.dumps(cache_data["roi"]) if cache_data["roi"] else None,
            "comparables": (
                json.dumps(cache_data["comparables"])
                if cache_data["comparables"]
                else None
            ),
            "zone_metrics": (
                json.dumps(cache_data["zone_metrics"])
                if cache_data["zone_metrics"]
                else None
            ),
            "data_quality": (
                json.dumps(cache_data["data_quality"])
                if cache_data["data_quality"]
                else None
            ),
            "errors": (
                json.dumps(cache_data["errors"]) if cache_data["errors"] else "{}"
            ),
        }

        await db.execute(upsert_query, params)

        logger.debug(
            f"Cached analytics for property {property_id} in {cache_duration_ms}ms"
        )

        return {
            "property_id": property_id,
            "cached": True,
            "cache_duration_ms": cache_duration_ms,
            "location": location_normalized,
        }

    except Exception as e:
        logger.error(f"Failed to cache analytics for property {property_id}: {e}")
        raise


# Schedule: Run daily at 2 AM (before zone stats at 3 AM)
celery_app.conf.beat_schedule = celery_app.conf.beat_schedule or {}
celery_app.conf.beat_schedule["materialize-investment-cache-daily"] = {
    "task": "app.tasks.investment_cache.materialize_investment_cache",
    "schedule": 86400,  # 24 hours in seconds
    "options": {"queue": "analytics"},
    "kwargs": {"batch_size": 50, "force_refresh": False, "max_age_hours": 168},
}
