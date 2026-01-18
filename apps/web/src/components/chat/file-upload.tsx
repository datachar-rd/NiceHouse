'use client'

import React, { useRef, useState, useCallback } from 'react'
import { Upload, X, File, Image, AlertCircle } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Progress } from '@/components/ui/progress'
import { useToast } from '@/components/ui/use-toast'
import { useAuth } from '@/providers/auth-provider'
import { cn } from '@/lib/utils'

interface FileUploadProps {
  conversationId: string
  onFileUploaded: (message: any) => void
  onUploadStart?: () => void
  onUploadEnd?: () => void
  className?: string
  disabled?: boolean
}

interface UploadingFile {
  file: File
  progress: number
  error?: string
  preview?: string
}

const MAX_FILE_SIZE = 10 * 1024 * 1024 // 10MB
const ALLOWED_TYPES = [
  'image/jpeg',
  'image/png',
  'image/webp',
  'image/gif',
  'application/pdf',
  'text/plain',
  'application/msword',
  'application/vnd.openxmlformats-officedocument.wordprocessingml.document'
]

export function FileUpload({ 
  conversationId, 
  onFileUploaded, 
  onUploadStart, 
  onUploadEnd, 
  className, 
  disabled 
}: FileUploadProps) {
  const { getValidToken } = useAuth()
  const { toast } = useToast()
  const fileInputRef = useRef<HTMLInputElement>(null)
  const [uploadingFiles, setUploadingFiles] = useState<UploadingFile[]>([])
  const [isDragOver, setIsDragOver] = useState(false)

  // Validate file
  const validateFile = useCallback((file: File): string | null => {
    if (file.size > MAX_FILE_SIZE) {
      return `File size must be less than ${MAX_FILE_SIZE / 1024 / 1024}MB`
    }
    
    if (!ALLOWED_TYPES.includes(file.type)) {
      return 'File type not supported'
    }
    
    return null
  }, [])

  // Create file preview
  const createPreview = useCallback((file: File): Promise<string | undefined> => {
    return new Promise((resolve) => {
      if (file.type.startsWith('image/')) {
        const reader = new FileReader()
        reader.onload = (e) => resolve(e.target?.result as string)
        reader.onerror = () => resolve(undefined)
        reader.readAsDataURL(file)
      } else {
        resolve(undefined)
      }
    })
  }, [])

  // Upload file
  const uploadFile = useCallback(async (file: File) => {
    const validation = validateFile(file)
    if (validation) {
      toast({
        title: "Invalid File",
        description: validation,
        variant: "destructive"
      })
      return
    }

    const preview = await createPreview(file)
    const uploadingFile: UploadingFile = {
      file,
      progress: 0,
      preview
    }

    setUploadingFiles(prev => [...prev, uploadingFile])
    onUploadStart?.()

    try {
      const token = await getValidToken()
      const formData = new FormData()
      formData.append('file', file)

      const xhr = new XMLHttpRequest()

      // Track upload progress
      xhr.upload.addEventListener('progress', (e) => {
        if (e.lengthComputable) {
          const progress = Math.round((e.loaded / e.total) * 100)
          setUploadingFiles(prev => 
            prev.map(uf => 
              uf.file === file ? { ...uf, progress } : uf
            )
          )
        }
      })

      // Handle completion
      xhr.addEventListener('load', () => {
        if (xhr.status === 201) {
          try {
            const response = JSON.parse(xhr.responseText)
            onFileUploaded(response.message)
            
            // Remove from uploading list
            setUploadingFiles(prev => prev.filter(uf => uf.file !== file))
            
            toast({
              title: "File Uploaded",
              description: `${file.name} uploaded successfully`
            })
          } catch (error) {
            console.error('Failed to parse upload response:', error)
            setUploadingFiles(prev => 
              prev.map(uf => 
                uf.file === file 
                  ? { ...uf, error: 'Upload failed' }
                  : uf
              )
            )
          }
        } else {
          setUploadingFiles(prev => 
            prev.map(uf => 
              uf.file === file 
                ? { ...uf, error: `Upload failed (${xhr.status})` }
                : uf
            )
          )
        }
        onUploadEnd?.()
      })

      // Handle errors
      xhr.addEventListener('error', () => {
        setUploadingFiles(prev => 
          prev.map(uf => 
            uf.file === file 
              ? { ...uf, error: 'Network error' }
              : uf
          )
        )
        onUploadEnd?.()
      })

      // Start upload
      xhr.open('POST', `/api/v1/chat/conversations/${conversationId}/upload`)
      xhr.setRequestHeader('Authorization', `Bearer ${token}`)
      xhr.send(formData)

    } catch (error) {
      console.error('Upload error:', error)
      setUploadingFiles(prev => 
        prev.map(uf => 
          uf.file === file 
            ? { ...uf, error: 'Upload failed' }
            : uf
        )
      )
      onUploadEnd?.()
      
      toast({
        title: "Upload Error",
        description: "Failed to upload file",
        variant: "destructive"
      })
    }
  }, [conversationId, validateFile, createPreview, getValidToken, onFileUploaded, onUploadStart, onUploadEnd, toast])

  // Handle file selection
  const handleFileSelect = useCallback((files: FileList | null) => {
    if (!files || disabled) return

    Array.from(files).forEach(file => {
      uploadFile(file)
    })
  }, [uploadFile, disabled])

  // Handle drag and drop
  const handleDragOver = useCallback((e: React.DragEvent) => {
    e.preventDefault()
    if (!disabled) {
      setIsDragOver(true)
    }
  }, [disabled])

  const handleDragLeave = useCallback((e: React.DragEvent) => {
    e.preventDefault()
    setIsDragOver(false)
  }, [])

  const handleDrop = useCallback((e: React.DragEvent) => {
    e.preventDefault()
    setIsDragOver(false)
    
    if (!disabled) {
      handleFileSelect(e.dataTransfer.files)
    }
  }, [handleFileSelect, disabled])

  // Remove uploading file
  const removeUploadingFile = useCallback((file: File) => {
    setUploadingFiles(prev => prev.filter(uf => uf.file !== file))
  }, [])

  // Format file size
  const formatFileSize = useCallback((bytes: number): string => {
    const sizes = ['B', 'KB', 'MB', 'GB']
    if (bytes === 0) return '0 B'
    
    const i = Math.floor(Math.log(bytes) / Math.log(1024))
    return `${Math.round(bytes / Math.pow(1024, i) * 100) / 100} ${sizes[i]}`
  }, [])

  return (
    <div className={cn("space-y-2", className)}>
      {/* Upload Button */}
      <div className="relative">
        <input
          ref={fileInputRef}
          type="file"
          multiple
          accept={ALLOWED_TYPES.join(',')}
          onChange={(e) => handleFileSelect(e.target.files)}
          className="hidden"
          disabled={disabled}
        />
        
        <Button
          type="button"
          variant="ghost"
          size="sm"
          onClick={() => fileInputRef.current?.click()}
          disabled={disabled}
          className="relative"
        >
          <Upload className="h-4 w-4" />
        </Button>

        {/* Drag and Drop Overlay */}
        {isDragOver && (
          <div
            className="fixed inset-0 bg-blue-500 bg-opacity-20 flex items-center justify-center z-50"
            onDragOver={handleDragOver}
            onDragLeave={handleDragLeave}
            onDrop={handleDrop}
          >
            <div className="bg-white rounded-lg p-8 shadow-lg border-2 border-dashed border-blue-500">
              <Upload className="h-12 w-12 text-blue-500 mx-auto mb-4" />
              <p className="text-lg font-semibold text-gray-900 text-center">
                Drop files here to upload
              </p>
              <p className="text-sm text-gray-600 text-center mt-2">
                Max {MAX_FILE_SIZE / 1024 / 1024}MB per file
              </p>
            </div>
          </div>
        )}
      </div>

      {/* Uploading Files */}
      {uploadingFiles.length > 0 && (
        <div className="space-y-2 max-h-32 overflow-y-auto">
          {uploadingFiles.map((uploadingFile, index) => (
            <UploadingFileItem
              key={index}
              uploadingFile={uploadingFile}
              onRemove={() => removeUploadingFile(uploadingFile.file)}
              formatFileSize={formatFileSize}
            />
          ))}
        </div>
      )}

      {/* Drop Zone (when dragging) */}
      <div
        onDragOver={handleDragOver}
        onDragLeave={handleDragLeave}
        onDrop={handleDrop}
        className="absolute inset-0 pointer-events-none"
      />
    </div>
  )
}

interface UploadingFileItemProps {
  uploadingFile: UploadingFile
  onRemove: () => void
  formatFileSize: (bytes: number) => string
}

function UploadingFileItem({ uploadingFile, onRemove, formatFileSize }: UploadingFileItemProps) {
  const { file, progress, error, preview } = uploadingFile
  const isImage = file.type.startsWith('image/')

  return (
    <div className="flex items-center space-x-3 p-2 bg-gray-50 rounded-lg">
      {/* File Icon/Preview */}
      <div className="flex-shrink-0">
        {preview ? (
          <img
            src={preview}
            alt={file.name}
            className="w-10 h-10 object-cover rounded"
          />
        ) : (
          <div className="w-10 h-10 bg-gray-200 rounded flex items-center justify-center">
            {isImage ? (
              <Image className="h-5 w-5 text-gray-500" />
            ) : (
              <File className="h-5 w-5 text-gray-500" />
            )}
          </div>
        )}
      </div>

      {/* File Info */}
      <div className="flex-1 min-w-0">
        <p className="text-sm font-medium text-gray-900 truncate">
          {file.name}
        </p>
        <p className="text-xs text-gray-500">
          {formatFileSize(file.size)}
        </p>
        
        {/* Progress Bar */}
        {!error && progress < 100 && (
          <Progress value={progress} className="mt-1 h-1" />
        )}
        
        {/* Error Message */}
        {error && (
          <div className="flex items-center mt-1">
            <AlertCircle className="h-3 w-3 text-red-500 mr-1" />
            <p className="text-xs text-red-600">{error}</p>
          </div>
        )}
      </div>

      {/* Remove Button */}
      <Button
        variant="ghost"
        size="sm"
        onClick={onRemove}
        className="flex-shrink-0 h-6 w-6 p-0"
      >
        <X className="h-3 w-3" />
      </Button>
    </div>
  )
}
