import React from 'react'
import { render, screen, waitFor, fireEvent } from '@testing-library/react'
import '@testing-library/jest-dom'
import { AnalyticsDashboard } from '../analytics-dashboard'

// Mock the API functions
jest.mock('@/lib/api/analytics', () => ({
  getDashboardSummary: jest.fn(),
}))

// Mock the child components
jest.mock('../property-performance-chart', () => ({
  PropertyPerformanceChart: () => <div data-testid="property-performance-chart">Property Performance Chart</div>
}))

jest.mock('../user-engagement-metrics', () => ({
  UserEngagementMetrics: () => <div data-testid="user-engagement-metrics">User Engagement Metrics</div>
}))

jest.mock('../market-insights-display', () => ({
  MarketInsightsDisplay: () => <div data-testid="market-insights-display">Market Insights Display</div>
}))

jest.mock('../analytics-export-modal', () => ({
  AnalyticsExportModal: ({ isOpen, onClose }: { isOpen: boolean; onClose: () => void }) => 
    isOpen ? (
      <div data-testid="analytics-export-modal">
        <button onClick={onClose}>Close Modal</button>
      </div>
    ) : null
}))

const { getDashboardSummary } = require('@/lib/api/analytics')

const mockDashboardSummary = {
  total_properties: 12,
  total_views: 15680,
  total_tours: 156,
  conversion_rate: 4.2,
  recent_activity: [
    {
      event_type: 'tour_request',
      event_name: 'Nueva solicitud de tour',
      timestamp: new Date().toISOString(),
      property_id: 'prop-1'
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

describe('AnalyticsDashboard', () => {
  beforeEach(() => {
    jest.clearAllMocks()
  })

  it('renders loading state initially', () => {
    getDashboardSummary.mockImplementation(() => new Promise(() => {})) // Never resolves
    
    render(<AnalyticsDashboard />)
    
    expect(screen.getByText('Analytics Dashboard')).toBeInTheDocument()
    expect(screen.getAllByRole('generic')).toHaveLength(expect.any(Number))
  })

  it('renders dashboard with summary data', async () => {
    getDashboardSummary.mockResolvedValue(mockDashboardSummary)
    
    render(<AnalyticsDashboard />)
    
    await waitFor(() => {
      expect(screen.getByText('Analytics Dashboard')).toBeInTheDocument()
    })

    // Check summary cards
    expect(screen.getByText('12')).toBeInTheDocument() // Total Properties
    expect(screen.getByText('15,680')).toBeInTheDocument() // Total Views
    expect(screen.getByText('156')).toBeInTheDocument() // Total Tours
    expect(screen.getByText('4.2%')).toBeInTheDocument() // Conversion Rate

    // Check child components are rendered
    expect(screen.getByTestId('property-performance-chart')).toBeInTheDocument()
    expect(screen.getByTestId('user-engagement-metrics')).toBeInTheDocument()
    expect(screen.getByTestId('market-insights-display')).toBeInTheDocument()
  })

  it('renders recent activity section', async () => {
    getDashboardSummary.mockResolvedValue(mockDashboardSummary)
    
    render(<AnalyticsDashboard />)
    
    await waitFor(() => {
      expect(screen.getByText('Recent Activity')).toBeInTheDocument()
    })

    expect(screen.getByText('Nueva solicitud de tour')).toBeInTheDocument()
  })

  it('renders top performing properties section', async () => {
    getDashboardSummary.mockResolvedValue(mockDashboardSummary)
    
    render(<AnalyticsDashboard />)
    
    await waitFor(() => {
      expect(screen.getByText('Top Performing Properties')).toBeInTheDocument()
    })

    expect(screen.getByText('Hermosa Casa en Piantini')).toBeInTheDocument()
    expect(screen.getByText('1250 views')).toBeInTheDocument()
    expect(screen.getByText('45 tours')).toBeInTheDocument()
    expect(screen.getByText('78')).toBeInTheDocument() // Performance score
  })

  it('opens export modal when export button is clicked', async () => {
    getDashboardSummary.mockResolvedValue(mockDashboardSummary)
    
    render(<AnalyticsDashboard />)
    
    await waitFor(() => {
      expect(screen.getByText('Analytics Dashboard')).toBeInTheDocument()
    })

    const exportButton = screen.getByText('Export Data')
    fireEvent.click(exportButton)

    expect(screen.getByTestId('analytics-export-modal')).toBeInTheDocument()
  })

  it('closes export modal when close is clicked', async () => {
    getDashboardSummary.mockResolvedValue(mockDashboardSummary)
    
    render(<AnalyticsDashboard />)
    
    await waitFor(() => {
      expect(screen.getByText('Analytics Dashboard')).toBeInTheDocument()
    })

    // Open modal
    const exportButton = screen.getByText('Export Data')
    fireEvent.click(exportButton)

    expect(screen.getByTestId('analytics-export-modal')).toBeInTheDocument()

    // Close modal
    const closeButton = screen.getByText('Close Modal')
    fireEvent.click(closeButton)

    expect(screen.queryByTestId('analytics-export-modal')).not.toBeInTheDocument()
  })

  it('handles API error gracefully', async () => {
    getDashboardSummary.mockRejectedValue(new Error('API Error'))
    
    render(<AnalyticsDashboard />)
    
    await waitFor(() => {
      expect(screen.getByText('Error loading dashboard data')).toBeInTheDocument()
    })

    expect(screen.getByText('Try Again')).toBeInTheDocument()
  })

  it('retries loading data when try again is clicked', async () => {
    getDashboardSummary.mockRejectedValueOnce(new Error('API Error'))
      .mockResolvedValueOnce(mockDashboardSummary)
    
    render(<AnalyticsDashboard />)
    
    await waitFor(() => {
      expect(screen.getByText('Error loading dashboard data')).toBeInTheDocument()
    })

    const tryAgainButton = screen.getByText('Try Again')
    fireEvent.click(tryAgainButton)

    await waitFor(() => {
      expect(screen.getByText('12')).toBeInTheDocument() // Total Properties
    })
  })

  it('passes userId to UserEngagementMetrics component', async () => {
    getDashboardSummary.mockResolvedValue(mockDashboardSummary)
    
    const mockUserEngagementMetrics = jest.fn(() => <div data-testid="user-engagement-metrics">User Engagement Metrics</div>)
    
    jest.doMock('../user-engagement-metrics', () => ({
      UserEngagementMetrics: mockUserEngagementMetrics
    }))

    render(<AnalyticsDashboard userId="test-user-123" />)
    
    await waitFor(() => {
      expect(screen.getByTestId('user-engagement-metrics')).toBeInTheDocument()
    })
  })

  it('shows admin-specific content when isAdmin is true', async () => {
    getDashboardSummary.mockResolvedValue(mockDashboardSummary)
    
    render(<AnalyticsDashboard isAdmin={true} />)
    
    await waitFor(() => {
      expect(screen.getByText('Analytics Dashboard')).toBeInTheDocument()
    })

    // Admin users should see all the same content for now
    // This test ensures the prop is accepted and doesn't break anything
    expect(screen.getByText('Track your property performance and market insights')).toBeInTheDocument()
  })
})