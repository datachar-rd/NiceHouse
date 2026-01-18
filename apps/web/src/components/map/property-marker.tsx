'use client';

import React, { useState } from 'react';
import { Marker, Popup } from 'react-map-gl';
import { MapPin, Home, Building, Warehouse, TreePine } from 'lucide-react';
import { Property } from '@/types/property';
import { formatPrice } from '@/lib/utils';

export interface PropertyMarkerProps {
  /** Property data */
  property: Property;
  /** Whether this marker is selected */
  isSelected?: boolean;
  /** Callback when marker is clicked */
  onClick?: (property: Property) => void;
  /** Show popup on hover */
  showPopupOnHover?: boolean;
  /** Custom marker size */
  size?: 'sm' | 'md' | 'lg';
  /** Dominican Republic styling theme */
  theme?: 'default' | 'dominican';
}

// Property type icons and colors
const PROPERTY_ICONS = {
  casa: Home,
  apartamento: Building,
  local_comercial: Warehouse,
  terreno: TreePine,
  oficina: Building,
  villa: Home,
  penthouse: Building,
  duplex: Home,
  estudio: Building
} as const;

const PROPERTY_COLORS = {
  casa: {
    bg: 'bg-green-500',
    border: 'border-green-600',
    text: 'text-white',
    hover: 'hover:bg-green-600'
  },
  apartamento: {
    bg: 'bg-blue-500',
    border: 'border-blue-600',
    text: 'text-white',
    hover: 'hover:bg-blue-600'
  },
  local_comercial: {
    bg: 'bg-purple-500',
    border: 'border-purple-600',
    text: 'text-white',
    hover: 'hover:bg-purple-600'
  },
  terreno: {
    bg: 'bg-amber-500',
    border: 'border-amber-600',
    text: 'text-white',
    hover: 'hover:bg-amber-600'
  },
  oficina: {
    bg: 'bg-indigo-500',
    border: 'border-indigo-600',
    text: 'text-white',
    hover: 'hover:bg-indigo-600'
  },
  villa: {
    bg: 'bg-emerald-500',
    border: 'border-emerald-600',
    text: 'text-white',
    hover: 'hover:bg-emerald-600'
  },
  penthouse: {
    bg: 'bg-rose-500',
    border: 'border-rose-600',
    text: 'text-white',
    hover: 'hover:bg-rose-600'
  },
  duplex: {
    bg: 'bg-teal-500',
    border: 'border-teal-600',
    text: 'text-white',
    hover: 'hover:bg-teal-600'
  },
  estudio: {
    bg: 'bg-cyan-500',
    border: 'border-cyan-600',
    text: 'text-white',
    hover: 'hover:bg-cyan-600'
  }
} as const;

// Dominican Republic themed colors
const DOMINICAN_COLORS = {
  primary: {
    bg: 'bg-red-600',
    border: 'border-red-700',
    text: 'text-white',
    hover: 'hover:bg-red-700'
  },
  secondary: {
    bg: 'bg-blue-600',
    border: 'border-blue-700',
    text: 'text-white',
    hover: 'hover:bg-blue-700'
  },
  accent: {
    bg: 'bg-yellow-500',
    border: 'border-yellow-600',
    text: 'text-black',
    hover: 'hover:bg-yellow-600'
  }
};

const MARKER_SIZES = {
  sm: {
    container: 'w-8 h-8',
    icon: 'w-4 h-4',
    text: 'text-xs',
    price: 'text-xs px-1 py-0.5'
  },
  md: {
    container: 'w-10 h-10',
    icon: 'w-5 h-5',
    text: 'text-sm',
    price: 'text-sm px-2 py-1'
  },
  lg: {
    container: 'w-12 h-12',
    icon: 'w-6 h-6',
    text: 'text-base',
    price: 'text-base px-3 py-1.5'
  }
};

export function PropertyMarker({
  property,
  isSelected = false,
  onClick,
  showPopupOnHover = true,
  size = 'md',
  theme = 'default'
}: PropertyMarkerProps) {
  const [showPopup, setShowPopup] = useState(false);

  // Get property icon
  const IconComponent = PROPERTY_ICONS[property.property_type as keyof typeof PROPERTY_ICONS] || MapPin;
  
  // Get colors based on theme
  const colors = theme === 'dominican' 
    ? DOMINICAN_COLORS.primary
    : PROPERTY_COLORS[property.property_type as keyof typeof PROPERTY_COLORS] || PROPERTY_COLORS.casa;
  
  const sizeClasses = MARKER_SIZES[size];

  // Handle marker click
  const handleClick = (e: React.MouseEvent) => {
    e.stopPropagation();
    onClick?.(property);
  };

  // Handle mouse events for popup
  const handleMouseEnter = () => {
    if (showPopupOnHover) {
      setShowPopup(true);
    }
  };

  const handleMouseLeave = () => {
    if (showPopupOnHover) {
      setShowPopup(false);
    }
  };

  return (
    <>
      <Marker
        longitude={property.longitude}
        latitude={property.latitude}
        anchor="bottom"
        onClick={handleClick}
      >
        <div
          className="relative cursor-pointer transform transition-all duration-200 hover:scale-110"
          onMouseEnter={handleMouseEnter}
          onMouseLeave={handleMouseLeave}
        >
          {/* Main marker */}
          <div
            className={`
              ${sizeClasses.container}
              ${colors.bg}
              ${colors.border}
              ${colors.text}
              ${colors.hover}
              ${isSelected ? 'ring-4 ring-white ring-opacity-75 scale-110' : ''}
              rounded-full border-2 flex items-center justify-center shadow-lg
              transition-all duration-200
            `}
          >
            <IconComponent className={sizeClasses.icon} />
          </div>

          {/* Price badge */}
          <div
            className={`
              absolute -top-8 left-1/2 transform -translate-x-1/2
              ${colors.bg}
              ${colors.text}
              ${sizeClasses.price}
              rounded-md shadow-md whitespace-nowrap font-semibold
              ${isSelected ? 'opacity-100' : 'opacity-0 hover:opacity-100'}
              transition-opacity duration-200
            `}
          >
            {formatPrice(property.price, property.currency || 'DOP')}
          </div>

          {/* Selection indicator */}
          {isSelected && (
            <div className="absolute -bottom-2 left-1/2 transform -translate-x-1/2">
              <div className="w-2 h-2 bg-white rounded-full shadow-md animate-pulse" />
            </div>
          )}
        </div>
      </Marker>

      {/* Popup */}
      {showPopup && (
        <Popup
          longitude={property.longitude}
          latitude={property.latitude}
          anchor="top"
          offset={[0, -10]}
          closeButton={false}
          closeOnClick={false}
          className="property-popup"
        >
          <div className="p-3 min-w-[200px] max-w-[300px]">
            {/* Property image */}
            {property.images && property.images.length > 0 && (
              <div className="mb-2">
                <img
                  src={property.images[0].url}
                  alt={property.title}
                  className="w-full h-24 object-cover rounded-md"
                  loading="lazy"
                />
              </div>
            )}

            {/* Property details */}
            <div className="space-y-1">
              <h3 className="font-semibold text-gray-900 text-sm line-clamp-2">
                {property.title}
              </h3>
              
              <p className="text-lg font-bold text-green-600">
                {formatPrice(property.price, property.currency || 'DOP')}
              </p>

              <div className="flex items-center justify-between text-xs text-gray-600">
                <span className="capitalize">
                  {property.property_type.replace('_', ' ')}
                </span>
                <span>
                  {property.transaction_type === 'venta' ? 'En Venta' : 'En Alquiler'}
                </span>
              </div>

              {/* Property features */}
              <div className="flex items-center space-x-3 text-xs text-gray-600">
                {property.bedrooms && (
                  <span>{property.bedrooms} hab.</span>
                )}
                {property.bathrooms && (
                  <span>{property.bathrooms} baños</span>
                )}
                {property.area_m2 && (
                  <span>{property.area_m2} m²</span>
                )}
              </div>

              {/* Location */}
              {property.address && (
                <p className="text-xs text-gray-500 line-clamp-1">
                  📍 {property.address}
                </p>
              )}

              {/* Dominican Republic specific features */}
              {property.municipality && (
                <p className="text-xs text-blue-600 font-medium">
                  {property.municipality}, República Dominicana
                </p>
              )}
              
              {/* Additional Dominican context */}
              {property.sector && (
                <p className="text-xs text-gray-500">
                  Sector: {property.sector}
                </p>
              )}
            </div>

            {/* Action button */}
            <button
              onClick={handleClick}
              className={`
                w-full mt-2 px-3 py-1.5 text-xs font-medium rounded-md
                ${colors.bg} ${colors.text} ${colors.hover}
                transition-colors duration-200
              `}
            >
              Ver Detalles
            </button>
          </div>
        </Popup>
      )}
    </>
  );
}

// Utility component for custom marker clustering
export function ClusterMarker({
  pointCount,
  longitude,
  latitude,
  onClick
}: {
  pointCount: number;
  longitude: number;
  latitude: number;
  onClick?: () => void;
}) {
  // Determine cluster size and color based on point count
  const getClusterStyle = (count: number) => {
    if (count < 10) {
      return {
        size: 'w-8 h-8',
        bg: 'bg-blue-500',
        text: 'text-xs'
      };
    } else if (count < 100) {
      return {
        size: 'w-10 h-10',
        bg: 'bg-yellow-500',
        text: 'text-sm'
      };
    } else {
      return {
        size: 'w-12 h-12',
        bg: 'bg-red-500',
        text: 'text-base'
      };
    }
  };

  const style = getClusterStyle(pointCount);

  return (
    <Marker
      longitude={longitude}
      latitude={latitude}
      anchor="center"
    >
      <div
        className={`
          ${style.size}
          ${style.bg}
          text-white
          rounded-full
          border-2 border-white
          flex items-center justify-center
          font-bold
          ${style.text}
          shadow-lg
          cursor-pointer
          hover:scale-110
          transition-transform duration-200
        `}
        onClick={onClick}
      >
        {pointCount > 999 ? '999+' : pointCount}
      </div>
    </Marker>
  );
}
