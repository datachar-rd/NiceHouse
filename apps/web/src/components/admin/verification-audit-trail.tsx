"use client"

import { useState, useEffect } from 'react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { 
  Clock, 
  User, 
  FileText, 
  CheckCircle, 
  XCircle, 
  AlertTriangle,
  Download,
  Filter,
  Calendar
} from 'lucide-react'

interface AuditEntry {
  id: string
  verificationId: string
  action: string
  actorName: string
  actorType: 'admin' | 'system' | 'user'
  previousStatus: string
  newStatus: string
  details: Record<string, any>
  createdAt: string
}

interface VerificationAuditTrailProps {
  verificationId?: string
  showFilters?: boolean
  maxEntries?: number
}

export function VerificationAuditTrail({ 
  verificationId, 
  showFilters = true,
  maxEntries = 50
}: VerificationAuditTrailProps) {
  const [auditEntries, setAuditEntries] = useState<AuditEntry[]>([])
  const [isLoading, setIsLoading] = useState(true)
  const [filterAction, setFilterAction] = useState<string>('all')
  const [filterActor, setFilterActor] = useState<string>('all')
  const [dateRange, setDateRange] = useState<string>('7d')

  useEffect(() => {
    fetchAuditTrail()
  }, [verificationId, filterAction, filterActor, dateRange])

  const fetchAuditTrail = async () => {
    setIsLoading(true)
    try {
      const params = new URLSearchParams({
        limit: maxEntries.toString(),
        ...(verificationId && { verification_id: verificationId }),
        ...(filterAction !== 'all' && { action: filterAction }),
        ...(filterActor !== 'all' && { actor_type: filterActor }),
        date_range: dateRange
      })

      const response = await fetch(`/api/v1/admin/verification/audit?${params}`, {
        headers: {
          'Authorization': `Bearer ${await getAuthToken()}`
        }
      })

      if (!response.ok) {
        throw new Error('Failed to fetch audit trail')
      }

      const data = await response.json()
      setAuditEntries(data.entries || [])
    } catch (error) {
      console.error('Error fetching audit trail:', error)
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

  const getActionIcon = (action: string) => {
    const icons = {
      'approved': CheckCircle,
      'rejected': XCircle,
      'additional_documents_requested': AlertTriangle,
      'submitted': FileText,
      'processing_started': Clock,
      'under_review': User,
      'expired': Clock
    }
    
    const IconComponent = icons[action as keyof typeof icons] || FileText
    return <IconComponent className="w-4 h-4" />
  }

  const getActionColor = (action: string) => {
    const colors = {
      'approved': 'bg-green-100 text-green-800',
      'rejected': 'bg-red-100 text-red-800',
      'additional_documents_requested': 'bg-yellow-100 text-yellow-800',
      'submitted': 'bg-blue-100 text-blue-800',
      'processing_started': 'bg-purple-100 text-purple-800',
      'under_review': 'bg-orange-100 text-orange-800',
      'expired': 'bg-gray-100 text-gray-800'
    }
    
    return colors[action as keyof typeof colors] || 'bg-gray-100 text-gray-800'
  }

  const getActionLabel = (action: string) => {
    const labels = {
      'approved': 'Aprobado',
      'rejected': 'Rechazado',
      'additional_documents_requested': 'Documentos Adicionales Solicitados',
      'submitted': 'Enviado',
      'processing_started': 'Procesamiento Iniciado',
      'under_review': 'En Revisión',
      'expired': 'Expirado'
    }
    
    return labels[action as keyof typeof labels] || action
  }

  const getActorTypeIcon = (actorType: string) => {
    const icons = {
      'admin': User,
      'system': FileText,
      'user': User
    }
    
    const IconComponent = icons[actorType as keyof typeof icons] || User
    return <IconComponent className="w-3 h-3" />
  }

  const formatDate = (dateString: string) => {
    return new Date(dateString).toLocaleDateString('es-DO', {
      year: 'numeric',
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit'
    })
  }

  const exportAuditTrail = async () => {
    try {
      const params = new URLSearchParams({
        format: 'csv',
        ...(verificationId && { verification_id: verificationId }),
        ...(filterAction !== 'all' && { action: filterAction }),
        ...(filterActor !== 'all' && { actor_type: filterActor }),
        date_range: dateRange
      })

      const response = await fetch(`/api/v1/admin/verification/audit/export?${params}`, {
        headers: {
          'Authorization': `Bearer ${await getAuthToken()}`
        }
      })

      if (!response.ok) {
        throw new Error('Failed to export audit trail')
      }

      const blob = await response.blob()
      const url = window.URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = `verification-audit-${new Date().toISOString().split('T')[0]}.csv`
      document.body.appendChild(a)
      a.click()
      window.URL.revokeObjectURL(url)
      document.body.removeChild(a)
    } catch (error) {
      console.error('Error exporting audit trail:', error)
    }
  }

  return (
    <Card>
      <CardHeader>
        <div className="flex items-center justify-between">
          <CardTitle className="flex items-center gap-2">
            <Clock className="w-5 h-5" />
            Historial de Auditoría
            {verificationId && (
              <Badge variant="outline" className="ml-2">
                Verificación Específica
              </Badge>
            )}
          </CardTitle>
          <div className="flex gap-2">
            <Button variant="outline" size="sm" onClick={exportAuditTrail}>
              <Download className="w-4 h-4 mr-2" />
              Exportar
            </Button>
          </div>
        </div>
      </CardHeader>
      
      <CardContent>
        {showFilters && (
          <div className="flex flex-wrap gap-4 mb-6 p-4 bg-gray-50 rounded-lg">
            <div className="flex items-center gap-2">
              <Filter className="w-4 h-4 text-gray-500" />
              <span className="text-sm font-medium">Filtros:</span>
            </div>
            
            <select
              value={filterAction}
              onChange={(e) => setFilterAction(e.target.value)}
              className="px-3 py-1 border border-gray-300 rounded-md text-sm"
            >
              <option value="all">Todas las acciones</option>
              <option value="approved">Aprobaciones</option>
              <option value="rejected">Rechazos</option>
              <option value="additional_documents_requested">Documentos Solicitados</option>
              <option value="under_review">En Revisión</option>
            </select>

            <select
              value={filterActor}
              onChange={(e) => setFilterActor(e.target.value)}
              className="px-3 py-1 border border-gray-300 rounded-md text-sm"
            >
              <option value="all">Todos los actores</option>
              <option value="admin">Administradores</option>
              <option value="system">Sistema</option>
              <option value="user">Usuarios</option>
            </select>

            <select
              value={dateRange}
              onChange={(e) => setDateRange(e.target.value)}
              className="px-3 py-1 border border-gray-300 rounded-md text-sm"
            >
              <option value="1d">Último día</option>
              <option value="7d">Últimos 7 días</option>
              <option value="30d">Últimos 30 días</option>
              <option value="90d">Últimos 90 días</option>
              <option value="all">Todo el tiempo</option>
            </select>
          </div>
        )}

        {isLoading ? (
          <div className="flex items-center justify-center py-8">
            <Clock className="w-6 h-6 animate-spin text-gray-400" />
            <span className="ml-2 text-gray-600">Cargando historial...</span>
          </div>
        ) : auditEntries.length === 0 ? (
          <div className="text-center py-8">
            <FileText className="w-12 h-12 text-gray-400 mx-auto mb-4" />
            <p className="text-gray-600">No hay entradas de auditoría para mostrar</p>
          </div>
        ) : (
          <div className="space-y-4">
            {auditEntries.map((entry, index) => (
              <div
                key={entry.id}
                className="flex items-start gap-4 p-4 border border-gray-200 rounded-lg hover:bg-gray-50 transition-colors"
              >
                <div className="flex-shrink-0">
                  <div className={`p-2 rounded-full ${getActionColor(entry.action)}`}>
                    {getActionIcon(entry.action)}
                  </div>
                </div>
                
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2 mb-1">
                    <Badge className={getActionColor(entry.action)}>
                      {getActionLabel(entry.action)}
                    </Badge>
                    <div className="flex items-center gap-1 text-sm text-gray-500">
                      {getActorTypeIcon(entry.actorType)}
                      <span>{entry.actorName}</span>
                    </div>
                  </div>
                  
                  <p className="text-sm text-gray-900 mb-2">
                    {entry.previousStatus && entry.newStatus && (
                      <>
                        Estado cambió de <strong>{entry.previousStatus}</strong> a <strong>{entry.newStatus}</strong>
                      </>
                    )}
                  </p>
                  
                  {entry.details && Object.keys(entry.details).length > 0 && (
                    <div className="text-sm text-gray-600 space-y-1">
                      {entry.details.admin_notes && (
                        <p><strong>Notas:</strong> {entry.details.admin_notes}</p>
                      )}
                      {entry.details.rejection_reason && (
                        <p><strong>Razón de rechazo:</strong> {entry.details.rejection_reason}</p>
                      )}
                      {entry.details.approved_by && (
                        <p><strong>Aprobado por:</strong> {entry.details.approved_by}</p>
                      )}
                      {entry.details.rejected_by && (
                        <p><strong>Rechazado por:</strong> {entry.details.rejected_by}</p>
                      )}
                    </div>
                  )}
                  
                  <p className="text-xs text-gray-500 mt-2">
                    {formatDate(entry.createdAt)}
                  </p>
                </div>
                
                {!verificationId && (
                  <div className="flex-shrink-0 text-xs text-gray-500">
                    <p>ID: {entry.verificationId.slice(0, 8)}...</p>
                  </div>
                )}
              </div>
            ))}
          </div>
        )}
      </CardContent>
    </Card>
  )
}