/**
 * Investment Analytics API client
 * Connects to /api/v1/investment endpoints for property valuation and market insights
 */

import { authFetch, buildQuery } from './client'

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1'

// Types
export interface ValuationRequest {
  provincia: string
  municipio: string
  sector?: string
  tipo_inmueble: string
  area_m2: number
  zona?: string
}

export interface ValuationResponse {
  valor_estimado: number
  precio_por_m2: number
  moneda: string
  confianza: number
  comparables_usados: number
  nivel_geografico: string
  fecha_calculo: string
}

export interface ROIRequest {
  valor_compra: number
  provincia: string
  municipio: string
  sector?: string
  horizonte_anos?: number
}

export interface ROIResponse {
  valor_compra: number
  valor_proyectado: number
  roi_total: number
  roi_anualizado: number
  apreciacion_historica_usada: number
  horizonte_anos: number
  moneda: string
  disclaimer: string
}

export interface YearlyAppreciation {
  year: number
  precio_por_m2: number
  transacciones: number
  variacion: number | null
}

export interface AppreciationResponse {
  provincia: string
  municipio?: string
  sector?: string
  apreciacion_anual_promedio: number
  tendencia: string
  anos_analizados: number
  historico: YearlyAppreciation[]
}

export interface ComparableProperty {
  fecha_registro: string | null
  sector: string | null
  tipo_inmueble: string | null
  tipo_vivienda: string | null
  zona: string | null
  area_total: number | null
  area_construccion: number | null
  valor_total: number | null
  precio_por_m2: number | null
}

export interface ComparablesResponse {
  total_encontrados: number
  comparables: ComparableProperty[]
}

export interface ZoneMetrics {
  zona: string
  total_propiedades: number
  precio_promedio: number | null
  precio_por_m2_promedio: number | null
  precio_minimo: number | null
  precio_maximo: number | null
  distribucion_tipo: Record<string, number>
  ultima_actualizacion: string | null
}

export interface ZoneRankingEntry {
  provincia: string
  municipio: string
  total_propiedades: number
  precio_m2_promedio: number | null
  apreciacion_anual: number | null
}

export interface ZoneRankingResponse {
  criterio: string
  ranking: ZoneRankingEntry[]
}

export interface ProvinceStats {
  nombre: string
  total_propiedades: number
  precio_m2_promedio: number | null
}

export interface MunicipalityStats {
  nombre: string
  total_propiedades: number
  precio_m2_promedio: number | null
}

export interface SectorStats {
  nombre: string
  total_propiedades: number
  precio_m2_promedio: number | null
}

// API Functions

/**
 * Estimate property value based on location and characteristics
 */
export async function estimatePropertyValue(request: ValuationRequest): Promise<ValuationResponse> {
  const response = await authFetch(`${API_BASE_URL}/investment/valuation`, {
    method: 'POST',
    body: JSON.stringify(request),
  })

  if (!response.ok) {
    const error = await response.json().catch(() => ({}))
    throw new Error(error.detail || `HTTP error! status: ${response.status}`)
  }

  return response.json()
}

/**
 * Get historical appreciation for a zone
 */
export async function getZoneAppreciation(
  provincia: string,
  municipio?: string,
  sector?: string,
  years: number = 5
): Promise<AppreciationResponse> {
  const query = buildQuery({ municipio, sector, years })
  const url = `${API_BASE_URL}/investment/zones/${encodeURIComponent(provincia)}/appreciation${query ? `?${query}` : ''}`

  const response = await authFetch(url)

  if (!response.ok) {
    const error = await response.json().catch(() => ({}))
    throw new Error(error.detail || `HTTP error! status: ${response.status}`)
  }

  return response.json()
}

/**
 * Calculate projected ROI for an investment
 */
export async function calculateROI(request: ROIRequest): Promise<ROIResponse> {
  const response = await authFetch(`${API_BASE_URL}/investment/roi`, {
    method: 'POST',
    body: JSON.stringify(request),
  })

  if (!response.ok) {
    const error = await response.json().catch(() => ({}))
    throw new Error(error.detail || `HTTP error! status: ${response.status}`)
  }

  return response.json()
}

/**
 * Find comparable properties
 */
export async function getComparables(
  provincia: string,
  municipio: string,
  tipo_inmueble: string,
  area_m2: number,
  sector?: string,
  limit: number = 10
): Promise<ComparablesResponse> {
  const query = buildQuery({ provincia, municipio, tipo_inmueble, area_m2, sector, limit })
  const response = await authFetch(`${API_BASE_URL}/investment/comparables?${query}`)

  if (!response.ok) {
    const error = await response.json().catch(() => ({}))
    throw new Error(error.detail || `HTTP error! status: ${response.status}`)
  }

  return response.json()
}

/**
 * Get market metrics for a zone
 */
export async function getZoneMetrics(
  provincia: string,
  municipio?: string,
  sector?: string
): Promise<ZoneMetrics> {
  const query = buildQuery({ municipio, sector })
  const url = `${API_BASE_URL}/investment/zones/${encodeURIComponent(provincia)}/metrics${query ? `?${query}` : ''}`

  const response = await authFetch(url)

  if (!response.ok) {
    const error = await response.json().catch(() => ({}))
    throw new Error(error.detail || `HTTP error! status: ${response.status}`)
  }

  return response.json()
}

/**
 * Get zones ranking by criteria
 */
export async function getZonesRanking(
  ordenPor: 'apreciacion' | 'volumen' | 'precio_m2' = 'apreciacion',
  limit: number = 20
): Promise<ZoneRankingResponse> {
  const query = buildQuery({ orden_por: ordenPor, limit })
  const response = await authFetch(`${API_BASE_URL}/investment/zones/ranking?${query}`)

  if (!response.ok) {
    const error = await response.json().catch(() => ({}))
    throw new Error(error.detail || `HTTP error! status: ${response.status}`)
  }

  return response.json()
}

/**
 * Get list of provinces with stats
 */
export async function getProvinces(): Promise<{ provincias: ProvinceStats[] }> {
  const response = await authFetch(`${API_BASE_URL}/investment/geography/provinces`)

  if (!response.ok) {
    throw new Error(`HTTP error! status: ${response.status}`)
  }

  return response.json()
}

/**
 * Get municipalities for a province
 */
export async function getMunicipalities(
  provincia: string
): Promise<{ provincia: string; municipios: MunicipalityStats[] }> {
  const response = await authFetch(
    `${API_BASE_URL}/investment/geography/municipalities/${encodeURIComponent(provincia)}`
  )

  if (!response.ok) {
    throw new Error(`HTTP error! status: ${response.status}`)
  }

  return response.json()
}

/**
 * Get sectors for a municipality
 */
export async function getSectors(
  provincia: string,
  municipio: string
): Promise<{ provincia: string; municipio: string; sectores: SectorStats[] }> {
  const response = await authFetch(
    `${API_BASE_URL}/investment/geography/sectors/${encodeURIComponent(provincia)}/${encodeURIComponent(municipio)}`
  )

  if (!response.ok) {
    throw new Error(`HTTP error! status: ${response.status}`)
  }

  return response.json()
}

// Helper to map property types from frontend to backend
export function mapPropertyType(propertyType: string): string {
  const mapping: Record<string, string> = {
    casa: 'Vivienda',
    apartamento: 'Vivienda',
    penthouse: 'Vivienda',
    villa: 'Vivienda',
    terreno: 'Solar',
    solar: 'Solar',
    local: 'Local Comercial',
    oficina: 'Local Comercial',
    comercial: 'Local Comercial',
  }
  return mapping[propertyType.toLowerCase()] || 'Vivienda'
}

// Known sectors in Distrito Nacional (capital city neighborhoods)
const DISTRITO_NACIONAL_SECTORS = new Set([
  'bella vista', 'piantini', 'naco', 'evaristo morales', 'gazcue',
  'la esperilla', 'serrallés', 'paraíso', 'ensanche quisqueya',
  'ensanche julieta', 'los prados', 'la julia', 'los cacicazgos',
  'arroyo hondo', 'zona universitaria', 'ciudad nueva', 'ciudad colonial',
  'zona colonial', 'villa juana', 'san carlos', 'mirador sur',
  'mirador norte', 'los rios', 'el millon', 'renacimiento',
])

// Helper to map province names to match dwh.registro_propiedades_inmuebles data
export function normalizeProvince(province: string, sector?: string): string {
  const normalized = province.toLowerCase().trim()
  const normalizedSector = sector?.toLowerCase().trim()

  // If sector is a known Distrito Nacional neighborhood, return that
  if (normalizedSector && DISTRITO_NACIONAL_SECTORS.has(normalizedSector)) {
    return 'DISTRITO NACIONAL'
  }

  // "Santo Domingo Centro" typically refers to Distrito Nacional (the capital)
  if (normalized === 'santo domingo centro') {
    return 'DISTRITO NACIONAL'
  }

  // Direct mappings for exact matches
  const mapping: Record<string, string> = {
    'distrito nacional': 'DISTRITO NACIONAL',
    'santo domingo': 'SANTO DOMINGO',
    'santo domingo este': 'SANTO DOMINGO',
    'santo domingo oeste': 'SANTO DOMINGO',
    'santo domingo norte': 'SANTO DOMINGO',
    santiago: 'SANTIAGO DE LOS CABALLEROS',
    'santiago de los caballeros': 'SANTIAGO DE LOS CABALLEROS',
    'la altagracia': 'ALTAGRACIA',
    altagracia: 'ALTAGRACIA',
    'la romana': 'LA ROMANA',
    'puerto plata': 'PUERTO PLATA',
    'la vega': 'LA VEGA',
    samana: 'SAMANA',
    samaná: 'SAMANA',
    'san pedro de macoris': 'SAN PEDRO DE MACORIS',
    'san pedro de macorís': 'SAN PEDRO DE MACORIS',
    'san cristobal': 'SAN CRISTOBAL',
    'san cristóbal': 'SAN CRISTOBAL',
    duarte: 'DUARTE',
    espaillat: 'ESPAILLAT',
    peravia: 'PERAVIA',
    'monseñor nouel': 'MONSEÑOR NOUEL',
    'maria trinidad sanchez': 'MARIA TRINIDAD SANCHEZ',
    'maría trinidad sánchez': 'MARIA TRINIDAD SANCHEZ',
  }

  // Try exact match first
  if (mapping[normalized]) {
    return mapping[normalized]
  }

  // Try partial match for "Santo Domingo" variants
  if (normalized.includes('santo domingo')) {
    return 'SANTO DOMINGO'
  }

  // Try partial match for "Santiago" variants
  if (normalized.includes('santiago')) {
    return 'SANTIAGO DE LOS CABALLEROS'
  }

  return province.toUpperCase()
}

// Helper to extract and normalize municipality from city/province
export function normalizeMunicipality(city: string | undefined, province: string): string {
  if (!city) return normalizeProvince(province)

  const normalized = city.toLowerCase().trim()

  // Common municipality mappings for Santo Domingo province
  const municipalityMapping: Record<string, string> = {
    'santo domingo centro': 'SANTO DOMINGO ESTE', // Centro is typically in Este
    'santo domingo este': 'SANTO DOMINGO ESTE',
    'santo domingo oeste': 'SANTO DOMINGO OESTE',
    'santo domingo norte': 'SANTO DOMINGO NORTE',
    'boca chica': 'BOCA CHICA',
    'los alcarrizos': 'LOS ALCARRIZOS (DM)',
    'la victoria': 'LA VICTORIA (DM)',
    'pedro brand': 'PEDRO BRAND (DM)',
  }

  if (municipalityMapping[normalized]) {
    return municipalityMapping[normalized]
  }

  // If no match, return as uppercase
  return city.toUpperCase()
}

// Unified Analysis Types
export interface ConfidenceCategory {
  level: 'alta' | 'media' | 'baja' | 'muy_baja'
  label: string
  description: string
  color: 'green' | 'yellow' | 'orange' | 'red'
}

export interface DataQuality {
  location_matched: boolean
  location_resolved: string
  historical_records: number
  confidence_score: number
  geographic_level?: 'sector' | 'municipio' | 'provincia' | 'nacional'
  confidence_category?: ConfidenceCategory
  data_points_used?: number
}

export interface PropertyAnalysisResponse {
  property_id: string
  valuation: ValuationResponse | null
  appreciation: AppreciationResponse | null
  roi: ROIResponse | null
  comparables: ComparablesResponse | null
  zone_metrics: ZoneMetrics | null
  data_quality: DataQuality
  errors: Record<string, string>
}

/**
 * Unified property investment analysis
 * Single API call that returns all investment metrics for a property
 */
export async function analyzeProperty(propertyId: string): Promise<PropertyAnalysisResponse> {
  const response = await authFetch(`${API_BASE_URL}/investment/analyze/${propertyId}`)

  if (!response.ok) {
    const error = await response.json().catch(() => ({}))
    throw new Error(error.message || error.detail || `HTTP error! status: ${response.status}`)
  }

  return response.json()
}
