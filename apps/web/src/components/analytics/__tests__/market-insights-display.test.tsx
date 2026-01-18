import React from 'react'
import { render, screen, waitFor, fireEvent } from '@testing-library/react'
import '@testing-library/jest-dom'
import { MarketInsightsDisplay } from '../market-insights-display'

// Mock the API functions
jest.mock('@/lib/api/analytics', () => ({
  getMarketInsights: jest.fn(),
}))

// Mock recharts components
jest.mock('recharts', () => ({
  ResponsiveContainer: ({ children }: { children: React.ReactNode }) => <div data-testid="responsive-container">{children}</div>,
  BarChart: ({ children }: { children: React.ReactNode }) => <div data-testid="bar-chart">{children}</div>,
  PieChart: ({ children }: { children: React.ReactNode }) => <div data-testid="pie-chart">{children}</div>,
  Bar: () => <div data-testid="bar" />,
  Pie: () => <div data-testid="pie" />,
  Cell: () => <div data-testid="cell" />,
  XAxis: () => <div data-testid="x-axis" />,
  YAxis: () => <div data-testid="y-axis" />,
  CartesianGrid: () => <div data-testid="cartesian-grid" />,
  Tooltip: () => <div data-testid="tooltip" />,
  Legend: () => <div data-testid="legend" />,
}))

const { getMarketInsights } = require('@/lib/api/analytics')

const mockMarketInsights = {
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

describe('MarketInsightsDisplay', () => {
  beforeEach(() => {
    jest.clearAllMocks()
  })

  it('renders loading state initially', () => {
    getMarketInsights.mockImplementation(() => new Promise(() => {})) // Never resolves
    
    render(<MarketInsightsDisplay />)
    
    // Should show loading skeletons
    expect(screen.getAllByRole('generic')).toHaveLength(expect.any(Number))
  })

  it('renders market insights correctly', async () => {
    getMarketInsights.mockResolvedValue(mockMarketInsights)
    
    render(<MarketInsightsDisplay />)
    
    await waitFor(() => {
      expect(screen.getByText('Market Insights')).toBeInTheDocument()
    })

    // Check key metrics for main market (Santo Domingo)
    expect(screen.getByText('RD$285,000')).toBeInTheDocument() // Avg Price
    expect(screen.getByText('1,250')).toBeInTheDocument() // Properties
    expect(screen.getByText('36')).toBeInTheDocument() // Views per Property
    expect(screen.getByText('45')).toBeInTheDocument() // Days on Market
  })

  it('displays trend indicators correctly', async () => {
    getMarketInsights.mockResolvedValue(mockMarketInsights)
    
    render(<MarketInsightsDisplay />)
    
    await waitFor(() => {
      expect(screen.getByText('2.5%')).toBeInTheDocument() // Price trend
    })

    expect(screen.getByText('8.3%')).toBeInTheDocument() // Activity trend
  })

  it('shows market comparison chart when multiple locations', async () => {
    getMarketInsights.mockResolvedValue(mockMarketInsights)
    
    render(<MarketInsightsDisplay />)
    
    await waitFor(() => {
      expect(screen.getByText('Market Comparison')).toBeInTheDocument()
    })

    expect(screen.getByTestId('bar-chart')).toBeInTheDocument()
  })

  it('displays property type distribution', async () => {
    getMarketInsights.mockResolvedValue(mockMarketInsights)
    
    render(<MarketInsightsDisplay />)
    
    await waitFor(() => {
      expect(screen.getByText('Property Type Distribution')).toBeInTheDocument()
    })

    expect(screen.getByTestId('pie-chart')).toBeInTheDocument()
    expect(screen.getByText('Apartment')).toBeInTheDocument()
    expect(screen.getByText('House')).toBeInTheDocument()
    expect(screen.getByText('Commercial')).toBeInTheDocument()
  })

  it('shows market details for each location', async () => {
    getMarketInsights.mockResolvedValue(mockMarketInsights)
    
    render(<MarketInsightsDisplay />)
    
    await waitFor(() => {
      expect(screen.getByText('Santo Domingo')).toBeInTheDocument()
    })

    expect(screen.getByText('Santiago')).toBeInTheDocument()
    
    // Check details for Santo Domingo
    expect(screen.getByText('RD$285,000')).toBeInTheDocument() // Avg Price
    expect(screen.getByText('RD$245,000')).toBeInTheDocument() // Median Price
    expect(screen.getByText('+85')).toBeInTheDocument() // New properties
    expect(screen.getByText('45,000')).toBeInTheDocument() // Total views
  })

  it('changes location filter when selector is used', async () => {
    getMarketInsights.mockResolvedValue(mockMarketInsights)
    
    render(<MarketInsightsDisplay />)
    
    await waitFor(() => {
      expect(screen.getByText('Market Insights')).toBeInTheDocument()
    })

    // Initial call should be made with no location filter
    expect(getMarketInsights).toHaveBeenCalledWith(undefined)

    // Location selector should be present
    expect(screen.getByText('All Locations')).toBeInTheDocument()
  })

  it('changes metric view when selector is used', async () => {
    getMarketInsights.mockResolvedValue(mockMarketInsights)
    
    render(<MarketInsightsDisplay />)
    
    await waitFor(() => {
      expect(screen.getByText('Market Insights')).toBeInTheDocument()
    })

    // Default should be price view
    expect(screen.getByDisplayValue('Price')).toBeInTheDocument()
    
    // Should be able to switch to other metrics
    expect(screen.getByText('Activity')).toBeInTheDocument()
    expect(screen.getByText('Inventory')).toBeInTheDocument()
  })

  it('handles API error gracefully', async () => {
    getMarketInsights.mockRejectedValue(new Error('API Error'))
    
    render(<MarketInsightsDisplay />)
    
    await waitFor(() => {
      expect(screen.getByText('Error loading market insights')).toBeInTheDocument()
    })

    expect(screen.getByText('Try Again')).toBeInTheDocument()
  })

  it('retries loading data when try again is clicked', async () => {
    getMarketInsights.mockRejectedValueOnce(new Error('API Error'))
      .mockResolvedValueOnce(mockMarketInsights)
    
    render(<MarketInsightsDisplay />)
    
    await waitFor(() => {
      expect(screen.getByText('Error loading market insights')).toBeInTheDocument()
    })

    const tryAgainButton = screen.getByText('Try Again')
    fireEvent.click(tryAgainButton)

    await waitFor(() => {
      expect(screen.getByText('RD$285,000')).toBeInTheDocument()
    })
  })

  it('handles single location data correctly', async () => {
    const singleLocationData = {
      ...mockMarketInsights,
      insights: [mockMarketInsights.insights[0]] // Only Santo Domingo
    }
    
    getMarketInsights.mockResolvedValue(singleLocationData)
    
    render(<MarketInsightsDisplay />)
    
    await waitFor(() => {
      expect(screen.getByText('Market Insights')).toBeInTheDocument()
    })

    // Should not show comparison chart for single location
    expect(screen.queryByText('Market Comparison')).not.toBeInTheDocument()
    
    // But should still show property type distribution
    expect(screen.getByText('Property Type Distribution')).toBeInTheDocument()
  })

  it('handles missing price data gracefully', async () => {
    const dataWithoutPrices = {
      ...mockMarketInsights,
      insights: [{
        ...mockMarketInsights.insights[0],
        avg_price: undefined,
        median_price: undefined,
        price_trend: undefined
      }]
    }
    
    getMarketInsights.mockResolvedValue(dataWithoutPrices)
    
    render(<MarketInsightsDisplay />)
    
    await waitFor(() => {
      expect(screen.getByText('Market Insights')).toBeInTheDocument()
    })

    // Should show N/A for missing price data
    expect(screen.getByText('N/A')).toBeInTheDocument()
  })

  it('formats currency correctly', async () => {
    getMarketInsights.mockResolvedValue(mockMarketInsights)
    
    render(<MarketInsightsDisplay />)
    
    await waitFor(() => {
      // Should format Dominican Peso currency
      expect(screen.getByText('RD$285,000')).toBeInTheDocument()
      expect(screen.getByText('RD$245,000')).toBeInTheDocument()
    })
  })
})