"""Pydantic schemas for investment analytics API."""

from datetime import date, datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field, field_validator

from .common import BaseSchema


# Request schemas
class ValuationRequest(BaseSchema):
    """Request schema for property valuation."""

    provincia: str = Field(
        ..., min_length=2, max_length=100, description="Province name"
    )
    municipio: str = Field(
        ..., min_length=2, max_length=100, description="Municipality name"
    )
    sector: Optional[str] = Field(
        None, max_length=150, description="Sector/neighborhood name"
    )
    tipo_inmueble: str = Field(
        ..., description="Property type: Vivienda, Local Comercial, Solar"
    )
    area_m2: float = Field(
        ..., gt=0, le=1000000, description="Total area in square meters"
    )
    zona: Optional[str] = Field(None, description="Zone type: Urbano, Rural")

    @field_validator("tipo_inmueble")
    @classmethod
    def validate_tipo_inmueble(cls, v: str) -> str:
        valid_types = ["Vivienda", "Local Comercial", "Solar"]
        if v not in valid_types:
            raise ValueError(f"tipo_inmueble must be one of: {', '.join(valid_types)}")
        return v

    @field_validator("zona")
    @classmethod
    def validate_zona(cls, v: Optional[str]) -> Optional[str]:
        if v is not None:
            valid_zones = ["Urbano", "Rural"]
            if v not in valid_zones:
                raise ValueError(f"zona must be one of: {', '.join(valid_zones)}")
        return v


class ROIRequest(BaseSchema):
    """Request schema for ROI calculation."""

    valor_compra: float = Field(..., gt=0, description="Purchase value in DOP")
    provincia: str = Field(
        ..., min_length=2, max_length=100, description="Province name"
    )
    municipio: str = Field(
        ..., min_length=2, max_length=100, description="Municipality name"
    )
    sector: Optional[str] = Field(
        None, max_length=150, description="Sector/neighborhood name"
    )
    horizonte_anos: int = Field(
        5, ge=1, le=30, description="Investment horizon in years"
    )


# Response schemas
class ValuationResponse(BaseSchema):
    """Response schema for property valuation."""

    valor_estimado: float = Field(..., description="Estimated property value in DOP")
    precio_por_m2: float = Field(..., description="Price per square meter in DOP")
    moneda: str = Field("DOP", description="Currency code")
    confianza: float = Field(..., ge=0, le=1, description="Confidence score (0-1)")
    comparables_usados: int = Field(
        ..., description="Number of comparable properties used"
    )
    nivel_geografico: str = Field(
        ..., description="Geographic level used for estimation"
    )
    fecha_calculo: str = Field(..., description="Calculation date in ISO format")


class YearlyAppreciation(BaseSchema):
    """Yearly appreciation data point."""

    year: int = Field(..., description="Year")
    precio_por_m2: float = Field(..., description="Average price per m2 for the year")
    transacciones: int = Field(..., description="Number of transactions")
    variacion: Optional[float] = Field(
        None, description="Year-over-year change percentage"
    )


class AppreciationResponse(BaseSchema):
    """Response schema for zone appreciation."""

    provincia: str = Field(..., description="Province name")
    municipio: Optional[str] = Field(None, description="Municipality name")
    sector: Optional[str] = Field(None, description="Sector name")
    apreciacion_anual_promedio: float = Field(
        ..., description="Average annual appreciation percentage"
    )
    tendencia: str = Field(
        ...,
        description="Trend: creciente, decreciente, estable, acelerando, desacelerando",
    )
    anos_analizados: int = Field(..., description="Number of years analyzed")
    historico: List[YearlyAppreciation] = Field(
        ..., description="Historical data by year"
    )


class ROIResponse(BaseSchema):
    """Response schema for ROI calculation."""

    valor_compra: Optional[float] = Field(None, description="Original purchase value")
    valor_proyectado: Optional[float] = Field(
        None, description="Projected future value"
    )
    roi_total: Optional[float] = Field(None, description="Total ROI percentage")
    roi_anualizado: Optional[float] = Field(
        None, description="Annualized ROI percentage"
    )
    apreciacion_historica_usada: Optional[float] = Field(
        None, description="Historical appreciation rate used"
    )
    horizonte_anos: Optional[int] = Field(
        None, description="Investment horizon in years"
    )
    moneda: str = Field("DOP", description="Currency code")
    disclaimer: Optional[str] = Field(None, description="Legal disclaimer")


class ComparableProperty(BaseSchema):
    """Schema for a comparable property."""

    fecha_registro: Optional[str] = Field(None, description="Registration date")
    sector: Optional[str] = Field(None, description="Sector name")
    tipo_inmueble: Optional[str] = Field(None, description="Property type")
    tipo_vivienda: Optional[str] = Field(None, description="Housing type")
    zona: Optional[str] = Field(None, description="Zone type")
    area_total: Optional[float] = Field(None, description="Total area in m2")
    area_construccion: Optional[float] = Field(
        None, description="Construction area in m2"
    )
    valor_total: Optional[float] = Field(None, description="Total value in DOP")
    precio_por_m2: Optional[float] = Field(None, description="Price per m2 in DOP")


class ComparablesResponse(BaseSchema):
    """Response schema for comparable properties search."""

    total_encontrados: int = Field(..., description="Total comparable properties found")
    comparables: List[ComparableProperty] = Field(
        ..., description="List of comparable properties"
    )


class ZoneMetricsResponse(BaseSchema):
    """Response schema for zone metrics."""

    zona: str = Field(..., description="Zone name (provincia / municipio / sector)")
    total_propiedades: int = Field(0, description="Total number of properties")
    precio_promedio: Optional[float] = Field(None, description="Average property price")
    precio_por_m2_promedio: Optional[float] = Field(
        None, description="Average price per m2"
    )
    precio_minimo: Optional[float] = Field(None, description="Minimum property price")
    precio_maximo: Optional[float] = Field(None, description="Maximum property price")
    distribucion_tipo: Optional[Dict[str, int]] = Field(
        None, description="Distribution by property type"
    )
    ultima_actualizacion: Optional[str] = Field(
        None, description="Last data update date"
    )


class ZoneRankingEntry(BaseSchema):
    """Schema for a zone in the ranking."""

    provincia: str = Field(..., description="Province name")
    municipio: str = Field(..., description="Municipality name")
    total_propiedades: int = Field(..., description="Total properties")
    precio_m2_promedio: Optional[float] = Field(
        None, description="Average price per m2"
    )
    apreciacion_anual: Optional[float] = Field(
        None, description="Annual appreciation percentage"
    )


class ZoneRankingResponse(BaseSchema):
    """Response schema for zone ranking."""

    criterio: str = Field(
        ..., description="Ranking criteria: apreciacion, volumen, precio_m2"
    )
    ranking: List[ZoneRankingEntry] = Field(..., description="Ranked zones")


class ProvinceStats(BaseSchema):
    """Schema for province statistics."""

    nombre: str = Field(..., description="Province name")
    total_propiedades: int = Field(..., description="Total properties")
    precio_m2_promedio: Optional[float] = Field(
        None, description="Average price per m2"
    )


class ProvincesResponse(BaseSchema):
    """Response schema for provinces list."""

    provincias: List[ProvinceStats] = Field(
        ..., description="List of provinces with stats"
    )


class MunicipalityStats(BaseSchema):
    """Schema for municipality statistics."""

    nombre: str = Field(..., description="Municipality name")
    total_propiedades: int = Field(..., description="Total properties")
    precio_m2_promedio: Optional[float] = Field(
        None, description="Average price per m2"
    )


class MunicipalitiesResponse(BaseSchema):
    """Response schema for municipalities list."""

    provincia: str = Field(..., description="Province name")
    municipios: List[MunicipalityStats] = Field(
        ..., description="List of municipalities with stats"
    )


class SectorStats(BaseSchema):
    """Schema for sector statistics."""

    nombre: str = Field(..., description="Sector name")
    total_propiedades: int = Field(..., description="Total properties")
    precio_m2_promedio: Optional[float] = Field(
        None, description="Average price per m2"
    )


class SectorsResponse(BaseSchema):
    """Response schema for sectors list."""

    provincia: str = Field(..., description="Province name")
    municipio: str = Field(..., description="Municipality name")
    sectores: List[SectorStats] = Field(..., description="List of sectors with stats")


# Unified Property Analysis
class PropertyAnalysisRequest(BaseSchema):
    """Request schema for unified property investment analysis."""

    property_id: str = Field(..., description="Property UUID")


class DataQuality(BaseSchema):
    """Data quality metrics for the analysis."""

    location_matched: bool = Field(
        ..., description="Whether location was matched in historical data"
    )
    location_resolved: str = Field(..., description="Final location used for analysis")
    historical_records: int = Field(
        ..., description="Number of historical records found"
    )
    confidence_score: float = Field(
        ..., ge=0, le=1, description="Overall confidence in analysis"
    )
    geographic_level: Optional[str] = Field(
        None,
        description="Geographic level used for analysis: sector, municipio, provincia, or nacional",
    )
    confidence_category: Optional[Dict[str, Any]] = Field(
        None,
        description="Confidence category with level, label, description, and color",
    )
    data_points_used: Optional[int] = Field(
        None, description="Number of comparable properties used in analysis"
    )


class PropertyAnalysisResponse(BaseSchema):
    """Unified response with all investment analytics for a property."""

    property_id: str = Field(..., description="Property UUID")

    # Valuation
    valuation: Optional[ValuationResponse] = Field(
        None, description="Property valuation estimate"
    )

    # Appreciation history
    appreciation: Optional[AppreciationResponse] = Field(
        None, description="Zone appreciation history"
    )

    # ROI projection
    roi: Optional[ROIResponse] = Field(None, description="ROI projection")

    # Comparable properties
    comparables: Optional[ComparablesResponse] = Field(
        None, description="Comparable properties"
    )

    # Zone metrics
    zone_metrics: Optional[ZoneMetricsResponse] = Field(
        None, description="Zone market metrics"
    )

    # Data quality info
    data_quality: DataQuality = Field(..., description="Data quality metrics")

    # Errors (if any partial failures)
    errors: Dict[str, str] = Field(
        default_factory=dict, description="Partial errors by metric"
    )

    # Cache information (only present when served from cache)
    cache_info: Optional[Dict[str, Any]] = Field(
        None,
        alias="_cache_info",
        description="Cache metadata when response is served from cache",
    )
