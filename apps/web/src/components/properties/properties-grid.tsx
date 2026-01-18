'use client'

import * as React from 'react'
import { useQuery } from '@tanstack/react-query'
import { useRouter, useSearchParams } from 'next/navigation'
import { Grid, List, SlidersHorizontal, ArrowUpDown } from 'lucide-react'

import { Button } from '@/components/ui/button'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { ModernPropertyCard } from '@/components/property/modern-property-card'
import { PropertyCardSkeleton } from '@/components/skeletons/property-card-skeleton'
import { Pagination } from '@/components/ui/pagination'
import { searchProperties, type PropertySearchParams } from '@/lib/api/properties'
import { cn } from '@/lib/utils'

interface PropertiesGridProps {
  searchParams: {
    q?: string
    location?: string
    type?: string
    transaction?: 'venta' | 'alquiler'
    min_price?: string
    max_price?: string
    bedrooms?: string
    bathrooms?: string
    page?: string
    sort?: string
  }
}

export function PropertiesGrid({ searchParams }: PropertiesGridProps) {
  const router = useRouter()
  const currentSearchParams = useSearchParams()
  const [viewMode, setViewMode] = React.useState<'grid' | 'list'>('grid')
  const [showFilters, setShowFilters] = React.useState(false)

  // Build search parameters
  const queryParams: PropertySearchParams = {
    q: searchParams.q,
    location: searchParams.location,
    type: searchParams.type,
    transaction: searchParams.transaction,
    min_price: searchParams.min_price ? parseInt(searchParams.min_price) : undefined,
    max_price: searchParams.max_price ? parseInt(searchParams.max_price) : undefined,
    bedrooms: searchParams.bedrooms ? parseInt(searchParams.bedrooms) : undefined,
    bathrooms: searchParams.bathrooms ? parseInt(searchParams.bathrooms) : undefined,
    page: searchParams.page ? parseInt(searchParams.page) : 1,
    sort: searchParams.sort as any || 'date_desc',
    limit: 12
  }

  // Fetch properties
  const { 
    data, 
    isLoading, 
    error 
  } = useQuery({
    queryKey: ['properties', queryParams],
    queryFn: () => searchProperties(queryParams),
    staleTime: 2 * 60 * 1000, // 2 minutes
  })

  // Handle sort change
  const handleSortChange = (sortValue: string) => {
    const params = new URLSearchParams(currentSearchParams?.toString() ?? '')
    params.set('sort', sortValue)
    params.delete('page') // Reset to first page
    router.push(`/properties?${params.toString()}` as any)
  }

  // Handle page change
  const handlePageChange = (page: number) => {
    const params = new URLSearchParams(currentSearchParams?.toString() ?? '')
    params.set('page', page.toString())
    router.push(`/properties?${params.toString()}` as any)
  }

  if (error) {
    return (
      <div className="text-center py-12">
        <p className="text-muted-foreground mb-4">
          Error al cargar las propiedades. Intenta de nuevo.
        </p>
        <Button 
          variant="outline" 
          onClick={() => window.location.reload()}
        >
          Recargar
        </Button>
      </div>
    )
  }

  return (
    <div className="space-y-6">
      {/* Results Header */}
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
        <div className="text-sm text-muted-foreground">
          {isLoading ? (
            <div className="h-5 bg-muted rounded w-40 animate-pulse" />
          ) : (
            <span>
              {data?.total ? (
                `Mostrando ${((data.page - 1) * data.limit) + 1}-${Math.min(data.page * data.limit, data.total)} de ${data.total} propiedades`
              ) : (
                'No se encontraron propiedades'
              )}
            </span>
          )}
        </div>
        
        <div className="flex items-center gap-3">
          {/* View Toggle */}
          <div className="flex items-center border rounded-lg">
            <Button
              variant={viewMode === 'grid' ? 'default' : 'ghost'}
              size="sm"
              onClick={() => setViewMode('grid')}
              className="rounded-r-none"
            >
              <Grid className="w-4 h-4" />
              <span className="sr-only">Vista de cuadrícula</span>
            </Button>
            <Button
              variant={viewMode === 'list' ? 'default' : 'ghost'}
              size="sm"
              onClick={() => setViewMode('list')}
              className="rounded-l-none border-l"
            >
              <List className="w-4 h-4" />
              <span className="sr-only">Vista de lista</span>
            </Button>
          </div>

          {/* Sort */}
          <Select 
            value={searchParams.sort || 'date_desc'} 
            onValueChange={handleSortChange}
          >
            <SelectTrigger className="w-48">
              <ArrowUpDown className="w-4 h-4 mr-2" />
              <SelectValue placeholder="Ordenar por" />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="date_desc">Más recientes</SelectItem>
              <SelectItem value="date_asc">Más antiguos</SelectItem>
              <SelectItem value="price_asc">Precio: menor a mayor</SelectItem>
              <SelectItem value="price_desc">Precio: mayor a menor</SelectItem>
              <SelectItem value="area_desc">Área: mayor a menor</SelectItem>
              <SelectItem value="area_asc">Área: menor a mayor</SelectItem>
            </SelectContent>
          </Select>

          {/* Mobile Filters Toggle */}
          <Button
            variant="outline"
            size="sm"
            className="lg:hidden"
            onClick={() => setShowFilters(!showFilters)}
          >
            <SlidersHorizontal className="w-4 h-4 mr-2" />
            Filtros
          </Button>
        </div>
      </div>

      {/* Properties Grid */}
      {isLoading ? (
        <div className={cn(
          'grid gap-6',
          viewMode === 'grid' 
            ? 'grid-cols-1 md:grid-cols-2 xl:grid-cols-3' 
            : 'grid-cols-1'
        )}>
          {Array.from({ length: 9 }).map((_, i) => (
            <PropertyCardSkeleton key={i} />
          ))}
        </div>
      ) : data?.properties && data.properties.length > 0 ? (
        <>
          <div className={cn(
            'grid gap-6',
            viewMode === 'grid' 
              ? 'grid-cols-1 md:grid-cols-2 xl:grid-cols-3' 
              : 'grid-cols-1'
          )}>
            {data.properties.map((property, index) => (
              <ModernPropertyCard
                key={property.id}
                property={property}
                index={index}
                variant={viewMode === 'list' ? 'compact' : 'default'}
                priority={index < 4}
              />
            ))}
          </div>

          {/* Pagination */}
          {data.total_pages > 1 && (
            <div className="flex justify-center mt-8">
              <Pagination
                currentPage={data.page}
                totalPages={data.total_pages}
                onPageChange={handlePageChange}
                hasNext={data.has_next}
                hasPrev={data.has_prev}
              />
            </div>
          )}
        </>
      ) : (
        <div className="text-center py-12">
          <div className="text-6xl mb-4">🏠</div>
          <h3 className="text-lg font-semibold text-foreground mb-2">
            No se encontraron propiedades
          </h3>
          <p className="text-muted-foreground mb-6 max-w-md mx-auto">
            Intenta ajustar tus filtros de búsqueda o explora otras ubicaciones.
          </p>
          <Button 
            variant="outline" 
            onClick={() => router.push('/properties')}
          >
            Ver todas las propiedades
          </Button>
        </div>
      )}
    </div>
  )
}
