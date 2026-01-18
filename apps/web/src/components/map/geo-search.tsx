'use client';

import React, { useState, useCallback, useRef, useEffect } from 'react';
import { Search, MapPin, Loader2, X, Navigation } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { useMapSearch, useGeocode } from '@/hooks/use-map-search';
import { DOMINICAN_PROVINCES, POPULAR_DOMINICAN_MUNICIPALITIES } from '@/types/property';

export interface GeoSearchProps {
  /** Callback when location is selected */
  onLocationSelect?: (location: { latitude: number; longitude: number; address: string }) => void;
  /** Placeholder text */
  placeholder?: string;
  /** Show current location button */
  showCurrentLocation?: boolean;
  /** Initial search value */
  initialValue?: string;
  /** Disabled state */
  disabled?: boolean;
  /** Size variant */
  size?: 'sm' | 'md' | 'lg';
  /** Show suggestions dropdown */
  showSuggestions?: boolean;
}

interface LocationSuggestion {
  id: string;
  name: string;
  type: 'province' | 'municipality' | 'sector' | 'address';
  fullName: string;
  coordinates?: { lat: number; lng: number };
}

// Dominican Republic location suggestions
const LOCATION_SUGGESTIONS: LocationSuggestion[] = [
  // Major cities
  { id: 'santo-domingo', name: 'Santo Domingo', type: 'municipality', fullName: 'Santo Domingo, Distrito Nacional', coordinates: { lat: 18.4861, lng: -69.9312 } },
  { id: 'santiago', name: 'Santiago', type: 'municipality', fullName: 'Santiago, Santiago', coordinates: { lat: 19.4517, lng: -70.6970 } },
  { id: 'puerto-plata', name: 'Puerto Plata', type: 'municipality', fullName: 'Puerto Plata, Puerto Plata', coordinates: { lat: 19.7930, lng: -70.6914 } },
  { id: 'punta-cana', name: 'Punta Cana', type: 'sector', fullName: 'Punta Cana, La Altagracia', coordinates: { lat: 18.5601, lng: -68.3725 } },
  { id: 'la-romana', name: 'La Romana', type: 'municipality', fullName: 'La Romana, La Romana', coordinates: { lat: 18.4273, lng: -68.9728 } },
  
  // Popular sectors in Santo Domingo
  { id: 'piantini', name: 'Piantini', type: 'sector', fullName: 'Piantini, Santo Domingo', coordinates: { lat: 18.4731, lng: -69.9370 } },
  { id: 'naco', name: 'Naco', type: 'sector', fullName: 'Naco, Santo Domingo', coordinates: { lat: 18.4789, lng: -69.9289 } },
  { id: 'bella-vista', name: 'Bella Vista', type: 'sector', fullName: 'Bella Vista, Santo Domingo', coordinates: { lat: 18.4656, lng: -69.9445 } },
  { id: 'gazcue', name: 'Gazcue', type: 'sector', fullName: 'Gazcue, Santo Domingo', coordinates: { lat: 18.4689, lng: -69.9156 } },
  { id: 'zona-colonial', name: 'Zona Colonial', type: 'sector', fullName: 'Zona Colonial, Santo Domingo', coordinates: { lat: 18.4734, lng: -69.8834 } },
  
  // Tourism areas
  { id: 'bavaro', name: 'Bávaro', type: 'sector', fullName: 'Bávaro, La Altagracia', coordinates: { lat: 18.5515, lng: -68.4044 } },
  { id: 'cap-cana', name: 'Cap Cana', type: 'sector', fullName: 'Cap Cana, La Altagracia', coordinates: { lat: 18.4515, lng: -68.3289 } },
  { id: 'las-terrenas', name: 'Las Terrenas', type: 'municipality', fullName: 'Las Terrenas, Samaná', coordinates: { lat: 19.3056, lng: -69.5364 } },
  { id: 'samana', name: 'Samaná', type: 'municipality', fullName: 'Samaná, Samaná', coordinates: { lat: 19.2056, lng: -69.3364 } },
  { id: 'juan-dolio', name: 'Juan Dolio', type: 'sector', fullName: 'Juan Dolio, San Pedro de Macorís', coordinates: { lat: 18.4156, lng: -69.3789 } },
];

export function GeoSearch({
  onLocationSelect,
  placeholder = "Buscar ubicación en República Dominicana...",
  showCurrentLocation = true,
  initialValue = "",
  disabled = false,
  size = 'md',
  showSuggestions = true
}: GeoSearchProps) {
  const [query, setQuery] = useState(initialValue);
  const [showDropdown, setShowDropdown] = useState(false);
  const [selectedIndex, setSelectedIndex] = useState(-1);
  const [isGettingLocation, setIsGettingLocation] = useState(false);
  
  const inputRef = useRef<HTMLInputElement>(null);
  const dropdownRef = useRef<HTMLDivElement>(null);
  
  const { searchLocation, isSearching } = useMapSearch();

  // Filter suggestions based on query
  const filteredSuggestions = React.useMemo(() => {
    if (!query.trim() || !showSuggestions) return [];
    
    const searchTerm = query.toLowerCase().trim();
    return LOCATION_SUGGESTIONS.filter(suggestion =>
      suggestion.name.toLowerCase().includes(searchTerm) ||
      suggestion.fullName.toLowerCase().includes(searchTerm)
    ).slice(0, 8);
  }, [query, showSuggestions]);

  // Handle input change
  const handleInputChange = useCallback((e: React.ChangeEvent<HTMLInputElement>) => {
    const value = e.target.value;
    setQuery(value);
    setShowDropdown(value.trim().length > 0);
    setSelectedIndex(-1);
  }, []);

  // Handle search submission
  const handleSearch = useCallback(async (searchQuery: string) => {
    if (!searchQuery.trim()) return;

    try {
      const result = await searchLocation(searchQuery);
      if (result) {
        onLocationSelect?.({
          latitude: result.latitude,
          longitude: result.longitude,
          address: result.address
        });
        setShowDropdown(false);
      }
    } catch (error) {
      console.error('Search failed:', error);
    }
  }, [searchLocation, onLocationSelect]);

  // Handle suggestion selection
  const handleSuggestionSelect = useCallback((suggestion: LocationSuggestion) => {
    setQuery(suggestion.fullName);
    setShowDropdown(false);
    
    if (suggestion.coordinates) {
      onLocationSelect?.({
        latitude: suggestion.coordinates.lat,
        longitude: suggestion.coordinates.lng,
        address: suggestion.fullName
      });
    } else {
      // Fallback to geocoding
      handleSearch(suggestion.fullName);
    }
  }, [onLocationSelect, handleSearch]);

  // Handle form submission
  const handleSubmit = useCallback((e: React.FormEvent) => {
    e.preventDefault();
    
    if (selectedIndex >= 0 && filteredSuggestions[selectedIndex]) {
      handleSuggestionSelect(filteredSuggestions[selectedIndex]);
    } else {
      handleSearch(query);
    }
  }, [selectedIndex, filteredSuggestions, handleSuggestionSelect, handleSearch, query]);

  // Handle keyboard navigation
  const handleKeyDown = useCallback((e: React.KeyboardEvent) => {
    if (!showDropdown || filteredSuggestions.length === 0) return;

    switch (e.key) {
      case 'ArrowDown':
        e.preventDefault();
        setSelectedIndex(prev => 
          prev < filteredSuggestions.length - 1 ? prev + 1 : 0
        );
        break;
      case 'ArrowUp':
        e.preventDefault();
        setSelectedIndex(prev => 
          prev > 0 ? prev - 1 : filteredSuggestions.length - 1
        );
        break;
      case 'Escape':
        setShowDropdown(false);
        setSelectedIndex(-1);
        inputRef.current?.blur();
        break;
      case 'Enter':
        e.preventDefault();
        if (selectedIndex >= 0) {
          handleSuggestionSelect(filteredSuggestions[selectedIndex]);
        } else {
          handleSearch(query);
        }
        break;
    }
  }, [showDropdown, filteredSuggestions, selectedIndex, handleSuggestionSelect, handleSearch, query]);

  // Get current location
  const handleCurrentLocation = useCallback(() => {
    if (!navigator.geolocation) {
      alert('La geolocalización no está disponible en este navegador');
      return;
    }

    setIsGettingLocation(true);
    
    navigator.geolocation.getCurrentPosition(
      (position) => {
        const { latitude, longitude } = position.coords;
        
        // Check if location is in Dominican Republic
        if (latitude >= 17.5 && latitude <= 19.9 && longitude >= -72.0 && longitude <= -68.3) {
          onLocationSelect?.({
            latitude,
            longitude,
            address: 'Mi ubicación actual'
          });
          setQuery('Mi ubicación actual');
        } else {
          alert('Tu ubicación actual no está en República Dominicana');
        }
        
        setIsGettingLocation(false);
      },
      (error) => {
        console.error('Geolocation error:', error);
        alert('No se pudo obtener tu ubicación actual');
        setIsGettingLocation(false);
      },
      {
        enableHighAccuracy: true,
        timeout: 10000,
        maximumAge: 300000 // 5 minutes
      }
    );
  }, [onLocationSelect]);

  // Clear search
  const handleClear = useCallback(() => {
    setQuery('');
    setShowDropdown(false);
    setSelectedIndex(-1);
    inputRef.current?.focus();
  }, []);

  // Close dropdown when clicking outside
  useEffect(() => {
    const handleClickOutside = (event: MouseEvent) => {
      if (
        dropdownRef.current &&
        !dropdownRef.current.contains(event.target as Node) &&
        !inputRef.current?.contains(event.target as Node)
      ) {
        setShowDropdown(false);
      }
    };

    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  // Size classes
  const sizeClasses = {
    sm: {
      input: 'h-8 text-sm',
      button: 'h-8 w-8',
      icon: 'w-3 h-3'
    },
    md: {
      input: 'h-10 text-sm',
      button: 'h-10 w-10',
      icon: 'w-4 h-4'
    },
    lg: {
      input: 'h-12 text-base',
      button: 'h-12 w-12',
      icon: 'w-5 h-5'
    }
  };

  const currentSize = sizeClasses[size];

  return (
    <div className="relative w-full">
      <form onSubmit={handleSubmit} className="flex items-center space-x-2">
        <div className="relative flex-1">
          <Search className={`absolute left-3 top-1/2 transform -translate-y-1/2 text-gray-400 ${currentSize.icon}`} />
          <Input
            ref={inputRef}
            type="text"
            placeholder={placeholder}
            value={query}
            onChange={handleInputChange}
            onKeyDown={handleKeyDown}
            onFocus={() => query.trim() && setShowDropdown(true)}
            disabled={disabled || isSearching}
            className={`pl-10 pr-10 ${currentSize.input}`}
          />
          {query && (
            <button
              type="button"
              onClick={handleClear}
              className={`absolute right-3 top-1/2 transform -translate-y-1/2 text-gray-400 hover:text-gray-600 ${currentSize.icon}`}
            >
              <X className={currentSize.icon} />
            </button>
          )}
          {isSearching && (
            <Loader2 className={`absolute right-3 top-1/2 transform -translate-y-1/2 text-gray-400 animate-spin ${currentSize.icon}`} />
          )}
        </div>

        <Button
          type="submit"
          size={size}
          disabled={!query.trim() || isSearching || disabled}
          className={currentSize.button}
        >
          <MapPin className={currentSize.icon} />
        </Button>

        {showCurrentLocation && (
          <Button
            type="button"
            variant="outline"
            size={size}
            onClick={handleCurrentLocation}
            disabled={isGettingLocation || disabled}
            className={currentSize.button}
            title="Usar mi ubicación actual"
          >
            {isGettingLocation ? (
              <Loader2 className={`${currentSize.icon} animate-spin`} />
            ) : (
              <Navigation className={currentSize.icon} />
            )}
          </Button>
        )}
      </form>

      {/* Suggestions dropdown */}
      {showDropdown && filteredSuggestions.length > 0 && (
        <div
          ref={dropdownRef}
          className="absolute top-full left-0 right-0 z-50 mt-1 bg-white border border-gray-200 rounded-md shadow-lg max-h-64 overflow-y-auto"
        >
          {filteredSuggestions.map((suggestion, index) => (
            <button
              key={suggestion.id}
              type="button"
              onClick={() => handleSuggestionSelect(suggestion)}
              className={`w-full px-4 py-3 text-left hover:bg-gray-50 focus:bg-gray-50 focus:outline-none border-b border-gray-100 last:border-b-0 ${
                index === selectedIndex ? 'bg-blue-50 border-blue-200' : ''
              }`}
            >
              <div className="flex items-center space-x-3">
                <MapPin className="w-4 h-4 text-gray-400 flex-shrink-0" />
                <div className="flex-1 min-w-0">
                  <p className="text-sm font-medium text-gray-900 truncate">
                    {suggestion.name}
                  </p>
                  <p className="text-xs text-gray-500 truncate">
                    {suggestion.fullName}
                  </p>
                </div>
                <span className={`px-2 py-1 text-xs rounded-full ${
                  suggestion.type === 'province' ? 'bg-blue-100 text-blue-800' :
                  suggestion.type === 'municipality' ? 'bg-green-100 text-green-800' :
                  suggestion.type === 'sector' ? 'bg-purple-100 text-purple-800' :
                  'bg-gray-100 text-gray-800'
                }`}>
                  {suggestion.type === 'province' ? 'Provincia' :
                   suggestion.type === 'municipality' ? 'Municipio' :
                   suggestion.type === 'sector' ? 'Sector' : 'Dirección'}
                </span>
              </div>
            </button>
          ))}
        </div>
      )}
    </div>
  );
}
