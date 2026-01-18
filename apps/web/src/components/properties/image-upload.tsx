'use client'

import { useState, useRef, useCallback } from 'react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Badge } from '@/components/ui/badge'
import { 
  Upload, 
  X, 
  Image as ImageIcon, 
  Star, 
  Loader2,
  Camera,
  FileImage,
  AlertCircle
} from 'lucide-react'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { authFetch } from '@/lib/auth-utils'
import { API_BASE_URL } from '@/lib/constants'
import { cn } from '@/lib/utils'

interface ImageUploadProps {
  propertyId: string
  existingImages?: PropertyImage[]
  onImagesUpdate?: (images: PropertyImage[]) => void
  maxImages?: number
  className?: string
}

interface PropertyImage {
  id: string
  image_url: string
  filename: string
  title?: string
  alt_text?: string
  is_primary: boolean
  display_order: number
  file_size?: number
  width?: number
  height?: number
  mime_type: string
}

interface UploadProgress {
  [key: string]: number
}

const MAX_FILE_SIZE = 10 * 1024 * 1024 // 10MB
const ALLOWED_TYPES = ['image/jpeg', 'image/png', 'image/webp', 'image/heic']
const MAX_IMAGES = 20

export default function ImageUpload({ 
  propertyId, 
  existingImages = [], 
  onImagesUpdate,
  maxImages = MAX_IMAGES,
  className 
}: ImageUploadProps) {
  const [images, setImages] = useState<PropertyImage[]>(existingImages)
  const [uploadProgress, setUploadProgress] = useState<UploadProgress>({})
  const [dragActive, setDragActive] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const fileInputRef = useRef<HTMLInputElement>(null)

  const validateFile = (file: File): string | null => {
    if (file.size > MAX_FILE_SIZE) {
      return `El archivo ${file.name} es muy grande. Máximo 10MB.`
    }
    
    if (!ALLOWED_TYPES.includes(file.type)) {
      return `Tipo de archivo no válido: ${file.name}. Solo se permiten imágenes JPEG, PNG, WebP y HEIC.`
    }
    
    return null
  }

  const uploadFile = async (file: File, displayOrder: number) => {
    const fileKey = `${file.name}-${Date.now()}`
    
    try {
      setUploadProgress(prev => ({ ...prev, [fileKey]: 0 }))
      
      const formData = new FormData()
      formData.append('file', file)
      formData.append('display_order', displayOrder.toString())
      
      const response = await authFetch(`${API_BASE_URL}/properties/${propertyId}/images`, {
        method: 'POST',
        body: formData,
      })

      if (!response.ok) {
        throw new Error(`Error uploading ${file.name}`)
      }

      const uploadedImage: PropertyImage = await response.json()
      
      setImages(prev => {
        const updated = [...prev, uploadedImage].sort((a, b) => a.display_order - b.display_order)
        onImagesUpdate?.(updated)
        return updated
      })
      
      setUploadProgress(prev => {
        const updated = { ...prev }
        delete updated[fileKey]
        return updated
      })
      
    } catch (error) {
      console.error('Upload error:', error)
      setError(`Error subiendo ${file.name}`)
      setUploadProgress(prev => {
        const updated = { ...prev }
        delete updated[fileKey]
        return updated
      })
    }
  }

  const handleFiles = useCallback(async (files: FileList | File[]) => {
    setError(null)
    const fileArray = Array.from(files)
    
    // Validate all files first
    for (const file of fileArray) {
      const error = validateFile(file)
      if (error) {
        setError(error)
        return
      }
    }
    
    // Check total count
    if (images.length + fileArray.length > maxImages) {
      setError(`No puedes subir más de ${maxImages} imágenes. Actualmente tienes ${images.length}.`)
      return
    }
    
    // Upload files sequentially with proper display order
    for (let i = 0; i < fileArray.length; i++) {
      const file = fileArray[i]
      const displayOrder = images.length + i
      await uploadFile(file, displayOrder)
    }
  }, [images.length, maxImages, propertyId, onImagesUpdate])

  const handleDrag = useCallback((e: React.DragEvent) => {
    e.preventDefault()
    e.stopPropagation()
    if (e.type === 'dragenter' || e.type === 'dragover') {
      setDragActive(true)
    } else if (e.type === 'dragleave') {
      setDragActive(false)
    }
  }, [])

  const handleDrop = useCallback((e: React.DragEvent) => {
    e.preventDefault()
    e.stopPropagation()
    setDragActive(false)
    
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      handleFiles(e.dataTransfer.files)
    }
  }, [handleFiles])

  const handleInputChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files[0]) {
      handleFiles(e.target.files)
    }
  }

  const deleteImage = async (imageId: string) => {
    try {
      const response = await authFetch(`${API_BASE_URL}/properties/${propertyId}/images/${imageId}`, {
        method: 'DELETE'
      })

      if (response.ok) {
        setImages(prev => {
          const updated = prev.filter(img => img.id !== imageId)
          onImagesUpdate?.(updated)
          return updated
        })
      }
    } catch (error) {
      console.error('Error deleting image:', error)
      setError('Error eliminando la imagen')
    }
  }

  const setPrimaryImage = async (imageId: string) => {
    try {
      const response = await authFetch(`${API_BASE_URL}/properties/${propertyId}/images/${imageId}/set-primary`, {
        method: 'PUT'
      })

      if (response.ok) {
        setImages(prev => {
          const updated = prev.map(img => ({
            ...img,
            is_primary: img.id === imageId
          }))
          onImagesUpdate?.(updated)
          return updated
        })
      }
    } catch (error) {
      console.error('Error setting primary image:', error)
      setError('Error estableciendo imagen principal')
    }
  }

  const updateImageOrder = async (imageId: string, newOrder: number) => {
    try {
      const response = await authFetch(`${API_BASE_URL}/properties/${propertyId}/images/${imageId}`, {
        method: 'PUT',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ display_order: newOrder }),
      })

      if (response.ok) {
        setImages(prev => {
          const updated = prev.map(img => 
            img.id === imageId ? { ...img, display_order: newOrder } : img
          ).sort((a, b) => a.display_order - b.display_order)
          onImagesUpdate?.(updated)
          return updated
        })
      }
    } catch (error) {
      console.error('Error updating image order:', error)
      setError('Error actualizando orden de imagen')
    }
  }

  const updateImageDetails = async (imageId: string, title: string, altText: string) => {
    try {
      const response = await authFetch(`${API_BASE_URL}/properties/${propertyId}/images/${imageId}`, {
        method: 'PUT',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ 
          title: title || null,
          alt_text: altText || null,
        }),
      })

      if (response.ok) {
        setImages(prev => {
          const updated = prev.map(img => 
            img.id === imageId ? { ...img, title, alt_text: altText } : img
          )
          onImagesUpdate?.(updated)
          return updated
        })
      }
    } catch (error) {
      console.error('Error updating image details:', error)
      setError('Error actualizando detalles de imagen')
    }
  }

  const formatFileSize = (bytes?: number) => {
    if (!bytes) return ''
    const mb = bytes / (1024 * 1024)
    return `${mb.toFixed(1)} MB`
  }

  return (
    <div className={className}>
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Camera className="h-5 w-5" />
            Imágenes de la Propiedad
            <Badge variant="outline">
              {images.length}/{maxImages}
            </Badge>
          </CardTitle>
        </CardHeader>
        <CardContent className="space-y-6">
          {error && (
            <Alert variant="destructive">
              <AlertCircle className="h-4 w-4" />
              <AlertDescription>{error}</AlertDescription>
            </Alert>
          )}

          {/* Upload Area */}
          {images.length < maxImages && (
            <div
              className={cn(
                "border-2 border-dashed border-gray-300 rounded-lg p-8 text-center cursor-pointer transition-colors",
                dragActive && "border-blue-500 bg-blue-50",
                "hover:border-gray-400 hover:bg-gray-50"
              )}
              onDragEnter={handleDrag}
              onDragLeave={handleDrag}
              onDragOver={handleDrag}
              onDrop={handleDrop}
              onClick={() => fileInputRef.current?.click()}
            >
              <div className="space-y-4">
                <div className="flex justify-center">
                  <Upload className="h-12 w-12 text-gray-400" />
                </div>
                <div>
                  <p className="text-lg font-semibold text-gray-700">
                    Subir Imágenes
                  </p>
                  <p className="text-gray-500 mt-1">
                    Arrastra y suelta imágenes aquí, o haz clic para seleccionar
                  </p>
                  <p className="text-sm text-gray-400 mt-2">
                    JPEG, PNG, WebP, HEIC • Máximo 10MB por imagen
                  </p>
                </div>
                <Button variant="outline" type="button">
                  <FileImage className="mr-2 h-4 w-4" />
                  Seleccionar Archivos
                </Button>
              </div>
              
              <input
                ref={fileInputRef}
                type="file"
                accept="image/jpeg,image/png,image/webp,image/heic"
                multiple
                onChange={handleInputChange}
                className="hidden"
              />
            </div>
          )}

          {/* Upload Progress */}
          {Object.keys(uploadProgress).length > 0 && (
            <div className="space-y-2">
              <h4 className="font-medium">Subiendo imágenes...</h4>
              {Object.entries(uploadProgress).map(([key, progress]) => (
                <div key={key} className="flex items-center gap-3">
                  <Loader2 className="h-4 w-4 animate-spin" />
                  <div className="flex-1 bg-gray-200 rounded-full h-2">
                    <div 
                      className="bg-blue-500 h-2 rounded-full transition-all duration-300"
                      style={{ width: `${progress}%` }}
                    />
                  </div>
                  <span className="text-sm text-gray-600">{progress}%</span>
                </div>
              ))}
            </div>
          )}

          {/* Images Grid */}
          {images.length > 0 && (
            <div className="space-y-4">
              <h4 className="font-medium">Imágenes Subidas</h4>
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                {images.map((image, index) => (
                  <ImageCard
                    key={image.id}
                    image={image}
                    index={index}
                    totalImages={images.length}
                    onDelete={deleteImage}
                    onSetPrimary={setPrimaryImage}
                    onUpdateOrder={updateImageOrder}
                    onUpdateDetails={updateImageDetails}
                  />
                ))}
              </div>
              
              {images.length === 0 && (
                <div className="text-center py-8 text-gray-500">
                  <ImageIcon className="h-12 w-12 mx-auto mb-2 opacity-50" />
                  <p>No hay imágenes aún</p>
                </div>
              )}
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  )
}

interface ImageCardProps {
  image: PropertyImage
  index: number
  totalImages: number
  onDelete: (id: string) => void
  onSetPrimary: (id: string) => void
  onUpdateOrder: (id: string, order: number) => void
  onUpdateDetails: (id: string, title: string, altText: string) => void
}

function ImageCard({
  image,
  index,
  totalImages,
  onDelete,
  onSetPrimary,
  onUpdateOrder,
  onUpdateDetails
}: ImageCardProps) {
  const [title, setTitle] = useState(image.title || '')
  const [altText, setAltText] = useState(image.alt_text || '')
  const [showDetails, setShowDetails] = useState(false)

  const handleSaveDetails = () => {
    onUpdateDetails(image.id, title, altText)
    setShowDetails(false)
  }

  return (
    <Card className="overflow-hidden">
      <div className="relative">
        <img
          src={image.image_url}
          alt={image.alt_text || image.filename}
          className="w-full h-48 object-cover"
        />
        
        <div className="absolute top-2 left-2 flex gap-1">
          {image.is_primary && (
            <Badge className="bg-yellow-500">
              <Star className="h-3 w-3 mr-1" />
              Principal
            </Badge>
          )}
          <Badge variant="outline" className="bg-white/90">
            #{image.display_order + 1}
          </Badge>
        </div>
        
        <div className="absolute top-2 right-2">
          <Button
            variant="destructive"
            size="sm"
            onClick={() => onDelete(image.id)}
          >
            <X className="h-3 w-3" />
          </Button>
        </div>
      </div>
      
      <CardContent className="p-3 space-y-2">
        <div className="flex justify-between items-start">
          <div className="flex-1 min-w-0">
            <p className="text-sm font-medium truncate">{image.filename}</p>
            <p className="text-xs text-gray-500">
              {image.width && image.height && `${image.width}×${image.height} • `}
              {image.file_size && `${(image.file_size / (1024 * 1024)).toFixed(1)} MB`}
            </p>
          </div>
        </div>
        
        <div className="flex gap-1 flex-wrap">
          {!image.is_primary && (
            <Button
              variant="outline"
              size="sm"
              onClick={() => onSetPrimary(image.id)}
            >
              <Star className="h-3 w-3 mr-1" />
              Principal
            </Button>
          )}
          
          {index > 0 && (
            <Button
              variant="outline"
              size="sm"
              onClick={() => onUpdateOrder(image.id, image.display_order - 1)}
            >
              ←
            </Button>
          )}
          
          {index < totalImages - 1 && (
            <Button
              variant="outline"
              size="sm"
              onClick={() => onUpdateOrder(image.id, image.display_order + 1)}
            >
              →
            </Button>
          )}
        </div>
        
        {showDetails ? (
          <div className="space-y-2">
            <Input
              placeholder="Título de la imagen"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
            />
            <Input
              placeholder="Texto alternativo"
              value={altText}
              onChange={(e) => setAltText(e.target.value)}
            />
            <div className="flex gap-1">
              <Button size="sm" onClick={handleSaveDetails}>
                Guardar
              </Button>
              <Button 
                variant="outline" 
                size="sm" 
                onClick={() => setShowDetails(false)}
              >
                Cancelar
              </Button>
            </div>
          </div>
        ) : (
          <Button
            variant="ghost"
            size="sm"
            className="w-full"
            onClick={() => setShowDetails(true)}
          >
            Editar Detalles
          </Button>
        )}
      </CardContent>
    </Card>
  )
}