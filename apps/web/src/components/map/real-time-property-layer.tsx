'use client';

import React, { useEffect, useState, useCallback } from 'react';
import { Source, Layer } from 'react-map-gl';
import { Property } from '@/types/property';

export interface RealTimePropertyLayerProps {
  /** Properties to display */
  properties: Property[];
  /** Enable real-time updates */
  enableRealTime?: boolean;
  /** Update interval in milliseconds */
  updateInterval?: number;
  /** Callback when properties are updated */
  onPropertiesUpdate?: (properties: Property[]) => void;
  /** Filter function for properties */
  propertyFilter?: (property: Property) => boolean;
  /** Clustering configuration */
  clustering?: {
    enabled: boolean;
    maxZoom?: number;
    radius?: number;
  };
}

export function RealTimePropertyLayer({
  properties,
  enableRealTime = true,
  updateInterval = 30000, // 30 seconds
  onPropertiesUpdate,
  propertyFilter,
  clustering = { enabled: true, maxZoom: 14, radius: 50 }
}: RealTimePropertyLayerProps) {
  const [lastUpdate, setLastUpdate] = useState<number>(Date.now());
  const [filteredProperties, setFilteredProperties] = useState<Property[]>(properties);

  // Filter properties based on the provided filter function
  const applyPropertyFilter = useCallback((props: Property[]) => {
    if (!propertyFilter) return props;
    return props.filter(propertyFilter);
  }, [propertyFilter]);

  // Update filtered properties when properties or filter changes
  useEffect(() => {
    const filtered = applyPropertyFilter(properties);
    setFilteredProperties(filtered);
    setLastUpdate(Date.now());
  }, [properties, applyPropertyFilter]);

  // Set up real-time updates
  useEffect(() => {
    if (!enableRealTime) return;

    const interval = setInterval(() => {
      // Simulate real-time property updates
      // In a real application, this would fetch from an API or WebSocket
      const updatedProperties = applyPropertyFilter(properties);
      
      // Check if properties have actually changed
      const hasChanges = updatedProperties.length !== filteredProperties.length ||
        updatedProperties.some((prop, index) => 
          !filteredProperties[index] || prop.id !== filteredProperties[index].id
        );

      if (hasChanges) {
        setFilteredProperties(updatedProperties);
        setLastUpdate(Date.now());
        onPropertiesUpdate?.(updatedProperties);
      }
    }, updateInterval);

    return () => clearInterval(interval);
  }, [enableRealTime, updateInterval, properties, filteredProperties, applyPropertyFilter, onPropertiesUpdate]);

  // Create GeoJSON data for properties
  const propertiesGeoJSON = React.useMemo(() => {
    return {
      type: 'FeatureCollection' as const,
      features: filteredProperties.map(property => ({
        type: 'Feature' as const,
        properties: {
          id: property.id,
          title: property.title,
          price: property.price,
          currency: property.currency || 'DOP',
          property_type: property.property_type,
          transaction_type: property.transaction_type,
          bedrooms: property.bedrooms || 0,
          bathrooms: property.bathrooms || 0,
          area_m2: property.area_m2 || 0,
          is_featured: property.is_featured || false,
          municipality: property.municipality || '',
          address: property.address || '',
          // Add timestamp for real-time updates
          last_updated: lastUpdate
        },
        geometry: {
          type: 'Point' as const,
          coordinates: [property.longitude, property.latitude]
        }
      }))
    };
  }, [filteredProperties, lastUpdate]);

  // Mapbox layer styles for different property types
  const propertyTypeColors = {
    casa: '#10b981', // green
    apartamento: '#3b82f6', // blue
    villa: '#06b6d4', // cyan
    penthouse: '#8b5cf6', // purple
    duplex: '#f59e0b', // amber
    estudio: '#ef4444', // red
    local_comercial: '#6366f1', // indigo
    oficina: '#84cc16', // lime
    terreno: '#f97316' // orange
  };

  // Create dynamic paint expression for property markers
  const markerPaint = {
    'circle-radius': [
      'case',
      ['get', 'is_featured'], 12, // Featured properties are larger
      ['>', ['get', 'price'], 10000000], 10, // Expensive properties
      ['>', ['get', 'price'], 5000000], 8,
      6 // Default size
    ],
    'circle-color': [
      'case',
      ['==', ['get', 'property_type'], 'casa'], propertyTypeColors.casa,
      ['==', ['get', 'property_type'], 'apartamento'], propertyTypeColors.apartamento,
      ['==', ['get', 'property_type'], 'villa'], propertyTypeColors.villa,
      ['==', ['get', 'property_type'], 'penthouse'], propertyTypeColors.penthouse,
      ['==', ['get', 'property_type'], 'duplex'], propertyTypeColors.duplex,
      ['==', ['get', 'property_type'], 'estudio'], propertyTypeColors.estudio,
      ['==', ['get', 'property_type'], 'local_comercial'], propertyTypeColors.local_comercial,
      ['==', ['get', 'property_type'], 'oficina'], propertyTypeColors.oficina,
      ['==', ['get', 'property_type'], 'terreno'], propertyTypeColors.terreno,
      '#6b7280' // Default gray
    ],
    'circle-stroke-width': [
      'case',
      ['get', 'is_featured'], 3, // Featured properties have thicker border
      2
    ],
    'circle-stroke-color': '#ffffff',
    'circle-opacity': [
      'case',
      ['==', ['get', 'transaction_type'], 'venta'], 0.8,
      0.6 // Rental properties are slightly more transparent
    ]
  };

  // Cluster layers (when clustering is enabled)
  const clusterLayer = {
    id: 'clusters',
    type: 'circle' as const,
    source: 'properties',
    filter: ['has', 'point_count'],
    paint: {
      'circle-color': [
        'step',
        ['get', 'point_count'],
        '#51bbd6', // Light blue for small clusters
        100,
        '#f1f075', // Yellow for medium clusters
        750,
        '#f28cb1' // Pink for large clusters
      ],
      'circle-radius': [
        'step',
        ['get', 'point_count'],
        20, // Small clusters
        100,
        30, // Medium clusters
        750,
        40 // Large clusters
      ],
      'circle-stroke-width': 2,
      'circle-stroke-color': '#ffffff'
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
    },
    paint: {
      'text-color': '#ffffff'
    }
  };

  const unclusteredPointLayer = {
    id: 'unclustered-point',
    type: 'circle' as const,
    source: 'properties',
    filter: ['!', ['has', 'point_count']],
    paint: markerPaint
  };

  // Price labels for individual properties
  const priceLabelsLayer = {
    id: 'property-prices',
    type: 'symbol' as const,
    source: 'properties',
    filter: ['!', ['has', 'point_count']],
    layout: {
      'text-field': [
        'case',
        ['==', ['get', 'currency'], 'USD'], 
        ['concat', 'US$', ['number-format', ['get', 'price'], { 'min-fraction-digits': 0, 'max-fraction-digits': 0 }]],
        ['concat', 'RD$', ['number-format', ['get', 'price'], { 'min-fraction-digits': 0, 'max-fraction-digits': 0 }]]
      ],
      'text-font': ['DIN Offc Pro Medium', 'Arial Unicode MS Bold'],
      'text-size': 10,
      'text-offset': [0, -2],
      'text-anchor': 'bottom'
    },
    paint: {
      'text-color': '#1f2937',
      'text-halo-color': '#ffffff',
      'text-halo-width': 1
    }
  };

  if (filteredProperties.length === 0) {
    return null;
  }

  return (
    <Source
      id="properties"
      type="geojson"
      data={propertiesGeoJSON}
      cluster={clustering.enabled}
      clusterMaxZoom={clustering.maxZoom}
      clusterRadius={clustering.radius}
    >
      {clustering.enabled ? (
        <>
          <Layer {...clusterLayer} />
          <Layer {...clusterCountLayer} />
          <Layer {...unclusteredPointLayer} />
          <Layer {...priceLabelsLayer} />
        </>
      ) : (
        <>
          <Layer {...unclusteredPointLayer} />
          <Layer {...priceLabelsLayer} />
        </>
      )}
    </Source>
  );
}

// Hook for managing real-time property updates
export function useRealTimeProperties(
  initialProperties: Property[],
  options: {
    enableRealTime?: boolean;
    updateInterval?: number;
    apiEndpoint?: string;
  } = {}
) {
  const [properties, setProperties] = useState<Property[]>(initialProperties);
  const [isUpdating, setIsUpdating] = useState(false);
  const [lastUpdate, setLastUpdate] = useState<Date>(new Date());

  const {
    enableRealTime = true,
    updateInterval = 30000,
    apiEndpoint = '/api/properties'
  } = options;

  // Fetch updated properties from API
  const fetchUpdatedProperties = useCallback(async () => {
    if (!enableRealTime) return;

    setIsUpdating(true);
    try {
      // In a real application, this would make an API call
      // For now, we'll simulate updates
      const response = await fetch(`${apiEndpoint}?updated_since=${lastUpdate.toISOString()}`);
      
      if (response.ok) {
        const updatedData = await response.json();
        if (updatedData.properties && updatedData.properties.length > 0) {
          setProperties(prev => {
            // Merge updated properties with existing ones
            const propertyMap = new Map(prev.map(p => [p.id, p]));
            updatedData.properties.forEach((prop: Property) => {
              propertyMap.set(prop.id, prop);
            });
            return Array.from(propertyMap.values());
          });
          setLastUpdate(new Date());
        }
      }
    } catch (error) {
      console.error('Failed to fetch property updates:', error);
    } finally {
      setIsUpdating(false);
    }
  }, [enableRealTime, apiEndpoint, lastUpdate]);

  // Set up periodic updates
  useEffect(() => {
    if (!enableRealTime) return;

    const interval = setInterval(fetchUpdatedProperties, updateInterval);
    return () => clearInterval(interval);
  }, [enableRealTime, updateInterval, fetchUpdatedProperties]);

  // Update properties when initial properties change
  useEffect(() => {
    setProperties(initialProperties);
  }, [initialProperties]);

  return {
    properties,
    isUpdating,
    lastUpdate,
    refreshProperties: fetchUpdatedProperties
  };
}
