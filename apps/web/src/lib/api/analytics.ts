const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1'
import { authFetch } from '@/lib/api/client'

// Types based on the backend schemas
export interface PropertyPerformanceMetrics {
  total_views: number
  unique_views: number
  tour_requests: number
  contact_requests: number
  favorites_added: number
  shares: number
  conversion_rate: number
  avg_view_duration: number
}

export interface DailyTrend {
  date: string
  views: number
  unique_views: number
  tour_requests: number
  conversion_rate: number
}

export interface GeographicData {
  top_countries: Record<string, number>
  top_cities: Record<string, number>
}

export interface PropertyPerformanceResponse {
  property_id: string
  period: Record<string, string>
  metrics: PropertyPerformanceMetrics
  daily_trends: DailyTrend[]
  geographic_data: GeographicData
}

export interface UserEngagementMetrics {
  total_sessions: number
  avg_session_duration: number
  avg_pages_per_session: number
  total_properties_viewed: number
  unique_properties_viewed: number
  total_searches: number
  total_tours_requested: number
  total_messages_sent: number
}

export interface ActivityTimelineItem {
  event_type: string
  event_name: string
  timestamp: string
  property_id?: string
  page_url?: string
  device_type?: string
}

export interface BehavioralPatterns {
  primary_device?: string
  device_usage: Record<string, number>
  most_active_hour?: number
  most_active_day?: number
  preferred_property_types: string[]
  avg_price_range: Record<string, number>
}

export interface UserEngagementResponse {
  user_id: string
  period_days: number
  summary: UserEngagementMetrics
  activity_timeline: ActivityTimelineItem[]
  behavioral_patterns: BehavioralPatterns
}

export interface MarketInsight {
  location: string
  location_type: string
  total_properties: number
  new_properties: number
  avg_price?: number
  median_price?: number
  price_per_sqm_avg?: number
  total_views: number
  views_per_property?: number
  time_on_market_avg?: number
  price_trend?: number
  activity_trend?: number
  property_type_distribution: Record<string, number>
}

export interface MarketInsightsResponse {
  period: Record<string, string>
  insights: MarketInsight[]
}

export interface PropertyComparison {
  property_id: string
  title: string
  price?: number
  views: number
  tour_requests: number
  conversion_rate: number
  days_on_market?: number
  performance_score: number
}

export interface PropertyComparisonResponse {
  target_property: PropertyComparison
  similar_properties: PropertyComparison[]
  market_averages: Record<string, number>
}

export interface AnalyticsExportRequest {
  export_type: 'property_performance' | 'user_engagement' | 'market_insights' | 'search_analytics'
  start_date: string
  end_date: string
  format: 'csv' | 'excel' | 'json'
  filters?: Record<string, any>
}

export interface AnalyticsExportResponse {
  export_id: string
  status: string
  download_url?: string
  created_at: string
  expires_at?: string
}

export interface DashboardSummary {
  total_properties?: number
  total_views?: number
  total_tours?: number
  conversion_rate?: number
  recent_activity?: ActivityTimelineItem[]
  top_performing_properties?: PropertyComparison[]
  market_trends?: Record<string, number>
}

// Helper function to get auth headers
const baseHeaders = { 'Content-Type': 'application/json' }

/**
 * Get property performance metrics
 */
export async function getPropertyPerformance(
  propertyId: string,
  startDate?: string,
  endDate?: string
): Promise<PropertyPerformanceResponse> {
  try {
    const params = new URLSearchParams()
    if (startDate) params.append('start_date', startDate)
    if (endDate) params.append('end_date', endDate)
    
    const response = await authFetch(`${API_BASE_URL}/analytics/properties/${propertyId}/performance?${params}`)
    
    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`)
    }
    
    return await response.json()
  } catch (error) {
    console.error('Error fetching property performance:', error)
    // Return mock data for development
    return getMockPropertyPerformance(propertyId)
  }
}

/**
 * Get user engagement analytics
 */
export async function getUserEngagement(
  userId: string,
  days: number = 30
): Promise<UserEngagementResponse> {
  try {
    const response = await authFetch(`${API_BASE_URL}/analytics/users/${userId}/engagement?days=${days}`)
    
    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`)
    }
    
    return await response.json()
  } catch (error) {
    console.error('Error fetching user engagement:', error)
    // Return mock data for development
    return getMockUserEngagement(userId, days)
  }
}

/**
 * Get market insights
 */
export async function getMarketInsights(
  location?: string,
  locationType: string = 'city',
  startDate?: string,
  endDate?: string
): Promise<MarketInsightsResponse> {
  try {
    const params = new URLSearchParams()
    if (location) params.append('location', location)
    params.append('location_type', locationType)
    if (startDate) params.append('start_date', startDate)
    if (endDate) params.append('end_date', endDate)
    
    const response = await authFetch(`${API_BASE_URL}/analytics/market/insights?${params}`)
    
    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`)
    }
    
    return await response.json()
  } catch (error) {
    console.error('Error fetching market insights:', error)
    // Return mock data for development
    return getMockMarketInsights()
  }
}

/**
 * Compare property performance
 */
export async function comparePropertyPerformance(
  propertyId: string,
  comparisonCriteria: string = 'location_price',
  limit: number = 5
): Promise<PropertyComparisonResponse> {
  try {
    const params = new URLSearchParams({
      comparison_criteria: comparisonCriteria,
      limit: limit.toString()
    })
    
    const response = await authFetch(`${API_BASE_URL}/analytics/properties/${propertyId}/comparison?${params}`)
    
    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`)
    }
    
    return await response.json()
  } catch (error) {
    console.error('Error comparing property performance:', error)
    // Return mock data for development
    return getMockPropertyComparison(propertyId)
  }
}

/**
 * Export analytics data
 */
export async function exportAnalyticsData(
  exportRequest: AnalyticsExportRequest
): Promise<AnalyticsExportResponse> {
  try {
    const response = await authFetch(`${API_BASE_URL}/analytics/export`, {
      method: 'POST',
      headers: baseHeaders,
      body: JSON.stringify(exportRequest)
    })
    
    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`)
    }
    
    return await response.json()
  } catch (error) {
    console.error('Error exporting analytics data:', error)
    throw error
  }
}

/**
 * Get export status
 */
export async function getExportStatus(exportId: string): Promise<AnalyticsExportResponse> {
  try {
    const response = await authFetch(`${API_BASE_URL}/analytics/export/${exportId}/status`)
    
    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`)
    }
    
    return await response.json()
  } catch (error) {
    console.error('Error getting export status:', error)
    throw error
  }
}

/**
 * Download export file
 */
export async function downloadExport(exportId: string): Promise<Blob> {
  try {
    const response = await authFetch(`${API_BASE_URL}/analytics/export/${exportId}/download`)
    
    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`)
    }
    
    return await response.blob()
  } catch (error) {
    console.error('Error downloading export:', error)
    throw error
  }
}

/**
 * Get dashboard summary
 */
export async function getDashboardSummary(): Promise<DashboardSummary> {
  try {
    const response = await authFetch(`${API_BASE_URL}/analytics/dashboard/summary`)
    
    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`)
    }
    
    return await response.json()
  } catch (error) {
    console.error('Error fetching dashboard summary:', error)
    // Return mock data for development
    return getMockDashboardSummary()
  }
}

// Mock data functions for development
function getMockPropertyPerformance(propertyId: string): PropertyPerformanceResponse {
  return {
    property_id: propertyId,
    period: { start: '2024-01-01', end: '2024-01-31' },
    metrics: {
      total_views: 1250,
      unique_views: 890,
      tour_requests: 45,
      contact_requests: 32,
      favorites_added: 78,
      shares: 23,
      conversion_rate: 3.6,
      avg_view_duration: 180
    },
    daily_trends: [
      { date: '2024-01-01', views: 45, unique_views: 32, tour_requests: 2, conversion_rate: 4.4 },
      { date: '2024-01-02', views: 52, unique_views: 38, tour_requests: 1, conversion_rate: 1.9 },
      { date: '2024-01-03', views: 38, unique_views: 28, tour_requests: 3, conversion_rate: 7.9 },
      { date: '2024-01-04', views: 61, unique_views: 45, tour_requests: 2, conversion_rate: 3.3 },
      { date: '2024-01-05', views: 43, unique_views: 31, tour_requests: 1, conversion_rate: 2.3 }
    ],
    geographic_data: {
      top_countries: { 'DO': 1100, 'US': 85, 'CA': 35, 'ES': 30 },
      top_cities: { 'Santo Domingo': 650, 'Santiago': 280, 'Puerto Plata': 120, 'La Romana': 90 }
    }
  }
}

function getMockUserEngagement(userId: string, days: number): UserEngagementResponse {
  return {
    user_id: userId,
    period_days: days,
    summary: {
      total_sessions: 24,
      avg_session_duration: 420,
      avg_pages_per_session: 5.2,
      total_properties_viewed: 156,
      unique_properties_viewed: 89,
      total_searches: 32,
      total_tours_requested: 8,
      total_messages_sent: 15
    },
    activity_timeline: [
      {
        event_type: 'property_view',
        event_name: 'Property Viewed',
        timestamp: new Date(Date.now() - 3600000).toISOString(),
        property_id: 'prop-1',
        device_type: 'mobile'
      },
      {
        event_type: 'tour_request',
        event_name: 'Tour Requested',
        timestamp: new Date(Date.now() - 7200000).toISOString(),
        property_id: 'prop-2',
        device_type: 'desktop'
      }
    ],
    behavioral_patterns: {
      primary_device: 'mobile',
      device_usage: { mobile: 65, desktop: 30, tablet: 5 },
      most_active_hour: 19,
      most_active_day: 6,
      preferred_property_types: ['apartment', 'house'],
      avg_price_range: { min: 150000, max: 350000 }
    }
  }
}

function getMockMarketInsights(): MarketInsightsResponse {
  return {
    period: { start: '2024-01-01', end: '2024-01-31' },
    insights: [
      {
        location: 'Santo Domingo',
        location_type: 'city',
        total_properties: 1250,
        new_properties: 85,
        avg_price: 285000,
        median_price: 245000,
        price_per_sqm_avg: 2850,
        total_views: 45000,
        views_per_property: 36,
        time_on_market_avg: 45,
        price_trend: 2.5,
        activity_trend: 8.3,
        property_type_distribution: { apartment: 60, house: 30, commercial: 10 }
      },
      {
        location: 'Santiago',
        location_type: 'city',
        total_properties: 680,
        new_properties: 42,
        avg_price: 195000,
        median_price: 175000,
        price_per_sqm_avg: 1950,
        total_views: 18500,
        views_per_property: 27,
        time_on_market_avg: 52,
        price_trend: 1.8,
        activity_trend: 5.2,
        property_type_distribution: { apartment: 45, house: 45, commercial: 10 }
      }
    ]
  }
}

function getMockPropertyComparison(propertyId: string): PropertyComparisonResponse {
  return {
    target_property: {
      property_id: propertyId,
      title: 'Hermosa Casa en Piantini',
      price: 350000,
      views: 1250,
      tour_requests: 45,
      conversion_rate: 3.6,
      days_on_market: 28,
      performance_score: 78
    },
    similar_properties: [
      {
        property_id: 'prop-2',
        title: 'Casa Moderna en Piantini',
        price: 380000,
        views: 980,
        tour_requests: 52,
        conversion_rate: 5.3,
        days_on_market: 15,
        performance_score: 85
      },
      {
        property_id: 'prop-3',
        title: 'Villa en Piantini',
        price: 420000,
        views: 1100,
        tour_requests: 38,
        conversion_rate: 3.5,
        days_on_market: 42,
        performance_score: 72
      }
    ],
    market_averages: {
      avg_views: 890,
      avg_tour_requests: 32,
      avg_conversion_rate: 3.8,
      avg_days_on_market: 38,
      avg_performance_score: 68
    }
  }
}

function getMockDashboardSummary(): DashboardSummary {
  return {
    total_properties: 12,
    total_views: 15680,
    total_tours: 156,
    conversion_rate: 4.2,
    recent_activity: [
      {
        event_type: 'tour_request',
        event_name: 'Nueva solicitud de tour',
        timestamp: new Date(Date.now() - 1800000).toISOString(),
        property_id: 'prop-1'
      },
      {
        event_type: 'property_view',
        event_name: 'Propiedad vista',
        timestamp: new Date(Date.now() - 3600000).toISOString(),
        property_id: 'prop-2'
      }
    ],
    top_performing_properties: [
      {
        property_id: 'prop-1',
        title: 'Hermosa Casa en Piantini',
        price: 350000,
        views: 1250,
        tour_requests: 45,
        conversion_rate: 3.6,
        days_on_market: 28,
        performance_score: 78
      }
    ],
    market_trends: {
      price_trend: 2.5,
      activity_trend: 8.3,
      inventory_trend: 3.2
    }
  }
}
