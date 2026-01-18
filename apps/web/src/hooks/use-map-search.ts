'use client';

import { useState, useCallback } from 'react';
import { useQuery } from '@tanstack/react-query';
import { authFetch } from '@/lib/api/client'

interface GeocodeResult {
  address: string;
  latitude: number;
  longitude: number;
  confidence: number;
  place_id?: string;
  country: string;
  region?: string;
  municipality?: string;
  postal_code?: string;
  street_number?: string;
  street_name?: string;
}

interface RouteResult {
  distance_km: number;
  duration_minutes: number;
  geometry: number[][];
  summary: string;
  legs: Array<{
    distance_km: number;
    duration_minutes: number;
    start_position: number[];
    end_position: number[];
  }>;
}

interface PlaceSearchResult {
  name: string;
  latitude: number;
  longitude: number;
  category: string;
  address?: string;
  distance_km?: number;
}

// API client for maps endpoints
class MapsApiClient {
  private baseUrl: string;

  constructor() {
    // Use api base (ends with /api/v1)
    this.baseUrl = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1';
  }

  private async request<T>(endpoint: string, options?: RequestInit): Promise<T> {
    const response = await authFetch(`${this.baseUrl}/maps${endpoint}`, {
      headers: { 'Content-Type': 'application/json', ...(options?.headers || {}) },
      ...options,
    });

    if (!response.ok) {
      const error = await response.json().catch(() => ({ message: 'Network error' }));
      throw new Error(error.message || `HTTP ${response.status}`);
    }

    return response.json();
  }

  async geocode(address: string, biasLat?: number, biasLng?: number): Promise<GeocodeResult> {
    const params = new URLSearchParams({ address });
    if (biasLat !== undefined && biasLng !== undefined) {
      params.append('bias_lat', biasLat.toString());
      params.append('bias_lng', biasLng.toString());
    }

    return this.request<GeocodeResult>(`/geocode?${params}`);
  }

  async reverseGeocode(lat: number, lng: number): Promise<GeocodeResult> {
    const params = new URLSearchParams({
      lat: lat.toString(),
      lng: lng.toString(),
    });

    return this.request<GeocodeResult>(`/reverse-geocode?${params}`);
  }

  async calculateRoute(
    originLat: number,
    originLng: number,
    destLat: number,
    destLng: number,
    travelMode: string = 'Car'
  ): Promise<RouteResult> {
    const params = new URLSearchParams({
      origin_lat: originLat.toString(),
      origin_lng: originLng.toString(),
      dest_lat: destLat.toString(),
      dest_lng: destLng.toString(),
      travel_mode: travelMode,
    });

    return this.request<RouteResult>(`/route?${params}`);
  }

  async searchPlaces(
    query: string,
    lat: number,
    lng: number,
    radius: number = 10,
    limit: number = 20
  ): Promise<PlaceSearchResult[]> {
    const params = new URLSearchParams({
      query,
      lat: lat.toString(),
      lng: lng.toString(),
      radius: radius.toString(),
      limit: limit.toString(),
    });

    return this.request<PlaceSearchResult[]>(`/places/search?${params}`);
  }
}

const mapsApi = new MapsApiClient();

// Hook for map search functionality
export function useMapSearch() {
  const [isSearching, setIsSearching] = useState(false);
  const [searchError, setSearchError] = useState<string | null>(null);

  const searchLocation = useCallback(async (query: string, biasPosition?: [number, number]) => {
    if (!query.trim()) return null;

    setIsSearching(true);
    setSearchError(null);

    try {
      const result = await mapsApi.geocode(
        query,
        biasPosition?.[0],
        biasPosition?.[1]
      );
      return result;
    } catch (error) {
      const errorMessage = error instanceof Error ? error.message : 'Search failed';
      setSearchError(errorMessage);
      throw error;
    } finally {
      setIsSearching(false);
    }
  }, []);

  const reverseGeocode = useCallback(async (lat: number, lng: number) => {
    setIsSearching(true);
    setSearchError(null);

    try {
      const result = await mapsApi.reverseGeocode(lat, lng);
      return result;
    } catch (error) {
      const errorMessage = error instanceof Error ? error.message : 'Reverse geocoding failed';
      setSearchError(errorMessage);
      throw error;
    } finally {
      setIsSearching(false);
    }
  }, []);

  return {
    searchLocation,
    reverseGeocode,
    isSearching,
    searchError,
    clearError: () => setSearchError(null),
  };
}

// Hook for route calculation
export function useRouteCalculation() {
  const [isCalculating, setIsCalculating] = useState(false);
  const [routeError, setRouteError] = useState<string | null>(null);

  const calculateRoute = useCallback(async (
    origin: [number, number],
    destination: [number, number],
    travelMode: string = 'Car'
  ) => {
    setIsCalculating(true);
    setRouteError(null);

    try {
      const result = await mapsApi.calculateRoute(
        origin[0],
        origin[1],
        destination[0],
        destination[1],
        travelMode
      );
      return result;
    } catch (error) {
      const errorMessage = error instanceof Error ? error.message : 'Route calculation failed';
      setRouteError(errorMessage);
      throw error;
    } finally {
      setIsCalculating(false);
    }
  }, []);

  return {
    calculateRoute,
    isCalculating,
    routeError,
    clearError: () => setRouteError(null),
  };
}

// Hook for place search
export function usePlaceSearch() {
  const [isSearching, setIsSearching] = useState(false);
  const [searchError, setSearchError] = useState<string | null>(null);

  const searchPlaces = useCallback(async (
    query: string,
    position: [number, number],
    radius: number = 10,
    limit: number = 20
  ) => {
    if (!query.trim()) return [];

    setIsSearching(true);
    setSearchError(null);

    try {
      const results = await mapsApi.searchPlaces(
        query,
        position[0],
        position[1],
        radius,
        limit
      );
      return results;
    } catch (error) {
      const errorMessage = error instanceof Error ? error.message : 'Place search failed';
      setSearchError(errorMessage);
      throw error;
    } finally {
      setIsSearching(false);
    }
  }, []);

  return {
    searchPlaces,
    isSearching,
    searchError,
    clearError: () => setSearchError(null),
  };
}

// Hook for cached geocoding with React Query
export function useGeocode(address: string, enabled: boolean = true) {
  return useQuery({
    queryKey: ['geocode', address],
    queryFn: () => mapsApi.geocode(address),
    enabled: enabled && !!address.trim(),
    staleTime: 1000 * 60 * 60, // 1 hour
    gcTime: 1000 * 60 * 60 * 24, // 24 hours
    retry: 2,
  });
}

// Hook for cached reverse geocoding with React Query
export function useReverseGeocode(lat: number, lng: number, enabled: boolean = true) {
  return useQuery({
    queryKey: ['reverse-geocode', lat, lng],
    queryFn: () => mapsApi.reverseGeocode(lat, lng),
    enabled: enabled && lat !== 0 && lng !== 0,
    staleTime: 1000 * 60 * 60, // 1 hour
    gcTime: 1000 * 60 * 60 * 24, // 24 hours
    retry: 2,
  });
}

// Hook for cached route calculation with React Query
export function useRoute(
  origin: [number, number] | null,
  destination: [number, number] | null,
  travelMode: string = 'Car',
  enabled: boolean = true
) {
  return useQuery({
    queryKey: ['route', origin, destination, travelMode],
    queryFn: () => {
      if (!origin || !destination) throw new Error('Origin and destination required');
      return mapsApi.calculateRoute(origin[0], origin[1], destination[0], destination[1], travelMode);
    },
    enabled: enabled && !!origin && !!destination,
    staleTime: 1000 * 60 * 30, // 30 minutes
    gcTime: 1000 * 60 * 60, // 1 hour
    retry: 2,
  });
}

// Hook for cached place search with React Query
export function usePlaces(
  query: string,
  position: [number, number] | null,
  radius: number = 10,
  limit: number = 20,
  enabled: boolean = true
) {
  return useQuery({
    queryKey: ['places', query, position, radius, limit],
    queryFn: () => {
      if (!position) throw new Error('Position required');
      return mapsApi.searchPlaces(query, position[0], position[1], radius, limit);
    },
    enabled: enabled && !!query.trim() && !!position,
    staleTime: 1000 * 60 * 60, // 1 hour
    gcTime: 1000 * 60 * 60 * 24, // 24 hours
    retry: 2,
  });
}
