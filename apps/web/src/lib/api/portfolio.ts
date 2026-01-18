/**
 * Portfolio Tracker API client
 * Connects to /api/v1/portfolio endpoints for user property portfolio management
 */

import { authFetch } from './client'

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1'

// ============================================================================
// Types
// ============================================================================

/**
 * Property purpose categories
 */
export type PropertyPurpose = 'primary_residence' | 'investment' | 'vacation' | 'mixed_use'

/**
 * Supported currencies
 */
export type Currency = 'DOP' | 'USD'

/**
 * Calculated investment metrics for a portfolio property
 */
export interface PortfolioMetrics {
  /** Appreciation percentage since purchase */
  appreciation_pct: number
  /** Absolute appreciation value in purchase currency */
  appreciation_absolute: number
  /** Annualized return on investment percentage */
  annual_roi: number
  /** Capitalization rate (net operating income / property value) */
  cap_rate?: number
  /** Cash-on-cash return (annual cash flow / total cash invested) */
  cash_on_cash_return?: number
  /** Monthly net cash flow from rental income minus expenses */
  monthly_cash_flow?: number
  /** Years to recover initial investment from cash flow */
  payback_years?: number
  /** Price per square meter of the property */
  price_per_m2?: number
  /** Average price per m2 in the zone for comparison */
  zone_avg_price_m2?: number
  /** Projected value in 3 years */
  value_3yr_projection?: number
  /** Projected value in 5 years */
  value_5yr_projection?: number
  /** Projected value in 10 years */
  value_10yr_projection?: number
  /** Comparison vs CDT (certificate of deposit) returns over 5 years */
  vs_cdt_5yr?: number
  /** Comparison vs S&P 500 returns over 5 years */
  vs_sp500_5yr?: number
  /** Comparison vs inflation over 5 years */
  vs_inflation_5yr?: number
  /** When metrics were last calculated */
  updated_at: string
}

/**
 * Full property data with all details and metrics
 */
export interface PortfolioProperty {
  /** Unique property identifier */
  id: string
  /** Owner user identifier */
  user_id: string
  /** Property display name */
  name: string
  /** Type of property (casa, apartamento, terreno, etc.) */
  property_type: string
  /** Province where property is located */
  province: string
  /** Property purpose category */
  purpose: PropertyPurpose
  /** City or municipality */
  city?: string
  /** Neighborhood or sector */
  sector?: string
  /** Full street address */
  address?: string
  /** Latitude coordinate */
  latitude?: number
  /** Longitude coordinate */
  longitude?: number
  /** Original purchase price */
  purchase_price: number
  /** Closing costs (taxes, fees, legal, etc.) */
  closing_costs: number
  /** Currency used for purchase */
  purchase_currency: Currency
  /** Date of purchase (ISO format) */
  purchase_date: string
  /** Total area in square meters */
  area_m2?: number
  /** Number of bedrooms */
  bedrooms?: number
  /** Number of bathrooms */
  bathrooms?: number
  /** Number of parking spots */
  parking_spots?: number
  /** Year the property was built */
  year_built?: number
  /** Whether property is currently rented */
  is_rented: boolean
  /** Monthly rental income */
  monthly_rent: number
  /** Occupancy rate percentage (0-100) */
  occupancy_rate: number
  /** Monthly operating expenses */
  monthly_expenses: number
  /** Annual property tax */
  property_tax_annual?: number
  /** Annual insurance cost */
  insurance_annual?: number
  /** Monthly HOA/condo fees */
  hoa_monthly?: number
  /** Currency used for rental income */
  rent_currency: Currency
  /** Current estimated market value */
  current_estimated_value?: number
  /** Date of last valuation (ISO format) */
  last_valuation_date?: string
  /** Source of valuation (manual, automated, appraisal) */
  valuation_source?: string
  /** Calculated investment metrics */
  metrics?: PortfolioMetrics
  /** Additional notes about the property */
  notes?: string
  /** Whether property is active in portfolio */
  is_active: boolean
  /** Record creation timestamp */
  created_at: string
  /** Record last update timestamp */
  updated_at: string
}

/**
 * Simplified portfolio property for list views
 * Matches backend PortfolioPropertyListItem schema
 */
export interface PortfolioPropertyListItem {
  id: string
  name: string
  property_type: string
  purpose: PropertyPurpose
  province: string
  city?: string
  purchase_price: number
  purchase_currency: Currency
  current_estimated_value?: number
  appreciation_pct?: number
  appreciation_absolute?: number
  is_rented: boolean
  monthly_cash_flow?: number
  rent_currency?: Currency // Note: Backend might not send this in list item yet, need to check service
  created_at: string
  updated_at: string
}

/**
 * Aggregated portfolio summary with all properties and totals
 */
export interface PortfolioSummary {
  /** Total number of properties in portfolio */
  total_properties: number
  /** Number of properties currently rented */
  properties_rented: number
  /** Total amount invested (purchase + closing costs) */
  total_invested: number
  /** Total current market value of all properties */
  total_current_value: number
  /** Total appreciation in absolute terms */
  total_appreciation: number
  /** Total appreciation as percentage */
  total_appreciation_pct: number
  /** Average annual ROI across portfolio */
  avg_annual_roi: number
  /** Total monthly cash flow from all properties */
  total_monthly_cash_flow?: number
  /** Currency used for summary calculations */
  summary_currency?: string
  /** List of all portfolio properties with details */
  properties: PortfolioPropertyListItem[]
  /** Total portfolio value projection in 3 years */
  value_3yr_projection?: number
  /** Total portfolio value projection in 5 years */
  value_5yr_projection?: number
  /** Total portfolio value projection in 10 years */
  value_10yr_projection?: number
  /** The appreciation rate used for projections (percentage) */
  projection_rate_used?: number
}

/**
 * Input for creating a new portfolio property
 */
export interface CreatePortfolioPropertyInput {
  name: string
  property_type: string
  province: string
  purpose: PropertyPurpose
  city?: string
  sector?: string
  address?: string
  latitude?: number
  longitude?: number
  purchase_price: number
  closing_costs?: number
  purchase_currency: Currency
  purchase_date: string
  area_m2?: number
  bedrooms?: number
  bathrooms?: number
  parking_spots?: number
  year_built?: number
  is_rented?: boolean
  monthly_rent?: number
  occupancy_rate?: number
  monthly_expenses?: number
  property_tax_annual?: number
  insurance_annual?: number
  hoa_monthly?: number
  rent_currency?: Currency
  current_estimated_value?: number
  last_valuation_date?: string
  valuation_source?: string
  notes?: string
}

/**
 * Input for updating an existing portfolio property
 * All fields are optional to allow partial updates
 */
export interface UpdatePortfolioPropertyInput {
  name?: string
  property_type?: string
  province?: string
  purpose?: PropertyPurpose
  city?: string
  sector?: string
  address?: string
  latitude?: number
  longitude?: number
  purchase_price?: number
  closing_costs?: number
  purchase_currency?: Currency
  purchase_date?: string
  area_m2?: number
  bedrooms?: number
  bathrooms?: number
  parking_spots?: number
  year_built?: number
  is_rented?: boolean
  monthly_rent?: number
  occupancy_rate?: number
  monthly_expenses?: number
  property_tax_annual?: number
  insurance_annual?: number
  hoa_monthly?: number
  rent_currency?: Currency
  current_estimated_value?: number
  last_valuation_date?: string
  valuation_source?: string
  notes?: string
  is_active?: boolean
}

// ============================================================================
// API Functions
// ============================================================================

/**
 * Fetch portfolio summary with all properties and aggregated metrics
 */
export async function fetchPortfolioSummary(): Promise<PortfolioSummary> {
  const response = await authFetch(`${API_BASE_URL}/portfolio/`)

  if (!response.ok) {
    const error = await response.json().catch(() => ({}))
    throw new Error(error.detail || `HTTP error! status: ${response.status}`)
  }

  return response.json()
}

/**
 * Fetch a single portfolio property by ID
 */
export async function fetchPortfolioProperty(id: string): Promise<PortfolioProperty> {
  const response = await authFetch(`${API_BASE_URL}/portfolio/properties/${encodeURIComponent(id)}`)

  if (!response.ok) {
    const error = await response.json().catch(() => ({}))
    throw new Error(error.detail || `HTTP error! status: ${response.status}`)
  }

  return response.json()
}

/**
 * Create a new portfolio property
 */
export async function createPortfolioProperty(
  data: CreatePortfolioPropertyInput
): Promise<PortfolioProperty> {
  console.log('Creating portfolio property with data:', JSON.stringify(data, null, 2))

  const response = await authFetch(`${API_BASE_URL}/portfolio/properties`, {
    method: 'POST',
    body: JSON.stringify(data),
  })

  if (!response.ok) {
    const error = await response.json().catch(() => ({}))
    console.error('Portfolio API error:', JSON.stringify(error, null, 2))
    throw new Error(error.detail || `HTTP error! status: ${response.status}`)
  }

  return response.json()
}

/**
 * Update an existing portfolio property
 */
export async function updatePortfolioProperty(
  id: string,
  data: UpdatePortfolioPropertyInput
): Promise<PortfolioProperty> {
  const response = await authFetch(
    `${API_BASE_URL}/portfolio/properties/${encodeURIComponent(id)}`,
    {
      method: 'PUT',
      body: JSON.stringify(data),
    }
  )

  if (!response.ok) {
    const error = await response.json().catch(() => ({}))
    throw new Error(error.detail || `HTTP error! status: ${response.status}`)
  }

  return response.json()
}

/**
 * Delete a portfolio property
 */
export async function deletePortfolioProperty(id: string): Promise<void> {
  const response = await authFetch(
    `${API_BASE_URL}/portfolio/properties/${encodeURIComponent(id)}`,
    {
      method: 'DELETE',
    }
  )

  if (!response.ok) {
    const error = await response.json().catch(() => ({}))
    throw new Error(error.detail || `HTTP error! status: ${response.status}`)
  }
}

/**
 * Refresh investment metrics for a property
 * Triggers recalculation of appreciation, ROI, projections, etc.
 */
export async function refreshPropertyMetrics(id: string): Promise<PortfolioProperty> {
  const response = await authFetch(
    `${API_BASE_URL}/portfolio/properties/${encodeURIComponent(id)}/refresh-metrics`,
    {
      method: 'POST',
    }
  )

  if (!response.ok) {
    const error = await response.json().catch(() => ({}))
    throw new Error(error.detail || `HTTP error! status: ${response.status}`)
  }

  return response.json()
}
