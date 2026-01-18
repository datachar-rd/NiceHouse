'use client'

import { useState, useCallback } from 'react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Progress } from '@/components/ui/progress'
import { CheckCircle, Camera, FileText, User, Clock, AlertCircle } from 'lucide-react'
import { DocumentUpload } from './document-upload'
import { SelfieCapture } from './selfie-capture'
import { VerificationStatus } from './verification-status'
import { authFetch } from '@/lib/api/client'

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1'

interface VerificationStep {
  id: string
  title: string
  description: string
  icon: React.ReactNode
  completed: boolean
}

interface VerificationWizardProps {
  onComplete?: () => void
  onCancel?: () => void
}

export function VerificationWizard({ onComplete, onCancel }: VerificationWizardProps) {
  const [currentStep, setCurrentStep] = useState(0)
  const [verificationId, setVerificationId] = useState<string | null>(null)
  const [uploadedDocuments, setUploadedDocuments] = useState<Record<string, boolean>>({})
  const [isSubmitting, setIsSubmitting] = useState(false)

  const steps: VerificationStep[] = [
    {
      id: 'intro',
      title: 'Introducción',
      description: 'Información sobre el proceso',
      icon: <User className="w-5 h-5" />,
      completed: currentStep > 0
    },
    {
      id: 'documents',
      title: 'Documentos',
      description: 'Subir cédula dominicana',
      icon: <FileText className="w-5 h-5" />,
      completed: uploadedDocuments.document_front && uploadedDocuments.document_back
    },
    {
      id: 'selfie',
      title: 'Selfie',
      description: 'Foto de verificación',
      icon: <Camera className="w-5 h-5" />,
      completed: uploadedDocuments.selfie
    },
    {
      id: 'review',
      title: 'Revisión',
      description: 'Confirmar información',
      icon: <CheckCircle className="w-5 h-5" />,
      completed: currentStep > 3
    },
    {
      id: 'processing',
      title: 'Procesando',
      description: 'Verificando identidad',
      icon: <Clock className="w-5 h-5" />,
      completed: false
    }
  ]

  const handleNext = useCallback(() => {
    if (currentStep < steps.length - 1) {
      setCurrentStep(currentStep + 1)
    }
  }, [currentStep, steps.length])

  const handleBack = useCallback(() => {
    if (currentStep > 0) {
      setCurrentStep(currentStep - 1)
    }
  }, [currentStep])

  const handleStartVerification = async () => {
    try {
      const response = await authFetch(`${API_BASE_URL}/verification/start`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          verification_type: 'cedula'
        })
      })
      
      if (response.ok) {
        const data = await response.json()
        setVerificationId(data.id)
        handleNext()
      }
    } catch (error) {
      console.error('Error starting verification:', error)
    }
  }

  const handleDocumentUpload = useCallback((documentType: string, success: boolean) => {
    setUploadedDocuments(prev => ({
      ...prev,
      [documentType]: success
    }))
  }, [])

  const handleSubmitVerification = async () => {
    if (!verificationId) return
    
    setIsSubmitting(true)
    try {
      // Documents are automatically processed after upload
      // No explicit submit endpoint needed
      handleNext()
    } catch (error) {
      console.error('Error submitting verification:', error)
    } finally {
      setIsSubmitting(false)
    }
  }

  const canProceedToNextStep = () => {
    switch (currentStep) {
      case 1: // Documents step
        return uploadedDocuments.document_front && uploadedDocuments.document_back
      case 2: // Selfie step
        return uploadedDocuments.selfie
      case 3: // Review step
        return Object.values(uploadedDocuments).every(Boolean)
      default:
        return true
    }
  }

  const renderStepContent = () => {
    switch (currentStep) {
      case 0:
        return <IntroStep onNext={handleStartVerification} onCancel={onCancel} />
      case 1:
        return (
          <DocumentUpload
            verificationId={verificationId!}
            onDocumentUploaded={handleDocumentUpload}
            onNext={handleNext}
            onBack={handleBack}
            canProceed={canProceedToNextStep()}
          />
        )
      case 2:
        return (
          <SelfieCapture
            verificationId={verificationId!}
            onSelfieUploaded={(success) => handleDocumentUpload('selfie', success)}
            onNext={handleNext}
            onBack={handleBack}
            canProceed={canProceedToNextStep()}
          />
        )
      case 3:
        return (
          <ReviewStep
            uploadedDocuments={uploadedDocuments}
            onSubmit={handleSubmitVerification}
            onBack={handleBack}
            isSubmitting={isSubmitting}
          />
        )
      case 4:
        return (
          <VerificationStatus
            verificationId={verificationId!}
            onComplete={onComplete}
          />
        )
      default:
        return null
    }
  }

  return (
    <div className="max-w-2xl mx-auto p-6">
      <Card>
        <CardHeader>
          <CardTitle className="text-center">Verificación de Identidad</CardTitle>
          
          {/* Progress Steps */}
          <div className="flex items-center justify-between mt-6 mb-4">
            {steps.map((step, index) => (
              <div key={step.id} className="flex flex-col items-center flex-1">
                <div className={`
                  w-10 h-10 rounded-full flex items-center justify-center border-2 transition-colors
                  ${index === currentStep 
                    ? 'bg-blue-600 border-blue-600 text-white' 
                    : step.completed 
                      ? 'bg-green-600 border-green-600 text-white'
                      : 'bg-gray-100 border-gray-300 text-gray-400'
                  }
                `}>
                  {step.completed ? (
                    <CheckCircle className="w-5 h-5" />
                  ) : (
                    step.icon
                  )}
                </div>
                <div className="text-center mt-2">
                  <div className={`text-xs font-medium ${
                    index === currentStep ? 'text-blue-600' : 'text-gray-500'
                  }`}>
                    {step.title}
                  </div>
                </div>
                {index < steps.length - 1 && (
                  <div className={`
                    absolute h-0.5 w-full top-5 left-1/2 -z-10
                    ${step.completed ? 'bg-green-600' : 'bg-gray-300'}
                  `} />
                )}
              </div>
            ))}
          </div>
          
          {/* Progress Bar */}
          <Progress value={(currentStep + 1) / steps.length * 100} className="mt-4" />
        </CardHeader>
        
        <CardContent>
          {renderStepContent()}
        </CardContent>
      </Card>
    </div>
  )
}

function IntroStep({ onNext, onCancel }: { onNext: () => void, onCancel?: () => void }) {
  const requirements = [
    {
      icon: <FileText className="w-5 h-5" />,
      title: 'Cédula dominicana',
      description: 'Frente y reverso legibles'
    },
    {
      icon: <Camera className="w-5 h-5" />,
      title: 'Selfie de verificación',
      description: 'Foto clara de tu rostro'
    },
    {
      icon: <CheckCircle className="w-5 h-5" />,
      title: 'Proceso seguro',
      description: 'Datos protegidos y encriptados'
    }
  ]

  return (
    <div className="text-center space-y-6">
      <div className="w-20 h-20 mx-auto bg-blue-100 rounded-full flex items-center justify-center">
        <User className="w-10 h-10 text-blue-600" />
      </div>
      
      <div>
        <h2 className="text-2xl font-bold mb-2">Verificación de Identidad</h2>
        <p className="text-gray-600">
          Para garantizar la seguridad de la plataforma, necesitamos verificar tu identidad 
          con tu cédula dominicana y una selfie.
        </p>
      </div>

      <div className="space-y-4">
        {requirements.map((req, index) => (
          <div key={index} className="flex items-start space-x-3 text-left">
            <div className="w-10 h-10 bg-green-100 rounded-full flex items-center justify-center flex-shrink-0">
              <div className="text-green-600">{req.icon}</div>
            </div>
            <div>
              <h3 className="font-semibold">{req.title}</h3>
              <p className="text-sm text-gray-600">{req.description}</p>
            </div>
          </div>
        ))}
      </div>

      <div className="flex space-x-3">
        {onCancel && (
          <Button variant="outline" onClick={onCancel} className="flex-1">
            Cancelar
          </Button>
        )}
        <Button onClick={onNext} className="flex-1">
          Comenzar Verificación
        </Button>
      </div>
    </div>
  )
}

function ReviewStep({ 
  uploadedDocuments, 
  onSubmit, 
  onBack, 
  isSubmitting 
}: {
  uploadedDocuments: Record<string, boolean>
  onSubmit: () => void
  onBack: () => void
  isSubmitting: boolean
}) {
  const getDocumentName = (key: string) => {
    switch (key) {
      case 'document_front': return 'Cédula (frente)'
      case 'document_back': return 'Cédula (reverso)'
      case 'selfie': return 'Selfie de verificación'
      default: return key
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-xl font-bold mb-4">Revisar Información</h2>
        
        <Card>
          <CardHeader>
            <CardTitle className="text-lg">Documentos Subidos</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="space-y-3">
              {Object.entries(uploadedDocuments).map(([key, uploaded]) => (
                <div key={key} className="flex items-center space-x-3">
                  <CheckCircle className="w-5 h-5 text-green-600" />
                  <span>{getDocumentName(key)}</span>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>

        <div className="mt-4 p-4 bg-amber-50 border border-amber-200 rounded-lg">
          <div className="flex items-start space-x-3">
            <AlertCircle className="w-5 h-5 text-amber-600 flex-shrink-0 mt-0.5" />
            <div className="text-sm text-amber-800">
              <p className="font-medium">Importante:</p>
              <p>
                Una vez enviados, tus documentos serán procesados de forma segura. 
                El proceso puede tomar entre 5-15 minutos.
              </p>
            </div>
          </div>
        </div>
      </div>

      <div className="flex space-x-3">
        <Button variant="outline" onClick={onBack} className="flex-1">
          Atrás
        </Button>
        <Button 
          onClick={onSubmit} 
          disabled={isSubmitting}
          className="flex-1"
        >
          {isSubmitting ? 'Enviando...' : 'Enviar Verificación'}
        </Button>
      </div>
    </div>
  )
}