'use client';

import React, { useState } from 'react';
import { InteractiveMap } from './interactive-map';
import { MapStats } from './map-stats';
import { Property } from '@/types/property';
import { Button } from '@/components/ui/button';

// Mock properties for Dominican Republic
const MOCK_PROPERTIES: Property[] = [
  {
    id: '1',
    title: 'Casa Moderna en Piantini',
    description: 'Hermosa casa con jardín y piscina',
    price: 8500000,
    currency: 'DOP',
    transaction_type: 'venta',
    property_type: 'casa',
    latitude: 18.4731,
    longitude: -69.9370,
    address: 'Calle Principal #123',
    municipality: 'Santo Domingo',
    province: 'Distrito Nacional',
    sector: 'Piantini',
    bedrooms: 4,
    bathrooms: 3,
    area_m2: 280,
    images: [
      {
        id: '1',
        url: '/images/properties/house-1.jpg',
        alt: 'Casa en Piantini',
        is_primary: true,
        order: 1
      }
    ],
    features: ['piscina', 'jardin', 'parqueo'],
    is_featured: true,
    views_count: 245,
    created_at: '2024-01-01T00:00:00Z',
    updated_at: '2024-01-01T00:00:00Z',
    status: 'disponible'
  },
  {
    id: '2',
    title: 'Apartamento en Naco',
    description: 'Apartamento moderno con vista panorámica',
    price: 135000,
    currency: 'USD',
    transaction_type: 'venta',
    property_type: 'apartamento',
    latitude: 18.4789,
    longitude: -69.9289,
    address: 'Torre Moderna, Naco',
    municipality: 'Santo Domingo',
    province: 'Distrito Nacional',
    sector: 'Naco',
    bedrooms: 2,
    bathrooms: 2,
    area_m2: 120,
    images: [
      {
        id: '2',
        url: '/images/properties/apt-1.jpg',
        alt: 'Apartamento en Naco',
        is_primary: true,
        order: 1
      }
    ],
    features: ['ascensor', 'seguridad_24h', 'parqueo'],
    is_featured: false,
    views_count: 189,
    created_at: '2024-01-01T00:00:00Z',
    updated_at: '2024-01-01T00:00:00Z',
    status: 'disponible'
  },
  {
    id: '3',
    title: 'Villa en Punta Cana',
    description: 'Villa frente al mar con acceso privado a la playa',
    price: 450000,
    currency: 'USD',
    transaction_type: 'venta',
    property_type: 'villa',
    latitude: 18.5601,
    longitude: -68.3725,
    address: 'Bavaro Beach Resort',
    municipality: 'Punta Cana',
    province: 'La Altagracia',
    sector: 'Bávaro',
    bedrooms: 5,
    bathrooms: 4,
    area_m2: 350,
    images: [
      {
        id: '3',
        url: '/images/properties/villa-1.jpg',
        alt: 'Villa en Punta Cana',
        is_primary: true,
        order: 1
      }
    ],
    features: ['piscina', 'playa_privada', 'jacuzzi', 'terraza'],
    is_featured: true,
    views_count: 567,
    created_at: '2024-01-01T00:00:00Z',
    updated_at: '2024-01-01T00:00:00Z',
    status: 'disponible'
  },
  {
    id: '4',
    title: 'Apartamento en Santiago',
    description: 'Apartamento céntrico en el corazón de Santiago',
    price: 45000,
    currency: 'DOP',
    transaction_type: 'alquiler',
    property_type: 'apartamento',
    latitude: 19.4517,
    longitude: -70.6970,
    address: 'Centro de Santiago',
    municipality: 'Santiago',
    province: 'Santiago',
    bedrooms: 2,
    bathrooms: 1,
    area_m2: 80,
    images: [
      {
        id: '4',
        url: '/images/properties/apt-2.jpg',
        alt: 'Apartamento en Santiago',
        is_primary: true,
        order: 1
      }
    ],
    features: ['parqueo', 'seguridad'],
    is_featured: false,
    views_count: 123,
    created_at: '2024-01-01T00:00:00Z',
    updated_at: '2024-01-01T00:00:00Z',
    status: 'disponible'
  },
  {
    id: '5',
    title: 'Penthouse en Bella Vista',
    description: 'Lujoso penthouse con terraza panorámica',
    price: 12500000,
    currency: 'DOP',
    transaction_type: 'venta',
    property_type: 'penthouse',
    latitude: 18.4656,
    longitude: -69.9445,
    address: 'Torre Bella Vista',
    municipality: 'Santo Domingo',
    province: 'Distrito Nacional',
    sector: 'Bella Vista',
    bedrooms: 3,
    bathrooms: 3,
    area_m2: 200,
    images: [
      {
        id: '5',
        url: '/images/properties/penthouse-1.jpg',
        alt: 'Penthouse en Bella Vista',
        is_primary: true,
        order: 1
      }
    ],
    features: ['terraza', 'jacuzzi', 'vista_panoramica', 'ascensor_privado'],
    is_featured: true,
    views_count: 789,
    created_at: '2024-01-01T00:00:00Z',
    updated_at: '2024-01-01T00:00:00Z',
    status: 'disponible'
  }
];

export function MapDemo() {
  const [selectedProperty, setSelectedProperty] = useState<Property | null>(null);
  const [mapFilters, setMapFilters] = useState({});
  const [showStats, setShowStats] = useState(true);
  const [enableClustering, setEnableClustering] = useState(true);
  const [enableRealTime, setEnableRealTime] = useState(true);

  const handlePropertyClick = (property: Property) => {
    setSelectedProperty(property);
    console.log('Property clicked:', property);
  };

  const handleBoundsChange = (bounds: any) => {
    console.log('Map bounds changed:', bounds);
  };

  const handleFilterChange = (filters: any) => {
    setMapFilters(filters);
    console.log('Filters changed:', filters);
  };

  return (
    <div className="w-full h-screen flex flex-col">
      {/* Controls */}
      <div className="bg-white border-b p-4 flex items-center justify-between">
        <h1 className="text-xl font-bold text-gray-900">
          Mapa Interactivo - NiceHouse RD
        </h1>
        
        <div className="flex items-center space-x-4">
          <label className="flex items-center space-x-2">
            <input
              type="checkbox"
              checked={showStats}
              onChange={(e) => setShowStats(e.target.checked)}
              className="rounded border-gray-300"
            />
            <span className="text-sm">Mostrar Estadísticas</span>
          </label>
          
          <label className="flex items-center space-x-2">
            <input
              type="checkbox"
              checked={enableClustering}
              onChange={(e) => setEnableClustering(e.target.checked)}
              className="rounded border-gray-300"
            />
            <span className="text-sm">Clustering</span>
          </label>
          
          <label className="flex items-center space-x-2">
            <input
              type="checkbox"
              checked={enableRealTime}
              onChange={(e) => setEnableRealTime(e.target.checked)}
              className="rounded border-gray-300"
            />
            <span className="text-sm">Tiempo Real</span>
          </label>
        </div>
      </div>

      {/* Map Container */}
      <div className="flex-1 relative">
        <InteractiveMap
          properties={MOCK_PROPERTIES}
          selectedPropertyId={selectedProperty?.id}
          onPropertyClick={handlePropertyClick}
          onBoundsChange={handleBoundsChange}
          onFilterChange={handleFilterChange}
          showSearch={true}
          showControls={true}
          showStats={showStats}
          enableClustering={enableClustering}
          enableRealTimeUpdates={enableRealTime}
          filters={mapFilters}
          height="100%"
          width="100%"
        />

        {/* Property Details Panel */}
        {selectedProperty && (
          <div className="absolute top-4 right-4 z-20 w-80 bg-white rounded-lg shadow-lg border">
            <div className="p-4 border-b">
              <div className="flex items-center justify-between">
                <h3 className="font-semibold text-gray-900">
                  Detalles de la Propiedad
                </h3>
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={() => setSelectedProperty(null)}
                >
                  ×
                </Button>
              </div>
            </div>
            
            <div className="p-4 space-y-3">
              <h4 className="font-medium text-lg">{selectedProperty.title}</h4>
              
              <div className="text-2xl font-bold text-green-600">
                {selectedProperty.currency === 'USD' ? 'US$' : 'RD$'}
                {selectedProperty.price.toLocaleString()}
              </div>
              
              <div className="flex items-center space-x-4 text-sm text-gray-600">
                <span>{selectedProperty.bedrooms} hab.</span>
                <span>{selectedProperty.bathrooms} baños</span>
                <span>{selectedProperty.area_m2} m²</span>
              </div>
              
              <div className="text-sm text-gray-600">
                📍 {selectedProperty.address}
                <br />
                {selectedProperty.municipality}, {selectedProperty.province}
              </div>
              
              <div className="flex items-center space-x-2">
                <span className={`px-2 py-1 text-xs rounded-full ${
                  selectedProperty.transaction_type === 'venta' 
                    ? 'bg-blue-100 text-blue-800' 
                    : 'bg-purple-100 text-purple-800'
                }`}>
                  {selectedProperty.transaction_type === 'venta' ? 'En Venta' : 'En Alquiler'}
                </span>
                
                <span className="px-2 py-1 text-xs rounded-full bg-gray-100 text-gray-800 capitalize">
                  {selectedProperty.property_type.replace('_', ' ')}
                </span>
                
                {selectedProperty.is_featured && (
                  <span className="px-2 py-1 text-xs rounded-full bg-yellow-100 text-yellow-800">
                    Destacada
                  </span>
                )}
              </div>
              
              {selectedProperty.features && selectedProperty.features.length > 0 && (
                <div>
                  <h5 className="text-sm font-medium text-gray-700 mb-2">Características:</h5>
                  <div className="flex flex-wrap gap-1">
                    {selectedProperty.features.map((feature, index) => (
                      <span
                        key={index}
                        className="px-2 py-1 text-xs bg-green-100 text-green-800 rounded"
                      >
                        {feature.replace('_', ' ')}
                      </span>
                    ))}
                  </div>
                </div>
              )}
            </div>
          </div>
        )}

        {/* Detailed Stats Panel */}
        {showStats && (
          <div className="absolute top-4 right-4 z-10 w-80">
            <MapStats
              properties={MOCK_PROPERTIES}
              showDetailed={true}
              compact={false}
            />
          </div>
        )}
      </div>
    </div>
  );
}
