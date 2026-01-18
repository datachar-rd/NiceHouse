'use client'

import { useState, useEffect, useCallback } from 'react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Progress } from '@/components/ui/progress'
import { 
  CheckCircle, 
  Clock, 
  AlertCircle, 
  RefreshCw, 
  FileText, 
  Camera, 
  User,
  XCircle
} from 'lucide-react'
import { authFetch } from '@/lib/api/client'

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1'

interface VerificationStatusProps {
  verificationId: string
  onComplete?: () => void
}

interface VerificationStatus {
  id: string
  status: 'pending' | 'processing' | 'under_review' | 'approved' | 'rejected' | 'expired'
  progress_percentage: number
  status_display: string
  rejection_reason?: string
  verified_at?: string
  expires_at?: string
  processing_steps?: ProcessingStep[]
}

interface ProcessingStep {
  id: string
  name: string
  status: 'pending' | 'processing' | 'completed' | 'failed'
  description: string
  error_message?: string
}

export function VerificationStatus({ verificationId, onComplete }: VerificationStatusProps) {
  const [status, setStatus] = useState<VerificationStatus | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const fetchStatus = useCallback(async () => {
    try {
      setError(null)
      const response = await authFetch(`${API_BASE_URL}/verification/${verificationId}`)
      
      if (response.ok) {
        const data = await response.json()
        setStatus(data)
        
        // If verification is complete, call onComplete
        if (data.status === 'approved' && onComplete) {
          setTimeout(onComplete, 2000) // Delay to show success state
        }
      } else {
        throw new Error('Error al obtener el estado de verificación')
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Error desconocido')
    } finally {
      setLoading(false)
    }
  }, [verificationId, onComplete])

  useEffect(() => {
    fetchStatus()
    
    // Poll for status updates every 5 seconds if still processing
    const interval = setInterval(() => {
      if (status?.status && ['pending', 'processing', 'under_review'].includes(status.status)) {
        fetchStatus()
      }
    }, 5000)

    return () => clearInterval(interval)
  }, [fetchStatus, status?.status])

  const getStatusIcon = (statusType: string) => {
    switch (statusType) {
      case 'pending':
        return <Clock className="w-8 h-8 text-yellow-600" />
      case 'processing':
        return <RefreshCw className="w-8 h-8 text-blue-600 animate-spin" />
      case 'under_review':
        return <User className="w-8 h-8 text-orange-600" />
      case 'approved':
        return <CheckCircle className="w-8 h-8 text-green-600" />
      case 'rejected':
        return <XCircle className="w-8 h-8 text-red-600" />
      case 'expired':
        return <AlertCircle className="w-8 h-8 text-gray-600" />
      default:
        return <Clock className="w-8 h-8 text-gray-600" />
    }
  }

  const getStatusColor = (statusType: string) => {
    switch (statusType) {
      case 'pending':
        return 'text-yellow-600 bg-yellow-50 border-yellow-200'
      case 'processing':
        return 'text-blue-600 bg-blue-50 border-blue-200'
      case 'under_review':
        return 'text-orange-600 bg-orange-50 border-orange-200'
      case 'approved':
        return 'text-green-600 bg-green-50 border-green-200'
      case 'rejected':
        return 'text-red-600 bg-red-50 border-red-200'
      case 'expired':
        return 'text-gray-600 bg-gray-50 border-gray-200'
      default:
        return 'text-gray-600 bg-gray-50 border-gray-200'
    }
  }

  if (loading) {
    return (
      <div className="text-center space-y-4">
        <RefreshCw className="w-8 h-8 text-blue-600 animate-spin mx-auto" />
        <p className="text-gray-600">Cargando estado de verificación...</p>
      </div>
    )
  }

  if (error) {
    return (
      <div className="text-center space-y-4">
        <AlertCircle className="w-8 h-8 text-red-600 mx-auto" />
        <p className="text-red-600">{error}</p>
        <Button onClick={fetchStatus} variant="outline">
          <RefreshCw className="w-4 h-4 mr-2" />
          Reintentar
        </Button>
      </div>
    )
  }

  if (!status) {
    return (
      <div className="text-center space-y-4">
        <AlertCircle className="w-8 h-8 text-gray-600 mx-auto" />
        <p className="text-gray-600">No se pudo cargar el estado de verificación</p>
      </div>
    )
  }

  return (
    <div className="space-y-6">
      {/* Main Status Card */}
      <Card>
        <CardHeader className="text-center">
          <div className="flex justify-center mb-4">
            {getStatusIcon(status.status)}
          </div>
          <CardTitle className="text-xl">Estado de Verificación</CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className={`p-4 rounded-lg border ${getStatusColor(status.status)}`}>
            <p className="font-medium text-center">{status.status_display}</p>
          </div>

          <div className="space-y-2">
            <div className="flex justify-between text-sm">
              <span>Progreso</span>
              <span>{status.progress_percentage}%</span>
            </div>
            <Progress value={status.progress_percentage} />
          </div>

          {status.rejection_reason && (
            <div className="p-4 bg-red-50 border border-red-200 rounded-lg">
              <h4 className="font-medium text-red-900 mb-2">Motivo del rechazo:</h4>
              <p className="text-red-800 text-sm">{status.rejection_reason}</p>
            </div>
          )}

          {status.verified_at && (
            <div className="p-4 bg-green-50 border border-green-200 rounded-lg">
              <p className="text-green-800 text-sm">
                <strong>Verificado el:</strong> {new Date(status.verified_at).toLocaleString('es-DO')}
              </p>
              {status.expires_at && (
                <p className="text-green-700 text-sm mt-1">
                  <strong>Válido hasta:</strong> {new Date(status.expires_at).toLocaleString('es-DO')}
                </p>
              )}
            </div>
          )}
        </CardContent>
      </Card>

      {/* Processing Steps */}
      {status.processing_steps && status.processing_steps.length > 0 && (
        <Card>
          <CardHeader>
            <CardTitle className="text-lg">Pasos de Procesamiento</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="space-y-4">
              {status.processing_steps.map((step, index) => (
                <ProcessingStepItem key={step.id} step={step} />
              ))}
            </div>
          </CardContent>
        </Card>
      )}

      {/* Status-specific content */}
      {status.status === 'processing' && (
        <Card>
          <CardContent className="pt-6">
            <div className="text-center space-y-3">
              <RefreshCw className="w-6 h-6 text-blue-600 animate-spin mx-auto" />
              <div>
                <p className="font-medium">Procesando documentos...</p>
                <p className="text-sm text-gray-600">
                  Esto puede tomar entre 5-15 minutos. No es necesario que permanezcas en esta página.
                </p>
              </div>
            </div>
          </CardContent>
        </Card>
      )}

      {status.status === 'under_review' && (
        <Card>
          <CardContent className="pt-6">
            <div className="text-center space-y-3">
              <User className="w-6 h-6 text-orange-600 mx-auto" />
              <div>
                <p className="font-medium">Revisión manual en progreso</p>
                <p className="text-sm text-gray-600">
                  Nuestro equipo está revisando tus documentos. Te notificaremos cuando esté listo.
                </p>
              </div>
            </div>
          </CardContent>
        </Card>
      )}

      {status.status === 'approved' && (
        <Card>
          <CardContent className="pt-6">
            <div className="text-center space-y-4">
              <CheckCircle className="w-12 h-12 text-green-600 mx-auto" />
              <div>
                <h3 className="text-lg font-bold text-green-900">¡Verificación Completada!</h3>
                <p className="text-green-800">
                  Tu identidad ha sido verificada exitosamente. Ahora puedes acceder a todas las funciones de la plataforma.
                </p>
              </div>
              {onComplete && (
                <Button onClick={onComplete} className="mt-4">
                  Continuar
                </Button>
              )}
            </div>
          </CardContent>
        </Card>
      )}

      {status.status === 'rejected' && (
        <Card>
          <CardContent className="pt-6">
            <div className="text-center space-y-4">
              <XCircle className="w-12 h-12 text-red-600 mx-auto" />
              <div>
                <h3 className="text-lg font-bold text-red-900">Verificación Rechazada</h3>
                <p className="text-red-800">
                  No pudimos verificar tu identidad con los documentos proporcionados.
                </p>
              </div>
              <Button variant="outline" onClick={() => window.location.reload()}>
                Intentar Nuevamente
              </Button>
            </div>
          </CardContent>
        </Card>
      )}

      {/* Refresh Button */}
      <div className="text-center">
        <Button variant="outline" onClick={fetchStatus} disabled={loading}>
          <RefreshCw className={`w-4 h-4 mr-2 ${loading ? 'animate-spin' : ''}`} />
          Actualizar Estado
        </Button>
      </div>
    </div>
  )
}

function ProcessingStepItem({ step }: { step: ProcessingStep }) {
  const getStepIcon = (status: string) => {
    switch (status) {
      case 'completed':
        return <CheckCircle className="w-5 h-5 text-green-600" />
      case 'processing':
        return <RefreshCw className="w-5 h-5 text-blue-600 animate-spin" />
      case 'failed':
        return <XCircle className="w-5 h-5 text-red-600" />
      default:
        return <Clock className="w-5 h-5 text-gray-400" />
    }
  }

  const getStepColor = (status: string) => {
    switch (status) {
      case 'completed':
        return 'text-green-900'
      case 'processing':
        return 'text-blue-900'
      case 'failed':
        return 'text-red-900'
      default:
        return 'text-gray-600'
    }
  }

  return (
    <div className="flex items-start space-x-3">
      <div className="flex-shrink-0 mt-0.5">
        {getStepIcon(step.status)}
      </div>
      <div className="flex-1">
        <h4 className={`font-medium ${getStepColor(step.status)}`}>
          {step.name}
        </h4>
        <p className="text-sm text-gray-600">{step.description}</p>
        {step.error_message && (
          <p className="text-sm text-red-600 mt-1">{step.error_message}</p>
        )}
      </div>
    </div>
  )
}