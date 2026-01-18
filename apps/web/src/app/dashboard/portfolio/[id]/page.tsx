'use client'

import * as React from 'react'
import { useState } from 'react'
import { useParams, useRouter } from 'next/navigation'
import Link from 'next/link'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import {
  ArrowLeft,
  Edit,
  Trash2,
  RefreshCw,
  TrendingUp,
  TrendingDown,
  Building2,
  MapPin,
  Calendar,
  DollarSign,
  Home,
  Percent,
  Calculator,
  Loader2,
  BedDouble,
  Bath,
  Car,
  Ruler,
  AlertTriangle,
  CheckCircle2,
  Info,
} from 'lucide-react'

import { Button } from '@/components/ui/button'
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { Skeleton } from '@/components/ui/skeleton'
import { Separator } from '@/components/ui/separator'
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
  AlertDialogTrigger,
} from '@/components/ui/alert-dialog'
import {
  Tooltip,
  TooltipContent,
  TooltipProvider,
  TooltipTrigger,
} from '@/components/ui/tooltip'
import { useToast } from '@/components/ui/use-toast'
import {
  fetchPortfolioProperty,
  deletePortfolioProperty,
  refreshPropertyMetrics,
  type PropertyPurpose,
} from '@/lib/api/portfolio'
import { formatCurrency, cn } from '@/lib/utils'

// ============================================================================
// Constants
// ============================================================================

const PROPERTY_TYPE_LABELS: Record<string, string> = {
  casa: 'Casa',
  apartamento: 'Apartamento',
  villa: 'Villa',
  penthouse: 'Penthouse',
  estudio: 'Estudio',
  duplex: 'Duplex',
  triplex: 'Triplex',
  townhouse: 'Townhouse',
  solar: 'Solar',
  edificio: 'Edificio',
  oficina: 'Oficina',
  local_comercial: 'Local Comercial',
  bodega: 'Bodega',
  finca: 'Finca',
}

const PURPOSE_LABELS: Record<PropertyPurpose, string> = {
  primary_residence: 'Residencia Principal',
  investment: 'Inversion',
  vacation: 'Vacacional',
  mixed_use: 'Uso Mixto',
}

// ============================================================================
// Helper Components
// ============================================================================

interface MetricCardProps {
  title: string
  value: string
  description?: string
  icon: React.ElementType
  trend?: 'up' | 'down' | 'neutral'
  highlight?: boolean
  tooltip?: string
}

function MetricCard({
  title,
  value,
  description,
  icon: Icon,
  trend,
  highlight,
  tooltip,
}: MetricCardProps) {
  return (
    <Card className={cn(
      "border-[#45E9CD]/40 bg-[#45E9CD]/5 shadow-sm rounded-xl transition-all duration-300 hover:shadow-md hover:border-[#45E9CD]/70 hover:-translate-y-0.5"
    )}>
      <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
        <div className="flex items-center gap-2">
          <CardTitle className="text-sm font-bold text-muted-foreground/80 uppercase tracking-wide">
            {title}
          </CardTitle>
          {tooltip && (
            <Tooltip>
              <TooltipTrigger asChild>
                <Info className="h-3.5 w-3.5 text-muted-foreground/60 cursor-help hover:text-[#45E9CD] transition-colors" />
              </TooltipTrigger>
              <TooltipContent>
                <p className="max-w-xs">{tooltip}</p>
              </TooltipContent>
            </Tooltip>
          )}
        </div>
        <Icon className="h-4 w-4 text-[#45E9CD]" />
      </CardHeader>
      <CardContent>
        <div className="flex items-center gap-2">
          {trend && (
            <>
              {trend === 'up' && <TrendingUp className="h-4 w-4 text-[#45E9CD]" />}
              {trend === 'down' && <TrendingDown className="h-4 w-4 text-rose-500" />}
            </>
          )}
          <span
            className={cn(
              'text-2xl font-black tracking-tight text-foreground',
              trend === 'up' && 'text-[#45E9CD]',
              trend === 'down' && 'text-rose-600'
            )}
          >
            {value}
          </span>
        </div>
        {description && (
          <p className="text-xs text-muted-foreground font-medium mt-1">{description}</p>
        )}
      </CardContent>
    </Card>
  )
}

interface ComparisonItemProps {
  label: string
  value: number | undefined
  beats: boolean
}

function ComparisonItem({ label, value, beats }: ComparisonItemProps) {
  if (value === undefined) return null

  return (
    <div className="flex items-center justify-between py-2">
      <span className="text-sm text-muted-foreground">{label}</span>
      <div className="flex items-center gap-2">
        {beats ? (
          <CheckCircle2 className="h-4 w-4 text-green-600" />
        ) : (
          <AlertTriangle className="h-4 w-4 text-amber-500" />
        )}
        <span
          className={cn(
            'text-sm font-medium',
            beats ? 'text-green-600' : 'text-amber-600'
          )}
        >
          {value >= 0 ? '+' : ''}
          {value.toFixed(1)}%
        </span>
      </div>
    </div>
  )
}

// ============================================================================
// Loading Skeleton
// ============================================================================

function PropertyDetailSkeleton() {
  return (
    <div className="container mx-auto py-6 px-4 max-w-5xl">
      {/* Header Skeleton */}
      <div className="mb-6">
        <Skeleton className="h-9 w-40 mb-4" />
        <div className="flex items-start justify-between">
          <div className="space-y-2">
            <Skeleton className="h-8 w-64" />
            <Skeleton className="h-5 w-48" />
          </div>
          <div className="flex gap-2">
            <Skeleton className="h-10 w-28" />
            <Skeleton className="h-10 w-24" />
            <Skeleton className="h-10 w-24" />
          </div>
        </div>
      </div>

      {/* Property Info Skeleton */}
      <Card className="mb-6">
        <CardHeader>
          <Skeleton className="h-6 w-48" />
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            {[...Array(8)].map((_, i) => (
              <div key={i}>
                <Skeleton className="h-4 w-20 mb-1" />
                <Skeleton className="h-5 w-28" />
              </div>
            ))}
          </div>
        </CardContent>
      </Card>

      {/* Metrics Grid Skeleton */}
      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4 mb-6">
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
    </div>
  )
}

// ============================================================================
// Main Component
// ============================================================================

export default function PortfolioPropertyDetailPage() {
  const params = useParams()
  const router = useRouter()
  const { toast } = useToast()
  const queryClient = useQueryClient()
  const [isDeleting, setIsDeleting] = useState(false)
  const [isRefreshing, setIsRefreshing] = useState(false)

  const propertyId = (params?.id as string) || ''

  // Fetch property data
  const {
    data: property,
    isLoading,
    error,
    refetch,
  } = useQuery({
    queryKey: ['portfolio', 'property', propertyId],
    queryFn: () => fetchPortfolioProperty(propertyId),
    enabled: !!propertyId,
  })

  // Delete mutation
  const deleteMutation = useMutation({
    mutationFn: () => deletePortfolioProperty(propertyId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['portfolio'] })
      toast({
        title: 'Propiedad eliminada',
        description: 'La propiedad ha sido eliminada de tu portafolio.',
      })
      router.push('/dashboard/portfolio')
    },
    onError: (err: Error) => {
      toast({
        title: 'Error al eliminar',
        description: err.message || 'Ocurrio un error inesperado',
        variant: 'destructive',
      })
      setIsDeleting(false)
    },
  })

  // Refresh metrics mutation
  const refreshMutation = useMutation({
    mutationFn: () => refreshPropertyMetrics(propertyId),
    onSuccess: (updatedProperty) => {
      queryClient.setQueryData(['portfolio', 'property', propertyId], updatedProperty)
      queryClient.invalidateQueries({ queryKey: ['portfolio', 'summary'] })
      toast({
        title: 'Metricas actualizadas',
        description: 'Las metricas de inversion han sido recalculadas.',
      })
      setIsRefreshing(false)
    },
    onError: (err: Error) => {
      toast({
        title: 'Error al actualizar',
        description: err.message || 'Ocurrio un error inesperado',
        variant: 'destructive',
      })
      setIsRefreshing(false)
    },
  })

  // Handle delete
  const handleDelete = () => {
    setIsDeleting(true)
    deleteMutation.mutate()
  }

  // Handle refresh
  const handleRefresh = () => {
    setIsRefreshing(true)
    refreshMutation.mutate()
  }

  // Loading state
  if (isLoading) {
    return <PropertyDetailSkeleton />
  }

  // Error state
  if (error || !property) {
    return (
      <div className="container mx-auto py-6 px-4 max-w-5xl">
        <Button variant="ghost" size="sm" asChild className="mb-4">
          <Link href="/dashboard/portfolio">
            <ArrowLeft className="mr-2 h-4 w-4" />
            Volver al Portafolio
          </Link>
        </Button>
        <Card className="border-destructive">
          <CardHeader>
            <CardTitle className="text-destructive">Error al cargar la propiedad</CardTitle>
            <CardDescription>
              {error instanceof Error
                ? error.message
                : 'No se pudo encontrar la propiedad solicitada'}
            </CardDescription>
          </CardHeader>
          <CardContent>
            <Button onClick={() => refetch()}>Reintentar</Button>
          </CardContent>
        </Card>
      </div>
    )
  }

  // Format helper functions
  const formatDate = (dateStr: string) => {
    return new Date(dateStr).toLocaleDateString('es-DO', {
      year: 'numeric',
      month: 'long',
      day: 'numeric',
    })
  }

  // Derived values
  const currentValue = property.current_estimated_value ?? property.purchase_price
  const metrics = property.metrics
  const location = [property.sector, property.city, property.province]
    .filter(Boolean)
    .join(', ')

  // Purpose badge info
  const getPurposeBadgeVariant = (purpose: PropertyPurpose) => {
    switch (purpose) {
      case 'investment':
        return 'default'
      case 'primary_residence':
        return 'secondary'
      case 'vacation':
        return 'outline'
      case 'mixed_use':
        return 'default'
      default:
        return 'default'
    }
  }

  return (
    <TooltipProvider>
      <div className="container mx-auto py-6 px-4 max-w-5xl">
              {/* Header */}
              <div className="mb-6">
                <Button variant="ghost" size="sm" asChild className="mb-4 text-black hover:text-black/70 hover:bg-black/5">
                  <Link href="/dashboard/portfolio">
                    <ArrowLeft className="mr-2 h-4 w-4" />
                    Volver al Portafolio
                  </Link>
                </Button>          <div className="flex flex-col sm:flex-row sm:items-start sm:justify-between gap-4">
            <div className="space-y-1">
              <div className="flex items-center gap-3">
                <h1 className="text-2xl font-bold tracking-tight">{property.name}</h1>
                <Badge variant={getPurposeBadgeVariant(property.purpose)}>
                  {PURPOSE_LABELS[property.purpose]}
                </Badge>
                {property.is_rented && (
                  <Badge variant="success">Alquilada</Badge>
                )}
              </div>
              {location && (
                <p className="text-muted-foreground flex items-center gap-1">
                  <MapPin className="h-4 w-4" />
                  {location}
                </p>
              )}
            </div>
            <div className="flex flex-wrap gap-2">
              <Button
                variant="outline"
                size="sm"
                onClick={handleRefresh}
                disabled={isRefreshing}
                className="text-black border-slate-300 hover:bg-slate-100 hover:text-black"
              >
                {isRefreshing ? (
                  <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                ) : (
                  <RefreshCw className="mr-2 h-4 w-4" />
                )}
                Actualizar Metricas
              </Button>
              <Button variant="outline" size="sm" asChild>
                {/* eslint-disable-next-line @typescript-eslint/no-explicit-any */}
                <Link href={`/dashboard/portfolio/${propertyId}/edit` as any}>
                  <Edit className="mr-2 h-4 w-4" />
                  Editar
                </Link>
              </Button>
              <AlertDialog>
                <AlertDialogTrigger asChild>
                  <Button variant="destructive" size="sm" disabled={isDeleting}>
                    {isDeleting ? (
                      <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                    ) : (
                      <Trash2 className="mr-2 h-4 w-4" />
                    )}
                    Eliminar
                  </Button>
                </AlertDialogTrigger>
                <AlertDialogContent>
                  <AlertDialogHeader>
                    <AlertDialogTitle>Eliminar propiedad?</AlertDialogTitle>
                    <AlertDialogDescription>
                      Esta accion no se puede deshacer. La propiedad sera eliminada
                      permanentemente de tu portafolio junto con todos sus datos y metricas.
                    </AlertDialogDescription>
                  </AlertDialogHeader>
                  <AlertDialogFooter>
                    <AlertDialogCancel>Cancelar</AlertDialogCancel>
                    <AlertDialogAction
                      onClick={handleDelete}
                      className="bg-destructive text-destructive-foreground hover:bg-destructive/90"
                    >
                      Eliminar
                    </AlertDialogAction>
                  </AlertDialogFooter>
                </AlertDialogContent>
              </AlertDialog>
            </div>
          </div>
        </div>

              {/* Property Info Section */}
              <Card className="mb-6 border-[#45E9CD]/40 bg-[#45E9CD]/5 shadow-sm rounded-xl">
                <CardHeader>
                  <CardTitle className="flex items-center gap-2 text-lg font-bold tracking-tight">
                    <Building2 className="h-5 w-5 text-[#45E9CD]" />
                    Informacion de la Propiedad
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="grid grid-cols-2 md:grid-cols-4 gap-6">
                    {/* Property Type */}
                    <div>
                      <p className="text-sm text-muted-foreground font-medium">Tipo</p>
                      <p className="font-bold text-foreground">
                        {PROPERTY_TYPE_LABELS[property.property_type] || property.property_type}
                      </p>
                    </div>
        
                    {/* Province */}
                    <div>
                      <p className="text-sm text-muted-foreground font-medium">Provincia</p>
                      <p className="font-bold text-foreground">{property.province}</p>
                    </div>
        
                    {/* Purchase Price */}
                    <div>
                      <p className="text-sm text-muted-foreground font-medium">Precio de Compra</p>
                      <p className="font-bold text-foreground">
                        {formatCurrency(property.purchase_price, property.purchase_currency)}
                      </p>
                    </div>
        
                    {/* Purchase Date */}
                    <div>
                      <p className="text-sm text-muted-foreground font-medium">Fecha de Compra</p>
                      <p className="font-bold text-foreground flex items-center gap-1">
                        <Calendar className="h-3 w-3 text-[#45E9CD]" />
                        {formatDate(property.purchase_date)}
                      </p>
                    </div>
        
                    {/* Address */}
                    {property.address && (
                      <div className="col-span-2">
                        <p className="text-sm text-muted-foreground font-medium">Direccion</p>
                        <p className="font-bold text-foreground">{property.address}</p>
                      </div>
                    )}
        
                    {/* Characteristics */}
                    {property.area_m2 && (
                      <div>
                        <p className="text-sm text-muted-foreground font-medium flex items-center gap-1">
                          <Ruler className="h-3 w-3 text-[#45E9CD]" />
                          Area
                        </p>
                        <p className="font-bold text-foreground">{property.area_m2.toLocaleString()} m2</p>
                      </div>
                    )}
        
                    {property.bedrooms !== undefined && property.bedrooms > 0 && (
                      <div>
                        <p className="text-sm text-muted-foreground font-medium flex items-center gap-1">
                          <BedDouble className="h-3 w-3 text-[#45E9CD]" />
                          Habitaciones
                        </p>
                        <p className="font-bold text-foreground">{property.bedrooms}</p>
                      </div>
                    )}
        
                    {property.bathrooms !== undefined && property.bathrooms > 0 && (
                      <div>
                        <p className="text-sm text-muted-foreground font-medium flex items-center gap-1">
                          <Bath className="h-3 w-3 text-[#45E9CD]" />
                          Banos
                        </p>
                        <p className="font-bold text-foreground">{property.bathrooms}</p>
                      </div>
                    )}
        
                    {property.parking_spots !== undefined && property.parking_spots > 0 && (
                      <div>
                        <p className="text-sm text-muted-foreground font-medium flex items-center gap-1">
                          <Car className="h-3 w-3 text-[#45E9CD]" />
                          Parqueos
                        </p>
                        <p className="font-bold text-foreground">{property.parking_spots}</p>
                      </div>
                    )}
        
                    {property.year_built && (
                      <div>
                        <p className="text-sm text-muted-foreground font-medium">Ano de Construccion</p>
                        <p className="font-bold text-foreground">{property.year_built}</p>
                      </div>
                    )}
                  </div>
        
                  {/* Notes */}
                  {property.notes && (
                    <>
                      <Separator className="my-4 bg-[#45E9CD]/20" />
                      <div>
                        <p className="text-sm text-muted-foreground font-medium mb-1">Notas</p>
                        <p className="text-sm text-foreground">{property.notes}</p>
                      </div>
                    </>
                  )}
                </CardContent>
              </Card>
        {/* Investment Metrics Section */}
        <div className="mb-6">
          <h2 className="text-lg font-semibold mb-4 flex items-center gap-2">
            <DollarSign className="h-5 w-5 text-[#45E9CD]" />
            Metricas de Inversion
          </h2>
          <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
                      <MetricCard
                        title="Valor Actual"
                        value={formatCurrency(currentValue, property.purchase_currency)}
                        icon={DollarSign}
                        highlight
                        tooltip="Estimación actual del precio de mercado de la propiedad."
                      />                      <MetricCard
                        title="Plusvalia"
                        value={`${metrics?.appreciation_pct !== undefined && metrics.appreciation_pct >= 0 ? '+' : ''}${(metrics?.appreciation_pct ?? 0).toFixed(1)}%`}
                        description={
                          metrics?.appreciation_absolute !== undefined
                            ? formatCurrency(metrics.appreciation_absolute, property.purchase_currency)
                            : undefined
                        }
                        icon={TrendingUp}
                        trend={
                          metrics?.appreciation_pct !== undefined
                            ? metrics.appreciation_pct >= 0
                              ? 'up'
                              : 'down'
                            : 'neutral'
                        }
                        tooltip="Aumento estimado del valor de la propiedad desde la fecha de compra."
                      />                      <MetricCard
                        title="ROI Anual"
                        value={`${(metrics?.annual_roi ?? 0).toFixed(1)}%`}
                        icon={Percent}
                        trend={
                          metrics?.annual_roi !== undefined
                            ? metrics.annual_roi >= 0
                              ? 'up'
                              : 'down'
                            : 'neutral'
                        }
                        tooltip="Retorno anual estimado sobre la inversión total, considerando plusvalía y flujo de caja."
                      />          <MetricCard
            title="Precio por m2"
            value={
              metrics?.price_per_m2
                ? formatCurrency(metrics.price_per_m2, property.purchase_currency)
                : 'N/A'
            }
            description={
              metrics?.zone_avg_price_m2
                ? `Zona: ${formatCurrency(metrics.zone_avg_price_m2, property.purchase_currency)}`
                : undefined
            }
            icon={Ruler}
            tooltip="Valor promedio del metro cuadrado calculado para esta propiedad y comparado con la zona."
          />
          </div>

                  {/* Projections */}
                  {(metrics?.value_5yr_projection || metrics?.value_10yr_projection) && (
                    <div className="grid gap-4 md:grid-cols-2 mt-4">
                      {metrics?.value_5yr_projection && (
                        <MetricCard
                          title="Valor en 5 Anos"
                          value={formatCurrency(metrics.value_5yr_projection, property.purchase_currency)}
                          icon={Calculator}
                          tooltip="Proyección del valor estimado en 5 años basado en tendencias históricas."
                        />
                      )}
                      {metrics?.value_10yr_projection && (
                        <MetricCard
                          title="Valor en 10 Anos"
                          value={formatCurrency(metrics.value_10yr_projection, property.purchase_currency)}
                          icon={Calculator}
                          tooltip="Proyección del valor estimado en 10 años basado en tendencias históricas."
                        />
                      )}
                    </div>
                  )}        </div>

        {/* Rental Metrics Section */}
        {property.is_rented && (
          <div className="mb-6">
            <h2 className="text-lg font-semibold mb-4 flex items-center gap-2">
              <Home className="h-5 w-5 text-[#45E9CD]" />
              Metricas de Alquiler
            </h2>
            <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
              <MetricCard
                title="Renta Mensual"
                value={formatCurrency(property.monthly_rent, property.rent_currency)}
                icon={DollarSign}
                tooltip="Ingreso bruto mensual generado por el alquiler de la propiedad."
              />
              <MetricCard
                title="Tasa de Ocupacion"
                value={`${property.occupancy_rate}%`}
                icon={Percent}
                trend={property.occupancy_rate >= 90 ? 'up' : property.occupancy_rate < 70 ? 'down' : 'neutral'}
                tooltip="Porcentaje del tiempo anual que la propiedad permanece alquilada generando ingresos."
              />
              {metrics?.cap_rate !== undefined && (
                <MetricCard
                  title="Cap Rate"
                  value={`${metrics.cap_rate.toFixed(2)}%`}
                  icon={Percent}
                  trend={metrics.cap_rate >= 6 ? 'up' : metrics.cap_rate < 4 ? 'down' : 'neutral'}
                  tooltip="Rentabilidad pura de la propiedad sin considerar deuda (Ingreso Neto Anual / Precio)."
                />
              )}
              {metrics?.cash_on_cash_return !== undefined && (
                <MetricCard
                  title="Cash-on-Cash Return"
                  value={`${metrics.cash_on_cash_return.toFixed(2)}%`}
                  icon={Percent}
                  trend={metrics.cash_on_cash_return >= 8 ? 'up' : metrics.cash_on_cash_return < 5 ? 'down' : 'neutral'}
                  tooltip="Retorno efectivo sobre tu dinero invertido (Cash Flow Anual / Inversión Inicial)."
                />
              )}
              {metrics?.monthly_cash_flow !== undefined && (
                <MetricCard
                  title="Cash Flow Mensual"
                  value={formatCurrency(metrics.monthly_cash_flow, property.rent_currency)}
                  icon={DollarSign}
                  trend={metrics.monthly_cash_flow >= 0 ? 'up' : 'down'}
                  tooltip="Dinero neto que entra a tu bolsillo cada mes después de pagar todos los gastos e hipoteca."
                />
              )}
              {metrics?.payback_years !== undefined && (
                <MetricCard
                  title="Periodo de Recuperacion"
                  value={`${metrics.payback_years.toFixed(1)} anos`}
                  description="Tiempo para recuperar la inversion"
                  icon={Calendar}
                  tooltip="Tiempo estimado en años para recuperar tu inversión inicial basado en el flujo de caja actual."
                />
              )}
            </div>
          </div>
        )}

      {/* Investment Comparison Section */}
      {metrics &&
        (metrics.vs_cdt_5yr !== undefined ||
          metrics.vs_sp500_5yr !== undefined ||
          metrics.vs_inflation_5yr !== undefined) && (
          <Card className="mb-6 border-[#45E9CD]/40 bg-[#45E9CD]/5 shadow-sm rounded-xl">
            <CardHeader>
              <CardTitle className="flex items-center gap-2 text-lg font-bold tracking-tight">
                <Calculator className="h-5 w-5 text-[#45E9CD]" />
                Comparacion con Otras Inversiones (5 Anos)
              </CardTitle>
              <CardDescription className="text-muted-foreground/80">
                Comparacion del rendimiento de tu propiedad vs otras opciones de inversion
              </CardDescription>
            </CardHeader>
            <CardContent>
              <div className="divide-y divide-[#45E9CD]/10">
                <ComparisonItem
                  label="vs CDT (Certificado de Deposito)"
                  value={metrics.vs_cdt_5yr}
                  beats={(metrics.vs_cdt_5yr ?? 0) > 0}
                />
                <ComparisonItem
                  label="vs S&P 500"
                  value={metrics.vs_sp500_5yr}
                  beats={(metrics.vs_sp500_5yr ?? 0) > 0}
                />
                <ComparisonItem
                  label="vs Inflacion"
                  value={metrics.vs_inflation_5yr}
                  beats={(metrics.vs_inflation_5yr ?? 0) > 0}
                />
              </div>
            </CardContent>
          </Card>
        )}

        {/* Last Updated */}
        {metrics?.updated_at && (
          <p className="text-xs text-muted-foreground text-center">
            Metricas actualizadas: {formatDate(metrics.updated_at)}
          </p>
        )}
      </div>
    </TooltipProvider>
  )
}
