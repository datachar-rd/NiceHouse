/**
 * Geospatial Performance Dashboard
 * Real-time monitoring of geospatial search performance and system health
 */

'use client';

import React, { useState, useEffect } from 'react';
import { useQuery } from '@tanstack/react-query';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { Progress } from '@/components/ui/progress';
import { 
  Activity,
  Database,
  MapPin,
  Search,
  Timer,
  TrendingUp,
  AlertTriangle,
  CheckCircle,
  XCircle,
  BarChart3,
  Map,
  Users,
  Zap
} from 'lucide-react';
import { 
  LineChart, 
  Line, 
  BarChart, 
  Bar, 
  XAxis, 
  YAxis, 
  CartesianGrid, 
  Tooltip, 
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell
} from 'recharts';

interface PerformanceMetrics {
  query_performance: {
    avg_response_time_ms: number;
    total_queries_today: number;
    queries_per_hour: number;
    success_rate_percent: number;
    slow_queries_count: number;
  };
  search_analytics: {
    popular_search_types: Array<{ type: string; count: number; percentage: number }>;
    popular_areas: Array<{ area: string; searches: number; avg_results: number }>;
    average_radius_km: number;
    bbox_searches_ratio: number;
  };
  system_health: {
    database_connections: number;
    spatial_index_health: number;
    cache_hit_ratio: number;
    memory_usage_percent: number;
    cpu_usage_percent: number;
  };
  geographic_distribution: {
    provinces: Array<{ name: string; searches: number; properties: number }>;
    poi_categories: Array<{ category: string; searches: number }>;
  };
  performance_history: Array<{
    timestamp: string;
    avg_response_time: number;
    queries_count: number;
    error_rate: number;
  }>;
}

interface OptimizationStatus {
  last_optimization: string;
  spatial_indexes_status: 'healthy' | 'warning' | 'critical';
  statistics_updated: string;
  vacuum_needed: boolean;
  recommendations: Array<{
    type: string;
    priority: 'high' | 'medium' | 'low';
    description: string;
    action: string;
  }>;
}

const API_BASE = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1';

export default function GeoPerformanceDashboard() {
  const [timeRange, setTimeRange] = useState<'1h' | '6h' | '24h' | '7d'>('24h');
  const [autoRefresh, setAutoRefresh] = useState(true);

  // Fetch performance metrics
  const { data: metrics, isLoading: metricsLoading, refetch: refetchMetrics } = useQuery<PerformanceMetrics>({
    queryKey: ['geo-performance-metrics', timeRange],
    queryFn: async () => {
      const response = await fetch(`${API_BASE}/admin/geo/performance?range=${timeRange}`);
      if (!response.ok) throw new Error('Failed to fetch metrics');
      return response.json();
    },
    refetchInterval: autoRefresh ? 30000 : false, // Refresh every 30 seconds if enabled
    staleTime: 20000
  });

  // Fetch optimization status
  const { data: optimization, isLoading: optimizationLoading } = useQuery<OptimizationStatus>({
    queryKey: ['geo-optimization-status'],
    queryFn: async () => {
      const response = await fetch(`${API_BASE}/admin/geo/optimization-status`);
      if (!response.ok) throw new Error('Failed to fetch optimization status');
      return response.json();
    },
    refetchInterval: autoRefresh ? 60000 : false, // Refresh every minute
    staleTime: 45000
  });

  const runOptimization = async () => {
    try {
      const response = await fetch(`${API_BASE}/admin/geo/optimize`, { method: 'POST' });
      if (!response.ok) throw new Error('Optimization failed');
      // Refresh data after optimization
      setTimeout(() => {
        refetchMetrics();
      }, 2000);
    } catch (error) {
      console.error('Optimization error:', error);
    }
  };

  const getHealthColor = (value: number, thresholds: { good: number; warning: number }) => {
    if (value >= thresholds.good) return 'text-green-600';
    if (value >= thresholds.warning) return 'text-yellow-600';
    return 'text-red-600';
  };

  const getHealthIcon = (status: string) => {
    switch (status) {
      case 'healthy': return <CheckCircle className="h-4 w-4 text-green-600" />;
      case 'warning': return <AlertTriangle className="h-4 w-4 text-yellow-600" />;
      case 'critical': return <XCircle className="h-4 w-4 text-red-600" />;
      default: return <Activity className="h-4 w-4 text-gray-400" />;
    }
  };

  const COLORS = ['#0088FE', '#00C49F', '#FFBB28', '#FF8042', '#8884d8'];

  if (metricsLoading || optimizationLoading) {
    return (
      <div className="p-6">
        <div className="animate-pulse space-y-4">
          <div className="h-8 bg-gray-200 rounded w-64"></div>
          <div className="grid grid-cols-4 gap-4">
            {[1, 2, 3, 4].map(i => (
              <div key={i} className="h-32 bg-gray-200 rounded"></div>
            ))}
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="p-6 space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold">Geospatial Performance Dashboard</h1>
          <p className="text-muted-foreground">
            Real-time monitoring of PostGIS spatial search performance
          </p>
        </div>
        
        <div className="flex items-center gap-4">
          <div className="flex items-center gap-2">
            <label className="text-sm">Time Range:</label>
            <select 
              value={timeRange} 
              onChange={(e) => setTimeRange(e.target.value as any)}
              className="border rounded px-2 py-1 text-sm"
            >
              <option value="1h">Last Hour</option>
              <option value="6h">Last 6 Hours</option>
              <option value="24h">Last 24 Hours</option>
              <option value="7d">Last 7 Days</option>
            </select>
          </div>
          
          <Button 
            onClick={() => setAutoRefresh(!autoRefresh)}
            variant={autoRefresh ? "default" : "outline"}
            size="sm"
          >
            <Activity className="h-4 w-4 mr-2" />
            Auto Refresh {autoRefresh ? 'On' : 'Off'}
          </Button>
          
          <Button onClick={runOptimization} size="sm">
            <Zap className="h-4 w-4 mr-2" />
            Optimize Now
          </Button>
        </div>
      </div>

      {/* Key Metrics Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Avg Response Time</CardTitle>
            <Timer className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">
              {metrics?.query_performance.avg_response_time_ms || 0}ms
            </div>
            <p className={`text-xs ${getHealthColor(
              metrics?.query_performance.avg_response_time_ms || 0, 
              { good: 100, warning: 200 }
            )}`}>
              Target: &lt; 100ms
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Success Rate</CardTitle>
            <CheckCircle className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">
              {metrics?.query_performance.success_rate_percent || 0}%
            </div>
            <Progress 
              value={metrics?.query_performance.success_rate_percent || 0} 
              className="mt-2"
            />
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Queries Today</CardTitle>
            <Search className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">
              {metrics?.query_performance.total_queries_today?.toLocaleString() || 0}
            </div>
            <p className="text-xs text-muted-foreground">
              {metrics?.query_performance.queries_per_hour || 0}/hour avg
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">System Health</CardTitle>
            {getHealthIcon(optimization?.spatial_indexes_status || 'healthy')}
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">
              {metrics?.system_health.spatial_index_health || 0}%
            </div>
            <p className="text-xs text-muted-foreground">
              Spatial indexes healthy
            </p>
          </CardContent>
        </Card>
      </div>

      <Tabs defaultValue="performance" className="space-y-4">
        <TabsList>
          <TabsTrigger value="performance">Performance</TabsTrigger>
          <TabsTrigger value="analytics">Search Analytics</TabsTrigger>
          <TabsTrigger value="geographic">Geographic</TabsTrigger>
          <TabsTrigger value="system">System Health</TabsTrigger>
          <TabsTrigger value="optimization">Optimization</TabsTrigger>
        </TabsList>

        <TabsContent value="performance" className="space-y-4">
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <Card>
              <CardHeader>
                <CardTitle>Response Time Trend</CardTitle>
              </CardHeader>
              <CardContent>
                <ResponsiveContainer width="100%" height={300}>
                  <LineChart data={metrics?.performance_history || []}>
                    <CartesianGrid strokeDasharray="3 3" />
                    <XAxis 
                      dataKey="timestamp" 
                      tickFormatter={(value) => new Date(value).toLocaleTimeString()}
                    />
                    <YAxis />
                    <Tooltip 
                      labelFormatter={(value) => new Date(value).toLocaleString()}
                    />
                    <Line 
                      type="monotone" 
                      dataKey="avg_response_time" 
                      stroke="#8884d8" 
                      strokeWidth={2}
                      name="Avg Response Time (ms)"
                    />
                  </LineChart>
                </ResponsiveContainer>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>Query Volume & Errors</CardTitle>
              </CardHeader>
              <CardContent>
                <ResponsiveContainer width="100%" height={300}>
                  <BarChart data={metrics?.performance_history || []}>
                    <CartesianGrid strokeDasharray="3 3" />
                    <XAxis 
                      dataKey="timestamp" 
                      tickFormatter={(value) => new Date(value).toLocaleTimeString()}
                    />
                    <YAxis />
                    <Tooltip 
                      labelFormatter={(value) => new Date(value).toLocaleString()}
                    />
                    <Bar dataKey="queries_count" fill="#8884d8" name="Queries" />
                    <Bar dataKey="error_rate" fill="#ff8042" name="Error Rate %" />
                  </BarChart>
                </ResponsiveContainer>
              </CardContent>
            </Card>
          </div>
        </TabsContent>

        <TabsContent value="analytics" className="space-y-4">
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <Card>
              <CardHeader>
                <CardTitle>Popular Search Types</CardTitle>
              </CardHeader>
              <CardContent>
                <ResponsiveContainer width="100%" height={300}>
                  <PieChart>
                    <Pie
                      data={metrics?.search_analytics.popular_search_types || []}
                      cx="50%"
                      cy="50%"
                      labelLine={false}
                      label={({ type, percentage }) => `${type} (${percentage}%)`}
                      outerRadius={80}
                      fill="#8884d8"
                      dataKey="count"
                    >
                      {(metrics?.search_analytics.popular_search_types || []).map((entry, index) => (
                        <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                      ))}
                    </Pie>
                    <Tooltip />
                  </PieChart>
                </ResponsiveContainer>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>Popular Search Areas</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="space-y-3">
                  {(metrics?.search_analytics.popular_areas || []).slice(0, 8).map((area, index) => (
                    <div key={area.area} className="flex items-center justify-between">
                      <div className="flex items-center gap-2">
                        <MapPin className="h-4 w-4 text-muted-foreground" />
                        <span className="font-medium">{area.area}</span>
                      </div>
                      <div className="flex items-center gap-4">
                        <span className="text-sm text-muted-foreground">
                          {area.searches} searches
                        </span>
                        <Badge variant="outline">
                          {area.avg_results} avg results
                        </Badge>
                      </div>
                    </div>
                  ))}
                </div>
              </CardContent>
            </Card>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            <Card>
              <CardHeader>
                <CardTitle>Avg Search Radius</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="text-2xl font-bold">
                  {metrics?.search_analytics.average_radius_km || 0}km
                </div>
                <p className="text-xs text-muted-foreground">
                  Average radius for circular searches
                </p>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>BBox Search Ratio</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="text-2xl font-bold">
                  {(metrics?.search_analytics.bbox_searches_ratio || 0) * 100}%
                </div>
                <p className="text-xs text-muted-foreground">
                  Percentage of bounding box searches
                </p>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>Cache Hit Rate</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="text-2xl font-bold">
                  {metrics?.system_health.cache_hit_ratio || 0}%
                </div>
                <Progress 
                  value={metrics?.system_health.cache_hit_ratio || 0} 
                  className="mt-2"
                />
              </CardContent>
            </Card>
          </div>
        </TabsContent>

        <TabsContent value="geographic" className="space-y-4">
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <Card>
              <CardHeader>
                <CardTitle>Searches by Province</CardTitle>
              </CardHeader>
              <CardContent>
                <ResponsiveContainer width="100%" height={300}>
                  <BarChart data={metrics?.geographic_distribution.provinces || []}>
                    <CartesianGrid strokeDasharray="3 3" />
                    <XAxis dataKey="name" angle={-45} textAnchor="end" height={80} />
                    <YAxis />
                    <Tooltip />
                    <Bar dataKey="searches" fill="#8884d8" name="Searches" />
                  </BarChart>
                </ResponsiveContainer>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>POI Category Popularity</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="space-y-3">
                  {(metrics?.geographic_distribution.poi_categories || []).map((poi, index) => (
                    <div key={poi.category} className="flex items-center justify-between">
                      <span className="font-medium capitalize">{poi.category}</span>
                      <div className="flex items-center gap-2">
                        <div 
                          className="h-3 bg-blue-500 rounded"
                          style={{ 
                            width: `${(poi.searches / Math.max(...(metrics?.geographic_distribution.poi_categories || []).map(p => p.searches))) * 100}px` 
                          }}
                        />
                        <span className="text-sm text-muted-foreground">
                          {poi.searches}
                        </span>
                      </div>
                    </div>
                  ))}
                </div>
              </CardContent>
            </Card>
          </div>
        </TabsContent>

        <TabsContent value="system" className="space-y-4">
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
            <Card>
              <CardHeader>
                <CardTitle>Database Connections</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="text-2xl font-bold">
                  {metrics?.system_health.database_connections || 0}
                </div>
                <p className="text-xs text-muted-foreground">Active connections</p>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>Memory Usage</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="text-2xl font-bold">
                  {metrics?.system_health.memory_usage_percent || 0}%
                </div>
                <Progress 
                  value={metrics?.system_health.memory_usage_percent || 0} 
                  className="mt-2"
                />
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>CPU Usage</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="text-2xl font-bold">
                  {metrics?.system_health.cpu_usage_percent || 0}%
                </div>
                <Progress 
                  value={metrics?.system_health.cpu_usage_percent || 0} 
                  className="mt-2"
                />
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>Spatial Index Health</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="text-2xl font-bold">
                  {metrics?.system_health.spatial_index_health || 0}%
                </div>
                <div className="flex items-center gap-2 mt-2">
                  {getHealthIcon(optimization?.spatial_indexes_status || 'healthy')}
                  <span className="text-xs capitalize">
                    {optimization?.spatial_indexes_status || 'healthy'}
                  </span>
                </div>
              </CardContent>
            </Card>
          </div>
        </TabsContent>

        <TabsContent value="optimization" className="space-y-4">
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            <Card>
              <CardHeader>
                <CardTitle>Optimization Status</CardTitle>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="flex items-center justify-between">
                  <span>Last Optimization:</span>
                  <span className="text-sm text-muted-foreground">
                    {optimization?.last_optimization ? 
                      new Date(optimization.last_optimization).toLocaleString() : 
                      'Never'
                    }
                  </span>
                </div>
                
                <div className="flex items-center justify-between">
                  <span>Statistics Updated:</span>
                  <span className="text-sm text-muted-foreground">
                    {optimization?.statistics_updated ? 
                      new Date(optimization.statistics_updated).toLocaleString() : 
                      'Unknown'
                    }
                  </span>
                </div>
                
                <div className="flex items-center justify-between">
                  <span>Vacuum Needed:</span>
                  <Badge variant={optimization?.vacuum_needed ? "destructive" : "default"}>
                    {optimization?.vacuum_needed ? 'Yes' : 'No'}
                  </Badge>
                </div>
                
                <Button onClick={runOptimization} className="w-full">
                  <Zap className="h-4 w-4 mr-2" />
                  Run Optimization
                </Button>
              </CardContent>
            </Card>

            <Card className="col-span-2">
              <CardHeader>
                <CardTitle>Optimization Recommendations</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="space-y-3">
                  {(optimization?.recommendations || []).map((rec, index) => (
                    <div key={index} className="border rounded p-3">
                      <div className="flex items-center justify-between mb-2">
                        <Badge 
                          variant={
                            rec.priority === 'high' ? 'destructive' : 
                            rec.priority === 'medium' ? 'default' : 'secondary'
                          }
                        >
                          {rec.priority} priority
                        </Badge>
                        <span className="text-xs text-muted-foreground capitalize">
                          {rec.type}
                        </span>
                      </div>
                      <p className="text-sm font-medium mb-2">{rec.description}</p>
                      <p className="text-xs text-muted-foreground">{rec.action}</p>
                    </div>
                  ))}
                  
                  {(!optimization?.recommendations || optimization.recommendations.length === 0) && (
                    <div className="text-center py-8 text-muted-foreground">
                      <CheckCircle className="h-8 w-8 mx-auto mb-2 text-green-600" />
                      <p>No optimization recommendations at this time</p>
                    </div>
                  )}
                </div>
              </CardContent>
            </Card>
          </div>
        </TabsContent>
      </Tabs>
    </div>
  );
}
