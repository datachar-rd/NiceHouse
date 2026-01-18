'use client'

import * as React from 'react'
import { useEffect } from 'react'
import { useParams, useRouter } from 'next/navigation'
import Link from 'next/link'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import {
  ArrowLeft,
  Building2,
  MapPin,
  DollarSign,
  Home,
  Key,
  Calculator,
  FileText,
  Loader2,
  ChevronDown,
  ChevronUp,
} from 'lucide-react'

import { Button } from '@/components/ui/button'
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from '@/components/ui/card'
import {
  Form,
  FormControl,
  FormDescription,
  FormField,
  FormItem,
  FormLabel,
  FormMessage,
} from '@/components/ui/form'
import { Input } from '@/components/ui/input'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import { RadioGroup, RadioGroupItem } from '@/components/ui/radio-group'
import { Checkbox } from '@/components/ui/checkbox'
import { Textarea } from '@/components/ui/textarea'
import { Skeleton } from '@/components/ui/skeleton'
import { useToast } from '@/components/ui/use-toast'
import {
  fetchPortfolioProperty,
  updatePortfolioProperty,
  type UpdatePortfolioPropertyInput,
  type PropertyPurpose,
  type Currency,
} from '@/lib/api/portfolio'
import { DOMINICAN_PROVINCES, cn } from '@/lib/utils'

// ============================================================================
// Constants (same as new page)
// ============================================================================

const PROPERTY_TYPES = [
  { value: 'casa', label: 'Casa' },
  { value: 'apartamento', label: 'Apartamento' },
  { value: 'villa', label: 'Villa' },
  { value: 'penthouse', label: 'Penthouse' },
  { value: 'estudio', label: 'Estudio' },
  { value: 'duplex', label: 'Duplex' },
  { value: 'triplex', label: 'Triplex' },
  { value: 'townhouse', label: 'Townhouse' },
  { value: 'solar', label: 'Solar' },
  { value: 'edificio', label: 'Edificio' },
  { value: 'oficina', label: 'Oficina' },
  { value: 'local_comercial', label: 'Local Comercial' },
  { value: 'bodega', label: 'Bodega' },
  { value: 'finca', label: 'Finca' },
] as const

const PURPOSE_OPTIONS: { value: PropertyPurpose; label: string; description: string }[] = [
  {
    value: 'primary_residence',
    label: 'Residencia Principal',
    description: 'Tu hogar principal donde vives',
  },
  {
    value: 'investment',
    label: 'Inversion',
    description: 'Propiedad para generar ingresos',
  },
  {
    value: 'vacation',
    label: 'Vacacional',
    description: 'Casa de vacaciones o segunda residencia',
  },
  {
    value: 'mixed_use',
    label: 'Uso Mixto',
    description: 'Combinacion de residencial y comercial',
  },
]

const CURRENCY_OPTIONS: { value: Currency; label: string }[] = [
  { value: 'DOP', label: 'RD$ (Peso Dominicano)' },
  { value: 'USD', label: 'US$ (Dolar Estadounidense)' },
]

// ============================================================================
// Validation Schema
// ============================================================================

const portfolioPropertySchema = z
  .object({
    name: z
      .string()
      .min(1, 'El nombre es requerido')
      .max(255, 'El nombre debe tener maximo 255 caracteres'),
    property_type: z.string().min(1, 'El tipo de propiedad es requerido'),
    purpose: z.enum(['primary_residence', 'investment', 'vacation', 'mixed_use'], {
      required_error: 'El proposito es requerido',
    }),
    province: z.string().min(1, 'La provincia es requerida'),
    city: z.string().optional(),
    sector: z.string().optional(),
    address: z.string().optional(),
    latitude: z.coerce.number().min(-90).max(90).optional().or(z.literal('')),
    longitude: z.coerce.number().min(-180).max(180).optional().or(z.literal('')),
    purchase_price: z.coerce
      .number({ invalid_type_error: 'Ingrese un valor numerico' })
      .positive('El precio debe ser mayor a 0'),
    purchase_currency: z.enum(['DOP', 'USD']),
    purchase_date: z.string().refine(
      (date) => {
        if (!date) return false
        const purchaseDate = new Date(date)
        const today = new Date()
        today.setHours(23, 59, 59, 999)
        return purchaseDate <= today
      },
      { message: 'La fecha de compra no puede ser futura' }
    ),
    closing_costs: z.coerce.number().min(0).optional(),
    area_m2: z.coerce.number().positive().optional().or(z.literal('')),
    bedrooms: z.coerce.number().int().min(0).optional().or(z.literal('')),
    bathrooms: z.coerce.number().min(0).optional().or(z.literal('')),
    parking_spots: z.coerce.number().int().min(0).optional().or(z.literal('')),
    year_built: z.coerce
      .number()
      .int()
      .min(1800)
      .max(new Date().getFullYear())
      .optional()
      .or(z.literal('')),
    is_rented: z.boolean().default(false),
    monthly_rent: z.coerce.number().min(0).optional().or(z.literal('')),
    rent_currency: z.enum(['DOP', 'USD']).optional(),
    occupancy_rate: z.coerce.number().min(0).max(100).optional().or(z.literal('')),
    monthly_expenses: z.coerce.number().min(0).optional().or(z.literal('')),
    property_tax_annual: z.coerce.number().min(0).optional().or(z.literal('')),
    insurance_annual: z.coerce.number().min(0).optional().or(z.literal('')),
    hoa_monthly: z.coerce.number().min(0).optional().or(z.literal('')),
    current_estimated_value: z.coerce.number().min(0).optional().or(z.literal('')),
    notes: z.string().max(2000).optional(),
  })
  .refine(
    (data) => {
      if (data.is_rented) {
        const rent = typeof data.monthly_rent === 'number' ? data.monthly_rent : 0
        return rent > 0
      }
      return true
    },
    {
      message: 'El alquiler mensual es requerido cuando la propiedad esta alquilada',
      path: ['monthly_rent'],
    }
  )

type FormData = z.infer<typeof portfolioPropertySchema>

// ============================================================================
// Collapsible Section Component
// ============================================================================

interface CollapsibleSectionProps {
  title: string
  description?: string
  icon: React.ElementType
  defaultOpen?: boolean
  children: React.ReactNode
}

function CollapsibleSection({
  title,
  description,
  icon: Icon,
  defaultOpen = false,
  children,
}: CollapsibleSectionProps) {
  const [isOpen, setIsOpen] = React.useState(defaultOpen)

  return (
    <Card>
      <CardHeader
        className="cursor-pointer select-none"
        onClick={() => setIsOpen(!isOpen)}
        role="button"
        aria-expanded={isOpen}
        tabIndex={0}
        onKeyDown={(e) => {
          if (e.key === 'Enter' || e.key === ' ') {
            e.preventDefault()
            setIsOpen(!isOpen)
          }
        }}
      >
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="rounded-lg bg-primary/10 p-2">
              <Icon className="h-5 w-5 text-primary" />
            </div>
            <div>
              <CardTitle className="text-base">{title}</CardTitle>
              {description && (
                <CardDescription className="text-sm">{description}</CardDescription>
              )}
            </div>
          </div>
          {isOpen ? (
            <ChevronUp className="h-5 w-5 text-muted-foreground" />
          ) : (
            <ChevronDown className="h-5 w-5 text-muted-foreground" />
          )}
        </div>
      </CardHeader>
      <div
        className={cn(
          'overflow-hidden transition-all duration-300',
          isOpen ? 'max-h-[2000px] opacity-100' : 'max-h-0 opacity-0'
        )}
      >
        <CardContent className="pt-0">{children}</CardContent>
      </div>
    </Card>
  )
}

// ============================================================================
// Loading Skeleton
// ============================================================================

function EditFormSkeleton() {
  return (
    <div className="container mx-auto py-6 px-4 max-w-3xl">
      <Skeleton className="h-9 w-40 mb-4" />
      <Skeleton className="h-8 w-64 mb-2" />
      <Skeleton className="h-5 w-96 mb-6" />
      <div className="space-y-6">
        {[...Array(4)].map((_, i) => (
          <Card key={i}>
            <CardHeader>
              <Skeleton className="h-6 w-48" />
            </CardHeader>
            <CardContent>
              <div className="space-y-4">
                <Skeleton className="h-10 w-full" />
                <Skeleton className="h-10 w-full" />
              </div>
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

export default function EditPortfolioPropertyPage() {
  const params = useParams()
  const router = useRouter()
  const { toast } = useToast()
  const queryClient = useQueryClient()

  const propertyId = (params?.id as string) || ''

  // Fetch existing property data
  const {
    data: property,
    isLoading,
    error,
  } = useQuery({
    queryKey: ['portfolio', 'property', propertyId],
    queryFn: () => fetchPortfolioProperty(propertyId),
    enabled: !!propertyId,
  })

  const form = useForm<FormData>({
    resolver: zodResolver(portfolioPropertySchema),
    defaultValues: {
      name: '',
      property_type: '',
      purpose: 'investment',
      province: '',
      city: '',
      sector: '',
      address: '',
      latitude: '',
      longitude: '',
      purchase_price: '',
      purchase_currency: 'DOP',
      purchase_date: '',
      closing_costs: '',
      area_m2: '',
      bedrooms: '',
      bathrooms: '',
      parking_spots: '',
      year_built: '',
      is_rented: false,
      monthly_rent: '',
      rent_currency: 'DOP',
      occupancy_rate: '',
      monthly_expenses: '',
      property_tax_annual: '',
      insurance_annual: '',
      hoa_monthly: '',
      current_estimated_value: '',
      notes: '',
    },
  })

  // Populate form when property data loads
  useEffect(() => {
    if (property) {
      const purchaseDate = property.purchase_date
        ? new Date(property.purchase_date).toISOString().split('T')[0]
        : ''

      form.reset({
        name: property.name || '',
        property_type: property.property_type || '',
        purpose: property.purpose || 'investment',
        province: property.province || '',
        city: property.city || '',
        sector: property.sector || '',
        address: property.address || '',
        latitude: property.latitude ?? '',
        longitude: property.longitude ?? '',
        purchase_price: property.purchase_price ?? '',
        purchase_currency: property.purchase_currency || 'DOP',
        purchase_date: purchaseDate,
        closing_costs: property.closing_costs ?? '',
        area_m2: property.area_m2 ?? '',
        bedrooms: property.bedrooms ?? '',
        bathrooms: property.bathrooms ?? '',
        parking_spots: property.parking_spots ?? '',
        year_built: property.year_built ?? '',
        is_rented: property.is_rented ?? false,
        monthly_rent: property.monthly_rent ?? '',
        rent_currency: property.rent_currency || 'DOP',
        occupancy_rate: property.occupancy_rate ?? '',
        monthly_expenses: property.monthly_expenses ?? '',
        property_tax_annual: property.property_tax_annual ?? '',
        insurance_annual: property.insurance_annual ?? '',
        hoa_monthly: property.hoa_monthly ?? '',
        current_estimated_value: property.current_estimated_value ?? '',
        notes: property.notes || '',
      })
    }
  }, [property, form])

  const isRented = form.watch('is_rented')

  const mutation = useMutation({
    mutationFn: (data: UpdatePortfolioPropertyInput) =>
      updatePortfolioProperty(propertyId, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['portfolio'] })
      toast({
        title: 'Propiedad actualizada',
        description: 'Los cambios han sido guardados exitosamente.',
      })
      router.push(`/dashboard/portfolio/${propertyId}`)
    },
    onError: (error: Error) => {
      toast({
        title: 'Error al actualizar propiedad',
        description: error.message || 'Ocurrio un error inesperado',
        variant: 'destructive',
      })
    },
  })

  function onSubmit(data: FormData) {
    // Transform form data to API input
    // Note: Empty fields are coerced to 0 by Zod, so we check for > 0 where 0 is invalid
    const input: UpdatePortfolioPropertyInput = {
      name: data.name,
      property_type: data.property_type,
      purpose: data.purpose,
      province: data.province,
      city: data.city || undefined,
      sector: data.sector || undefined,
      address: data.address || undefined,
      latitude:
        typeof data.latitude === 'number' && data.latitude !== 0 ? data.latitude : undefined,
      longitude:
        typeof data.longitude === 'number' && data.longitude !== 0
          ? data.longitude
          : undefined,
      purchase_price: data.purchase_price,
      purchase_currency: data.purchase_currency,
      purchase_date: data.purchase_date,
      closing_costs: data.closing_costs,
      area_m2: typeof data.area_m2 === 'number' && data.area_m2 > 0 ? data.area_m2 : undefined,
      bedrooms: typeof data.bedrooms === 'number' ? data.bedrooms : undefined,
      bathrooms: typeof data.bathrooms === 'number' ? data.bathrooms : undefined,
      parking_spots: typeof data.parking_spots === 'number' ? data.parking_spots : undefined,
      year_built:
        typeof data.year_built === 'number' && data.year_built >= 1800
          ? data.year_built
          : undefined,
      is_rented: data.is_rented,
      monthly_rent: typeof data.monthly_rent === 'number' ? data.monthly_rent : undefined,
      rent_currency: data.rent_currency,
      occupancy_rate:
        typeof data.occupancy_rate === 'number' ? data.occupancy_rate : undefined,
      monthly_expenses:
        typeof data.monthly_expenses === 'number' ? data.monthly_expenses : undefined,
      property_tax_annual:
        typeof data.property_tax_annual === 'number' ? data.property_tax_annual : undefined,
      insurance_annual:
        typeof data.insurance_annual === 'number' ? data.insurance_annual : undefined,
      hoa_monthly: typeof data.hoa_monthly === 'number' ? data.hoa_monthly : undefined,
      current_estimated_value:
        typeof data.current_estimated_value === 'number' &&
        data.current_estimated_value > 0
          ? data.current_estimated_value
          : undefined,
      notes: data.notes || undefined,
    }

    mutation.mutate(input)
  }

  // Loading state
  if (isLoading) {
    return <EditFormSkeleton />
  }

  // Error state
  if (error || !property) {
    return (
      <div className="container mx-auto py-6 px-4 max-w-3xl">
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
        </Card>
      </div>
    )
  }

  return (
    <div className="container mx-auto py-6 px-4 max-w-3xl">
      {/* Header */}
      <div className="mb-6">
        <Button variant="ghost" size="sm" asChild className="mb-4">
          <Link href={`/dashboard/portfolio/${propertyId}`}>
            <ArrowLeft className="mr-2 h-4 w-4" />
            Volver a Detalles
          </Link>
        </Button>
        <h1 className="text-2xl font-bold tracking-tight">Editar Propiedad</h1>
        <p className="text-muted-foreground">
          Modifica los detalles de {property.name}
        </p>
      </div>

      <Form {...form}>
        <form
          onSubmit={form.handleSubmit(onSubmit, (errors) =>
            console.log('Form validation errors:', errors)
          )}
          className="space-y-6"
        >
          {/* Basic Info Section */}
          <CollapsibleSection
            title="Informacion Basica"
            description="Nombre, tipo y proposito de la propiedad"
            icon={Building2}
            defaultOpen={true}
          >
            <div className="space-y-4">
              <FormField
                control={form.control}
                name="name"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel>Nombre de la Propiedad *</FormLabel>
                    <FormControl>
                      <Input placeholder="Ej: Apartamento en Piantini" {...field} />
                    </FormControl>
                    <FormDescription>
                      Un nombre descriptivo para identificar la propiedad
                    </FormDescription>
                    <FormMessage />
                  </FormItem>
                )}
              />

              <FormField
                control={form.control}
                name="property_type"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel>Tipo de Propiedad *</FormLabel>
                    <Select onValueChange={field.onChange} value={field.value}>
                      <FormControl>
                        <SelectTrigger>
                          <SelectValue placeholder="Seleccionar tipo" />
                        </SelectTrigger>
                      </FormControl>
                      <SelectContent>
                        {PROPERTY_TYPES.map((type) => (
                          <SelectItem key={type.value} value={type.value}>
                            {type.label}
                          </SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                    <FormMessage />
                  </FormItem>
                )}
              />

              <FormField
                control={form.control}
                name="purpose"
                render={({ field }) => (
                  <FormItem className="space-y-3">
                    <FormLabel>Proposito *</FormLabel>
                    <FormControl>
                      <RadioGroup
                        onValueChange={field.onChange}
                        value={field.value}
                        className="grid grid-cols-1 sm:grid-cols-2 gap-3"
                      >
                        {PURPOSE_OPTIONS.map((option) => (
                          <div key={option.value}>
                            <label
                              htmlFor={option.value}
                              className={cn(
                                'flex items-start gap-3 rounded-lg border p-3 cursor-pointer transition-colors',
                                field.value === option.value
                                  ? 'border-primary bg-primary/5'
                                  : 'border-input hover:bg-muted/50'
                              )}
                            >
                              <RadioGroupItem value={option.value} id={option.value} />
                              <div className="space-y-1">
                                <p className="text-sm font-medium leading-none">
                                  {option.label}
                                </p>
                                <p className="text-xs text-muted-foreground">
                                  {option.description}
                                </p>
                              </div>
                            </label>
                          </div>
                        ))}
                      </RadioGroup>
                    </FormControl>
                    <FormMessage />
                  </FormItem>
                )}
              />
            </div>
          </CollapsibleSection>

          {/* Location Section */}
          <CollapsibleSection
            title="Ubicacion"
            description="Direccion y coordenadas de la propiedad"
            icon={MapPin}
            defaultOpen={true}
          >
            <div className="space-y-4">
              <FormField
                control={form.control}
                name="province"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel>Provincia *</FormLabel>
                    <Select onValueChange={field.onChange} value={field.value}>
                      <FormControl>
                        <SelectTrigger>
                          <SelectValue placeholder="Seleccionar provincia" />
                        </SelectTrigger>
                      </FormControl>
                      <SelectContent>
                        {DOMINICAN_PROVINCES.map((province) => (
                          <SelectItem key={province} value={province}>
                            {province}
                          </SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                    <FormMessage />
                  </FormItem>
                )}
              />

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <FormField
                  control={form.control}
                  name="city"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel>Ciudad / Municipio</FormLabel>
                      <FormControl>
                        <Input placeholder="Ej: Santo Domingo Este" {...field} />
                      </FormControl>
                      <FormMessage />
                    </FormItem>
                  )}
                />

                <FormField
                  control={form.control}
                  name="sector"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel>Sector</FormLabel>
                      <FormControl>
                        <Input placeholder="Ej: Piantini" {...field} />
                      </FormControl>
                      <FormMessage />
                    </FormItem>
                  )}
                />
              </div>

              <FormField
                control={form.control}
                name="address"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel>Direccion Completa</FormLabel>
                    <FormControl>
                      <Input placeholder="Ej: Calle Principal #123" {...field} />
                    </FormControl>
                    <FormMessage />
                  </FormItem>
                )}
              />

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <FormField
                  control={form.control}
                  name="latitude"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel>Latitud</FormLabel>
                      <FormControl>
                        <Input
                          type="number"
                          step="any"
                          placeholder="Ej: 18.4861"
                          {...field}
                        />
                      </FormControl>
                      <FormMessage />
                    </FormItem>
                  )}
                />

                <FormField
                  control={form.control}
                  name="longitude"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel>Longitud</FormLabel>
                      <FormControl>
                        <Input
                          type="number"
                          step="any"
                          placeholder="Ej: -69.9312"
                          {...field}
                        />
                      </FormControl>
                      <FormMessage />
                    </FormItem>
                  )}
                />
              </div>
            </div>
          </CollapsibleSection>

          {/* Purchase Details Section */}
          <CollapsibleSection
            title="Detalles de Compra"
            description="Precio, fecha y costos de adquisicion"
            icon={DollarSign}
            defaultOpen={true}
          >
            <div className="space-y-4">
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <FormField
                  control={form.control}
                  name="purchase_price"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel>Precio de Compra *</FormLabel>
                      <FormControl>
                        <Input
                          type="number"
                          min="0"
                          step="0.01"
                          placeholder="0.00"
                          {...field}
                        />
                      </FormControl>
                      <FormMessage />
                    </FormItem>
                  )}
                />

                <FormField
                  control={form.control}
                  name="purchase_currency"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel>Moneda *</FormLabel>
                      <Select onValueChange={field.onChange} value={field.value}>
                        <FormControl>
                          <SelectTrigger>
                            <SelectValue placeholder="Seleccionar moneda" />
                          </SelectTrigger>
                        </FormControl>
                        <SelectContent>
                          {CURRENCY_OPTIONS.map((currency) => (
                            <SelectItem key={currency.value} value={currency.value}>
                              {currency.label}
                            </SelectItem>
                          ))}
                        </SelectContent>
                      </Select>
                      <FormMessage />
                    </FormItem>
                  )}
                />
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <FormField
                  control={form.control}
                  name="purchase_date"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel>Fecha de Compra *</FormLabel>
                      <FormControl>
                        <Input type="date" {...field} />
                      </FormControl>
                      <FormMessage />
                    </FormItem>
                  )}
                />

                <FormField
                  control={form.control}
                  name="closing_costs"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel>Costos de Cierre</FormLabel>
                      <FormControl>
                        <Input
                          type="number"
                          min="0"
                          step="0.01"
                          placeholder="0.00"
                          {...field}
                        />
                      </FormControl>
                      <FormDescription>
                        Impuestos, honorarios legales, etc.
                      </FormDescription>
                      <FormMessage />
                    </FormItem>
                  )}
                />
              </div>
            </div>
          </CollapsibleSection>

          {/* Property Characteristics Section */}
          <CollapsibleSection
            title="Caracteristicas"
            description="Area, habitaciones y detalles fisicos"
            icon={Home}
          >
            <div className="space-y-4">
              <div className="grid grid-cols-2 sm:grid-cols-3 gap-4">
                <FormField
                  control={form.control}
                  name="area_m2"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel>Area (m2)</FormLabel>
                      <FormControl>
                        <Input
                          type="number"
                          min="0"
                          step="0.01"
                          placeholder="0"
                          {...field}
                        />
                      </FormControl>
                      <FormMessage />
                    </FormItem>
                  )}
                />

                <FormField
                  control={form.control}
                  name="bedrooms"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel>Habitaciones</FormLabel>
                      <FormControl>
                        <Input type="number" min="0" placeholder="0" {...field} />
                      </FormControl>
                      <FormMessage />
                    </FormItem>
                  )}
                />

                <FormField
                  control={form.control}
                  name="bathrooms"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel>Banos</FormLabel>
                      <FormControl>
                        <Input
                          type="number"
                          min="0"
                          step="0.5"
                          placeholder="0"
                          {...field}
                        />
                      </FormControl>
                      <FormMessage />
                    </FormItem>
                  )}
                />

                <FormField
                  control={form.control}
                  name="parking_spots"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel>Parqueos</FormLabel>
                      <FormControl>
                        <Input type="number" min="0" placeholder="0" {...field} />
                      </FormControl>
                      <FormMessage />
                    </FormItem>
                  )}
                />

                <FormField
                  control={form.control}
                  name="year_built"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel>Ano de Construccion</FormLabel>
                      <FormControl>
                        <Input
                          type="number"
                          min="1800"
                          max={new Date().getFullYear()}
                          placeholder={new Date().getFullYear().toString()}
                          {...field}
                        />
                      </FormControl>
                      <FormMessage />
                    </FormItem>
                  )}
                />
              </div>
            </div>
          </CollapsibleSection>

          {/* Rental Info Section */}
          <CollapsibleSection
            title="Informacion de Alquiler"
            description="Datos de renta si la propiedad esta alquilada"
            icon={Key}
          >
            <div className="space-y-4">
              <FormField
                control={form.control}
                name="is_rented"
                render={({ field }) => (
                  <FormItem className="flex flex-row items-start space-x-3 space-y-0 rounded-md border p-4">
                    <FormControl>
                      <Checkbox
                        checked={field.value}
                        onCheckedChange={field.onChange}
                      />
                    </FormControl>
                    <div className="space-y-1 leading-none">
                      <FormLabel>Propiedad Alquilada</FormLabel>
                      <FormDescription>
                        Marca esta opcion si la propiedad actualmente genera ingresos por
                        alquiler
                      </FormDescription>
                    </div>
                  </FormItem>
                )}
              />

              {isRented && (
                <div className="space-y-4 animate-in fade-in-50 duration-200">
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                    <FormField
                      control={form.control}
                      name="monthly_rent"
                      render={({ field }) => (
                        <FormItem>
                          <FormLabel>Alquiler Mensual *</FormLabel>
                          <FormControl>
                            <Input
                              type="number"
                              min="0"
                              step="0.01"
                              placeholder="0.00"
                              {...field}
                            />
                          </FormControl>
                          <FormMessage />
                        </FormItem>
                      )}
                    />

                    <FormField
                      control={form.control}
                      name="rent_currency"
                      render={({ field }) => (
                        <FormItem>
                          <FormLabel>Moneda del Alquiler</FormLabel>
                          <Select onValueChange={field.onChange} value={field.value}>
                            <FormControl>
                              <SelectTrigger>
                                <SelectValue placeholder="Seleccionar moneda" />
                              </SelectTrigger>
                            </FormControl>
                            <SelectContent>
                              {CURRENCY_OPTIONS.map((currency) => (
                                <SelectItem key={currency.value} value={currency.value}>
                                  {currency.label}
                                </SelectItem>
                              ))}
                            </SelectContent>
                          </Select>
                          <FormMessage />
                        </FormItem>
                      )}
                    />
                  </div>

                  <FormField
                    control={form.control}
                    name="occupancy_rate"
                    render={({ field }) => (
                      <FormItem>
                        <FormLabel>Tasa de Ocupacion (%)</FormLabel>
                        <FormControl>
                          <Input
                            type="number"
                            min="0"
                            max="100"
                            placeholder="100"
                            {...field}
                          />
                        </FormControl>
                        <FormDescription>
                          Porcentaje del tiempo que la propiedad esta ocupada (0-100)
                        </FormDescription>
                        <FormMessage />
                      </FormItem>
                    )}
                  />
                </div>
              )}
            </div>
          </CollapsibleSection>

          {/* Operating Expenses Section */}
          <CollapsibleSection
            title="Gastos Operativos"
            description="Impuestos, seguros y mantenimiento"
            icon={Calculator}
          >
            <div className="space-y-4">
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <FormField
                  control={form.control}
                  name="monthly_expenses"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel>Gastos Mensuales</FormLabel>
                      <FormControl>
                        <Input
                          type="number"
                          min="0"
                          step="0.01"
                          placeholder="0.00"
                          {...field}
                        />
                      </FormControl>
                      <FormDescription>Mantenimiento, servicios, etc.</FormDescription>
                      <FormMessage />
                    </FormItem>
                  )}
                />

                <FormField
                  control={form.control}
                  name="hoa_monthly"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel>Cuota de Mantenimiento</FormLabel>
                      <FormControl>
                        <Input
                          type="number"
                          min="0"
                          step="0.01"
                          placeholder="0.00"
                          {...field}
                        />
                      </FormControl>
                      <FormDescription>Condominio o HOA mensual</FormDescription>
                      <FormMessage />
                    </FormItem>
                  )}
                />

                <FormField
                  control={form.control}
                  name="property_tax_annual"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel>Impuesto Predial Anual</FormLabel>
                      <FormControl>
                        <Input
                          type="number"
                          min="0"
                          step="0.01"
                          placeholder="0.00"
                          {...field}
                        />
                      </FormControl>
                      <FormMessage />
                    </FormItem>
                  )}
                />

                <FormField
                  control={form.control}
                  name="insurance_annual"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel>Seguro Anual</FormLabel>
                      <FormControl>
                        <Input
                          type="number"
                          min="0"
                          step="0.01"
                          placeholder="0.00"
                          {...field}
                        />
                      </FormControl>
                      <FormMessage />
                    </FormItem>
                  )}
                />
              </div>
            </div>
          </CollapsibleSection>

          {/* Valuation Section */}
          <CollapsibleSection
            title="Valuacion"
            description="Valor actual estimado y notas"
            icon={FileText}
          >
            <div className="space-y-4">
              <FormField
                control={form.control}
                name="current_estimated_value"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel>Valor Actual Estimado</FormLabel>
                    <FormControl>
                      <Input
                        type="number"
                        min="0"
                        step="0.01"
                        placeholder="0.00"
                        {...field}
                      />
                    </FormControl>
                    <FormDescription>
                      Valor de mercado estimado actual (si es diferente al precio de compra)
                    </FormDescription>
                    <FormMessage />
                  </FormItem>
                )}
              />

              <FormField
                control={form.control}
                name="notes"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel>Notas</FormLabel>
                    <FormControl>
                      <Textarea
                        placeholder="Notas adicionales sobre la propiedad..."
                        className="resize-none"
                        rows={4}
                        {...field}
                      />
                    </FormControl>
                    <FormDescription>
                      Informacion adicional relevante para tu inversion
                    </FormDescription>
                    <FormMessage />
                  </FormItem>
                )}
              />
            </div>
          </CollapsibleSection>

          {/* Form Actions */}
          <div className="flex flex-col-reverse sm:flex-row gap-3 pt-4">
            <Button
              type="button"
              variant="outline"
              onClick={() => router.push(`/dashboard/portfolio/${propertyId}`)}
              className="w-full sm:w-auto"
            >
              Cancelar
            </Button>
            <Button
              type="submit"
              disabled={mutation.isPending}
              className="w-full sm:w-auto"
            >
              {mutation.isPending ? (
                <>
                  <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                  Guardando...
                </>
              ) : (
                'Guardar Cambios'
              )}
            </Button>
          </div>
        </form>
      </Form>
    </div>
  )
}
