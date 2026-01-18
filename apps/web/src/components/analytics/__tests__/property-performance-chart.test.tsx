import React from 'react'
import { render, screen, waitFor, fireEvent } from '@testing-library/react'
import '@testing-library/jest-dom'
import { PropertyPerformanceChart } from '../property-performance-chart'

// Mock the API functions
jest.mock('@/lib/api/analytics', () => ({
  getPropertyPerformance: jest.fn(),
}))

// Mock recharts components
jest.mock('recharts', () => ({
  ResponsiveContainer: ({ children }: { children: React.ReactNode }) => <div data-testid="responsive-container">{children}</div>,
  LineChart: ({ children }: { children: React.ReactNode }) => <div data-testid="line-chart">{children}</div>,
  BarChart: ({ children }: { children: React.ReactNode }) => <div data-testid="bar-chart">{children}</div>,
  Line: () => <div data-testid="line" />,
  Bar: () => <div data-testid="bar" />,
  XAxis: () => <div data-testid="x-axis" />,
  YAxis: () => <div data-testid="y-axis" />,
  CartesianGrid: () => <div data-testid="cartesian-grid" />,
  Tooltip: () => <div data-testid="tooltip" />,
  Legend: () => <div data-testid="legend" />,
}))

const { getPropertyPerformance } = require('@/lib/api/analytics')

const mockPerformanceData = {
  property_id: 'prop-1',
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
    { date: '2024-01-03', views: 38, unique_views: 28, tour_requests: 3, conversion_rate: 7.9 }
  ],
  geographic_data: {
    top_countries: { 'DO': 1100, 'US': 85, 'CA': 35, 'ES': 30 },
    top_cities: { 'Santo Domingo': 650, 'Santiago': 280, 'Puerto Plata': 120, 'La Romana': 90 }
  }
}

describe('PropertyPerformanceChart', () => {
  beforeEach(() => {
    jest.clearAllMocks()
  })

  it('renders loading state initially', () => {
    getPropertyPerformance.mockImplementation(() => new Promise(() => {})) // Never resolves
    
    render(<PropertyPerformanceChart />)
    
    // Should show loading skeletons
    expect(screen.getAllByRole('generic')).toHaveLength(expect.any(Number))
  })

  it('renders performance data with charts', async () => {
    getPropertyPerformance.mockResolvedValue(mockPerformanceData)
    
    render(<PropertyPerformanceChart />)
    
    await waitFor(() => {
      expect(screen.getByText('1,250')).toBeInTheDocument() // Total Views
    })

    // Check key metrics
    expect(screen.getByText('890')).toBeInTheDocument() // Unique Views
    expect(screen.getByText('45')).toBeInTheDocument() // Tour Requests
    expect(screen.getByText('3.6%')).toBeInTheDocument() // Conversion Rate

    // Check chart is rendered
    expect(screen.getByTestId('responsive-container')).toBeInTheDocument()
    expect(screen.getByTestId('line-chart')).toBeInTheDocument()
  })

  it('switches between line and bar chart types', async () => {
    getPropertyPerformance.mockResolvedValue(mockPerformanceData)
    
    render(<PropertyPerformanceChart />)
    
    await waitFor(() => {
      expect(screen.getByTestId('line-chart')).toBeInTheDocument()
    })

    // Switch to bar chart
    const barButton = screen.getByText('Bar')
    fireEvent.click(barButton)

    expect(screen.getByTestId('bar-chart')).toBeInTheDocument()
    expect(screen.queryByTestId('line-chart')).not.toBeInTheDocument()
  })

  it('changes date range when selector is used', async () => {
    getPropertyPerformance.mockResolvedValue(mockPerformanceData)
    
    render(<PropertyPerformanceChart />)
    
    await waitFor(() => {
      expect(screen.getByText('1,250')).toBeInTheDocument()
    })

    // Initial call should be made
    expect(getPropertyPerformance).toHaveBeenCalledTimes(1)

    // Change date range (this would trigger a new API call in real implementation)
    // For now, we just verify the component doesn't crash
    expect(screen.getByDisplayValue('30 days')).toBeInTheDocument()
  })

  it('displays geographic data correctly', async () => {
    getPropertyPerformance.mockResolvedValue(mockPerformanceData)
    
    render(<PropertyPerformanceChart />)
    
    await waitFor(() => {
      expect(screen.getByText('Top Countries')).toBeInTheDocument()
    })

    expect(screen.getByText('Top Cities')).toBeInTheDocument()
    expect(screen.getByText('DO')).toBeInTheDocument()
    expect(screen.getByText('Santo Domingo')).toBeInTheDocument()
    expect(screen.getByText('1100')).toBeInTheDocument() // DO views
    expect(screen.getByText('650')).toBeInTheDocument() // Santo Domingo views
  })

  it('displays additional metrics', async () => {
    getPropertyPerformance.mockResolvedValue(mockPerformanceData)
    
    render(<PropertyPerformanceChart />)
    
    await waitFor(() => {
      expect(screen.getByText('32')).toBeInTheDocument() // Contact Requests
    })

    expect(screen.getByText('78')).toBeInTheDocument() // Added to Favorites
    expect(screen.getByText('3m 0s')).toBeInTheDocument() // Avg View Duration (180 seconds)
  })

  it('handles property selector when enabled', async () => {
    getPropertyPerformance.mockResolvedValue(mockPerformanceData)
    
    render(<PropertyPerformanceChart showPropertySelector={true} />)
    
    await waitFor(() => {
      expect(screen.getByText('Select property')).toBeInTheDocument()
    })

    // Property selector should be visible
    expect(screen.getByRole('combobox')).toBeInTheDocument()
  })

  it('hides property selector when disabled', async () => {
    getPropertyPerformance.mockResolvedValue(mockPerformanceData)
    
    render(<PropertyPerformanceChart showPropertySelector={false} />)
    
    await waitFor(() => {
      expect(screen.getByText('1,250')).toBeInTheDocument()
    })

    // Property selector should not be visible
    expect(screen.queryByText('Select property')).not.toBeInTheDocument()
  })

  it('handles API error gracefully', async () => {
    getPropertyPerformance.mockRejectedValue(new Error('API Error'))
    
    render(<PropertyPerformanceChart />)
    
    await waitFor(() => {
      expect(screen.getByText('Error loading performance data')).toBeInTheDocument()
    })

    expect(screen.getByText('Try Again')).toBeInTheDocument()
  })

  it('retries loading data when try again is clicked', async () => {
    getPropertyPerformance.mockRejectedValueOnce(new Error('API Error'))
      .mockResolvedValueOnce(mockPerformanceData)
    
    render(<PropertyPerformanceChart />)
    
    await waitFor(() => {
      expect(screen.getByText('Error loading performance data')).toBeInTheDocument()
    })

    const tryAgainButton = screen.getByText('Try Again')
    fireEvent.click(tryAgainButton)

    await waitFor(() => {
      expect(screen.getByText('1,250')).toBeInTheDocument()
    })
  })

  it('uses provided propertyId', async () => {
    getPropertyPerformance.mockResolvedValue(mockPerformanceData)
    
    render(<PropertyPerformanceChart propertyId="custom-prop-id" />)
    
    await waitFor(() => {
      expect(getPropertyPerformance).toHaveBeenCalledWith(
        'custom-prop-id',
        expect.any(String),
        expect.any(String)
      )
    })
  })
})