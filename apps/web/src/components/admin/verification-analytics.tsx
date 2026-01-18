"use client"

import { useState, useEffect } from 'react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { 
  BarChart3, 
  TrendingUp, 
  TrendingDown, 
  Users, 
  Clock, 
  CheckCircle, 
  XCircle,
  AlertTriangle,
  Download,
  Calendar,
  Filter,
  RefreshCw
} from 'lucide-react'

interface AnalyticsData {
  overview: {
    totalVerifications: number
    approvalRate: number
    averageProcessingTime: number
    pendingCount: number
    growthRate: number
  }
  trends: {
    daily: Array<{
      date: string
      submitted: number
      approved: number
      rejected: number
    }>
    weekly: Array<{
      week: string
      submitted: number
      approved: number
      rejected: number
    }>
    monthly: Array<{
      month: string
      submitted: number
      approved: number
      rejected: number
    }>
  }
  performance: {
    averageProcessingTimeByType: Array<{
      type: string
      averageHours: number
    }>
    approvalRateByType: Array<{
      type: string
      approvalRate: number
      totalCount: number
    }>
    rejectionReasons: Array<{
      reason: string
      count: number
      percentage: number
    }>
  }
  compliance: {
    slaCompliance: number
    overdueVerifications: number
    riskDistribution: {
      low: number
      medium: number
      high: number
    }
  }
}

export function VerificationAnalytics() {
  const [analyticsData, setAnalyticsData] = useState<AnalyticsData | null>(null)
  const [isLoading, setIsLoading] = useState(true)
  const [dateRange, setDateRange] = useState('30d')
  const [activeTab, setActiveTab] = useState('overview')

  useEffect(() => {
    fetchAnalytics()
  }, [dateRange])

  const fetchAnalytics = async () => {
    setIsLoading(true)
    try {
      const response = await fetch(`/api/v1/admin/verification/analytics?period=${dateRange}`, {
        headers: {
          'Authorization': `Bearer ${await getAuthToken()}`
        }
      })

      if (!response.ok) {
        throw new Error('Failed to fetch analytics')
      }

      const data = await response.json()
      setAnalyticsData(data)
    } catch (error) {
      console.error('Error fetching analytics:', error)
    } finally {
      setIsLoading(false)
    }
  }

  const getAuthToken = async (): Promise<string> => {
    try {
      const response = await fetch('/api/auth/token')
      const data = await response.json()
      return data.token
    } catch {
      throw new Error('No se pudo obtener token de autenticación')
    }
  }

  const exportReport = async (reportType: string) => {
    try {
      const response = await fetch(`/api/v1/admin/verification/reports/${reportType}?period=${dateRange}`, {
        headers: {
          'Authorization': `Bearer ${await getAuthToken()}`
        }
      })

      if (!response.ok) {
        throw new Error('Failed to export report')
      }

      const blob = await response.blob()
      const url = window.URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = `verification-${reportType}-${new Date().toISOString().split('T')[0]}.pdf`
      document.body.appendChild(a)
      a.click()
      window.URL.revokeObjectURL(url)
      document.body.removeChild(a)
    } catch (error) {
      console.error('Error exporting report:', error)
    }
  }

  const formatPercentage = (value: number) => `${value.toFixed(1)}%`
  const formatHours = (hours: number) => `${hours.toFixed(1)}h`

  if (isLoading) {
    return (
      <Card>
        <CardContent className="flex items-center justify-center py-8">
          <RefreshCw className="w-6 h-6 animate-spin text-gray-400" />
          <span className="ml-2 text-gray-600">Cargando analytics...</span>
        </CardContent>
      </Card>
    )
  }

  if (!analyticsData) {
    return (
      <Card>
        <CardContent className="text-center py-8">
          <AlertTriangle className="w-12 h-12 text-gray-400 mx-auto mb-4" />
          <p className="text-gray-600">No se pudieron cargar los datos de analytics</p>
        </CardContent>
      </Card>
    )
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold">Analytics de Verificación</h2>
          <p className="text-gray-600">Análisis detallado del sistema de verificación</p>
        </div>
        <div className="flex gap-2">
          <select
            value={dateRange}
            onChange={(e) => setDateRange(e.target.value)}
            className="px-3 py-2 border border-gray-300 rounded-md"
          >
            <option value="7d">Últimos 7 días</option>
            <option value="30d">Últimos 30 días</option>
            <option value="90d">Últimos 90 días</option>
            <option value="1y">Último año</option>
          </select>
          <Button variant="outline" onClick={fetchAnalytics}>
            <RefreshCw className="w-4 h-4 mr-2" />
            Actualizar
          </Button>
        </div>
      </div>

      {/* Overview Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-5 gap-4">
        <Card>
          <CardContent className="p-4">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm text-gray-600">Total Verificaciones</p>
                <p className="text-2xl font-bold">{analyticsData.overview.totalVerifications}</p>
              </div>
              <Users className="w-8 h-8 text-blue-500" />
            </div>
            <div className="flex items-center mt-2">
              {analyticsData.overview.growthRate >= 0 ? (
                <TrendingUp className="w-4 h-4 text-green-500 mr-1" />
              ) : (
                <TrendingDown className="w-4 h-4 text-red-500 mr-1" />
              )}
              <span className={`text-sm ${analyticsData.overview.growthRate >= 0 ? 'text-green-600' : 'text-red-600'}`}>
                {formatPercentage(Math.abs(analyticsData.overview.growthRate))} vs período anterior
              </span>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="p-4">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm text-gray-600">Tasa de Aprobación</p>
                <p className="text-2xl font-bold">{formatPercentage(analyticsData.overview.approvalRate)}</p>
              </div>
              <CheckCircle className="w-8 h-8 text-green-500" />
            </div>
            <div className="w-full bg-gray-200 rounded-full h-2 mt-2">
              <div 
                className="bg-green-500 h-2 rounded-full" 
                style={{ width: `${analyticsData.overview.approvalRate}%` }}
              />
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="p-4">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm text-gray-600">Tiempo Promedio</p>
                <p className="text-2xl font-bold">{formatHours(analyticsData.overview.averageProcessingTime)}</p>
              </div>
              <Clock className="w-8 h-8 text-orange-500" />
            </div>
            <p className="text-sm text-gray-600 mt-2">Tiempo de procesamiento</p>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="p-4">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm text-gray-600">Pendientes</p>
                <p className="text-2xl font-bold">{analyticsData.overview.pendingCount}</p>
              </div>
              <AlertTriangle className="w-8 h-8 text-yellow-500" />
            </div>
            <p className="text-sm text-gray-600 mt-2">Requieren atención</p>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="p-4">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm text-gray-600">SLA Compliance</p>
                <p className="text-2xl font-bold">{formatPercentage(analyticsData.compliance.slaCompliance)}</p>
              </div>
              <BarChart3 className="w-8 h-8 text-purple-500" />
            </div>
            <p className="text-sm text-gray-600 mt-2">Dentro de SLA</p>
          </CardContent>
        </Card>
      </div>

      {/* Detailed Analytics */}
      <Tabs value={activeTab} onValueChange={setActiveTab}>
        <TabsList className="grid w-full grid-cols-4">
          <TabsTrigger value="overview">Resumen</TabsTrigger>
          <TabsTrigger value="trends">Tendencias</TabsTrigger>
          <TabsTrigger value="performance">Rendimiento</TabsTrigger>
          <TabsTrigger value="compliance">Cumplimiento</TabsTrigger>
        </TabsList>

        <TabsContent value="overview" className="space-y-4">
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <Card>
              <CardHeader>
                <CardTitle>Distribución de Estados</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="space-y-3">
                  {analyticsData.trends.daily.length > 0 && (
                    <>
                      <div className="flex justify-between items-center">
                        <span className="text-sm">Aprobadas</span>
                        <Badge className="bg-green-100 text-green-800">
                          {analyticsData.trends.daily.reduce((sum, day) => sum + day.approved, 0)}
                        </Badge>
                      </div>
                      <div className="flex justify-between items-center">
                        <span className="text-sm">Rechazadas</span>
                        <Badge className="bg-red-100 text-red-800">
                          {analyticsData.trends.daily.reduce((sum, day) => sum + day.rejected, 0)}
                        </Badge>
                      </div>
                      <div className="flex justify-between items-center">
                        <span className="text-sm">Enviadas</span>
                        <Badge className="bg-blue-100 text-blue-800">
                          {analyticsData.trends.daily.reduce((sum, day) => sum + day.submitted, 0)}
                        </Badge>
                      </div>
                    </>
                  )}
                </div>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>Distribución de Riesgo</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="space-y-3">
                  <div className="flex justify-between items-center">
                    <span className="text-sm">Riesgo Bajo</span>
                    <Badge className="bg-green-100 text-green-800">
                      {analyticsData.compliance.riskDistribution.low}
                    </Badge>
                  </div>
                  <div className="flex justify-between items-center">
                    <span className="text-sm">Riesgo Medio</span>
                    <Badge className="bg-yellow-100 text-yellow-800">
                      {analyticsData.compliance.riskDistribution.medium}
                    </Badge>
                  </div>
                  <div className="flex justify-between items-center">
                    <span className="text-sm">Riesgo Alto</span>
                    <Badge className="bg-red-100 text-red-800">
                      {analyticsData.compliance.riskDistribution.high}
                    </Badge>
                  </div>
                </div>
              </CardContent>
            </Card>
          </div>
        </TabsContent>

        <TabsContent value="trends" className="space-y-4">
          <Card>
            <CardHeader>
              <CardTitle>Tendencias Diarias</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="space-y-4">
                {analyticsData.trends.daily.slice(-7).map((day, index) => (
                  <div key={day.date} className="flex items-center justify-between p-3 bg-gray-50 rounded-lg">
                    <div className="flex-1">
                      <p className="font-medium">{new Date(day.date).toLocaleDateString('es-DO')}</p>
                    </div>
                    <div className="flex gap-4 text-sm">
                      <span className="text-blue-600">Enviadas: {day.submitted}</span>
                      <span className="text-green-600">Aprobadas: {day.approved}</span>
                      <span className="text-red-600">Rechazadas: {day.rejected}</span>
                    </div>
                  </div>
                ))}
              </div>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="performance" className="space-y-4">
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <Card>
              <CardHeader>
                <CardTitle>Tiempo de Procesamiento por Tipo</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="space-y-3">
                  {analyticsData.performance.averageProcessingTimeByType.map((item) => (
                    <div key={item.type} className="flex justify-between items-center">
                      <span className="text-sm capitalize">{item.type}</span>
                      <Badge variant="outline">
                        {formatHours(item.averageHours)}
                      </Badge>
                    </div>
                  ))}
                </div>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>Razones de Rechazo</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="space-y-3">
                  {analyticsData.performance.rejectionReasons.slice(0, 5).map((reason) => (
                    <div key={reason.reason} className="space-y-1">
                      <div className="flex justify-between items-center">
                        <span className="text-sm">{reason.reason}</span>
                        <span className="text-sm text-gray-600">{reason.count}</span>
                      </div>
                      <div className="w-full bg-gray-200 rounded-full h-2">
                        <div 
                          className="bg-red-500 h-2 rounded-full" 
                          style={{ width: `${reason.percentage}%` }}
                        />
                      </div>
                    </div>
                  ))}
                </div>
              </CardContent>
            </Card>
          </div>
        </TabsContent>

        <TabsContent value="compliance" className="space-y-4">
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <Card>
              <CardHeader>
                <CardTitle>Cumplimiento de SLA</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="text-center">
                  <div className="text-4xl font-bold text-green-600 mb-2">
                    {formatPercentage(analyticsData.compliance.slaCompliance)}
                  </div>
                  <p className="text-gray-600">Verificaciones procesadas dentro del SLA</p>
                  <div className="w-full bg-gray-200 rounded-full h-4 mt-4">
                    <div 
                      className="bg-green-500 h-4 rounded-full" 
                      style={{ width: `${analyticsData.compliance.slaCompliance}%` }}
                    />
                  </div>
                </div>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>Verificaciones Vencidas</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="text-center">
                  <div className="text-4xl font-bold text-red-600 mb-2">
                    {analyticsData.compliance.overdueVerifications}
                  </div>
                  <p className="text-gray-600">Verificaciones que exceden el SLA</p>
                  {analyticsData.compliance.overdueVerifications > 0 && (
                    <Button variant="outline" className="mt-4" size="sm">
                      <AlertTriangle className="w-4 h-4 mr-2" />
                      Ver Detalles
                    </Button>
                  )}
                </div>
              </CardContent>
            </Card>
          </div>
        </TabsContent>
      </Tabs>

      {/* Export Options */}
      <Card>
        <CardHeader>
          <CardTitle>Exportar Reportes</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="flex flex-wrap gap-2">
            <Button variant="outline" onClick={() => exportReport('summary')}>
              <Download className="w-4 h-4 mr-2" />
              Reporte Resumen
            </Button>
            <Button variant="outline" onClick={() => exportReport('detailed')}>
              <Download className="w-4 h-4 mr-2" />
              Reporte Detallado
            </Button>
            <Button variant="outline" onClick={() => exportReport('compliance')}>
              <Download className="w-4 h-4 mr-2" />
              Reporte de Cumplimiento
            </Button>
            <Button variant="outline" onClick={() => exportReport('trends')}>
              <Download className="w-4 h-4 mr-2" />
              Análisis de Tendencias
            </Button>
          </div>
        </CardContent>
      </Card>
    </div>
  )
}