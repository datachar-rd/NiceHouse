'use client'

import React, { useState, useEffect } from 'react'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { getPropertyPerformance, type PropertyPerformanceResponse, type DailyTrend } from '@/lib/api/analytics'
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer, BarChart, Bar } from 'recharts'
import { Calendar, TrendingUp, Eye, Users, Phone } from 'lucide-react'

interface PropertyPerformanceChartProps {
  propertyId?: string
  showPropertySelector?: boolean
}

export function PropertyPerformanceChart({ 
  propertyId = 'prop-1', 
  showPropertySelector = true 
}: PropertyPerformanceChartProps) {
  const [performanceData, setPerformanceData] = useState<PropertyPerformanceResponse | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [selectedProperty, setSelectedProperty] = useState(propertyId)
  const [dateRange, setDateRange] = useState('30')
  const [chartType, setChartType] = useState<'line' | 'bar'>('line')

  useEffect(() => {
    loadPerformanceData()
  }, [selectedProperty, dateRange])

  const loadPerformanceData = async () => {
    try {
      setLoading(true)
      const endDate = new Date().toISOString().split('T')[0]
      const startDate = new Date(Date.now() - parseInt(dateRange) * 24 * 60 * 60 * 1000)
        .toISOString().split('T')[0]
      
      const data = await getPropertyPerformance(selectedProperty, startDate, endDate)
      setPerformanceData(data)
    } catch (err) {
      setError('Error loading performance data')
      console.error('Performance data error:', err)
    } finally {
      setLoading(false)
    }
  }

  const formatChartData = (trends: DailyTrend[]) => {
    return trends.map(trend => ({
      ...trend,
      date: new Date(trend.date).toLocaleDateString('es-DO', { 
        month: 'short', 
        day: 'numeric' 
      })
    }))
  }

  if (loading) {
    return (
      <div className="space-y-4">
        <div className="flex items-center justify-between">
          <div className="h-6 bg-gray-200 rounded w-48 animate-pulse"></div>
          <div className="flex space-x-2">
            <div className="h-10 bg-gray-200 rounded w-32 animate-pulse"></div>
            <div className="h-10 bg-gray-200 rounded w-24 animate-pulse"></div>
          </div>
        </div>
        <div className="h-80 bg-gray-200 rounded animate-pulse"></div>
      </div>
    )
  }

  if (error || !performanceData) {
    return (
      <div className="text-center py-8">
        <p className="text-red-600 mb-4">{error || 'No data available'}</p>
        <Button onClick={loadPerformanceData}>Try Again</Button>
      </div>
    )
  }

  const chartData = formatChartData(performanceData.daily_trends)

  return (
    <div className="space-y-6">
      {/* Controls */}
      <div className="flex items-center justify-between flex-wrap gap-4">
        <div className="flex items-center space-x-4">
          {showPropertySelector && (
            <Select value={selectedProperty || undefined} onValueChange={setSelectedProperty}>
              <SelectTrigger className="w-48">
                <SelectValue placeholder="Select property" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="prop-1">Hermosa Casa en Piantini</SelectItem>
                <SelectItem value="prop-2">Apartamento Moderno en Naco</SelectItem>
                <SelectItem value="prop-3">Villa en Casa de Campo</SelectItem>
              </SelectContent>
            </Select>
          )}
          
          <Select value={dateRange || undefined} onValueChange={setDateRange}>
            <SelectTrigger className="w-32">
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="7">7 days</SelectItem>
              <SelectItem value="30">30 days</SelectItem>
              <SelectItem value="90">90 days</SelectItem>
            </SelectContent>
          </Select>
        </div>

        <div className="flex items-center space-x-2">
          <Button
            variant={chartType === 'line' ? 'default' : 'outline'}
            size="sm"
            onClick={() => setChartType('line')}
          >
            Line
          </Button>
          <Button
            variant={chartType === 'bar' ? 'default' : 'outline'}
            size="sm"
            onClick={() => setChartType('bar')}
          >
            Bar
          </Button>
        </div>
      </div>

      {/* Key Metrics */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <div className="text-center p-4 bg-blue-50 rounded-lg">
          <Eye className="h-6 w-6 text-blue-600 mx-auto mb-2" />
          <div className="text-2xl font-bold text-blue-600">
            {performanceData.metrics.total_views.toLocaleString()}
          </div>
          <div className="text-sm text-gray-600">Total Views</div>
        </div>

        <div className="text-center p-4 bg-green-50 rounded-lg">
          <Users className="h-6 w-6 text-green-600 mx-auto mb-2" />
          <div className="text-2xl font-bold text-green-600">
            {performanceData.metrics.unique_views.toLocaleString()}
          </div>
          <div className="text-sm text-gray-600">Unique Views</div>
        </div>

        <div className="text-center p-4 bg-purple-50 rounded-lg">
          <Calendar className="h-6 w-6 text-purple-600 mx-auto mb-2" />
          <div className="text-2xl font-bold text-purple-600">
            {performanceData.metrics.tour_requests}
          </div>
          <div className="text-sm text-gray-600">Tour Requests</div>
        </div>

        <div className="text-center p-4 bg-orange-50 rounded-lg">
          <TrendingUp className="h-6 w-6 text-orange-600 mx-auto mb-2" />
          <div className="text-2xl font-bold text-orange-600">
            {performanceData.metrics.conversion_rate.toFixed(1)}%
          </div>
          <div className="text-sm text-gray-600">Conversion Rate</div>
        </div>
      </div>

      {/* Chart */}
      <div className="h-80">
        <ResponsiveContainer width="100%" height="100%">
          {chartType === 'line' ? (
            <LineChart data={chartData}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="date" />
              <YAxis />
              <Tooltip />
              <Legend />
              <Line 
                type="monotone" 
                dataKey="views" 
                stroke="#3b82f6" 
                strokeWidth={2}
                name="Views"
              />
              <Line 
                type="monotone" 
                dataKey="unique_views" 
                stroke="#10b981" 
                strokeWidth={2}
                name="Unique Views"
              />
              <Line 
                type="monotone" 
                dataKey="tour_requests" 
                stroke="#8b5cf6" 
                strokeWidth={2}
                name="Tour Requests"
              />
            </LineChart>
          ) : (
            <BarChart data={chartData}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="date" />
              <YAxis />
              <Tooltip />
              <Legend />
              <Bar dataKey="views" fill="#3b82f6" name="Views" />
              <Bar dataKey="unique_views" fill="#10b981" name="Unique Views" />
              <Bar dataKey="tour_requests" fill="#8b5cf6" name="Tour Requests" />
            </BarChart>
          )}
        </ResponsiveContainer>
      </div>

      {/* Geographic Distribution */}
      <div className="grid md:grid-cols-2 gap-6">
        <Card>
          <CardHeader>
            <CardTitle className="text-lg">Top Countries</CardTitle>
            <CardDescription>Views by country</CardDescription>
          </CardHeader>
          <CardContent>
            <div className="space-y-3">
              {Object.entries(performanceData.geographic_data.top_countries)
                .sort(([,a], [,b]) => b - a)
                .slice(0, 5)
                .map(([country, views]) => (
                  <div key={country} className="flex items-center justify-between">
                    <span className="text-sm font-medium">{country}</span>
                    <div className="flex items-center space-x-2">
                      <div 
                        className="h-2 bg-blue-500 rounded"
                        style={{ 
                          width: `${(views / Math.max(...Object.values(performanceData.geographic_data.top_countries))) * 100}px` 
                        }}
                      ></div>
                      <span className="text-sm text-gray-600">{views}</span>
                    </div>
                  </div>
                ))}
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="text-lg">Top Cities</CardTitle>
            <CardDescription>Views by city</CardDescription>
          </CardHeader>
          <CardContent>
            <div className="space-y-3">
              {Object.entries(performanceData.geographic_data.top_cities)
                .sort(([,a], [,b]) => b - a)
                .slice(0, 5)
                .map(([city, views]) => (
                  <div key={city} className="flex items-center justify-between">
                    <span className="text-sm font-medium">{city}</span>
                    <div className="flex items-center space-x-2">
                      <div 
                        className="h-2 bg-green-500 rounded"
                        style={{ 
                          width: `${(views / Math.max(...Object.values(performanceData.geographic_data.top_cities))) * 100}px` 
                        }}
                      ></div>
                      <span className="text-sm text-gray-600">{views}</span>
                    </div>
                  </div>
                ))}
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Additional Metrics */}
      <div className="grid md:grid-cols-3 gap-4">
        <div className="text-center p-4 border rounded-lg">
          <Phone className="h-6 w-6 text-gray-600 mx-auto mb-2" />
          <div className="text-xl font-bold">{performanceData.metrics.contact_requests}</div>
          <div className="text-sm text-gray-600">Contact Requests</div>
        </div>

        <div className="text-center p-4 border rounded-lg">
          <div className="text-xl font-bold">{performanceData.metrics.favorites_added}</div>
          <div className="text-sm text-gray-600">Added to Favorites</div>
        </div>

        <div className="text-center p-4 border rounded-lg">
          <div className="text-xl font-bold">{Math.floor(performanceData.metrics.avg_view_duration / 60)}m {performanceData.metrics.avg_view_duration % 60}s</div>
          <div className="text-sm text-gray-600">Avg. View Duration</div>
        </div>
      </div>
    </div>
  )
}
