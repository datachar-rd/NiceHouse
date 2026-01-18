// ============================================================================
// Dominican Republic Specific Constants
// ============================================================================

export const DOMINICAN_MUNICIPALITIES = [
  // Distrito Nacional y Gran Santo Domingo
  'Distrito Nacional',
  'Santo Domingo Este',
  'Santo Domingo Oeste',
  'Santo Domingo Norte',
  'Boca Chica',
  'San Antonio de Guerra',
  'Pedro Brand',
  'Los Alcarrizos',
  
  // Santiago y Norte
  'Santiago',
  'Puerto Plata',
  'La Vega',
  'Espaillat',
  'Valverde',
  'Montecristi',
  'Dajabón',
  'Santiago Rodríguez',
  
  // Este y Turístico
  'La Altagracia',
  'La Romana',
  'El Seibo',
  'Hato Mayor',
  'Monte Plata',
  'San Pedro de Macorís',
  
  // Sur
  'San Cristóbal',
  'Peravia',
  'Azua',
  'San Juan',
  'Barahona',
  'Bahoruco',
  'Independencia',
  'Pedernales',
  
  // Central
  'Sánchez Ramírez',
  'Duarte',
  'María Trinidad Sánchez',
  'Hermanas Mirabal',
  'Monseñor Nouel',
  'San José de Ocoa',
  'Elías Piña',
] as const

export const POPULAR_SECTORS_SANTO_DOMINGO = [
  // Distrito Nacional - Zonas Premium
  'Piantini',
  'Bella Vista',
  'Serrallés',
  'Paraíso',
  'Julieta',
  'Gazcue',
  'Zona Colonial',
  'Naco',
  'La Esperilla',
  'Los Cacicazgos',
  'Evaristo Morales',
  'La Castellana',
  
  // Clase Media-Alta
  'Ensanche Luperon',
  'Los Jardines',
  'Ensanche Naco',
  'Ensanche Piantini',
  'El Millón',
  'La Julia',
  'Los Prados',
  'Mirador Sur',
  'Arroyo Hondo',
  'Los Ríos',
  
  // Santo Domingo Este
  'Los Tres Ojos',
  'San Isidro',
  'Alma Rosa',
  'Villa Duarte',
  'Ozama',
  'Mendoza',
  'San Luis',
  
  // Santo Domingo Norte
  'Villa Mella',
  'Sabana Perdida',
  'Los Guaricanos',
  
  // Santo Domingo Oeste
  'Los Alcarrizos',
  'Pedro Brand',
  'Pantoja',
  'Haina',
] as const

export const POPULAR_SECTORS_SANTIAGO = [
  'Centro Histórico',
  'Los Jardines Metropolitanos',
  'Cerros de Gurabo',
  'Bella Vista',
  'Los Jardines',
  'Pontezuela',
  'Gurabo',
  'La Trinitaria',
  'Cienfuegos',
  'Los Salados',
] as const

export const POPULAR_SECTORS_PUNTA_CANA = [
  'Bávaro',
  'Punta Cana Resort',
  'Cap Cana',
  'Playa Blanca',
  'Arena Gorda',
  'Cabeza de Toro',
  'El Cortecito',
  'Los Corales',
] as const

// ============================================================================
// Validation Patterns
// ============================================================================

// Dominican phone numbers: 809, 829, 849 area codes
export const PHONE_REGEX = /^(\+1)?(809|829|849)\d{7}$/
export const PHONE_PATTERN = '+1 (xxx) xxx-xxxx'

// Dominican Cedula format: xxx-xxxxxxx-x
export const CEDULA_REGEX = /^\d{3}-?\d{7}-?\d{1}$/
export const CEDULA_PATTERN = 'xxx-xxxxxxx-x'

// RNC (Registro Nacional del Contribuyente) format
export const RNC_REGEX = /^\d{9}$/
export const RNC_PATTERN = 'xxxxxxxxx'

// ============================================================================
// Property Constants
// ============================================================================

export const PROPERTY_TYPES = {
  HOUSE: { key: 'casa', label: 'Casa', icon: '🏠' },
  APARTMENT: { key: 'apartamento', label: 'Apartamento', icon: '🏢' },
  COMMERCIAL: { key: 'local_comercial', label: 'Local Comercial', icon: '🏪' },
  LAND: { key: 'terreno', label: 'Terreno', icon: '🌾' },
  CONDO: { key: 'condominio', label: 'Condominio', icon: '🏘️' },
} as const

export const TRANSACTION_TYPES = {
  SALE: { key: 'sale', label: 'Venta', icon: '💰' },
  RENT: { key: 'rent', label: 'Alquiler', icon: '📅' },
  BOTH: { key: 'both', label: 'Venta y Alquiler', icon: '🔄' },
} as const

export const PROPERTY_AMENITIES = [
  // Comodidades Básicas
  { key: 'parking', label: 'Estacionamiento', category: 'basic' },
  { key: 'security', label: 'Seguridad 24/7', category: 'basic' },
  { key: 'elevator', label: 'Ascensor', category: 'basic' },
  { key: 'generator', label: 'Planta Eléctrica', category: 'basic' },
  { key: 'water_tank', label: 'Cisterna', category: 'basic' },
  
  // Recreación
  { key: 'pool', label: 'Piscina', category: 'recreation' },
  { key: 'gym', label: 'Gimnasio', category: 'recreation' },
  { key: 'playground', label: 'Área de Juegos', category: 'recreation' },
  { key: 'sports_court', label: 'Cancha Deportiva', category: 'recreation' },
  { key: 'bbq_area', label: 'Área de BBQ', category: 'recreation' },
  
  // Interior
  { key: 'balcony', label: 'Balcón', category: 'interior' },
  { key: 'terrace', label: 'Terraza', category: 'interior' },
  { key: 'walk_in_closet', label: 'Walk-in Closet', category: 'interior' },
  { key: 'laundry_room', label: 'Cuarto de Lavado', category: 'interior' },
  { key: 'maid_quarters', label: 'Cuarto de Servicio', category: 'interior' },
  
  // Exterior
  { key: 'garden', label: 'Jardín', category: 'exterior' },
  { key: 'garage', label: 'Garaje', category: 'exterior' },
  { key: 'ocean_view', label: 'Vista al Mar', category: 'exterior' },
  { key: 'mountain_view', label: 'Vista a la Montaña', category: 'exterior' },
  { key: 'city_view', label: 'Vista a la Ciudad', category: 'exterior' },
] as const

// ============================================================================
// Payment and Currency
// ============================================================================

export const PAYMENT_METHODS = {
  azul: {
    name: 'Azul',
    logo: '/payment-logos/azul.png',
    types: ['credit', 'debit', 'ach'],
    isLocal: true,
  },
  visa: {
    name: 'Visa',
    logo: '/payment-logos/visa.png',
    types: ['credit', 'debit'],
    isLocal: false,
  },
  mastercard: {
    name: 'Mastercard',
    logo: '/payment-logos/mastercard.png',
    types: ['credit', 'debit'],
    isLocal: false,
  },
  bank_transfer: {
    name: 'Transferencia Bancaria',
    logo: '/payment-logos/bank.png',
    types: ['transfer'],
    isLocal: true,
  },
} as const

export const DOMINICAN_BANKS = [
  'Banco Popular Dominicano',
  'Banco de Reservas',
  'Banco BHD León',
  'Banco Scotiabank',
  'Banco Santa Cruz',
  'Banco López de Haro',
  'Banesco',
  'Banco Caribe',
  'Banco Promerica',
  'Banco Múltiple Vimenca',
] as const

// ============================================================================
// Geographic Constants
// ============================================================================

export const DOMINICAN_REPUBLIC_BOUNDS = {
  north: 19.9262,
  south: 17.4701,
  east: -68.3179,
  west: -72.0074,
} as const

export const MAJOR_CITIES_COORDINATES = {
  'Santo Domingo': { lat: 18.4765, lng: -69.9441 },
  'Santiago': { lat: 19.4517, lng: -70.6970 },
  'La Vega': { lat: 19.2226, lng: -70.5296 },
  'San Cristóbal': { lat: 18.4167, lng: -70.1000 },
  'Puerto Plata': { lat: 19.7892, lng: -70.6869 },
  'Punta Cana': { lat: 18.5601, lng: -68.3725 },
  'La Romana': { lat: 18.4273, lng: -68.9728 },
  'Boca Chica': { lat: 18.4500, lng: -69.6000 },
} as const

// ============================================================================
// File Upload Constants
// ============================================================================

export const FILE_LIMITS = {
  MAX_IMAGE_SIZE: 10 * 1024 * 1024, // 10MB
  MAX_VIDEO_SIZE: 100 * 1024 * 1024, // 100MB
  MAX_DOCUMENT_SIZE: 5 * 1024 * 1024, // 5MB
  MAX_IMAGES_PER_PROPERTY: 20,
  MAX_VIDEOS_PER_PROPERTY: 5,
} as const

export const ALLOWED_FILE_TYPES = {
  IMAGES: ['image/jpeg', 'image/png', 'image/webp', 'image/heic'] as const,
  VIDEOS: ['video/mp4', 'video/quicktime', 'video/mpeg'] as const,
  DOCUMENTS: ['application/pdf', 'image/jpeg', 'image/png'] as const,
} as const

export const IMAGE_SIZES = {
  THUMBNAIL: { width: 300, height: 225 }, // 4:3 ratio
  MEDIUM: { width: 800, height: 600 },
  LARGE: { width: 1200, height: 900 },
  HERO: { width: 1920, height: 1080 }, // 16:9 ratio
} as const

// ============================================================================
// Search and Filter Constants
// ============================================================================

export const PRICE_RANGES_USD = [
  { min: 0, max: 50000, label: 'Menos de $50K' },
  { min: 50000, max: 100000, label: '$50K - $100K' },
  { min: 100000, max: 200000, label: '$100K - $200K' },
  { min: 200000, max: 300000, label: '$200K - $300K' },
  { min: 300000, max: 500000, label: '$300K - $500K' },
  { min: 500000, max: 1000000, label: '$500K - $1M' },
  { min: 1000000, max: null, label: 'Más de $1M' },
] as const

export const AREA_RANGES_M2 = [
  { min: 0, max: 50, label: 'Menos de 50m²' },
  { min: 50, max: 100, label: '50m² - 100m²' },
  { min: 100, max: 200, label: '100m² - 200m²' },
  { min: 200, max: 300, label: '200m² - 300m²' },
  { min: 300, max: 500, label: '300m² - 500m²' },
  { min: 500, max: null, label: 'Más de 500m²' },
] as const

export const BEDROOM_OPTIONS = [
  { value: 0, label: 'Estudio' },
  { value: 1, label: '1 habitación' },
  { value: 2, label: '2 habitaciones' },
  { value: 3, label: '3 habitaciones' },
  { value: 4, label: '4 habitaciones' },
  { value: 5, label: '5+ habitaciones' },
] as const

// ============================================================================
// API and Error Constants
// ============================================================================

export const API_ENDPOINTS = {
  // Auth
  LOGIN: '/auth/login',
  REGISTER: '/auth/register',
  REFRESH: '/auth/refresh',
  LOGOUT: '/auth/logout',
  
  // Properties
  PROPERTIES: '/properties',
  PROPERTY_SEARCH: '/properties/search',
  PROPERTY_FAVORITES: '/properties/favorites',
  
  // Users
  PROFILE: '/users/profile',
  VERIFY_IDENTITY: '/users/verify-identity',
  
  // Media
  UPLOAD_IMAGE: '/media/upload/image',
  UPLOAD_VIDEO: '/media/upload/video',
  UPLOAD_DOCUMENT: '/media/upload/document',
  
  // Location
  GEOCODE: '/location/geocode',
  REVERSE_GEOCODE: '/location/reverse-geocode',
  
  // Tours and Inquiries
  INQUIRIES: '/inquiries',
  TOURS: '/tours',
} as const

export const ERROR_CODES = {
  VALIDATION_ERROR: 'VALIDATION_ERROR',
  UNAUTHORIZED: 'UNAUTHORIZED',
  FORBIDDEN: 'FORBIDDEN',
  NOT_FOUND: 'NOT_FOUND',
  CONFLICT: 'CONFLICT',
  RATE_LIMITED: 'RATE_LIMITED',
  INTERNAL_ERROR: 'INTERNAL_ERROR',
  FILE_TOO_LARGE: 'FILE_TOO_LARGE',
  INVALID_FILE_TYPE: 'INVALID_FILE_TYPE',
  GEOCODING_FAILED: 'GEOCODING_FAILED',
  CEDULA_INVALID: 'CEDULA_INVALID',
  PHONE_INVALID: 'PHONE_INVALID',
} as const

// ============================================================================
// App Configuration
// ============================================================================

export const APP_CONFIG = {
  NAME: 'NiceHouse RD',
  VERSION: '1.0.0',
  DESCRIPTION: 'Plataforma inmobiliaria líder en República Dominicana',
  CONTACT_EMAIL: 'contacto@nicehouse.do',
  CONTACT_PHONE: '+1 (809) 555-0123',
  SOCIAL_MEDIA: {
    facebook: 'https://facebook.com/nicehouserd',
    instagram: 'https://instagram.com/nicehouserd',
    twitter: 'https://twitter.com/nicehouserd',
    youtube: 'https://youtube.com/@nicehouserd',
  },
  LEGAL: {
    privacy_policy: '/legal/privacidad',
    terms_of_service: '/legal/terminos',
    cookies_policy: '/legal/cookies',
  },
} as const

// ============================================================================
// Feature Flags
// ============================================================================

export const FEATURES = {
  VIRTUAL_TOURS: true,
  CHAT_SYSTEM: true,
  PROPERTY_VERIFICATION: true,
  BIOMETRIC_AUTH: true,
  SOCIAL_LOGIN: true,
  PUSH_NOTIFICATIONS: true,
  DARK_MODE: true,
  MULTI_LANGUAGE: false, // Future feature
  CRYPTO_PAYMENTS: false, // Future feature
} as const