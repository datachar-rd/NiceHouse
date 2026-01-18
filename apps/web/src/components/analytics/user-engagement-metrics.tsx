'use client'

import React, { useState, useEffect } from 'react'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { getUserEngagement, type UserEngagementResponse } from '@/lib/api/analytics'
import { PieChart, Pie, Cell, ResponsiveContainer, Tooltip, Legend, BarChart, Bar, XAxis, YAxis, CartesianGrid } from 'recharts'
import { Clock, Smartphone, Monitor, Tablet, Activity, Search, MessageCircle } from 'lucide-react'

interface UserEngagementMetricsProps {
  userId?: string
}

const COLORS = ['#3b82f6', '#10b981', '#f59e0b', '#ef4444', '#8b5cf6']

const DEVICE_ICONS = {
  mobile: Smartphone,
  desktop: Monitor,
  tablet: Tablet
}

export function UserEngagementMetrics({ userId = 'user-1' }: UserEngagementMetricsProps) {
  const [engagementData, setEngagementData] = useState<UserEngagementResponse | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [selectedPeriod, setSelectedPeriod] = useState('30')

  useEffect(() => {
    loadEngagementData()
  }, [userId, selectedPeriod])

  const loadEngagementData = async () => {
    try {
      setLoading(true)
      const data = await getUserEngagement(userId, parseInt(selectedPeriod))
      setEngagementData(data)
    } catch (err) {
      setError('Error loading engagement data')
      console.error('Engagement data error:', err)
    } finally {
      setLoading(false)
    }
  }

  const formatDeviceData = (deviceUsage: Record<string, number>) => {
    return Object.entries(deviceUsage).map(([device, percentage]) => ({
      name: device.charAt(0).toUpperCase() + device.slice(1),
      value: percentage,
      device
    }))
  }

  const formatActivityData = () => {
    if (!engagementData) return []
    
    const { summary } = engagementData
    return [
      { name: 'Properties Viewed', value: summary.total_properties_viewed, color: '#3b82f6' },
      { name: 'Searches', value: summary.total_searches, color: '#10b981' },
      { name: 'Tours Requested', value: summary.total_tours_requested, color: '#8b5cf6' },
      { name: 'Messages Sent', value: summary.total_messages_sent, color: '#f59e0b' }
    ]
  }

  const formatSessionDuration = (seconds: number) => {
    const minutes = Math.floor(seconds / 60)
    const remainingSeconds = seconds % 60
    return `${minutes}m ${remainingSeconds}s`
  }

  const getDayName = (dayIndex: number) => {
    const days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
    return days[dayIndex] || 'Unknown'
  }

  const getHourFormat = (hour: number) => {
    if (hour === 0) return '12 AM'
    if (hour < 12) return `${hour} AM`
    if (hour === 12) return '12 PM'
    return `${hour - 12} PM`
  }

  if (loading) {
    return (
      <div className="space-y-4">
        <div className="flex items-center justify-between">
          <div className="h-6 bg-gray-200 rounded w-32 animate-pulse"></div>
          <div className="h-10 bg-gray-200 rounded w-24 animate-pulse"></div>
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

  if (error || !engagementData) {
    return (
      <div className="text-center py-8">
        <p className="text-red-600 mb-4">{error || 'No data available'}</p>
        <Button onClick={loadEngagementData}>Try Again</Button>
      </div>
    )
  }

  const deviceData = formatDeviceData(engagementData.behavioral_patterns.device_usage)
  const activityData = formatActivityData()

  return (
    <div className="space-y-6">
      {/* Period Selector */}
      <div className="flex items-center justify-between">
        <h3 className="text-lg font-semibold">User Engagement</h3>
        <Select value={selectedPeriod || undefined} onValueChange={setSelectedPeriod}>
          <SelectTrigger className="w-32">
            <SelectValue placeholder="Select period" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="7">7 days</SelectItem>
            <SelectItem value="30">30 days</SelectItem>
            <SelectItem value="90">90 days</SelectItem>
          </SelectContent>
        </Select>
      </div>

      {/* Key Metrics */}
      <div className="grid grid-cols-2 gap-4">
        <div className="text-center p-4 bg-blue-50 rounded-lg">
          <Activity className="h-6 w-6 text-blue-600 mx-auto mb-2" />
          <div className="text-xl font-bold text-blue-600">
            {engagementData.summary.total_sessions}
          </div>
          <div className="text-sm text-gray-600">Sessions</div>
        </div>

        <div className="text-center p-4 bg-green-50 rounded-lg">
          <Clock className="h-6 w-6 text-green-600 mx-auto mb-2" />
          <div className="text-xl font-bold text-green-600">
            {formatSessionDuration(engagementData.summary.avg_session_duration)}
          </div>
          <div className="text-sm text-gray-600">Avg. Session</div>
        </div>

        <div className="text-center p-4 bg-purple-50 rounded-lg">
          <Search className="h-6 w-6 text-purple-600 mx-auto mb-2" />
          <div className="text-xl font-bold text-purple-600">
            {engagementData.summary.total_searches}
          </div>
          <div className="text-sm text-gray-600">Searches</div>
        </div>

        <div className="text-center p-4 bg-orange-50 rounded-lg">
          <MessageCircle className="h-6 w-6 text-orange-600 mx-auto mb-2" />
          <div className="text-xl font-bold text-orange-600">
            {engagementData.summary.total_messages_sent}
          </div>
          <div className="text-sm text-gray-600">Messages</div>
        </div>
      </div>

      {/* Device Usage Chart */}
      <Card>
        <CardHeader>
          <CardTitle className="text-base">Device Usage</CardTitle>
          <CardDescription>How users access your properties</CardDescription>
        </CardHeader>
        <CardContent>
          <div className="h-48">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={deviceData}
                  cx="50%"
                  cy="50%"
                  innerRadius={40}
                  outerRadius={80}
                  paddingAngle={5}
                  dataKey="value"
                >
                  {deviceData.map((entry, index) => (
                    <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip formatter={(value: any) => `${value}%`} />
                <Legend />
              </PieChart>
            </ResponsiveContainer>
          </div>
          
          {/* Device Breakdown */}
          <div className="mt-4 space-y-2">
            {deviceData.map((device, index) => {
              const IconComponent = DEVICE_ICONS[device.device as keyof typeof DEVICE_ICONS] || Monitor
              return (
                <div key={device.name} className="flex items-center justify-between">
                  <div className="flex items-center space-x-2">
                    <IconComponent className="h-4 w-4 text-gray-600" />
                    <span className="text-sm">{device.name}</span>
                  </div>
                  <div className="flex items-center space-x-2">
                    <div 
                      className="w-12 h-2 rounded"
                      style={{ backgroundColor: COLORS[index % COLORS.length] }}
                    ></div>
                    <span className="text-sm font-medium">{device.value}%</span>
                  </div>
                </div>
              )
            })}
          </div>
        </CardContent>
      </Card>

      {/* Activity Breakdown */}
      <Card>
        <CardHeader>
          <CardTitle className="text-base">Activity Breakdown</CardTitle>
          <CardDescription>User actions during the period</CardDescription>
        </CardHeader>
        <CardContent>
          <div className="h-48">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={activityData} layout="horizontal">
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis type="number" />
                <YAxis dataKey="name" type="category" width={100} />
                <Tooltip />
                <Bar dataKey="value" fill="#3b82f6" />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </CardContent>
      </Card>

      {/* Behavioral Patterns */}
      <div className="grid md:grid-cols-2 gap-4">
        <Card>
          <CardHeader>
            <CardTitle className="text-base">Usage Patterns</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="flex items-center justify-between">
              <span className="text-sm text-gray-600">Most Active Day</span>
              <span className="font-medium">
                {engagementData.behavioral_patterns.most_active_day !== undefined
                  ? getDayName(engagementData.behavioral_patterns.most_active_day)
                  : 'N/A'}
              </span>
            </div>
            
            <div className="flex items-center justify-between">
              <span className="text-sm text-gray-600">Most Active Hour</span>
              <span className="font-medium">
                {engagementData.behavioral_patterns.most_active_hour !== undefined
                  ? getHourFormat(engagementData.behavioral_patterns.most_active_hour)
                  : 'N/A'}
              </span>
            </div>
            
            <div className="flex items-center justify-between">
              <span className="text-sm text-gray-600">Pages per Session</span>
              <span className="font-medium">
                {engagementData.summary.avg_pages_per_session.toFixed(1)}
              </span>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="text-base">Preferences</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div>
              <span className="text-sm text-gray-600">Preferred Property Types</span>
              <div className="mt-2 flex flex-wrap gap-2">
                {engagementData.behavioral_patterns.preferred_property_types.map((type) => (
                  <span 
                    key={type} 
                    className="px-2 py-1 bg-blue-100 text-blue-800 text-xs rounded-full"
                  >
                    {type.charAt(0).toUpperCase() + type.slice(1)}
                  </span>
                ))}
              </div>
            </div>
            
            <div>
              <span className="text-sm text-gray-600">Price Range</span>
              <div className="mt-1 text-sm font-medium">
                ${engagementData.behavioral_patterns.avg_price_range.min?.toLocaleString()} - 
                ${engagementData.behavioral_patterns.avg_price_range.max?.toLocaleString()}
              </div>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Recent Activity Timeline */}
      {engagementData.activity_timeline.length > 0 && (
        <Card>
          <CardHeader>
            <CardTitle className="text-base">Recent Activity</CardTitle>
            <CardDescription>Latest user interactions</CardDescription>
          </CardHeader>
          <CardContent>
            <div className="space-y-3">
              {engagementData.activity_timeline.slice(0, 5).map((activity, index) => (
                <div key={index} className="flex items-center space-x-3 p-3 border rounded-lg">
                  <div className="w-2 h-2 bg-blue-500 rounded-full"></div>
                  <div className="flex-1">
                    <p className="text-sm font-medium">{activity.event_name}</p>
                    <div className="flex items-center space-x-2 text-xs text-gray-500 mt-1">
                      <span>{new Date(activity.timestamp).toLocaleString()}</span>
                      {activity.device_type && (
                        <>
                          <span>•</span>
                          <span>{activity.device_type}</span>
                        </>
                      )}
                    </div>
                  </div>
                  {activity.property_id && (
                    <div className="text-xs text-gray-400">
                      {activity.property_id.slice(0, 8)}...
                    </div>
                  )}
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  )
}
