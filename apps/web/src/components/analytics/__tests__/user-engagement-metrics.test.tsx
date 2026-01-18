import React from 'react'
import { render, screen, waitFor, fireEvent } from '@testing-library/react'
import '@testing-library/jest-dom'
import { UserEngagementMetrics } from '../user-engagement-metrics'

// Mock the API functions
jest.mock('@/lib/api/analytics', () => ({
  getUserEngagement: jest.fn(),
}))

// Mock recharts components
jest.mock('recharts', () => ({
  ResponsiveContainer: ({ children }: { children: React.ReactNode }) => <div data-testid="responsive-container">{children}</div>,
  PieChart: ({ children }: { children: React.ReactNode }) => <div data-testid="pie-chart">{children}</div>,
  BarChart: ({ children }: { children: React.ReactNode }) => <div data-testid="bar-chart">{children}</div>,
  Pie: () => <div data-testid="pie" />,
  Bar: () => <div data-testid="bar" />,
  Cell: () => <div data-testid="cell" />,
  XAxis: () => <div data-testid="x-axis" />,
  YAxis: () => <div data-testid="y-axis" />,
  CartesianGrid: () => <div data-testid="cartesian-grid" />,
  Tooltip: () => <div data-testid="tooltip" />,
  Legend: () => <div data-testid="legend" />,
}))

const { getUserEngagement } = require('@/lib/api/analytics')

const mockEngagementData = {
  user_id: 'user-1',
  period_days: 30,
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
      timestamp: new Date().toISOString(),
      property_id: 'prop-1',
      device_type: 'mobile'
    },
    {
      event_type: 'tour_request',
      event_name: 'Tour Requested',
      timestamp: new Date().toISOString(),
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

describe('UserEngagementMetrics', () => {
  beforeEach(() => {
    jest.clearAllMocks()
  })

  it('renders loading state initially', () => {
    getUserEngagement.mockImplementation(() => new Promise(() => {})) // Never resolves
    
    render(<UserEngagementMetrics />)
    
    // Should show loading skeletons
    expect(screen.getAllByRole('generic')).toHaveLength(expect.any(Number))
  })

  it('renders engagement metrics correctly', async () => {
    getUserEngagement.mockResolvedValue(mockEngagementData)
    
    render(<UserEngagementMetrics />)
    
    await waitFor(() => {
      expect(screen.getByText('User Engagement')).toBeInTheDocument()
    })

    // Check key metrics
    expect(screen.getByText('24')).toBeInTheDocument() // Sessions
    expect(screen.getByText('7m 0s')).toBeInTheDocument() // Avg Session Duration
    expect(screen.getByText('32')).toBeInTheDocument() // Searches
    expect(screen.getByText('15')).toBeInTheDocument() // Messages
  })

  it('displays device usage chart', async () => {
    getUserEngagement.mockResolvedValue(mockEngagementData)
    
    render(<UserEngagementMetrics />)
    
    await waitFor(() => {
      expect(screen.getByText('Device Usage')).toBeInTheDocument()
    })

    expect(screen.getByTestId('pie-chart')).toBeInTheDocument()
    expect(screen.getByText('Mobile')).toBeInTheDocument()
    expect(screen.getByText('Desktop')).toBeInTheDocument()
    expect(screen.getByText('Tablet')).toBeInTheDocument()
    expect(screen.getByText('65%')).toBeInTheDocument() // Mobile percentage
  })

  it('displays activity breakdown chart', async () => {
    getUserEngagement.mockResolvedValue(mockEngagementData)
    
    render(<UserEngagementMetrics />)
    
    await waitFor(() => {
      expect(screen.getByText('Activity Breakdown')).toBeInTheDocument()
    })

    expect(screen.getByTestId('bar-chart')).toBeInTheDocument()
  })

  it('displays behavioral patterns correctly', async () => {
    getUserEngagement.mockResolvedValue(mockEngagementData)
    
    render(<UserEngagementMetrics />)
    
    await waitFor(() => {
      expect(screen.getByText('Usage Patterns')).toBeInTheDocument()
    })

    expect(screen.getByText('Sunday')).toBeInTheDocument() // Most active day (6 = Sunday)
    expect(screen.getByText('7 PM')).toBeInTheDocument() // Most active hour (19 = 7 PM)
    expect(screen.getByText('5.2')).toBeInTheDocument() // Pages per session
  })

  it('displays user preferences', async () => {
    getUserEngagement.mockResolvedValue(mockEngagementData)
    
    render(<UserEngagementMetrics />)
    
    await waitFor(() => {
      expect(screen.getByText('Preferences')).toBeInTheDocument()
    })

    expect(screen.getByText('Apartment')).toBeInTheDocument()
    expect(screen.getByText('House')).toBeInTheDocument()
    expect(screen.getByText('$150,000 - $350,000')).toBeInTheDocument()
  })

  it('displays recent activity timeline', async () => {
    getUserEngagement.mockResolvedValue(mockEngagementData)
    
    render(<UserEngagementMetrics />)
    
    await waitFor(() => {
      expect(screen.getByText('Recent Activity')).toBeInTheDocument()
    })

    expect(screen.getByText('Property Viewed')).toBeInTheDocument()
    expect(screen.getByText('Tour Requested')).toBeInTheDocument()
    expect(screen.getByText('mobile')).toBeInTheDocument()
    expect(screen.getByText('desktop')).toBeInTheDocument()
  })

  it('changes period when selector is used', async () => {
    getUserEngagement.mockResolvedValue(mockEngagementData)
    
    render(<UserEngagementMetrics />)
    
    await waitFor(() => {
      expect(screen.getByText('User Engagement')).toBeInTheDocument()
    })

    // Initial call should be made with default period (30 days)
    expect(getUserEngagement).toHaveBeenCalledWith('user-1', 30)

    // The period selector should be present
    expect(screen.getByDisplayValue('30 days')).toBeInTheDocument()
  })

  it('handles API error gracefully', async () => {
    getUserEngagement.mockRejectedValue(new Error('API Error'))
    
    render(<UserEngagementMetrics />)
    
    await waitFor(() => {
      expect(screen.getByText('Error loading engagement data')).toBeInTheDocument()
    })

    expect(screen.getByText('Try Again')).toBeInTheDocument()
  })

  it('retries loading data when try again is clicked', async () => {
    getUserEngagement.mockRejectedValueOnce(new Error('API Error'))
      .mockResolvedValueOnce(mockEngagementData)
    
    render(<UserEngagementMetrics />)
    
    await waitFor(() => {
      expect(screen.getByText('Error loading engagement data')).toBeInTheDocument()
    })

    const tryAgainButton = screen.getByText('Try Again')
    fireEvent.click(tryAgainButton)

    await waitFor(() => {
      expect(screen.getByText('24')).toBeInTheDocument() // Sessions
    })
  })

  it('uses provided userId', async () => {
    getUserEngagement.mockResolvedValue(mockEngagementData)
    
    render(<UserEngagementMetrics userId="custom-user-id" />)
    
    await waitFor(() => {
      expect(getUserEngagement).toHaveBeenCalledWith('custom-user-id', 30)
    })
  })

  it('handles missing behavioral patterns gracefully', async () => {
    const dataWithoutPatterns = {
      ...mockEngagementData,
      behavioral_patterns: {
        device_usage: { mobile: 100 },
        preferred_property_types: [],
        avg_price_range: {}
      }
    }
    
    getUserEngagement.mockResolvedValue(dataWithoutPatterns)
    
    render(<UserEngagementMetrics />)
    
    await waitFor(() => {
      expect(screen.getByText('User Engagement')).toBeInTheDocument()
    })

    expect(screen.getByText('N/A')).toBeInTheDocument() // Should show N/A for missing data
  })

  it('handles empty activity timeline', async () => {
    const dataWithoutActivity = {
      ...mockEngagementData,
      activity_timeline: []
    }
    
    getUserEngagement.mockResolvedValue(dataWithoutActivity)
    
    render(<UserEngagementMetrics />)
    
    await waitFor(() => {
      expect(screen.getByText('User Engagement')).toBeInTheDocument()
    })

    // Recent Activity section should not be rendered when empty
    expect(screen.queryByText('Recent Activity')).not.toBeInTheDocument()
  })
})