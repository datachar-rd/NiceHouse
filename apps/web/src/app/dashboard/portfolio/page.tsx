'use client'

import * as React from 'react'
import Link from 'next/link'
import { useQuery } from '@tanstack/react-query'
import {
  Plus,
  TrendingUp,
  TrendingDown,
  Building2,
  DollarSign,
  Percent,
  Home,
  Calculator,
} from 'lucide-react'

import { Button } from '@/components/ui/button'
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from '@/components/ui/card'
import { Skeleton } from '@/components/ui/skeleton'
import { Badge } from '@/components/ui/badge'
import {
  fetchPortfolioSummary,
  type PortfolioProperty,
  type PortfolioPropertyListItem,
} from '@/lib/api/portfolio'
import { formatCurrency, cn } from '@/lib/utils'

// ============================================================================
// StatCard Component
// ============================================================================

interface StatCardProps {
  title: string
  value: string
  description?: string
  icon: React.ElementType
  trend?: 'up' | 'down' | 'neutral'
  trendValue?: string
}

function StatCard({
  title,
  value,
  description,
  icon: Icon,
  trend,
  trendValue,
}: StatCardProps) {
  return (
    <Card className="border-[#45E9CD]/40 bg-[#45E9CD]/5 shadow-sm rounded-xl transition-all duration-300 hover:shadow-md hover:border-[#45E9CD]/70 hover:-translate-y-0.5">
      <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
        <CardTitle className="text-sm font-bold text-muted-foreground/80 uppercase tracking-wide">
          {title}
        </CardTitle>
        <Icon className="h-4 w-4 text-[#45E9CD]" />
      </CardHeader>
      <CardContent>
        <div className="text-2xl font-black tracking-tight text-foreground">{value}</div>
        {(description || trendValue) && (
          <div className="flex items-center gap-1 mt-1">
            {trend && trendValue && (
              <>
                {trend === 'up' && (
                  <TrendingUp className="h-3 w-3 text-[#45E9CD]" />
                )}
                {trend === 'down' && (
                  <TrendingDown className="h-3 w-3 text-red-600" />
                )}
                <span
                  className={cn(
                    'text-xs font-medium',
                    trend === 'up' && 'text-[#45E9CD]',
                    trend === 'down' && 'text-red-600',
                    trend === 'neutral' && 'text-muted-foreground'
                  )}
                >
                  {trendValue}
                </span>
              </>
            )}
            {description && (
              <p className="text-xs text-muted-foreground font-medium">{description}</p>
            )}
          </div>
        )}
      </CardContent>
    </Card>
  )
}

// ============================================================================
// PropertyCard Component
// ============================================================================

interface PropertyCardProps {
  property: PortfolioPropertyListItem
}

function PropertyCard({ property }: PropertyCardProps) {
  const location = [property.city, property.province].filter(Boolean).join(', ')
  const currentValue = property.current_estimated_value ?? property.purchase_price
  const appreciationPct = property.appreciation_pct ?? 0
  // Note: cap_rate is not in list item, so we remove it or check if we need to add it to backend.
  // The design doesn't explicitly require cap rate in the summary card based on the screenshot,
  // but the code had it. If it's 0/undefined, it won't show.
  // The backend list item does NOT have cap_rate.
  
  const monthlyCashFlow = property.monthly_cash_flow

  // Determine badge based on purpose
  const getBadgeInfo = () => {
    if (property.is_rented) {
      return { label: 'Alquilada', variant: 'success' as const }
    }
    if (property.purpose === 'primary_residence') {
      return { label: 'Residencia', variant: 'secondary' as const }
    }
    return { label: 'Inversion', variant: 'default' as const }
  }

  const badgeInfo = getBadgeInfo()

  // Use API-provided value only, default to 0 if not available
  const absoluteAppreciation = property.appreciation_absolute ?? 0

  return (
    <Link href={`/dashboard/portfolio/${property.id}`}>
      <Card className="border-[#45E9CD]/30 bg-[#45E9CD]/5 shadow-sm rounded-xl transition-all duration-300 hover:shadow-md hover:border-[#45E9CD]/60 hover:-translate-y-1 cursor-pointer">
        <CardHeader className="pb-2">
          <div className="flex items-start justify-between">
            <div className="space-y-1">
              <CardTitle className="text-base font-bold">{property.name}</CardTitle>
              {location && (
                <CardDescription className="text-sm font-medium text-muted-foreground/80">{location}</CardDescription>
              )}
            </div>
            <Badge variant={badgeInfo.variant}>{badgeInfo.label}</Badge>
          </div>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-2 gap-4">
            {/* Current Value */}
            <div>
              <p className="text-xs text-muted-foreground font-medium uppercase tracking-wide">Valor Actual</p>
              <p className="text-sm font-bold text-foreground">
                {formatCurrency(currentValue, property.purchase_currency)}
              </p>
            </div>

            {/* Appreciation */}
            <div>
              <p className="text-xs text-muted-foreground font-medium uppercase tracking-wide">Plusvalia</p>
              <div className="flex flex-col">
                <div className="flex items-center gap-1">
                  {appreciationPct >= 0 ? (
                    <TrendingUp className="h-3 w-3 text-[#45E9CD]" />
                  ) : (
                    <TrendingDown className="h-3 w-3 text-red-600" />
                  )}
                  <p
                    className={cn(
                      'text-sm font-bold',
                      appreciationPct >= 0 ? 'text-[#45E9CD]' : 'text-red-600'
                    )}
                  >
                    {appreciationPct >= 0 ? '+' : ''}
                    {appreciationPct.toFixed(1)}%
                  </p>
                </div>
                {absoluteAppreciation !== undefined && (
                  <p className="text-[10px] font-medium text-muted-foreground/70">
                    {formatCurrency(absoluteAppreciation, property.purchase_currency)}
                  </p>
                )}
              </div>
            </div>

            {/* Cash Flow (if rented) */}
            {property.is_rented && monthlyCashFlow !== undefined && (
              <div>
                <p className="text-xs text-muted-foreground font-medium uppercase tracking-wide">Cash Flow</p>
                <p
                  className={cn(
                    'text-sm font-bold',
                    monthlyCashFlow >= 0 ? 'text-[#45E9CD]' : 'text-red-600'
                  )}
                >
                  {/* Fallback to purchase_currency if rent_currency is missing in list view */}
                  {formatCurrency(monthlyCashFlow, property.rent_currency || property.purchase_currency)}/mes
                </p>
              </div>
            )}
          </div>
        </CardContent>
      </Card>
    </Link>
  )
}

// ============================================================================
// Loading Skeleton
// ============================================================================

function PortfolioSkeleton() {
  return (
    <div className="space-y-6">
      {/* Header Skeleton */}
      <div className="flex items-center justify-between">
        <Skeleton className="h-8 w-40" />
        <div className="flex gap-2">
          <Skeleton className="h-10 w-36" />
          <Skeleton className="h-10 w-28" />
        </div>
      </div>

      {/* Stats Grid Skeleton */}
      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
        {[...Array(4)].map((_, i) => (
          <Card key={i}>
            <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
              <Skeleton className="h-4 w-24" />
              <Skeleton className="h-4 w-4" />
            </CardHeader>
            <CardContent>
              <Skeleton className="h-7 w-32 mb-2" />
              <Skeleton className="h-3 w-20" />
            </CardContent>
          </Card>
        ))}
      </div>

      {/* Properties Grid Skeleton */}
      <div>
        <Skeleton className="h-6 w-32 mb-4" />
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
          {[...Array(3)].map((_, i) => (
            <Card key={i}>
              <CardHeader className="pb-2">
                <div className="flex items-start justify-between">
                  <div className="space-y-2">
                    <Skeleton className="h-5 w-32" />
                    <Skeleton className="h-4 w-24" />
                  </div>
                  <Skeleton className="h-5 w-16" />
                </div>
              </CardHeader>
              <CardContent>
                <div className="grid grid-cols-2 gap-4">
                  {[...Array(4)].map((_, j) => (
                    <div key={j}>
                      <Skeleton className="h-3 w-16 mb-1" />
                      <Skeleton className="h-4 w-20" />
                    </div>
                  ))}
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      </div>
    </div>
  )
}

// ============================================================================
// Empty State
// ============================================================================

function EmptyState() {
  return (
    <Card className="p-12">
      <div className="flex flex-col items-center justify-center text-center">
        <div className="rounded-full bg-muted p-4 mb-4">
          <Building2 className="h-8 w-8 text-muted-foreground" />
        </div>
        <h3 className="text-lg font-semibold mb-2">
          No tienes propiedades registradas
        </h3>
        <p className="text-muted-foreground mb-6 max-w-sm">
          Agrega tu primera propiedad para comenzar a rastrear tu portafolio de
          inversiones inmobiliarias.
        </p>
        <Button asChild>
          <Link href="/dashboard/portfolio/new">
            <Plus className="mr-2 h-4 w-4" />
            Agregar Propiedad
          </Link>
        </Button>
      </div>
    </Card>
  )
}

// ============================================================================
// Main Portfolio Page
// ============================================================================

export default function PortfolioPage() {
  const {
    data: summary,
    isLoading,
    error,
  } = useQuery({
    queryKey: ['portfolio', 'summary'],
    queryFn: fetchPortfolioSummary,
  })

  // Loading state
  if (isLoading) {
    return (
      <div className="container mx-auto py-6 px-4">
        <PortfolioSkeleton />
      </div>
    )
  }

  // Error state
  if (error) {
    return (
      <div className="container mx-auto py-6 px-4">
        <Card className="border-destructive">
          <CardHeader>
            <CardTitle className="text-destructive">
              Error al cargar el portafolio
            </CardTitle>
            <CardDescription>
              {error instanceof Error
                ? error.message
                : 'Ocurrio un error inesperado'}
            </CardDescription>
          </CardHeader>
        </Card>
      </div>
    )
  }

  // Empty state
  if (!summary || summary.total_properties === 0) {
    return (
      <div className="container mx-auto py-6 px-4">
        {/* Header */}
        <div className="flex items-center justify-between mb-6">
          <h1 className="text-2xl font-bold tracking-tight">Mi Portafolio</h1>
          <div className="flex gap-2">
            <Button asChild>
              <Link href="/dashboard/portfolio/new">
                <Plus className="mr-2 h-4 w-4" />
                Agregar Propiedad
              </Link>
            </Button>
            <Button variant="outline" asChild>
              <Link href="/dashboard/portfolio/simulator">
                <Calculator className="mr-2 h-4 w-4" />
                Simulador
              </Link>
            </Button>
          </div>
        </div>
        <EmptyState />
      </div>
    )
  }

  // Success state with data
  const totalValue = summary.total_current_value
  const totalInvested = summary.total_invested
  const avgRoi = summary.avg_annual_roi
  const monthlyCashFlow = summary.total_monthly_cash_flow ?? 0

  return (
    <div className="container mx-auto py-6 px-4">
      {/* Header */}
      <div className="flex items-center justify-between mb-6">
        <h1 className="text-2xl font-bold tracking-tight">Mi Portafolio</h1>
        <div className="flex gap-2">
          <Button asChild className="bg-primary text-primary-foreground hover:bg-primary/90">
            <Link href="/dashboard/portfolio/new">
              <Plus className="mr-2 h-4 w-4" />
              Agregar Propiedad
            </Link>
          </Button>
          <Button variant="outline" asChild className="text-black border-slate-300 hover:bg-slate-100">
            <Link href="/dashboard/portfolio/simulator">
              <Calculator className="mr-2 h-4 w-4" />
              Simulador
            </Link>
          </Button>
        </div>
      </div>

      {/* Stats Grid */}
      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4 mb-8">
        <StatCard
          title="Valor Total"
          value={formatCurrency(totalValue, 'DOP')}
          icon={DollarSign}
          trend={summary.total_appreciation_pct >= 0 ? 'up' : 'down'}
          trendValue={`${summary.total_appreciation_pct >= 0 ? '+' : ''}${summary.total_appreciation_pct.toFixed(1)}%`}
        />
        <StatCard
          title="Total Invertido"
          value={formatCurrency(totalInvested, 'DOP')}
          icon={Home}
          description={`${summary.total_properties} propiedad${summary.total_properties !== 1 ? 'es' : ''}`}
        />
        <StatCard
          title="ROI Promedio Anual"
          value={`${avgRoi.toFixed(1)}%`}
          icon={Percent}
          trend={avgRoi >= 0 ? 'up' : 'down'}
          trendValue={avgRoi >= 8 ? 'Por encima del mercado' : undefined}
        />
        <StatCard
          title="Cash Flow Mensual"
          value={formatCurrency(monthlyCashFlow, 'DOP')}
          icon={TrendingUp}
          trend={monthlyCashFlow >= 0 ? 'up' : 'down'}
          description={`${summary.properties_rented} alquilada${summary.properties_rented !== 1 ? 's' : ''}`}
        />
      </div>

      {/* Properties List */}
      <div>
        <h2 className="text-lg font-semibold mb-4">Mis Propiedades</h2>
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
          {summary.properties.map((property) => (
            <PropertyCard key={property.id} property={property} />
          ))}
        </div>
      </div>
    </div>
  )
}