'use client';

import React, { useMemo } from 'react';
import { Home, Building, TrendingUp, MapPin, Eye, Heart } from 'lucide-react';
import { Property } from '@/types/property';
import { formatPrice, formatNumber } from '@/lib/utils';

export interface MapStatsProps {
  /** Properties currently visible on the map */
  properties: Property[];
  /** Show detailed statistics */
  showDetailed?: boolean;
  /** Compact layout */
  compact?: boolean;
  /** Custom className */
  className?: string;
}

export function MapStats({
  properties,
  showDetailed = false,
  compact = false,
  className = ''
}: MapStatsProps) {
  // Calculate statistics
  const stats = useMemo(() => {
    if (properties.length === 0) {
      return {
        total: 0,
        forSale: 0,
        forRent: 0,
        avgPrice: 0,
        minPrice: 0,
        maxPrice: 0,
        propertyTypes: {},
        municipalities: {},
        totalViews: 0,
        featuredCount: 0
      };
    }

    const forSale = properties.filter(p => p.transaction_type === 'venta');
    const forRent = properties.filter(p => p.transaction_type === 'alquiler');
    
    const prices = properties.map(p => p.price).filter(p => p > 0);
    const avgPrice = prices.length > 0 ? prices.reduce((a, b) => a + b, 0) / prices.length : 0;
    const minPrice = prices.length > 0 ? Math.min(...prices) : 0;
    const maxPrice = prices.length > 0 ? Math.max(...prices) : 0;

    // Count property types
    const propertyTypes = properties.reduce((acc, property) => {
      acc[property.property_type] = (acc[property.property_type] || 0) + 1;
      return acc;
    }, {} as Record<string, number>);

    // Count municipalities
    const municipalities = properties.reduce((acc, property) => {
      if (property.municipality) {
        acc[property.municipality] = (acc[property.municipality] || 0) + 1;
      }
      return acc;
    }, {} as Record<string, number>);

    const totalViews = properties.reduce((sum, p) => sum + (p.views_count || 0), 0);
    const featuredCount = properties.filter(p => p.is_featured).length;

    return {
      total: properties.length,
      forSale: forSale.length,
      forRent: forRent.length,
      avgPrice,
      minPrice,
      maxPrice,
      propertyTypes,
      municipalities,
      totalViews,
      featuredCount
    };
  }, [properties]);

  // Get top property types
  const topPropertyTypes = useMemo(() => {
    return Object.entries(stats.propertyTypes)
      .sort(([, a], [, b]) => b - a)
      .slice(0, 3);
  }, [stats.propertyTypes]);

  // Get top municipalities
  const topMunicipalities = useMemo(() => {
    return Object.entries(stats.municipalities)
      .sort(([, a], [, b]) => b - a)
      .slice(0, 3);
  }, [stats.municipalities]);

  if (stats.total === 0) {
    return (
      <div className={`bg-white rounded-lg shadow-sm border p-4 ${className}`}>
        <div className="text-center text-gray-500">
          <MapPin className="w-8 h-8 mx-auto mb-2 opacity-50" />
          <p className="text-sm">No hay propiedades en esta área</p>
        </div>
      </div>
    );
  }

  if (compact) {
    return (
      <div className={`bg-white rounded-lg shadow-sm border p-3 ${className}`}>
        <div className="flex items-center justify-between text-sm">
          <div className="flex items-center space-x-4">
            <div className="flex items-center space-x-1">
              <Home className="w-4 h-4 text-blue-600" />
              <span className="font-medium">{formatNumber(stats.total)}</span>
            </div>
            <div className="text-gray-500">
              {stats.forSale > 0 && <span>{stats.forSale} venta</span>}
              {stats.forSale > 0 && stats.forRent > 0 && <span className="mx-1">•</span>}
              {stats.forRent > 0 && <span>{stats.forRent} alquiler</span>}
            </div>
          </div>
          {stats.avgPrice > 0 && (
            <div className="text-green-600 font-medium">
              Prom: {formatPrice(stats.avgPrice, 'DOP')}
            </div>
          )}
        </div>
      </div>
    );
  }

  return (
    <div className={`bg-white rounded-lg shadow-sm border ${className}`}>
      {/* Header */}
      <div className="p-4 border-b border-gray-100">
        <h3 className="font-semibold text-gray-900 flex items-center">
          <MapPin className="w-5 h-5 mr-2 text-blue-600" />
          Propiedades en el Mapa
        </h3>
      </div>

      {/* Main Stats */}
      <div className="p-4 space-y-4">
        {/* Total Properties */}
        <div className="grid grid-cols-3 gap-4">
          <div className="text-center">
            <div className="text-2xl font-bold text-blue-600">{formatNumber(stats.total)}</div>
            <div className="text-xs text-gray-500">Total</div>
          </div>
          <div className="text-center">
            <div className="text-2xl font-bold text-green-600">{formatNumber(stats.forSale)}</div>
            <div className="text-xs text-gray-500">En Venta</div>
          </div>
          <div className="text-center">
            <div className="text-2xl font-bold text-purple-600">{formatNumber(stats.forRent)}</div>
            <div className="text-xs text-gray-500">En Alquiler</div>
          </div>
        </div>

        {/* Price Statistics */}
        {stats.avgPrice > 0 && (
          <div className="space-y-2">
            <h4 className="text-sm font-medium text-gray-700 flex items-center">
              <TrendingUp className="w-4 h-4 mr-1" />
              Precios
            </h4>
            <div className="grid grid-cols-1 gap-2 text-sm">
              <div className="flex justify-between">
                <span className="text-gray-600">Promedio:</span>
                <span className="font-medium text-green-600">
                  {formatPrice(stats.avgPrice, 'DOP')}
                </span>
              </div>
              <div className="flex justify-between">
                <span className="text-gray-600">Rango:</span>
                <span className="font-medium">
                  {formatPrice(stats.minPrice, 'DOP')} - {formatPrice(stats.maxPrice, 'DOP')}
                </span>
              </div>
            </div>
          </div>
        )}

        {/* Property Types */}
        {topPropertyTypes.length > 0 && (
          <div className="space-y-2">
            <h4 className="text-sm font-medium text-gray-700 flex items-center">
              <Building className="w-4 h-4 mr-1" />
              Tipos de Propiedad
            </h4>
            <div className="space-y-1">
              {topPropertyTypes.map(([type, count]) => (
                <div key={type} className="flex justify-between items-center text-sm">
                  <span className="text-gray-600 capitalize">
                    {type.replace('_', ' ')}
                  </span>
                  <div className="flex items-center space-x-2">
                    <div className="w-16 bg-gray-200 rounded-full h-2">
                      <div
                        className="bg-blue-600 h-2 rounded-full"
                        style={{ width: `${(count / stats.total) * 100}%` }}
                      />
                    </div>
                    <span className="font-medium w-8 text-right">{count}</span>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Top Municipalities */}
        {showDetailed && topMunicipalities.length > 0 && (
          <div className="space-y-2">
            <h4 className="text-sm font-medium text-gray-700">
              Ubicaciones Principales
            </h4>
            <div className="space-y-1">
              {topMunicipalities.map(([municipality, count]) => (
                <div key={municipality} className="flex justify-between items-center text-sm">
                  <span className="text-gray-600">{municipality}</span>
                  <span className="font-medium">{count}</span>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Additional Stats */}
        {showDetailed && (
          <div className="pt-2 border-t border-gray-100">
            <div className="grid grid-cols-2 gap-4 text-sm">
              {stats.featuredCount > 0 && (
                <div className="flex items-center space-x-2">
                  <Heart className="w-4 h-4 text-red-500" />
                  <span className="text-gray-600">
                    {stats.featuredCount} destacadas
                  </span>
                </div>
              )}
              {stats.totalViews > 0 && (
                <div className="flex items-center space-x-2">
                  <Eye className="w-4 h-4 text-blue-500" />
                  <span className="text-gray-600">
                    {formatNumber(stats.totalViews)} vistas
                  </span>
                </div>
              )}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

// Hook for calculating map statistics
export function useMapStats(properties: Property[]) {
  return useMemo(() => {
    const stats = {
      total: properties.length,
      byTransactionType: properties.reduce((acc, p) => {
        acc[p.transaction_type] = (acc[p.transaction_type] || 0) + 1;
        return acc;
      }, {} as Record<string, number>),
      byPropertyType: properties.reduce((acc, p) => {
        acc[p.property_type] = (acc[p.property_type] || 0) + 1;
        return acc;
      }, {} as Record<string, number>),
      byMunicipality: properties.reduce((acc, p) => {
        if (p.municipality) {
          acc[p.municipality] = (acc[p.municipality] || 0) + 1;
        }
        return acc;
      }, {} as Record<string, number>),
      priceStats: (() => {
        const prices = properties.map(p => p.price).filter(p => p > 0);
        if (prices.length === 0) return null;
        
        const sorted = prices.sort((a, b) => a - b);
        return {
          min: sorted[0],
          max: sorted[sorted.length - 1],
          avg: prices.reduce((a, b) => a + b, 0) / prices.length,
          median: sorted[Math.floor(sorted.length / 2)]
        };
      })(),
      featuredCount: properties.filter(p => p.is_featured).length,
      totalViews: properties.reduce((sum, p) => sum + (p.views_count || 0), 0)
    };

    return stats;
  }, [properties]);
}
