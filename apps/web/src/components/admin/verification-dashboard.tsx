"use client"

import { useState, useEffect } from 'react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { 
  Users, 
  Clock, 
  CheckCircle, 
  XCircle, 
  AlertTriangle,
  Eye,
  Download,
  Filter,
  Search,
  RefreshCw
} from 'lucide-react'
import { VerificationReviewModal } from './verification-review-modal'
import { VerificationStatsCard } from './verification-stats-card'

interface VerificationItem {
  id: string
  userId: string
  userName: string
  userEmail: string
  verificationType: 'cedula' | 'passport' | 'driver_license'
  documentNumber: string
  status: 'pending' | 'processing' | 'under_review' | 'approved' | 'rejected'
  submittedAt: string
  updatedAt: string
  documents: Array<{
    id: string
    type: string
    url: string
    ocrConfidence?: number
    qualityScore?: number
  }>
  faceMatchScore?: number
  riskScore?: number
  priority: 'low' | 'medium' | 'high'
}

interface VerificationStats {
  total: number
  pending: number
  processing: number
  underReview: number
  approved: number
  rejected: number
  approvalRate: number
  averageProcessingTime: number
}

export function VerificationDashboard() {
  const [verifications, setVerifications] = useState<VerificationItem[]>([])
  const [stats, setStats] = useState<VerificationStats | null>(null)
  const [selectedVerification, setSelectedVerification] = useState<VerificationItem | null>(null)
  const [isLoading, setIsLoading] = useState(true)
  const [activeTab, setActiveTab] = useState('under_review')
  const [searchTerm, setSearchTerm] = useState('')
  const [filterPriority, setFilterPriority] = useState<string>('all')

  useEffect(() => {
    fetchVerifications()
    fetchStats()
  }, [activeTab])

  const fetchVerifications = async () => {
    setIsLoading(true)
    try {
      const response = await fetch(`/api/v1/admin/verification/pending?status=${activeTab}`, {
        headers: {
          'Authorization': `Bearer ${await getAuthToken()}`
        }
      })

      if (!response.ok) {
        throw new Error('Failed to fetch verifications')
      }

      const data = await response.json()
      setVerifications(data.verifications || [])
    } catch (error) {
      console.error('Error fetching verifications:', error)
    } finally {
      setIsLoading(false)
    }
  }

  const fetchStats = async () => {
    try {
      const response = await fetch('/api/v1/admin/verification/stats', {
        headers: {
          'Authorization': `Bearer ${await getAuthToken()}`
        }
      })

      if (!response.ok) {
        throw new Error('Failed to fetch stats')
      }

      const data = await response.json()
      setStats(data)
    } catch (error) {
      console.error('Error fetching stats:', error)
    }
  }

  const getAuthToken = async (): Promise<string> => {
    // This should use the auth provider's getValidToken function
    try {
      const response = await fetch('/api/auth/token')
      const data = await response.json()
      return data.token
    } catch {
      throw new Error('No se pudo obtener token de autenticación')
    }
  }

  const handleVerificationAction = async (
    verificationId: string, 
    action: 'approve' | 'reject',
    reason?: string,
    notes?: string
  ) => {
    try {
      const response = await fetch(`/api/v1/admin/verification/${verificationId}/${action}`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${await getAuthToken()}`
        },
        body: JSON.stringify({
          reason,
          admin_notes: notes
        })
      })

      if (!response.ok) {
        throw new Error(`Failed to ${action} verification`)
      }

      // Refresh data
      await fetchVerifications()
      await fetchStats()
      setSelectedVerification(null)
    } catch (error) {
      console.error(`Error ${action}ing verification:`, error)
    }
  }

  const getStatusBadge = (status: string) => {
    const statusConfig = {
      pending: { color: 'bg-yellow-100 text-yellow-800', label: 'Pendiente' },
      processing: { color: 'bg-blue-100 text-blue-800', label: 'Procesando' },
      under_review: { color: 'bg-purple-100 text-purple-800', label: 'En Revisión' },
      approved: { color: 'bg-green-100 text-green-800', label: 'Aprobado' },
      rejected: { color: 'bg-red-100 text-red-800', label: 'Rechazado' }
    }

    const config = statusConfig[status as keyof typeof statusConfig] || statusConfig.pending

    return (
      <Badge className={config.color}>
        {config.label}
      </Badge>
    )
  }

  const getPriorityBadge = (priority: string) => {
    const priorityConfig = {
      low: { color: 'bg-gray-100 text-gray-800', label: 'Baja' },
      medium: { color: 'bg-yellow-100 text-yellow-800', label: 'Media' },
      high: { color: 'bg-red-100 text-red-800', label: 'Alta' }
    }

    const config = priorityConfig[priority as keyof typeof priorityConfig] || priorityConfig.low

    return (
      <Badge className={config.color}>
        {config.label}
      </Badge>
    )
  }

  const filteredVerifications = verifications.filter(verification => {
    const matchesSearch = 
      verification.userName.toLowerCase().includes(searchTerm.toLowerCase()) ||
      verification.userEmail.toLowerCase().includes(searchTerm.toLowerCase()) ||
      verification.documentNumber.includes(searchTerm)

    const matchesPriority = filterPriority === 'all' || verification.priority === filterPriority

    return matchesSearch && matchesPriority
  })

  const formatDate = (dateString: string) => {
    return new Date(dateString).toLocaleDateString('es-DO', {
      year: 'numeric',
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit'
    })
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold">Panel de Verificaciones</h1>
          <p className="text-gray-600">Gestiona las verificaciones de identidad de usuarios</p>
        </div>
        <div className="flex gap-2">
          <Button variant="outline" onClick={fetchVerifications} disabled={isLoading}>
            <RefreshCw className={`w-4 h-4 mr-2 ${isLoading ? 'animate-spin' : ''}`} />
            Actualizar
          </Button>
          <Button variant="outline">
            <Download className="w-4 h-4 mr-2" />
            Exportar
          </Button>
        </div>
      </div>

      {/* Stats Cards */}
      {stats && (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
          <VerificationStatsCard
            title="Total Verificaciones"
            value={stats.total}
            icon={Users}
            trend="+12% vs mes anterior"
          />
          <VerificationStatsCard
            title="En Revisión"
            value={stats.underReview}
            icon={Clock}
            trend="Requieren atención"
            urgent={stats.underReview > 10}
          />
          <VerificationStatsCard
            title="Tasa de Aprobación"
            value={`${stats.approvalRate.toFixed(1)}%`}
            icon={CheckCircle}
            trend="+2.3% vs mes anterior"
          />
          <VerificationStatsCard
            title="Tiempo Promedio"
            value={`${stats.averageProcessingTime.toFixed(1)}h`}
            icon={AlertTriangle}
            trend="-15min vs mes anterior"
          />
        </div>
      )}

      {/* Filters and Search */}
      <Card>
        <CardContent className="p-4">
          <div className="flex flex-col sm:flex-row gap-4">
            <div className="flex-1">
              <div className="relative">
                <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 text-gray-400 w-4 h-4" />
                <input
                  type="text"
                  placeholder="Buscar por nombre, email o documento..."
                  value={searchTerm}
                  onChange={(e) => setSearchTerm(e.target.value)}
                  className="w-full pl-10 pr-4 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                />
              </div>
            </div>
            <div className="flex gap-2">
              <select
                value={filterPriority}
                onChange={(e) => setFilterPriority(e.target.value)}
                className="px-3 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500"
              >
                <option value="all">Todas las prioridades</option>
                <option value="high">Alta prioridad</option>
                <option value="medium">Media prioridad</option>
                <option value="low">Baja prioridad</option>
              </select>
              <Button variant="outline" size="sm">
                <Filter className="w-4 h-4 mr-2" />
                Filtros
              </Button>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Verification Tabs */}
      <Tabs value={activeTab} onValueChange={setActiveTab}>
        <TabsList className="grid w-full grid-cols-5">
          <TabsTrigger value="under_review">En Revisión ({stats?.underReview || 0})</TabsTrigger>
          <TabsTrigger value="processing">Procesando ({stats?.processing || 0})</TabsTrigger>
          <TabsTrigger value="pending">Pendientes ({stats?.pending || 0})</TabsTrigger>
          <TabsTrigger value="approved">Aprobados</TabsTrigger>
          <TabsTrigger value="rejected">Rechazados</TabsTrigger>
        </TabsList>

        <TabsContent value={activeTab} className="mt-6">
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center justify-between">
                <span>Verificaciones - {activeTab.replace('_', ' ').toUpperCase()}</span>
                <span className="text-sm font-normal text-gray-500">
                  {filteredVerifications.length} de {verifications.length} verificaciones
                </span>
              </CardTitle>
            </CardHeader>
            <CardContent>
              {isLoading ? (
                <div className="flex items-center justify-center py-8">
                  <RefreshCw className="w-6 h-6 animate-spin text-gray-400" />
                  <span className="ml-2 text-gray-600">Cargando verificaciones...</span>
                </div>
              ) : filteredVerifications.length === 0 ? (
                <div className="text-center py-8">
                  <Users className="w-12 h-12 text-gray-400 mx-auto mb-4" />
                  <p className="text-gray-600">No hay verificaciones en esta categoría</p>
                </div>
              ) : (
                <div className="space-y-4">
                  {filteredVerifications.map((verification) => (
                    <div
                      key={verification.id}
                      className="border border-gray-200 rounded-lg p-4 hover:bg-gray-50 transition-colors"
                    >
                      <div className="flex items-center justify-between">
                        <div className="flex-1">
                          <div className="flex items-center gap-3 mb-2">
                            <div>
                              <h3 className="font-semibold">{verification.userName}</h3>
                              <p className="text-sm text-gray-600">{verification.userEmail}</p>
                            </div>
                            {getStatusBadge(verification.status)}
                            {getPriorityBadge(verification.priority)}
                          </div>
                          
                          <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-sm">
                            <div>
                              <span className="text-gray-500">Documento:</span>
                              <p className="font-medium">{verification.documentNumber}</p>
                            </div>
                            <div>
                              <span className="text-gray-500">Tipo:</span>
                              <p className="font-medium capitalize">{verification.verificationType}</p>
                            </div>
                            <div>
                              <span className="text-gray-500">Enviado:</span>
                              <p className="font-medium">{formatDate(verification.submittedAt)}</p>
                            </div>
                            <div>
                              <span className="text-gray-500">Confianza:</span>
                              <p className="font-medium">
                                {verification.faceMatchScore 
                                  ? `${(verification.faceMatchScore * 100).toFixed(1)}%`
                                  : 'Pendiente'
                                }
                              </p>
                            </div>
                          </div>
                        </div>
                        
                        <div className="flex items-center gap-2">
                          <Button
                            variant="outline"
                            size="sm"
                            onClick={() => setSelectedVerification(verification)}
                          >
                            <Eye className="w-4 h-4 mr-2" />
                            Revisar
                          </Button>
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>

      {/* Verification Review Modal */}
      {selectedVerification && (
        <VerificationReviewModal
          verification={selectedVerification}
          onClose={() => setSelectedVerification(null)}
          onApprove={(reason, notes) => 
            handleVerificationAction(selectedVerification.id, 'approve', reason, notes)
          }
          onReject={(reason, notes) => 
            handleVerificationAction(selectedVerification.id, 'reject', reason, notes)
          }
        />
      )}
    </div>
  )
}