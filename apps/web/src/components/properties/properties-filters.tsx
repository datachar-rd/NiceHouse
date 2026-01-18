'use client'

import * as React from 'react'
import { useRouter, useSearchParams } from 'next/navigation'
import { motion, AnimatePresence } from 'framer-motion'
import {
  Search,
  MapPin,
  Home,
  DollarSign,
  X,
  SlidersHorizontal,
  ChevronDown,
  BedDouble,
  Bath,
  Maximize
} from 'lucide-react'

import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Badge } from '@/components/ui/badge'
import { Separator } from '@/components/ui/separator'
import { cn, formatCurrency } from '@/lib/utils'
import { dominican_provinces, property_types } from '@/lib/constants'

interface PropertiesFiltersProps {
  searchParams: {
    q?: string
    location?: string
    type?: string
    transaction?: 'venta' | 'alquiler'
    min_price?: string
    max_price?: string
    bedrooms?: string
    bathrooms?: string
    min_area?: string
    max_area?: string
  }
}

export function PropertiesFilters({ searchParams }: PropertiesFiltersProps) {
  const router = useRouter()
  const currentSearchParams = useSearchParams()
  const [isExpanded, setIsExpanded] = React.useState(false)

  const [filters, setFilters] = React.useState({
    q: searchParams.q || '',
    location: searchParams.location || '',
    type: searchParams.type || '',
    transaction: (searchParams.transaction as 'venta' | 'alquiler') || 'venta',
    min_price: searchParams.min_price || '',
    max_price: searchParams.max_price || '',
    bedrooms: searchParams.bedrooms || '',
    bathrooms: searchParams.bathrooms || '',
    min_area: searchParams.min_area || '',
    max_area: searchParams.max_area || '',
  })

  const setAndApply = (patch: Partial<typeof filters>) => {
    setFilters((prev) => ({ ...prev, ...patch }))
  }

  const applyFilters = () => {
    const params = new URLSearchParams()
    Object.entries(filters).forEach(([key, value]) => {
      if (value) params.set(key, value as string)
    })
    const queryString = params.toString()
    router.push(queryString ? `/properties?${queryString}` : '/properties')
  }

  const clearFilters = () => {
    setFilters({
      q: '',
      location: '',
      type: '',
      transaction: 'venta',
      min_price: '',
      max_price: '',
      bedrooms: '',
      bathrooms: '',
      min_area: '',
      max_area: '',
    })
    router.push('/properties')
  }

  const activeFiltersCount = React.useMemo(() => {
    return Object.entries(filters).filter(([key, value]) => {
      if (key === 'transaction') return false
      return Boolean(value)
    }).length
  }, [filters])

  return (
    <div className="w-full mx-auto">
      <motion.div 
        layout
        className="relative bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-3xl shadow-xl shadow-slate-200/50 dark:shadow-black/20 overflow-hidden"
      >
        {/* Top Bar: Transaction Type + Search + Basic Filters */}
        <div className="p-4 flex flex-col lg:flex-row gap-4 items-center">
          
          {/* Transaction Toggle Pill */}
          <div className="flex bg-slate-100 dark:bg-slate-800 p-1 rounded-full shrink-0 relative">
            <motion.div 
              layoutId="pill-bg"
              className={cn(
                "absolute inset-y-1 rounded-full shadow-sm bg-white dark:bg-slate-700",
                filters.transaction === 'venta' ? "left-1 right-1/2" : "left-1/2 right-1"
              )}
              transition={{ type: "spring", bounce: 0.2, duration: 0.6 }}
            />
            <button
              onClick={() => setAndApply({ transaction: 'venta' })}
              className={cn(
                "relative z-10 px-6 py-2 text-sm font-semibold rounded-full transition-colors",
                filters.transaction === 'venta' ? "text-slate-900 dark:text-white" : "text-slate-500 dark:text-slate-400 hover:text-slate-700"
              )}
            >
              Comprar
            </button>
            <button
              onClick={() => setAndApply({ transaction: 'alquiler' })}
              className={cn(
                "relative z-10 px-6 py-2 text-sm font-semibold rounded-full transition-colors",
                filters.transaction === 'alquiler' ? "text-slate-900 dark:text-white" : "text-slate-500 dark:text-slate-400 hover:text-slate-700"
              )}
            >
              Alquilar
            </button>
          </div>

          <Separator orientation="vertical" className="hidden lg:block h-10" />

          {/* Main Inputs Grid - Compact */}
          <div className="grid grid-cols-1 md:grid-cols-3 gap-3 w-full">
            {/* Search Input */}
            <div className="relative group">
              <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400 group-focus-within:text-primary transition-colors" />
              <Input
                placeholder="Buscar por zona, ID..."
                value={filters.q}
                onChange={(e) => setAndApply({ q: e.target.value })}
                className="pl-10 h-11 border-transparent bg-slate-50 dark:bg-slate-800 focus:bg-white dark:focus:bg-slate-900 focus:border-primary/20 hover:bg-slate-100 dark:hover:bg-slate-800/80 rounded-2xl transition-all"
              />
            </div>

            {/* Location Select */}
            <Select
              value={filters.location || undefined}
              onValueChange={(value) => setAndApply({ location: value === 'any' ? '' : value })}
            >
              <SelectTrigger className="h-11 border-transparent bg-slate-50 dark:bg-slate-800 hover:bg-slate-100 dark:hover:bg-slate-800/80 rounded-2xl px-3 text-slate-600 dark:text-slate-300">
                <div className="flex items-center gap-2 truncate">
                  <MapPin className="w-4 h-4 text-primary shrink-0" />
                  <span className="truncate">{
                    filters.location 
                      ? dominican_provinces.find(p => p.slug === filters.location)?.name 
                      : "Todas las ubicaciones"
                  }</span>
                </div>
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="any">Todas las ubicaciones</SelectItem>
                {dominican_provinces.map((p) => (
                  <SelectItem key={p.code} value={p.slug}>
                    {p.name}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>

            {/* Type Select */}
            <Select value={filters.type || undefined} onValueChange={(v) => setAndApply({ type: v === 'any' ? '' : v })}>
              <SelectTrigger className="h-11 border-transparent bg-slate-50 dark:bg-slate-800 hover:bg-slate-100 dark:hover:bg-slate-800/80 rounded-2xl px-3 text-slate-600 dark:text-slate-300">
                <div className="flex items-center gap-2 truncate">
                  <Home className="w-4 h-4 text-primary shrink-0" />
                  <span className="truncate">{
                    filters.type 
                      ? property_types.find(t => t.value === filters.type)?.label 
                      : "Tipo de propiedad"
                  }</span>
                </div>
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="any">Todos los tipos</SelectItem>
                {property_types.map((t) => (
                  <SelectItem key={t.value} value={t.value}>
                    {t.label}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>

          <div className="flex gap-2 w-full lg:w-auto">
             <Button 
              variant="outline"
              onClick={() => setIsExpanded(!isExpanded)}
              className={cn(
                "h-11 rounded-2xl border-slate-200 dark:border-slate-700 gap-2 flex-1 lg:flex-none",
                (isExpanded || activeFiltersCount > 0) && "border-primary/50 text-primary bg-primary/5"
              )}
            >
              <SlidersHorizontal className="w-4 h-4" />
              <span className="hidden sm:inline">Filtros</span>
              {activeFiltersCount > 0 && (
                <Badge variant="secondary" className="h-5 px-1.5 min-w-[1.25rem] text-[10px] bg-primary text-white">
                  {activeFiltersCount}
                </Badge>
              )}
              <ChevronDown className={cn("w-4 h-4 transition-transform duration-300", isExpanded && "rotate-180")} />
            </Button>

            <Button 
              onClick={applyFilters}
              className="h-11 rounded-2xl px-8 bg-primary hover:bg-primary/90 text-white shadow-lg shadow-primary/20 flex-1 lg:flex-none"
            >
              Buscar
            </Button>
          </div>
        </div>

        {/* Expanded Filters Section */}
        <AnimatePresence>
          {isExpanded && (
            <motion.div
              initial={{ height: 0, opacity: 0 }}
              animate={{ height: 'auto', opacity: 1 }}
              exit={{ height: 0, opacity: 0 }}
              transition={{ duration: 0.3, ease: 'easeInOut' }}
              className="overflow-hidden bg-slate-50/50 dark:bg-slate-900/50 border-t border-slate-100 dark:border-slate-800"
            >
              <div className="p-6 grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
                
                {/* Price Range */}
                <div className="space-y-3">
                  <Label className="text-xs font-semibold uppercase text-slate-500 tracking-wider">Rango de Precio</Label>
                  <div className="flex items-center gap-2">
                    <div className="relative flex-1">
                      <DollarSign className="absolute left-3 top-1/2 -translate-y-1/2 w-3.5 h-3.5 text-slate-400" />
                      <Input 
                        type="number" 
                        placeholder="Min" 
                        value={filters.min_price}
                        onChange={(e) => setAndApply({ min_price: e.target.value })}
                        className="pl-8 h-10 rounded-xl bg-white dark:bg-slate-800 border-slate-200 dark:border-slate-700"
                      />
                    </div>
                    <span className="text-slate-400">-</span>
                    <div className="relative flex-1">
                      <DollarSign className="absolute left-3 top-1/2 -translate-y-1/2 w-3.5 h-3.5 text-slate-400" />
                      <Input 
                        type="number" 
                        placeholder="Max" 
                        value={filters.max_price}
                        onChange={(e) => setAndApply({ max_price: e.target.value })}
                        className="pl-8 h-10 rounded-xl bg-white dark:bg-slate-800 border-slate-200 dark:border-slate-700"
                      />
                    </div>
                  </div>
                </div>

                {/* Rooms */}
                <div className="space-y-3">
                  <Label className="text-xs font-semibold uppercase text-slate-500 tracking-wider">Distribución</Label>
                  <div className="grid grid-cols-2 gap-2">
                    <Select value={filters.bedrooms || undefined} onValueChange={(v) => setAndApply({ bedrooms: v === 'any' ? '' : v })}>
                      <SelectTrigger className="h-10 rounded-xl bg-white dark:bg-slate-800 border-slate-200 dark:border-slate-700">
                        <div className="flex items-center gap-2">
                          <BedDouble className="w-3.5 h-3.5 text-slate-400" />
                          <span className="text-sm truncate">{filters.bedrooms ? `${filters.bedrooms}+ Habs` : 'Habitaciones'}</span>
                        </div>
                      </SelectTrigger>
                      <SelectContent>
                        <SelectItem value="any">Cualquiera</SelectItem>
                        <SelectItem value="1">1+</SelectItem>
                        <SelectItem value="2">2+</SelectItem>
                        <SelectItem value="3">3+</SelectItem>
                        <SelectItem value="4">4+</SelectItem>
                        <SelectItem value="5">5+</SelectItem>
                      </SelectContent>
                    </Select>

                    <Select value={filters.bathrooms || undefined} onValueChange={(v) => setAndApply({ bathrooms: v === 'any' ? '' : v })}>
                      <SelectTrigger className="h-10 rounded-xl bg-white dark:bg-slate-800 border-slate-200 dark:border-slate-700">
                        <div className="flex items-center gap-2">
                          <Bath className="w-3.5 h-3.5 text-slate-400" />
                          <span className="text-sm truncate">{filters.bathrooms ? `${filters.bathrooms}+ Baños` : 'Baños'}</span>
                        </div>
                      </SelectTrigger>
                      <SelectContent>
                        <SelectItem value="any">Cualquiera</SelectItem>
                        <SelectItem value="1">1+</SelectItem>
                        <SelectItem value="2">2+</SelectItem>
                        <SelectItem value="3">3+</SelectItem>
                      </SelectContent>
                    </Select>
                  </div>
                </div>

                {/* Area */}
                <div className="space-y-3">
                  <Label className="text-xs font-semibold uppercase text-slate-500 tracking-wider">Área (m²)</Label>
                  <div className="flex items-center gap-2">
                    <div className="relative flex-1">
                      <Maximize className="absolute left-3 top-1/2 -translate-y-1/2 w-3.5 h-3.5 text-slate-400" />
                      <Input 
                        type="number" 
                        placeholder="Min" 
                        value={filters.min_area}
                        onChange={(e) => setAndApply({ min_area: e.target.value })}
                        className="pl-8 h-10 rounded-xl bg-white dark:bg-slate-800 border-slate-200 dark:border-slate-700"
                      />
                    </div>
                    <span className="text-slate-400">-</span>
                    <div className="relative flex-1">
                      <Maximize className="absolute left-3 top-1/2 -translate-y-1/2 w-3.5 h-3.5 text-slate-400" />
                      <Input 
                        type="number" 
                        placeholder="Max" 
                        value={filters.max_area}
                        onChange={(e) => setAndApply({ max_area: e.target.value })}
                        className="pl-8 h-10 rounded-xl bg-white dark:bg-slate-800 border-slate-200 dark:border-slate-700"
                      />
                    </div>
                  </div>
                </div>

                 {/* Actions */}
                 <div className="flex items-end justify-end">
                    <Button 
                      variant="ghost" 
                      onClick={clearFilters}
                      className="text-slate-500 hover:text-destructive hover:bg-destructive/10 -ml-2 h-10 px-4 rounded-xl"
                    >
                      Limpiar todo
                    </Button>
                 </div>

              </div>
            </motion.div>
          )}
        </AnimatePresence>
      </motion.div>
    </div>
  )
}