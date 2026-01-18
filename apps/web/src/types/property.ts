/**
 * Property types for NiceHouse RD
 * Dominican Republic real estate property definitions
 */

export interface PropertyImage {
  id: string;
  url: string;
  alt: string;
  is_primary: boolean;
  order: number;
}

export interface Property {
  id: string;
  title: string;
  description?: string;
  price: number;
  currency?: 'DOP' | 'USD';
  transaction_type: 'venta' | 'alquiler';
  property_type: 
    | 'casa'
    | 'apartamento'
    | 'villa'
    | 'penthouse'
    | 'duplex'
    | 'estudio'
    | 'local_comercial'
    | 'oficina'
    | 'terreno';
  
  // Location data (flattened for map compatibility)
  latitude: number;
  longitude: number;
  address?: string;
  municipality?: string;
  province?: string;
  sector?: string;
  
  // Property details
  bedrooms?: number;
  bathrooms?: number;
  area_m2?: number;
  lot_area_m2?: number;
  year_built?: number;
  
  // Media
  images?: PropertyImage[];
  
  // Features and amenities
  features?: string[];
  amenities?: string[];
  condition?: 'nueva' | 'excelente' | 'buena' | 'regular' | 'necesita_reparacion';
  
  // Status and metadata
  status?: 'disponible' | 'reservado' | 'vendido' | 'alquilado';
  is_featured?: boolean;
  views_count?: number;
  created_at: string;
  updated_at: string;
  
  // Agent information
  agent?: {
    id: string;
    name: string;
    email?: string;
    phone?: string;
    photo_url?: string;
    company?: string;
  };
}

export interface PropertySearchFilters {
  query?: string;
  transaction_type?: 'venta' | 'alquiler' | 'all';
  property_type?: string[];
  min_price?: number;
  max_price?: number;
  bedrooms?: number;
  bathrooms?: number;
  min_area?: number;
  max_area?: number;
  municipality?: string;
  province?: string;
  sector?: string;
  features?: string[];
  amenities?: string[];
  is_featured?: boolean;
}

export interface PropertySearchParams extends PropertySearchFilters {
  page?: number;
  limit?: number;
  sort?: 'price_asc' | 'price_desc' | 'date_desc' | 'date_asc' | 'area_desc' | 'area_asc';
  
  // Map-specific search parameters
  bounds?: {
    north: number;
    south: number;
    east: number;
    west: number;
  };
  center?: {
    lat: number;
    lng: number;
  };
  radius?: number; // in meters
}

export interface PropertySearchResponse {
  properties: Property[];
  total: number;
  page: number;
  limit: number;
  total_pages: number;
  has_next: boolean;
  has_prev: boolean;
  search_metadata?: {
    search_time_ms: number;
    filters_applied: string[];
    suggestions?: string[];
  };
}

// Dominican Republic specific property types
export const DOMINICAN_PROPERTY_TYPES = [
  { value: 'casa', label: 'Casa', icon: '🏠' },
  { value: 'apartamento', label: 'Apartamento', icon: '🏢' },
  { value: 'villa', label: 'Villa', icon: '🏖️' },
  { value: 'penthouse', label: 'Penthouse', icon: '🏙️' },
  { value: 'duplex', label: 'Dúplex', icon: '🏘️' },
  { value: 'estudio', label: 'Estudio', icon: '🏠' },
  { value: 'local_comercial', label: 'Local Comercial', icon: '🏪' },
  { value: 'oficina', label: 'Oficina', icon: '🏢' },
  { value: 'terreno', label: 'Terreno', icon: '🌳' }
] as const;

export const DOMINICAN_PROVINCES = [
  'Distrito Nacional',
  'Santo Domingo',
  'Santiago',
  'La Altagracia',
  'Puerto Plata',
  'La Romana',
  'San Pedro de Macorís',
  'Duarte',
  'La Vega',
  'Espaillat',
  'María Trinidad Sánchez',
  'Samaná',
  'Hato Mayor',
  'El Seibo',
  'San Cristóbal',
  'Peravia',
  'Azua',
  'San José de Ocoa',
  'San Juan',
  'Elías Piña',
  'Dajabón',
  'Monte Cristi',
  'Valverde',
  'Santiago Rodríguez',
  'Baoruco',
  'Barahona',
  'Independencia',
  'Pedernales',
  'Monseñor Nouel',
  'Hermanas Mirabal',
  'Monte Plata'
] as const;

export const POPULAR_DOMINICAN_MUNICIPALITIES = [
  // Greater Santo Domingo
  'Santo Domingo Este',
  'Santo Domingo Norte',
  'Santo Domingo Oeste',
  'Boca Chica',
  'Los Alcarrizos',
  'Pedro Brand',
  
  // Santiago Province
  'Santiago',
  'Licey al Medio',
  'Tamboril',
  'Villa González',
  
  // Tourism Areas
  'Punta Cana',
  'Bávaro',
  'Cap Cana',
  'Puerto Plata',
  'Costa Dorada',
  'Las Terrenas',
  'Samaná',
  'Juan Dolio',
  'La Romana',
  'Casa de Campo',
  
  // Other Important Cities
  'San Pedro de Macorís',
  'La Vega',
  'Moca',
  'Bonao',
  'Barahona',
  'Monte Cristi'
] as const;

export const COMMON_PROPERTY_FEATURES = [
  'piscina',
  'jardin',
  'parqueo',
  'terraza',
  'balcon',
  'walk_in_closet',
  'cuarto_servicio',
  'estudio',
  'oficina',
  'bodega',
  'lavanderia',
  'jacuzzi',
  'gazebo',
  'barbacoa',
  'cancha_deportes'
] as const;

export const COMMON_PROPERTY_AMENITIES = [
  'seguridad_24h',
  'portero',
  'ascensor',
  'generador_planta',
  'cisterna',
  'tanque_agua',
  'aire_acondicionado',
  'calentador_agua',
  'cocina_equipada',
  'amueblado',
  'semi_amueblado',
  'linea_blanca',
  'internet_fibra',
  'cable_tv',
  'gas_natural',
  'energia_solar'
] as const;

export type PropertyType = typeof DOMINICAN_PROPERTY_TYPES[number]['value'];
export type DominicanProvince = typeof DOMINICAN_PROVINCES[number];
export type DominicanMunicipality = typeof POPULAR_DOMINICAN_MUNICIPALITIES[number];
export type PropertyFeature = typeof COMMON_PROPERTY_FEATURES[number];
export type PropertyAmenity = typeof COMMON_PROPERTY_AMENITIES[number];
