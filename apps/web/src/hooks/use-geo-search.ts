/**
 * Geospatial search hook for NiceHouse RD
 */

import { useState, useCallback, useRef } from 'react';
import { authFetch } from '@/lib/api/client'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { 
  GeoSearchResponse,
  PropertySearchResult,
  RadiusSearchParams,
  BBoxSearchParams,
  PolygonSearchParams,
  POISearchParams,
  PropertySearchFilters,
  DistanceResult,
  MultiDistanceResult,
  GeocodingResult,
  ReverseGeocodingResult,
  PlaceAutocompleteResult,
  RoutesuggestionResult,
  DominicanProvince,
  DominicanMunicipality,
  PointOfInterest
} from '@/types/geography';

const API_BASE = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1';

interface UseGeoSearchOptions {
  autoSearch?: boolean;
  debounceMs?: number;
  cacheTime?: number;
}

interface GeoSearchState {
  loading: boolean;
  results: PropertySearchResult[];
  total: number;
  hasMore: boolean;
  error?: string;
  searchParams?: any;
  areaInfo?: any;
  poisFound?: PointOfInterest[];
}

export function useGeoSearch(options: UseGeoSearchOptions = {}) {
  const { autoSearch = false, debounceMs = 300, cacheTime = 5 * 60 * 1000 } = options;
  
  const queryClient = useQueryClient();
  const [state, setState] = useState<GeoSearchState>({
    loading: false,
    results: [],
    total: 0,
    hasMore: false
  });
  
  const debounceRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  // Search by radius
  const searchByRadius = useMutation({
    mutationFn: async (params: RadiusSearchParams): Promise<GeoSearchResponse> => {
      const searchParams = new URLSearchParams({
        center_lat: params.center_lat.toString(),
        center_lng: params.center_lng.toString(),
        radius_meters: params.radius_meters.toString(),
        limit: (params.limit || 100).toString(),
        offset: (params.offset || 0).toString()
      });

      // Add filters
      if (params.filters) {
        Object.entries(params.filters).forEach(([key, value]) => {
          if (value !== undefined && value !== null && value !== '') {
            searchParams.append(key, value.toString());
          }
        });
      }

      const response = await authFetch(`${API_BASE}/geo/search/radius?${searchParams}`, {
        method: 'GET',
        headers: { 'Content-Type': 'application/json' }
      });

      if (!response.ok) {
        throw new Error(`Search failed: ${response.statusText}`);
      }

      return response.json();
    },
    onMutate: () => {
      setState(prev => ({ ...prev, loading: true, error: undefined }));
    },
    onSuccess: (data) => {
      setState(prev => ({
        ...prev,
        loading: false,
        results: data.data.properties,
        total: data.data.pagination.total,
        hasMore: data.data.pagination.has_more,
        searchParams: data.data.search_params,
        areaInfo: data.data.area_info,
        poisFound: data.data.pois_found
      }));
    },
    onError: (error: Error) => {
      setState(prev => ({
        ...prev,
        loading: false,
        error: error.message
      }));
    }
  });

  // Search by bounding box
  const searchByBBox = useMutation({
    mutationFn: async (params: BBoxSearchParams): Promise<GeoSearchResponse> => {
      const searchParams = new URLSearchParams({
        north: params.north.toString(),
        south: params.south.toString(),
        east: params.east.toString(),
        west: params.west.toString(),
        limit: (params.limit || 100).toString(),
        offset: (params.offset || 0).toString()
      });

      if (params.filters) {
        Object.entries(params.filters).forEach(([key, value]) => {
          if (value !== undefined && value !== null && value !== '') {
            searchParams.append(key, value.toString());
          }
        });
      }

      const response = await authFetch(`${API_BASE}/geo/search/bbox?${searchParams}`, {
        method: 'GET',
        headers: { 'Content-Type': 'application/json' }
      });

      if (!response.ok) {
        throw new Error(`BBox search failed: ${response.statusText}`);
      }

      return response.json();
    },
    onMutate: () => {
      setState(prev => ({ ...prev, loading: true, error: undefined }));
    },
    onSuccess: (data) => {
      setState(prev => ({
        ...prev,
        loading: false,
        results: data.data.properties,
        total: data.data.pagination.total,
        hasMore: data.data.pagination.has_more,
        searchParams: data.data.search_params
      }));
    },
    onError: (error: Error) => {
      setState(prev => ({
        ...prev,
        loading: false,
        error: error.message
      }));
    }
  });

  // Search by polygon
  const searchByPolygon = useMutation({
    mutationFn: async (params: PolygonSearchParams): Promise<GeoSearchResponse> => {
      const searchParams = new URLSearchParams({
        polygon_wkt: params.polygon_wkt,
        limit: (params.limit || 100).toString(),
        offset: (params.offset || 0).toString()
      });

      if (params.filters) {
        Object.entries(params.filters).forEach(([key, value]) => {
          if (value !== undefined && value !== null && value !== '') {
            searchParams.append(key, value.toString());
          }
        });
      }

      const response = await authFetch(`${API_BASE}/geo/search/polygon?${searchParams}`, {
        method: 'GET',
        headers: { 'Content-Type': 'application/json' }
      });

      if (!response.ok) {
        throw new Error(`Polygon search failed: ${response.statusText}`);
      }

      return response.json();
    },
    onMutate: () => {
      setState(prev => ({ ...prev, loading: true, error: undefined }));
    },
    onSuccess: (data) => {
      setState(prev => ({
        ...prev,
        loading: false,
        results: data.data.properties,
        total: data.data.pagination.total,
        hasMore: data.data.pagination.has_more,
        searchParams: data.data.search_params
      }));
    },
    onError: (error: Error) => {
      setState(prev => ({
        ...prev,
        loading: false,
        error: error.message
      }));
    }
  });

  // Search near POI
  const searchNearPOI = useMutation({
    mutationFn: async (params: POISearchParams): Promise<GeoSearchResponse> => {
      const searchParams = new URLSearchParams({
        poi_category: params.poi_category,
        max_distance_meters: (params.max_distance_meters || 5000).toString(),
        limit: (params.limit || 100).toString(),
        offset: (params.offset || 0).toString()
      });

      if (params.poi_name) {
        searchParams.append('poi_name', params.poi_name);
      }
      
      if (params.center_lat && params.center_lng) {
        searchParams.append('center_lat', params.center_lat.toString());
        searchParams.append('center_lng', params.center_lng.toString());
      }

      if (params.filters) {
        Object.entries(params.filters).forEach(([key, value]) => {
          if (value !== undefined && value !== null && value !== '') {
            searchParams.append(key, value.toString());
          }
        });
      }

      const response = await authFetch(`${API_BASE}/geo/search/near-poi?${searchParams}`, {
        method: 'GET',
        headers: { 'Content-Type': 'application/json' }
      });

      if (!response.ok) {
        throw new Error(`POI search failed: ${response.statusText}`);
      }

      return response.json();
    },
    onMutate: () => {
      setState(prev => ({ ...prev, loading: true, error: undefined }));
    },
    onSuccess: (data) => {
      setState(prev => ({
        ...prev,
        loading: false,
        results: data.data.properties,
        total: data.data.pagination.total,
        hasMore: data.data.pagination.has_more,
        searchParams: data.data.search_params,
        poisFound: data.data.pois_found
      }));
    },
    onError: (error: Error) => {
      setState(prev => ({
        ...prev,
        loading: false,
        error: error.message
      }));
    }
  });

  // Debounced search functions
  const debouncedSearchByRadius = useCallback((params: RadiusSearchParams) => {
    if (debounceRef.current) {
      clearTimeout(debounceRef.current);
    }
    
    debounceRef.current = setTimeout(() => {
      searchByRadius.mutate(params);
    }, debounceMs);
  }, [searchByRadius, debounceMs]);

  const debouncedSearchByBBox = useCallback((params: BBoxSearchParams) => {
    if (debounceRef.current) {
      clearTimeout(debounceRef.current);
    }
    
    debounceRef.current = setTimeout(() => {
      searchByBBox.mutate(params);
    }, debounceMs);
  }, [searchByBBox, debounceMs]);

  // Load more results (pagination)
  const loadMore = useCallback(() => {
    if (!state.hasMore || state.loading) return;
    
    const currentOffset = state.results.length;
    
    if (state.searchParams) {
      const params = { ...state.searchParams, offset: currentOffset };
      
      // Determine search type and execute
      if (params.center_lat && params.center_lng && params.radius_meters) {
        searchByRadius.mutate(params);
      } else if (params.north && params.south && params.east && params.west) {
        searchByBBox.mutate(params);
      } else if (params.polygon_wkt) {
        searchByPolygon.mutate(params);
      } else if (params.poi_category) {
        searchNearPOI.mutate(params);
      }
    }
  }, [state, searchByRadius, searchByBBox, searchByPolygon, searchNearPOI]);

  // Clear search results
  const clearResults = useCallback(() => {
    setState({
      loading: false,
      results: [],
      total: 0,
      hasMore: false,
      error: undefined
    });
    
    if (debounceRef.current) {
      clearTimeout(debounceRef.current);
    }
  }, []);

  // Retry last search
  const retrySearch = useCallback(() => {
    if (state.searchParams) {
      const params = { ...state.searchParams, offset: 0 };
      
      if (params.center_lat && params.center_lng && params.radius_meters) {
        searchByRadius.mutate(params);
      } else if (params.north && params.south && params.east && params.west) {
        searchByBBox.mutate(params);
      } else if (params.polygon_wkt) {
        searchByPolygon.mutate(params);
      } else if (params.poi_category) {
        searchNearPOI.mutate(params);
      }
    }
  }, [state.searchParams, searchByRadius, searchByBBox, searchByPolygon, searchNearPOI]);

  return {
    // State
    ...state,
    
    // Search functions
    searchByRadius: searchByRadius.mutate,
    searchByBBox: searchByBBox.mutate,
    searchByPolygon: searchByPolygon.mutate,
    searchNearPOI: searchNearPOI.mutate,
    
    // Debounced search functions
    debouncedSearchByRadius,
    debouncedSearchByBBox,
    
    // Utility functions
    loadMore,
    clearResults,
    retrySearch,
    
    // Loading states
    isSearching: searchByRadius.isPending || searchByBBox.isPending || 
                 searchByPolygon.isPending || searchNearPOI.isPending
  };
}

// Distance calculation hook
export function useDistanceCalculation() {
  const calculateDistance = useMutation({
    mutationFn: async ({
      fromLat, fromLng, toLat, toLng, unit = 'kilometers'
    }: {
      fromLat: number;
      fromLng: number;
      toLat: number;
      toLng: number;
      unit?: 'meters' | 'kilometers' | 'miles';
    }): Promise<{ success: boolean; data: DistanceResult }> => {
      const params = new URLSearchParams({
        from_lat: fromLat.toString(),
        from_lng: fromLng.toString(),
        to_lat: toLat.toString(),
        to_lng: toLng.toString(),
        unit
      });

      const response = await authFetch(`${API_BASE}/geo/distance?${params}`);
      
      if (!response.ok) {
        throw new Error(`Distance calculation failed: ${response.statusText}`);
      }

      return response.json();
    }
  });

  const calculateDistancesToCities = useMutation({
    mutationFn: async ({
      fromLat, fromLng, unit = 'kilometers'
    }: {
      fromLat: number;
      fromLng: number;
      unit?: 'meters' | 'kilometers' | 'miles';
    }): Promise<{ success: boolean; data: MultiDistanceResult }> => {
      const params = new URLSearchParams({
        from_lat: fromLat.toString(),
        from_lng: fromLng.toString(),
        unit
      });

      const response = await authFetch(`${API_BASE}/geo/distance/major-cities?${params}`);
      
      if (!response.ok) {
        throw new Error(`Distance calculation failed: ${response.statusText}`);
      }

      return response.json();
    }
  });

  const calculateDistancesToAirports = useMutation({
    mutationFn: async ({
      fromLat, fromLng, unit = 'kilometers'
    }: {
      fromLat: number;
      fromLng: number;
      unit?: 'meters' | 'kilometers' | 'miles';
    }): Promise<{ success: boolean; data: MultiDistanceResult }> => {
      const params = new URLSearchParams({
        from_lat: fromLat.toString(),
        from_lng: fromLng.toString(),
        unit
      });

      const response = await authFetch(`${API_BASE}/geo/distance/airports?${params}`);
      
      if (!response.ok) {
        throw new Error(`Distance calculation failed: ${response.statusText}`);
      }

      return response.json();
    }
  });

  return {
    calculateDistance: calculateDistance.mutate,
    calculateDistancesToCities: calculateDistancesToCities.mutate,
    calculateDistancesToAirports: calculateDistancesToAirports.mutate,
    
    isCalculating: calculateDistance.isPending || 
                  calculateDistancesToCities.isPending || 
                  calculateDistancesToAirports.isPending,
    
    distanceResult: calculateDistance.data,
    citiesResult: calculateDistancesToCities.data,
    airportsResult: calculateDistancesToAirports.data,
    
    error: calculateDistance.error || 
           calculateDistancesToCities.error || 
           calculateDistancesToAirports.error
  };
}

// Geocoding hook
export function useGeocoding() {
  const geocodeAddress = useMutation({
    mutationFn: async ({
      address, city, province
    }: {
      address: string;
      city?: string;
      province?: string;
    }): Promise<{
      success: boolean;
      data?: { results: GeocodingResult[] };
      message?: string;
    }> => {
      const params = new URLSearchParams({ address });
      if (city) params.append('city', city);
      if (province) params.append('province', province);

      const response = await authFetch(`${API_BASE}/geo/geocode?${params}`);
      
      if (!response.ok) {
        throw new Error(`Geocoding failed: ${response.statusText}`);
      }

      return response.json();
    }
  });

  const reverseGeocode = useMutation({
    mutationFn: async ({
      lat, lng
    }: {
      lat: number;
      lng: number;
    }): Promise<{ success: boolean; data: ReverseGeocodingResult }> => {
      const params = new URLSearchParams({
        lat: lat.toString(),
        lng: lng.toString()
      });

      const response = await authFetch(`${API_BASE}/geo/reverse-geocode?${params}`);
      
      if (!response.ok) {
        throw new Error(`Reverse geocoding failed: ${response.statusText}`);
      }

      return response.json();
    }
  });

  const autocompletePlace = useMutation({
    mutationFn: async ({
      query, limit = 10
    }: {
      query: string;
      limit?: number;
    }): Promise<{
      success: boolean;
      data: { suggestions: PlaceAutocompleteResult[] };
    }> => {
      const params = new URLSearchParams({
        query,
        limit: limit.toString()
      });

      const response = await authFetch(`${API_BASE}/geo/places/autocomplete?${params}`);
      
      if (!response.ok) {
        throw new Error(`Autocomplete failed: ${response.statusText}`);
      }

      return response.json();
    }
  });

  return {
    geocodeAddress: geocodeAddress.mutate,
    reverseGeocode: reverseGeocode.mutate,
    autocompletePlace: autocompletePlace.mutate,
    
    isGeocoding: geocodeAddress.isPending || 
                reverseGeocode.isPending || 
                autocompletePlace.isPending,
    
    geocodeResult: geocodeAddress.data,
    reverseGeocodeResult: reverseGeocode.data,
    autocompleteResult: autocompletePlace.data,
    
    error: geocodeAddress.error || 
           reverseGeocode.error || 
           autocompletePlace.error
  };
}

// Geography data hook
export function useGeographyData() {
  // Get provinces
  const { data: provinces, isLoading: provincesLoading } = useQuery<DominicanProvince[]>({
    queryKey: ['provinces'],
    queryFn: async () => {
      const response = await authFetch(`${API_BASE}/geo/provinces`);
      if (!response.ok) throw new Error('Failed to fetch provinces');
      const data = await response.json();
      return data.data.provinces;
    },
    staleTime: 24 * 60 * 60 * 1000, // 24 hours
    gcTime: 24 * 60 * 60 * 1000
  });

  // Get municipalities for province
  const getMunicipalities = useCallback(async (provinceId: number): Promise<DominicanMunicipality[]> => {
    const response = await authFetch(`${API_BASE}/geo/municipalities/${provinceId}`);
    if (!response.ok) throw new Error('Failed to fetch municipalities');
    const data = await response.json();
    return data.data.municipalities;
  }, []);

  // Get POI categories
  const { data: poiCategories, isLoading: poiCategoriesLoading } = useQuery<string[]>({
    queryKey: ['poi-categories'],
    queryFn: async (): Promise<string[]> => {
      const response = await authFetch(`${API_BASE}/geo/pois`);
      if (!response.ok) throw new Error('Failed to fetch POI categories');
      const data = await response.json();
      return data.data.categories as string[];
    },
    staleTime: 60 * 60 * 1000, // 1 hour
    gcTime: 60 * 60 * 1000
  });

  // Get featured POIs
  const { data: featuredPOIs, isLoading: featuredPOIsLoading } = useQuery<PointOfInterest[]>({
    queryKey: ['featured-pois'],
    queryFn: async (): Promise<PointOfInterest[]> => {
      const response = await authFetch(`${API_BASE}/geo/pois/featured`);
      if (!response.ok) throw new Error('Failed to fetch featured POIs');
      const data = await response.json();
      return Object.values(data.data.featured_pois_by_category).flat() as PointOfInterest[];
    },
    staleTime: 60 * 60 * 1000, // 1 hour
    gcTime: 60 * 60 * 1000
  });

  return {
    provinces,
    provincesLoading,
    getMunicipalities,
    poiCategories,
    poiCategoriesLoading,
    featuredPOIs,
    featuredPOIsLoading
  };
}
