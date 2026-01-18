"use client"

import { useState } from 'react'
import { Dialog, DialogContent, DialogHeader, DialogTitle } from '@/components/ui/dialog'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { Textarea } from '@/components/ui/textarea'
import { 
  CheckCircle, 
  XCircle, 
  Eye, 
  Download, 
  ZoomIn,
  AlertTriangle,
  User,
  FileText,
  Camera,
  Shield
} from 'lucide-react'

interface VerificationReviewModalProps {
  verification: {
    id: string
    userId: string
    userName: string
    userEmail: string
    verificationType: string
    documentNumber: string
    status: string
    submittedAt: string
    documents: Array<{
      id: string
      type: string
      url: string
      ocrConfidence?: number
      qualityScore?: number
    }>
    faceMatchScore?: number
    riskScore?: number
  }
  onClose: () => void
  onApprove: (reason?: string, notes?: string) => void
  onReject: (reason: string, notes?: string) => void
}

export function VerificationReviewModal({ 
  verification, 
  onClose, 
  onApprove, 
  onReject 
}: VerificationReviewModalProps) {
  const [activeTab, setActiveTab] = useState('overview')
  const [selectedImage, setSelectedImage] = useState<string | null>(null)
  const [approvalNotes, setApprovalNotes] = useState('')
  const [rejectionReason, setRejectionReason] = useState('')
  const [rejectionNotes, setRejectionNotes] = useState('')
  const [isProcessing, setIsProcessing] = useState(false)

  const handleApprove = async () => {
    setIsProcessing(true)
    try {
      await onApprove(undefined, approvalNotes)
    } finally {
      setIsProcessing(false)
    }
  }

  const handleReject = async () => {
    if (!rejectionReason.trim()) {
      alert('Debe proporcionar una razón para el rechazo')
      return
    }

    setIsProcessing(true)
    try {
      await onReject(rejectionReason, rejectionNotes)
    } finally {
      setIsProcessing(false)
    }
  }

  const getDocumentTypeLabel = (type: string) => {
    const labels = {
      'document_front': 'Documento - Frente',
      'document_back': 'Documento - Reverso',
      'selfie': 'Selfie de Verificación',
      'additional': 'Documento Adicional'
    }
    return labels[type as keyof typeof labels] || type
  }

  const getConfidenceColor = (score?: number) => {
    if (!score) return 'text-gray-500'
    if (score >= 0.8) return 'text-green-600'
    if (score >= 0.6) return 'text-yellow-600'
    return 'text-red-600'
  }

  const formatDate = (dateString: string) => {
    return new Date(dateString).toLocaleDateString('es-DO', {
      year: 'numeric',
      month: 'long',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit'
    })
  }

  const rejectionReasons = [
    'Documento no legible o de baja calidad',
    'Información inconsistente entre documentos',
    'Selfie no coincide con foto del documento',
    'Documento vencido o no válido',
    'Sospecha de documento falsificado',
    'Información personal incompleta',
    'Calidad de imagen insuficiente',
    'Otro (especificar en notas)'
  ]

  return (
    <>
      <Dialog open={true} onOpenChange={onClose}>
        <DialogContent className="max-w-4xl max-h-[90vh] overflow-y-auto">
          <DialogHeader>
            <DialogTitle className="flex items-center gap-2">
              <Shield className="w-5 h-5" />
              Revisar Verificación - {verification.userName}
            </DialogTitle>
          </DialogHeader>

          <Tabs value={activeTab} onValueChange={setActiveTab}>
            <TabsList className="grid w-full grid-cols-4">
              <TabsTrigger value="overview">Resumen</TabsTrigger>
              <TabsTrigger value="documents">Documentos</TabsTrigger>
              <TabsTrigger value="analysis">Análisis</TabsTrigger>
              <TabsTrigger value="decision">Decisión</TabsTrigger>
            </TabsList>

            <TabsContent value="overview" className="space-y-4">
              <div className="grid grid-cols-2 gap-4">
                <div className="space-y-3">
                  <div className="flex items-center gap-2">
                    <User className="w-4 h-4 text-gray-500" />
                    <span className="font-semibold">Información del Usuario</span>
                  </div>
                  <div className="pl-6 space-y-2">
                    <div>
                      <span className="text-sm text-gray-500">Nombre:</span>
                      <p className="font-medium">{verification.userName}</p>
                    </div>
                    <div>
                      <span className="text-sm text-gray-500">Email:</span>
                      <p className="font-medium">{verification.userEmail}</p>
                    </div>
                    <div>
                      <span className="text-sm text-gray-500">ID Usuario:</span>
                      <p className="font-mono text-sm">{verification.userId}</p>
                    </div>
                  </div>
                </div>

                <div className="space-y-3">
                  <div className="flex items-center gap-2">
                    <FileText className="w-4 h-4 text-gray-500" />
                    <span className="font-semibold">Información de Verificación</span>
                  </div>
                  <div className="pl-6 space-y-2">
                    <div>
                      <span className="text-sm text-gray-500">Tipo:</span>
                      <p className="font-medium capitalize">{verification.verificationType}</p>
                    </div>
                    <div>
                      <span className="text-sm text-gray-500">Documento:</span>
                      <p className="font-medium">{verification.documentNumber}</p>
                    </div>
                    <div>
                      <span className="text-sm text-gray-500">Enviado:</span>
                      <p className="font-medium">{formatDate(verification.submittedAt)}</p>
                    </div>
                  </div>
                </div>
              </div>

              <div className="border-t pt-4">
                <h3 className="font-semibold mb-3">Puntuaciones de Confianza</h3>
                <div className="grid grid-cols-3 gap-4">
                  <div className="text-center p-3 bg-gray-50 rounded-lg">
                    <p className="text-sm text-gray-500">Coincidencia Facial</p>
                    <p className={`text-lg font-bold ${getConfidenceColor(verification.faceMatchScore)}`}>
                      {verification.faceMatchScore 
                        ? `${(verification.faceMatchScore * 100).toFixed(1)}%`
                        : 'Pendiente'
                      }
                    </p>
                  </div>
                  <div className="text-center p-3 bg-gray-50 rounded-lg">
                    <p className="text-sm text-gray-500">Calidad OCR</p>
                    <p className={`text-lg font-bold ${getConfidenceColor(
                      verification.documents.find(d => d.type === 'document_front')?.ocrConfidence
                    )}`}>
                      {verification.documents.find(d => d.type === 'document_front')?.ocrConfidence
                        ? `${(verification.documents.find(d => d.type === 'document_front')!.ocrConfidence! * 100).toFixed(1)}%`
                        : 'Pendiente'
                      }
                    </p>
                  </div>
                  <div className="text-center p-3 bg-gray-50 rounded-lg">
                    <p className="text-sm text-gray-500">Riesgo General</p>
                    <p className={`text-lg font-bold ${
                      !verification.riskScore ? 'text-gray-500' :
                      verification.riskScore < 0.3 ? 'text-green-600' :
                      verification.riskScore < 0.7 ? 'text-yellow-600' : 'text-red-600'
                    }`}>
                      {verification.riskScore 
                        ? `${(verification.riskScore * 100).toFixed(1)}%`
                        : 'Calculando'
                      }
                    </p>
                  </div>
                </div>
              </div>
            </TabsContent>

            <TabsContent value="documents" className="space-y-4">
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {verification.documents.map((document) => (
                  <div key={document.id} className="border rounded-lg p-4">
                    <div className="flex items-center justify-between mb-3">
                      <h4 className="font-semibold">{getDocumentTypeLabel(document.type)}</h4>
                      <div className="flex gap-2">
                        <Button
                          variant="outline"
                          size="sm"
                          onClick={() => setSelectedImage(document.url)}
                        >
                          <ZoomIn className="w-4 h-4 mr-1" />
                          Ver
                        </Button>
                        <Button
                          variant="outline"
                          size="sm"
                          onClick={() => window.open(document.url, '_blank')}
                        >
                          <Download className="w-4 h-4 mr-1" />
                          Descargar
                        </Button>
                      </div>
                    </div>

                    <div className="aspect-video bg-gray-100 rounded-lg mb-3 overflow-hidden">
                      <img
                        src={document.url}
                        alt={getDocumentTypeLabel(document.type)}
                        className="w-full h-full object-cover cursor-pointer"
                        onClick={() => setSelectedImage(document.url)}
                      />
                    </div>

                    <div className="space-y-2 text-sm">
                      {document.ocrConfidence && (
                        <div className="flex justify-between">
                          <span className="text-gray-500">Confianza OCR:</span>
                          <span className={getConfidenceColor(document.ocrConfidence)}>
                            {(document.ocrConfidence * 100).toFixed(1)}%
                          </span>
                        </div>
                      )}
                      {document.qualityScore && (
                        <div className="flex justify-between">
                          <span className="text-gray-500">Calidad:</span>
                          <span className={getConfidenceColor(document.qualityScore)}>
                            {(document.qualityScore * 100).toFixed(1)}%
                          </span>
                        </div>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            </TabsContent>

            <TabsContent value="analysis" className="space-y-4">
              <div className="space-y-4">
                <div className="border rounded-lg p-4">
                  <h4 className="font-semibold mb-3 flex items-center gap-2">
                    <Camera className="w-4 h-4" />
                    Análisis de Coincidencia Facial
                  </h4>
                  {verification.faceMatchScore ? (
                    <div className="space-y-2">
                      <div className="flex justify-between items-center">
                        <span>Puntuación de similitud:</span>
                        <Badge className={
                          verification.faceMatchScore >= 0.8 ? 'bg-green-100 text-green-800' :
                          verification.faceMatchScore >= 0.6 ? 'bg-yellow-100 text-yellow-800' :
                          'bg-red-100 text-red-800'
                        }>
                          {(verification.faceMatchScore * 100).toFixed(1)}%
                        </Badge>
                      </div>
                      <div className="w-full bg-gray-200 rounded-full h-2">
                        <div 
                          className={`h-2 rounded-full ${
                            verification.faceMatchScore >= 0.8 ? 'bg-green-500' :
                            verification.faceMatchScore >= 0.6 ? 'bg-yellow-500' :
                            'bg-red-500'
                          }`}
                          style={{ width: `${verification.faceMatchScore * 100}%` }}
                        />
                      </div>
                      <p className="text-sm text-gray-600">
                        {verification.faceMatchScore >= 0.8 
                          ? 'Alta coincidencia - Las fotos corresponden a la misma persona'
                          : verification.faceMatchScore >= 0.6
                          ? 'Coincidencia moderada - Revisar manualmente'
                          : 'Baja coincidencia - Las fotos podrían no corresponder a la misma persona'
                        }
                      </p>
                    </div>
                  ) : (
                    <p className="text-gray-500">Análisis facial pendiente</p>
                  )}
                </div>

                <div className="border rounded-lg p-4">
                  <h4 className="font-semibold mb-3 flex items-center gap-2">
                    <FileText className="w-4 h-4" />
                    Análisis de Documentos
                  </h4>
                  <div className="space-y-3">
                    {verification.documents.map((document) => (
                      <div key={document.id} className="flex justify-between items-center">
                        <span className="text-sm">{getDocumentTypeLabel(document.type)}:</span>
                        <div className="flex items-center gap-2">
                          {document.ocrConfidence && (
                            <Badge className={
                              document.ocrConfidence >= 0.8 ? 'bg-green-100 text-green-800' :
                              document.ocrConfidence >= 0.6 ? 'bg-yellow-100 text-yellow-800' :
                              'bg-red-100 text-red-800'
                            }>
                              OCR: {(document.ocrConfidence * 100).toFixed(1)}%
                            </Badge>
                          )}
                          {document.qualityScore && (
                            <Badge className={
                              document.qualityScore >= 0.8 ? 'bg-green-100 text-green-800' :
                              document.qualityScore >= 0.6 ? 'bg-yellow-100 text-yellow-800' :
                              'bg-red-100 text-red-800'
                            }>
                              Calidad: {(document.qualityScore * 100).toFixed(1)}%
                            </Badge>
                          )}
                        </div>
                      </div>
                    ))}
                  </div>
                </div>

                {verification.riskScore && (
                  <div className="border rounded-lg p-4">
                    <h4 className="font-semibold mb-3 flex items-center gap-2">
                      <AlertTriangle className="w-4 h-4" />
                      Evaluación de Riesgo
                    </h4>
                    <div className="space-y-2">
                      <div className="flex justify-between items-center">
                        <span>Nivel de riesgo:</span>
                        <Badge className={
                          verification.riskScore < 0.3 ? 'bg-green-100 text-green-800' :
                          verification.riskScore < 0.7 ? 'bg-yellow-100 text-yellow-800' :
                          'bg-red-100 text-red-800'
                        }>
                          {verification.riskScore < 0.3 ? 'Bajo' :
                           verification.riskScore < 0.7 ? 'Medio' : 'Alto'}
                        </Badge>
                      </div>
                      <p className="text-sm text-gray-600">
                        {verification.riskScore < 0.3 
                          ? 'Verificación de bajo riesgo - Puede aprobarse automáticamente'
                          : verification.riskScore < 0.7
                          ? 'Riesgo moderado - Revisar cuidadosamente antes de aprobar'
                          : 'Alto riesgo - Requiere revisión exhaustiva y posible rechazo'
                        }
                      </p>
                    </div>
                  </div>
                )}
              </div>
            </TabsContent>

            <TabsContent value="decision" className="space-y-4">
              <div className="space-y-6">
                <div className="border rounded-lg p-4 bg-green-50">
                  <h4 className="font-semibold mb-3 flex items-center gap-2 text-green-800">
                    <CheckCircle className="w-4 h-4" />
                    Aprobar Verificación
                  </h4>
                  <div className="space-y-3">
                    <Textarea
                      placeholder="Notas adicionales (opcional)..."
                      value={approvalNotes}
                      onChange={(e) => setApprovalNotes(e.target.value)}
                      className="bg-white"
                    />
                    <Button 
                      onClick={handleApprove}
                      disabled={isProcessing}
                      className="w-full bg-green-600 hover:bg-green-700"
                    >
                      {isProcessing ? 'Procesando...' : 'Aprobar Verificación'}
                    </Button>
                  </div>
                </div>

                <div className="border rounded-lg p-4 bg-red-50">
                  <h4 className="font-semibold mb-3 flex items-center gap-2 text-red-800">
                    <XCircle className="w-4 h-4" />
                    Rechazar Verificación
                  </h4>
                  <div className="space-y-3">
                    <div>
                      <label className="block text-sm font-medium mb-2">
                        Razón del rechazo *
                      </label>
                      <select
                        value={rejectionReason}
                        onChange={(e) => setRejectionReason(e.target.value)}
                        className="w-full p-2 border border-gray-300 rounded-md bg-white"
                        required
                      >
                        <option value="">Seleccionar razón...</option>
                        {rejectionReasons.map((reason) => (
                          <option key={reason} value={reason}>
                            {reason}
                          </option>
                        ))}
                      </select>
                    </div>
                    <Textarea
                      placeholder="Notas adicionales para el usuario..."
                      value={rejectionNotes}
                      onChange={(e) => setRejectionNotes(e.target.value)}
                      className="bg-white"
                    />
                    <Button 
                      onClick={handleReject}
                      disabled={isProcessing || !rejectionReason}
                      variant="destructive"
                      className="w-full"
                    >
                      {isProcessing ? 'Procesando...' : 'Rechazar Verificación'}
                    </Button>
                  </div>
                </div>
              </div>
            </TabsContent>
          </Tabs>
        </DialogContent>
      </Dialog>

      {/* Image Zoom Modal */}
      {selectedImage && (
        <Dialog open={true} onOpenChange={() => setSelectedImage(null)}>
          <DialogContent className="max-w-4xl">
            <DialogHeader>
              <DialogTitle>Vista Ampliada del Documento</DialogTitle>
            </DialogHeader>
            <div className="max-h-[70vh] overflow-auto">
              <img
                src={selectedImage}
                alt="Documento ampliado"
                className="w-full h-auto"
              />
            </div>
          </DialogContent>
        </Dialog>
      )}
    </>
  )
}