/**
 * Image upload utilities for NiceHouse RD frontend
 * Handles direct S3 uploads via presigned URLs and image optimization
 */

export interface ImageUploadOptions {
  category: ImageCategory;
  entityId?: string;
  maxFileSize?: number;
  allowedTypes?: string[];
  onProgress?: (progress: number) => void;
  onError?: (error: Error) => void;
}

export interface PresignedUploadResponse {
  upload_url: string;
  upload_fields: Record<string, string>;
  storage_key: string;
  expires_in: number;
}

export interface ImageResponse {
  id: string;
  filename: string;
  title?: string;
  alt_text?: string;
  description?: string;
  file_size: number;
  mime_type: string;
  width: number;
  height: number;
  storage_key: string;
  cdn_url?: string;
  status: ImageStatus;
  category: ImageCategory;
  variants?: ImageVariant[];
  created_at: string;
  updated_at: string;
  public_url: string;
  aspect_ratio: number;
  file_size_mb: number;
}

export interface ImageVariant {
  id: string;
  size: ImageSize;
  format: ImageFormat;
  width: number;
  height: number;
  file_size: number;
  mime_type: string;
  public_url: string;
  quality?: number;
}

export enum ImageCategory {
  PROPERTY_MAIN = "property_main",
  PROPERTY_INTERIOR = "property_interior",
  PROPERTY_EXTERIOR = "property_exterior",
  PROPERTY_AMENITY = "property_amenity",
  PROPERTY_NEIGHBORHOOD = "property_neighborhood",
  USER_PROFILE = "user_profile",
  USER_DOCUMENT = "user_document",
  SYSTEM = "system"
}

export enum ImageStatus {
  UPLOADING = "uploading",
  PROCESSING = "processing",
  READY = "ready",
  FAILED = "failed"
}

export enum ImageSize {
  ORIGINAL = "original",
  LARGE = "large",
  MEDIUM = "medium",
  SMALL = "small",
  THUMBNAIL = "thumbnail"
}

export enum ImageFormat {
  JPEG = "jpeg",
  PNG = "png",
  WEBP = "webp",
  AVIF = "avif"
}

// Configuration
const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1';
const DEFAULT_MAX_FILE_SIZE = 10 * 1024 * 1024; // 10MB
const DEFAULT_ALLOWED_TYPES = ['image/jpeg', 'image/png', 'image/webp', 'image/heic'];

/**
 * Validate image file before upload
 */
export function validateImageFile(
  file: File,
  maxSize: number = DEFAULT_MAX_FILE_SIZE,
  allowedTypes: string[] = DEFAULT_ALLOWED_TYPES
): { valid: boolean; error?: string } {
  // Check file size
  if (file.size > maxSize) {
    const maxMB = maxSize / (1024 * 1024);
    return {
      valid: false,
      error: `File size too large. Maximum size is ${maxMB}MB`
    };
  }

  // Check file type
  if (!allowedTypes.includes(file.type)) {
    return {
      valid: false,
      error: `File type not allowed. Allowed types: ${allowedTypes.join(', ')}`
    };
  }

  // Check if it's actually an image
  if (!file.type.startsWith('image/')) {
    return {
      valid: false,
      error: 'File must be an image'
    };
  }

  return { valid: true };
}

/**
 * Get presigned upload URL from API
 */
export async function getPresignedUploadUrl(
  filename: string,
  contentType: string,
  category: ImageCategory,
  entityId?: string
): Promise<PresignedUploadResponse> {
  const response = await fetch(`${API_BASE_URL}/images/presigned-upload`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      // Add authorization header if needed
      // 'Authorization': `Bearer ${token}`
    },
    body: JSON.stringify({
      filename,
      content_type: contentType,
      category,
      entity_id: entityId
    })
  });

  if (!response.ok) {
    const error = await response.json();
    throw new Error(error.detail || 'Failed to get presigned URL');
  }

  return response.json();
}

/**
 * Upload file directly to S3 using presigned URL
 */
export async function uploadToS3(
  file: File,
  presignedData: PresignedUploadResponse,
  onProgress?: (progress: number) => void
): Promise<string> {
  return new Promise((resolve, reject) => {
    const formData = new FormData();
    
    // Add all the fields from presigned response
    Object.entries(presignedData.upload_fields).forEach(([key, value]) => {
      formData.append(key, value);
    });
    
    // Add the file last
    formData.append('file', file);

    const xhr = new XMLHttpRequest();

    // Track upload progress
    if (onProgress) {
      xhr.upload.addEventListener('progress', (event) => {
        if (event.lengthComputable) {
          const progress = Math.round((event.loaded / event.total) * 100);
          onProgress(progress);
        }
      });
    }

    xhr.onload = () => {
      if (xhr.status >= 200 && xhr.status < 300) {
        resolve(presignedData.storage_key);
      } else {
        reject(new Error(`Upload failed with status ${xhr.status}`));
      }
    };

    xhr.onerror = () => {
      reject(new Error('Upload failed'));
    };

    xhr.open('POST', presignedData.upload_url);
    xhr.send(formData);
  });
}

/**
 * Process uploaded file (tell API to process the S3 file)
 */
export async function processUploadedFile(
  storageKey: string,
  category: ImageCategory,
  metadata?: {
    title?: string;
    alt_text?: string;
    description?: string;
  }
): Promise<ImageResponse> {
  const response = await fetch(`${API_BASE_URL}/images/process-uploaded`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      // Add authorization header if needed
    },
    body: JSON.stringify({
      storage_key: storageKey,
      category,
      ...metadata
    })
  });

  if (!response.ok) {
    const error = await response.json();
    throw new Error(error.detail || 'Failed to process uploaded file');
  }

  return response.json();
}

/**
 * Complete image upload workflow (validate -> presigned URL -> S3 upload -> process)
 */
export async function uploadImage(
  file: File,
  options: ImageUploadOptions
): Promise<ImageResponse> {
  const {
    category,
    entityId,
    maxFileSize = DEFAULT_MAX_FILE_SIZE,
    allowedTypes = DEFAULT_ALLOWED_TYPES,
    onProgress,
    onError
  } = options;

  try {
    // Validate file
    const validation = validateImageFile(file, maxFileSize, allowedTypes);
    if (!validation.valid) {
      throw new Error(validation.error);
    }

    // Get presigned URL
    const presignedData = await getPresignedUploadUrl(
      file.name,
      file.type,
      category,
      entityId
    );

    // Upload to S3
    const storageKey = await uploadToS3(file, presignedData, onProgress);

    // Process uploaded file
    const imageResponse = await processUploadedFile(storageKey, category);

    return imageResponse;

  } catch (error) {
    if (onError) {
      onError(error as Error);
    }
    throw error;
  }
}

/**
 * Upload multiple images
 */
export async function uploadMultipleImages(
  files: File[],
  options: ImageUploadOptions
): Promise<ImageResponse[]> {
  const results: ImageResponse[] = [];
  const errors: Error[] = [];

  // Upload files sequentially to avoid overwhelming the server
  for (let i = 0; i < files.length; i++) {
    try {
      const result = await uploadImage(files[i], {
        ...options,
        onProgress: (progress) => {
          // Report overall progress
          const overallProgress = ((i + progress / 100) / files.length) * 100;
          options.onProgress?.(overallProgress);
        }
      });
      results.push(result);
    } catch (error) {
      errors.push(error as Error);
      options.onError?.(error as Error);
    }
  }

  if (errors.length > 0 && results.length === 0) {
    throw new Error(`All uploads failed. First error: ${errors[0].message}`);
  }

  return results;
}

/**
 * Get optimized image URL based on size and format preferences
 */
export function getOptimizedImageUrl(
  image: ImageResponse,
  size: ImageSize = ImageSize.MEDIUM,
  format?: ImageFormat
): string {
  if (!image.variants || image.variants.length === 0) {
    return image.public_url;
  }

  // Find exact match
  const exactMatch = image.variants.find(
    variant => variant.size === size && (!format || variant.format === format)
  );
  if (exactMatch) {
    return exactMatch.public_url;
  }

  // Find size match with any format
  const sizeMatch = image.variants.find(variant => variant.size === size);
  if (sizeMatch) {
    return sizeMatch.public_url;
  }

  // Fallback to original
  return image.public_url;
}

/**
 * Generate responsive image srcSet
 */
export function generateSrcSet(image: ImageResponse): string {
  if (!image.variants || image.variants.length === 0) {
    return `${image.public_url} ${image.width}w`;
  }

  const srcSetEntries = image.variants
    .filter(variant => variant.format === ImageFormat.WEBP) // Prefer WebP
    .map(variant => `${variant.public_url} ${variant.width}w`)
    .sort((a, b) => {
      const widthA = parseInt(a.split(' ')[1]);
      const widthB = parseInt(b.split(' ')[1]);
      return widthA - widthB;
    });

  // Add original as fallback
  srcSetEntries.push(`${image.public_url} ${image.width}w`);

  return srcSetEntries.join(', ');
}

/**
 * Create image loading placeholder (base64 blur)
 */
export function createBlurPlaceholder(width: number, height: number): string {
  // Generate a simple gradient placeholder
  const canvas = document.createElement('canvas');
  canvas.width = width;
  canvas.height = height;
  
  const ctx = canvas.getContext('2d');
  if (!ctx) return '';
  
  const gradient = ctx.createLinearGradient(0, 0, width, height);
  gradient.addColorStop(0, '#f3f4f6');
  gradient.addColorStop(1, '#e5e7eb');
  
  ctx.fillStyle = gradient;
  ctx.fillRect(0, 0, width, height);
  
  return canvas.toDataURL('image/jpeg', 0.1);
}

/**
 * Format file size for display
 */
export function formatFileSize(bytes: number): string {
  if (bytes === 0) return '0 Bytes';
  
  const k = 1024;
  const sizes = ['Bytes', 'KB', 'MB', 'GB'];
  const i = Math.floor(Math.log(bytes) / Math.log(k));
  
  return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
}

/**
 * Check if browser supports WebP format
 */
export function supportsWebP(): Promise<boolean> {
  return new Promise((resolve) => {
    const webP = new Image();
    webP.onload = webP.onerror = () => {
      resolve(webP.height === 2);
    };
    webP.src = 'data:image/webp;base64,UklGRjoAAABXRUJQVlA4IC4AAACyAgCdASoCAAIALmk0mk0iIiIiIgBoSygABc6WWgAA/veff/0PP8bA//LwYAAA';
  });
}

/**
 * Preload image for better UX
 */
export function preloadImage(url: string): Promise<void> {
  return new Promise((resolve, reject) => {
    const img = new Image();
    img.onload = () => resolve();
    img.onerror = reject;
    img.src = url;
  });
}

// React hook for image upload (if using React)
import { useState, useCallback } from 'react';

export function useImageUpload(options: Partial<ImageUploadOptions> = {}) {
  const [uploading, setUploading] = useState(false);
  const [progress, setProgress] = useState(0);
  const [error, setError] = useState<Error | null>(null);

  const upload = useCallback(async (file: File, uploadOptions: ImageUploadOptions) => {
    setUploading(true);
    setProgress(0);
    setError(null);

    try {
      const result = await uploadImage(file, {
        ...options,
        ...uploadOptions,
        onProgress: (prog) => {
          setProgress(prog);
          uploadOptions.onProgress?.(prog);
        },
        onError: (err) => {
          setError(err);
          uploadOptions.onError?.(err);
        }
      });

      setProgress(100);
      return result;
    } catch (err) {
      setError(err as Error);
      throw err;
    } finally {
      setUploading(false);
    }
  }, [options]);

  return {
    upload,
    uploading,
    progress,
    error,
    reset: () => {
      setUploading(false);
      setProgress(0);
      setError(null);
    }
  };
}