'use client'

import { useState, useEffect } from 'react'
import { useRouter, useParams } from 'next/navigation'
import { useAuth } from '@/providers/auth-provider'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Textarea } from '@/components/ui/textarea'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Form, FormControl, FormField, FormItem, FormLabel, FormMessage } from '@/components/ui/form'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Checkbox } from '@/components/ui/checkbox'
import { dominican_provinces } from '@/lib/constants'
import { authFetch } from '@/lib/auth-utils'
import { API_BASE_URL } from '@/lib/constants'
import { ArrowLeft, Save, Loader2 } from 'lucide-react'

const propertySchema = z.object({
  title: z.string().min(1, 'El título es requerido').max(200),
  description: z.string().optional(),
  property_type: z.enum(['house', 'apartment', 'condo', 'townhouse', 'villa', 'penthouse', 'studio', 'land', 'commercial', 'office', 'warehouse']),
  listing_type: z.enum(['sale', 'rent', 'both']),
  status: z.enum(['draft', 'active', 'pending', 'sold', 'rented', 'inactive', 'expired']).optional(),
  price_sale: z.number().min(0).optional(),
  price_rent_monthly: z.number().min(0).optional(),
  price_usd_sale: z.number().min(0).optional(),
  price_usd_rent_monthly: z.number().min(0).optional(),
  bedrooms: z.number().min(0).optional(),
  bathrooms: z.number().min(0).optional(),
  parking_spots: z.number().min(0).optional(),
  area_total: z.number().min(0).optional(),
  area_built: z.number().min(0).optional(),
  area_land: z.number().min(0).optional(),
  address_street: z.string().min(1, 'La dirección es requerida').max(255),
  address_sector: z.string().max(100).optional(),
  address_city: z.string().min(1, 'La ciudad es requerida').max(100),
  address_province: z.string().min(1, 'La provincia es requerida'),
  address_postal_code: z.string().max(10).optional(),
  year_built: z.number().min(1900).max(2030).optional(),
  condition: z.enum(['excellent', 'very_good', 'good', 'fair', 'needs_renovation', 'new_construction']).optional(),
  furnished: z.boolean().optional(),
  pets_allowed: z.boolean().optional(),
  hoa_fee: z.number().min(0).optional(),
  maintenance_fee: z.number().min(0).optional(),
  featured: z.boolean().optional(),
})

type PropertyFormData = z.infer<typeof propertySchema>

interface Property extends PropertyFormData {
  id: string
  owner_id: string
  created_at: string
  updated_at: string
}

const propertyTypeOptions = [
  { value: 'house', label: 'Casa' },
  { value: 'apartment', label: 'Apartamento' },
  { value: 'condo', label: 'Condominio' },
  { value: 'townhouse', label: 'Casa Adosada' },
  { value: 'villa', label: 'Villa' },
  { value: 'penthouse', label: 'Penthouse' },
  { value: 'studio', label: 'Estudio' },
  { value: 'land', label: 'Terreno' },
  { value: 'commercial', label: 'Comercial' },
  { value: 'office', label: 'Oficina' },
  { value: 'warehouse', label: 'Almacén' },
]

const listingTypeOptions = [
  { value: 'sale', label: 'Solo Venta' },
  { value: 'rent', label: 'Solo Alquiler' },
  { value: 'both', label: 'Venta y Alquiler' },
]

const statusOptions = [
  { value: 'draft', label: 'Borrador' },
  { value: 'active', label: 'Activo' },
  { value: 'pending', label: 'Pendiente' },
  { value: 'sold', label: 'Vendido' },
  { value: 'rented', label: 'Alquilado' },
  { value: 'inactive', label: 'Inactivo' },
  { value: 'expired', label: 'Expirado' },
]

const conditionOptions = [
  { value: 'excellent', label: 'Excelente' },
  { value: 'very_good', label: 'Muy Buena' },
  { value: 'good', label: 'Buena' },
  { value: 'fair', label: 'Regular' },
  { value: 'needs_renovation', label: 'Necesita Renovación' },
  { value: 'new_construction', label: 'Nueva Construcción' },
]

export default function EditProperty() {
  const { user, isLoading } = useAuth()
  const router = useRouter()
  const params = useParams()
  const propertyId = params.id as string
  
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [property, setProperty] = useState<Property | null>(null)

  const form = useForm<PropertyFormData>({
    resolver: zodResolver(propertySchema),
    defaultValues: {
      title: '',
      description: '',
      property_type: 'house',
      listing_type: 'sale',
      status: 'draft',
      bedrooms: 0,
      bathrooms: 0,
      parking_spots: 0,
      address_street: '',
      address_city: '',
      address_province: '',
      furnished: false,
      pets_allowed: false,
      featured: false,
    }
  })

  const watchListingType = form.watch('listing_type')

  useEffect(() => {
    if (isLoading) return
    
    if (!user) {
      router.push('/auth/login?redirect=/dashboard/properties')
      return
    }

    fetchProperty()
  }, [user, isLoading, router, propertyId])

  const fetchProperty = async () => {
    try {
      setLoading(true)
      const response = await authFetch(`${API_BASE_URL}/properties/${propertyId}`)
      
      if (response.ok) {
        const data = await response.json()
        setProperty(data)
        
        // Reset form with fetched data
        form.reset({
          title: data.title || '',
          description: data.description || '',
          property_type: data.property_type,
          listing_type: data.listing_type,
          status: data.status,
          price_sale: data.price_sale || undefined,
          price_rent_monthly: data.price_rent_monthly || undefined,
          price_usd_sale: data.price_usd_sale || undefined,
          price_usd_rent_monthly: data.price_usd_rent_monthly || undefined,
          bedrooms: data.bedrooms || undefined,
          bathrooms: data.bathrooms || undefined,
          parking_spots: data.parking_spots || undefined,
          area_total: data.area_total || undefined,
          area_built: data.area_built || undefined,
          area_land: data.area_land || undefined,
          address_street: data.address_street || '',
          address_sector: data.address_sector || '',
          address_city: data.address_city || '',
          address_province: data.address_province || '',
          address_postal_code: data.address_postal_code || '',
          year_built: data.year_built || undefined,
          condition: data.condition || undefined,
          furnished: data.furnished || false,
          pets_allowed: data.pets_allowed || false,
          hoa_fee: data.hoa_fee || undefined,
          maintenance_fee: data.maintenance_fee || undefined,
          featured: data.featured || false,
        })
      } else if (response.status === 404) {
        router.push('/dashboard/properties')
      } else {
        console.error('Failed to fetch property')
      }
    } catch (error) {
      console.error('Error fetching property:', error)
    } finally {
      setLoading(false)
    }
  }

  const onSubmit = async (data: PropertyFormData) => {
    try {
      setSaving(true)
      
      const payload = {
        ...data,
        // Convert empty strings to null for optional fields
        description: data.description || null,
        address_sector: data.address_sector || null,
        address_postal_code: data.address_postal_code || null,
        price_sale: data.price_sale || null,
        price_rent_monthly: data.price_rent_monthly || null,
        price_usd_sale: data.price_usd_sale || null,
        price_usd_rent_monthly: data.price_usd_rent_monthly || null,
        bedrooms: data.bedrooms || null,
        bathrooms: data.bathrooms || null,
        parking_spots: data.parking_spots || null,
        area_total: data.area_total || null,
        area_built: data.area_built || null,
        area_land: data.area_land || null,
        year_built: data.year_built || null,
        condition: data.condition || null,
        hoa_fee: data.hoa_fee || null,
        maintenance_fee: data.maintenance_fee || null,
      }

      const response = await authFetch(`${API_BASE_URL}/properties/${propertyId}`, {
        method: 'PUT',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(payload),
      })

      if (response.ok) {
        router.push('/dashboard/properties')
      } else {
        const errorData = await response.json()
        console.error('Error updating property:', errorData)
      }
    } catch (error) {
      console.error('Error updating property:', error)
    } finally {
      setSaving(false)
    }
  }

  if (isLoading || loading) {
    return (
      <div className="container mx-auto px-4 py-8">
        <div className="animate-pulse">
          <div className="h-8 bg-gray-300 rounded mb-4"></div>
          <div className="space-y-4">
            {[1, 2, 3, 4].map(i => (
              <div key={i} className="h-32 bg-gray-300 rounded"></div>
            ))}
          </div>
        </div>
      </div>
    )
  }

  if (!property) {
    return (
      <div className="container mx-auto px-4 py-8">
        <Card>
          <CardContent className="p-6">
            <p>Propiedad no encontrada</p>
          </CardContent>
        </Card>
      </div>
    )
  }

  return (
    <div className="container mx-auto px-4 py-8 max-w-4xl">
      <div className="flex items-center gap-4 mb-8">
        <Button
          variant="ghost"
          size="sm"
          onClick={() => router.push('/dashboard/properties')}
        >
          <ArrowLeft className="h-4 w-4 mr-2" />
          Volver
        </Button>
        <div>
          <h1 className="text-3xl font-bold">Editar Propiedad</h1>
          <p className="text-gray-600 mt-1">{property.title}</p>
        </div>
      </div>

      <Form {...form}>
        <form onSubmit={form.handleSubmit(onSubmit)} className="space-y-8">
          {/* Basic Information */}
          <Card>
            <CardHeader>
              <CardTitle>Información Básica</CardTitle>
              <CardDescription>Detalles principales de la propiedad</CardDescription>
            </CardHeader>
            <CardContent className="space-y-6">
              <FormField
                control={form.control}
                name="title"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel>Título de la Propiedad *</FormLabel>
                    <FormControl>
                      <Input placeholder="Ej: Casa moderna con 3 habitaciones en Piantini" {...field} />
                    </FormControl>
                    <FormMessage />
                  </FormItem>
                )}
              />

              <FormField
                control={form.control}
                name="description"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel>Descripción</FormLabel>
                    <FormControl>
                      <Textarea 
                        placeholder="Describe las características principales de tu propiedad..."
                        rows={4}
                        {...field}
                      />
                    </FormControl>
                    <FormMessage />
                  </FormItem>
                )}
              />

              <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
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
                          {propertyTypeOptions.map(option => (
                            <SelectItem key={option.value} value={option.value}>
                              {option.label}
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
                  name="listing_type"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel>Tipo de Listado *</FormLabel>
                      <Select onValueChange={field.onChange} value={field.value}>
                        <FormControl>
                          <SelectTrigger>
                            <SelectValue placeholder="Seleccionar listado" />
                          </SelectTrigger>
                        </FormControl>
                        <SelectContent>
                          {listingTypeOptions.map(option => (
                            <SelectItem key={option.value} value={option.value}>
                              {option.label}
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
                  name="status"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel>Estado</FormLabel>
                      <Select onValueChange={field.onChange} value={field.value}>
                        <FormControl>
                          <SelectTrigger>
                            <SelectValue placeholder="Seleccionar estado" />
                          </SelectTrigger>
                        </FormControl>
                        <SelectContent>
                          {statusOptions.map(option => (
                            <SelectItem key={option.value} value={option.value}>
                              {option.label}
                            </SelectItem>
                          ))}
                        </SelectContent>
                      </Select>
                      <FormMessage />
                    </FormItem>
                  )}
                />
              </div>
            </CardContent>
          </Card>

          {/* Pricing */}
          <Card>
            <CardHeader>
              <CardTitle>Precios</CardTitle>
              <CardDescription>
                {watchListingType === 'sale' && 'Precio de venta'}
                {watchListingType === 'rent' && 'Precio de alquiler mensual'}
                {watchListingType === 'both' && 'Precios de venta y alquiler'}
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-6">
              {(watchListingType === 'sale' || watchListingType === 'both') && (
                <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                  <FormField
                    control={form.control}
                    name="price_sale"
                    render={({ field }) => (
                      <FormItem>
                        <FormLabel>Precio de Venta (RD$)</FormLabel>
                        <FormControl>
                          <Input 
                            type="number" 
                            placeholder="5000000"
                            {...field}
                            onChange={e => field.onChange(e.target.value ? parseFloat(e.target.value) : undefined)}
                          />
                        </FormControl>
                        <FormMessage />
                      </FormItem>
                    )}
                  />
                  <FormField
                    control={form.control}
                    name="price_usd_sale"
                    render={({ field }) => (
                      <FormItem>
                        <FormLabel>Precio de Venta (US$)</FormLabel>
                        <FormControl>
                          <Input 
                            type="number" 
                            placeholder="85000"
                            {...field}
                            onChange={e => field.onChange(e.target.value ? parseFloat(e.target.value) : undefined)}
                          />
                        </FormControl>
                        <FormMessage />
                      </FormItem>
                    )}
                  />
                </div>
              )}

              {(watchListingType === 'rent' || watchListingType === 'both') && (
                <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                  <FormField
                    control={form.control}
                    name="price_rent_monthly"
                    render={({ field }) => (
                      <FormItem>
                        <FormLabel>Alquiler Mensual (RD$)</FormLabel>
                        <FormControl>
                          <Input 
                            type="number" 
                            placeholder="25000"
                            {...field}
                            onChange={e => field.onChange(e.target.value ? parseFloat(e.target.value) : undefined)}
                          />
                        </FormControl>
                        <FormMessage />
                      </FormItem>
                    )}
                  />
                  <FormField
                    control={form.control}
                    name="price_usd_rent_monthly"
                    render={({ field }) => (
                      <FormItem>
                        <FormLabel>Alquiler Mensual (US$)</FormLabel>
                        <FormControl>
                          <Input 
                            type="number" 
                            placeholder="425"
                            {...field}
                            onChange={e => field.onChange(e.target.value ? parseFloat(e.target.value) : undefined)}
                          />
                        </FormControl>
                        <FormMessage />
                      </FormItem>
                    )}
                  />
                </div>
              )}
            </CardContent>
          </Card>

          {/* Property Details */}
          <Card>
            <CardHeader>
              <CardTitle>Detalles de la Propiedad</CardTitle>
              <CardDescription>Características físicas y espacios</CardDescription>
            </CardHeader>
            <CardContent className="space-y-6">
              <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                <FormField
                  control={form.control}
                  name="bedrooms"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel>Habitaciones</FormLabel>
                      <FormControl>
                        <Input 
                          type="number" 
                          min="0"
                          {...field}
                          onChange={e => field.onChange(e.target.value ? parseInt(e.target.value) : undefined)}
                        />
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
                      <FormLabel>Baños</FormLabel>
                      <FormControl>
                        <Input 
                          type="number" 
                          min="0"
                          step="0.5"
                          {...field}
                          onChange={e => field.onChange(e.target.value ? parseFloat(e.target.value) : undefined)}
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
                        <Input 
                          type="number" 
                          min="0"
                          {...field}
                          onChange={e => field.onChange(e.target.value ? parseInt(e.target.value) : undefined)}
                        />
                      </FormControl>
                      <FormMessage />
                    </FormItem>
                  )}
                />
              </div>

              <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                <FormField
                  control={form.control}
                  name="area_total"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel>Área Total (m²)</FormLabel>
                      <FormControl>
                        <Input 
                          type="number" 
                          min="0"
                          step="0.01"
                          {...field}
                          onChange={e => field.onChange(e.target.value ? parseFloat(e.target.value) : undefined)}
                        />
                      </FormControl>
                      <FormMessage />
                    </FormItem>
                  )}
                />

                <FormField
                  control={form.control}
                  name="area_built"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel>Área Construida (m²)</FormLabel>
                      <FormControl>
                        <Input 
                          type="number" 
                          min="0"
                          step="0.01"
                          {...field}
                          onChange={e => field.onChange(e.target.value ? parseFloat(e.target.value) : undefined)}
                        />
                      </FormControl>
                      <FormMessage />
                    </FormItem>
                  )}
                />

                <FormField
                  control={form.control}
                  name="area_land"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel>Área del Terreno (m²)</FormLabel>
                      <FormControl>
                        <Input 
                          type="number" 
                          min="0"
                          step="0.01"
                          {...field}
                          onChange={e => field.onChange(e.target.value ? parseFloat(e.target.value) : undefined)}
                        />
                      </FormControl>
                      <FormMessage />
                    </FormItem>
                  )}
                />
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                <FormField
                  control={form.control}
                  name="year_built"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel>Año de Construcción</FormLabel>
                      <FormControl>
                        <Input 
                          type="number" 
                          min="1900"
                          max="2030"
                          placeholder="2020"
                          {...field}
                          onChange={e => field.onChange(e.target.value ? parseInt(e.target.value) : undefined)}
                        />
                      </FormControl>
                      <FormMessage />
                    </FormItem>
                  )}
                />

                <FormField
                  control={form.control}
                  name="condition"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel>Condición</FormLabel>
                      <Select onValueChange={field.onChange} value={field.value || ''}>
                        <FormControl>
                          <SelectTrigger>
                            <SelectValue placeholder="Seleccionar condición" />
                          </SelectTrigger>
                        </FormControl>
                        <SelectContent>
                          {conditionOptions.map(option => (
                            <SelectItem key={option.value} value={option.value}>
                              {option.label}
                            </SelectItem>
                          ))}
                        </SelectContent>
                      </Select>
                      <FormMessage />
                    </FormItem>
                  )}
                />
              </div>
            </CardContent>
          </Card>

          {/* Location */}
          <Card>
            <CardHeader>
              <CardTitle>Ubicación</CardTitle>
              <CardDescription>Dirección y ubicación de la propiedad</CardDescription>
            </CardHeader>
            <CardContent className="space-y-6">
              <FormField
                control={form.control}
                name="address_street"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel>Dirección de la Calle *</FormLabel>
                    <FormControl>
                      <Input placeholder="Ej: Calle José Amado Soler #25" {...field} />
                    </FormControl>
                    <FormMessage />
                  </FormItem>
                )}
              />

              <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                <FormField
                  control={form.control}
                  name="address_sector"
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

                <FormField
                  control={form.control}
                  name="address_postal_code"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel>Código Postal</FormLabel>
                      <FormControl>
                        <Input placeholder="10107" {...field} />
                      </FormControl>
                      <FormMessage />
                    </FormItem>
                  )}
                />
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                <FormField
                  control={form.control}
                  name="address_city"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel>Ciudad *</FormLabel>
                      <FormControl>
                        <Input placeholder="Santo Domingo" {...field} />
                      </FormControl>
                      <FormMessage />
                    </FormItem>
                  )}
                />

                <FormField
                  control={form.control}
                  name="address_province"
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
                          {dominican_provinces.map(province => (
                            <SelectItem key={province.name} value={province.name}>
                              {province.name}
                            </SelectItem>
                          ))}
                        </SelectContent>
                      </Select>
                      <FormMessage />
                    </FormItem>
                  )}
                />
              </div>
            </CardContent>
          </Card>

          {/* Additional Details & Settings */}
          <Card>
            <CardHeader>
              <CardTitle>Detalles Adicionales</CardTitle>
              <CardDescription>Configuraciones y características especiales</CardDescription>
            </CardHeader>
            <CardContent className="space-y-6">
              <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                <FormField
                  control={form.control}
                  name="hoa_fee"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel>Cuota HOA/Mantenimiento (RD$/mes)</FormLabel>
                      <FormControl>
                        <Input 
                          type="number" 
                          min="0"
                          placeholder="3500"
                          {...field}
                          onChange={e => field.onChange(e.target.value ? parseFloat(e.target.value) : undefined)}
                        />
                      </FormControl>
                      <FormMessage />
                    </FormItem>
                  )}
                />

                <FormField
                  control={form.control}
                  name="maintenance_fee"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel>Cuota de Mantenimiento Adicional (RD$/mes)</FormLabel>
                      <FormControl>
                        <Input 
                          type="number" 
                          min="0"
                          placeholder="1200"
                          {...field}
                          onChange={e => field.onChange(e.target.value ? parseFloat(e.target.value) : undefined)}
                        />
                      </FormControl>
                      <FormMessage />
                    </FormItem>
                  )}
                />
              </div>

              <div className="space-y-4">
                <FormField
                  control={form.control}
                  name="furnished"
                  render={({ field }) => (
                    <FormItem className="flex flex-row items-center space-x-3 space-y-0">
                      <FormControl>
                        <Checkbox
                          checked={field.value}
                          onCheckedChange={field.onChange}
                        />
                      </FormControl>
                      <div className="space-y-1 leading-none">
                        <FormLabel>Amueblado</FormLabel>
                      </div>
                    </FormItem>
                  )}
                />

                <FormField
                  control={form.control}
                  name="pets_allowed"
                  render={({ field }) => (
                    <FormItem className="flex flex-row items-center space-x-3 space-y-0">
                      <FormControl>
                        <Checkbox
                          checked={field.value}
                          onCheckedChange={field.onChange}
                        />
                      </FormControl>
                      <div className="space-y-1 leading-none">
                        <FormLabel>Se Permiten Mascotas</FormLabel>
                      </div>
                    </FormItem>
                  )}
                />

                <FormField
                  control={form.control}
                  name="featured"
                  render={({ field }) => (
                    <FormItem className="flex flex-row items-center space-x-3 space-y-0">
                      <FormControl>
                        <Checkbox
                          checked={field.value}
                          onCheckedChange={field.onChange}
                        />
                      </FormControl>
                      <div className="space-y-1 leading-none">
                        <FormLabel>Propiedad Destacada</FormLabel>
                      </div>
                    </FormItem>
                  )}
                />
              </div>
            </CardContent>
          </Card>

          {/* Action Buttons */}
          <div className="flex justify-end gap-4">
            <Button
              type="button"
              variant="outline"
              onClick={() => router.push('/dashboard/properties')}
            >
              Cancelar
            </Button>
            <Button type="submit" disabled={saving}>
              {saving && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}
              <Save className="mr-2 h-4 w-4" />
              {saving ? 'Guardando...' : 'Guardar Cambios'}
            </Button>
          </div>
        </form>
      </Form>
    </div>
  )
}