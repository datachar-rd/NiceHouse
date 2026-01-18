'use client'

import { useState, useRef, useCallback, useEffect } from 'react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Camera, RefreshCw, CheckCircle, AlertCircle, User } from 'lucide-react'
import Image from 'next/image'
import { authFetch } from '@/lib/api/client'

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1'

interface SelfieCaptureProps {
  verificationId: string
  onSelfieUploaded: (success: boolean) => void
  onNext: () => void
  onBack: () => void
  canProceed: boolean
}

interface CapturedSelfie {
  file: File
  preview: string
  uploaded: boolean
  uploading: boolean
  error?: string
  livenessScore?: number
}

export function SelfieCapture({ 
  verificationId, 
  onSelfieUploaded, 
  onNext, 
  onBack, 
  canProceed 
}: SelfieCaptureProps) {
  const [selfie, setSelfie] = useState<CapturedSelfie | null>(null)
  const [isCapturing, setIsCapturing] = useState(false)
  const [stream, setStream] = useState<MediaStream | null>(null)
  const [cameraError, setCameraError] = useState<string | null>(null)
  
  const videoRef = useRef<HTMLVideoElement>(null)
  const canvasRef = useRef<HTMLCanvasElement>(null)
  const fileInputRef = useRef<HTMLInputElement>(null)

  const startCamera = useCallback(async () => {
    try {
      setCameraError(null)
      const mediaStream = await navigator.mediaDevices.getUserMedia({
        video: {
          width: { ideal: 640 },
          height: { ideal: 480 },
          facingMode: 'user'
        }
      })
      
      setStream(mediaStream)
      if (videoRef.current) {
        videoRef.current.srcObject = mediaStream
      }
      setIsCapturing(true)
    } catch (error) {
      setCameraError('No se pudo acceder a la cámara. Verifica los permisos.')
      console.error('Camera error:', error)
    }
  }, [])

  const stopCamera = useCallback(() => {
    if (stream) {
      stream.getTracks().forEach(track => track.stop())
      setStream(null)
    }
    setIsCapturing(false)
  }, [stream])

  const capturePhoto = useCallback(() => {
    if (!videoRef.current || !canvasRef.current) return

    const video = videoRef.current
    const canvas = canvasRef.current
    const context = canvas.getContext('2d')

    if (!context) return

    canvas.width = video.videoWidth
    canvas.height = video.videoHeight
    context.drawImage(video, 0, 0)

    canvas.toBlob((blob) => {
      if (!blob) return

      const file = new File([blob], 'selfie.jpg', { type: 'image/jpeg' })
      const preview = URL.createObjectURL(blob)

      setSelfie({
        file,
        preview,
        uploaded: false,
        uploading: false
      })

      stopCamera()
    }, 'image/jpeg', 0.8)
  }, [stopCamera])

  const handleFileSelect = useCallback((file: File) => {
    if (!file.type.startsWith('image/')) {
      alert('Por favor selecciona una imagen válida')
      return
    }

    if (file.size > 10 * 1024 * 1024) {
      alert('El archivo es demasiado grande. Máximo 10MB.')
      return
    }

    const preview = URL.createObjectURL(file)
    setSelfie({
      file,
      preview,
      uploaded: false,
      uploading: false
    })
  }, [])

  const uploadSelfie = useCallback(async () => {
    if (!selfie) return

    setSelfie(prev => prev ? { ...prev, uploading: true, error: undefined } : null)

    try {
      const formData = new FormData()
      formData.append('file', selfie.file)
      formData.append('document_type', 'selfie')

      const response = await authFetch(`${API_BASE_URL}/verification/${verificationId}/upload-document`, {
        method: 'POST',
        body: formData
      })

      if (response.ok) {
        const result = await response.json()
        setSelfie(prev => prev ? { 
          ...prev, 
          uploaded: true, 
          uploading: false,
          livenessScore: result.liveness_score 
        } : null)
        onSelfieUploaded(true)
      } else {
        const error = await response.text()
        throw new Error(error)
      }
    } catch (error) {
      setSelfie(prev => prev ? { 
        ...prev, 
        uploading: false, 
        error: error instanceof Error ? error.message : 'Error al subir selfie'
      } : null)
      onSelfieUploaded(false)
    }
  }, [selfie, verificationId, onSelfieUploaded])

  const retakeSelfie = useCallback(() => {
    if (selfie?.preview) {
      URL.revokeObjectURL(selfie.preview)
    }
    setSelfie(null)
    onSelfieUploaded(false)
  }, [selfie, onSelfieUploaded])

  useEffect(() => {
    return () => {
      stopCamera()
      if (selfie?.preview) {
        URL.revokeObjectURL(selfie.preview)
      }
    }
  }, [stopCamera, selfie])

  const getLivenessGuidance = () => (
    <div className="bg-green-50 border border-green-200 rounded-lg p-4 mb-6">
      <h3 className="font-semibold text-green-900 mb-2 flex items-center">
        <User className="w-4 h-4 mr-2" />
        Consejos para una buena selfie
      </h3>
      <ul className="text-sm text-green-800 space-y-1">
        <li>• Mira directamente a la cámara</li>
        <li>• Asegúrate de tener buena iluminación</li>
        <li>• Mantén una expresión neutral</li>
        <li>• No uses lentes oscuros o sombreros</li>
        <li>• Tu rostro debe ocupar la mayor parte de la foto</li>
      </ul>
    </div>
  )

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-xl font-bold mb-2">Selfie de Verificación</h2>
        <p className="text-gray-600 mb-4">
          Toma una selfie clara para verificar que eres la persona de la cédula.
        </p>
        
        {getLivenessGuidance()}
      </div>

      <Card>
        <CardHeader>
          <CardTitle className="text-lg flex items-center">
            <Camera className="w-5 h-5 mr-2" />
            Captura tu Selfie
          </CardTitle>
        </CardHeader>
        <CardContent>
          {!selfie ? (
            <div className="space-y-4">
              {isCapturing ? (
                <div className="relative">
                  <video
                    ref={videoRef}
                    autoPlay
                    playsInline
                    muted
                    className="w-full h-64 object-cover rounded-lg bg-gray-100"
                  />
                  <canvas ref={canvasRef} className="hidden" />
                  
                  <div className="absolute inset-0 border-2 border-dashed border-white rounded-lg pointer-events-none">
                    <div className="absolute inset-4 border border-white rounded-full opacity-50"></div>
                  </div>
                  
                  <div className="flex justify-center space-x-3 mt-4">
                    <Button onClick={capturePhoto} size="lg">
                      <Camera className="w-5 h-5 mr-2" />
                      Capturar
                    </Button>
                    <Button variant="outline" onClick={stopCamera}>
                      Cancelar
                    </Button>
                  </div>
                </div>
              ) : (
                <div className="text-center space-y-4">
                  {cameraError ? (
                    <div className="p-4 bg-red-50 border border-red-200 rounded-lg">
                      <AlertCircle className="w-8 h-8 text-red-600 mx-auto mb-2" />
                      <p className="text-red-800 text-sm">{cameraError}</p>
                    </div>
                  ) : (
                    <div className="w-32 h-32 bg-gray-100 rounded-full mx-auto flex items-center justify-center">
                      <Camera className="w-12 h-12 text-gray-400" />
                    </div>
                  )}
                  
                  <div className="space-x-3">
                    <Button onClick={startCamera} disabled={!!cameraError}>
                      <Camera className="w-4 h-4 mr-2" />
                      Usar Cámara
                    </Button>
                    <Button
                      variant="outline"
                      onClick={() => fileInputRef.current?.click()}
                    >
                      Subir Archivo
                    </Button>
                  </div>
                  
                  <input
                    ref={fileInputRef}
                    type="file"
                    accept="image/*"
                    className="hidden"
                    onChange={(e) => {
                      const file = e.target.files?.[0]
                      if (file) handleFileSelect(file)
                    }}
                  />
                </div>
              )}
            </div>
          ) : (
            <SelfiePreview
              selfie={selfie}
              onUpload={uploadSelfie}
              onRetake={retakeSelfie}
            />
          )}
        </CardContent>
      </Card>

      {/* Navigation */}
      <div className="flex space-x-3">
        <Button variant="outline" onClick={onBack} className="flex-1">
          Atrás
        </Button>
        <Button 
          onClick={onNext} 
          disabled={!canProceed}
          className="flex-1"
        >
          Continuar
        </Button>
      </div>
    </div>
  )
}

function SelfiePreview({ 
  selfie, 
  onUpload, 
  onRetake 
}: {
  selfie: CapturedSelfie
  onUpload: () => void
  onRetake: () => void
}) {
  return (
    <div className="space-y-4">
      <div className="relative">
        <Image
          src={selfie.preview}
          alt="Selfie preview"
          width={300}
          height={300}
          className="w-full h-64 object-cover rounded-lg border"
        />
      </div>

      <div className="flex items-center justify-between">
        <div className="flex items-center space-x-2">
          {selfie.uploaded ? (
            <>
              <CheckCircle className="w-5 h-5 text-green-600" />
              <div>
                <span className="text-green-600 font-medium block">Subido correctamente</span>
                {selfie.livenessScore && (
                  <span className="text-sm text-gray-600">
                    Puntuación de vida: {(selfie.livenessScore * 100).toFixed(1)}%
                  </span>
                )}
              </div>
            </>
          ) : selfie.error ? (
            <>
              <AlertCircle className="w-5 h-5 text-red-600" />
              <span className="text-red-600 text-sm">{selfie.error}</span>
            </>
          ) : (
            <span className="text-gray-600">Listo para subir</span>
          )}
        </div>
      </div>

      <div className="flex space-x-3">
        <Button
          variant="outline"
          onClick={onRetake}
          disabled={selfie.uploading}
          className="flex-1"
        >
          <RefreshCw className="w-4 h-4 mr-2" />
          Tomar Otra
        </Button>
        
        {!selfie.uploaded && (
          <Button
            onClick={onUpload}
            disabled={selfie.uploading}
            className="flex-1"
          >
            {selfie.uploading ? 'Subiendo...' : 'Subir Selfie'}
          </Button>
        )}
      </div>

      {selfie.error && (
        <Button
          variant="outline"
          onClick={onUpload}
          disabled={selfie.uploading}
          className="w-full"
        >
          Reintentar
        </Button>
      )}
    </div>
  )
}