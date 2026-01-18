'use client'

import * as React from 'react'
import Link from 'next/link'
import Image from 'next/image'
import { motion } from 'framer-motion'
import { Heart, MapPin, Bed, Bath, Square, Camera, Star, Eye, Share2, Sparkles } from 'lucide-react'

import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { cn, formatCurrency, formatArea, timeAgo } from '@/lib/utils'
import { useImageLoad } from '@/hooks/use-image-load'
import { useFavorite } from '@/hooks/use-favorite'
// We'll import the verified badge directly or use a placeholder if the path is relative
// import verifiedBadge from '../../../assets/verified.png'

interface ModernPropertyCardProps {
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
  index?: number
  priority?: boolean
}

export function ModernPropertyCard({ property, variant = 'default', className, index = 0, priority = false }: ModernPropertyCardProps) {
  const mainImage = property.images?.find((img) => img.is_main) || property.images?.[0]
  const { isLoaded, onLoad, onError } = useImageLoad()
  const { isFavorite, toggleFavorite, isLoading: favoriteLoading } = useFavorite(property.id)

  const [isShareOpen, setIsShareOpen] = React.useState(false)
  const [isHovered, setIsHovered] = React.useState(false)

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

  // Stagger animation based on index
  const cardVariants = {
    hidden: { opacity: 0, y: 20 },
    visible: {
      opacity: 1,
      y: 0,
      transition: {
        duration: 0.5,
        delay: index * 0.1,
        ease: [0.21, 0.47, 0.32, 0.98] as const
      }
    }
  }

  return (
    <motion.div
      initial="hidden"
      animate="visible"
      variants={cardVariants}
      className={cn(
        'group relative flex flex-col w-full h-full rounded-3xl overflow-hidden',
        'bg-white/80 dark:bg-card/60 backdrop-blur-xl',
        'border border-white/20 dark:border-white/10 shadow-xl shadow-black/5',
        'transition-all duration-300 hover:shadow-2xl hover:shadow-primary/5 hover:-translate-y-1',
        'card-corner-glow',
        variant === 'featured' && 'ring-2 ring-primary/50 shadow-primary/10 card-corner-glow-featured',
        className
      )}
      onMouseEnter={() => setIsHovered(true)}
      onMouseLeave={() => setIsHovered(false)}
    >
      {/* Featured Gradient Border Effect */}
      {property.is_featured && (
        <div className="absolute inset-0 -z-10 bg-gradient-to-br from-primary/20 via-transparent to-transparent opacity-50" />
      )}

      {/* Image Section */}
      <div className="relative aspect-[4/3] overflow-hidden rounded-t-3xl">
        <Link href={propertyUrl as any} className="block w-full h-full cursor-pointer">
          {mainImage ? (
            <motion.div
              className="w-full h-full"
              whileHover={{ scale: 1.05 }}
              transition={{ duration: 0.6, ease: [0.33, 1, 0.68, 1] }}
            >
              <Image
                src={mainImage.public_url}
                alt={mainImage.alt_text || property.title}
                fill
                priority={priority}
                className={cn('object-cover', !isLoaded && 'opacity-0')}
                onLoad={onLoad}
                onError={onError}
                sizes="(max-width: 768px) 100vw, (max-width: 1200px) 50vw, 33vw"
              />
            </motion.div>
          ) : (
            <img
              src="/illustrations/property_placeholder.svg"
              alt="Propiedad sin fotos"
              className="absolute inset-0 w-full h-full object-cover"
            />
          )}
        </Link>

        {/* Gradient Overlay */}
        <div className="absolute inset-0 bg-gradient-to-t from-black/60 via-black/10 to-transparent opacity-60 group-hover:opacity-80 transition-opacity duration-300 pointer-events-none" />

        {/* Badges - Top Left */}
        <div className="absolute top-4 left-4 flex flex-wrap gap-2 z-10">
          <Badge
            variant={property.transaction_type === 'venta' ? 'default' : 'secondary'}
            className={cn(
              "backdrop-blur-md shadow-sm border-0 px-3 py-1 font-medium",
              property.transaction_type === 'venta'
                ? 'bg-primary/90 hover:bg-primary text-primary-foreground'
                : 'bg-white/90 hover:bg-white text-foreground'
            )}
          >
            {property.transaction_type === 'venta' ? 'Venta' : 'Alquiler'}
          </Badge>
          {property.is_featured && (
            <Badge className="bg-gold/90 hover:bg-gold text-foreground border-0 backdrop-blur-md">
              <Sparkles className="w-3 h-3 mr-1 fill-amber-950/20" />
              Destacada
            </Badge>
          )}
        </div>

        {/* Action Buttons - Top Right (Glassmorphism) */}
        <div className="absolute top-4 right-4 flex gap-2 z-10">
          <motion.button
            whileHover={{ scale: 1.1 }}
            whileTap={{ scale: 0.9 }}
            onClick={(e) => {
              e.preventDefault()
              handleShare()
            }}
            className="w-9 h-9 flex items-center justify-center rounded-full bg-black/20 backdrop-blur-md text-white hover:bg-white/90 hover:text-foreground transition-colors border border-white/10"
          >
            <Share2 className="w-4 h-4" />
          </motion.button>
          <motion.button
            whileHover={{ scale: 1.1 }}
            whileTap={{ scale: 0.9 }}
            onClick={(e) => {
              e.preventDefault()
              toggleFavorite()
            }}
            disabled={favoriteLoading}
            className={cn(
              "w-9 h-9 flex items-center justify-center rounded-full backdrop-blur-md transition-colors border border-white/10",
              isFavorite
                ? "bg-red-500 text-white hover:bg-red-600"
                : "bg-black/20 text-white hover:bg-white/90 hover:text-red-500"
            )}
          >
            <Heart className={cn("w-4 h-4", isFavorite && "fill-current")} />
          </motion.button>
        </div>

        {/* Verified Badge - Absolute positioning */}
        {isVerified && (
          <div className="absolute bottom-4 left-4 z-10">
            <div className="flex items-center gap-1.5 bg-emerald-dark/90 backdrop-blur-md text-white text-xs px-2.5 py-1 rounded-full border border-primary/30 shadow-lg">
              <span className="w-1.5 h-1.5 rounded-full bg-white animate-pulse" />
              Verificado
            </div>
          </div>
        )}

        {/* Image Count */}
        {property.images && property.images.length > 1 && (
          <div className="absolute bottom-4 right-4 z-10">
            <div className="bg-black/40 backdrop-blur-md text-white text-xs px-2.5 py-1 rounded-full flex items-center gap-1 border border-white/10">
              <Camera className="w-3 h-3" />
              <span>{property.images.length}</span>
            </div>
          </div>
        )}
      </div>

      {/* Content Section */}
      <Link href={propertyUrl as any} className="flex-1 flex flex-col p-5 gap-3 group-hover:bg-muted/50 transition-colors">

        {/* Price & Location */}
        <div>
          <div className="flex items-baseline justify-between mb-1">
            <h3 className="text-2xl font-bold text-foreground tracking-tight">
              {formatCurrency(property.price, property.currency)}
              {property.transaction_type === 'alquiler' && <span className="text-sm font-normal text-muted-foreground ml-1">/mes</span>}
            </h3>
          </div>
          <div className="flex items-center text-muted-foreground text-sm">
            <MapPin className="w-4 h-4 mr-1.5 text-primary flex-shrink-0" />
            <span className="truncate font-medium">
              {property.location.neighborhood
                ? `${property.location.neighborhood}, ${property.location.city || property.location.province}`
                : `${property.location.city || property.location.province}`}
            </span>
          </div>
        </div>

        {/* Title */}
        <h4 className="font-semibold text-foreground line-clamp-1 leading-snug group-hover:text-primary transition-colors">
          {property.title}
        </h4>

        {/* Specs Grid */}
        <div className="grid grid-cols-3 gap-2 py-3 border-t border-border mt-auto">
          <div className="flex flex-col items-center justify-center p-2 rounded-xl bg-muted/50 group-hover:bg-background transition-colors">
            <Bed className="w-5 h-5 text-muted-foreground mb-1" />
            <span className="text-xs font-semibold text-foreground">{property.bedrooms || '-'} Habs</span>
          </div>
          <div className="flex flex-col items-center justify-center p-2 rounded-xl bg-muted/50 group-hover:bg-background transition-colors">
            <Bath className="w-5 h-5 text-muted-foreground mb-1" />
            <span className="text-xs font-semibold text-foreground">{property.bathrooms || '-'} Baños</span>
          </div>
          <div className="flex flex-col items-center justify-center p-2 rounded-xl bg-muted/50 group-hover:bg-background transition-colors">
            <Square className="w-5 h-5 text-muted-foreground mb-1" />
            <span className="text-xs font-semibold text-foreground">{property.area_m2 ? formatArea(property.area_m2).replace('m²', 'm²') : '-'}</span>
          </div>
        </div>
      </Link>
    </motion.div>
  )
}
