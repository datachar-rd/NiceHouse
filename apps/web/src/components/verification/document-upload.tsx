'use client'

import { useState, useRef, useCallback } from 'react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Upload, Camera, FileText, CheckCircle, AlertCircle, X } from 'lucide-react'
import Image from 'next/image'
import { authFetch } from '@/lib/api/client'

interface DocumentUploadProps {
  verificationId: string
  onDocumentUploaded: (documentType: string, success: boolean) => void
  onNext: () => void
  onBack: () => void
  canProceed: boolean
}

interface UploadedDocument {
  file: File
  preview: string
  uploaded: boolean
  uploading: boolean
  error?: string
}

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1'

export function DocumentUpload({ 
  verificationId, 
  onDocumentUploaded, 
  onNext, 
  onBack, 
  canProceed 
}: DocumentUploadProps) {
  const [documents, setDocuments] = useState<{
    document_front?: UploadedDocument
    document_back?: UploadedDocument
  }>({})
  
  const frontInputRef = useRef<HTMLInputElement>(null)
  const backInputRef = useRef<HTMLInputElement>(null)

  const handleFileSelect = useCallback((documentType: 'document_front' | 'document_back', file: File) => {
    if (!file.type.startsWith('image/')) {
      alert('Por favor selecciona una imagen válida')
      return
    }

    if (file.size > 10 * 1024 * 1024) { // 10MB limit
      alert('El archivo es demasiado grande. Máximo 10MB.')
      return
    }

    const preview = URL.createObjectURL(file)
    
    setDocuments(prev => ({
      ...prev,
      [documentType]: {
        file,
        preview,
        uploaded: false,
        uploading: false
      }
    }))
  }, [])

  const uploadDocument = useCallback(async (documentType: 'document_front' | 'document_back') => {
    const document = documents[documentType]
    if (!document) return

    setDocuments(prev => ({
      ...prev,
      [documentType]: { ...document, uploading: true, error: undefined }
    }))

    try {
      const formData = new FormData()
      formData.append('file', document.file)
      formData.append('document_type', documentType)

      const response = await authFetch(`${API_BASE_URL}/verification/${verificationId}/upload-document`, {
        method: 'POST',
        body: formData
      })

      if (response.ok) {
        setDocuments(prev => ({
          ...prev,
          [documentType]: { ...document, uploaded: true, uploading: false }
        }))
        onDocumentUploaded(documentType, true)
      } else {
        const error = await response.text()
        throw new Error(error)
      }
    } catch (error) {
      setDocuments(prev => ({
        ...prev,
        [documentType]: { 
          ...document, 
          uploading: false, 
          error: error instanceof Error ? error.message : 'Error al subir documento'
        }
      }))
      onDocumentUploaded(documentType, false)
    }
  }, [documents, verificationId, onDocumentUploaded])

  const removeDocument = useCallback((documentType: 'document_front' | 'document_back') => {
    const document = documents[documentType]
    if (document?.preview) {
      URL.revokeObjectURL(document.preview)
    }
    
    setDocuments(prev => {
      const newDocs = { ...prev }
      delete newDocs[documentType]
      return newDocs
    })
    
    onDocumentUploaded(documentType, false)
  }, [documents, onDocumentUploaded])

  const getQualityGuidance = () => (
    <div className="bg-blue-50 border border-blue-200 rounded-lg p-4 mb-6">
      <h3 className="font-semibold text-blue-900 mb-2 flex items-center">
        <FileText className="w-4 h-4 mr-2" />
        Consejos para mejores fotos
      </h3>
      <ul className="text-sm text-blue-800 space-y-1">
        <li>• Asegúrate de que toda la cédula sea visible</li>
        <li>• Usa buena iluminación, evita sombras</li>
        <li>• Mantén la cédula plana, sin dobleces</li>
        <li>• Evita reflejos y brillos</li>
        <li>• El texto debe ser legible y claro</li>
      </ul>
    </div>
  )

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-xl font-bold mb-2">Subir Cédula Dominicana</h2>
        <p className="text-gray-600 mb-4">
          Necesitamos fotos claras del frente y reverso de tu cédula para verificar tu identidad.
        </p>
        
        {getQualityGuidance()}
      </div>

      {/* Front Document */}
      <Card>
        <CardHeader>
          <CardTitle className="text-lg flex items-center">
            <FileText className="w-5 h-5 mr-2" />
            Frente de la Cédula
          </CardTitle>
        </CardHeader>
        <CardContent>
          {!documents.document_front ? (
            <div className="border-2 border-dashed border-gray-300 rounded-lg p-8 text-center">
              <Camera className="w-12 h-12 text-gray-400 mx-auto mb-4" />
              <p className="text-gray-600 mb-4">Sube una foto del frente de tu cédula</p>
              <div className="space-x-3">
                <Button
                  variant="outline"
                  onClick={() => frontInputRef.current?.click()}
                >
                  <Upload className="w-4 h-4 mr-2" />
                  Seleccionar Archivo
                </Button>
              </div>
              <input
                ref={frontInputRef}
                type="file"
                accept="image/*"
                className="hidden"
                onChange={(e) => {
                  const file = e.target.files?.[0]
                  if (file) handleFileSelect('document_front', file)
                }}
              />
            </div>
          ) : (
            <DocumentPreview
              document={documents.document_front}
              onUpload={() => uploadDocument('document_front')}
              onRemove={() => removeDocument('document_front')}
            />
          )}
        </CardContent>
      </Card>

      {/* Back Document */}
      <Card>
        <CardHeader>
          <CardTitle className="text-lg flex items-center">
            <FileText className="w-5 h-5 mr-2" />
            Reverso de la Cédula
          </CardTitle>
        </CardHeader>
        <CardContent>
          {!documents.document_back ? (
            <div className="border-2 border-dashed border-gray-300 rounded-lg p-8 text-center">
              <Camera className="w-12 h-12 text-gray-400 mx-auto mb-4" />
              <p className="text-gray-600 mb-4">Sube una foto del reverso de tu cédula</p>
              <div className="space-x-3">
                <Button
                  variant="outline"
                  onClick={() => backInputRef.current?.click()}
                >
                  <Upload className="w-4 h-4 mr-2" />
                  Seleccionar Archivo
                </Button>
              </div>
              <input
                ref={backInputRef}
                type="file"
                accept="image/*"
                className="hidden"
                onChange={(e) => {
                  const file = e.target.files?.[0]
                  if (file) handleFileSelect('document_back', file)
                }}
              />
            </div>
          ) : (
            <DocumentPreview
              document={documents.document_back}
              onUpload={() => uploadDocument('document_back')}
              onRemove={() => removeDocument('document_back')}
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

function DocumentPreview({ 
  document, 
  onUpload, 
  onRemove 
}: {
  document: UploadedDocument
  onUpload: () => void
  onRemove: () => void
}) {
  return (
    <div className="space-y-4">
      <div className="relative">
        <Image
          src={document.preview}
          alt="Document preview"
          width={400}
          height={250}
          className="w-full h-48 object-cover rounded-lg border"
        />
        <Button
          variant="destructive"
          size="sm"
          className="absolute top-2 right-2"
          onClick={onRemove}
        >
          <X className="w-4 h-4" />
        </Button>
      </div>

      <div className="flex items-center justify-between">
        <div className="flex items-center space-x-2">
          {document.uploaded ? (
            <>
              <CheckCircle className="w-5 h-5 text-green-600" />
              <span className="text-green-600 font-medium">Subido correctamente</span>
            </>
          ) : document.error ? (
            <>
              <AlertCircle className="w-5 h-5 text-red-600" />
              <span className="text-red-600 text-sm">{document.error}</span>
            </>
          ) : (
            <span className="text-gray-600">Listo para subir</span>
          )}
        </div>

        {!document.uploaded && (
          <Button
            onClick={onUpload}
            disabled={document.uploading}
            size="sm"
          >
            {document.uploading ? 'Subiendo...' : 'Subir'}
          </Button>
        )}
      </div>

      {document.error && (
        <Button
          variant="outline"
          onClick={onUpload}
          disabled={document.uploading}
          className="w-full"
        >
          Reintentar
        </Button>
      )}
    </div>
  )
}