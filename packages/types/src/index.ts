import { z } from 'zod'

// ============================================================================
// Enums and Constants
// ============================================================================

export enum TransactionType {
  SALE = 'sale',
  RENT = 'rent',
  BOTH = 'both',
}

export enum PropertyType {
  HOUSE = 'casa',
  APARTMENT = 'apartamento',
  COMMERCIAL = 'local_comercial',
  LAND = 'terreno',
  CONDO = 'condominio',
}

export enum PropertyStatus {
  ACTIVE = 'active',
  INACTIVE = 'inactive',
  SOLD = 'sold',
  RENTED = 'rented',
  PENDING = 'pending',
}

export enum UserRole {
  USER = 'user',
  AGENT = 'agent',
  ADMIN = 'admin',
  MODERATOR = 'moderator',
}

export enum VerificationStatus {
  PENDING = 'pending',
  VERIFIED = 'verified',
  REJECTED = 'rejected',
}

// ============================================================================
// Zod Schemas
// ============================================================================

// User Schemas
export const UserSchema = z.object({
  id: z.string(),
  cognitoId: z.string(),
  email: z.string().email(),
  phone: z.string().optional(),
  role: z.nativeEnum(UserRole).default(UserRole.USER),
  verifiedAt: z.date().optional(),
  createdAt: z.date(),
  updatedAt: z.date(),
})

export const UserProfileSchema = z.object({
  userId: z.string(),
  firstName: z.string().min(2).max(50),
  lastName: z.string().min(2).max(50),
  cedula: z.string().regex(/^\d{3}-?\d{7}-?\d{1}$/),
  verifiedIdentity: z.boolean().default(false),
  profilePictureUrl: z.string().url().optional(),
  bio: z.string().max(500).optional(),
})

// Property Location Schema
export const PropertyLocationSchema = z.object({
  address: z.string().min(10).max(255),
  coordinates: z.object({
    latitude: z.number().min(-90).max(90),
    longitude: z.number().min(-180).max(180),
  }),
  municipality: z.string().min(2).max(100),
  sector: z.string().min(2).max(100).optional(),
  postalCode: z.string().max(10).optional(),
})

// Property Details Schema
export const PropertyDetailsSchema = z.object({
  bedrooms: z.number().int().min(0).max(20).optional(),
  bathrooms: z.number().min(0).max(10).optional(),
  areaM2: z.number().positive().optional(),
  lotAreaM2: z.number().positive().optional(),
  parkingSpots: z.number().int().min(0).default(0),
  floorNumber: z.number().int().optional(),
  totalFloors: z.number().int().optional(),
  yearBuilt: z.number().int().min(1900).max(2030).optional(),
})

// Property Schema
export const PropertySchema = z.object({
  id: z.string(),
  ownerId: z.string(),
  title: z.string().min(10).max(255),
  description: z.string().max(2000).optional(),
  priceUsd: z.number().positive(),
  priceDop: z.number().positive().optional(),
  transactionType: z.nativeEnum(TransactionType),
  propertyType: z.nativeEnum(PropertyType),
  status: z.nativeEnum(PropertyStatus).default(PropertyStatus.ACTIVE),
  featured: z.boolean().default(false),
  location: PropertyLocationSchema,
  details: PropertyDetailsSchema,
  amenities: z.array(z.string()).default([]),
  mediaUrls: z.array(z.string().url()).default([]),
  createdAt: z.date(),
  updatedAt: z.date(),
})

// Search Filters Schema
export const PropertySearchFiltersSchema = z.object({
  transactionType: z.nativeEnum(TransactionType).optional(),
  propertyType: z.nativeEnum(PropertyType).optional(),
  minPrice: z.number().positive().optional(),
  maxPrice: z.number().positive().optional(),
  bedrooms: z.number().int().min(0).optional(),
  bathrooms: z.number().min(0).optional(),
  municipality: z.string().optional(),
  sector: z.string().optional(),
  coordinates: z.object({
    latitude: z.number().min(-90).max(90),
    longitude: z.number().min(-180).max(180),
    radiusKm: z.number().positive().max(50).default(5),
  }).optional(),
  minAreaM2: z.number().positive().optional(),
  maxAreaM2: z.number().positive().optional(),
  parkingSpots: z.number().int().min(0).optional(),
  amenities: z.array(z.string()).optional(),
})

// Inquiry Schema
export const InquirySchema = z.object({
  id: z.string(),
  propertyId: z.string(),
  userId: z.string(),
  message: z.string().min(10).max(1000),
  contactPhone: z.string().regex(/^(\+1)?(809|829|849)\d{7}$/).optional(),
  status: z.enum(['pending', 'responded', 'closed']).default('pending'),
  createdAt: z.date(),
})

// Tour Schema
export const TourSchema = z.object({
  id: z.string(),
  propertyId: z.string(),
  userId: z.string(),
  scheduledAt: z.date(),
  tourType: z.enum(['presencial', 'virtual']).default('presencial'),
  status: z.enum(['scheduled', 'completed', 'cancelled']).default('scheduled'),
  notes: z.string().max(500).optional(),
  createdAt: z.date(),
})

// Media Schema
export const PropertyMediaSchema = z.object({
  id: z.string(),
  propertyId: z.string(),
  url: z.string().url(),
  mediaType: z.enum(['image', 'video', 'virtual_tour']).default('image'),
  orderIndex: z.number().int().min(0).default(0),
  isCover: z.boolean().default(false),
  uploadedAt: z.date(),
})

// Verification Schemas
export const IdentityVerificationSchema = z.object({
  id: z.string(),
  userId: z.string(),
  cedula: z.string().regex(/^\d{3}-?\d{7}-?\d{1}$/),
  documentFrontUrl: z.string().url(),
  documentBackUrl: z.string().url(),
  selfieUrl: z.string().url(),
  status: z.nativeEnum(VerificationStatus).default(VerificationStatus.PENDING),
  verifiedBy: z.string().optional(),
  verifiedAt: z.date().optional(),
  notes: z.string().max(1000).optional(),
  createdAt: z.date(),
})

export const PropertyVerificationSchema = z.object({
  id: z.string(),
  propertyId: z.string(),
  titleDocumentUrl: z.string().url(),
  matriculaNumber: z.string().max(50),
  status: z.nativeEnum(VerificationStatus).default(VerificationStatus.PENDING),
  verifiedBy: z.string().optional(),
  verifiedAt: z.date().optional(),
  notes: z.string().max(1000).optional(),
  createdAt: z.date(),
})

// ============================================================================
// TypeScript Types (inferred from schemas)
// ============================================================================

export type User = z.infer<typeof UserSchema>
export type UserProfile = z.infer<typeof UserProfileSchema>
export type Property = z.infer<typeof PropertySchema>
export type PropertyLocation = z.infer<typeof PropertyLocationSchema>
export type PropertyDetails = z.infer<typeof PropertyDetailsSchema>
export type PropertySearchFilters = z.infer<typeof PropertySearchFiltersSchema>
export type Inquiry = z.infer<typeof InquirySchema>
export type Tour = z.infer<typeof TourSchema>
export type PropertyMedia = z.infer<typeof PropertyMediaSchema>
export type IdentityVerification = z.infer<typeof IdentityVerificationSchema>
export type PropertyVerification = z.infer<typeof PropertyVerificationSchema>

// ============================================================================
// API Request/Response Types
// ============================================================================

// Property API Types
export interface PropertyCreateRequest {
  title: string
  description?: string
  priceUsd: number
  transactionType: TransactionType
  propertyType: PropertyType
  location: Omit<PropertyLocation, 'id'>
  details: PropertyDetails
  amenities?: string[]
}

export interface PropertyUpdateRequest extends Partial<PropertyCreateRequest> {
  status?: PropertyStatus
  featured?: boolean
}

export interface PropertySearchRequest {
  filters?: PropertySearchFilters
  page?: number
  limit?: number
  sortBy?: 'created_at' | 'price_usd' | 'area_m2'
  sortOrder?: 'asc' | 'desc'
}

export interface PropertySearchResponse {
  properties: Property[]
  total: number
  page: number
  limit: number
  totalPages: number
}

// Auth Types
export interface LoginRequest {
  email: string
  password: string
}

export interface RegisterRequest {
  email: string
  password: string
  firstName: string
  lastName: string
  phone?: string
}

export interface AuthResponse {
  accessToken: string
  refreshToken: string
  user: User
  profile?: UserProfile
}

// Generic API Response
export interface ApiResponse<T = any> {
  success: boolean
  data?: T
  error?: string
  message?: string
}

export interface ApiError {
  message: string
  code: string
  details?: Record<string, any>
}

// Pagination
export interface PaginationParams {
  page?: number
  limit?: number
}

export interface PaginationResponse {
  page: number
  limit: number
  total: number
  totalPages: number
}

// File Upload
export interface FileUploadResponse {
  url: string
  key: string
  bucket: string
  size: number
  contentType: string
}

// Dominican Republic Specific Types
export interface DominicanMunicipality {
  name: string
  code: string
  province: string
  popularSectors: string[]
}

export interface CedulaValidation {
  isValid: boolean
  formatted: string
  checkDigit: number
}

export interface ExchangeRate {
  usdToDop: number
  lastUpdated: Date
}

// Map and Location Types
export interface Coordinates {
  latitude: number
  longitude: number
}

export interface MapBounds {
  north: number
  south: number
  east: number
  west: number
}

export interface GeocodeResult {
  address: string
  coordinates: Coordinates
  municipality: string
  sector?: string
  confidence: number
}