"""Valuation service for property investment analytics using DWH data."""

import logging
from datetime import datetime
from decimal import Decimal
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db_session
from ..utils.exceptions import NiceHouseError

logger = logging.getLogger(__name__)


class ValuationError(NiceHouseError):
    """Valuation service errors."""

    pass


class ValuationService:
    """
    Service for property valuation and investment analytics.

    Uses historical data from dwh.registro_propiedades_inmuebles to estimate
    property values, calculate appreciation rates, and provide investment metrics.

    Performance optimization: Uses zone_analytics_cache for fast lookups (~50ms)
    instead of querying 1.46M+ DWH records in real-time.
    """

    # Percentile thresholds for outlier filtering
    OUTLIER_LOWER_PERCENTILE = 5
    OUTLIER_UPPER_PERCENTILE = 95

    # Minimum comparables for confidence levels
    MIN_COMPARABLES_HIGH_CONFIDENCE = 30
    MIN_COMPARABLES_MEDIUM_CONFIDENCE = 10
    MIN_COMPARABLES_LOW_CONFIDENCE = 3

    async def get_zone_analytics_fast(
        self,
        provincia: str,
        municipio: str,
        sector: Optional[str] = None,
        tipo_inmueble: str = "Vivienda",
        db: Optional[AsyncSession] = None,
    ) -> Dict[str, Any]:
        """
        Get zone analytics using optimized stored procedure.

        This method uses the compute_zone_analytics stored procedure which:
        - Uses optimized DWH indexes for fast queries
        - Returns comprehensive zone stats in a single call
        - Includes historical data for appreciation calculations

        Args:
            provincia: Province name (uppercase in DWH)
            municipio: Municipality name (uppercase in DWH)
            sector: Optional sector name (uppercase in DWH)
            tipo_inmueble: Property type (Vivienda, Solar, Local Comercial)
            db: Optional database session

        Returns:
            Dict with zone analytics including avg_price_m2, historical data, etc.
        """
        if db is None:
            async with get_db_session() as session:
                return await self._get_zone_analytics_fast_impl(
                    provincia, municipio, sector, tipo_inmueble, session
                )
        return await self._get_zone_analytics_fast_impl(
            provincia, municipio, sector, tipo_inmueble, db
        )

    async def _get_zone_analytics_fast_impl(
        self,
        provincia: str,
        municipio: str,
        sector: Optional[str],
        tipo_inmueble: str,
        db: AsyncSession,
    ) -> Dict[str, Any]:
        """Implementation of fast zone analytics using stored procedure."""
        # Call the stored procedure
        query = text(
            """
            SELECT compute_zone_analytics(
                :provincia,
                :municipio,
                :sector,
                :tipo_inmueble
            ) as result
        """
        )

        result = await db.execute(
            query,
            {
                "provincia": provincia.upper(),
                "municipio": municipio.upper(),
                "sector": sector.upper() if sector else None,
                "tipo_inmueble": tipo_inmueble,
            },
        )

        row = result.fetchone()
        if row and row.result:
            return row.result

        # Return empty result if no data
        return {
            "provincia": provincia,
            "municipio": municipio,
            "sector": sector,
            "tipo_inmueble": tipo_inmueble,
            "total_properties": 0,
            "avg_price_m2": None,
            "median_price_m2": None,
            "historical": [],
        }

    async def analyze_property_fast(
        self,
        property_id: str,
        zone_data: Optional[Dict[str, Any]] = None,
        db: Optional[AsyncSession] = None,
    ) -> Dict[str, Any]:
        """
        Fast property analysis using pre-fetched zone data.

        This method is optimized for batch processing by accepting pre-fetched
        zone analytics data, eliminating N+1 queries when processing multiple
        properties in the same zone.

        Args:
            property_id: UUID of the property to analyze
            zone_data: Optional pre-fetched zone analytics from get_zone_analytics_fast
            db: Optional database session

        Returns:
            Dict with valuation, appreciation, roi, comparables, zone_metrics
        """
        if db is None:
            async with get_db_session() as session:
                return await self._analyze_property_fast_impl(
                    property_id, zone_data, session
                )
        return await self._analyze_property_fast_impl(property_id, zone_data, db)

    async def _analyze_property_fast_impl(
        self,
        property_id: str,
        zone_data: Optional[Dict[str, Any]],
        db: AsyncSession,
    ) -> Dict[str, Any]:
        """Implementation of fast property analysis."""
        errors: Dict[str, str] = {}

        # 1. Fetch the property
        query = text(
            """
            SELECT
                id,
                price as price_sale,
                monthly_rent as price_rent_monthly,
                total_area as area_total,
                built_area as area_built,
                property_type, listing_type,
                province as address_province,
                city as address_city,
                neighborhood as address_sector
            FROM properties
            WHERE id = :property_id
        """
        )

        result = await db.execute(query, {"property_id": property_id})
        prop = result.fetchone()

        if not prop:
            raise ValuationError(
                message=f"Property not found: {property_id}",
                error_code="PROPERTY_NOT_FOUND",
            )

        # 2. Extract property data
        price = float(prop.price_sale) if prop.price_sale else None
        area_m2 = (
            float(prop.area_total)
            if prop.area_total
            else (float(prop.area_built) if prop.area_built else None)
        )
        property_type = prop.property_type or "casa"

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
        tipo_inmueble = type_mapping.get(property_type.lower(), "Vivienda")

        # 3. Normalize location
        provincia, municipio, sector = self.normalize_location(
            province=prop.address_province or "",
            city=prop.address_city,
            sector=prop.address_sector,
        )

        location_str = f"{provincia} / {municipio}" + (f" / {sector}" if sector else "")

        # 4. Get zone data if not provided
        if zone_data is None:
            try:
                zone_data = await self.get_zone_analytics_fast(
                    provincia=provincia,
                    municipio=municipio,
                    sector=sector,
                    tipo_inmueble=tipo_inmueble,
                    db=db,
                )
            except Exception as e:
                errors["zone_data"] = str(e)
                zone_data = {}

        # 5. Compute analytics from zone data
        valuation_result = None
        appreciation_result = None
        roi_result = None
        zone_metrics_result = None

        total_properties = zone_data.get("total_properties", 0)
        avg_price_m2 = zone_data.get("avg_price_m2")
        historical = zone_data.get("historical", [])

        if area_m2 and area_m2 > 0 and avg_price_m2:
            # Valuation
            valor_estimado = float(avg_price_m2) * area_m2
            confidence = self._calculate_confidence(
                total_properties, "sector" if sector else "municipio"
            )

            valuation_result = {
                "valor_estimado": round(valor_estimado, 2),
                "precio_por_m2": round(float(avg_price_m2), 2),
                "moneda": "DOP",
                "confianza": confidence,
                "comparables_usados": total_properties,
                "nivel_geografico": "sector" if sector else "municipio",
                "fecha_calculo": datetime.utcnow().isoformat(),
            }

            # Appreciation from historical data
            if historical and len(historical) >= 2:
                appreciation_rates = []
                historico = []

                for i, entry in enumerate(historical):
                    year = entry.get("year")
                    price_m2 = entry.get("avg_price_m2") or entry.get("median_price_m2")
                    count = entry.get("count", 0)

                    hist_entry = {
                        "year": year,
                        "precio_por_m2": round(float(price_m2), 2) if price_m2 else 0,
                        "transacciones": count,
                        "variacion": None,
                    }

                    if i > 0 and price_m2:
                        prev_price = historical[i - 1].get(
                            "avg_price_m2"
                        ) or historical[i - 1].get("median_price_m2")
                        if prev_price and prev_price > 0:
                            variation = (
                                (float(price_m2) - float(prev_price))
                                / float(prev_price)
                            ) * 100
                            hist_entry["variacion"] = round(variation, 2)
                            appreciation_rates.append(variation)

                    historico.append(hist_entry)

                avg_appreciation = (
                    sum(appreciation_rates) / len(appreciation_rates)
                    if appreciation_rates
                    else self.DEFAULT_APPRECIATION_RATE
                )

                # Determine trend
                if len(appreciation_rates) >= 2:
                    recent_avg = sum(appreciation_rates[-2:]) / 2
                    if recent_avg > avg_appreciation + 1:
                        tendencia = "acelerando"
                    elif recent_avg < avg_appreciation - 1:
                        tendencia = "desacelerando"
                    elif avg_appreciation > 2:
                        tendencia = "creciente"
                    elif avg_appreciation < -2:
                        tendencia = "decreciente"
                    else:
                        tendencia = "estable"
                else:
                    tendencia = "datos_insuficientes"

                appreciation_result = {
                    "provincia": provincia,
                    "municipio": municipio,
                    "sector": sector,
                    "apreciacion_anual_promedio": round(avg_appreciation, 2),
                    "tendencia": tendencia,
                    "anos_analizados": len(historico),
                    "historico": historico,
                    "_from_stored_procedure": True,
                }
            else:
                # Use default appreciation when no historical data
                appreciation_result = {
                    "provincia": provincia,
                    "municipio": municipio,
                    "sector": sector,
                    "apreciacion_anual_promedio": self.DEFAULT_APPRECIATION_RATE,
                    "tendencia": "estimado",
                    "historico": [],
                    "anos_analizados": 0,
                    "used_default_rate": True,
                    "disclaimer": (
                        f"Tasa de apreciacion estimada del {self.DEFAULT_APPRECIATION_RATE}% anual "
                        "debido a datos historicos insuficientes en esta zona."
                    ),
                }

            # ROI calculation
            if price and price > 0:
                apreciacion = appreciation_result.get(
                    "apreciacion_anual_promedio", self.DEFAULT_APPRECIATION_RATE
                )
                horizonte = 5
                valor_futuro = price * ((1 + apreciacion / 100) ** horizonte)
                ganancia = valor_futuro - price
                roi_total = (ganancia / price) * 100

                roi_result = {
                    "inversion_inicial": round(price, 2),
                    "valor_proyectado": round(valor_futuro, 2),
                    "ganancia_capital": round(ganancia, 2),
                    "roi_total": round(roi_total, 2),
                    "roi_anualizado": round(apreciacion, 2),
                    "horizonte_anos": horizonte,
                    "tasa_apreciacion_usada": apreciacion,
                }
        else:
            errors["valuation"] = "Missing area_m2 for property"
            errors["appreciation"] = "Missing area_m2 for property"
            errors["roi"] = "Missing price or area_m2 for property"

        # Zone metrics from stored procedure data
        zone_metrics_result = {
            "zona": location_str,
            "total_propiedades": total_properties,
            "precio_por_m2_promedio": (
                round(float(avg_price_m2), 2) if avg_price_m2 else None
            ),
            "precio_por_m2_mediana": (
                round(float(zone_data.get("median_price_m2")), 2)
                if zone_data.get("median_price_m2")
                else None
            ),
            "precio_por_m2_min": (
                round(float(zone_data.get("min_price_m2")), 2)
                if zone_data.get("min_price_m2")
                else None
            ),
            "precio_por_m2_max": (
                round(float(zone_data.get("max_price_m2")), 2)
                if zone_data.get("max_price_m2")
                else None
            ),
            "precio_promedio": (
                round(float(zone_data.get("avg_valor")), 2)
                if zone_data.get("avg_valor")
                else None
            ),
            "area_promedio": (
                round(float(zone_data.get("avg_area")), 2)
                if zone_data.get("avg_area")
                else None
            ),
            "_from_stored_procedure": True,
        }

        # 6. Calculate confidence score
        successful_metrics = 5 - len(errors)
        confidence = successful_metrics / 5.0

        return {
            "property_id": property_id,
            "valuation": valuation_result,
            "appreciation": appreciation_result,
            "roi": roi_result,
            "comparables": None,  # Skip comparables for fast path
            "zone_metrics": zone_metrics_result,
            "data_quality": {
                "location_matched": total_properties > 0,
                "location_resolved": location_str,
                "historical_records": total_properties,
                "confidence_score": round(confidence, 2),
                "geographic_level": (
                    valuation_result.get("nivel_geografico")
                    if valuation_result
                    else None
                ),
                "confidence_category": (
                    valuation_result.get("confidence_category")
                    if valuation_result
                    else None
                ),
                "data_points_used": (
                    valuation_result.get("comparables_usados", 0)
                    if valuation_result
                    else 0
                ),
            },
            "errors": errors,
        }

    async def _get_zone_cache_data(
        self,
        db: AsyncSession,
        provincia: str,
        municipio: Optional[str],
        tipo_inmueble: str,
        year: Optional[int] = None,
    ) -> Optional[Dict[str, Any]]:
        """
        Get pre-computed zone statistics from cache.

        This is the fast path (~5ms) that avoids querying 1.46M+ DWH records.

        Args:
            db: Database session
            provincia: Province name (required)
            municipio: Municipality name (optional, but recommended)
            tipo_inmueble: Property type (Vivienda, Solar, Local Comercial)
            year: Specific year (if None, returns latest year)

        Returns:
            Dict with zone statistics or None if not found
        """
        try:
            # Build query based on parameters
            if year:
                query = text(
                    """
                    SELECT
                        provincia, municipio, tipo_inmueble, year,
                        precio_m2_avg, precio_m2_median, precio_m2_p25, precio_m2_p75,
                        precio_m2_min, precio_m2_max, precio_m2_std,
                        num_transacciones, area_total_avg, valor_total_avg,
                        apreciacion_yoy, apreciacion_acumulada,
                        cached_at, source_record_count
                    FROM zone_analytics_cache
                    WHERE UPPER(provincia) = UPPER(:provincia)
                      AND UPPER(municipio) = UPPER(:municipio)
                      AND tipo_inmueble = :tipo_inmueble
                      AND year = :year
                """
                )
                params = {
                    "provincia": provincia,
                    "municipio": municipio or "",
                    "tipo_inmueble": tipo_inmueble,
                    "year": year,
                }
            else:
                # Get latest year
                query = text(
                    """
                    SELECT
                        provincia, municipio, tipo_inmueble, year,
                        precio_m2_avg, precio_m2_median, precio_m2_p25, precio_m2_p75,
                        precio_m2_min, precio_m2_max, precio_m2_std,
                        num_transacciones, area_total_avg, valor_total_avg,
                        apreciacion_yoy, apreciacion_acumulada,
                        cached_at, source_record_count
                    FROM zone_analytics_cache
                    WHERE UPPER(provincia) = UPPER(:provincia)
                      AND UPPER(municipio) = UPPER(:municipio)
                      AND tipo_inmueble = :tipo_inmueble
                    ORDER BY year DESC
                    LIMIT 1
                """
                )
                params = {
                    "provincia": provincia,
                    "municipio": municipio or "",
                    "tipo_inmueble": tipo_inmueble,
                }

            result = await db.execute(query, params)
            row = result.fetchone()

            if row:
                return {
                    "provincia": row.provincia,
                    "municipio": row.municipio,
                    "tipo_inmueble": row.tipo_inmueble,
                    "year": row.year,
                    "precio_m2_avg": row.precio_m2_avg,
                    "precio_m2_median": row.precio_m2_median,
                    "precio_m2_p25": row.precio_m2_p25,
                    "precio_m2_p75": row.precio_m2_p75,
                    "precio_m2_min": row.precio_m2_min,
                    "precio_m2_max": row.precio_m2_max,
                    "precio_m2_std": row.precio_m2_std,
                    "num_transacciones": row.num_transacciones,
                    "area_total_avg": row.area_total_avg,
                    "valor_total_avg": row.valor_total_avg,
                    "apreciacion_yoy": row.apreciacion_yoy,
                    "apreciacion_acumulada": row.apreciacion_acumulada,
                    "cached_at": row.cached_at,
                    "source_record_count": row.source_record_count,
                    "_from_cache": True,
                }
            return None

        except Exception as e:
            logger.warning(f"Failed to get zone cache data: {e}")
            return None

    async def _get_zone_cache_history(
        self,
        db: AsyncSession,
        provincia: str,
        municipio: Optional[str],
        tipo_inmueble: str,
        years: int = 5,
    ) -> List[Dict[str, Any]]:
        """
        Get historical zone statistics from cache for multiple years.

        Args:
            db: Database session
            provincia: Province name
            municipio: Municipality name
            tipo_inmueble: Property type
            years: Number of years of history to retrieve

        Returns:
            List of yearly statistics ordered by year ascending
        """
        try:
            query = text(
                """
                SELECT
                    year, precio_m2_avg, precio_m2_median,
                    num_transacciones, apreciacion_yoy, apreciacion_acumulada
                FROM zone_analytics_cache
                WHERE UPPER(provincia) = UPPER(:provincia)
                  AND UPPER(municipio) = UPPER(:municipio)
                  AND tipo_inmueble = :tipo_inmueble
                  AND year >= EXTRACT(YEAR FROM CURRENT_DATE) - :years
                ORDER BY year ASC
            """
            )
            params = {
                "provincia": provincia,
                "municipio": municipio or "",
                "tipo_inmueble": tipo_inmueble,
                "years": years,
            }

            result = await db.execute(query, params)
            rows = result.fetchall()

            return [
                {
                    "year": row.year,
                    "precio_m2_avg": row.precio_m2_avg,
                    "precio_m2_median": row.precio_m2_median,
                    "num_transacciones": row.num_transacciones,
                    "apreciacion_yoy": row.apreciacion_yoy,
                    "apreciacion_acumulada": row.apreciacion_acumulada,
                }
                for row in rows
            ]

        except Exception as e:
            logger.warning(f"Failed to get zone cache history: {e}")
            return []

    async def estimate_property_value(
        self,
        provincia: str,
        municipio: str,
        sector: Optional[str],
        tipo_inmueble: str,
        area_m2: float,
        zona: Optional[str] = None,
        db: Optional[AsyncSession] = None,
    ) -> Dict[str, Any]:
        """
        Estimate current value of a property based on comparables.

        Uses price per m² from the zone (sector > municipio > provincia fallback).
        """
        if db is None:
            async with get_db_session() as db:
                return await self._estimate_property_value_impl(
                    provincia, municipio, sector, tipo_inmueble, area_m2, zona, db
                )
        return await self._estimate_property_value_impl(
            provincia, municipio, sector, tipo_inmueble, area_m2, zona, db
        )

    async def _estimate_property_value_impl(
        self,
        provincia: str,
        municipio: str,
        sector: Optional[str],
        tipo_inmueble: str,
        area_m2: float,
        zona: Optional[str],
        db: AsyncSession,
    ) -> Dict[str, Any]:
        """Implementation of property value estimation."""

        # Try to get price per m² at sector level first, then municipio, then provincia, then nacional
        levels = [
            ("sector", sector, municipio, provincia),
            ("municipio", None, municipio, provincia),
            ("provincia", None, None, provincia),
            ("nacional", None, None, None),  # Last resort: national average
        ]

        price_per_m2 = None
        comparables_count = 0
        level_used = None

        for level_name, sect, muni, prov in levels:
            if level_name == "sector" and not sector:
                continue

            if level_name == "nacional":
                # National average fallback
                result = await self._get_national_price_per_m2(db, tipo_inmueble)
            else:
                result = await self._get_zone_price_per_m2(
                    db, prov, muni, sect, tipo_inmueble, zona
                )

            if result and result["count"] >= self.MIN_COMPARABLES_LOW_CONFIDENCE:
                price_per_m2 = result["price_per_m2"]
                comparables_count = result["count"]
                level_used = level_name
                break

        if price_per_m2 is None:
            # This should rarely happen if national data exists
            raise ValuationError(
                message="Insufficient data to estimate property value",
                error_code="VALUATION_INSUFFICIENT_DATA",
                details={
                    "provincia": provincia,
                    "municipio": municipio,
                    "sector": sector,
                    "tipo_inmueble": tipo_inmueble,
                    "note": "No data found at any geographic level including national",
                },
            )

        # Calculate estimated value
        valor_estimado = float(price_per_m2) * area_m2

        # Calculate confidence based on comparables count and level used
        confidence = self._calculate_confidence(comparables_count, level_used)
        confidence_category = self._get_confidence_category(
            level_used, comparables_count
        )

        return {
            "valor_estimado": round(valor_estimado, 2),
            "precio_por_m2": round(float(price_per_m2), 2),
            "moneda": "DOP",
            "confianza": confidence,
            "comparables_usados": comparables_count,
            "nivel_geografico": level_used,
            "confidence_category": confidence_category,
            "fecha_calculo": datetime.utcnow().isoformat(),
        }

    async def _get_zone_price_per_m2(
        self,
        db: AsyncSession,
        provincia: str,
        municipio: Optional[str],
        sector: Optional[str],
        tipo_inmueble: str,
        zona: Optional[str],
    ) -> Optional[Dict[str, Any]]:
        """Get average price per m² for a zone with outlier filtering.

        Uses zone_analytics_cache for fast lookups (~5ms).
        Falls back to DWH query only if cache is empty.
        """

        # Fast path: Try zone cache first (at municipio level)
        if municipio:
            cache_data = await self._get_zone_cache_data(
                db=db,
                provincia=provincia,
                municipio=municipio,
                tipo_inmueble=tipo_inmueble,
            )
            if cache_data and cache_data.get("precio_m2_avg"):
                logger.debug(f"Using zone cache for {provincia}/{municipio}")
                return {
                    "price_per_m2": cache_data["precio_m2_avg"],
                    "count": cache_data.get("num_transacciones", 0),
                    "_from_cache": True,
                    "_cache_year": cache_data.get("year"),
                }

        # Slow path: Fallback to DWH query (for sectors or cache miss)
        logger.debug(
            f"Cache miss, falling back to DWH query for {provincia}/{municipio}/{sector}"
        )

        conditions = ["provincia = :provincia", "tipo_inmueble = :tipo_inmueble"]
        params: Dict[str, Any] = {
            "provincia": provincia.upper(),
            "tipo_inmueble": tipo_inmueble,
        }

        if municipio:
            conditions.append("municipio = :municipio")
            params["municipio"] = municipio.upper()

        if sector:
            conditions.append("sector = :sector")
            params["sector"] = sector.upper()

        if zona:
            conditions.append("zona = :zona")
            params["zona"] = zona

        where_clause = " AND ".join(conditions)

        # Query with outlier filtering using percentiles
        query = text(
            f"""
            WITH filtered_data AS (
                SELECT
                    valor_total,
                    area_total,
                    valor_total / NULLIF(area_total, 0) as precio_m2
                FROM dwh.registro_propiedades_inmuebles
                WHERE {where_clause}
                    AND valor_total > 0
                    AND area_total > 0
                    AND valor_total / NULLIF(area_total, 0) > 0
            ),
            percentiles AS (
                SELECT
                    percentile_cont(0.05) WITHIN GROUP (ORDER BY precio_m2) as p5,
                    percentile_cont(0.95) WITHIN GROUP (ORDER BY precio_m2) as p95
                FROM filtered_data
            )
            SELECT
                AVG(fd.precio_m2) as avg_price_per_m2,
                COUNT(*) as count
            FROM filtered_data fd, percentiles p
            WHERE fd.precio_m2 BETWEEN p.p5 AND p.p95
        """
        )

        result = await db.execute(query, params)
        row = result.fetchone()

        if row and row.count and row.count > 0:
            return {
                "price_per_m2": row.avg_price_per_m2,
                "count": row.count,
            }
        return None

    async def _get_national_price_per_m2(
        self,
        db: AsyncSession,
        tipo_inmueble: str,
    ) -> Optional[Dict[str, Any]]:
        """Get national average price per m² for a property type.

        This is the last fallback when no zone-specific data is available.
        Uses outlier filtering (5th-95th percentile) for accuracy.
        """
        logger.info(
            f"Using national average fallback for tipo_inmueble={tipo_inmueble}"
        )

        query = text(
            """
            WITH filtered_data AS (
                SELECT
                    valor_total / NULLIF(area_total, 0) as precio_m2
                FROM dwh.registro_propiedades_inmuebles
                WHERE tipo_inmueble = :tipo_inmueble
                    AND valor_total > 0
                    AND area_total > 0
                    AND valor_total / NULLIF(area_total, 0) > 0
            ),
            percentiles AS (
                SELECT
                    percentile_cont(0.05) WITHIN GROUP (ORDER BY precio_m2) as p5,
                    percentile_cont(0.95) WITHIN GROUP (ORDER BY precio_m2) as p95
                FROM filtered_data
            )
            SELECT
                AVG(fd.precio_m2) as avg_price_per_m2,
                COUNT(*) as count
            FROM filtered_data fd, percentiles p
            WHERE fd.precio_m2 BETWEEN p.p5 AND p.p95
        """
        )

        result = await db.execute(query, {"tipo_inmueble": tipo_inmueble})
        row = result.fetchone()

        if row and row.count and row.count > 0:
            return {
                "price_per_m2": row.avg_price_per_m2,
                "count": row.count,
                "_level": "nacional",
            }
        return None

    def _calculate_confidence(self, comparables_count: int, level_used: str) -> float:
        """Calculate confidence score based on data quality and geographic level."""

        # Base confidence from comparables count
        if comparables_count >= self.MIN_COMPARABLES_HIGH_CONFIDENCE:
            base_confidence = 0.9
        elif comparables_count >= self.MIN_COMPARABLES_MEDIUM_CONFIDENCE:
            base_confidence = 0.7
        else:
            base_confidence = 0.5

        # Adjust for geographic level used (nacional has highest penalty)
        level_penalties = {
            "sector": 0,
            "municipio": 0.1,
            "provincia": 0.2,
            "nacional": 0.4,  # National average has lowest confidence
        }

        penalty = level_penalties.get(level_used, 0.2)

        return round(max(0.1, base_confidence - penalty), 2)

    def _get_confidence_category(
        self, level_used: str, comparables_count: int
    ) -> Dict[str, Any]:
        """Get human-readable confidence category for UI display.

        Returns a dict with level, label, description, and color for frontend rendering.
        """
        if level_used == "sector":
            if comparables_count >= self.MIN_COMPARABLES_HIGH_CONFIDENCE:
                return {
                    "level": "alta",
                    "label": "Alta",
                    "description": f"Basado en {comparables_count:,} propiedades del sector",
                    "color": "green",
                }
            elif comparables_count >= self.MIN_COMPARABLES_MEDIUM_CONFIDENCE:
                return {
                    "level": "media",
                    "label": "Media",
                    "description": f"Basado en {comparables_count:,} propiedades del sector",
                    "color": "yellow",
                }
            else:
                return {
                    "level": "baja",
                    "label": "Baja",
                    "description": f"Datos limitados ({comparables_count:,} propiedades)",
                    "color": "orange",
                }
        elif level_used == "municipio":
            return {
                "level": "media",
                "label": "Media",
                "description": f"Estimado municipal ({comparables_count:,} propiedades)",
                "color": "yellow",
            }
        elif level_used == "provincia":
            return {
                "level": "baja",
                "label": "Baja",
                "description": f"Estimado provincial ({comparables_count:,} propiedades)",
                "color": "orange",
            }
        else:  # nacional
            return {
                "level": "muy_baja",
                "label": "Muy Baja",
                "description": f"Estimado nacional ({comparables_count:,} propiedades)",
                "color": "red",
            }

    async def get_zone_appreciation(
        self,
        provincia: str,
        municipio: Optional[str] = None,
        sector: Optional[str] = None,
        years: int = 5,
        db: Optional[AsyncSession] = None,
    ) -> Dict[str, Any]:
        """
        Calculate historical appreciation rate for a zone.

        Groups data by year and calculates price per m² trend.
        """
        if db is None:
            async with get_db_session() as db:
                return await self._get_zone_appreciation_impl(
                    provincia, municipio, sector, years, db
                )
        return await self._get_zone_appreciation_impl(
            provincia, municipio, sector, years, db
        )

    async def _get_zone_appreciation_impl(
        self,
        provincia: str,
        municipio: Optional[str],
        sector: Optional[str],
        years: int,
        db: AsyncSession,
    ) -> Dict[str, Any]:
        """Implementation of zone appreciation calculation.

        Uses zone_analytics_cache for fast lookups at municipio level.
        Falls back to DWH query for sector-level or when cache is empty.
        """

        # Fast path: Try zone cache first (works at municipio level)
        if municipio and not sector:
            # Get historical data from cache
            cache_history = await self._get_zone_cache_history(
                db=db,
                provincia=provincia,
                municipio=municipio,
                tipo_inmueble="Vivienda",  # Default to Vivienda for appreciation
                years=years,
            )

            if len(cache_history) >= 2:
                logger.debug(
                    f"Using zone cache for appreciation: {provincia}/{municipio}"
                )

                historico = []
                appreciation_rates = []

                for entry in cache_history:
                    hist_entry = {
                        "year": entry["year"],
                        "precio_por_m2": (
                            round(float(entry["precio_m2_avg"]), 2)
                            if entry["precio_m2_avg"]
                            else 0
                        ),
                        "transacciones": entry["num_transacciones"] or 0,
                        "variacion": (
                            round(float(entry["apreciacion_yoy"]), 2)
                            if entry["apreciacion_yoy"]
                            else None
                        ),
                    }
                    historico.append(hist_entry)

                    if entry["apreciacion_yoy"] is not None:
                        appreciation_rates.append(float(entry["apreciacion_yoy"]))

                # Calculate average appreciation
                avg_appreciation = (
                    sum(appreciation_rates) / len(appreciation_rates)
                    if appreciation_rates
                    else 0
                )

                # Determine trend
                if len(appreciation_rates) >= 2:
                    recent_avg = sum(appreciation_rates[-2:]) / 2
                    if recent_avg > avg_appreciation + 1:
                        tendencia = "acelerando"
                    elif recent_avg < avg_appreciation - 1:
                        tendencia = "desacelerando"
                    elif avg_appreciation > 2:
                        tendencia = "creciente"
                    elif avg_appreciation < -2:
                        tendencia = "decreciente"
                    else:
                        tendencia = "estable"
                else:
                    tendencia = "datos_insuficientes"

                return {
                    "provincia": provincia,
                    "municipio": municipio,
                    "sector": sector,
                    "apreciacion_anual_promedio": round(avg_appreciation, 2),
                    "tendencia": tendencia,
                    "anos_analizados": years,
                    "historico": historico,
                    "_from_cache": True,
                }

        # Slow path: Fallback to DWH query for sectors or when cache is empty
        logger.debug(
            f"Falling back to DWH for appreciation: {provincia}/{municipio}/{sector}"
        )

        conditions = ["provincia = :provincia"]
        params: Dict[str, Any] = {"provincia": provincia.upper(), "years": years}

        if municipio:
            conditions.append("municipio = :municipio")
            params["municipio"] = municipio.upper()

        if sector:
            conditions.append("sector = :sector")
            params["sector"] = sector.upper()

        where_clause = " AND ".join(conditions)

        query = text(
            f"""
            WITH yearly_data AS (
                SELECT
                    EXTRACT(YEAR FROM fecha_registro) as year,
                    AVG(valor_total / NULLIF(area_total, 0)) as avg_price_per_m2,
                    COUNT(*) as transactions
                FROM dwh.registro_propiedades_inmuebles
                WHERE {where_clause}
                    AND valor_total > 0
                    AND area_total > 0
                    AND fecha_registro >= CURRENT_DATE - (INTERVAL '1 year' * :years)
                GROUP BY EXTRACT(YEAR FROM fecha_registro)
                HAVING COUNT(*) >= 10
                ORDER BY year
            )
            SELECT
                year,
                avg_price_per_m2,
                transactions,
                LAG(avg_price_per_m2) OVER (ORDER BY year) as prev_price,
                CASE
                    WHEN LAG(avg_price_per_m2) OVER (ORDER BY year) > 0
                    THEN ((avg_price_per_m2 - LAG(avg_price_per_m2) OVER (ORDER BY year))
                          / LAG(avg_price_per_m2) OVER (ORDER BY year)) * 100
                    ELSE NULL
                END as yoy_change
            FROM yearly_data
        """
        )

        result = await db.execute(query, params)
        rows = result.fetchall()

        if not rows:
            raise ValuationError(
                message="Insufficient historical data for appreciation analysis",
                error_code="VALUATION_NO_HISTORICAL_DATA",
                details={
                    "provincia": provincia,
                    "municipio": municipio,
                    "sector": sector,
                },
            )

        historico = []
        appreciation_rates = []

        for row in rows:
            entry = {
                "year": int(row.year),
                "precio_por_m2": round(float(row.avg_price_per_m2), 2),
                "transacciones": row.transactions,
                "variacion": (
                    round(float(row.yoy_change), 2) if row.yoy_change else None
                ),
            }
            historico.append(entry)

            if row.yoy_change is not None:
                appreciation_rates.append(float(row.yoy_change))

        # Calculate average appreciation
        avg_appreciation = (
            sum(appreciation_rates) / len(appreciation_rates)
            if appreciation_rates
            else 0
        )

        # Determine trend
        if len(appreciation_rates) >= 2:
            recent_avg = sum(appreciation_rates[-2:]) / 2
            if recent_avg > avg_appreciation + 1:
                tendencia = "acelerando"
            elif recent_avg < avg_appreciation - 1:
                tendencia = "desacelerando"
            elif avg_appreciation > 2:
                tendencia = "creciente"
            elif avg_appreciation < -2:
                tendencia = "decreciente"
            else:
                tendencia = "estable"
        else:
            tendencia = "datos_insuficientes"

        return {
            "provincia": provincia,
            "municipio": municipio,
            "sector": sector,
            "apreciacion_anual_promedio": round(avg_appreciation, 2),
            "tendencia": tendencia,
            "anos_analizados": years,
            "historico": historico,
        }

    async def get_comparables(
        self,
        provincia: str,
        municipio: str,
        sector: Optional[str],
        tipo_inmueble: str,
        area_m2: float,
        limit: int = 10,
        db: Optional[AsyncSession] = None,
    ) -> Dict[str, Any]:
        """
        Find comparable properties (±20% area, same type, same zone).
        """
        if db is None:
            async with get_db_session() as db:
                return await self._get_comparables_impl(
                    provincia, municipio, sector, tipo_inmueble, area_m2, limit, db
                )
        return await self._get_comparables_impl(
            provincia, municipio, sector, tipo_inmueble, area_m2, limit, db
        )

    async def _get_comparables_impl(
        self,
        provincia: str,
        municipio: str,
        sector: Optional[str],
        tipo_inmueble: str,
        area_m2: float,
        limit: int,
        db: AsyncSession,
    ) -> Dict[str, Any]:
        """Implementation of comparables search."""

        area_min = area_m2 * 0.8
        area_max = area_m2 * 1.2

        conditions = [
            "provincia = :provincia",
            "municipio = :municipio",
            "tipo_inmueble = :tipo_inmueble",
            "area_total BETWEEN :area_min AND :area_max",
            "valor_total > 0",
        ]
        params: Dict[str, Any] = {
            "provincia": provincia.upper(),
            "municipio": municipio.upper(),
            "tipo_inmueble": tipo_inmueble,
            "area_min": area_min,
            "area_max": area_max,
            "limit": limit,
        }

        if sector:
            conditions.append("sector = :sector")
            params["sector"] = sector.upper()

        where_clause = " AND ".join(conditions)

        # Count total
        count_query = text(
            f"""
            SELECT COUNT(*) as total
            FROM dwh.registro_propiedades_inmuebles
            WHERE {where_clause}
        """
        )
        count_result = await db.execute(count_query, params)
        total = count_result.scalar()

        # Get comparables
        query = text(
            f"""
            SELECT
                fecha_registro,
                sector,
                tipo_inmueble,
                tipo_vivienda,
                zona,
                area_total,
                area_de_construccion,
                valor_total,
                valor_total / NULLIF(area_total, 0) as precio_por_m2
            FROM dwh.registro_propiedades_inmuebles
            WHERE {where_clause}
            ORDER BY fecha_registro DESC
            LIMIT :limit
        """
        )

        result = await db.execute(query, params)
        rows = result.fetchall()

        comparables = []
        for row in rows:
            comparables.append(
                {
                    "fecha_registro": (
                        row.fecha_registro.isoformat() if row.fecha_registro else None
                    ),
                    "sector": row.sector,
                    "tipo_inmueble": row.tipo_inmueble,
                    "tipo_vivienda": row.tipo_vivienda,
                    "zona": row.zona,
                    "area_total": float(row.area_total) if row.area_total else None,
                    "area_construccion": (
                        float(row.area_de_construccion)
                        if row.area_de_construccion
                        else None
                    ),
                    "valor_total": float(row.valor_total) if row.valor_total else None,
                    "precio_por_m2": (
                        round(float(row.precio_por_m2), 2)
                        if row.precio_por_m2
                        else None
                    ),
                }
            )

        return {
            "total_encontrados": total,
            "comparables": comparables,
        }

    async def calculate_investment_roi(
        self,
        valor_compra: float,
        provincia: str,
        municipio: str,
        sector: Optional[str] = None,
        horizonte_anos: int = 5,
        db: Optional[AsyncSession] = None,
    ) -> Dict[str, Any]:
        """
        Project future value and ROI based on historical appreciation.
        """
        if db is None:
            async with get_db_session() as db:
                return await self._calculate_investment_roi_impl(
                    valor_compra, provincia, municipio, sector, horizonte_anos, db
                )
        return await self._calculate_investment_roi_impl(
            valor_compra, provincia, municipio, sector, horizonte_anos, db
        )

    # Default annual appreciation rate when no historical data is available
    DEFAULT_APPRECIATION_RATE = 3.0  # 3% annual appreciation

    async def _calculate_investment_roi_impl(
        self,
        valor_compra: float,
        provincia: str,
        municipio: str,
        sector: Optional[str],
        horizonte_anos: int,
        db: AsyncSession,
    ) -> Dict[str, Any]:
        """Implementation of ROI calculation."""

        # Get historical appreciation rate, fallback to default if no data
        used_default_rate = False
        try:
            appreciation_data = await self._get_zone_appreciation_impl(
                provincia, municipio, sector, years=10, db=db
            )
            apreciacion_anual = appreciation_data["apreciacion_anual_promedio"] / 100
        except ValuationError as e:
            if e.error_code == "VALUATION_NO_HISTORICAL_DATA":
                # Use default 3% annual appreciation when no historical data
                apreciacion_anual = self.DEFAULT_APPRECIATION_RATE / 100
                used_default_rate = True
                logger.info(
                    f"Using default {self.DEFAULT_APPRECIATION_RATE}% appreciation rate for "
                    f"{provincia}/{municipio}/{sector} due to insufficient historical data"
                )
            else:
                raise

        # Calculate projected value using compound growth
        valor_proyectado = valor_compra * ((1 + apreciacion_anual) ** horizonte_anos)

        # Calculate ROI
        roi_total = ((valor_proyectado - valor_compra) / valor_compra) * 100
        roi_anualizado = (
            ((valor_proyectado / valor_compra) ** (1 / horizonte_anos)) - 1
        ) * 100

        # Set disclaimer based on data source
        if used_default_rate:
            disclaimer = (
                f"Proyeccion basada en tasa de apreciacion estimada del {self.DEFAULT_APPRECIATION_RATE}% anual "
                "debido a datos historicos insuficientes en esta zona. Esta es una estimacion conservadora."
            )
        else:
            disclaimer = "Proyeccion basada en datos historicos. Rendimientos pasados no garantizan resultados futuros."

        return {
            "valor_compra": valor_compra,
            "valor_proyectado": round(valor_proyectado, 2),
            "roi_total": round(roi_total, 2),
            "roi_anualizado": round(roi_anualizado, 2),
            "apreciacion_historica_usada": round(apreciacion_anual * 100, 2),
            "horizonte_anos": horizonte_anos,
            "moneda": "DOP",
            "disclaimer": disclaimer,
            "used_default_rate": used_default_rate,
        }

    async def get_zone_metrics(
        self,
        provincia: str,
        municipio: Optional[str] = None,
        sector: Optional[str] = None,
        db: Optional[AsyncSession] = None,
    ) -> Dict[str, Any]:
        """
        Get aggregated metrics for a zone.
        """
        if db is None:
            async with get_db_session() as db:
                return await self._get_zone_metrics_impl(
                    provincia, municipio, sector, db
                )
        return await self._get_zone_metrics_impl(provincia, municipio, sector, db)

    async def _get_zone_metrics_impl(
        self,
        provincia: str,
        municipio: Optional[str],
        sector: Optional[str],
        db: AsyncSession,
    ) -> Dict[str, Any]:
        """Implementation of zone metrics using zone_analytics_cache.

        Uses pre-computed zone statistics for fast lookups at municipio level.
        Falls back to DWH query for sector-level or when cache is empty.
        """

        # Build zone name
        zone_parts = [provincia.upper()]
        if municipio:
            zone_parts.append(municipio.upper())
        if sector:
            zone_parts.append(sector.upper())
        zona_nombre = " / ".join(zone_parts)

        # Fast path: Try zone_analytics_cache first (works at municipio level)
        if municipio and not sector:
            # Get aggregated metrics across all property types for the zone
            cache_query = text(
                """
                SELECT
                    SUM(num_transacciones) as total_propiedades,
                    AVG(valor_total_avg) as precio_promedio,
                    AVG(precio_m2_avg) as precio_por_m2_promedio,
                    MIN(precio_m2_min * area_total_avg) as precio_minimo,
                    MAX(precio_m2_max * area_total_avg) as precio_maximo,
                    MAX(cached_at) as ultima_actualizacion,
                    json_object_agg(tipo_inmueble, num_transacciones) as distribucion_tipo
                FROM (
                    SELECT tipo_inmueble, num_transacciones, valor_total_avg, 
                           precio_m2_avg, precio_m2_min, precio_m2_max, area_total_avg, cached_at
                    FROM zone_analytics_cache
                    WHERE UPPER(provincia) = UPPER(:provincia)
                      AND UPPER(municipio) = UPPER(:municipio)
                      AND year = (
                          SELECT MAX(year) FROM zone_analytics_cache
                          WHERE UPPER(provincia) = UPPER(:provincia)
                            AND UPPER(municipio) = UPPER(:municipio)
                      )
                ) AS latest_data
            """
            )

            params: Dict[str, Any] = {
                "provincia": provincia,
                "municipio": municipio,
            }

            result = await db.execute(cache_query, params)
            row = result.fetchone()

            if row and row.total_propiedades:
                logger.debug(f"Using zone_analytics_cache for {zona_nombre}")
                return {
                    "zona": zona_nombre,
                    "total_propiedades": row.total_propiedades,
                    "precio_promedio": (
                        round(float(row.precio_promedio), 2)
                        if row.precio_promedio
                        else None
                    ),
                    "precio_por_m2_promedio": (
                        round(float(row.precio_por_m2_promedio), 2)
                        if row.precio_por_m2_promedio
                        else None
                    ),
                    "precio_minimo": (
                        round(float(row.precio_minimo), 2)
                        if row.precio_minimo
                        else None
                    ),
                    "precio_maximo": (
                        round(float(row.precio_maximo), 2)
                        if row.precio_maximo
                        else None
                    ),
                    "distribucion_tipo": row.distribucion_tipo or {},
                    "ultima_actualizacion": (
                        row.ultima_actualizacion.isoformat()
                        if row.ultima_actualizacion
                        else None
                    ),
                    "_from_cache": True,
                }

        # Second attempt: Try pre-aggregated table (dwh.zone_stats_summary)
        logger.debug(f"Trying dwh.zone_stats_summary for {zona_nombre}")
        summary_query = text(
            """
            SELECT
                total_propiedades,
                precio_promedio,
                precio_por_m2_promedio,
                precio_minimo,
                precio_maximo,
                distribucion_tipo,
                updated_at
            FROM dwh.zone_stats_summary
            WHERE provincia = :provincia
                AND (municipio = :municipio OR (:municipio IS NULL AND municipio IS NULL))
                AND (sector = :sector OR (:sector IS NULL AND sector IS NULL))
        """
        )

        params = {
            "provincia": provincia.upper(),
            "municipio": municipio.upper() if municipio else None,
            "sector": sector.upper() if sector else None,
        }

        result = await db.execute(summary_query, params)
        row = result.fetchone()

        if row and row.total_propiedades:
            # Use pre-aggregated data (fast)
            logger.debug(f"Using dwh.zone_stats_summary for {zona_nombre}")
            return {
                "zona": zona_nombre,
                "total_propiedades": row.total_propiedades,
                "precio_promedio": (
                    float(row.precio_promedio) if row.precio_promedio else None
                ),
                "precio_por_m2_promedio": (
                    float(row.precio_por_m2_promedio)
                    if row.precio_por_m2_promedio
                    else None
                ),
                "precio_minimo": (
                    float(row.precio_minimo) if row.precio_minimo else None
                ),
                "precio_maximo": (
                    float(row.precio_maximo) if row.precio_maximo else None
                ),
                "distribucion_tipo": row.distribucion_tipo or {},
                "ultima_actualizacion": (
                    row.updated_at.isoformat() if row.updated_at else None
                ),
            }

        # Slowest path: Fallback to raw DWH query (for sectors or missing data)
        logger.debug(f"Falling back to raw DWH query for {zona_nombre}")
        conditions = ["provincia = :provincia"]

        if municipio:
            conditions.append("municipio = :municipio")

        if sector:
            conditions.append("sector = :sector")

        where_clause = " AND ".join(conditions)

        # Main metrics query
        query = text(
            f"""
            SELECT
                COUNT(*) as total_propiedades,
                AVG(valor_total) FILTER (WHERE valor_total > 0) as precio_promedio,
                AVG(valor_total / NULLIF(area_total, 0)) FILTER (WHERE valor_total > 0 AND area_total > 0) as precio_por_m2_promedio,
                MIN(valor_total) FILTER (WHERE valor_total > 0) as precio_minimo,
                MAX(valor_total) as precio_maximo,
                MAX(fecha_registro) as ultima_actualizacion
            FROM dwh.registro_propiedades_inmuebles
            WHERE {where_clause}
        """
        )

        result = await db.execute(query, params)
        row = result.fetchone()

        # Distribution by type (only on fallback)
        dist_query = text(
            f"""
            SELECT
                tipo_inmueble,
                COUNT(*) as cantidad
            FROM dwh.registro_propiedades_inmuebles
            WHERE {where_clause}
            GROUP BY tipo_inmueble
            ORDER BY cantidad DESC
        """
        )

        dist_result = await db.execute(dist_query, params)
        dist_rows = dist_result.fetchall()

        distribucion = {r.tipo_inmueble: r.cantidad for r in dist_rows}

        return {
            "zona": zona_nombre,
            "total_propiedades": row.total_propiedades,
            "precio_promedio": (
                round(float(row.precio_promedio), 2) if row.precio_promedio else None
            ),
            "precio_por_m2_promedio": (
                round(float(row.precio_por_m2_promedio), 2)
                if row.precio_por_m2_promedio
                else None
            ),
            "precio_minimo": float(row.precio_minimo) if row.precio_minimo else None,
            "precio_maximo": float(row.precio_maximo) if row.precio_maximo else None,
            "distribucion_tipo": distribucion,
            "ultima_actualizacion": (
                row.ultima_actualizacion.isoformat()
                if row.ultima_actualizacion
                else None
            ),
        }

    async def get_zones_ranking(
        self,
        orden_por: str = "apreciacion",
        limit: int = 20,
        db: Optional[AsyncSession] = None,
    ) -> Dict[str, Any]:
        """
        Get ranking of zones by appreciation, volume, or price per m².
        """
        if db is None:
            async with get_db_session() as db:
                return await self._get_zones_ranking_impl(orden_por, limit, db)
        return await self._get_zones_ranking_impl(orden_por, limit, db)

    async def _get_zones_ranking_impl(
        self,
        orden_por: str,
        limit: int,
        db: AsyncSession,
    ) -> Dict[str, Any]:
        """Implementation of zones ranking using pre-aggregated data."""

        if orden_por == "volumen":
            order_clause = "total_propiedades DESC"
        elif orden_por == "precio_m2":
            order_clause = "precio_por_m2_promedio DESC NULLS LAST"
        else:  # apreciacion
            order_clause = "apreciacion_anual DESC NULLS LAST"

        # Use pre-aggregated table for fast ranking
        query = text(
            f"""
            SELECT
                provincia,
                municipio,
                total_propiedades,
                precio_por_m2_promedio as precio_m2_promedio,
                COALESCE(apreciacion_anual, 0) as apreciacion_anual
            FROM dwh.zone_stats_summary
            WHERE municipio IS NOT NULL
                AND total_propiedades >= 100
            ORDER BY {order_clause}
            LIMIT :limit
        """
        )

        result = await db.execute(query, {"limit": limit})
        rows = result.fetchall()

        ranking = []
        for row in rows:
            ranking.append(
                {
                    "provincia": row.provincia,
                    "municipio": row.municipio,
                    "total_propiedades": row.total_propiedades,
                    "precio_m2_promedio": (
                        round(float(row.precio_m2_promedio), 2)
                        if row.precio_m2_promedio
                        else None
                    ),
                    "apreciacion_anual": (
                        round(float(row.apreciacion_anual), 2)
                        if row.apreciacion_anual
                        else None
                    ),
                }
            )

        return {
            "criterio": orden_por,
            "ranking": ranking,
        }

    async def get_provinces(
        self,
        db: Optional[AsyncSession] = None,
    ) -> Dict[str, Any]:
        """Get list of provinces with basic stats."""
        if db is None:
            async with get_db_session() as db:
                return await self._get_provinces_impl(db)
        return await self._get_provinces_impl(db)

    async def _get_provinces_impl(self, db: AsyncSession) -> Dict[str, Any]:
        """Implementation of provinces listing using pre-aggregated data."""

        # Use pre-aggregated table for instant response
        query = text(
            """
            SELECT
                provincia,
                total_propiedades,
                precio_por_m2_promedio as precio_m2_promedio
            FROM dwh.zone_stats_summary
            WHERE municipio IS NULL AND sector IS NULL
            ORDER BY total_propiedades DESC
        """
        )

        result = await db.execute(query)
        rows = result.fetchall()

        provincias = []
        for row in rows:
            provincias.append(
                {
                    "nombre": row.provincia,
                    "total_propiedades": row.total_propiedades,
                    "precio_m2_promedio": (
                        round(float(row.precio_m2_promedio), 2)
                        if row.precio_m2_promedio
                        else None
                    ),
                }
            )

        return {"provincias": provincias}

    async def get_municipalities(
        self,
        provincia: str,
        db: Optional[AsyncSession] = None,
    ) -> Dict[str, Any]:
        """Get municipalities for a province with stats."""
        if db is None:
            async with get_db_session() as db:
                return await self._get_municipalities_impl(provincia, db)
        return await self._get_municipalities_impl(provincia, db)

    async def _get_municipalities_impl(
        self, provincia: str, db: AsyncSession
    ) -> Dict[str, Any]:
        """Implementation of municipalities listing using pre-aggregated data."""

        # Use pre-aggregated table for instant response
        query = text(
            """
            SELECT
                municipio,
                total_propiedades,
                precio_por_m2_promedio as precio_m2_promedio
            FROM dwh.zone_stats_summary
            WHERE provincia = :provincia
                AND municipio IS NOT NULL
                AND sector IS NULL
            ORDER BY total_propiedades DESC
        """
        )

        result = await db.execute(query, {"provincia": provincia.upper()})
        rows = result.fetchall()

        municipios = []
        for row in rows:
            municipios.append(
                {
                    "nombre": row.municipio,
                    "total_propiedades": row.total_propiedades,
                    "precio_m2_promedio": (
                        round(float(row.precio_m2_promedio), 2)
                        if row.precio_m2_promedio
                        else None
                    ),
                }
            )

        return {"provincia": provincia, "municipios": municipios}

    async def get_sectors(
        self,
        provincia: str,
        municipio: str,
        db: Optional[AsyncSession] = None,
    ) -> Dict[str, Any]:
        """Get sectors for a municipality with stats."""
        if db is None:
            async with get_db_session() as db:
                return await self._get_sectors_impl(provincia, municipio, db)
        return await self._get_sectors_impl(provincia, municipio, db)

    async def _get_sectors_impl(
        self, provincia: str, municipio: str, db: AsyncSession
    ) -> Dict[str, Any]:
        """Implementation of sectors listing."""

        query = text(
            """
            SELECT
                sector,
                COUNT(*) as total_propiedades,
                AVG(valor_total / NULLIF(area_total, 0)) FILTER (WHERE valor_total > 0 AND area_total > 0) as precio_m2_promedio
            FROM dwh.registro_propiedades_inmuebles
            WHERE provincia = :provincia
                AND municipio = :municipio
                AND sector IS NOT NULL AND sector != ''
            GROUP BY sector
            ORDER BY total_propiedades DESC
        """
        )

        result = await db.execute(
            query,
            {
                "provincia": provincia.upper(),
                "municipio": municipio.upper(),
            },
        )
        rows = result.fetchall()

        sectores = []
        for row in rows:
            sectores.append(
                {
                    "nombre": row.sector,
                    "total_propiedades": row.total_propiedades,
                    "precio_m2_promedio": (
                        round(float(row.precio_m2_promedio), 2)
                        if row.precio_m2_promedio
                        else None
                    ),
                }
            )

        return {
            "provincia": provincia,
            "municipio": municipio,
            "sectores": sectores,
        }

    # Known sectors in Distrito Nacional (capital city neighborhoods)
    DISTRITO_NACIONAL_SECTORS = {
        "bella vista",
        "piantini",
        "naco",
        "evaristo morales",
        "gazcue",
        "la esperilla",
        "serrallés",
        "paraíso",
        "ensanche quisqueya",
        "ensanche julieta",
        "los prados",
        "la julia",
        "los cacicazgos",
        "arroyo hondo",
        "zona universitaria",
        "ciudad nueva",
        "ciudad colonial",
        "zona colonial",
        "villa juana",
        "san carlos",
        "mirador sur",
        "mirador norte",
        "los rios",
        "el millon",
        "renacimiento",
    }

    # Known sectors in Santiago de los Caballeros
    SANTIAGO_SECTORS = {
        "los jardines metropolitanos",
        "cerros de gurabo",
        "bella vista",
        "los jardines",
        "pontezuela",
        "gurabo",
        "la trinitaria",
        "cienfuegos",
        "los salados",
        "reparto del este",
        "villa olga",
        "centro historico",
        "el embrujo",
        "las colinas",
        "jardines del norte",
        "la zurza",
        "nibaje",
    }

    # Known sectors in Punta Cana / La Altagracia
    PUNTA_CANA_SECTORS = {
        "bavaro",
        "bávaro",
        "punta cana village",
        "cap cana",
        "cocotal",
        "playa blanca",
        "arena gorda",
        "cabeza de toro",
        "el cortecito",
        "los corales",
        "uvero alto",
        "macao",
        "veron",
        "verón",
        "friusa",
    }

    # Known sectors in Santo Domingo Este
    SANTO_DOMINGO_ESTE_SECTORS = {
        "los tres ojos",
        "san isidro",
        "alma rosa",
        "villa duarte",
        "ozama",
        "mendoza",
        "san luis",
        "los mina",
        "cancino",
        "isabelita",
        "los frailes",
        "las americas",
        "invivienda",
        "los trinitarios",
    }

    # Known sectors in La Romana
    LA_ROMANA_SECTORS = {
        "casa de campo",
        "la romana centro",
        "villa hermosa",
        "caleta",
        "cumayasa",
    }

    # Mapping from sector to (provincia, municipio)
    def _get_sector_location(self, sector: Optional[str]) -> Optional[Tuple[str, str]]:
        """
        Check if sector is a known neighborhood and return its province/municipality.
        Returns None if sector is not recognized.
        """
        if not sector:
            return None

        normalized = sector.lower().strip()

        if normalized in self.DISTRITO_NACIONAL_SECTORS:
            return ("DISTRITO NACIONAL", "DISTRITO NACIONAL")
        if normalized in self.SANTIAGO_SECTORS:
            return ("SANTIAGO DE LOS CABALLEROS", "SANTIAGO DE LOS CABALLEROS")
        if normalized in self.PUNTA_CANA_SECTORS:
            return ("ALTAGRACIA", "HIGUEY")
        if normalized in self.SANTO_DOMINGO_ESTE_SECTORS:
            return ("SANTO DOMINGO", "SANTO DOMINGO ESTE")
        if normalized in self.LA_ROMANA_SECTORS:
            return ("LA ROMANA", "LA ROMANA")

        return None

    def normalize_location(
        self,
        province: str,
        city: Optional[str],
        sector: Optional[str],
    ) -> Tuple[str, str, Optional[str]]:
        """
        Normalize location data to match dwh.registro_propiedades_inmuebles.

        Returns (provincia, municipio, sector) normalized to match historical data.
        """
        normalized_sector = sector.lower().strip() if sector else None
        normalized_province = province.lower().strip() if province else ""

        # If sector is a known neighborhood, override province/municipality
        sector_location = self._get_sector_location(normalized_sector)
        if sector_location:
            return (
                sector_location[0],
                sector_location[1],
                sector.upper() if sector else None,
            )

        # "Santo Domingo Centro" typically refers to Distrito Nacional
        if normalized_province == "santo domingo centro":
            return (
                "DISTRITO NACIONAL",
                "DISTRITO NACIONAL",
                sector.upper() if sector else None,
            )

        # Complete province mapping for all 32 DR provinces + common variations
        province_mapping = {
            # Gran Santo Domingo
            "distrito nacional": "DISTRITO NACIONAL",
            "dn": "DISTRITO NACIONAL",
            "santo domingo": "SANTO DOMINGO",
            "santo domingo este": "SANTO DOMINGO",
            "santo domingo oeste": "SANTO DOMINGO",
            "santo domingo norte": "SANTO DOMINGO",
            "sde": "SANTO DOMINGO",
            "sdn": "SANTO DOMINGO",
            "sdo": "SANTO DOMINGO",
            # Santiago Region
            "santiago": "SANTIAGO DE LOS CABALLEROS",
            "santiago de los caballeros": "SANTIAGO DE LOS CABALLEROS",
            "stgo": "SANTIAGO DE LOS CABALLEROS",
            # East / Tourism
            "la altagracia": "ALTAGRACIA",
            "altagracia": "ALTAGRACIA",
            "punta cana": "ALTAGRACIA",
            "bavaro": "ALTAGRACIA",
            "bávaro": "ALTAGRACIA",
            "la romana": "LA ROMANA",
            "el seibo": "EL SEIBO",
            "el seybo": "EL SEIBO",
            "hato mayor": "HATO MAYOR",
            "san pedro de macoris": "SAN PEDRO DE MACORIS",
            "san pedro de macorís": "SAN PEDRO DE MACORIS",
            "spm": "SAN PEDRO DE MACORIS",
            # North Coast
            "puerto plata": "PUERTO PLATA",
            "espaillat": "ESPAILLAT",
            "moca": "ESPAILLAT",
            "valverde": "VALVERDE",
            "mao": "VALVERDE",
            "montecristi": "MONTECRISTI",
            "monte cristi": "MONTECRISTI",
            "dajabon": "DAJABON",
            "dajabón": "DAJABON",
            "santiago rodriguez": "SANTIAGO RODRIGUEZ",
            "santiago rodríguez": "SANTIAGO RODRIGUEZ",
            # Cibao Central
            "la vega": "LA VEGA",
            "duarte": "DUARTE",
            "san francisco de macoris": "DUARTE",
            "san francisco de macorís": "DUARTE",
            "sfm": "DUARTE",
            "hermanas mirabal": "HERMANAS MIRABAL",
            "salcedo": "HERMANAS MIRABAL",
            "maria trinidad sanchez": "MARIA TRINIDAD SANCHEZ",
            "maría trinidad sánchez": "MARIA TRINIDAD SANCHEZ",
            "nagua": "MARIA TRINIDAD SANCHEZ",
            "samana": "SAMANA",
            "samaná": "SAMANA",
            "sanchez ramirez": "SANCHEZ RAMIREZ",
            "sánchez ramírez": "SANCHEZ RAMIREZ",
            "cotui": "SANCHEZ RAMIREZ",
            "cotuí": "SANCHEZ RAMIREZ",
            "monsenor nouel": "MONSENOR NOUEL",
            "monseñor nouel": "MONSENOR NOUEL",
            "bonao": "MONSENOR NOUEL",
            "monte plata": "MONTE PLATA",
            # South
            "san cristobal": "SAN CRISTOBAL",
            "san cristóbal": "SAN CRISTOBAL",
            "peravia": "PERAVIA",
            "bani": "PERAVIA",
            "baní": "PERAVIA",
            "azua": "AZUA",
            "san juan": "SAN JUAN",
            "san juan de la maguana": "SAN JUAN",
            "elias pina": "ELIAS PINA",
            "elías piña": "ELIAS PINA",
            "barahona": "BARAHONA",
            "baoruco": "BAORUCO",
            "neyba": "BAORUCO",
            "independencia": "INDEPENDENCIA",
            "jimani": "INDEPENDENCIA",
            "jimaní": "INDEPENDENCIA",
            "pedernales": "PEDERNALES",
            "san jose de ocoa": "SAN JOSE DE OCOA",
            "san josé de ocoa": "SAN JOSE DE OCOA",
            "ocoa": "SAN JOSE DE OCOA",
        }

        # Normalize province
        if normalized_province in province_mapping:
            provincia = province_mapping[normalized_province]
        elif "santo domingo" in normalized_province:
            provincia = "SANTO DOMINGO"
        elif "santiago" in normalized_province:
            provincia = "SANTIAGO DE LOS CABALLEROS"
        else:
            provincia = province.upper() if province else ""

        # Municipality mapping for Santo Domingo
        municipality_mapping = {
            "santo domingo centro": "SANTO DOMINGO ESTE",
            "santo domingo este": "SANTO DOMINGO ESTE",
            "santo domingo oeste": "SANTO DOMINGO OESTE",
            "santo domingo norte": "SANTO DOMINGO NORTE",
            "boca chica": "BOCA CHICA",
            "los alcarrizos": "LOS ALCARRIZOS",
            "pedro brand": "PEDRO BRAND",
            "san antonio de guerra": "SAN ANTONIO DE GUERRA",
        }

        # Normalize municipality
        normalized_city = city.lower().strip() if city else ""
        if provincia == "DISTRITO NACIONAL":
            municipio = "DISTRITO NACIONAL"
        elif normalized_city in municipality_mapping:
            municipio = municipality_mapping[normalized_city]
        elif normalized_city:
            municipio = city.upper()
        else:
            municipio = provincia

        return provincia, municipio, sector.upper() if sector else None

    async def analyze_property(
        self,
        property_id: str,
        db: Optional[AsyncSession] = None,
    ) -> Dict[str, Any]:
        """
        Perform unified investment analysis for a property.

        Retrieves the property, normalizes its location, and runs all analytics
        in parallel for efficiency.
        """
        import asyncio

        if db is None:
            async with get_db_session() as session:
                return await self._analyze_property_impl(property_id, session)
        return await self._analyze_property_impl(property_id, db)

    async def _analyze_property_impl(
        self,
        property_id: str,
        db: AsyncSession,
    ) -> Dict[str, Any]:
        """Implementation of unified property analysis."""
        import asyncio

        errors: Dict[str, str] = {}

        # 1. Fetch the property
        # Note: DB columns differ from SQLAlchemy model names:
        # price_sale -> price, price_rent_monthly -> monthly_rent
        # area_total -> total_area, area_built -> built_area
        # address_province -> province, address_city -> city, address_sector -> neighborhood
        query = text(
            """
            SELECT
                id,
                price as price_sale,
                monthly_rent as price_rent_monthly,
                total_area as area_total,
                built_area as area_built,
                property_type, listing_type,
                province as address_province,
                city as address_city,
                neighborhood as address_sector
            FROM properties
            WHERE id = :property_id
        """
        )

        result = await db.execute(query, {"property_id": property_id})
        prop = result.fetchone()

        if not prop:
            raise ValuationError(
                message=f"Property not found: {property_id}",
                error_code="PROPERTY_NOT_FOUND",
            )

        # 2. Extract property data
        price = float(prop.price_sale) if prop.price_sale else None
        area_m2 = (
            float(prop.area_total)
            if prop.area_total
            else (float(prop.area_built) if prop.area_built else None)
        )
        property_type = prop.property_type or "casa"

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
        tipo_inmueble = type_mapping.get(property_type.lower(), "Vivienda")

        # 3. Normalize location
        provincia, municipio, sector = self.normalize_location(
            province=prop.address_province or "",
            city=prop.address_city,
            sector=prop.address_sector,
        )

        location_str = f"{provincia} / {municipio}" + (f" / {sector}" if sector else "")
        logger.info(f"Analyzing property {property_id} in {location_str}")

        # 4. Check data availability
        count_query = text(
            """
            SELECT COUNT(*) as cnt
            FROM dwh.registro_propiedades_inmuebles
            WHERE provincia = :provincia
              AND valor_total > 0
              AND area_total > 0
        """
        )
        count_result = await db.execute(count_query, {"provincia": provincia})
        historical_count = count_result.scalar() or 0

        # 5. Run all analytics in parallel
        valuation_result = None
        appreciation_result = None
        roi_result = None
        comparables_result = None
        zone_metrics_result = None

        if area_m2 and area_m2 > 0:
            # Run analytics tasks that require area
            try:
                valuation_result = await self._estimate_property_value_impl(
                    provincia=provincia,
                    municipio=municipio,
                    sector=sector,
                    tipo_inmueble=tipo_inmueble,
                    area_m2=area_m2,
                    zona=None,
                    db=db,
                )
            except ValuationError as e:
                errors["valuation"] = e.message
            except Exception as e:
                errors["valuation"] = str(e)

            if price and price > 0:
                try:
                    roi_result = await self._calculate_investment_roi_impl(
                        valor_compra=price,
                        provincia=provincia,
                        municipio=municipio,
                        sector=sector,
                        horizonte_anos=5,
                        db=db,
                    )
                except ValuationError as e:
                    errors["roi"] = e.message
                except Exception as e:
                    errors["roi"] = str(e)

            try:
                comparables_result = await self._get_comparables_impl(
                    provincia=provincia,
                    municipio=municipio,
                    sector=sector,
                    tipo_inmueble=tipo_inmueble,
                    area_m2=area_m2,
                    limit=5,
                    db=db,
                )
            except Exception as e:
                errors["comparables"] = str(e)
        else:
            errors["valuation"] = "Missing area_m2 for property"
            errors["roi"] = "Missing area_m2 for property"
            errors["comparables"] = "Missing area_m2 for property"

        # Appreciation is zone-level data - doesn't need property area
        try:
            appreciation_result = await self._get_zone_appreciation_impl(
                provincia=provincia,
                municipio=municipio,
                sector=sector,
                years=5,
                db=db,
            )
        except ValuationError as e:
            if e.error_code == "VALUATION_NO_HISTORICAL_DATA":
                # Use default 3% appreciation when no historical data
                appreciation_result = {
                    "provincia": provincia,
                    "municipio": municipio,
                    "sector": sector,
                    "apreciacion_anual_promedio": self.DEFAULT_APPRECIATION_RATE,
                    "tendencia": "estimado",
                    "historico": [],
                    "anos_analizados": 0,
                    "used_default_rate": True,
                    "disclaimer": (
                        f"Tasa de apreciacion estimada del {self.DEFAULT_APPRECIATION_RATE}% anual "
                        "debido a datos historicos insuficientes en esta zona."
                    ),
                }
                logger.info(
                    f"Using default {self.DEFAULT_APPRECIATION_RATE}% appreciation for "
                    f"{provincia}/{municipio}/{sector}"
                )
            else:
                errors["appreciation"] = e.message
        except Exception as e:
            errors["appreciation"] = str(e)

        try:
            zone_metrics_result = await self._get_zone_metrics_impl(
                provincia=provincia,
                municipio=municipio,
                sector=sector,
                db=db,
            )
        except Exception as e:
            errors["zone_metrics"] = str(e)

        # 6. Calculate confidence score
        successful_metrics = 5 - len(errors)
        confidence = successful_metrics / 5.0

        return {
            "property_id": property_id,
            "valuation": valuation_result,
            "appreciation": appreciation_result,
            "roi": roi_result,
            "comparables": comparables_result,
            "zone_metrics": zone_metrics_result,
            "data_quality": {
                "location_matched": historical_count > 0,
                "location_resolved": location_str,
                "historical_records": historical_count,
                "confidence_score": round(confidence, 2),
                "geographic_level": (
                    valuation_result.get("nivel_geografico")
                    if valuation_result
                    else None
                ),
                "confidence_category": (
                    valuation_result.get("confidence_category")
                    if valuation_result
                    else None
                ),
                "data_points_used": (
                    valuation_result.get("comparables_usados", 0)
                    if valuation_result
                    else 0
                ),
            },
            "errors": errors,
        }


# Global service instance
valuation_service = ValuationService()
