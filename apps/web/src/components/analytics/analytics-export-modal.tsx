'use client'

import React, { useState } from 'react'
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from '@/components/ui/dialog'
import { Button } from '@/components/ui/button'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Label } from '@/components/ui/label'
import { Input } from '@/components/ui/input'
import { Checkbox } from '@/components/ui/checkbox'
import { exportAnalyticsData, getExportStatus, downloadExport, type AnalyticsExportRequest } from '@/lib/api/analytics'
import { Download, FileText, CheckCircle, Clock, AlertCircle } from 'lucide-react'

interface AnalyticsExportModalProps {
  isOpen: boolean
  onClose: () => void
}

export function AnalyticsExportModal({ isOpen, onClose }: AnalyticsExportModalProps) {
  const [exportType, setExportType] = useState<'property_performance' | 'user_engagement' | 'market_insights' | 'search_analytics'>('property_performance')
  const [format, setFormat] = useState<'csv' | 'excel' | 'json'>('csv')
  const [startDate, setStartDate] = useState('')
  const [endDate, setEndDate] = useState('')
  const [includeCharts, setIncludeCharts] = useState(false)
  const [includeRawData, setIncludeRawData] = useState(true)
  const [loading, setLoading] = useState(false)
  const [exportStatus, setExportStatus] = useState<{
    id?: string
    status?: string
    downloadUrl?: string
    error?: string
  }>({})

  // Set default dates (last 30 days)
  React.useEffect(() => {
    const end = new Date()
    const start = new Date(end.getTime() - 30 * 24 * 60 * 60 * 1000)
    
    setEndDate(end.toISOString().split('T')[0])
    setStartDate(start.toISOString().split('T')[0])
  }, [])

  const handleExport = async () => {
    if (!startDate || !endDate) {
      setExportStatus({ error: 'Please select start and end dates' })
      return
    }

    try {
      setLoading(true)
      setExportStatus({})

      const exportRequest: AnalyticsExportRequest = {
        export_type: exportType,
        start_date: startDate,
        end_date: endDate,
        format,
        filters: {
          include_charts: includeCharts,
          include_raw_data: includeRawData
        }
      }

      const response = await exportAnalyticsData(exportRequest)
      setExportStatus({
        id: response.export_id,
        status: response.status
      })

      // Poll for completion
      pollExportStatus(response.export_id)
    } catch (error) {
      console.error('Export error:', error)
      setExportStatus({ error: 'Failed to create export. Please try again.' })
    } finally {
      setLoading(false)
    }
  }

  const pollExportStatus = async (exportId: string) => {
    const maxAttempts = 30 // 5 minutes with 10-second intervals
    let attempts = 0

    const poll = async () => {
      try {
        const status = await getExportStatus(exportId)
        setExportStatus({
          id: exportId,
          status: status.status,
          downloadUrl: status.download_url
        })

        if (status.status === 'completed' && status.download_url) {
          return // Export is ready
        }

        if (status.status === 'failed') {
          setExportStatus({ error: 'Export failed. Please try again.' })
          return
        }

        attempts++
        if (attempts < maxAttempts) {
          setTimeout(poll, 10000) // Poll every 10 seconds
        } else {
          setExportStatus({ error: 'Export is taking longer than expected. Please check back later.' })
        }
      } catch (error) {
        console.error('Status polling error:', error)
        setExportStatus({ error: 'Failed to check export status.' })
      }
    }

    poll()
  }

  const handleDownload = async () => {
    if (!exportStatus.id) return

    try {
      const blob = await downloadExport(exportStatus.id)
      const url = window.URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.style.display = 'none'
      a.href = url
      a.download = `analytics-export-${exportType}-${new Date().toISOString().split('T')[0]}.${format}`
      document.body.appendChild(a)
      a.click()
      window.URL.revokeObjectURL(url)
      document.body.removeChild(a)
    } catch (error) {
      console.error('Download error:', error)
      setExportStatus({ ...exportStatus, error: 'Failed to download export.' })
    }
  }

  const getStatusIcon = () => {
    switch (exportStatus.status) {
      case 'completed':
        return <CheckCircle className="h-5 w-5 text-green-600" />
      case 'processing':
        return <Clock className="h-5 w-5 text-blue-600 animate-spin" />
      case 'failed':
        return <AlertCircle className="h-5 w-5 text-red-600" />
      default:
        return <FileText className="h-5 w-5 text-gray-600" />
    }
  }

  const getStatusText = () => {
    switch (exportStatus.status) {
      case 'completed':
        return 'Export completed successfully!'
      case 'processing':
        return 'Processing your export...'
      case 'failed':
        return 'Export failed'
      default:
        return 'Ready to export'
    }
  }

  const resetModal = () => {
    setExportStatus({})
    setLoading(false)
  }

  const handleClose = () => {
    resetModal()
    onClose()
  }

  return (
    <Dialog open={isOpen} onOpenChange={handleClose}>
      <DialogContent className="sm:max-w-[500px]">
        <DialogHeader>
          <DialogTitle>Export Analytics Data</DialogTitle>
          <DialogDescription>
            Export your analytics data in various formats for further analysis.
          </DialogDescription>
        </DialogHeader>

        <div className="space-y-6">
          {/* Export Type */}
          <div className="space-y-2">
            <Label htmlFor="export-type">Data Type</Label>
            <Select value={exportType || undefined} onValueChange={(value: any) => setExportType(value)}>
              <SelectTrigger>
                <SelectValue placeholder="Select export type" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="property_performance">Property Performance</SelectItem>
                <SelectItem value="user_engagement">User Engagement</SelectItem>
                <SelectItem value="market_insights">Market Insights</SelectItem>
                <SelectItem value="search_analytics">Search Analytics</SelectItem>
              </SelectContent>
            </Select>
          </div>

          {/* Date Range */}
          <div className="grid grid-cols-2 gap-4">
            <div className="space-y-2">
              <Label htmlFor="start-date">Start Date</Label>
              <Input
                id="start-date"
                type="date"
                value={startDate}
                onChange={(e) => setStartDate(e.target.value)}
              />
            </div>
            <div className="space-y-2">
              <Label htmlFor="end-date">End Date</Label>
              <Input
                id="end-date"
                type="date"
                value={endDate}
                onChange={(e) => setEndDate(e.target.value)}
              />
            </div>
          </div>

          {/* Format */}
          <div className="space-y-2">
            <Label htmlFor="format">Export Format</Label>
            <Select value={format || undefined} onValueChange={(value: any) => setFormat(value)}>
              <SelectTrigger>
                <SelectValue placeholder="Select format" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="csv">CSV</SelectItem>
                <SelectItem value="excel">Excel (.xlsx)</SelectItem>
                <SelectItem value="json">JSON</SelectItem>
              </SelectContent>
            </Select>
          </div>

          {/* Options */}
          <div className="space-y-3">
            <Label>Export Options</Label>
            <div className="space-y-2">
              <div className="flex items-center space-x-2">
                <Checkbox
                  id="include-raw-data"
                  checked={includeRawData}
                  onCheckedChange={(checked) => setIncludeRawData(checked as boolean)}
                />
                <Label htmlFor="include-raw-data" className="text-sm">
                  Include raw data
                </Label>
              </div>
              <div className="flex items-center space-x-2">
                <Checkbox
                  id="include-charts"
                  checked={includeCharts}
                  onCheckedChange={(checked) => setIncludeCharts(checked as boolean)}
                />
                <Label htmlFor="include-charts" className="text-sm">
                  Include chart data (Excel only)
                </Label>
              </div>
            </div>
          </div>

          {/* Status */}
          {(exportStatus.status || exportStatus.error) && (
            <div className="p-4 border rounded-lg">
              <div className="flex items-center space-x-3">
                {getStatusIcon()}
                <div className="flex-1">
                  <p className="text-sm font-medium">
                    {exportStatus.error || getStatusText()}
                  </p>
                  {exportStatus.status === 'processing' && (
                    <p className="text-xs text-gray-500 mt-1">
                      This may take a few minutes depending on the data size.
                    </p>
                  )}
                </div>
              </div>
            </div>
          )}
        </div>

        <DialogFooter>
          <Button variant="outline" onClick={handleClose}>
            Cancel
          </Button>
          
          {exportStatus.status === 'completed' && exportStatus.downloadUrl ? (
            <Button onClick={handleDownload}>
              <Download className="mr-2 h-4 w-4" />
              Download
            </Button>
          ) : (
            <Button 
              onClick={handleExport} 
              disabled={loading || exportStatus.status === 'processing'}
            >
              {loading || exportStatus.status === 'processing' ? (
                <>
                  <Clock className="mr-2 h-4 w-4 animate-spin" />
                  Processing...
                </>
              ) : (
                <>
                  <FileText className="mr-2 h-4 w-4" />
                  Export Data
                </>
              )}
            </Button>
          )}
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}
