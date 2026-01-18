"""Celery tasks for zone statistics refresh."""

import logging
from datetime import datetime

from sqlalchemy import text

from ..database import get_db_session

logger = logging.getLogger(__name__)

# Use the same Celery app from notifications
from .notifications import celery_app


@celery_app.task(bind=True, max_retries=3)
def refresh_zone_stats(self):
    """
    Refresh pre-aggregated zone statistics from DWH data.
    Uses a stepped approach for reliability.
    """
    try:
        import asyncio

        return asyncio.run(_refresh_zone_stats_async())
    except Exception as e:
        logger.error(f"Failed to refresh zone stats: {e}")
        raise self.retry(countdown=300, exc=e)


async def _refresh_zone_stats_async():
    """Async implementation with stepped aggregations."""

    async with get_db_session() as db:
        try:
            start_time = datetime.utcnow()
            logger.info("Starting zone stats refresh (stepped mode)...")

            # Step 1: Truncate
            logger.info("Step 1: Truncating existing data...")
            await db.execute(
                text("TRUNCATE TABLE dwh.zone_stats_summary RESTART IDENTITY")
            )
            await db.commit()

            # Step 2: Province-level stats (simplest, fastest)
            logger.info("Step 2: Computing province-level stats...")
            province_query = text(
                """
                INSERT INTO dwh.zone_stats_summary (
                    provincia, municipio, sector,
                    total_propiedades, precio_promedio, precio_por_m2_promedio,
                    precio_minimo, precio_maximo, area_promedio,
                    distribucion_tipo, historico_precios,
                    created_at, updated_at
                )
                SELECT
                    provincia,
                    NULL,
                    NULL,
                    COUNT(*),
                    ROUND(AVG(valor_total) FILTER (WHERE valor_total > 0)::numeric, 2),
                    ROUND(AVG(valor_total / NULLIF(area_total, 0)) FILTER (WHERE valor_total > 0 AND area_total > 0)::numeric, 2),
                    ROUND(MIN(valor_total) FILTER (WHERE valor_total > 0)::numeric, 2),
                    ROUND(MAX(valor_total)::numeric, 2),
                    ROUND(AVG(area_total) FILTER (WHERE area_total > 0)::numeric, 2),
                    '{}'::jsonb,
                    '[]'::jsonb,
                    NOW(),
                    NOW()
                FROM dwh.registro_propiedades_inmuebles
                WHERE provincia IS NOT NULL
                GROUP BY provincia
                HAVING COUNT(*) >= 10
            """
            )
            result = await db.execute(province_query)
            province_count = result.rowcount
            await db.commit()
            logger.info(f"  Province stats: {province_count} inserted")

            # Step 3: Municipality-level stats
            logger.info("Step 3: Computing municipality-level stats...")
            municipality_query = text(
                """
                INSERT INTO dwh.zone_stats_summary (
                    provincia, municipio, sector,
                    total_propiedades, precio_promedio, precio_por_m2_promedio,
                    precio_minimo, precio_maximo, area_promedio,
                    distribucion_tipo, historico_precios,
                    created_at, updated_at
                )
                SELECT
                    provincia,
                    municipio,
                    NULL,
                    COUNT(*),
                    ROUND(AVG(valor_total) FILTER (WHERE valor_total > 0)::numeric, 2),
                    ROUND(AVG(valor_total / NULLIF(area_total, 0)) FILTER (WHERE valor_total > 0 AND area_total > 0)::numeric, 2),
                    ROUND(MIN(valor_total) FILTER (WHERE valor_total > 0)::numeric, 2),
                    ROUND(MAX(valor_total)::numeric, 2),
                    ROUND(AVG(area_total) FILTER (WHERE area_total > 0)::numeric, 2),
                    '{}'::jsonb,
                    '[]'::jsonb,
                    NOW(),
                    NOW()
                FROM dwh.registro_propiedades_inmuebles
                WHERE provincia IS NOT NULL AND municipio IS NOT NULL
                GROUP BY provincia, municipio
                HAVING COUNT(*) >= 10
            """
            )
            result = await db.execute(municipality_query)
            municipality_count = result.rowcount
            await db.commit()
            logger.info(f"  Municipality stats: {municipality_count} inserted")

            # Step 4: Sector-level stats
            logger.info("Step 4: Computing sector-level stats...")
            sector_query = text(
                """
                INSERT INTO dwh.zone_stats_summary (
                    provincia, municipio, sector,
                    total_propiedades, precio_promedio, precio_por_m2_promedio,
                    precio_minimo, precio_maximo, area_promedio,
                    distribucion_tipo, historico_precios,
                    created_at, updated_at
                )
                SELECT
                    provincia,
                    municipio,
                    sector,
                    COUNT(*),
                    ROUND(AVG(valor_total) FILTER (WHERE valor_total > 0)::numeric, 2),
                    ROUND(AVG(valor_total / NULLIF(area_total, 0)) FILTER (WHERE valor_total > 0 AND area_total > 0)::numeric, 2),
                    ROUND(MIN(valor_total) FILTER (WHERE valor_total > 0)::numeric, 2),
                    ROUND(MAX(valor_total)::numeric, 2),
                    ROUND(AVG(area_total) FILTER (WHERE area_total > 0)::numeric, 2),
                    '{}'::jsonb,
                    '[]'::jsonb,
                    NOW(),
                    NOW()
                FROM dwh.registro_propiedades_inmuebles
                WHERE provincia IS NOT NULL AND municipio IS NOT NULL AND sector IS NOT NULL
                GROUP BY provincia, municipio, sector
                HAVING COUNT(*) >= 5
            """
            )
            result = await db.execute(sector_query)
            sector_count = result.rowcount
            await db.commit()
            logger.info(f"  Sector stats: {sector_count} inserted")

            # Step 5: Update type distribution for all zones
            logger.info("Step 5: Computing type distribution...")
            distribution_query = text(
                """
                UPDATE dwh.zone_stats_summary zs
                SET distribucion_tipo = sub.dist
                FROM (
                    SELECT
                        z.id,
                        jsonb_object_agg(r.tipo_inmueble, r.cnt) as dist
                    FROM dwh.zone_stats_summary z
                    JOIN (
                        SELECT
                            provincia, municipio, sector, tipo_inmueble, COUNT(*) as cnt
                        FROM dwh.registro_propiedades_inmuebles
                        WHERE tipo_inmueble IS NOT NULL
                        GROUP BY provincia, municipio, sector, tipo_inmueble
                    ) r ON
                        r.provincia = z.provincia
                        AND (z.municipio IS NULL AND r.municipio IS NULL OR z.municipio = r.municipio)
                        AND (z.sector IS NULL AND r.sector IS NULL OR z.sector = r.sector)
                    GROUP BY z.id
                ) sub
                WHERE zs.id = sub.id
            """
            )
            result = await db.execute(distribution_query)
            await db.commit()
            logger.info(f"  Type distribution updated for {result.rowcount} zones")

            # Step 6: Update historical prices and appreciation
            logger.info("Step 6: Computing historical prices...")
            historical_query = text(
                """
                UPDATE dwh.zone_stats_summary zs
                SET
                    historico_precios = sub.historico,
                    apreciacion_anual = sub.apreciacion,
                    precio_m2_año_actual = sub.precio_actual,
                    precio_m2_año_anterior = sub.precio_anterior
                FROM (
                    WITH yearly AS (
                        SELECT
                            z.id,
                            EXTRACT(YEAR FROM r.fecha_registro)::int as year,
                            ROUND(AVG(r.valor_total / NULLIF(r.area_total, 0))::numeric, 2) as precio_m2,
                            COUNT(*) as trans
                        FROM dwh.zone_stats_summary z
                        JOIN dwh.registro_propiedades_inmuebles r ON
                            r.provincia = z.provincia
                            AND (z.municipio IS NULL OR r.municipio = z.municipio)
                            AND (z.sector IS NULL OR r.sector = z.sector)
                        WHERE r.valor_total > 0
                            AND r.area_total > 0
                            AND r.fecha_registro >= CURRENT_DATE - INTERVAL '5 years'
                        GROUP BY z.id, EXTRACT(YEAR FROM r.fecha_registro)
                        HAVING COUNT(*) >= 5
                    ),
                    aggregated AS (
                        SELECT
                            id,
                            jsonb_agg(
                                jsonb_build_object('year', year, 'precio_por_m2', precio_m2, 'transacciones', trans)
                                ORDER BY year
                            ) as historico
                        FROM yearly
                        GROUP BY id
                    ),
                    appreciation AS (
                        SELECT
                            y1.id,
                            y1.precio_m2 as precio_actual,
                            y2.precio_m2 as precio_anterior,
                            CASE WHEN y2.precio_m2 > 0
                                THEN ROUND(((y1.precio_m2 - y2.precio_m2) / y2.precio_m2 * 100)::numeric, 2)
                                ELSE NULL
                            END as apreciacion
                        FROM yearly y1
                        LEFT JOIN yearly y2 ON y1.id = y2.id AND y2.year = y1.year - 1
                        WHERE y1.year = EXTRACT(YEAR FROM CURRENT_DATE)::int
                    )
                    SELECT
                        a.id,
                        a.historico,
                        ap.apreciacion,
                        ap.precio_actual,
                        ap.precio_anterior
                    FROM aggregated a
                    LEFT JOIN appreciation ap ON a.id = ap.id
                ) sub
                WHERE zs.id = sub.id
            """
            )
            result = await db.execute(historical_query)
            await db.commit()
            logger.info(f"  Historical data updated for {result.rowcount} zones")

            # Final stats
            total = province_count + municipality_count + sector_count
            elapsed = (datetime.utcnow() - start_time).total_seconds()

            logger.info(
                f"Zone stats refresh completed in {elapsed:.1f}s: "
                f"{province_count} provinces, {municipality_count} municipalities, {sector_count} sectors"
            )

            return {
                "success": True,
                "provinces_updated": province_count,
                "municipalities_updated": municipality_count,
                "sectors_updated": sector_count,
                "total_zones": total,
                "elapsed_seconds": round(elapsed, 2),
            }

        except Exception as e:
            await db.rollback()
            logger.error(f"Error refreshing zone stats: {e}")
            raise


# Schedule: Run daily at 3 AM
celery_app.conf.beat_schedule = celery_app.conf.beat_schedule or {}
celery_app.conf.beat_schedule["refresh-zone-stats-daily"] = {
    "task": "app.tasks.zone_stats.refresh_zone_stats",
    "schedule": 86400,
    "options": {"queue": "analytics"},
}
