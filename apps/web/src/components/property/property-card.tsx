'use client'

import * as React from 'react'
import Link from 'next/link'
import Image from 'next/image'
import { Heart, MapPin, Bed, Bath, Square, Camera, Star, Eye, Share2 } from 'lucide-react'

import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { cn, formatCurrency, formatArea, timeAgo } from '@/lib/utils'
import { useImageLoad } from '@/hooks/use-image-load'
import { useFavorite } from '@/hooks/use-favorite'
import verifiedBadge from '../../../assets/verified.png'

interface PropertyCardProps {
  property: {
    id: string
    title: string
    description?: string
    price: number
    currency: 'DOP' | 'USD'
    transaction_type: 'venta' | 'alquiler'
    property_type: string
    bedrooms?: number
    bathrooms?: number
    area_m2?: number
    location: {
      province: string
      city?: string
      neighborhood?: string
      full_address?: string
    }
    images?: Array<{
      id: string
      public_url: string
      alt_text?: string
      is_main: boolean
    }>
    features?: string[]
    created_at: string
    updated_at: string
    views_count?: number
    is_featured?: boolean
    agent?: {
      id: string
      name: string
      photo_url?: string
    }
  }
  variant?: 'default' | 'featured' | 'compact'
  className?: string
  priority?: boolean
}

export function PropertyCard({ property, variant = 'default', className, priority = false }: PropertyCardProps) {
  const mainImage = property.images?.find((img) => img.is_main) || property.images?.[0]
  const { isLoaded, onLoad, onError } = useImageLoad()
  const { isFavorite, toggleFavorite, isLoading: favoriteLoading } = useFavorite(property.id)

  const [isShareOpen, setIsShareOpen] = React.useState(false)

  const propertyUrl = `/properties/${property.id}`

  const handleShare = async () => {
    if (navigator.share) {
      try {
        await navigator.share({
          title: property.title,
          text: `${property.title} - ${formatCurrency(property.price, property.currency)}`,
          url: `${window.location.origin}${propertyUrl}`,
        })
      } catch (error) {
        console.error('Error sharing:', error)
      }
    } else {
      setIsShareOpen(!isShareOpen)
    }
  }

  const isVerified = property.features?.includes('verified')

  return (
    <div
      className={cn(
        'property-card group rounded-2xl overflow-hidden bg-card text-card-foreground',
        'border border-border/50 shadow-warm transition-all duration-500',
        'hover:shadow-warm-lg hover:border-primary/30 hover:-translate-y-2',
        'card-corner-glow',
        variant === 'featured' && 'ring-2 ring-primary/20 shadow-caribbean card-corner-glow-featured',
        className,
      )}
    >
      {/* Image */}
      <div className="relative aspect-[4/3] overflow-hidden">
        {mainImage ? (
          <Image
            src={mainImage.public_url}
            alt={mainImage.alt_text || property.title}
            fill
            priority={priority}
            className={cn('object-cover transition-transform duration-500', 'group-hover:scale-110', !isLoaded && 'opacity-0')}
            onLoad={onLoad}
            onError={onError}
            sizes="(max-width: 768px) 100vw, (max-width: 1200px) 50vw, 25vw"
          />
        ) : (
          <img
            src="/illustrations/property_placeholder.svg"
            alt="Propiedad sin fotos"
            className="absolute inset-0 w-full h-full object-cover"
          />
        )}

        {/* Overlay */}
        <div className="absolute inset-0 bg-gradient-to-t from-black/60 via-black/20 to-transparent opacity-60 group-hover:opacity-80 transition-opacity duration-300" />

        {/* Badges */}
        <div className="absolute top-4 left-4 flex flex-wrap gap-2">
          <Badge variant={property.transaction_type === 'venta' ? 'default' : 'secondary'} className="text-xs rounded-full px-3 py-1 font-bold shadow-sm backdrop-blur-md bg-card/90 text-card-foreground group-hover:bg-card transition-colors">
            {property.transaction_type === 'venta' ? 'En Venta' : 'En Alquiler'}
          </Badge>
          {property.is_featured && (
            <Badge className="text-xs rounded-full px-3 py-1 bg-gradient-brand text-white border-none shadow-glow">
              <Star className="w-3 h-3 mr-1 fill-current" />
              Destacada
            </Badge>
          )}
        </div>

        {/* Verified badge */}
        {isVerified && (
          <div className="absolute top-4 right-4">
            <div className="relative w-8 h-8 rounded-full bg-white/20 backdrop-blur-md p-1">
              <Image src={verifiedBadge} alt="Propiedad verificada" fill className="object-contain drop-shadow" />
            </div>
          </div>
        )}

        {/* Image Count */}
        {property.images && property.images.length > 1 && (
          <div className="absolute top-4 right-4 mt-10 bg-black/40 backdrop-blur-md text-white text-xs px-2.5 py-1 rounded-full flex items-center border border-white/20">
            <Camera className="w-3 h-3 mr-1" />
            {property.images.length}
          </div>
        )}

        {/* Actions */}
        <div className="absolute bottom-4 right-4 flex gap-2 translate-y-4 opacity-0 group-hover:opacity-100 group-hover:translate-y-0 transition-all duration-300">
          <Button
            size="sm"
            variant="secondary"
            className="h-9 w-9 p-0 bg-white/90 hover:bg-white rounded-full shadow-lg hover:scale-110 transition-transform"
            onClick={(e) => {
              e.preventDefault()
              handleShare()
            }}
          >
            <Share2 className="w-4 h-4 text-foreground" />
            <span className="sr-only">Compartir</span>
          </Button>

          <Button
            size="sm"
            variant={isFavorite ? 'default' : 'secondary'}
            className={cn(
              'h-9 w-9 p-0 rounded-full shadow-lg hover:scale-110 transition-transform',
              isFavorite ? 'bg-coral text-white hover:bg-coral-dark' : 'bg-white/90 hover:bg-white text-foreground'
            )}
            onClick={(e) => {
              e.preventDefault()
              toggleFavorite()
            }}
            disabled={favoriteLoading}
          >
            <Heart className={cn('w-4 h-4', isFavorite && 'fill-current')} />
            <span className="sr-only">{isFavorite ? 'Quitar de favoritos' : 'Agregar a favoritos'}</span>
          </Button>
        </div>
      </div>

      {/* Content */}
      <Link
        href={`/properties/${property.id}`}
        className="block p-5 space-y-4 focus-visible:outline-none"
      >
        {/* Price and Title */}
        <div className="space-y-1">
          <div className="flex items-center justify-between">
            <div className="text-2xl font-display font-semibold tracking-tight text-transparent bg-clip-text bg-gradient-brand">
              {formatCurrency(property.price, property.currency)}
            </div>
            {property.transaction_type === 'alquiler' && <div className="text-sm font-medium text-muted-foreground/80">/mes</div>}
          </div>

          <h3 className="font-display font-semibold text-lg text-foreground line-clamp-2 leading-snug group-hover:text-primary transition-colors">
            {property.title}
          </h3>
        </div>

        {/* Location */}
        <div className="flex items-center text-sm text-muted-foreground">
          <MapPin className="w-4 h-4 mr-1.5 flex-shrink-0 text-primary" />
          <span className="truncate font-medium">
            {property.location.neighborhood
              ? `${property.location.neighborhood}, ${property.location.city || property.location.province}`
              : `${property.location.city || property.location.province}`}
          </span>
        </div>

        {/* Property Details */}
        <div className="flex items-center gap-4 text-sm font-medium text-muted-foreground py-3 border-y border-border">
          {property.bedrooms && (
            <div className="flex items-center">
              <Bed className="w-4 h-4 mr-1.5 text-primary/70" />
              <span>{property.bedrooms} habs</span>
            </div>
          )}
          {property.bathrooms && (
            <div className="flex items-center">
              <Bath className="w-4 h-4 mr-1.5 text-primary/70" />
              <span>{property.bathrooms} baños</span>
            </div>
          )}
          {property.area_m2 && (
            <div className="flex items-center">
              <Square className="w-4 h-4 mr-1.5 text-primary/70" />
              <span>{formatArea(property.area_m2)}</span>
            </div>
          )}
        </div>

        {/* Footer */}
        <div className="flex items-center justify-between pt-1">
          <div className="text-xs font-semibold text-muted-foreground/70 uppercase tracking-widest">{timeAgo(property.updated_at)}</div>
          {property.views_count && (
            <div className="flex items-center text-xs font-medium text-muted-foreground bg-muted px-2 py-1 rounded-full">
              <Eye className="w-3 h-3 mr-1" />
              <span>{property.views_count}</span>
            </div>
          )}
        </div>
      </Link>
    </div>
  )
}
