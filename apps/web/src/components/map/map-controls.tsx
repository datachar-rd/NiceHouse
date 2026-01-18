'use client';

import React, { useState, useRef, useEffect } from 'react';
import { Search, MapPin, Maximize2, Filter, X, Loader2, SlidersHorizontal } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { GeoSearch } from './geo-search';
import { DOMINICAN_PROPERTY_TYPES } from '@/types/property';

export interface MapControlsProps {
  /** Callback when search is performed */
  onSearch?: (query: string) => void;
  /** Callback to fit map to all properties */
  onFitToProperties?: () => void;
  /** Callback when filters are applied */
  onFilterChange?: (filters: MapFilters) => void;
  /** Whether search is in progress */
  isSearching?: boolean;
  /** Number of properties currently displayed */
  propertiesCount?: number;
  /** Show filter controls */
  showFilters?: boolean;
  /** Current filter values */
  filters?: MapFilters;
}

export interface MapFilters {
  propertyType?: string[];
  transactionType?: 'venta' | 'alquiler' | 'all';
  priceRange?: {
    min?: number;
    max?: number;
  };
  bedrooms?: number;
  bathrooms?: number;
  areaRange?: {
    min?: number;
    max?: number;
  };
}

const PROPERTY_TYPES = DOMINICAN_PROPERTY_TYPES;

const TRANSACTION_TYPES = [
  { value: 'all', label: 'Todos' },
  { value: 'venta', label: 'Venta' },
  { value: 'alquiler', label: 'Alquiler' }
];

export function MapControls({
  onSearch,
  onFitToProperties,
  onFilterChange,
  isSearching = false,
  propertiesCount = 0,
  showFilters = true,
  filters = {}
}: MapControlsProps) {
  const [searchQuery, setSearchQuery] = useState('');
  const [showFilterPanel, setShowFilterPanel] = useState(false);
  const [localFilters, setLocalFilters] = useState<MapFilters>(filters);
  const searchInputRef = useRef<HTMLInputElement>(null);

  // Handle search submission
  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault();
    if (searchQuery.trim() && onSearch) {
      onSearch(searchQuery.trim());
    }
  };

  // Handle search input change
  const handleSearchChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    setSearchQuery(e.target.value);
  };

  // Handle filter changes
  const handleFilterChange = (key: keyof MapFilters, value: any) => {
    const newFilters = { ...localFilters, [key]: value };
    setLocalFilters(newFilters);
    onFilterChange?.(newFilters);
  };

  // Clear all filters
  const clearFilters = () => {
    const emptyFilters: MapFilters = {};
    setLocalFilters(emptyFilters);
    onFilterChange?.(emptyFilters);
  };

  // Count active filters
  const activeFiltersCount = Object.values(localFilters).filter(value => {
    if (Array.isArray(value)) return value.length > 0;
    if (typeof value === 'object' && value !== null) {
      return Object.values(value).some(v => v !== undefined && v !== null);
    }
    return value !== undefined && value !== null && value !== 'all';
  }).length;

  // Focus search input when component mounts
  useEffect(() => {
    if (searchInputRef.current) {
      searchInputRef.current.focus();
    }
  }, []);

  return (
    <div className="absolute top-4 left-4 z-10 space-y-2">
      {/* Search Control */}
      <div className="bg-white rounded-lg shadow-lg p-3 min-w-[320px]">
        <GeoSearch
          onLocationSelect={(location) => {
            onSearch?.(location.address);
          }}
          placeholder="Buscar ubicación en República Dominicana..."
          showCurrentLocation={true}
          size="md"
          showSuggestions={true}
        />

        {/* Quick Actions */}
        <div className="flex items-center justify-between mt-3 pt-3 border-t border-gray-100">
          <div className="flex items-center space-x-2">
            <Button
              variant="outline"
              size="sm"
              onClick={onFitToProperties}
              className="text-xs"
            >
              <Maximize2 className="w-3 h-3 mr-1" />
              Ver Todas ({propertiesCount})
            </Button>

            {showFilters && (
              <Button
                variant="outline"
                size="sm"
                onClick={() => setShowFilterPanel(!showFilterPanel)}
                className="text-xs relative"
              >
                <Filter className="w-3 h-3 mr-1" />
                Filtros
                {activeFiltersCount > 0 && (
                  <span className="absolute -top-1 -right-1 bg-red-500 text-white text-xs rounded-full w-4 h-4 flex items-center justify-center">
                    {activeFiltersCount}
                  </span>
                )}
              </Button>
            )}
          </div>

          {/* Properties count */}
          <span className="text-xs text-gray-500">
            {propertiesCount} propiedades
          </span>
        </div>
      </div>

      {/* Filter Panel */}
      {showFilterPanel && showFilters && (
        <div className="bg-white rounded-lg shadow-lg p-4 min-w-[300px] max-w-[400px]">
          <div className="flex items-center justify-between mb-4">
            <h3 className="font-semibold text-gray-900">Filtros de Búsqueda</h3>
            <div className="flex items-center space-x-2">
              {activeFiltersCount > 0 && (
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={clearFilters}
                  className="text-xs text-red-600 hover:text-red-700"
                >
                  Limpiar
                </Button>
              )}
              <Button
                variant="ghost"
                size="sm"
                onClick={() => setShowFilterPanel(false)}
              >
                <X className="w-4 h-4" />
              </Button>
            </div>
          </div>

          <div className="space-y-4">
            {/* Transaction Type */}
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Tipo de Transacción
              </label>
              <div className="flex space-x-2">
                {TRANSACTION_TYPES.map(type => (
                  <Button
                    key={type.value}
                    variant={localFilters.transactionType === type.value ? "default" : "outline"}
                    size="sm"
                    onClick={() => handleFilterChange('transactionType', type.value)}
                    className="text-xs"
                  >
                    {type.label}
                  </Button>
                ))}
              </div>
            </div>

            {/* Property Type */}
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Tipo de Propiedad
              </label>
              <div className="grid grid-cols-2 gap-2">
                {PROPERTY_TYPES.map(type => (
                  <label key={type.value} className="flex items-center space-x-2">
                    <input
                      type="checkbox"
                      checked={localFilters.propertyType?.includes(type.value) || false}
                      onChange={(e) => {
                        const currentTypes = localFilters.propertyType || [];
                        const newTypes = e.target.checked
                          ? [...currentTypes, type.value]
                          : currentTypes.filter(t => t !== type.value);
                        handleFilterChange('propertyType', newTypes);
                      }}
                      className="rounded border-gray-300 text-blue-600 focus:ring-blue-500"
                    />
                    <span className="text-xs text-gray-700">{type.label}</span>
                  </label>
                ))}
              </div>
            </div>

            {/* Price Range */}
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Rango de Precio (DOP)
              </label>
              <div className="flex space-x-2">
                <Input
                  type="number"
                  placeholder="Mínimo"
                  value={localFilters.priceRange?.min || ''}
                  onChange={(e) => handleFilterChange('priceRange', {
                    ...localFilters.priceRange,
                    min: e.target.value ? parseInt(e.target.value) : undefined
                  })}
                  className="text-xs"
                />
                <Input
                  type="number"
                  placeholder="Máximo"
                  value={localFilters.priceRange?.max || ''}
                  onChange={(e) => handleFilterChange('priceRange', {
                    ...localFilters.priceRange,
                    max: e.target.value ? parseInt(e.target.value) : undefined
                  })}
                  className="text-xs"
                />
              </div>
            </div>

            {/* Bedrooms & Bathrooms */}
            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Habitaciones
                </label>
                <select
                  value={localFilters.bedrooms || ''}
                  onChange={(e) => handleFilterChange('bedrooms', e.target.value ? parseInt(e.target.value) : undefined)}
                  className="w-full px-3 py-2 border border-gray-300 rounded-md text-xs focus:outline-none focus:ring-2 focus:ring-blue-500"
                >
                  <option value="">Cualquiera</option>
                  {[1, 2, 3, 4, 5, 6].map(num => (
                    <option key={num} value={num}>{num}+</option>
                  ))}
                </select>
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Baños
                </label>
                <select
                  value={localFilters.bathrooms || ''}
                  onChange={(e) => handleFilterChange('bathrooms', e.target.value ? parseInt(e.target.value) : undefined)}
                  className="w-full px-3 py-2 border border-gray-300 rounded-md text-xs focus:outline-none focus:ring-2 focus:ring-blue-500"
                >
                  <option value="">Cualquiera</option>
                  {[1, 2, 3, 4, 5].map(num => (
                    <option key={num} value={num}>{num}+</option>
                  ))}
                </select>
              </div>
            </div>

            {/* Area Range */}
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Área (m²)
              </label>
              <div className="flex space-x-2">
                <Input
                  type="number"
                  placeholder="Mín. m²"
                  value={localFilters.areaRange?.min || ''}
                  onChange={(e) => handleFilterChange('areaRange', {
                    ...localFilters.areaRange,
                    min: e.target.value ? parseInt(e.target.value) : undefined
                  })}
                  className="text-xs"
                />
                <Input
                  type="number"
                  placeholder="Máx. m²"
                  value={localFilters.areaRange?.max || ''}
                  onChange={(e) => handleFilterChange('areaRange', {
                    ...localFilters.areaRange,
                    max: e.target.value ? parseInt(e.target.value) : undefined
                  })}
                  className="text-xs"
                />
              </div>
            </div>
          </div>

          {/* Apply Filters Button */}
          <div className="mt-4 pt-4 border-t border-gray-100">
            <Button
              onClick={() => setShowFilterPanel(false)}
              className="w-full text-sm"
            >
              Aplicar Filtros
              {activeFiltersCount > 0 && (
                <span className="ml-2 bg-white bg-opacity-20 px-2 py-0.5 rounded-full text-xs">
                  {activeFiltersCount}
                </span>
              )}
            </Button>
          </div>
        </div>
      )}
    </div>
  );
}
