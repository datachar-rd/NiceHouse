// API Base URL from environment
export const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || '/api/v1'

// Dominican Republic provinces for location filtering
export const dominican_provinces = [
  { name: 'Distrito Nacional', code: 'DN', slug: 'distrito-nacional' },
  { name: 'Santo Domingo', code: 'SD', slug: 'santo-domingo' },
  { name: 'Santiago', code: 'ST', slug: 'santiago' },
  { name: 'La Altagracia', code: 'AT', slug: 'la-altagracia' }, // Punta Cana
  { name: 'Puerto Plata', code: 'PP', slug: 'puerto-plata' },
  { name: 'La Romana', code: 'LR', slug: 'la-romana' },
  { name: 'San Cristóbal', code: 'SC', slug: 'san-cristobal' },
  { name: 'Duarte', code: 'DU', slug: 'duarte' },
  { name: 'María Trinidad Sánchez', code: 'MT', slug: 'maria-trinidad-sanchez' },
  { name: 'Espaillat', code: 'EP', slug: 'espaillat' },
  { name: 'La Vega', code: 'LV', slug: 'la-vega' },
  { name: 'Monseñor Nouel', code: 'MN', slug: 'monsenor-nouel' },
  { name: 'Monte Cristi', code: 'MC', slug: 'monte-cristi' },
  { name: 'Valverde', code: 'VV', slug: 'valverde' },
  { name: 'Dajabón', code: 'DA', slug: 'dajabon' },
  { name: 'Santiago Rodríguez', code: 'SR', slug: 'santiago-rodriguez' },
  { name: 'Elías Piña', code: 'EL', slug: 'elias-pina' },
  { name: 'San Juan', code: 'SJ', slug: 'san-juan' },
  { name: 'Azua', code: 'AZ', slug: 'azua' },
  { name: 'San José de Ocoa', code: 'SJO', slug: 'san-jose-de-ocoa' },
  { name: 'Peravia', code: 'PE', slug: 'peravia' },
  { name: 'Barahona', code: 'BR', slug: 'barahona' },
  { name: 'Baoruco', code: 'BO', slug: 'baoruco' },
  { name: 'Independencia', code: 'IN', slug: 'independencia' },
  { name: 'Pedernales', code: 'PD', slug: 'pedernales' },
  { name: 'Monte Plata', code: 'MP', slug: 'monte-plata' },
  { name: 'Hato Mayor', code: 'HM', slug: 'hato-mayor' },
  { name: 'El Seibo', code: 'SE', slug: 'el-seibo' },
  { name: 'San Pedro de Macorís', code: 'SPM', slug: 'san-pedro-de-macoris' },
  { name: 'Samaná', code: 'SA', slug: 'samana' },
  { name: 'Hermanas Mirabal', code: 'HMI', slug: 'hermanas-mirabal' },
  { name: 'Sánchez Ramírez', code: 'SNR', slug: 'sanchez-ramirez' },
]

// Property types available in Dominican Republic
export const property_types = [
  { value: 'casa', label: 'Casa' },
  { value: 'apartamento', label: 'Apartamento' },
  { value: 'villa', label: 'Villa' },
  { value: 'penthouse', label: 'Penthouse' },
  { value: 'terreno', label: 'Terreno' },
  { value: 'local_comercial', label: 'Local Comercial' },
  { value: 'oficina', label: 'Oficina' },
  { value: 'bodega', label: 'Bodega' },
  { value: 'finca', label: 'Finca' },
  { value: 'solar', label: 'Solar' },
]

// Transaction types
export const transaction_types = [
  { value: 'venta', label: 'Venta' },
  { value: 'alquiler', label: 'Alquiler' },
  { value: 'venta_alquiler', label: 'Venta o Alquiler' },
]

// Property status options
export const property_status = [
  { value: 'disponible', label: 'Disponible' },
  { value: 'reservado', label: 'Reservado' },
  { value: 'vendido', label: 'Vendido' },
  { value: 'alquilado', label: 'Alquilado' },
  { value: 'retirado', label: 'Retirado del mercado' },
]

// Amenities common in Dominican properties
export const property_amenities = [
  // Basic
  { value: 'aire_acondicionado', label: 'Aire Acondicionado', category: 'basic' },
  { value: 'agua_caliente', label: 'Agua Caliente', category: 'basic' },
  { value: 'internet', label: 'Internet', category: 'basic' },
  { value: 'cable_tv', label: 'Cable/TV', category: 'basic' },
  { value: 'telefono', label: 'Línea Telefónica', category: 'basic' },
  
  // Kitchen
  { value: 'cocina_equipada', label: 'Cocina Equipada', category: 'kitchen' },
  { value: 'nevera', label: 'Nevera', category: 'kitchen' },
  { value: 'estufa', label: 'Estufa', category: 'kitchen' },
  { value: 'microondas', label: 'Microondas', category: 'kitchen' },
  { value: 'lavaplatos', label: 'Lavaplatos', category: 'kitchen' },
  
  // Outdoor/Recreation
  { value: 'piscina', label: 'Piscina', category: 'recreation' },
  { value: 'terraza', label: 'Terraza', category: 'recreation' },
  { value: 'balcon', label: 'Balcón', category: 'recreation' },
  { value: 'jardin', label: 'Jardín', category: 'recreation' },
  { value: 'gazebo', label: 'Gazebo', category: 'recreation' },
  { value: 'bbq', label: 'Área BBQ', category: 'recreation' },
  
  // Security
  { value: 'seguridad_24h', label: 'Seguridad 24h', category: 'security' },
  { value: 'camara_seguridad', label: 'Cámaras de Seguridad', category: 'security' },
  { value: 'portero', label: 'Portero', category: 'security' },
  { value: 'alarma', label: 'Sistema de Alarma', category: 'security' },
  { value: 'cerco_electrico', label: 'Cerco Eléctrico', category: 'security' },
  
  // Parking
  { value: 'parqueo', label: 'Parqueo', category: 'parking' },
  { value: 'parqueo_techado', label: 'Parqueo Techado', category: 'parking' },
  { value: 'garaje', label: 'Garaje', category: 'parking' },
  
  // Building amenities
  { value: 'ascensor', label: 'Ascensor', category: 'building' },
  { value: 'generador', label: 'Generador Eléctrico', category: 'building' },
  { value: 'cisterna', label: 'Cisterna', category: 'building' },
  { value: 'tanque_agua', label: 'Tanque de Agua', category: 'building' },
  { value: 'lavanderia', label: 'Área de Lavandería', category: 'building' },
  
  // Luxury
  { value: 'jacuzzi', label: 'Jacuzzi', category: 'luxury' },
  { value: 'gimnasio', label: 'Gimnasio', category: 'luxury' },
  { value: 'sauna', label: 'Sauna', category: 'luxury' },
  { value: 'cancha_tenis', label: 'Cancha de Tenis', category: 'luxury' },
  { value: 'salon_eventos', label: 'Salón de Eventos', category: 'luxury' },
  { value: 'servicio_domestico', label: 'Cuarto de Servicio', category: 'luxury' },
  
  // Location benefits
  { value: 'vista_mar', label: 'Vista al Mar', category: 'location' },
  { value: 'vista_montana', label: 'Vista a la Montaña', category: 'location' },
  { value: 'cerca_playa', label: 'Cerca de la Playa', category: 'location' },
  { value: 'cerca_escuelas', label: 'Cerca de Escuelas', category: 'location' },
  { value: 'cerca_hospitales', label: 'Cerca de Hospitales', category: 'location' },
  { value: 'cerca_centros_comerciales', label: 'Cerca de Centros Comerciales', category: 'location' },
  { value: 'transporte_publico', label: 'Transporte Público', category: 'location' },
]

// Property conditions
export const property_conditions = [
  { value: 'excelente', label: 'Excelente' },
  { value: 'muy_buena', label: 'Muy Buena' },
  { value: 'buena', label: 'Buena' },
  { value: 'regular', label: 'Regular' },
  { value: 'necesita_reparaciones', label: 'Necesita Reparaciones' },
  { value: 'obra_gris', label: 'Obra Gris' },
  { value: 'construccion', label: 'En Construcción' },
  { value: 'proyecto', label: 'En Proyecto' },
]

// Age ranges
export const property_ages = [
  { value: '0-1', label: 'Menos de 1 año' },
  { value: '1-5', label: '1-5 años' },
  { value: '5-10', label: '5-10 años' },
  { value: '10-20', label: '10-20 años' },
  { value: '20-30', label: '20-30 años' },
  { value: '30+', label: 'Más de 30 años' },
]

// Popular neighborhoods by city
export const popular_neighborhoods = {
  'distrito-nacional': [
    'Zona Colonial', 'Gazcue', 'Piantini', 'Naco', 'Bella Vista', 
    'Mirador Sur', 'Mirador Norte', 'Ensanche Paraíso', 'Los Cacicazgos'
  ],
  'santo-domingo': [
    'Los Alcarrizos', 'Pedro Brand', 'Villa Mella', 'Pantoja',
    'Sabana Perdida', 'Hacienda Real', 'Villa Duarte'
  ],
  'santiago': [
    'Bella Vista', 'Cerros de Gurabo', 'Jardines Metropolitanos',
    'Los Jardines', 'Reparto Universitario', 'Altos de Arroyo Hondo'
  ],
  'la-altagracia': [
    'Punta Cana', 'Bávaro', 'Cap Cana', 'Uvero Alto', 'Cabeza de Toro'
  ],
  'puerto-plata': [
    'Costa Dorada', 'Playa Dorada', 'Cofresí', 'Montellano'
  ],
}

// Currency options
export const currencies = [
  { value: 'DOP', label: 'Pesos Dominicanos (RD$)', symbol: 'RD$' },
  { value: 'USD', label: 'Dólares Americanos (US$)', symbol: 'US$' },
]

// Default API endpoints (relative to API_BASE_URL which includes /api/v1)
export const API_ENDPOINTS = {
  properties: '/properties',
  users: '/users',
  auth: '/auth',
  images: '/images',
  locations: '/locations',
  // Backend exposes these under contextual-notifications
  favorites: '/contextual-notifications/favorites',
  saved_searches: '/contextual-notifications/saved-searches',
} as const

// Image upload constraints
export const IMAGE_CONSTRAINTS = {
  maxFileSize: 10 * 1024 * 1024, // 10MB
  maxFiles: 20,
  allowedTypes: ['image/jpeg', 'image/png', 'image/webp', 'image/heic'],
  requiredDimensions: {
    minWidth: 800,
    minHeight: 600,
  },
} as const

// Search constraints
export const SEARCH_CONSTRAINTS = {
  maxResults: 50,
  defaultRadius: 10, // km
  maxRadius: 50, // km
} as const

// Pagination defaults
export const PAGINATION_DEFAULTS = {
  pageSize: 12,
  maxPageSize: 50,
} as const

// Map configuration
export const MAP_CONFIG = {
  defaultCenter: {
    lat: 18.4861, // Santo Domingo
    lng: -69.9312
  },
  defaultZoom: 10,
  maxZoom: 18,
  minZoom: 8,
  bounds: {
    southwest: { lat: 17.47, lng: -72.01 }, // Southwest corner of DR
    northeast: { lat: 19.93, lng: -68.32 }  // Northeast corner of DR
  }
} as const
