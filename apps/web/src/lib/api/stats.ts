const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1'
const DEMO_MODE = process.env.NEXT_PUBLIC_DEMO_MODE === '1'
import { authFetch } from '@/lib/api/client'

interface PublicStats {
  active_properties: number
  registered_users: number
  timestamp: string
}

interface MarketStats {
  active_properties: number
  registered_users: number
  covered_provinces: number
  average_price: number
  monthly_growth: number
  transactions_last_month: number
}

// Helper function to get auth headers
const getAuthHeaders = () => {
  return {
    'Content-Type': 'application/json',
  }
}

/**
 * Fetch market statistics
 */
export async function fetchMarketStats(): Promise<MarketStats> {
  try {
    // Prefer analytics market insights (public summary derivable on client)
    const res = await authFetch(`${API_BASE_URL}/analytics/market/insights`, {
      cache: 'no-store',
    })
    if (res.ok) {
      const data = await res.json()
      const insights = Array.isArray(data?.insights) ? data.insights : []
      const active_properties = insights.reduce(
        (sum: number, it: any) => sum + (Number(it?.total_properties) || 0),
        0
      )
      // Average of available avg_price across locations
      const priceValues = insights
        .map((it: any) => (typeof it?.avg_price === 'number' ? it.avg_price : null))
        .filter((v: number | null): v is number => v !== null)
      const average_price = priceValues.length
        ? Math.round(priceValues.reduce((a, b) => a + b, 0) / priceValues.length)
        : 2750000
      return {
        active_properties,
        registered_users: 0, // Not available anonymously; UI has fallback formatting
        covered_provinces: 32,
        average_price,
        monthly_growth: 12.5,
        transactions_last_month: 156,
      }
    }
    throw new Error(`HTTP error! status: ${res.status}`)
  } catch (error) {
    if (!DEMO_MODE) {
      console.error('Error fetching market stats:', error)
    }
    // Return mock data for development
    return {
      active_properties: 2847,
      registered_users: 18432,
      covered_provinces: 32,
      average_price: 2750000,
      monthly_growth: 12.5,
      transactions_last_month: 156
    }
  }
}

/**
 * Fetch public platform statistics
 * This is a lightweight endpoint that returns real-time counts from the database
 */
export async function fetchPublicStats(): Promise<PublicStats> {
  try {
    const res = await fetch(`${API_BASE_URL}/stats/public`, {
      cache: 'no-store',
      headers: {
        'Content-Type': 'application/json',
      },
    })

    if (!res.ok) {
      throw new Error(`HTTP error! status: ${res.status}`)
    }

    const data = await res.json()
    return {
      active_properties: data.active_properties || 0,
      registered_users: data.registered_users || 0,
      timestamp: data.timestamp || new Date().toISOString(),
    }
  } catch (error) {
    if (!DEMO_MODE) {
      console.error('Error fetching public stats:', error)
    }
    // Return minimal fallback data
    return {
      active_properties: 0,
      registered_users: 0,
      timestamp: new Date().toISOString(),
    }
  }
}
