import { API_ENDPOINTS } from '@/lib/constants'
import { authFetch, buildQuery } from '@/lib/api/client'

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1'
const DEMO_MODE = process.env.NEXT_PUBLIC_DEMO_MODE === '1'

export interface Property {
  id: string
  title: string
  description?: string
  price: number
  currency: 'DOP' | 'USD'
  transaction_type: 'venta' | 'alquiler'
  property_type: string
  bedrooms?: number
  bathrooms?: number
  area_m2?: number
  location: {
    province: string
    city?: string
    neighborhood?: string
    full_address?: string
    coordinates?: {
      lat: number
      lng: number
    }
  }
  images?: Array<{
    id: string
    public_url: string
    alt_text?: string
    is_main: boolean
  }>
  features?: string[]
  amenities?: string[]
  condition?: string
  year_built?: number
  created_at: string
  updated_at: string
  views_count?: number
  is_featured?: boolean
  status: 'disponible' | 'reservado' | 'vendido' | 'alquilado'
  agent?: {
    id: string
    name: string
    email?: string
    phone?: string
    photo_url?: string
    company?: string
  }
}

export interface PropertySearchParams {
  q?: string
  location?: string
  type?: string
  transaction?: 'venta' | 'alquiler'
  min_price?: number
  max_price?: number
  bedrooms?: number
  bathrooms?: number
  min_area?: number
  max_area?: number
  amenities?: string[]
  page?: number
  limit?: number
  sort?: 'price_asc' | 'price_desc' | 'date_desc' | 'date_asc' | 'area_desc' | 'area_asc'
}

export interface PropertySearchResponse {
  properties: Property[]
  total: number
  page: number
  limit: number
  total_pages: number
  has_next: boolean
  has_prev: boolean
}

// Sort mapping helper
function mapSort(sort?: PropertySearchParams['sort']): { sort_by?: string; sort_order?: 'asc' | 'desc' } {
  if (!sort) return {}
  const [field, order] = sort.split('_') as [string, 'asc' | 'desc']
  const sort_by = field === 'date' ? 'created_at' : field === 'area' ? 'area_m2' : field
  return { sort_by, sort_order: order }
}

/**
 * Fetch featured properties for homepage
 */
export async function fetchFeaturedProperties(): Promise<Property[]> {
  try {
    // Use the main properties endpoint with featured_only filter
    // If no featured properties, fall back to latest properties
    const qs = buildQuery({ featured_only: true, size: 8 })
    const response = await authFetch(`${API_BASE_URL}${API_ENDPOINTS.properties}/?${qs}`, {
      next: { revalidate: 300 },
    })

    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`)
    }

    const data: any = await response.json()
    const items = data?.data || []

    // If no featured properties, fetch latest properties instead
    if (items.length === 0) {
      const latestQs = buildQuery({ size: 8, sort_by: 'created_at', sort_order: 'desc' })
      const latestResponse = await authFetch(`${API_BASE_URL}${API_ENDPOINTS.properties}/?${latestQs}`, {
        next: { revalidate: 300 },
      })
      if (latestResponse.ok) {
        const latestData = await latestResponse.json()
        const latestItems = latestData?.data || []
        return latestItems.map(transformPropertyListItem)
      }
    }

    return items.map(transformPropertyListItem)
  } catch (error) {
    console.error('Error fetching featured properties:', error)
    // Return mock data for development
    return getMockFeaturedProperties()
  }
}

// Helper to transform property list item from backend to frontend format
function transformPropertyListItem(p: any): Property {
  return {
    id: p.id,
    title: p.title,
    description: p.description,
    price: p.listing_type === 'alquiler'
      ? parseFloat(p.price_rent_monthly || '0')
      : parseFloat(p.price_sale || '0'),
    currency: p.currency === 'USD' ? 'USD' : 'DOP',
    transaction_type: p.listing_type as 'venta' | 'alquiler',
    property_type: p.property_type,
    bedrooms: p.bedrooms,
    bathrooms: p.bathrooms,
    // Use area_total, fallback to area_built if null
      area_m2: p.area_total || (p.area_built ? parseFloat(p.area_built) : null),
    location: {
      province: p.address_province || '',
      city: p.address_city || '',
      neighborhood: p.address_sector || '',
      full_address: p.full_address,
    },
    images: p.primary_image_url
      ? [{ id: '1', public_url: p.primary_image_url, is_main: true }]
      : [],
    features: [],
    amenities: [],
    created_at: p.created_at,
    updated_at: p.updated_at,
    views_count: p.views_count,
    is_featured: p.featured,
    status: p.status as Property['status'],
  }
}

/**
 * Search properties with filters
 */
export async function searchProperties(params: PropertySearchParams): Promise<PropertySearchResponse> {
  try {
    if (DEMO_MODE) {
      return getMockSearchResponse(params)
    }
    const isRent = params.transaction === 'alquiler'
    const mapped = {
      page: params.page ?? 1,
      size: params.limit ?? 12,
      property_type: params.type,
      listing_type: params.transaction, // backend accepts string
      province: params.location, // using province slug if provided
      min_price_sale: !isRent ? params.min_price : undefined,
      max_price_sale: !isRent ? params.max_price : undefined,
      min_price_rent: isRent ? params.min_price : undefined,
      max_price_rent: isRent ? params.max_price : undefined,
      min_bedrooms: params.bedrooms,
      min_bathrooms: params.bathrooms,
      min_area: params.min_area,
      max_area: params.max_area,
      ...mapSort(params.sort),
      search: params.q,
    }

    const qs = buildQuery(mapped)
    const response = await authFetch(`${API_BASE_URL}${API_ENDPOINTS.properties}/?${qs}`)
    
    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`)
    }
    
    const backend = await response.json()
    // Transform backend pagination to frontend shape
    // backend: { data: Property[], meta: { page, size, total, pages, has_next, has_prev } }
    const meta = backend?.meta || {}
    const list = backend?.data || []

    // Transform backend property shape to frontend Property interface
    const properties: Property[] = list.map((p: any) => ({
      id: p.id,
      title: p.title,
      description: p.description,
      price: p.listing_type === 'alquiler'
        ? parseFloat(p.price_rent_monthly || '0')
        : parseFloat(p.price_sale || '0'),
      currency: p.currency === 'USD' ? 'USD' : 'DOP',
      transaction_type: p.listing_type as 'venta' | 'alquiler',
      property_type: p.property_type,
      bedrooms: p.bedrooms,
      bathrooms: p.bathrooms,
      // Use area_total, fallback to area_built if null
      area_m2: p.area_total || (p.area_built ? parseFloat(p.area_built) : null),
      location: {
        province: p.address_province || '',
        city: p.address_city || '',
        neighborhood: '', // Not provided in list response
        full_address: p.full_address,
      },
      images: p.primary_image_url
        ? [{ id: '1', public_url: p.primary_image_url, is_main: true }]
        : [],
      created_at: p.created_at,
      updated_at: p.updated_at,
      views_count: p.views_count,
      is_featured: p.featured,
      status: p.status as Property['status'],
    }))

    return {
      properties,
      total: meta.total ?? 0,
      page: meta.page ?? 1,
      limit: meta.size ?? (params.limit ?? 12),
      total_pages: meta.pages ?? 1,
      has_next: !!meta.has_next,
      has_prev: !!meta.has_prev,
    }
  } catch (error) {
    console.error('Error searching properties:', error)
    if (DEMO_MODE) {
      return getMockSearchResponse(params)
    }
    throw error
  }
}

/**
 * Get a single property by ID
 */
export async function fetchProperty(id: string): Promise<Property> {
  try {
    const response = await authFetch(`${API_BASE_URL}${API_ENDPOINTS.properties}/${id}`)

    if (!response.ok) {
      if (response.status === 404) {
        throw new Error('Property not found')
      }
      throw new Error(`HTTP error! status: ${response.status}`)
    }

    const p = await response.json()

    // Transform backend property shape to frontend Property interface
    const transformed: Property = {
      id: p.id,
      title: p.title,
      description: p.description,
      // Use price_sale for sale listings, price_rent_monthly for rentals
      price: p.listing_type === 'alquiler'
        ? parseFloat(p.price_rent_monthly || '0')
        : parseFloat(p.price_sale || '0'),
      currency: p.currency === 'USD' ? 'USD' : 'DOP',
      transaction_type: p.listing_type as 'venta' | 'alquiler',
      property_type: p.property_type,
      bedrooms: p.bedrooms,
      bathrooms: p.bathrooms,
      // Use area_total, fallback to area_built if null
      area_m2: p.area_total || (p.area_built ? parseFloat(p.area_built) : null),
      location: {
        province: p.address_province || '',
        city: p.address_city || '',
        neighborhood: p.address_sector || '',
        full_address: p.full_address,
        coordinates: p.latitude && p.longitude
          ? { lat: p.latitude, lng: p.longitude }
          : undefined,
      },
      // Transform images array from backend format
      images: Array.isArray(p.images)
        ? p.images.map((img: any) => ({
            id: img.id,
            public_url: img.image_url || '',
            alt_text: img.alt_text,
            is_main: img.is_primary,
          }))
        : p.primary_image_url
          ? [{ id: '1', public_url: p.primary_image_url, is_main: true }]
          : [],
      features: p.features || [],
      amenities: p.amenities || [],
      condition: p.condition,
      year_built: p.year_built,
      created_at: p.created_at,
      updated_at: p.updated_at,
      views_count: p.views_count,
      is_featured: p.featured,
      status: p.status as Property['status'],
    }

    return transformed
  } catch (error) {
    console.error('Error fetching property:', error)
    if (DEMO_MODE) {
      const mock = getMockFeaturedProperties().find((p) => p.id === id)
      if (mock) return mock as Property
    }
    throw error
  }
}

/**
 * Create a new property
 */
export async function createProperty(propertyData: Partial<Property>): Promise<Property> {
  try {
    const response = await authFetch(`${API_BASE_URL}${API_ENDPOINTS.properties}`, {
      method: 'POST',
      body: JSON.stringify(propertyData)
    })
    
    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`)
    }
    
    return await response.json()
  } catch (error) {
    console.error('Error creating property:', error)
    throw error
  }
}

/**
 * Update an existing property
 */
export async function updateProperty(id: string, propertyData: Partial<Property>): Promise<Property> {
  try {
    const response = await authFetch(`${API_BASE_URL}${API_ENDPOINTS.properties}/${id}`, {
      method: 'PUT',
      body: JSON.stringify(propertyData)
    })
    
    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`)
    }
    
    return await response.json()
  } catch (error) {
    console.error('Error updating property:', error)
    throw error
  }
}

/**
 * Delete a property
 */
export async function deleteProperty(id: string): Promise<void> {
  try {
    const response = await authFetch(`${API_BASE_URL}${API_ENDPOINTS.properties}/${id}`, {
      method: 'DELETE',
    })
    
    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`)
    }
  } catch (error) {
    console.error('Error deleting property:', error)
    throw error
  }
}

/**
 * Mock data for development (remove in production)
 */
function getMockFeaturedProperties(): Property[] {
  return [
    {
      id: '1',
      title: 'Hermosa Casa en Piantini',
      description: 'Espaciosa casa familiar con jardín y piscina',
      price: 8500000,
      currency: 'DOP',
      transaction_type: 'venta',
      property_type: 'casa',
      bedrooms: 4,
      bathrooms: 3,
      area_m2: 280,
      location: {
        province: 'Distrito Nacional',
        city: 'Santo Domingo',
        neighborhood: 'Piantini',
        full_address: 'Calle Principal #123, Piantini'
      },
      images: [{
        id: '1',
        public_url: '/images/properties/house-1.jpg',
        alt_text: 'Casa en Piantini',
        is_main: true
      }],
      features: ['piscina', 'jardin', 'parqueo'],
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString(),
      views_count: 245,
      is_featured: true,
      status: 'disponible',
      agent: {
        id: 'agent-1',
        name: 'María González',
        phone: '(809) 123-4567',
        photo_url: '/images/agents/maria.jpg'
      }
    },
    {
      id: '2',
      title: 'Apartamento Moderno en Naco',
      description: 'Apartamento de 2 habitaciones con vista panorámica',
      price: 135000,
      currency: 'USD',
      transaction_type: 'venta',
      property_type: 'apartamento',
      bedrooms: 2,
      bathrooms: 2,
      area_m2: 120,
      location: {
        province: 'Distrito Nacional',
        city: 'Santo Domingo',
        neighborhood: 'Naco',
        full_address: 'Torre Moderna, Naco'
      },
      images: [{
        id: '2',
        public_url: '/images/properties/apt-1.jpg',
        alt_text: 'Apartamento en Naco',
        is_main: true
      }],
      features: ['ascensor', 'seguridad_24h', 'parqueo'],
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString(),
      views_count: 189,
      is_featured: true,
      status: 'disponible',
      agent: {
        id: 'agent-2',
        name: 'Carlos Rodríguez',
        phone: '(809) 987-6543',
        photo_url: '/images/agents/carlos.jpg'
      }
    },
    {
      id: '3',
      title: 'Villa con Vista al Mar en Cap Cana',
      description: 'Villa de lujo con piscina infinita y acceso a la playa',
      price: 750000,
      currency: 'USD',
      transaction_type: 'venta',
      property_type: 'villa',
      bedrooms: 5,
      bathrooms: 5,
      area_m2: 520,
      location: {
        province: 'La Altagracia',
        city: 'Punta Cana',
        neighborhood: 'Cap Cana',
        full_address: 'Cap Cana, Punta Cana'
      },
      images: [{ id: '3', public_url: '/images/properties/villa-1.jpg', is_main: true }],
      features: ['piscina', 'vista_mar', 'gimnasio', 'terraza'],
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString(),
      views_count: 412,
      is_featured: true,
      status: 'disponible'
    },
    {
      id: '4',
      title: 'Penthouse en Bella Vista',
      description: 'Penthouse con terraza y jacuzzi privado',
      price: 295000,
      currency: 'USD',
      transaction_type: 'venta',
      property_type: 'penthouse',
      bedrooms: 3,
      bathrooms: 3,
      area_m2: 210,
      location: {
        province: 'Distrito Nacional',
        city: 'Santo Domingo',
        neighborhood: 'Bella Vista',
        full_address: 'Av. Sarasota, Bella Vista'
      },
      images: [{ id: '4', public_url: '/images/properties/penthouse-1.jpg', is_main: true }],
      features: ['jacuzzi', 'terraza', 'ascensor'],
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString(),
      views_count: 320,
      is_featured: true,
      status: 'disponible'
    },
    {
      id: '5',
      title: 'Casa Familiar en Santiago',
      description: 'Casa amplia con jardín y gazebo',
      price: 5200000,
      currency: 'DOP',
      transaction_type: 'venta',
      property_type: 'casa',
      bedrooms: 4,
      bathrooms: 3,
      area_m2: 260,
      location: {
        province: 'Santiago',
        city: 'Santiago',
        neighborhood: 'Cerros de Gurabo',
        full_address: 'Cerros de Gurabo II'
      },
      images: [{ id: '5', public_url: '/images/properties/house-2.jpg', is_main: true }],
      features: ['jardin', 'gazebo', 'parqueo'],
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString(),
      views_count: 210,
      is_featured: true,
      status: 'disponible'
    },
    {
      id: '6',
      title: 'Apartamento en Punta Cana Village',
      description: 'Apartamento amueblado cerca del aeropuerto',
      price: 1200,
      currency: 'USD',
      transaction_type: 'alquiler',
      property_type: 'apartamento',
      bedrooms: 2,
      bathrooms: 2,
      area_m2: 95,
      location: {
        province: 'La Altagracia',
        city: 'Punta Cana',
        neighborhood: 'Punta Cana Village',
        full_address: 'Punta Cana Village'
      },
      images: [{ id: '6', public_url: '/images/properties/apt-2.jpg', is_main: true }],
      features: ['amueblado', 'seguridad_24h', 'parqueo'],
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString(),
      views_count: 154,
      is_featured: true,
      status: 'disponible'
    },
    {
      id: '7',
      title: 'Terreno en La Romana',
      description: 'Solar listo para construir en zona residencial',
      price: 3500000,
      currency: 'DOP',
      transaction_type: 'venta',
      property_type: 'terreno',
      area_m2: 450,
      location: {
        province: 'La Romana',
        city: 'La Romana',
        full_address: 'Residencial privado'
      },
      images: [{ id: '7', public_url: '/images/properties/land-1.jpg', is_main: true }],
      features: ['cisterna'],
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString(),
      views_count: 88,
      is_featured: false,
      status: 'disponible'
    },
    {
      id: '8',
      title: 'Oficina en Naco',
      description: 'Oficina moderna con parqueos y recepción',
      price: 1800,
      currency: 'USD',
      transaction_type: 'alquiler',
      property_type: 'oficina',
      area_m2: 140,
      location: {
        province: 'Distrito Nacional',
        city: 'Santo Domingo',
        neighborhood: 'Naco',
        full_address: 'Torre Empresarial Naco'
      },
      images: [{ id: '8', public_url: '/images/properties/office-1.jpg', is_main: true }],
      features: ['ascensor', 'generador', 'parqueo_techado'],
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString(),
      views_count: 67,
      is_featured: true,
      status: 'disponible'
    }
  ]
}

function getMockSearchResponse(params: PropertySearchParams): PropertySearchResponse {
  const all = getMockFeaturedProperties()
  // naive filters matching a subset
  const filtered = all.filter((p) => {
    const fitsType = params.type ? p.property_type === params.type : true
    const isRent = params.transaction === 'alquiler'
    const fitsTx = params.transaction ? p.transaction_type === params.transaction : true
    const price = p.price
    const minOk = params.min_price ? price >= params.min_price : true
    const maxOk = params.max_price ? price <= params.max_price : true
    const locOk = params.location ? p.location.province.toLowerCase().includes(params.location) || (p.location.city || '').toLowerCase().includes(params.location) : true
    return fitsType && fitsTx && minOk && maxOk && locOk
  })

  const page = params.page ?? 1
  const limit = params.limit ?? 12
  const start = (page - 1) * limit
  const items = filtered.slice(start, start + limit)
  const total = filtered.length
  const total_pages = Math.max(1, Math.ceil(total / limit))
  return {
    properties: items,
    total,
    page,
    limit,
    total_pages,
    has_next: page < total_pages,
    has_prev: page > 1,
  }
}
