/**
 * Geospatial utilities for Dominican Republic
 */

import { 
  Coordinates, 
  BoundingBox, 
  DR_BOUNDS, 
  DR_CENTER,
  TravelTimes,
  AreaContext 
} from '@/types/geography';

/**
 * Validate if coordinates are within Dominican Republic bounds
 */
export function isWithinDominicanRepublic(lat: number, lng: number): boolean {
  return (
    lat >= DR_BOUNDS.south &&
    lat <= DR_BOUNDS.north &&
    lng >= DR_BOUNDS.west &&
    lng <= DR_BOUNDS.east
  );
}

/**
 * Calculate straight-line distance between two points using Haversine formula
 */
export function calculateDistance(
  lat1: number, lng1: number,
  lat2: number, lng2: number
): { meters: number; km: number; miles: number } {
  const R = 6371000; // Earth's radius in meters
  const φ1 = (lat1 * Math.PI) / 180;
  const φ2 = (lat2 * Math.PI) / 180;
  const Δφ = ((lat2 - lat1) * Math.PI) / 180;
  const Δλ = ((lng2 - lng1) * Math.PI) / 180;

  const a = Math.sin(Δφ / 2) * Math.sin(Δφ / 2) +
            Math.cos(φ1) * Math.cos(φ2) *
            Math.sin(Δλ / 2) * Math.sin(Δλ / 2);
  const c = 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a));

  const meters = R * c;
  return {
    meters,
    km: meters / 1000,
    miles: meters * 0.000621371
  };
}

/**
 * Calculate bounding box for a center point and radius
 */
export function calculateBoundingBox(
  center: Coordinates,
  radiusKm: number
): BoundingBox {
  // Approximate degrees per kilometer at DR's latitude
  const latDegPerKm = 1 / 111.32;
  const lngDegPerKm = 1 / (111.32 * Math.cos((center.lat * Math.PI) / 180));

  const latOffset = radiusKm * latDegPerKm;
  const lngOffset = radiusKm * lngDegPerKm;

  return {
    north: center.lat + latOffset,
    south: center.lat - latOffset,
    east: center.lng + lngOffset,
    west: center.lng - lngOffset
  };
}

/**
 * Check if a point is within a bounding box
 */
export function isPointInBBox(point: Coordinates, bbox: BoundingBox): boolean {
  return (
    point.lat >= bbox.south &&
    point.lat <= bbox.north &&
    point.lng >= bbox.west &&
    point.lng <= bbox.east
  );
}

/**
 * Generate a WKT polygon string from coordinates array
 */
export function coordinatesToWKT(coordinates: Coordinates[]): string {
  const coords = coordinates.map(coord => `${coord.lng} ${coord.lat}`).join(', ');
  // Close the polygon if not already closed
  const firstCoord = coordinates[0];
  const lastCoord = coordinates[coordinates.length - 1];
  const needsClosing = firstCoord.lat !== lastCoord.lat || firstCoord.lng !== lastCoord.lng;
  
  return `POLYGON((${coords}${needsClosing ? `, ${firstCoord.lng} ${firstCoord.lat}` : ''}))`;
}

/**
 * Parse WKT polygon to coordinates array
 */
export function parseWKTPolygon(wkt: string): Coordinates[] {
  const match = wkt.match(/POLYGON\s*\(\s*\(([^)]+)\)\s*\)/i);
  if (!match) return [];

  const coordStr = match[1];
  return coordStr.split(',').map(pair => {
    const [lng, lat] = pair.trim().split(' ').map(Number);
    return { lat, lng };
  });
}

/**
 * Format coordinates for display
 */
export function formatCoordinates(
  lat: number, 
  lng: number, 
  precision: number = 4
): string {
  const latStr = lat >= 0 ? `${lat.toFixed(precision)}°N` : `${Math.abs(lat).toFixed(precision)}°S`;
  const lngStr = lng >= 0 ? `${lng.toFixed(precision)}°E` : `${Math.abs(lng).toFixed(precision)}°W`;
  return `${latStr}, ${lngStr}`;
}

/**
 * Format distance for display
 */
export function formatDistance(meters: number, unit: 'metric' | 'imperial' = 'metric'): string {
  if (unit === 'imperial') {
    const miles = meters * 0.000621371;
    if (miles < 0.1) {
      const feet = meters * 3.28084;
      return `${Math.round(feet)} ft`;
    }
    return `${miles.toFixed(1)} mi`;
  }

  if (meters < 1000) {
    return `${Math.round(meters)} m`;
  }
  const km = meters / 1000;
  return `${km.toFixed(1)} km`;
}

/**
 * Format travel time for display
 */
export function formatTravelTime(minutes: number): string {
  if (minutes < 60) {
    return `${Math.round(minutes)} min`;
  }
  const hours = Math.floor(minutes / 60);
  const remainingMinutes = Math.round(minutes % 60);
  
  if (remainingMinutes === 0) {
    return `${hours} hr`;
  }
  return `${hours}h ${remainingMinutes}m`;
}

/**
 * Get area description based on coordinates
 */
export function getAreaDescription(lat: number, lng: number): string {
  // Santo Domingo Metro
  if (calculateDistance(lat, lng, 18.4861, -69.9312).km < 30) {
    return 'Greater Santo Domingo Area';
  }
  
  // Santiago
  if (calculateDistance(lat, lng, 19.4517, -70.6970).km < 20) {
    return 'Santiago Metropolitan Area';
  }
  
  // Punta Cana
  if (calculateDistance(lat, lng, 18.5601, -68.3725).km < 15) {
    return 'Punta Cana Tourism Zone';
  }
  
  // Puerto Plata
  if (calculateDistance(lat, lng, 19.7930, -70.6914).km < 15) {
    return 'Puerto Plata & North Coast';
  }
  
  // La Romana
  if (calculateDistance(lat, lng, 18.4273, -68.9728).km < 15) {
    return 'La Romana Area';
  }
  
  // Samaná
  if (calculateDistance(lat, lng, 19.2056, -69.3364).km < 25) {
    return 'Samaná Peninsula';
  }
  
  // General regions
  if (lat > 19.2) return 'Northern Region';
  if (lat < 18.2) return 'Southern Region';
  if (lng > -69.0) return 'Eastern Region';
  if (lng < -71.0) return 'Western Region';
  
  return 'Central Region';
}

/**
 * Get market category based on location
 */
export function getMarketCategory(lat: number, lng: number): {
  category: string;
  description: string;
  investment_level: 'high' | 'medium' | 'low';
} {
  // Tourist zones
  const puntaCanaDistance = calculateDistance(lat, lng, 18.5601, -68.3725).km;
  const puertoPlataDistance = calculateDistance(lat, lng, 19.7930, -70.6914).km;
  const samanaDistance = calculateDistance(lat, lng, 19.2056, -69.3364).km;
  
  if (puntaCanaDistance < 15 || puertoPlataDistance < 15 || samanaDistance < 20) {
    return {
      category: 'Tourism',
      description: 'High tourism activity, vacation rentals, expat-friendly',
      investment_level: 'high'
    };
  }
  
  // Urban centers
  const santoDomingoDistance = calculateDistance(lat, lng, 18.4861, -69.9312).km;
  const santiagoDistance = calculateDistance(lat, lng, 19.4517, -70.6970).km;
  
  if (santoDomingoDistance < 25) {
    return {
      category: 'Metropolitan',
      description: 'Business center, high density, diverse opportunities',
      investment_level: 'high'
    };
  }
  
  if (santiagoDistance < 20) {
    return {
      category: 'Regional Hub',
      description: 'Second city, business opportunities, growing market',
      investment_level: 'medium'
    };
  }
  
  // Coastal areas
  if (lat < 18.3 || (lat > 19.5 && lng < -70.5)) {
    return {
      category: 'Coastal',
      description: 'Beach access, emerging development',
      investment_level: 'medium'
    };
  }
  
  return {
    category: 'Rural/Emerging',
    description: 'Developing area, lower prices, growth potential',
    investment_level: 'low'
  };
}

/**
 * Estimate property price range based on location and area
 */
export function estimatePriceRange(
  lat: number, 
  lng: number, 
  areaSqm?: number
): {
  price_per_sqm_low: number;
  price_per_sqm_high: number;
  currency: 'USD' | 'DOP';
  area_type: string;
} {
  const marketCat = getMarketCategory(lat, lng);
  
  // Price per square meter in USD (rough estimates)
  const priceRanges: { [key: string]: [number, number] } = {
    'Tourism': [1200, 2500],
    'Metropolitan': [800, 2000], 
    'Regional Hub': [600, 1400],
    'Coastal': [500, 1200],
    'Rural/Emerging': [300, 800]
  };
  
  const [low, high] = priceRanges[marketCat.category] || [300, 800];
  
  return {
    price_per_sqm_low: low,
    price_per_sqm_high: high,
    currency: 'USD',
    area_type: marketCat.category
  };
}

/**
 * Generate search suggestions based on coordinates
 */
export function generateSearchSuggestions(lat: number, lng: number): string[] {
  const area = getAreaDescription(lat, lng);
  const market = getMarketCategory(lat, lng);
  
  const suggestions = [
    `Properties in ${area}`,
    `${market.category} market properties`,
  ];
  
  // Add specific suggestions based on location
  if (area.includes('Santo Domingo')) {
    suggestions.push(
      'Luxury condos in Piantini',
      'Properties near Metro stations',
      'Colonial Zone historic properties'
    );
  } else if (area.includes('Punta Cana')) {
    suggestions.push(
      'Beachfront properties',
      'Golf course communities',
      'Vacation rental investments'
    );
  } else if (area.includes('Santiago')) {
    suggestions.push(
      'Properties near PUCMM university',
      'Cerros de Gurabo luxury homes',
      'Central business district'
    );
  } else if (area.includes('Puerto Plata')) {
    suggestions.push(
      'Playa Dorada properties',
      'Historic center properties',
      'Mountain view homes'
    );
  }
  
  return suggestions;
}

/**
 * Validate and normalize coordinates
 */
export function normalizeCoordinates(
  lat: string | number, 
  lng: string | number
): { lat: number; lng: number } | null {
  try {
    const numLat = typeof lat === 'string' ? parseFloat(lat) : lat;
    const numLng = typeof lng === 'string' ? parseFloat(lng) : lng;
    
    if (isNaN(numLat) || isNaN(numLng)) return null;
    if (numLat < -90 || numLat > 90) return null;
    if (numLng < -180 || numLng > 180) return null;
    
    return { lat: numLat, lng: numLng };
  } catch {
    return null;
  }
}

/**
 * Convert radius in different units to meters
 */
export function radiusToMeters(radius: number, unit: 'km' | 'mi' | 'm'): number {
  switch (unit) {
    case 'km': return radius * 1000;
    case 'mi': return radius * 1609.34;
    case 'm': return radius;
    default: return radius;
  }
}

/**
 * Get zoom level for map based on radius
 */
export function getZoomForRadius(radiusKm: number): number {
  if (radiusKm <= 1) return 15;
  if (radiusKm <= 5) return 13;
  if (radiusKm <= 10) return 12;
  if (radiusKm <= 25) return 10;
  if (radiusKm <= 50) return 9;
  if (radiusKm <= 100) return 8;
  return 7;
}

/**
 * Generate search area name
 */
export function generateSearchAreaName(
  type: 'radius' | 'polygon' | 'bbox',
  params: any
): string {
  switch (type) {
    case 'radius':
      const radiusKm = params.radius_meters / 1000;
      const area = getAreaDescription(params.center_lat, params.center_lng);
      return `${radiusKm}km radius around ${area}`;
      
    case 'bbox':
      const centerLat = (params.north + params.south) / 2;
      const centerLng = (params.east + params.west) / 2;
      const bboxArea = getAreaDescription(centerLat, centerLng);
      return `Area around ${bboxArea}`;
      
    case 'polygon':
      return 'Custom drawn area';
      
    default:
      return 'Search area';
  }
}

/**
 * Check if coordinates are in major tourist zones
 */
export function isInTouristZone(lat: number, lng: number): {
  is_tourist: boolean;
  zone?: string;
  characteristics?: string[];
} {
  const zones = [
    {
      name: 'Punta Cana',
      center: { lat: 18.5601, lng: -68.3725 },
      radius: 15,
      characteristics: ['Beaches', 'Golf', 'All-inclusive resorts', 'Airport access']
    },
    {
      name: 'Puerto Plata Coast',
      center: { lat: 19.7930, lng: -70.6914 },
      radius: 20,
      characteristics: ['Beaches', 'Cable car', 'Historic sites', 'Cruise port']
    },
    {
      name: 'Samaná Peninsula',
      center: { lat: 19.2056, lng: -69.3364 },
      radius: 25,
      characteristics: ['Whale watching', 'Pristine beaches', 'Eco-tourism', 'Fishing']
    },
    {
      name: 'La Romana',
      center: { lat: 18.4273, lng: -68.9728 },
      radius: 10,
      characteristics: ['Casa de Campo', 'Golf', 'Marina', 'Sugar mill tours']
    }
  ];

  for (const zone of zones) {
    const distance = calculateDistance(lat, lng, zone.center.lat, zone.center.lng);
    if (distance.km <= zone.radius) {
      return {
        is_tourist: true,
        zone: zone.name,
        characteristics: zone.characteristics
      };
    }
  }

  return { is_tourist: false };
}

/**
 * Get nearest major city
 */
export function getNearestMajorCity(lat: number, lng: number): {
  name: string;
  distance_km: number;
  coordinates: Coordinates;
} {
  const cities = [
    { name: 'Santo Domingo', coords: { lat: 18.4861, lng: -69.9312 } },
    { name: 'Santiago', coords: { lat: 19.4517, lng: -70.6970 } },
    { name: 'Puerto Plata', coords: { lat: 19.7930, lng: -70.6914 } },
    { name: 'La Romana', coords: { lat: 18.4273, lng: -68.9728 } },
    { name: 'Punta Cana', coords: { lat: 18.5601, lng: -68.3725 } },
    { name: 'Samaná', coords: { lat: 19.2056, lng: -69.3364 } }
  ];

  let nearest = cities[0];
  let minDistance = calculateDistance(lat, lng, nearest.coords.lat, nearest.coords.lng).km;

  for (const city of cities.slice(1)) {
    const distance = calculateDistance(lat, lng, city.coords.lat, city.coords.lng).km;
    if (distance < minDistance) {
      minDistance = distance;
      nearest = city;
    }
  }

  return {
    name: nearest.name,
    distance_km: minDistance,
    coordinates: nearest.coords
  };
}
