import React from 'react'
import { render, screen, waitFor, fireEvent } from '@testing-library/react'
import '@testing-library/jest-dom'
import { AnalyticsExportModal } from '../analytics-export-modal'

// Mock the API functions
jest.mock('@/lib/api/analytics', () => ({
  exportAnalyticsData: jest.fn(),
  getExportStatus: jest.fn(),
  downloadExport: jest.fn(),
}))

const { exportAnalyticsData, getExportStatus, downloadExport } = require('@/lib/api/analytics')

// Mock URL.createObjectURL and related functions
global.URL.createObjectURL = jest.fn(() => 'mock-url')
global.URL.revokeObjectURL = jest.fn()

// Mock document.createElement and appendChild
const mockAnchor = {
  style: { display: '' },
  href: '',
  download: '',
  click: jest.fn()
}

const originalCreateElement = document.createElement
document.createElement = jest.fn((tagName) => {
  if (tagName === 'a') {
    return mockAnchor as any
  }
  return originalCreateElement.call(document, tagName)
})

document.body.appendChild = jest.fn()
document.body.removeChild = jest.fn()

describe('AnalyticsExportModal', () => {
  const mockOnClose = jest.fn()

  beforeEach(() => {
    jest.clearAllMocks()
    jest.useFakeTimers()
  })

  afterEach(() => {
    jest.useRealTimers()
  })

  it('renders modal when open', () => {
    render(<AnalyticsExportModal isOpen={true} onClose={mockOnClose} />)
    
    expect(screen.getByText('Export Analytics Data')).toBeInTheDocument()
    expect(screen.getByText('Export your analytics data in various formats for further analysis.')).toBeInTheDocument()
  })

  it('does not render modal when closed', () => {
    render(<AnalyticsExportModal isOpen={false} onClose={mockOnClose} />)
    
    expect(screen.queryByText('Export Analytics Data')).not.toBeInTheDocument()
  })

  it('has default form values', () => {
    render(<AnalyticsExportModal isOpen={true} onClose={mockOnClose} />)
    
    // Default export type should be property_performance
    expect(screen.getByDisplayValue('Property Performance')).toBeInTheDocument()
    
    // Default format should be CSV
    expect(screen.getByDisplayValue('CSV')).toBeInTheDocument()
    
    // Include raw data should be checked by default
    const rawDataCheckbox = screen.getByLabelText('Include raw data')
    expect(rawDataCheckbox).toBeChecked()
    
    // Include charts should be unchecked by default
    const chartsCheckbox = screen.getByLabelText('Include chart data (Excel only)')
    expect(chartsCheckbox).not.toBeChecked()
  })

  it('allows changing export type', () => {
    render(<AnalyticsExportModal isOpen={true} onClose={mockOnClose} />)
    
    // Should be able to select different export types
    expect(screen.getByText('User Engagement')).toBeInTheDocument()
    expect(screen.getByText('Market Insights')).toBeInTheDocument()
    expect(screen.getByText('Search Analytics')).toBeInTheDocument()
  })

  it('allows changing export format', () => {
    render(<AnalyticsExportModal isOpen={true} onClose={mockOnClose} />)
    
    // Should be able to select different formats
    expect(screen.getByText('Excel (.xlsx)')).toBeInTheDocument()
    expect(screen.getByText('JSON')).toBeInTheDocument()
  })

  it('allows toggling export options', () => {
    render(<AnalyticsExportModal isOpen={true} onClose={mockOnClose} />)
    
    const rawDataCheckbox = screen.getByLabelText('Include raw data')
    const chartsCheckbox = screen.getByLabelText('Include chart data (Excel only)')
    
    // Toggle raw data
    fireEvent.click(rawDataCheckbox)
    expect(rawDataCheckbox).not.toBeChecked()
    
    // Toggle charts
    fireEvent.click(chartsCheckbox)
    expect(chartsCheckbox).toBeChecked()
  })

  it('validates date range before export', async () => {
    render(<AnalyticsExportModal isOpen={true} onClose={mockOnClose} />)
    
    // Clear the date inputs
    const startDateInput = screen.getByLabelText('Start Date')
    const endDateInput = screen.getByLabelText('End Date')
    
    fireEvent.change(startDateInput, { target: { value: '' } })
    fireEvent.change(endDateInput, { target: { value: '' } })
    
    const exportButton = screen.getByText('Export Data')
    fireEvent.click(exportButton)
    
    await waitFor(() => {
      expect(screen.getByText('Please select start and end dates')).toBeInTheDocument()
    })
  })

  it('creates export successfully', async () => {
    const mockExportResponse = {
      export_id: 'export-123',
      status: 'processing',
      created_at: new Date().toISOString()
    }
    
    exportAnalyticsData.mockResolvedValue(mockExportResponse)
    getExportStatus.mockResolvedValue({
      ...mockExportResponse,
      status: 'completed',
      download_url: 'https://example.com/download'
    })
    
    render(<AnalyticsExportModal isOpen={true} onClose={mockOnClose} />)
    
    const exportButton = screen.getByText('Export Data')
    fireEvent.click(exportButton)
    
    await waitFor(() => {
      expect(screen.getByText('Processing your export...')).toBeInTheDocument()
    })
    
    expect(exportAnalyticsData).toHaveBeenCalledWith({
      export_type: 'property_performance',
      start_date: expect.any(String),
      end_date: expect.any(String),
      format: 'csv',
      filters: {
        include_charts: false,
        include_raw_data: true
      }
    })
  })

  it('polls for export completion', async () => {
    const mockExportResponse = {
      export_id: 'export-123',
      status: 'processing',
      created_at: new Date().toISOString()
    }
    
    exportAnalyticsData.mockResolvedValue(mockExportResponse)
    getExportStatus.mockResolvedValueOnce({
      ...mockExportResponse,
      status: 'processing'
    }).mockResolvedValueOnce({
      ...mockExportResponse,
      status: 'completed',
      download_url: 'https://example.com/download'
    })
    
    render(<AnalyticsExportModal isOpen={true} onClose={mockOnClose} />)
    
    const exportButton = screen.getByText('Export Data')
    fireEvent.click(exportButton)
    
    await waitFor(() => {
      expect(screen.getByText('Processing your export...')).toBeInTheDocument()
    })
    
    // Fast-forward time to trigger polling
    jest.advanceTimersByTime(10000)
    
    await waitFor(() => {
      expect(screen.getByText('Export completed successfully!')).toBeInTheDocument()
    })
    
    expect(screen.getByText('Download')).toBeInTheDocument()
  })

  it('handles export failure', async () => {
    exportAnalyticsData.mockRejectedValue(new Error('Export failed'))
    
    render(<AnalyticsExportModal isOpen={true} onClose={mockOnClose} />)
    
    const exportButton = screen.getByText('Export Data')
    fireEvent.click(exportButton)
    
    await waitFor(() => {
      expect(screen.getByText('Failed to create export. Please try again.')).toBeInTheDocument()
    })
  })

  it('handles download successfully', async () => {
    const mockBlob = new Blob(['test data'], { type: 'text/csv' })
    downloadExport.mockResolvedValue(mockBlob)
    
    render(<AnalyticsExportModal isOpen={true} onClose={mockOnClose} />)
    
    // Simulate completed export state
    const mockExportResponse = {
      export_id: 'export-123',
      status: 'completed',
      download_url: 'https://example.com/download',
      created_at: new Date().toISOString()
    }
    
    exportAnalyticsData.mockResolvedValue(mockExportResponse)
    getExportStatus.mockResolvedValue(mockExportResponse)
    
    const exportButton = screen.getByText('Export Data')
    fireEvent.click(exportButton)
    
    await waitFor(() => {
      expect(screen.getByText('Download')).toBeInTheDocument()
    })
    
    const downloadButton = screen.getByText('Download')
    fireEvent.click(downloadButton)
    
    await waitFor(() => {
      expect(downloadExport).toHaveBeenCalledWith('export-123')
    })
    
    expect(global.URL.createObjectURL).toHaveBeenCalledWith(mockBlob)
    expect(mockAnchor.click).toHaveBeenCalled()
  })

  it('handles download failure', async () => {
    downloadExport.mockRejectedValue(new Error('Download failed'))
    
    render(<AnalyticsExportModal isOpen={true} onClose={mockOnClose} />)
    
    // Simulate completed export state
    const mockExportResponse = {
      export_id: 'export-123',
      status: 'completed',
      download_url: 'https://example.com/download',
      created_at: new Date().toISOString()
    }
    
    exportAnalyticsData.mockResolvedValue(mockExportResponse)
    getExportStatus.mockResolvedValue(mockExportResponse)
    
    const exportButton = screen.getByText('Export Data')
    fireEvent.click(exportButton)
    
    await waitFor(() => {
      expect(screen.getByText('Download')).toBeInTheDocument()
    })
    
    const downloadButton = screen.getByText('Download')
    fireEvent.click(downloadButton)
    
    await waitFor(() => {
      expect(screen.getByText('Failed to download export.')).toBeInTheDocument()
    })
  })

  it('closes modal and resets state', () => {
    render(<AnalyticsExportModal isOpen={true} onClose={mockOnClose} />)
    
    const cancelButton = screen.getByText('Cancel')
    fireEvent.click(cancelButton)
    
    expect(mockOnClose).toHaveBeenCalled()
  })

  it('disables export button during processing', async () => {
    const mockExportResponse = {
      export_id: 'export-123',
      status: 'processing',
      created_at: new Date().toISOString()
    }
    
    exportAnalyticsData.mockResolvedValue(mockExportResponse)
    
    render(<AnalyticsExportModal isOpen={true} onClose={mockOnClose} />)
    
    const exportButton = screen.getByText('Export Data')
    fireEvent.click(exportButton)
    
    await waitFor(() => {
      expect(screen.getByText('Processing...')).toBeInTheDocument()
    })
    
    // Button should be disabled during processing
    expect(screen.getByText('Processing...')).toBeDisabled()
  })
})