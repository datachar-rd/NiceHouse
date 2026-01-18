'use client'

import React, { useState, useEffect } from 'react'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { getMarketInsights, type MarketInsightsResponse, type MarketInsight } from '@/lib/api/analytics'
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer, LineChart, Line, PieChart, Pie, Cell } from 'recharts'
import { TrendingUp, TrendingDown, Home, DollarSign, Eye, Clock, MapPin } from 'lucide-react'

const COLORS = ['#3b82f6', '#10b981', '#f59e0b', '#ef4444', '#8b5cf6']

export function MarketInsightsDisplay() {
  const [insightsData, setInsightsData] = useState<MarketInsightsResponse | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [selectedLocation, setSelectedLocation] = useState<string>('')
  const [selectedMetric, setSelectedMetric] = useState<'price' | 'activity' | 'inventory'>('price')

  useEffect(() => {
    loadInsightsData()
  }, [selectedLocation])

  const loadInsightsData = async () => {
    try {
      setLoading(true)
      const data = await getMarketInsights(selectedLocation || undefined)
      setInsightsData(data)
    } catch (err) {
      setError('Error loading market insights')
      console.error('Market insights error:', err)
    } finally {
      setLoading(false)
    }
  }

  const formatCurrency = (amount: number) => {
    return new Intl.NumberFormat('en-US', {
      style: 'currency',
      currency: 'USD',
      minimumFractionDigits: 0,
      maximumFractionDigits: 0
    }).format(amount)
  }

  const formatTrend = (trend: number) => {
    const isPositive = trend > 0
    const TrendIcon = isPositive ? TrendingUp : TrendingDown
    const colorClass = isPositive ? 'text-green-600' : 'text-red-600'
    
    return (
      <div className={`flex items-center space-x-1 ${colorClass}`}>
        <TrendIcon className="h-4 w-4" />
        <span className="text-sm font-medium">{Math.abs(trend).toFixed(1)}%</span>
      </div>
    )
  }

  const getChartData = () => {
    if (!insightsData) return []
    
    return insightsData.insights.map(insight => ({
      location: insight.location,
      avg_price: insight.avg_price || 0,
      total_views: insight.total_views,
      total_properties: insight.total_properties,
      price_trend: insight.price_trend || 0,
      activity_trend: insight.activity_trend || 0,
      views_per_property: insight.views_per_property || 0,
      time_on_market: insight.time_on_market_avg || 0
    }))
  }

  const getPropertyTypeData = (insight: MarketInsight) => {
    return Object.entries(insight.property_type_distribution).map(([type, count]) => ({
      name: type.charAt(0).toUpperCase() + type.slice(1),
      value: count,
      percentage: ((count / insight.total_properties) * 100).toFixed(1)
    }))
  }

  if (loading) {
    return (
      <div className="space-y-4">
        <div className="flex items-center justify-between">
          <div className="h-6 bg-gray-200 rounded w-32 animate-pulse"></div>
          <div className="h-10 bg-gray-200 rounded w-32 animate-pulse"></div>
        </div>
        <div className="grid grid-cols-2 gap-4">
          {[...Array(4)].map((_, i) => (
            <div key={i} className="h-20 bg-gray-200 rounded animate-pulse"></div>
          ))}
        </div>
        <div className="h-64 bg-gray-200 rounded animate-pulse"></div>
      </div>
    )
  }

  if (error || !insightsData) {
    return (
      <div className="text-center py-8">
        <p className="text-red-600 mb-4">{error || 'No data available'}</p>
        <Button onClick={loadInsightsData}>Try Again</Button>
      </div>
    )
  }

  const chartData = getChartData()
  const mainInsight = insightsData.insights[0] // Primary market data

  return (
    <div className="space-y-6">
      {/* Controls */}
      <div className="flex items-center justify-between flex-wrap gap-4">
        <h3 className="text-lg font-semibold">Market Insights</h3>
        <div className="flex items-center space-x-2">
          <Select value={selectedLocation || undefined} onValueChange={(v) => setSelectedLocation(v === 'any' ? '' : v)}>
            <SelectTrigger className="w-40">
              <SelectValue placeholder="All Locations" />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="any">All Locations</SelectItem>
              <SelectItem value="Santo Domingo">Santo Domingo</SelectItem>
              <SelectItem value="Santiago">Santiago</SelectItem>
              <SelectItem value="Puerto Plata">Puerto Plata</SelectItem>
              <SelectItem value="La Romana">La Romana</SelectItem>
            </SelectContent>
          </Select>
          
          <Select value={selectedMetric} onValueChange={(value: any) => setSelectedMetric(value)}>
            <SelectTrigger className="w-32">
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="price">Price</SelectItem>
              <SelectItem value="activity">Activity</SelectItem>
              <SelectItem value="inventory">Inventory</SelectItem>
            </SelectContent>
          </Select>
        </div>
      </div>

      {/* Key Market Metrics */}
      {mainInsight && (
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          <div className="text-center p-4 bg-blue-50 rounded-lg">
            <DollarSign className="h-6 w-6 text-blue-600 mx-auto mb-2" />
            <div className="text-lg font-bold text-blue-600">
              {formatCurrency(mainInsight.avg_price || 0)}
            </div>
            <div className="text-sm text-gray-600">Avg. Price</div>
            {mainInsight.price_trend && (
              <div className="mt-1">{formatTrend(mainInsight.price_trend)}</div>
            )}
          </div>

          <div className="text-center p-4 bg-green-50 rounded-lg">
            <Home className="h-6 w-6 text-green-600 mx-auto mb-2" />
            <div className="text-lg font-bold text-green-600">
              {mainInsight.total_properties.toLocaleString()}
            </div>
            <div className="text-sm text-gray-600">Properties</div>
            <div className="text-xs text-gray-500 mt-1">
              +{mainInsight.new_properties} new
            </div>
          </div>

          <div className="text-center p-4 bg-purple-50 rounded-lg">
            <Eye className="h-6 w-6 text-purple-600 mx-auto mb-2" />
            <div className="text-lg font-bold text-purple-600">
              {Math.round(mainInsight.views_per_property || 0)}
            </div>
            <div className="text-sm text-gray-600">Views/Property</div>
            {mainInsight.activity_trend && (
              <div className="mt-1">{formatTrend(mainInsight.activity_trend)}</div>
            )}
          </div>

          <div className="text-center p-4 bg-orange-50 rounded-lg">
            <Clock className="h-6 w-6 text-orange-600 mx-auto mb-2" />
            <div className="text-lg font-bold text-orange-600">
              {mainInsight.time_on_market_avg || 0}
            </div>
            <div className="text-sm text-gray-600">Days on Market</div>
          </div>
        </div>
      )}

      {/* Market Comparison Chart */}
      {chartData.length > 1 && (
        <Card>
          <CardHeader>
            <CardTitle className="text-base">Market Comparison</CardTitle>
            <CardDescription>Compare metrics across different locations</CardDescription>
          </CardHeader>
          <CardContent>
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                {selectedMetric === 'price' ? (
                  <BarChart data={chartData}>
                    <CartesianGrid strokeDasharray="3 3" />
                    <XAxis dataKey="location" />
                    <YAxis tickFormatter={(value: number) => `$${(value / 1000).toFixed(0)}K`} />
                    <Tooltip formatter={(value: any) => formatCurrency(value as number)} />
                    <Bar dataKey="avg_price" fill="#3b82f6" name="Average Price" />
                  </BarChart>
                ) : selectedMetric === 'activity' ? (
                  <BarChart data={chartData}>
                    <CartesianGrid strokeDasharray="3 3" />
                    <XAxis dataKey="location" />
                    <YAxis />
                    <Tooltip />
                    <Bar dataKey="total_views" fill="#10b981" name="Total Views" />
                    <Bar dataKey="views_per_property" fill="#8b5cf6" name="Views per Property" />
                  </BarChart>
                ) : (
                  <BarChart data={chartData}>
                    <CartesianGrid strokeDasharray="3 3" />
                    <XAxis dataKey="location" />
                    <YAxis />
                    <Tooltip />
                    <Bar dataKey="total_properties" fill="#f59e0b" name="Total Properties" />
                  </BarChart>
                )}
              </ResponsiveContainer>
            </div>
          </CardContent>
        </Card>
      )}

      {/* Property Type Distribution */}
      {mainInsight && (
        <Card>
          <CardHeader>
            <CardTitle className="text-base">Property Type Distribution</CardTitle>
            <CardDescription>
              Market composition in {mainInsight.location}
            </CardDescription>
          </CardHeader>
          <CardContent>
            <div className="grid md:grid-cols-2 gap-6">
              <div className="h-48">
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie
                      data={getPropertyTypeData(mainInsight)}
                      cx="50%"
                      cy="50%"
                      innerRadius={40}
                      outerRadius={80}
                      paddingAngle={5}
                      dataKey="value"
                    >
                      {getPropertyTypeData(mainInsight).map((entry, index) => (
                        <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                      ))}
                    </Pie>
                    <Tooltip formatter={(value: any, name: any, props: any) => [
                      `${value} properties (${props.payload?.percentage || 0}%)`,
                      name
                    ]} />
                    <Legend />
                  </PieChart>
                </ResponsiveContainer>
              </div>
              
              <div className="space-y-3">
                {getPropertyTypeData(mainInsight).map((type, index) => (
                  <div key={type.name} className="flex items-center justify-between">
                    <div className="flex items-center space-x-2">
                      <div 
                        className="w-4 h-4 rounded"
                        style={{ backgroundColor: COLORS[index % COLORS.length] }}
                      ></div>
                      <span className="text-sm font-medium">{type.name}</span>
                    </div>
                    <div className="text-right">
                      <div className="text-sm font-bold">{type.value}</div>
                      <div className="text-xs text-gray-500">{type.percentage}%</div>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </CardContent>
        </Card>
      )}

      {/* Market Details */}
      <div className="grid md:grid-cols-2 gap-6">
        {insightsData.insights.map((insight, index) => (
          <Card key={insight.location}>
            <CardHeader>
              <CardTitle className="text-base flex items-center space-x-2">
                <MapPin className="h-4 w-4" />
                <span>{insight.location}</span>
              </CardTitle>
              <CardDescription>{insight.location_type}</CardDescription>
            </CardHeader>
            <CardContent className="space-y-3">
              <div className="grid grid-cols-2 gap-4 text-sm">
                <div>
                  <span className="text-gray-600">Avg. Price:</span>
                  <div className="font-medium">
                    {insight.avg_price ? formatCurrency(insight.avg_price) : 'N/A'}
                  </div>
                </div>
                <div>
                  <span className="text-gray-600">Median Price:</span>
                  <div className="font-medium">
                    {insight.median_price ? formatCurrency(insight.median_price) : 'N/A'}
                  </div>
                </div>
                <div>
                  <span className="text-gray-600">Properties:</span>
                  <div className="font-medium">{insight.total_properties}</div>
                </div>
                <div>
                  <span className="text-gray-600">New This Month:</span>
                  <div className="font-medium text-green-600">+{insight.new_properties}</div>
                </div>
                <div>
                  <span className="text-gray-600">Total Views:</span>
                  <div className="font-medium">{insight.total_views.toLocaleString()}</div>
                </div>
                <div>
                  <span className="text-gray-600">Avg. Time on Market:</span>
                  <div className="font-medium">{insight.time_on_market_avg || 0} days</div>
                </div>
              </div>
              
              {/* Trends */}
              <div className="flex items-center justify-between pt-3 border-t">
                <div className="text-center">
                  <div className="text-xs text-gray-600">Price Trend</div>
                  {insight.price_trend ? formatTrend(insight.price_trend) : (
                    <span className="text-xs text-gray-400">N/A</span>
                  )}
                </div>
                <div className="text-center">
                  <div className="text-xs text-gray-600">Activity Trend</div>
                  {insight.activity_trend ? formatTrend(insight.activity_trend) : (
                    <span className="text-xs text-gray-400">N/A</span>
                  )}
                </div>
              </div>
            </CardContent>
          </Card>
        ))}
      </div>
    </div>
  )
}
