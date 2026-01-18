/**
 * Geography types for Dominican Republic geospatial features
 */

// Coordinate types
export interface Coordinates {
  lat: number;
  lng: number;
}

export interface BoundingBox {
  north: number;
  south: number;
  east: number;
  west: number;
}

// Administrative divisions
export interface DominicanProvince {
  id: number;
  code: string;
  name: string;
  capital: string;
  region: string;
  center: Coordinates;
  population?: number;
  area_km2?: number;
  economic_level?: 'high' | 'medium-high' | 'medium' | 'medium-low' | 'low';
  market_activity?: 'very_active' | 'active' | 'moderate' | 'slow' | 'minimal';
  has_airport: boolean;
}

export interface DominicanMunicipality {
  id: number;
  code: string;
  name: string;
  municipality_type: 'municipality' | 'district' | 'municipal_district';
  is_capital: boolean;
  center: Coordinates;
  population?: number;
  development_level?: 'very_high' | 'high' | 'medium' | 'low' | 'very_low';
  popular_for_expats: boolean;
  coastal: boolean;
}

export interface PopularSector {
  id: number;
  name: string;
  sector_type: 'residencial' | 'comercial' | 'industrial' | 'mixto' | 'turistico';
  center: Coordinates;
  socioeconomic_level: 'alto' | 'medio_alto' | 'medio' | 'medio_bajo' | 'bajo';
  popularity_score: number;
  development_stage: 'established' | 'developing' | 'emerging' | 'planned';
  luxury_developments: boolean;
  popular_with_expats: boolean;
  popular_with_families: boolean;
  featured: boolean;
}

// Points of Interest
export interface PointOfInterest {
  id: number;
  name: string;
  category: POICategory;
  subcategory?: string;
  location: Coordinates;
  importance_level: number;
  featured: boolean;
  tourist_attraction: boolean;
  expat_relevant: boolean;
  distance_meters?: number;
  distance_km?: number;
  address?: string;
  description?: string;
  phone?: string;
  website?: string;
  tags?: string[];
}

export type POICategory = 
  | 'airport'
  | 'beach'
  | 'shopping'
  | 'education'
  | 'healthcare'
  | 'transport'
  | 'entertainment'
  | 'dining'
  | 'accommodation'
  | 'government'
  | 'religious'
  | 'sports'
  | 'cultural';

// Property search types
export interface PropertySearchFilters {
  property_type?: string;
  listing_type?: 'sale' | 'rent' | 'both';
  min_price?: number;
  max_price?: number;
  min_bedrooms?: number;
  max_bedrooms?: number;
  min_bathrooms?: number;
  min_area?: number;
  max_area?: number;
  province?: string;
  city?: string;
  sector?: string;
  featured_only?: boolean;
}

export interface PropertySearchResult {
  id: string;
  title: string;
  price_sale?: number;
  price_rent_monthly?: number;
  property_type: string;
  listing_type: string;
  bedrooms?: number;
  bathrooms?: number;
  area_total?: number;
  address_street: string;
  address_sector?: string;
  address_city: string;
  address_province: string;
  location: Coordinates;
  distance_meters?: number;
  distance_km?: number;
  primary_image_url?: string;
  featured: boolean;
  created_at: string;
}

// Search result types
export interface GeoSearchResponse<T = PropertySearchResult[]> {
  success: boolean;
  data: {
    properties: T;
    pagination: {
      total: number;
      limit: number;
      offset: number;
      has_more: boolean;
    };
    search_params: any;
    area_info?: AreaContext;
    pois_found?: PointOfInterest[];
    message?: string;
  };
}

export interface AreaContext {
  nearest_airport?: {
    code: string;
    name: string;
    city: string;
    coords: Coordinates;
    approximate_distance_deg: number;
  };
  tourist_zone?: {
    zone: string;
    center: Coordinates;
    radius_km: number;
    distance_from_center_km: number;
  };
  market_info?: {
    market_type: string;
    category: string;
    characteristics: string;
  };
  popular_sectors_nearby?: Array<{
    name: string;
    socioeconomic_level: string;
    popularity_score: number;
    development_stage: string;
  }>;
  search_radius_km?: number;
}

// Search parameters
export interface RadiusSearchParams {
  center_lat: number;
  center_lng: number;
  radius_meters: number;
  filters?: PropertySearchFilters;
  limit?: number;
  offset?: number;
}

export interface BBoxSearchParams {
  north: number;
  south: number;
  east: number;
  west: number;
  filters?: PropertySearchFilters;
  limit?: number;
  offset?: number;
}

export interface PolygonSearchParams {
  polygon_wkt: string;
  filters?: PropertySearchFilters;
  limit?: number;
  offset?: number;
}

export interface POISearchParams {
  poi_category: string;
  poi_name?: string;
  max_distance_meters?: number;
  center_lat?: number;
  center_lng?: number;
  filters?: PropertySearchFilters;
  limit?: number;
  offset?: number;
}

// Distance calculation
export interface DistanceResult {
  from: Coordinates;
  to: Coordinates;
  distance_meters: number;
  distance_km: number;
  distance_miles: number;
}

export interface MultiDistanceResult {
  origin: Coordinates;
  destinations: Array<{
    label: string;
    coordinates: Coordinates;
    distance: number;
    unit: string;
    distance_meters: number;
    estimated_travel_times: TravelTimes;
    error?: string;
  }>;
  total_destinations: number;
  successful_calculations: number;
  failed_calculations: number;
  unit: string;
}

export interface TravelTimes {
  car_minutes: number;
  motorcycle_minutes: number;
  bus_minutes: number;
  walking_minutes: number;
  car_hours?: number;
  route_type: 'urban' | 'highway' | 'secondary';
  note: string;
}

// Geocoding
export interface GeocodingResult {
  location: Coordinates;
  formatted_address: string;
  components: {
    sector?: string;
    municipality?: string;
    province?: string;
    country?: string;
  };
  accuracy: 'sector' | 'municipality' | 'province';
  confidence: number;
  match_type: string;
}

export interface ReverseGeocodingResult {
  coordinates: Coordinates;
  province?: {
    id: number;
    name: string;
    code: string;
    region: string;
  };
  municipality?: {
    id: number;
    name: string;
    type: string;
    is_capital: boolean;
  };
  sector?: {
    id: number;
    name: string;
    type: string;
    socioeconomic_level: string;
  };
  nearest_places: Array<{
    name: string;
    type: string;
    municipality: string;
    province: string;
    distance_km: number;
  }>;
  context: AreaContext;
}

export interface PlaceAutocompleteResult {
  name: string;
  type: 'province' | 'municipality' | 'sector';
  full_name: string;
  location: Coordinates;
  importance: number;
}

// Route suggestions
export interface RoutesuggestionResult {
  origin: Coordinates;
  destination: Coordinates;
  straight_line_distance: {
    meters: number;
    kilometers: number;
    miles: number;
    nautical_miles: number;
  };
  estimated_travel_times: TravelTimes;
  route_suggestions: Array<{
    route_type: 'highway' | 'flight' | 'bus';
    description: string;
    estimated_time?: number;
    highways?: string[];
    airports?: any;
    tips?: string[];
    note?: string;
  }>;
  context: {
    distance_category: 'local' | 'regional' | 'long_distance' | 'cross_country';
    road_quality_warning: string[];
    best_travel_times: string[];
    fuel_and_services: {
      gas_stations: string;
      tolls: string;
      emergency_services: string;
    };
  };
  disclaimer: string;
}

// Map search types
export interface MapSearchArea {
  type: 'radius' | 'polygon' | 'bbox';
  center?: Coordinates;
  radius?: number; // meters
  polygon?: Coordinates[];
  bbox?: BoundingBox;
  name?: string;
}

export interface SavedSearch {
  id: string;
  name: string;
  search_type: 'radius' | 'polygon' | 'bbox' | 'poi';
  search_params: any;
  filters: PropertySearchFilters;
  created_at: string;
  last_used: string;
  results_count?: number;
}

// Search UI state
export interface GeoSearchState {
  loading: boolean;
  results: PropertySearchResult[];
  total: number;
  has_more: boolean;
  search_params: any;
  area_info?: AreaContext;
  error?: string;
}

export interface MapState {
  center: Coordinates;
  zoom: number;
  search_area?: MapSearchArea;
  selected_property?: string;
  show_pois: boolean;
  poi_categories: POICategory[];
  visible_pois: PointOfInterest[];
}

// Utility types
export type SearchType = 'radius' | 'polygon' | 'bbox' | 'poi';

export interface SearchPreset {
  name: string;
  description: string;
  type: SearchType;
  params: any;
  icon: string;
}

// Constants for Dominican Republic
export const DR_BOUNDS: BoundingBox = {
  north: 19.9516,
  south: 17.5447,
  east: -68.3191,
  west: -72.0133
};

export const DR_CENTER: Coordinates = {
  lat: 18.7357,
  lng: -70.1627
};

export const MAJOR_CITIES: Array<{ name: string; coords: Coordinates }> = [
  { name: 'Santo Domingo', coords: { lat: 18.4861, lng: -69.9312 } },
  { name: 'Santiago', coords: { lat: 19.4517, lng: -70.6970 } },
  { name: 'Puerto Plata', coords: { lat: 19.7930, lng: -70.6914 } },
  { name: 'La Romana', coords: { lat: 18.4273, lng: -68.9728 } },
  { name: 'Punta Cana', coords: { lat: 18.5601, lng: -68.3725 } },
  { name: 'Samaná', coords: { lat: 19.2056, lng: -69.3364 } }
];

export const AIRPORTS = {
  SDQ: { name: 'Las Américas International', coords: { lat: 18.4297, lng: -69.6689 } },
  PUJ: { name: 'Punta Cana International', coords: { lat: 18.5674, lng: -68.3634 } },
  STI: { name: 'Cibao International', coords: { lat: 19.4062, lng: -70.6050 } },
  POP: { name: 'Gregorio Luperón International', coords: { lat: 19.7579, lng: -70.5703 } },
  LRM: { name: 'Casa de Campo International', coords: { lat: 18.4508, lng: -68.9117 } }
};

export const SEARCH_PRESETS: SearchPreset[] = [
  {
    name: 'Near Beaches',
    description: 'Properties within 5km of popular beaches',
    type: 'poi',
    params: { poi_category: 'beach', max_distance_meters: 5000 },
    icon: '🏖️'
  },
  {
    name: 'Airport Access',
    description: 'Properties within 30km of airports',
    type: 'poi',
    params: { poi_category: 'airport', max_distance_meters: 30000 },
    icon: '✈️'
  },
  {
    name: 'Santo Domingo Metro',
    description: 'Properties within 20km of Santo Domingo',
    type: 'radius',
    params: { center_lat: 18.4861, center_lng: -69.9312, radius_meters: 20000 },
    icon: '🏙️'
  },
  {
    name: 'Punta Cana Area',
    description: 'Properties in Punta Cana tourism zone',
    type: 'radius',
    params: { center_lat: 18.5601, center_lng: -68.3725, radius_meters: 15000 },
    icon: '🌴'
  },
  {
    name: 'Santiago Region',
    description: 'Properties within Santiago metropolitan area',
    type: 'radius',
    params: { center_lat: 19.4517, center_lng: -70.6970, radius_meters: 25000 },
    icon: '🏔️'
  },
  {
    name: 'Shopping & Amenities',
    description: 'Properties near shopping centers',
    type: 'poi',
    params: { poi_category: 'shopping', max_distance_meters: 3000 },
    icon: '🛍️'
  }
];
