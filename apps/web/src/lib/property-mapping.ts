/**
 * Property field mapping utilities for converting between frontend and backend schemas
 */

// Frontend property types (Spanish labels for UI)
export const FRONTEND_PROPERTY_TYPES = [
  { value: 'house', label: 'Casa' },
  { value: 'apartment', label: 'Apartamento' },
  { value: 'condo', label: 'Condominio' },
  { value: 'townhouse', label: 'Casa Adosada' },
  { value: 'villa', label: 'Villa' },
  { value: 'penthouse', label: 'Penthouse' },
  { value: 'studio', label: 'Estudio' },
  { value: 'land', label: 'Terreno' },
  { value: 'commercial', label: 'Comercial' },
  { value: 'office', label: 'Oficina' },
  { value: 'warehouse', label: 'Almacén' },
] as const

// Backend property types (exact enum values expected by API)
export const BACKEND_PROPERTY_TYPES = [
  'house',
  'apartment', 
  'condo',
  'townhouse',
  'villa',
  'penthouse',
  'studio',
  'land',
  'commercial',
  'office',
  'warehouse'
] as const

export const FRONTEND_LISTING_TYPES = [
  { value: 'sale', label: 'Solo Venta' },
  { value: 'rent', label: 'Solo Alquiler' },
  { value: 'both', label: 'Venta y Alquiler' },
] as const

export const BACKEND_LISTING_TYPES = [
  'sale',
  'rent', 
  'both'
] as const

export const FRONTEND_PROPERTY_STATUS = [
  { value: 'draft', label: 'Borrador' },
  { value: 'active', label: 'Activo' },
  { value: 'pending', label: 'Pendiente' },
  { value: 'sold', label: 'Vendido' },
  { value: 'rented', label: 'Alquilado' },
  { value: 'inactive', label: 'Inactivo' },
  { value: 'expired', label: 'Expirado' },
] as const

export const BACKEND_PROPERTY_STATUS = [
  'draft',
  'active',
  'pending', 
  'sold',
  'rented',
  'inactive',
  'expired'
] as const

export const FRONTEND_PROPERTY_CONDITIONS = [
  { value: 'excellent', label: 'Excelente' },
  { value: 'very_good', label: 'Muy Buena' },
  { value: 'good', label: 'Buena' },
  { value: 'fair', label: 'Regular' },
  { value: 'needs_renovation', label: 'Necesita Renovación' },
  { value: 'new_construction', label: 'Nueva Construcción' },
] as const

export const BACKEND_PROPERTY_CONDITIONS = [
  'excellent',
  'very_good',
  'good',
  'fair', 
  'needs_renovation',
  'new_construction'
] as const

// Type definitions
export type FrontendPropertyType = typeof FRONTEND_PROPERTY_TYPES[number]['value']
export type BackendPropertyType = typeof BACKEND_PROPERTY_TYPES[number]
export type FrontendListingType = typeof FRONTEND_LISTING_TYPES[number]['value']
export type BackendListingType = typeof BACKEND_LISTING_TYPES[number]
export type FrontendPropertyStatus = typeof FRONTEND_PROPERTY_STATUS[number]['value']
export type BackendPropertyStatus = typeof BACKEND_PROPERTY_STATUS[number]
export type FrontendPropertyCondition = typeof FRONTEND_PROPERTY_CONDITIONS[number]['value']
export type BackendPropertyCondition = typeof BACKEND_PROPERTY_CONDITIONS[number]

// Frontend form data interface
export interface PropertyFormData {
  // Basic information
  title: string
  description?: string
  property_type: FrontendPropertyType
  listing_type: FrontendListingType
  status?: FrontendPropertyStatus
  
  // Pricing
  price_sale?: number
  price_rent_monthly?: number
  price_usd_sale?: number
  price_usd_rent_monthly?: number
  
  // Property details
  bedrooms?: number
  bathrooms?: number
  parking_spots?: number
  area_total?: number
  area_built?: number
  area_land?: number
  
  // Location
  address_street: string
  address_sector?: string
  address_city: string
  address_province: string
  address_postal_code?: string
  latitude?: number
  longitude?: number
  
  // Additional details
  year_built?: number
  condition?: FrontendPropertyCondition
  furnished?: boolean
  pets_allowed?: boolean
  hoa_fee?: number
  maintenance_fee?: number
  featured?: boolean
}

// Backend API payload interface
export interface PropertyAPIPayload {
  // Basic information
  title: string
  description?: string | null
  property_type: BackendPropertyType
  listing_type: BackendListingType
  status?: BackendPropertyStatus
  
  // Pricing
  price_sale?: number | null
  price_rent_monthly?: number | null
  price_usd_sale?: number | null
  price_usd_rent_monthly?: number | null
  
  // Property details
  bedrooms?: number | null
  bathrooms?: number | null
  parking_spots?: number | null
  area_total?: number | null
  area_built?: number | null
  area_land?: number | null
  
  // Location
  address_street: string
  address_sector?: string | null
  address_city: string
  address_province: string
  address_postal_code?: string | null
  latitude?: number | null
  longitude?: number | null
  
  // Additional details
  year_built?: number | null
  condition?: BackendPropertyCondition | null
  furnished?: boolean | null
  pets_allowed?: boolean | null
  hoa_fee?: number | null
  maintenance_fee?: number | null
  featured?: boolean | null
}

// Backend response interface (with computed fields)
export interface PropertyAPIResponse extends PropertyAPIPayload {
  id: string
  owner_id: string
  slug?: string
  
  // Computed fields
  price_per_sqm_sale?: number
  price_per_sqm_rent?: number
  full_address: string
  
  // Engagement metrics
  views_count: number
  favorites_count: number
  
  // Images
  images: PropertyImage[]
  primary_image_url?: string
  
  // Timestamps
  created_at: string
  updated_at: string
}

export interface PropertyImage {
  id: string
  property_id: string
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
  created_at: string
  updated_at: string
}

/**
 * Convert frontend form data to backend API payload
 */
export function mapFormDataToAPI(formData: PropertyFormData): PropertyAPIPayload {
  return {
    title: formData.title,
    description: formData.description || null,
    property_type: formData.property_type as BackendPropertyType,
    listing_type: formData.listing_type as BackendListingType,
    status: formData.status as BackendPropertyStatus | undefined,
    
    // Pricing - convert empty values to null
    price_sale: formData.price_sale || null,
    price_rent_monthly: formData.price_rent_monthly || null,
    price_usd_sale: formData.price_usd_sale || null,
    price_usd_rent_monthly: formData.price_usd_rent_monthly || null,
    
    // Property details
    bedrooms: formData.bedrooms || null,
    bathrooms: formData.bathrooms || null,
    parking_spots: formData.parking_spots || null,
    area_total: formData.area_total || null,
    area_built: formData.area_built || null,
    area_land: formData.area_land || null,
    
    // Location
    address_street: formData.address_street,
    address_sector: formData.address_sector || null,
    address_city: formData.address_city,
    address_province: formData.address_province,
    address_postal_code: formData.address_postal_code || null,
    latitude: formData.latitude || null,
    longitude: formData.longitude || null,
    
    // Additional details
    year_built: formData.year_built || null,
    condition: formData.condition as BackendPropertyCondition | null | undefined,
    furnished: formData.furnished || null,
    pets_allowed: formData.pets_allowed || null,
    hoa_fee: formData.hoa_fee || null,
    maintenance_fee: formData.maintenance_fee || null,
    featured: formData.featured || null,
  }
}

/**
 * Convert backend API response to frontend form data
 */
export function mapAPIToFormData(apiData: PropertyAPIResponse): PropertyFormData {
  return {
    title: apiData.title,
    description: apiData.description || undefined,
    property_type: apiData.property_type as FrontendPropertyType,
    listing_type: apiData.listing_type as FrontendListingType,
    status: apiData.status as FrontendPropertyStatus | undefined,
    
    // Pricing - convert null to undefined
    price_sale: apiData.price_sale || undefined,
    price_rent_monthly: apiData.price_rent_monthly || undefined,
    price_usd_sale: apiData.price_usd_sale || undefined,
    price_usd_rent_monthly: apiData.price_usd_rent_monthly || undefined,
    
    // Property details
    bedrooms: apiData.bedrooms || undefined,
    bathrooms: apiData.bathrooms || undefined,
    parking_spots: apiData.parking_spots || undefined,
    area_total: apiData.area_total || undefined,
    area_built: apiData.area_built || undefined,
    area_land: apiData.area_land || undefined,
    
    // Location
    address_street: apiData.address_street,
    address_sector: apiData.address_sector || undefined,
    address_city: apiData.address_city,
    address_province: apiData.address_province,
    address_postal_code: apiData.address_postal_code || undefined,
    latitude: apiData.latitude || undefined,
    longitude: apiData.longitude || undefined,
    
    // Additional details
    year_built: apiData.year_built || undefined,
    condition: apiData.condition as FrontendPropertyCondition | undefined,
    furnished: apiData.furnished || undefined,
    pets_allowed: apiData.pets_allowed || undefined,
    hoa_fee: apiData.hoa_fee || undefined,
    maintenance_fee: apiData.maintenance_fee || undefined,
    featured: apiData.featured || undefined,
  }
}

/**
 * Get label for property type in Spanish
 */
export function getPropertyTypeLabel(type: BackendPropertyType): string {
  const found = FRONTEND_PROPERTY_TYPES.find(pt => pt.value === type)
  return found?.label || type
}

/**
 * Get label for listing type in Spanish
 */
export function getListingTypeLabel(type: BackendListingType): string {
  const found = FRONTEND_LISTING_TYPES.find(lt => lt.value === type)
  return found?.label || type
}

/**
 * Get label for property status in Spanish
 */
export function getPropertyStatusLabel(status: BackendPropertyStatus): string {
  const found = FRONTEND_PROPERTY_STATUS.find(ps => ps.value === status)
  return found?.label || status
}

/**
 * Get label for property condition in Spanish
 */
export function getPropertyConditionLabel(condition: BackendPropertyCondition): string {
  const found = FRONTEND_PROPERTY_CONDITIONS.find(pc => pc.value === condition)
  return found?.label || condition
}

/**
 * Validate property form data
 */
export interface ValidationError {
  field: keyof PropertyFormData
  message: string
}

export function validatePropertyForm(formData: PropertyFormData): ValidationError[] {
  const errors: ValidationError[] = []
  
  // Required fields
  if (!formData.title?.trim()) {
    errors.push({ field: 'title', message: 'El título es requerido' })
  }
  
  if (!formData.property_type) {
    errors.push({ field: 'property_type', message: 'El tipo de propiedad es requerido' })
  }
  
  if (!formData.listing_type) {
    errors.push({ field: 'listing_type', message: 'El tipo de listado es requerido' })
  }
  
  if (!formData.address_street?.trim()) {
    errors.push({ field: 'address_street', message: 'La dirección es requerida' })
  }
  
  if (!formData.address_city?.trim()) {
    errors.push({ field: 'address_city', message: 'La ciudad es requerida' })
  }
  
  if (!formData.address_province?.trim()) {
    errors.push({ field: 'address_province', message: 'La provincia es requerida' })
  }
  
  // Pricing validation based on listing type
  if (formData.listing_type === 'sale' || formData.listing_type === 'both') {
    if (!formData.price_sale && !formData.price_usd_sale) {
      errors.push({ field: 'price_sale', message: 'El precio de venta es requerido' })
    }
  }
  
  if (formData.listing_type === 'rent' || formData.listing_type === 'both') {
    if (!formData.price_rent_monthly && !formData.price_usd_rent_monthly) {
      errors.push({ field: 'price_rent_monthly', message: 'El precio de alquiler es requerido' })
    }
  }
  
  // Numeric field validation
  if (formData.bedrooms !== undefined && formData.bedrooms < 0) {
    errors.push({ field: 'bedrooms', message: 'El número de habitaciones no puede ser negativo' })
  }
  
  if (formData.bathrooms !== undefined && formData.bathrooms <= 0) {
    errors.push({ field: 'bathrooms', message: 'El número de baños debe ser mayor a 0' })
  }
  
  if (formData.parking_spots !== undefined && formData.parking_spots < 0) {
    errors.push({ field: 'parking_spots', message: 'El número de parqueos no puede ser negativo' })
  }
  
  if (formData.area_total !== undefined && formData.area_total <= 0) {
    errors.push({ field: 'area_total', message: 'El área total debe ser mayor a 0' })
  }
  
  if (formData.year_built !== undefined && (formData.year_built < 1900 || formData.year_built > 2030)) {
    errors.push({ field: 'year_built', message: 'El año de construcción debe estar entre 1900 y 2030' })
  }
  
  return errors
}

/**
 * Format price with currency symbol
 */
export function formatPrice(price?: number | null, currency: 'DOP' | 'USD' = 'DOP'): string {
  if (!price) return '-'
  const symbol = currency === 'USD' ? 'US$' : 'RD$'
  return `${symbol} ${price.toLocaleString('es-DO')}`
}

/**
 * Format area with unit
 */
export function formatArea(area?: number | null): string {
  if (!area) return '-'
  return `${area.toLocaleString('es-DO')} m²`
}

/**
 * Get currency symbol
 */
export function getCurrencySymbol(currency: 'DOP' | 'USD'): string {
  return currency === 'USD' ? 'US$' : 'RD$'
}