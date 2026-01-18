import React from 'react';
import { render, screen, fireEvent } from '@testing-library/react';
import { PropertyMarker, ClusterMarker } from '../property-marker';
import { Property } from '@/types/property';

// Mock react-map-gl
jest.mock('react-map-gl', () => ({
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
}));

// Mock utils
jest.mock('@/lib/utils', () => ({
  formatPrice: (price: number, currency: string) => `${currency} ${price.toLocaleString()}`,
}));

const mockProperty: Property = {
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
};

describe('PropertyMarker', () => {
  it('renders property marker with correct position', () => {
    render(<PropertyMarker property={mockProperty} />);

    const marker = screen.getByTestId('marker');
    expect(marker).toHaveAttribute('longitude', mockProperty.longitude.toString());
    expect(marker).toHaveAttribute('latitude', mockProperty.latitude.toString());
  });

  it('displays property type icon', () => {
    render(<PropertyMarker property={mockProperty} />);

    // Should render Home icon for 'casa' property type
    expect(screen.getByTestId('marker')).toBeInTheDocument();
  });

  it('shows price badge when selected', () => {
    render(<PropertyMarker property={mockProperty} isSelected={true} />);

    expect(screen.getByText('DOP 5,000,000')).toBeInTheDocument();
  });

  it('calls onClick when marker is clicked', () => {
    const onClick = jest.fn();
    render(<PropertyMarker property={mockProperty} onClick={onClick} />);

    fireEvent.click(screen.getByTestId('marker'));
    expect(onClick).toHaveBeenCalledWith(mockProperty);
  });

  it('shows popup on hover when enabled', () => {
    render(<PropertyMarker property={mockProperty} showPopupOnHover={true} />);

    const marker = screen.getByTestId('marker');
    fireEvent.mouseEnter(marker);

    expect(screen.getByTestId('popup')).toBeInTheDocument();
    expect(screen.getByText(mockProperty.title)).toBeInTheDocument();
  });

  it('hides popup on mouse leave', () => {
    render(<PropertyMarker property={mockProperty} showPopupOnHover={true} />);

    const marker = screen.getByTestId('marker');
    fireEvent.mouseEnter(marker);
    expect(screen.getByTestId('popup')).toBeInTheDocument();

    fireEvent.mouseLeave(marker);
    expect(screen.queryByTestId('popup')).not.toBeInTheDocument();
  });

  it('applies selected styling', () => {
    render(<PropertyMarker property={mockProperty} isSelected={true} />);

    const markerContent = screen.getByTestId('marker').firstChild;
    expect(markerContent).toHaveClass('ring-4', 'ring-white', 'scale-110');
  });

  it('renders different sizes correctly', () => {
    const { rerender } = render(<PropertyMarker property={mockProperty} size="sm" />);
    let markerContent = screen.getByTestId('marker').firstChild;
    expect(markerContent).toHaveClass('w-8', 'h-8');

    rerender(<PropertyMarker property={mockProperty} size="md" />);
    markerContent = screen.getByTestId('marker').firstChild;
    expect(markerContent).toHaveClass('w-10', 'h-10');

    rerender(<PropertyMarker property={mockProperty} size="lg" />);
    markerContent = screen.getByTestId('marker').firstChild;
    expect(markerContent).toHaveClass('w-12', 'h-12');
  });

  it('applies Dominican theme colors', () => {
    render(<PropertyMarker property={mockProperty} theme="dominican" />);

    const markerContent = screen.getByTestId('marker').firstChild;
    expect(markerContent).toHaveClass('bg-red-600', 'border-red-700');
  });

  it('displays property details in popup', () => {
    render(<PropertyMarker property={mockProperty} showPopupOnHover={true} />);

    fireEvent.mouseEnter(screen.getByTestId('marker'));

    expect(screen.getByText(mockProperty.title)).toBeInTheDocument();
    expect(screen.getByText('DOP 5,000,000')).toBeInTheDocument();
    expect(screen.getByText('Casa')).toBeInTheDocument();
    expect(screen.getByText('En Venta')).toBeInTheDocument();
    expect(screen.getByText('3 hab.')).toBeInTheDocument();
    expect(screen.getByText('2 baños')).toBeInTheDocument();
    expect(screen.getByText('150 m²')).toBeInTheDocument();
    expect(screen.getByText('📍 Calle El Conde, Santo Domingo')).toBeInTheDocument();
    expect(screen.getByText('Santo Domingo, República Dominicana')).toBeInTheDocument();
  });

  it('displays property image in popup when available', () => {
    render(<PropertyMarker property={mockProperty} showPopupOnHover={true} />);

    fireEvent.mouseEnter(screen.getByTestId('marker'));

    const image = screen.getByAltText(mockProperty.title);
    expect(image).toHaveAttribute('src', mockProperty.images![0].url);
  });

  it('handles property without images', () => {
    const propertyWithoutImages = { ...mockProperty, images: [] };
    render(<PropertyMarker property={propertyWithoutImages} showPopupOnHover={true} />);

    fireEvent.mouseEnter(screen.getByTestId('marker'));

    expect(screen.queryByAltText(mockProperty.title)).not.toBeInTheDocument();
  });

  it('handles different property types with correct icons and colors', () => {
    const propertyTypes = [
      'casa',
      'apartamento',
      'villa',
      'penthouse',
      'duplex',
      'estudio',
      'local_comercial',
      'oficina',
      'terreno'
    ];

    propertyTypes.forEach(type => {
      const property = { ...mockProperty, property_type: type as any };
      const { unmount } = render(<PropertyMarker property={property} />);
      
      expect(screen.getByTestId('marker')).toBeInTheDocument();
      unmount();
    });
  });

  it('handles rental properties correctly', () => {
    const rentalProperty = { ...mockProperty, transaction_type: 'alquiler' as const };
    render(<PropertyMarker property={rentalProperty} showPopupOnHover={true} />);

    fireEvent.mouseEnter(screen.getByTestId('marker'));

    expect(screen.getByText('En Alquiler')).toBeInTheDocument();
  });
});

describe('ClusterMarker', () => {
  it('renders cluster marker with point count', () => {
    render(
      <ClusterMarker
        pointCount={5}
        longitude={-69.9312}
        latitude={18.4861}
      />
    );

    const marker = screen.getByTestId('marker');
    expect(marker).toHaveAttribute('longitude', '-69.9312');
    expect(marker).toHaveAttribute('latitude', '18.4861');
    expect(screen.getByText('5')).toBeInTheDocument();
  });

  it('applies different styles based on point count', () => {
    const { rerender } = render(
      <ClusterMarker
        pointCount={5}
        longitude={-69.9312}
        latitude={18.4861}
      />
    );

    let clusterContent = screen.getByText('5');
    expect(clusterContent).toHaveClass('bg-blue-500', 'w-8', 'h-8');

    rerender(
      <ClusterMarker
        pointCount={50}
        longitude={-69.9312}
        latitude={18.4861}
      />
    );

    clusterContent = screen.getByText('50');
    expect(clusterContent).toHaveClass('bg-yellow-500', 'w-10', 'h-10');

    rerender(
      <ClusterMarker
        pointCount={500}
        longitude={-69.9312}
        latitude={18.4861}
      />
    );

    clusterContent = screen.getByText('500');
    expect(clusterContent).toHaveClass('bg-red-500', 'w-12', 'h-12');
  });

  it('displays 999+ for very large clusters', () => {
    render(
      <ClusterMarker
        pointCount={1500}
        longitude={-69.9312}
        latitude={18.4861}
      />
    );

    expect(screen.getByText('999+')).toBeInTheDocument();
  });

  it('calls onClick when cluster is clicked', () => {
    const onClick = jest.fn();
    render(
      <ClusterMarker
        pointCount={10}
        longitude={-69.9312}
        latitude={18.4861}
        onClick={onClick}
      />
    );

    fireEvent.click(screen.getByText('10'));
    expect(onClick).toHaveBeenCalled();
  });

  it('has hover effects', () => {
    render(
      <ClusterMarker
        pointCount={10}
        longitude={-69.9312}
        latitude={18.4861}
      />
    );

    const clusterContent = screen.getByText('10');
    expect(clusterContent).toHaveClass('hover:scale-110');
  });
});
