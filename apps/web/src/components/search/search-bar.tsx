"use client"

import * as React from 'react'
import { useRouter, useSearchParams } from 'next/navigation'
import { Search, MapPin, Home, DollarSign } from 'lucide-react'

import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { cn } from '@/lib/utils'
import { dominican_provinces, property_types } from '@/lib/constants'

interface SearchBarProps {
  variant?: 'hero' | 'compact' | 'full'
  onSearch?: () => void
  className?: string
}

export function SearchBar({ variant = 'full', onSearch, className }: SearchBarProps) {
  const router = useRouter()
  const searchParams = useSearchParams()

  const [searchQuery, setSearchQuery] = React.useState(searchParams?.get('q') ?? '')
  const [location, setLocation] = React.useState(searchParams?.get('location') ?? '')
  const [propertyType, setPropertyType] = React.useState(searchParams?.get('type') ?? '')
  const [minPrice, setMinPrice] = React.useState(searchParams?.get('min_price') ?? '')
  const [maxPrice, setMaxPrice] = React.useState(searchParams?.get('max_price') ?? '')
  const [transaction, setTransaction] = React.useState(searchParams?.get('transaction') ?? 'venta')

  const handleSearch = () => {
    const params = new URLSearchParams()

    if (searchQuery) params.set('q', searchQuery)
    if (location) params.set('location', location)
    if (propertyType) params.set('type', propertyType)
    if (minPrice) params.set('min_price', minPrice)
    if (maxPrice) params.set('max_price', maxPrice)
    if (transaction) params.set('transaction', transaction)

    const queryString = params.toString()
    const url = queryString ? `/properties?${queryString}` : '/properties'
    router.push(url)
    onSearch?.()
  }

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter') handleSearch()
  }

  if (variant === 'compact') {
    return (
      <div className={cn('relative', className)}>
        <Search className="absolute left-3 top-1/2 -translate-y-1/2 text-muted-foreground w-4 h-4" />
        <Input
          placeholder="Buscar propiedades..."
          value={searchQuery}
          onChange={(e) => setSearchQuery(e.target.value)}
          onKeyDown={handleKeyDown}
          className="pl-10 pr-4"
        />
        <Button
          size="sm"
          className="absolute right-1 top-1/2 -translate-y-1/2 h-8"
          onClick={handleSearch}
        >
          <Search className="w-4 h-4" />
          <span className="sr-only">Buscar</span>
        </Button>
      </div>
    )
  }

  return (
    <div
      className={cn(
        'rounded-2xl p-6 border',
        variant === 'hero' ? 'glass shadow-2xl' : 'bg-white/95 backdrop-blur-sm shadow-xl',
        className,
      )}
    >
      <div className="mb-6">
        <div className="segmented">
          <button
            type="button"
            className={cn('segment', transaction === 'venta' && 'segment-active')}
            onClick={() => setTransaction('venta')}
          >
            Comprar
          </button>
          <button
            type="button"
            className={cn('segment', transaction === 'alquiler' && 'segment-active')}
            onClick={() => setTransaction('alquiler')}
          >
            Alquilar
          </button>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="relative">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 text-muted-foreground w-4 h-4" />
          <Input
            placeholder="¿Qué buscas?"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            onKeyDown={handleKeyDown}
            className="pl-10"
          />
        </div>

        <Select value={location || undefined} onValueChange={(v) => setLocation(v === 'any' ? '' : v)}>
          <SelectTrigger className="rounded-xl">
            <MapPin className="w-4 h-4 mr-2 text-muted-foreground" />
            <SelectValue placeholder="Ubicación" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="any">Todas las ubicaciones</SelectItem>
            {dominican_provinces.map((province) => (
              <SelectItem key={province.code} value={province.slug}>
                {province.name}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>

        <Select value={propertyType || undefined} onValueChange={(v) => setPropertyType(v === 'any' ? '' : v)}>
          <SelectTrigger className="rounded-xl">
            <Home className="w-4 h-4 mr-2 text-muted-foreground" />
            <SelectValue placeholder="Tipo" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="any">Todos los tipos</SelectItem>
            {property_types.map((type) => (
              <SelectItem key={type.value} value={type.value}>
                {type.label}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>

        <Select
          value={`${minPrice}-${maxPrice}`}
          onValueChange={(value) => {
            const [min, max] = value.split('-')
            setMinPrice(min)
            setMaxPrice(max)
          }}
        >
          <SelectTrigger className="rounded-xl">
            <DollarSign className="w-4 h-4 mr-2 text-muted-foreground" />
            <SelectValue placeholder="Precio" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="-">Cualquier precio</SelectItem>
            {(transaction === 'venta'
              ? [
                  { value: '0-1000000', label: 'Hasta RD$1M' },
                  { value: '1000000-3000000', label: 'RD$1M - RD$3M' },
                  { value: '3000000-5000000', label: 'RD$3M - RD$5M' },
                  { value: '5000000-10000000', label: 'RD$5M - RD$10M' },
                  { value: '10000000-', label: 'Más de RD$10M' },
                ]
              : [
                  { value: '0-15000', label: 'Hasta RD$15K' },
                  { value: '15000-30000', label: 'RD$15K - RD$30K' },
                  { value: '30000-50000', label: 'RD$30K - RD$50K' },
                  { value: '50000-100000', label: 'RD$50K - RD$100K' },
                  { value: '100000-', label: 'Más de RD$100K' },
                ]
            ).map((range) => (
              <SelectItem key={range.value} value={range.value}>
                {range.label}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      </div>

      <div className="mt-6">
        <Button onClick={handleSearch} size={variant === 'hero' ? 'lg' : 'default'} className="w-full rounded-xl">
          <Search className="w-4 h-4 mr-2" />
          Buscar Propiedades
        </Button>
      </div>
    </div>
  )
}
