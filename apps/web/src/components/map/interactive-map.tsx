'use client';

import React, { useCallback, useEffect, useRef, useState } from 'react';
import Map, { 
  MapRef, 
  Marker, 
  NavigationControl, 
  GeolocateControl, 
  ScaleControl,
  Source,
  Layer,
  MapboxEvent
} from 'react-map-gl';
import type { ViewState, MapboxGeoJSONFeature } from 'react-map-gl';
import 'mapbox-gl/dist/mapbox-gl.css';

import { PropertyMarker } from './property-marker';
import { MapControls, MapFilters } from './map-controls';
import { RealTimePropertyLayer } from './real-time-property-layer';
import { MapStats } from './map-stats';
import { useMapSearch } from '@/hooks/use-map-search';
import { Property } from '@/types/property';

// Dominican Republic bounds
const DR_BOUNDS = {
  minLat: 17.5,
  maxLat: 19.9,
  minLng: -72.0,
  maxLng: -68.3
};

// Default center (Santo Domingo)
const DEFAULT_CENTER = {
  longitude: -69.9312,
  latitude: 18.4861,
  zoom: 10
};

export interface Bounds {
  north: number;
  south: number;
  east: number;
  west: number;
}

export interface InteractiveMapProps {
  /** Properties to display on the map */
  properties: Property[];
  /** Initial center coordinates [longitude, latitude] */
  center?: [number, number];
  /** Initial zoom level */
  zoom?: number;
  /** Selected property ID */
  selectedPropertyId?: string;
  /** Callback when a property marker is clicked */
  onPropertyClick?: (property: Property) => void;
  /** Callback when map bounds change */
  onBoundsChange?: (bounds: Bounds) => void;
  /** Callback when map is moved */
  onMove?: (viewState: ViewState) => void;
  /** Callback when filters are applied */
  onFilterChange?: (filters: MapFilters) => void;
  /** Show search controls */
  showSearch?: boolean;
  /** Show navigation controls */
  showControls?: boolean;
  /** Map height */
  height?: string | number;
  /** Map width */
  width?: string | number;
  /** Custom map style */
  mapStyle?: string;
  /** Enable clustering for many properties */
  enableClustering?: boolean;
  /** Maximum zoom level */
  maxZoom?: number;
  /** Minimum zoom level */
  minZoom?: number;
  /** Loading state */
  loading?: boolean;
  /** Error state */
  error?: string | null;
  /** Current filter values */
  filters?: MapFilters;
  /** Enable real-time property updates */
  enableRealTimeUpdates?: boolean;
  /** Show map statistics */
  showStats?: boolean;
}

export function InteractiveMap({
  properties = [],
  center,
  zoom = 10,
  selectedPropertyId,
  onPropertyClick,
  onBoundsChange,
  onMove,
  onFilterChange,
  showSearch = true,
  showControls = true,
  height = '100%',
  width = '100%',
  mapStyle = 'mapbox://styles/mapbox/streets-v12',
  enableClustering = true,
  maxZoom = 18,
  minZoom = 8,
  loading = false,
  error = null,
  filters = {},
  enableRealTimeUpdates = true,
  showStats = false
}: InteractiveMapProps) {
  const mapRef = useRef<MapRef>(null);
  const [viewState, setViewState] = useState<ViewState>({
    longitude: center?.[0] || DEFAULT_CENTER.longitude,
    latitude: center?.[1] || DEFAULT_CENTER.latitude,
    zoom: zoom,
    bearing: 0,
    pitch: 0,
    padding: { top: 0, bottom: 0, left: 0, right: 0 }
  });

  const [userLocation, setUserLocation] = useState<[number, number] | null>(null);
  const [isMapLoaded, setIsMapLoaded] = useState(false);
  const [filteredProperties, setFilteredProperties] = useState<Property[]>(properties);
  const [lastUpdateTime, setLastUpdateTime] = useState<number>(Date.now());
  
  const { searchLocation, isSearching } = useMapSearch();

  // Handle map load
  const handleMapLoad = useCallback(() => {
    setIsMapLoaded(true);
    
    // Fit bounds to Dominican Republic if no specific center provided
    if (!center && mapRef.current) {
      mapRef.current.fitBounds([
        [DR_BOUNDS.minLng, DR_BOUNDS.minLat],
        [DR_BOUNDS.maxLng, DR_BOUNDS.maxLat]
      ], {
        padding: 20,
        duration: 1000
      });
    }
  }, [center]);

  // Handle view state change
  const handleMove = useCallback((evt: { viewState: ViewState }) => {
    setViewState(evt.viewState);
    onMove?.(evt.viewState);
    
    // Calculate bounds and notify parent
    if (onBoundsChange && mapRef.current) {
      const map = mapRef.current.getMap();
      const bounds = map.getBounds();
      
      onBoundsChange({
        north: bounds.getNorth(),
        south: bounds.getSouth(),
        east: bounds.getEast(),
        west: bounds.getWest()
      });
    }
  }, [onMove, onBoundsChange]);

  // Handle property marker click
  const handlePropertyClick = useCallback((property: Property) => {
    // Center map on property
    setViewState(prev => ({
      ...prev,
      longitude: property.longitude,
      latitude: property.latitude,
      zoom: Math.max(prev.zoom, 14)
    }));
    
    onPropertyClick?.(property);
  }, [onPropertyClick]);

  // Handle search location
  const handleSearchLocation = useCallback(async (query: string) => {
    try {
      const result = await searchLocation(query);
      if (result) {
        setViewState(prev => ({
          ...prev,
          longitude: result.longitude,
          latitude: result.latitude,
          zoom: 14
        }));
      }
    } catch (error) {
      console.error('Search location error:', error);
    }
  }, [searchLocation]);

  // Get user location
  const handleGeolocate = useCallback((position: GeolocationPosition) => {
    const { longitude, latitude } = position.coords;
    
    // Check if location is within Dominican Republic
    if (
      latitude >= DR_BOUNDS.minLat && latitude <= DR_BOUNDS.maxLat &&
      longitude >= DR_BOUNDS.minLng && longitude <= DR_BOUNDS.maxLng
    ) {
      setUserLocation([longitude, latitude]);
      setViewState(prev => ({
        ...prev,
        longitude,
        latitude,
        zoom: 12
      }));
    }
  }, []);

  // Fit to filtered properties
  const fitToProperties = useCallback(() => {
    if (filteredProperties.length === 0 || !mapRef.current) return;

    const bounds = filteredProperties.reduce(
      (acc, property) => ({
        minLng: Math.min(acc.minLng, property.longitude),
        maxLng: Math.max(acc.maxLng, property.longitude),
        minLat: Math.min(acc.minLat, property.latitude),
        maxLat: Math.max(acc.maxLat, property.latitude)
      }),
      {
        minLng: filteredProperties[0].longitude,
        maxLng: filteredProperties[0].longitude,
        minLat: filteredProperties[0].latitude,
        maxLat: filteredProperties[0].latitude
      }
    );

    mapRef.current.fitBounds([
      [bounds.minLng, bounds.minLat],
      [bounds.maxLng, bounds.maxLat]
    ], {
      padding: 50,
      duration: 1000
    });
  }, [filteredProperties]);

  // Create GeoJSON for clustering with filtered properties
  const propertiesGeoJSON = React.useMemo(() => {
    if (!enableClustering) return null;

    return {
      type: 'FeatureCollection' as const,
      features: filteredProperties.map(property => ({
        type: 'Feature' as const,
        properties: {
          id: property.id,
          price: property.price,
          property_type: property.property_type,
          title: property.title,
          transaction_type: property.transaction_type,
          bedrooms: property.bedrooms,
          bathrooms: property.bathrooms,
          area_m2: property.area_m2
        },
        geometry: {
          type: 'Point' as const,
          coordinates: [property.longitude, property.latitude]
        }
      }))
    };
  }, [filteredProperties, enableClustering, lastUpdateTime]);

  // Cluster layers
  const clusterLayer = {
    id: 'clusters',
    type: 'circle' as const,
    source: 'properties',
    filter: ['has', 'point_count'],
    paint: {
      'circle-color': [
        'step',
        ['get', 'point_count'],
        '#51bbd6',
        100,
        '#f1f075',
        750,
        '#f28cb1'
      ],
      'circle-radius': [
        'step',
        ['get', 'point_count'],
        20,
        100,
        30,
        750,
        40
      ]
    }
  };

  const clusterCountLayer = {
    id: 'cluster-count',
    type: 'symbol' as const,
    source: 'properties',
    filter: ['has', 'point_count'],
    layout: {
      'text-field': '{point_count_abbreviated}',
      'text-font': ['DIN Offc Pro Medium', 'Arial Unicode MS Bold'],
      'text-size': 12
    }
  };

  const unclusteredPointLayer = {
    id: 'unclustered-point',
    type: 'circle' as const,
    source: 'properties',
    filter: ['!', ['has', 'point_count']],
    paint: {
      'circle-color': '#11b4da',
      'circle-radius': 8,
      'circle-stroke-width': 2,
      'circle-stroke-color': '#fff'
    }
  };

  // Handle cluster click
  const handleClusterClick = useCallback((event: MapboxEvent) => {
    const feature = event.features?.[0] as MapboxGeoJSONFeature;
    if (!feature || !mapRef.current) return;

    const clusterId = feature.properties?.cluster_id;
    const map = mapRef.current.getMap();
    const source = map.getSource('properties') as mapboxgl.GeoJSONSource;

    source.getClusterExpansionZoom(clusterId, (err, zoom) => {
      if (err || !feature.geometry || feature.geometry.type !== 'Point') return;

      const [longitude, latitude] = feature.geometry.coordinates;
      setViewState(prev => ({
        ...prev,
        longitude,
        latitude,
        zoom: zoom || prev.zoom + 1
      }));
    });
  }, []);

  // Filter properties based on current filters
  const applyFilters = useCallback((propertiesToFilter: Property[], currentFilters: MapFilters) => {
    let filtered = [...propertiesToFilter];

    // Transaction type filter
    if (currentFilters.transactionType && currentFilters.transactionType !== 'all') {
      filtered = filtered.filter(p => p.transaction_type === currentFilters.transactionType);
    }

    // Property type filter
    if (currentFilters.propertyType && currentFilters.propertyType.length > 0) {
      filtered = filtered.filter(p => currentFilters.propertyType!.includes(p.property_type));
    }

    // Price range filter
    if (currentFilters.priceRange) {
      if (currentFilters.priceRange.min !== undefined) {
        filtered = filtered.filter(p => p.price >= currentFilters.priceRange!.min!);
      }
      if (currentFilters.priceRange.max !== undefined) {
        filtered = filtered.filter(p => p.price <= currentFilters.priceRange!.max!);
      }
    }

    // Bedrooms filter
    if (currentFilters.bedrooms !== undefined) {
      filtered = filtered.filter(p => (p.bedrooms || 0) >= currentFilters.bedrooms!);
    }

    // Bathrooms filter
    if (currentFilters.bathrooms !== undefined) {
      filtered = filtered.filter(p => (p.bathrooms || 0) >= currentFilters.bathrooms!);
    }

    // Area range filter
    if (currentFilters.areaRange) {
      if (currentFilters.areaRange.min !== undefined) {
        filtered = filtered.filter(p => (p.area_m2 || 0) >= currentFilters.areaRange!.min!);
      }
      if (currentFilters.areaRange.max !== undefined) {
        filtered = filtered.filter(p => (p.area_m2 || 0) <= currentFilters.areaRange!.max!);
      }
    }

    return filtered;
  }, []);

  // Handle filter changes with real-time updates
  const handleFilterChange = useCallback((newFilters: MapFilters) => {
    const filtered = applyFilters(properties, newFilters);
    setFilteredProperties(filtered);
    setLastUpdateTime(Date.now());
    onFilterChange?.(newFilters);
  }, [properties, applyFilters, onFilterChange]);

  // Update filtered properties when properties or filters change
  useEffect(() => {
    const filtered = applyFilters(properties, filters);
    setFilteredProperties(filtered);
    
    if (enableRealTimeUpdates) {
      setLastUpdateTime(Date.now());
    }
  }, [properties, filters, applyFilters, enableRealTimeUpdates]);

  // Update view state when center prop changes
  useEffect(() => {
    if (center) {
      setViewState(prev => ({
        ...prev,
        longitude: center[0],
        latitude: center[1]
      }));
    }
  }, [center]);

  if (error) {
    return (
      <div 
        className="flex items-center justify-center bg-gray-100 rounded-lg"
        style={{ height, width }}
      >
        <div className="text-center p-4">
          <p className="text-red-600 font-medium">Error loading map</p>
          <p className="text-gray-600 text-sm mt-1">{error}</p>
        </div>
      </div>
    );
  }

  return (
    <div className="relative" style={{ height, width }}>
      {loading && (
        <div className="absolute inset-0 bg-white bg-opacity-75 flex items-center justify-center z-10">
          <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600"></div>
        </div>
      )}

      <Map
        ref={mapRef}
        {...viewState}
        onMove={handleMove}
        onLoad={handleMapLoad}
        mapStyle={mapStyle}
        mapboxAccessToken={process.env.NEXT_PUBLIC_MAPBOX_ACCESS_TOKEN}
        maxZoom={maxZoom}
        minZoom={minZoom}
        style={{ width: '100%', height: '100%' }}
        interactiveLayerIds={enableClustering ? ['clusters', 'unclustered-point'] : []}
        onClick={enableClustering ? handleClusterClick : undefined}
      >
        {/* Navigation Controls */}
        {showControls && (
          <>
            <NavigationControl position="top-right" />
            <GeolocateControl
              position="top-right"
              positionOptions={{ enableHighAccuracy: true }}
              trackUserLocation={true}
              onGeolocate={handleGeolocate}
            />
            <ScaleControl position="bottom-left" />
          </>
        )}

        {/* Search Controls */}
        {showSearch && (
          <MapControls
            onSearch={handleSearchLocation}
            onFitToProperties={fitToProperties}
            onFilterChange={handleFilterChange}
            isSearching={isSearching}
            propertiesCount={filteredProperties.length}
            showFilters={true}
            filters={filters}
          />
        )}

        {/* Map Statistics */}
        {showStats && (
          <div className="absolute bottom-4 left-4 z-10 max-w-xs">
            <MapStats
              properties={filteredProperties}
              showDetailed={false}
              compact={true}
            />
          </div>
        )}

        {/* User Location Marker */}
        {userLocation && (
          <Marker
            longitude={userLocation[0]}
            latitude={userLocation[1]}
            anchor="center"
          >
            <div className="w-4 h-4 bg-blue-600 rounded-full border-2 border-white shadow-lg animate-pulse" />
          </Marker>
        )}

        {/* Real-time Property Layer */}
        {enableClustering && isMapLoaded && (
          <RealTimePropertyLayer
            properties={filteredProperties}
            enableRealTime={enableRealTimeUpdates}
            updateInterval={30000}
            propertyFilter={(property) => {
              // Apply any additional filtering logic here
              return true;
            }}
            clustering={{
              enabled: true,
              maxZoom: 14,
              radius: 50
            }}
            onPropertiesUpdate={(updatedProperties) => {
              // Handle property updates if needed
              console.log('Properties updated:', updatedProperties.length);
            }}
          />
        )}

        {/* Individual Property Markers (when clustering disabled) */}
        {!enableClustering && filteredProperties.map(property => (
          <PropertyMarker
            key={`${property.id}-${lastUpdateTime}`}
            property={property}
            isSelected={property.id === selectedPropertyId}
            onClick={handlePropertyClick}
            theme="dominican"
          />
        ))}
      </Map>
    </div>
  );
}
