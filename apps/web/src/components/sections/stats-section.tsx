"use client"
import * as React from 'react'
import { useQuery } from '@tanstack/react-query'
import { Building2, Users, MapPin, TrendingUp, Sparkles } from 'lucide-react'
import { fetchPublicStats } from '@/lib/api/stats'
import { formatNumber, formatCurrency } from '@/lib/utils'

// Static configuration
const STATIC_CONFIG = {
  covered_provinces: 3,
  average_price: 2500000,
}

// Early Access thresholds
const EARLY_ACCESS_THRESHOLD = {
  min_properties: 100,
  min_users: 50,
}

export function StatsSection() {
  const { data: publicStats, isLoading } = useQuery({
    queryKey: ['public-stats'],
    queryFn: fetchPublicStats,
    staleTime: 5 * 60 * 1000, // 5 minutes cache
    refetchInterval: 5 * 60 * 1000, // Refetch every 5 minutes
    // Avoid network during server render of client components
    enabled: typeof window !== 'undefined',
  })

  // Check if we should show Early Access badge
  const isEarlyAccess = publicStats
    ? publicStats.active_properties < EARLY_ACCESS_THRESHOLD.min_properties ||
      publicStats.registered_users < EARLY_ACCESS_THRESHOLD.min_users
    : true

  // Prevent hydration mismatch: only render loading overlay after mount
  const [mounted, setMounted] = React.useState(false)
  React.useEffect(() => setMounted(true), [])

  // Hybrid stats: dynamic data from DB + static configuration
  const displayStats = [
    {
      icon: Building2,
      label: 'Propiedades Activas',
      value: isLoading || !publicStats
        ? '...'
        : formatNumber(publicStats.active_properties),
      description: 'En todo el país',
      color: 'text-primary',
    },
    {
      icon: Users,
      label: 'Usuarios Registrados',
      value: isLoading || !publicStats
        ? '...'
        : formatNumber(publicStats.registered_users),
      description: 'Y creciendo cada día',
      color: 'text-caribbean-coral',
    },
    {
      icon: MapPin,
      label: 'Ubicaciones',
      value: STATIC_CONFIG.covered_provinces.toString(),
      description: 'Provincias cubiertas',
      color: 'text-caribbean-blue',
    },
    {
      icon: TrendingUp,
      label: 'Precio Promedio',
      value: formatCurrency(STATIC_CONFIG.average_price, 'DOP'),
      description: 'En Santo Domingo',
      color: 'text-caribbean-palm',
    },
  ]

  return (
    <section className="py-24 bg-muted border-y border-border">
      <div className="container mx-auto px-4">
        <div className="text-center mb-16 space-y-4">
          <h2 className="text-4xl md:text-5xl font-black text-foreground tracking-tighter uppercase italic">
            El Mercado <span className="text-transparent bg-clip-text bg-gradient-lineage not-italic font-black">Inmobiliario</span>
          </h2>
          <p className="text-xl text-muted-foreground max-w-2xl mx-auto font-medium text-balance">
            Estadísticas en tiempo real del mercado inmobiliario más dinámico del Caribe
          </p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-8">
          {displayStats.map((stat, index) => {
            const Icon = stat.icon
            return (
              <div
                key={index}
                className="relative text-center p-8 rounded-3xl bg-card border border-border shadow-sm hover:shadow-emerald transition-all duration-300 group hover:-translate-y-2"
              >
                <div className="flex justify-center mb-6">
                  <div className="w-20 h-20 bg-primary/5 rounded-2xl flex items-center justify-center group-hover:bg-primary/10 transition-colors">
                    <Icon className={`w-10 h-10 ${stat.color} transition-transform duration-300 group-hover:scale-110`} />
                  </div>
                </div>

                <div className="space-y-3">
                  <div className={`text-4xl font-black tracking-tight ${stat.color} bg-clip-text text-transparent bg-gradient-to-r from-emerald-600 to-teal-500`}>{stat.value}</div>
                  <div className="text-lg font-bold text-foreground">{stat.label}</div>
                  <div className="text-sm font-medium text-muted-foreground">{stat.description}</div>
                </div>
                {mounted && isLoading && (
                  <div className="absolute inset-0 loading-shimmer rounded-3xl" />
                )}
              </div>
            )
          })}
        </div>

        <div className="mt-16 text-center">
          {isEarlyAccess ? (
            <div className="inline-flex items-center px-6 py-3 rounded-full bg-primary/10 dark:bg-primary/20 text-primary dark:text-primary text-sm font-bold border border-primary/20 dark:border-primary/30 shadow-sm">
              <Sparkles className="w-5 h-5 mr-2" />
              <span>Early Access - Únete a la comunidad pionera</span>
            </div>
          ) : (
            <div className="inline-flex items-center px-6 py-3 rounded-full bg-emerald-50 dark:bg-emerald-950/30 text-emerald-700 dark:text-emerald-400 text-sm font-bold border border-emerald-100 dark:border-emerald-900/50 shadow-sm">
              <TrendingUp className="w-5 h-5 mr-2" />
              <span>+12% de crecimiento en el último trimestre</span>
            </div>
          )}
        </div>
      </div>
    </section>
  )
}
