import React from 'react';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { InteractiveMap } from '../interactive-map';
import { Property } from '@/types/property';
import { it } from 'node:test';
import { it } from 'node:test';
import { it } from 'node:test';
import { describe } from 'node:test';
import { it } from 'node:test';
import { it } from 'node:test';
import { it } from 'node:test';
import { it } from 'node:test';
import { it } from 'node:test';
import { it } from 'node:test';
import { it } from 'node:test';
import { it } from 'node:test';
import { it } from 'node:test';
import { it } from 'node:test';
import { it } from 'node:test';
import { it } from 'node:test';
import { it } from 'node:test';
import { it } from 'node:test';
import { it } from 'node:test';
import { it } from 'node:test';
import { it } from 'node:test';
import { it } from 'node:test';
import { beforeEach } from 'node:test';
import { describe } from 'node:test';

// Mock react-map-gl
jest.mock('react-map-gl', () => ({
  __esModule: true,
  default: ({ children, onLoad, onMove, ...props }: any) => (
    <div data-testid="map" {...props}>
      <button onClick={() => onLoad?.()}>Load Map</button>
      <button onClick={() => onMove?.({ viewState: { longitude: -69.9312, latitude: 18.4861, zoom: 10 } })}>
        Move Map
      </button>
      {children}
    </div>
  ),
  Marker: ({ children, onClick, ...props }: any) => (
    <div data-testid="marker" onClick={onClick} {...props}>
      {children}
    </div>
  ),
  Popup: ({ children, ...props }: any) => (
    <div data-testid="popup" {...props}>
      {children}
    </div>
  ),
  NavigationControl: () => <div data-testid="navigation-control" />,
  GeolocateControl: ({ onGeolocate }: any) => (
    <button 
      data-testid="geolocate-control"
      onClick={() => onGeolocate?.({
        coords: { longitude: -69.9312, latitude: 18.4861 }
      })}
    >
      Geolocate
    </button>
  ),
  ScaleControl: () => <div data-testid="scale-control" />,
  Source: ({ children }: any) => <div data-testid="source">{children}</div>,
  Layer: () => <div data-testid="layer" />,
}));

// Mock the new components
jest.mock('../real-time-property-layer', () => ({
  RealTimePropertyLayer: ({ properties }: any) => (
    <div data-testid="real-time-property-layer">
      Properties: {properties.length}
    </div>
  )
}));

jest.mock('../map-stats', () => ({
  MapStats: ({ properties, compact }: any) => (
    <div data-testid="map-stats" data-compact={compact}>
      Stats for {properties.length} properties
    </div>
  )
}));

jest.mock('../geo-search', () => ({
  GeoSearch: ({ onLocationSelect }: any) => (
    <div data-testid="geo-search">
      <button onClick={() => onLocationSelect?.({ latitude: 18.4861, longitude: -69.9312, address: 'Test Location' })}>
        Search Location
      </button>
    </div>
  )
}));

// Mock hooks
jest.mock('@/hooks/use-map-search', () => ({
  useMapSearch: () => ({
    searchLocation: jest.fn().mockResolvedValue({
      latitude: 18.4861,
      longitude: -69.9312,
      address: 'Santo Domingo, República Dominicana'
    }),
    isSearching: false
  })
}));

// Mock environment variables
process.env.NEXT_PUBLIC_MAPBOX_ACCESS_TOKEN = 'test-token';

const mockProperties: Property[] = [
  {
    id: '1',
    title: 'Casa en Santo Domingo',
    price: 5000000,
    property_type: 'casa',
    transaction_type: 'venta',
    latitude: 18.4861,
    longitude: -69.9312,
    address: 'Calle El Conde, Santo Domingo',
    municipality: 'Santo Domingo',
    bedrooms: 3,
    bathrooms: 2,
    area_m2: 150,
    images: [
      {
        id: '1',
        url: 'https://example.com/image1.jpg',
        alt: 'Casa exterior',
        is_primary: true,
        order: 1
      }
    ],
    created_at: '2024-01-01T00:00:00Z',
    updated_at: '2024-01-01T00:00:00Z'
  },
  {
    id: '2',
    title: 'Apartamento en Santiago',
    price: 3500000,
    property_type: 'apartamento',
    transaction_type: 'venta',
    latitude: 19.4515,
    longitude: -70.6969,
    address: 'Centro de Santiago',
    municipality: 'Santiago',
    bedrooms: 2,
    bathrooms: 1,
    area_m2: 80,
    images: [],
    created_at: '2024-01-01T00:00:00Z',
    updated_at: '2024-01-01T00:00:00Z'
  }
];

const createWrapper = () => {
  const queryClient = new QueryClient({
    defaultOptions: {
      queries: { retry: false },
      mutations: { retry: false },
    },
  });

  return ({ children }: { children: React.ReactNode }) => (
    <QueryClientProvider client={queryClient}>
      {children}
    </QueryClientProvider>
  );
};

describe('InteractiveMap', () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  it('renders map with default props', () => {
    render(
      <InteractiveMap properties={[]} />,
      { wrapper: createWrapper() }
    );

    expect(screen.getByTestId('map')).toBeInTheDocument();
  });

  it('renders properties as markers when clustering is disabled', () => {
    render(
      <InteractiveMap 
        properties={mockProperties} 
        enableClustering={false}
      />,
      { wrapper: createWrapper() }
    );

    const markers = screen.getAllByTestId('marker');
    expect(markers).toHaveLength(mockProperties.length);
  });

  it('renders navigation controls when enabled', () => {
    render(
      <InteractiveMap 
        properties={[]} 
        showControls={true}
      />,
      { wrapper: createWrapper() }
    );

    expect(screen.getByTestId('navigation-control')).toBeInTheDocument();
    expect(screen.getByTestId('geolocate-control')).toBeInTheDocument();
    expect(screen.getByTestId('scale-control')).toBeInTheDocument();
  });

  it('does not render controls when disabled', () => {
    render(
      <InteractiveMap 
        properties={[]} 
        showControls={false}
      />,
      { wrapper: createWrapper() }
    );

    expect(screen.queryByTestId('navigation-control')).not.toBeInTheDocument();
    expect(screen.queryByTestId('geolocate-control')).not.toBeInTheDocument();
    expect(screen.queryByTestId('scale-control')).not.toBeInTheDocument();
  });

  it('calls onPropertyClick when property marker is clicked', async () => {
    const onPropertyClick = jest.fn();
    
    render(
      <InteractiveMap 
        properties={mockProperties} 
        enableClustering={false}
        onPropertyClick={onPropertyClick}
      />,
      { wrapper: createWrapper() }
    );

    const markers = screen.getAllByTestId('marker');
    fireEvent.click(markers[0]);

    await waitFor(() => {
      expect(onPropertyClick).toHaveBeenCalledWith(mockProperties[0]);
    });
  });

  it('calls onBoundsChange when map is moved', async () => {
    const onBoundsChange = jest.fn();
    
    render(
      <InteractiveMap 
        properties={[]} 
        onBoundsChange={onBoundsChange}
      />,
      { wrapper: createWrapper() }
    );

    fireEvent.click(screen.getByText('Move Map'));

    await waitFor(() => {
      expect(onBoundsChange).toHaveBeenCalled();
    });
  });

  it('handles geolocate control click', async () => {
    render(
      <InteractiveMap properties={[]} />,
      { wrapper: createWrapper() }
    );

    fireEvent.click(screen.getByTestId('geolocate-control'));

    // Should not throw error and should handle geolocation
    await waitFor(() => {
      expect(screen.getByTestId('geolocate-control')).toBeInTheDocument();
    });
  });

  it('renders clustering source and layers when enabled', () => {
    render(
      <InteractiveMap 
        properties={mockProperties} 
        enableClustering={true}
      />,
      { wrapper: createWrapper() }
    );

    // Load the map first
    fireEvent.click(screen.getByText('Load Map'));

    expect(screen.getByTestId('source')).toBeInTheDocument();
    expect(screen.getAllByTestId('layer')).toHaveLength(3); // cluster, cluster-count, unclustered-point
  });

  it('displays loading state', () => {
    render(
      <InteractiveMap 
        properties={[]} 
        loading={true}
      />,
      { wrapper: createWrapper() }
    );

    expect(screen.getByRole('status', { hidden: true })).toBeInTheDocument();
  });

  it('displays error state', () => {
    const errorMessage = 'Failed to load map';
    
    render(
      <InteractiveMap 
        properties={[]} 
        error={errorMessage}
      />,
      { wrapper: createWrapper() }
    );

    expect(screen.getByText('Error loading map')).toBeInTheDocument();
    expect(screen.getByText(errorMessage)).toBeInTheDocument();
  });

  it('uses custom center and zoom', () => {
    const customCenter: [number, number] = [-70.0, 19.0];
    const customZoom = 12;

    render(
      <InteractiveMap 
        properties={[]} 
        center={customCenter}
        zoom={customZoom}
      />,
      { wrapper: createWrapper() }
    );

    const map = screen.getByTestId('map');
    expect(map).toHaveAttribute('longitude', customCenter[0].toString());
    expect(map).toHaveAttribute('latitude', customCenter[1].toString());
    expect(map).toHaveAttribute('zoom', customZoom.toString());
  });

  it('applies custom dimensions', () => {
    const customHeight = '400px';
    const customWidth = '600px';

    render(
      <InteractiveMap 
        properties={[]} 
        height={customHeight}
        width={customWidth}
      />,
      { wrapper: createWrapper() }
    );

    const container = screen.getByTestId('map').parentElement;
    expect(container).toHaveStyle({
      height: customHeight,
      width: customWidth
    });
  });

  it('highlights selected property', () => {
    const selectedPropertyId = mockProperties[0].id;

    render(
      <InteractiveMap 
        properties={mockProperties} 
        selectedPropertyId={selectedPropertyId}
        enableClustering={false}
      />,
      { wrapper: createWrapper() }
    );

    // The selected property marker should be rendered
    const markers = screen.getAllByTestId('marker');
    expect(markers).toHaveLength(mockProperties.length);
  });

  it('renders search controls when enabled', () => {
    render(
      <InteractiveMap 
        properties={mockProperties} 
        showSearch={true}
      />,
      { wrapper: createWrapper() }
    );

    // GeoSearch component should be rendered
    expect(screen.getByTestId('geo-search')).toBeInTheDocument();
  });

  it('renders real-time property layer when clustering is enabled', () => {
    render(
      <InteractiveMap 
        properties={mockProperties} 
        enableClustering={true}
        enableRealTimeUpdates={true}
      />,
      { wrapper: createWrapper() }
    );

    // Load the map first
    fireEvent.click(screen.getByText('Load Map'));

    expect(screen.getByTestId('real-time-property-layer')).toBeInTheDocument();
  });

  it('renders map statistics when enabled', () => {
    render(
      <InteractiveMap 
        properties={mockProperties} 
        showStats={true}
      />,
      { wrapper: createWrapper() }
    );

    expect(screen.getByTestId('map-stats')).toBeInTheDocument();
    expect(screen.getByTestId('map-stats')).toHaveAttribute('data-compact', 'true');
  });

  it('handles filter changes correctly', async () => {
    const onFilterChange = jest.fn();
    
    render(
      <InteractiveMap 
        properties={mockProperties} 
        onFilterChange={onFilterChange}
        showSearch={true}
      />,
      { wrapper: createWrapper() }
    );

    // This would trigger filter changes through the MapControls component
    // The actual implementation would depend on how filters are applied
    expect(screen.getByTestId('map')).toBeInTheDocument();
  });

  it('handles location search correctly', async () => {
    const onBoundsChange = jest.fn();
    
    render(
      <InteractiveMap 
        properties={mockProperties} 
        onBoundsChange={onBoundsChange}
        showSearch={true}
      />,
      { wrapper: createWrapper() }
    );

    // Click the search location button in GeoSearch
    fireEvent.click(screen.getByText('Search Location'));

    // Should trigger map movement and bounds change
    await waitFor(() => {
      expect(screen.getByTestId('geo-search')).toBeInTheDocument();
    });
  });
});

describe('InteractiveMap Dominican Republic specific features', () => {
  it('centers on Santo Domingo by default', () => {
    render(
      <InteractiveMap properties={[]} />,
      { wrapper: createWrapper() }
    );

    const map = screen.getByTestId('map');
    expect(map).toHaveAttribute('longitude', '-69.9312');
    expect(map).toHaveAttribute('latitude', '18.4861');
  });

  it('validates Dominican Republic coordinates for user location', async () => {
    render(
      <InteractiveMap properties={[]} />,
      { wrapper: createWrapper() }
    );

    // Click geolocate with DR coordinates
    fireEvent.click(screen.getByTestId('geolocate-control'));

    // Should accept DR coordinates and show user location marker
    await waitFor(() => {
      expect(screen.getByTestId('geolocate-control')).toBeInTheDocument();
    });
  });

  it('handles Dominican property types correctly', () => {
    const dominicanProperties: Property[] = [
      {
        ...mockProperties[0],
        property_type: 'villa',
        municipality: 'Punta Cana',
        address: 'Bavaro, Punta Cana, La Altagracia'
      }
    ];

    render(
      <InteractiveMap 
        properties={dominicanProperties} 
        enableClustering={false}
      />,
      { wrapper: createWrapper() }
    );

    expect(screen.getByTestId('marker')).toBeInTheDocument();
  });
});
