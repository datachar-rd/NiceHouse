/**
 * Map Components for NiceHouse RD
 * Interactive map components with Dominican Republic specific features
 */

export { InteractiveMap } from './interactive-map';
export type { InteractiveMapProps, Bounds } from './interactive-map';

export { PropertyMarker, ClusterMarker } from './property-marker';
export type { PropertyMarkerProps } from './property-marker';

export { MapControls } from './map-controls';
export type { MapControlsProps, MapFilters } from './map-controls';

export { GeoSearch } from './geo-search';
export type { GeoSearchProps } from './geo-search';

export { RealTimePropertyLayer, useRealTimeProperties } from './real-time-property-layer';
export type { RealTimePropertyLayerProps } from './real-time-property-layer';

export { MapStats, useMapStats } from './map-stats';
export type { MapStatsProps } from './map-stats';

export { MapDemo } from './map-demo';

// Re-export map-related hooks
export {
  useMapSearch,
  useRouteCalculation,
  usePlaceSearch,
  useGeocode,
  useReverseGeocode,
  useRoute,
  usePlaces
} from '@/hooks/use-map-search';
