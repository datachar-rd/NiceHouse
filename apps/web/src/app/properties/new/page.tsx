"use client"

import * as React from 'react'
import { useRouter } from 'next/navigation'
import { 
  ArrowLeft, 
  Building2, 
  MapPin, 
  DollarSign, 
  Home, 
  Image as ImageIcon, 
  Camera,
  Bed,
  Bath,
  Car,
  Ruler,
  Calendar,
  Type,
  FileText
} from 'lucide-react'
import ImageUpload from '@/components/properties/image-upload'

import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Textarea } from '@/components/ui/textarea'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Checkbox } from '@/components/ui/checkbox'
import { authFetch } from '@/lib/api/client'
import { dominican_provinces } from '@/lib/constants'
import { useToast } from '@/components/ui/use-toast'
import { useAuth } from '@/providers/auth-provider'
import { CompleteProfileModal } from '@/components/profile/complete-profile-modal'

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1'

// Property types matching backend enums (Spanish values)
const PROPERTY_TYPES = [
  { value: 'casa', label: 'Casa' },
  { value: 'apartamento', label: 'Apartamento' },
  { value: 'villa', label: 'Villa' },
  { value: 'penthouse', label: 'Penthouse' },
  { value: 'estudio', label: 'Estudio' },
  { value: 'duplex', label: 'Duplex' },
  { value: 'triplex', label: 'Triplex' },
  { value: 'townhouse', label: 'Townhouse' },
  { value: 'solar', label: 'Solar/Terreno' },
  { value: 'edificio', label: 'Edificio' },
  { value: 'oficina', label: 'Oficina' },
  { value: 'local_comercial', label: 'Local Comercial' },
  { value: 'bodega', label: 'Bodega/Almacén' },
]

// Listing types matching backend TransactionType enum (Spanish values)
const LISTING_TYPES = [
  { value: 'venta', label: 'Venta' },
  { value: 'alquiler', label: 'Alquiler' },
  { value: 'venta_alquiler', label: 'Venta y Alquiler' },
]

interface PropertyFormData {
  title: string
  description: string
  property_type: string
  listing_type: string
  price_sale?: number
  price_rent_monthly?: number
  price_usd_sale?: number
  price_usd_rent_monthly?: number
  bedrooms?: number
  bathrooms?: number
  parking_spots?: number
  area_total?: number
  area_built?: number
  area_land?: number
  address_street: string
  address_sector?: string
  address_city: string
  address_province: string
  address_postal_code?: string
  latitude?: number
  longitude?: number
  year_built?: number
  furnished?: boolean
  pets_allowed?: boolean
  hoa_fee?: number
  maintenance_fee?: number
}

// DEV MODE: Skip auth check in development for easier testing
const DEV_MODE = process.env.NODE_ENV === 'development'

export default function NewPropertyPage() {
  const router = useRouter()
  const { toast } = useToast()
  const { isAuthenticated, isLoading: authLoading, user } = useAuth()

  // Profile completion state
  const [showProfileModal, setShowProfileModal] = React.useState(false)
  const [missingFields, setMissingFields] = React.useState<string[]>([])
  const [profileChecked, setProfileChecked] = React.useState(false)

  const [formData, setFormData] = React.useState<PropertyFormData>({
    title: '',
    description: '',
    property_type: '',
    listing_type: '',
    address_street: '',
    address_city: '',
    address_province: '',
  })

  const [loading, setLoading] = React.useState(false)
  const [errors, setErrors] = React.useState<Record<string, string>>({})
  const [createdPropertyId, setCreatedPropertyId] = React.useState<string | null>(null)
  const [showImageUpload, setShowImageUpload] = React.useState(false)

  // Redirect if not authenticated (skip in dev mode)
  React.useEffect(() => {
    if (!DEV_MODE && !authLoading && !isAuthenticated) {
      router.push('/auth/signin?redirect=/properties/new')
    }
  }, [isAuthenticated, authLoading, router])

  // Check if user can publish (has complete profile)
  React.useEffect(() => {
    const checkCanPublish = async () => {
      if (!isAuthenticated || authLoading || profileChecked) return

      try {
        const res = await authFetch(`${API_BASE_URL}/users/me/can-publish`)
        if (res.ok) {
          const data = await res.json()
          if (!data.can_publish) {
            setMissingFields(data.missing_fields || [])
            setShowProfileModal(true)
          }
        }
      } catch (err) {
        console.error('Error checking publish eligibility:', err)
      } finally {
        setProfileChecked(true)
      }
    }

    checkCanPublish()
  }, [isAuthenticated, authLoading, profileChecked])

  if (!DEV_MODE && authLoading) {
    return <div className="min-h-screen flex items-center justify-center">Cargando...</div>
  }

  if (!DEV_MODE && !isAuthenticated) {
    return null
  }

  const validateForm = (): boolean => {
    const newErrors: Record<string, string> = {}

    if (!formData.title.trim()) newErrors.title = 'El título es requerido'
    if (!formData.property_type) newErrors.property_type = 'El tipo de propiedad es requerido'
    if (!formData.listing_type) newErrors.listing_type = 'El tipo de listado es requerido'
    if (!formData.address_street.trim()) newErrors.address_street = 'La dirección es requerida'
    if (!formData.address_city.trim()) newErrors.address_city = 'La ciudad es requerida'
    if (!formData.address_province) newErrors.address_province = 'La provincia es requerida'

    // Price validation based on listing type
    if (formData.listing_type === 'venta' || formData.listing_type === 'venta_alquiler') {
      if (!formData.price_sale && !formData.price_usd_sale) {
        newErrors.price_sale = 'El precio de venta es requerido'
      }
    }
    if (formData.listing_type === 'alquiler' || formData.listing_type === 'venta_alquiler') {
      if (!formData.price_rent_monthly && !formData.price_usd_rent_monthly) {
        newErrors.price_rent_monthly = 'El precio de alquiler es requerido'
      }
    }

    setErrors(newErrors)
    return Object.keys(newErrors).length === 0
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    
    if (!validateForm()) {
      toast({
        variant: "destructive",
        title: "Error en el formulario",
        description: "Por favor corrige los errores antes de continuar.",
      })
      return
    }

    setLoading(true)
    
    try {
      // Clean data - remove empty optional fields
      const cleanData = Object.fromEntries(
        Object.entries(formData).filter(([_, value]) => 
          value !== '' && value !== null && value !== undefined
        )
      )

      console.log('Creating property with data:', cleanData)
      
      const response = await authFetch(`${API_BASE_URL}/properties/`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(cleanData),
      })
      
      console.log('Response status:', response.status)

      if (!response.ok) {
        const errorData = await response.json()
        console.error('Property creation failed:', {
          status: response.status,
          statusText: response.statusText,
          error: errorData
        })
        throw new Error(errorData.detail || errorData.message || `Error ${response.status}: ${response.statusText}`)
      }

      const property = await response.json()
      
      setCreatedPropertyId(property.id)
      setShowImageUpload(true)
      
      toast({
        title: "¡Propiedad creada!",
        description: "Ahora puedes agregar imágenes a tu propiedad.",
      })
      
    } catch (error) {
      console.error('Error creating property:', error)
      toast({
        variant: "destructive",
        title: "Error",
        description: error instanceof Error ? error.message : 'No se pudo crear la propiedad',
      })
    } finally {
      setLoading(false)
    }
  }

  const updateFormData = (field: keyof PropertyFormData, value: any) => {
    setFormData(prev => ({ ...prev, [field]: value }))
    // Clear error when field is updated
    if (errors[field]) {
      setErrors(prev => ({ ...prev, [field]: '' }))
    }
  }

  const showSalePrice = formData.listing_type === 'venta' || formData.listing_type === 'venta_alquiler'
  const showRentPrice = formData.listing_type === 'alquiler' || formData.listing_type === 'venta_alquiler'

  return (
    <main className="min-h-screen bg-background">
      <div className="container mx-auto px-4 py-8 max-w-4xl">
        {/* Header */}
        <div className="mb-8">
          <Button
            variant="ghost"
            onClick={() => router.back()}
            className="mb-4"
          >
            <ArrowLeft className="w-4 h-4 mr-2" />
            Volver
          </Button>
          
          <h1 className="text-3xl font-bold mb-2 text-foreground">Publicar Nueva Propiedad</h1>
          <p className="text-muted-foreground">
            Completa la información de tu propiedad para publicarla en NiceHouse RD
          </p>
        </div>

        <form onSubmit={handleSubmit} className="space-y-8">
          {/* Basic Information */}
          <Card className="property-form-card">
            <CardHeader className="property-form-header">
              <div className="property-form-title">
                <div className="property-form-title-icon">
                  <Building2 className="w-5 h-5" />
                </div>
                <div>
                  <CardTitle className="property-form-title-text">
                    Información Básica
                  </CardTitle>
                  <CardDescription className="property-form-description">
                    Información general sobre tu propiedad
                  </CardDescription>
                </div>
              </div>
            </CardHeader>
            <CardContent className="space-y-6 pt-6">
              <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                <div className="lg:col-span-2">
                  <Label htmlFor="title" className="property-form-label">
                    Título de la Propiedad <span className="property-form-required">*</span>
                  </Label>
                  <div className="property-form-input-wrapper">
                    <div className="property-form-icon">
                      <Type className="w-4 h-4" />
                    </div>
                    <Input
                      id="title"
                      value={formData.title}
                      onChange={(e) => updateFormData('title', e.target.value)}
                      placeholder="Ej: Hermosa Casa en Piantini con Jardín"
                      className={`property-form-input ${errors.title ? 'property-form-error' : ''}`}
                    />
                  </div>
                  {errors.title && <p className="property-form-error-text">{errors.title}</p>}
                </div>

                <div>
                  <Label htmlFor="property_type" className="property-form-label">
                    Tipo de Propiedad <span className="property-form-required">*</span>
                  </Label>
                  <Select 
                    value={formData.property_type} 
                    onValueChange={(value) => updateFormData('property_type', value)}
                  >
                    <SelectTrigger className={`property-form-select ${errors.property_type ? 'property-form-error' : ''}`}>
                      <SelectValue placeholder="Selecciona el tipo" />
                    </SelectTrigger>
                    <SelectContent>
                      {PROPERTY_TYPES.map((type) => (
                        <SelectItem key={type.value} value={type.value}>
                          {type.label}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                  {errors.property_type && <p className="property-form-error-text">{errors.property_type}</p>}
                </div>

                <div>
                  <Label htmlFor="listing_type" className="property-form-label">
                    Tipo de Listado <span className="property-form-required">*</span>
                  </Label>
                  <Select 
                    value={formData.listing_type} 
                    onValueChange={(value) => updateFormData('listing_type', value)}
                  >
                    <SelectTrigger className={`property-form-select ${errors.listing_type ? 'property-form-error' : ''}`}>
                      <SelectValue placeholder="Selecciona el tipo" />
                    </SelectTrigger>
                    <SelectContent>
                      {LISTING_TYPES.map((type) => (
                        <SelectItem key={type.value} value={type.value}>
                          {type.label}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                  {errors.listing_type && <p className="property-form-error-text">{errors.listing_type}</p>}
                </div>

                <div className="lg:col-span-2">
                  <Label htmlFor="description" className="property-form-label">
                    Descripción
                  </Label>
                  <Textarea
                    id="description"
                    value={formData.description}
                    onChange={(e) => updateFormData('description', e.target.value)}
                    placeholder="Describe tu propiedad, sus características especiales, ubicación, etc."
                    className="property-form-textarea"
                  />
                </div>
              </div>
            </CardContent>
          </Card>

          {/* Pricing */}
          <Card className="property-form-card">
            <CardHeader className="property-form-header">
              <div className="property-form-title">
                <div className="property-form-title-icon">
                  <DollarSign className="w-5 h-5" />
                </div>
                <div>
                  <CardTitle className="property-form-title-text">
                    Precios
                  </CardTitle>
                  <CardDescription className="property-form-description">
                    Establece los precios en pesos dominicanos (DOP) y opcionalmente en USD
                  </CardDescription>
                </div>
              </div>
            </CardHeader>
            <CardContent className="pt-6">
              {!showSalePrice && !showRentPrice && (
                <p className="text-muted-foreground text-sm">
                  Selecciona un tipo de listado arriba para ver los campos de precio.
                </p>
              )}
              <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                {showSalePrice && (
                  <>
                    <div>
                      <Label htmlFor="price_sale" className="property-form-label">
                        Precio de Venta (DOP) <span className="property-form-required">*</span>
                      </Label>
                      <div className="property-form-input-wrapper">
                        <div className="property-form-icon">
                          <DollarSign className="w-4 h-4" />
                        </div>
                        <Input
                          id="price_sale"
                          type="number"
                          value={formData.price_sale || ''}
                          onChange={(e) => updateFormData('price_sale', e.target.value ? Number(e.target.value) : undefined)}
                          placeholder="0"
                          className={`property-form-input ${errors.price_sale ? 'property-form-error' : ''}`}
                        />
                      </div>
                      {errors.price_sale && <p className="property-form-error-text">{errors.price_sale}</p>}
                    </div>
                    <div>
                      <Label htmlFor="price_usd_sale" className="property-form-label">
                        Precio de Venta (USD)
                      </Label>
                      <div className="property-form-input-wrapper">
                        <div className="property-form-icon">
                          <DollarSign className="w-4 h-4" />
                        </div>
                        <Input
                          id="price_usd_sale"
                          type="number"
                          value={formData.price_usd_sale || ''}
                          onChange={(e) => updateFormData('price_usd_sale', e.target.value ? Number(e.target.value) : undefined)}
                          placeholder="0"
                          className="property-form-input"
                        />
                      </div>
                    </div>
                  </>
                )}

                {showRentPrice && (
                  <>
                    <div>
                      <Label htmlFor="price_rent_monthly" className="property-form-label">
                        Precio de Alquiler Mensual (DOP) <span className="property-form-required">*</span>
                      </Label>
                      <div className="property-form-input-wrapper">
                        <div className="property-form-icon">
                          <DollarSign className="w-4 h-4" />
                        </div>
                        <Input
                          id="price_rent_monthly"
                          type="number"
                          value={formData.price_rent_monthly || ''}
                          onChange={(e) => updateFormData('price_rent_monthly', e.target.value ? Number(e.target.value) : undefined)}
                          placeholder="0"
                          className={`property-form-input ${errors.price_rent_monthly ? 'property-form-error' : ''}`}
                        />
                      </div>
                      {errors.price_rent_monthly && <p className="property-form-error-text">{errors.price_rent_monthly}</p>}
                    </div>
                    <div>
                      <Label htmlFor="price_usd_rent_monthly" className="property-form-label">
                        Precio de Alquiler Mensual (USD)
                      </Label>
                      <div className="property-form-input-wrapper">
                        <div className="property-form-icon">
                          <DollarSign className="w-4 h-4" />
                        </div>
                        <Input
                          id="price_usd_rent_monthly"
                          type="number"
                          value={formData.price_usd_rent_monthly || ''}
                          onChange={(e) => updateFormData('price_usd_rent_monthly', e.target.value ? Number(e.target.value) : undefined)}
                          placeholder="0"
                          className="property-form-input"
                        />
                      </div>
                    </div>
                  </>
                )}
              </div>
            </CardContent>
          </Card>

          {/* Property Details */}
          <Card className="property-form-card">
            <CardHeader className="property-form-header">
              <div className="property-form-title">
                <div className="property-form-title-icon">
                  <Home className="w-5 h-5" />
                </div>
                <div>
                  <CardTitle className="property-form-title-text">
                    Detalles de la Propiedad
                  </CardTitle>
                  <CardDescription className="property-form-description">
                    Especificaciones y características de tu propiedad
                  </CardDescription>
                </div>
              </div>
            </CardHeader>
            <CardContent className="pt-6">
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                <div>
                  <Label htmlFor="bedrooms" className="property-form-label">Habitaciones</Label>
                  <div className="property-form-input-wrapper">
                    <div className="property-form-icon">
                      <Bed className="w-4 h-4" />
                    </div>
                    <Input
                      id="bedrooms"
                      type="number"
                      value={formData.bedrooms || ''}
                      onChange={(e) => updateFormData('bedrooms', e.target.value ? Number(e.target.value) : undefined)}
                      placeholder="0"
                      min="0"
                      className="property-form-input"
                    />
                  </div>
                </div>
                <div>
                  <Label htmlFor="bathrooms" className="property-form-label">Baños</Label>
                  <div className="property-form-input-wrapper">
                    <div className="property-form-icon">
                      <Bath className="w-4 h-4" />
                    </div>
                    <Input
                      id="bathrooms"
                      type="number"
                      step="0.5"
                      value={formData.bathrooms || ''}
                      onChange={(e) => updateFormData('bathrooms', e.target.value ? Number(e.target.value) : undefined)}
                      placeholder="0"
                      min="0"
                      className="property-form-input"
                    />
                  </div>
                </div>
                <div>
                  <Label htmlFor="parking_spots" className="property-form-label">Parqueos</Label>
                  <div className="property-form-input-wrapper">
                    <div className="property-form-icon">
                      <Car className="w-4 h-4" />
                    </div>
                    <Input
                      id="parking_spots"
                      type="number"
                      value={formData.parking_spots || ''}
                      onChange={(e) => updateFormData('parking_spots', e.target.value ? Number(e.target.value) : undefined)}
                      placeholder="0"
                      min="0"
                      className="property-form-input"
                    />
                  </div>
                </div>
                <div>
                  <Label htmlFor="area_total" className="property-form-label">Área Total (m²)</Label>
                  <div className="property-form-input-wrapper">
                    <div className="property-form-icon">
                      <Ruler className="w-4 h-4" />
                    </div>
                    <Input
                      id="area_total"
                      type="number"
                      value={formData.area_total || ''}
                      onChange={(e) => updateFormData('area_total', e.target.value ? Number(e.target.value) : undefined)}
                      placeholder="0"
                      min="0"
                      className="property-form-input"
                    />
                  </div>
                </div>
                <div>
                  <Label htmlFor="area_built" className="property-form-label">Área Construida (m²)</Label>
                  <div className="property-form-input-wrapper">
                    <div className="property-form-icon">
                      <Ruler className="w-4 h-4" />
                    </div>
                    <Input
                      id="area_built"
                      type="number"
                      value={formData.area_built || ''}
                      onChange={(e) => updateFormData('area_built', e.target.value ? Number(e.target.value) : undefined)}
                      placeholder="0"
                      min="0"
                      className="property-form-input"
                    />
                  </div>
                </div>
                <div>
                  <Label htmlFor="year_built" className="property-form-label">Año de Construcción</Label>
                  <div className="property-form-input-wrapper">
                    <div className="property-form-icon">
                      <Calendar className="w-4 h-4" />
                    </div>
                    <Input
                      id="year_built"
                      type="number"
                      value={formData.year_built || ''}
                      onChange={(e) => updateFormData('year_built', e.target.value ? Number(e.target.value) : undefined)}
                      placeholder="2020"
                      min="1900"
                      max="2030"
                      className="property-form-input"
                    />
                  </div>
                </div>
              </div>

              <div className="mt-6 space-y-4">
                <div className="flex items-center space-x-3">
                  <Checkbox
                    id="furnished"
                    checked={formData.furnished || false}
                    onCheckedChange={(checked) => updateFormData('furnished', checked)}
                    className="property-form-checkbox"
                  />
                  <Label htmlFor="furnished" className="text-sm text-foreground cursor-pointer">Amueblada</Label>
                </div>
                <div className="flex items-center space-x-3">
                  <Checkbox
                    id="pets_allowed"
                    checked={formData.pets_allowed || false}
                    onCheckedChange={(checked) => updateFormData('pets_allowed', checked)}
                    className="property-form-checkbox"
                  />
                  <Label htmlFor="pets_allowed" className="text-sm text-foreground cursor-pointer">Se permiten mascotas</Label>
                </div>
              </div>
            </CardContent>
          </Card>

          {/* Location */}
          <Card className="property-form-card">
            <CardHeader className="property-form-header">
              <div className="property-form-title">
                <div className="property-form-title-icon">
                  <MapPin className="w-5 h-5" />
                </div>
                <div>
                  <CardTitle className="property-form-title-text">
                    Ubicación
                  </CardTitle>
                  <CardDescription className="property-form-description">
                    Información sobre la ubicación de tu propiedad
                  </CardDescription>
                </div>
              </div>
            </CardHeader>
            <CardContent className="space-y-6 pt-6">
              <div>
                <Label htmlFor="address_street" className="property-form-label">
                  Dirección <span className="property-form-required">*</span>
                </Label>
                <div className="property-form-input-wrapper">
                  <div className="property-form-icon">
                    <MapPin className="w-4 h-4" />
                  </div>
                  <Input
                    id="address_street"
                    value={formData.address_street}
                    onChange={(e) => updateFormData('address_street', e.target.value)}
                    placeholder="Ej: Calle Principal #123"
                    className={`property-form-input ${errors.address_street ? 'property-form-error' : ''}`}
                  />
                </div>
                {errors.address_street && <p className="property-form-error-text">{errors.address_street}</p>}
              </div>

              <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
                <div>
                  <Label htmlFor="address_sector" className="property-form-label">Sector</Label>
                  <Input
                    id="address_sector"
                    value={formData.address_sector || ''}
                    onChange={(e) => updateFormData('address_sector', e.target.value)}
                    placeholder="Ej: Piantini"
                    className="property-form-input-no-icon"
                  />
                </div>
                <div>
                  <Label htmlFor="address_city" className="property-form-label">
                    Ciudad <span className="property-form-required">*</span>
                  </Label>
                  <Input
                    id="address_city"
                    value={formData.address_city}
                    onChange={(e) => updateFormData('address_city', e.target.value)}
                    placeholder="Ej: Santo Domingo"
                    className={`property-form-input-no-icon ${errors.address_city ? 'property-form-error' : ''}`}
                  />
                  {errors.address_city && <p className="property-form-error-text">{errors.address_city}</p>}
                </div>
                <div>
                  <Label htmlFor="address_province" className="property-form-label">
                    Provincia <span className="property-form-required">*</span>
                  </Label>
                  <Select 
                    value={formData.address_province} 
                    onValueChange={(value) => updateFormData('address_province', value)}
                  >
                    <SelectTrigger className={`property-form-select ${errors.address_province ? 'property-form-error' : ''}`}>
                      <SelectValue placeholder="Selecciona provincia" />
                    </SelectTrigger>
                    <SelectContent>
                      {dominican_provinces.map((province) => (
                        <SelectItem key={province.slug} value={province.name}>
                          {province.name}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                  {errors.address_province && <p className="property-form-error-text">{errors.address_province}</p>}
                </div>
              </div>
            </CardContent>
          </Card>

          {/* Image Upload - Show after property creation */}
          {showImageUpload && createdPropertyId && (
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center">
                  <Camera className="w-5 h-5 mr-2" />
                  Imágenes de la Propiedad
                </CardTitle>
                <CardDescription>
                  Agrega imágenes para hacer tu propiedad más atractiva
                </CardDescription>
              </CardHeader>
              <CardContent className="pt-6">
                <ImageUpload 
                  propertyId={createdPropertyId}
                  onImagesUpdate={(images) => {
                    if (images.length > 0) {
                      toast({
                        title: "Imágenes agregadas",
                        description: "Las imágenes se han subido correctamente.",
                      })
                    }
                  }}
                />
                
                <div className="mt-6 flex justify-between">
                  <Button
                    type="button"
                    variant="outline"
                    onClick={() => router.push(`/properties/${createdPropertyId}`)}
                  >
                    Ver Propiedad
                  </Button>
                  <Button
                    onClick={() => router.push('/dashboard/properties')}
                  >
                    Ir al Dashboard
                  </Button>
                </div>
              </CardContent>
            </Card>
          )}

          {/* Submit */}
          {!showImageUpload && (
            <div className="flex justify-end gap-4">
              <button
                type="button"
                onClick={() => router.back()}
                disabled={loading}
                className="property-form-btn-secondary"
              >
                Cancelar
              </button>
              <button
                type="submit"
                disabled={loading}
                className="property-form-btn-primary"
              >
                {loading ? 'Publicando...' : 'Publicar Propiedad'}
              </button>
            </div>
          )}
        </form>

        {/* Profile completion modal */}
        <CompleteProfileModal
          open={showProfileModal}
          missingFields={missingFields}
          currentUser={user}
          onComplete={() => {
            setShowProfileModal(false)
            setProfileChecked(false) // Re-check after completing
          }}
        />
      </div>
    </main>
  )
}