"use client"

import { useQuery } from '@tanstack/react-query'
import Link from 'next/link'
import { ArrowRight } from 'lucide-react'

import { Button } from '@/components/ui/button'
import { PropertyCard } from '@/components/property/property-card'
import { PropertyCardSkeleton } from '@/components/skeletons/property-card-skeleton'
import { fetchFeaturedProperties } from '@/lib/api/properties'

export function FeaturedProperties() {
  const {
    data: properties,
    isLoading,
    error,
  } = useQuery({
    queryKey: ['featured-properties'],
    queryFn: fetchFeaturedProperties,
    staleTime: 5 * 60 * 1000,
  })

  if (isLoading) {
    return (
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-6">
        {Array.from({ length: 8 }).map((_, i) => (
          <PropertyCardSkeleton key={i} />
        ))}
      </div>
    )
  }

  if (error) {
    return (
      <div className="text-center py-12">
        <p className="text-muted-foreground mb-4">
          No pudimos cargar las propiedades destacadas en este momento.
        </p>
        <Button variant="outline" onClick={() => window.location.reload()}>
          Intentar de nuevo
        </Button>
      </div>
    )
  }

  if (!properties || properties.length === 0) {
    return (
      <div className="text-center py-12">
        <p className="text-muted-foreground mb-4">
          No hay propiedades destacadas disponibles en este momento.
        </p>
        <Button asChild>
          <Link href="/properties">
            Ver todas las propiedades
            <ArrowRight className="w-4 h-4 ml-2" />
          </Link>
        </Button>
      </div>
    )
  }

  return (
    <>
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-6">
        {properties.map((property) => (
          <PropertyCard key={property.id} property={property} variant="featured" />
        ))}
      </div>

      <div className="text-center mt-12">
        <Button size="lg" asChild>
          <Link href="/properties">
            Ver todas las propiedades
            <ArrowRight className="w-4 h-4 ml-2" />
          </Link>
        </Button>
      </div>
    </>
  )
}

