"""Celery task for zone analytics cache materialization using Pandas.

This module pre-computes zone-level statistics from the DWH data and stores them
in the zone_analytics_cache table. This dramatically improves API response times
by avoiding expensive real-time aggregations against 1.46M+ records.

The task runs daily at 3 AM and computes:
- Price per m2 metrics (avg, median, percentiles, min, max, std)
- Volume metrics (transaction count, average area, average value)
- Year-over-year appreciation rates

Usage:
    # Trigger manually from Python
    from app.tasks.zone_analytics_materialization import materialize_zone_analytics
    materialize_zone_analytics.delay()

    # Or run synchronously for testing
    from app.tasks.zone_analytics_materialization import materialize_zone_analytics
    result = materialize_zone_analytics()
"""

import logging
import time
from datetime import datetime, timezone
from typing import Any, Dict

import numpy as np
import pandas as pd
from sqlalchemy import create_engine, text

from ..config import settings

logger = logging.getLogger(__name__)

# Import Celery app from notifications (existing pattern in the codebase)
from .notifications import celery_app


def get_sync_database_url() -> str:
    """Convert async database URL to sync for Pandas/SQLAlchemy."""
    # Replace asyncpg with psycopg2
    url = settings.DATABASE_URL
    if url.startswith("postgresql+asyncpg://"):
        url = url.replace("postgresql+asyncpg://", "postgresql://")
    return url


@celery_app.task(bind=True, max_retries=3, soft_time_limit=1800, time_limit=3600)
def materialize_zone_analytics(self, force_refresh: bool = False) -> Dict[str, Any]:
    """
    Materialize zone analytics cache from DWH data using Pandas.

    This task:
    1. Reads all records from dwh.registro_propiedades_inmuebles
    2. Calculates precio_m2 = valor_total / area_total
    3. Groups by (provincia, municipio, tipo_inmueble, year)
    4. Computes aggregations (mean, median, percentiles, min, max, count, std)
    5. Calculates year-over-year appreciation rates
    6. Upserts results to zone_analytics_cache table

    Args:
        force_refresh: If True, truncate existing cache before inserting

    Returns:
        Dict with statistics about the materialization operation
    """
    start_time = time.time()
    stats = {
        "status": "started",
        "started_at": datetime.now(timezone.utc).isoformat(),
        "source_records": 0,
        "zones_computed": 0,
        "rows_inserted": 0,
        "errors": [],
    }

    try:
        logger.info("Starting zone analytics materialization with Pandas...")

        # Create sync engine for Pandas
        sync_engine = create_engine(
            get_sync_database_url(),
            pool_size=5,
            max_overflow=10,
            pool_pre_ping=True,
        )

        # Step 1: Read DWH data
        logger.info("Reading DWH data...")
        query = """
            SELECT
                provincia,
                municipio,
                tipo_inmueble,
                EXTRACT(YEAR FROM fecha_registro)::integer as year,
                valor_total,
                area_total
            FROM dwh.registro_propiedades_inmuebles
            WHERE valor_total > 0
              AND area_total > 0
              AND provincia IS NOT NULL
              AND municipio IS NOT NULL
              AND tipo_inmueble IS NOT NULL
              AND fecha_registro IS NOT NULL
        """

        df = pd.read_sql(query, sync_engine)
        stats["source_records"] = len(df)
        logger.info(f"Read {len(df):,} records from DWH")

        if df.empty:
            logger.warning("No records found in DWH, skipping materialization")
            stats["status"] = "skipped"
            stats["reason"] = "No records in DWH"
            return stats

        # Step 2: Calculate price per m2
        logger.info("Calculating price per m2...")
        df["precio_m2"] = df["valor_total"] / df["area_total"]

        # Filter outliers (remove extreme values that skew statistics)
        # Using percentile method per tipo_inmueble
        def get_outlier_mask(df, group_col, value_col, lower_pct=0.01, upper_pct=0.99):
            """Create a mask for non-outlier rows based on percentiles within each group."""
            mask = pd.Series(True, index=df.index)
            for name, group in df.groupby(group_col):
                q_low = group[value_col].quantile(lower_pct)
                q_high = group[value_col].quantile(upper_pct)
                group_mask = (df[value_col] >= q_low) & (df[value_col] <= q_high)
                mask = mask & (df[group_col] != name) | group_mask
            return mask

        outlier_mask = get_outlier_mask(df, "tipo_inmueble", "precio_m2")
        df_filtered = df[outlier_mask]
        logger.info(
            f"After outlier removal: {len(df_filtered):,} records (removed {len(df) - len(df_filtered):,})"
        )

        # Step 3: Group and aggregate
        logger.info("Computing aggregations by zone...")
        agg_df = df_filtered.groupby(
            ["provincia", "municipio", "tipo_inmueble", "year"], as_index=False
        ).agg(
            precio_m2_avg=("precio_m2", "mean"),
            precio_m2_median=("precio_m2", "median"),
            precio_m2_p25=("precio_m2", lambda x: x.quantile(0.25)),
            precio_m2_p75=("precio_m2", lambda x: x.quantile(0.75)),
            precio_m2_min=("precio_m2", "min"),
            precio_m2_max=("precio_m2", "max"),
            precio_m2_std=("precio_m2", "std"),
            num_transacciones=("precio_m2", "count"),
            area_total_avg=("area_total", "mean"),
            valor_total_avg=("valor_total", "mean"),
        )

        stats["zones_computed"] = len(agg_df)
        logger.info(f"Computed {len(agg_df):,} zone-year combinations")

        # Step 4: Calculate year-over-year appreciation
        logger.info("Calculating YoY appreciation rates...")
        agg_df = agg_df.sort_values(["provincia", "municipio", "tipo_inmueble", "year"])

        # Calculate YoY appreciation within each zone
        agg_df["apreciacion_yoy"] = (
            agg_df.groupby(["provincia", "municipio", "tipo_inmueble"])[
                "precio_m2_avg"
            ].pct_change()
            * 100
        )

        # Calculate cumulative appreciation from first year using transform
        first_prices = agg_df.groupby(["provincia", "municipio", "tipo_inmueble"])[
            "precio_m2_avg"
        ].transform("first")
        agg_df["apreciacion_acumulada"] = (
            (agg_df["precio_m2_avg"] - first_prices) / first_prices * 100
        )

        # Replace NaN/inf with None for database
        agg_df = agg_df.replace([np.inf, -np.inf], np.nan)

        # Add metadata columns
        agg_df["cached_at"] = datetime.now(timezone.utc)
        agg_df["source_record_count"] = agg_df["num_transacciones"]

        # Round float columns for cleaner storage
        float_cols = [
            "precio_m2_avg",
            "precio_m2_median",
            "precio_m2_p25",
            "precio_m2_p75",
            "precio_m2_min",
            "precio_m2_max",
            "precio_m2_std",
            "area_total_avg",
            "valor_total_avg",
            "apreciacion_yoy",
            "apreciacion_acumulada",
        ]
        for col in float_cols:
            if col in agg_df.columns:
                agg_df[col] = agg_df[col].round(2)

        # Step 5: Write to database
        logger.info("Writing to zone_analytics_cache table...")

        with sync_engine.connect() as conn:
            if force_refresh:
                logger.info("Force refresh: truncating existing cache")
                conn.execute(text("TRUNCATE TABLE zone_analytics_cache"))
                conn.commit()

            # Use temporary table + upsert for atomicity
            temp_table = "zone_analytics_cache_temp"

            # Create temp table
            agg_df.to_sql(
                temp_table,
                conn,
                if_exists="replace",
                index=False,
                method="multi",
                chunksize=1000,
            )

            # Upsert from temp to main table
            upsert_sql = """
                INSERT INTO zone_analytics_cache (
                    provincia, municipio, tipo_inmueble, year,
                    precio_m2_avg, precio_m2_median, precio_m2_p25, precio_m2_p75,
                    precio_m2_min, precio_m2_max, precio_m2_std,
                    num_transacciones, area_total_avg, valor_total_avg,
                    apreciacion_yoy, apreciacion_acumulada,
                    cached_at, source_record_count
                )
                SELECT
                    provincia, municipio, tipo_inmueble, year,
                    precio_m2_avg, precio_m2_median, precio_m2_p25, precio_m2_p75,
                    precio_m2_min, precio_m2_max, precio_m2_std,
                    num_transacciones, area_total_avg, valor_total_avg,
                    apreciacion_yoy, apreciacion_acumulada,
                    cached_at, source_record_count
                FROM {temp_table}
                ON CONFLICT (provincia, municipio, tipo_inmueble, year)
                DO UPDATE SET
                    precio_m2_avg = EXCLUDED.precio_m2_avg,
                    precio_m2_median = EXCLUDED.precio_m2_median,
                    precio_m2_p25 = EXCLUDED.precio_m2_p25,
                    precio_m2_p75 = EXCLUDED.precio_m2_p75,
                    precio_m2_min = EXCLUDED.precio_m2_min,
                    precio_m2_max = EXCLUDED.precio_m2_max,
                    precio_m2_std = EXCLUDED.precio_m2_std,
                    num_transacciones = EXCLUDED.num_transacciones,
                    area_total_avg = EXCLUDED.area_total_avg,
                    valor_total_avg = EXCLUDED.valor_total_avg,
                    apreciacion_yoy = EXCLUDED.apreciacion_yoy,
                    apreciacion_acumulada = EXCLUDED.apreciacion_acumulada,
                    cached_at = EXCLUDED.cached_at,
                    source_record_count = EXCLUDED.source_record_count,
                    updated_at = CURRENT_TIMESTAMP
            """.format(
                temp_table=temp_table
            )

            result = conn.execute(text(upsert_sql))
            stats["rows_inserted"] = result.rowcount
            conn.commit()

            # Drop temp table
            conn.execute(text(f"DROP TABLE IF EXISTS {temp_table}"))
            conn.commit()

        elapsed = time.time() - start_time
        stats["status"] = "completed"
        stats["completed_at"] = datetime.now(timezone.utc).isoformat()
        stats["elapsed_seconds"] = round(elapsed, 2)
        stats["zones_per_second"] = (
            round(stats["zones_computed"] / elapsed, 2) if elapsed > 0 else 0
        )

        logger.info(
            f"Zone analytics materialization completed in {elapsed:.1f}s: "
            f"{stats['source_records']:,} source records → {stats['zones_computed']:,} zones"
        )

        return stats

    except Exception as e:
        elapsed = time.time() - start_time
        stats["status"] = "failed"
        stats["error"] = str(e)
        stats["elapsed_seconds"] = round(elapsed, 2)
        logger.error(f"Zone analytics materialization failed: {e}", exc_info=True)

        # Retry with exponential backoff
        raise self.retry(countdown=300 * (self.request.retries + 1), exc=e)


@celery_app.task(bind=True, max_retries=3)
def invalidate_zone_cache(
    self, provincia: str = None, municipio: str = None
) -> Dict[str, Any]:
    """
    Invalidate zone cache entries (delete them to force recalculation).

    Args:
        provincia: Optional provincia filter
        municipio: Optional municipio filter (requires provincia)

    Returns:
        Dict with number of rows deleted
    """
    try:
        sync_engine = create_engine(get_sync_database_url())

        with sync_engine.connect() as conn:
            if provincia and municipio:
                query = text(
                    """
                    DELETE FROM zone_analytics_cache
                    WHERE provincia = :provincia AND municipio = :municipio
                """
                )
                result = conn.execute(
                    query, {"provincia": provincia, "municipio": municipio}
                )
            elif provincia:
                query = text(
                    """
                    DELETE FROM zone_analytics_cache
                    WHERE provincia = :provincia
                """
                )
                result = conn.execute(query, {"provincia": provincia})
            else:
                query = text("TRUNCATE TABLE zone_analytics_cache")
                result = conn.execute(query)

            conn.commit()

            return {
                "status": "completed",
                "rows_deleted": (
                    result.rowcount if hasattr(result, "rowcount") else "all"
                ),
                "filters": {"provincia": provincia, "municipio": municipio},
            }

    except Exception as e:
        logger.error(f"Failed to invalidate zone cache: {e}")
        raise self.retry(countdown=60, exc=e)


# Helper function to get zone stats (for use in services)
def get_zone_stats_from_cache(
    provincia: str,
    municipio: str,
    tipo_inmueble: str,
    year: int = None,
) -> pd.DataFrame:
    """
    Get zone statistics from cache.

    Args:
        provincia: Province name
        municipio: Municipality name
        tipo_inmueble: Property type (Vivienda, Solar, Local Comercial)
        year: Optional year filter (if None, returns all years)

    Returns:
        DataFrame with zone statistics
    """
    sync_engine = create_engine(get_sync_database_url())

    query = """
        SELECT *
        FROM zone_analytics_cache
        WHERE provincia = %(provincia)s
          AND municipio = %(municipio)s
          AND tipo_inmueble = %(tipo_inmueble)s
    """
    params = {
        "provincia": provincia,
        "municipio": municipio,
        "tipo_inmueble": tipo_inmueble,
    }

    if year:
        query += " AND year = %(year)s"
        params["year"] = year

    query += " ORDER BY year DESC"

    return pd.read_sql(query, sync_engine, params=params)
