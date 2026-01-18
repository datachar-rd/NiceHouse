'use client'

import { useState, useEffect } from 'react'
import { useRouter } from 'next/navigation'
import { useAuth } from '@/providers/auth-provider'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { 
  Plus, 
  Edit3, 
  Trash2, 
  Eye, 
  MapPin, 
  BedDouble, 
  Bath, 
  Car,
  DollarSign,
  Heart,
  MoreVertical
} from 'lucide-react'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu"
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
} from "@/components/ui/alert-dialog"
import { authFetch } from '@/lib/auth-utils'
import { API_BASE_URL } from '@/lib/constants'

interface Property {
  id: string
  title: string
  description?: string
  property_type: string
  listing_type: string
  status: string
  price_sale?: number
  price_rent_monthly?: number
  price_usd_sale?: number
  price_usd_rent_monthly?: number
  bedrooms?: number
  bathrooms?: number
  parking_spots?: number
  area_total?: number
  address_street: string
  address_city: string
  address_province: string
  primary_image_url?: string
  views_count: number
  favorites_count: number
  featured: boolean
  created_at: string
  updated_at: string
}

const statusColors = {
  draft: 'bg-gray-100 text-gray-800',
  active: 'bg-green-100 text-green-800',
  pending: 'bg-yellow-100 text-yellow-800',
  sold: 'bg-blue-100 text-blue-800',
  rented: 'bg-purple-100 text-purple-800',
  inactive: 'bg-red-100 text-red-800',
  expired: 'bg-orange-100 text-orange-800',
}

const propertyTypeLabels = {
  house: 'Casa',
  apartment: 'Apartamento',
  condo: 'Condominio',
  townhouse: 'Casa Adosada',
  villa: 'Villa',
  penthouse: 'Penthouse',
  studio: 'Estudio',
  land: 'Terreno',
  commercial: 'Comercial',
  office: 'Oficina',
  warehouse: 'Almacén',
}

const listingTypeLabels = {
  sale: 'Venta',
  rent: 'Alquiler',
  both: 'Venta/Alquiler',
}

export default function PropertiesDashboard() {
  const { user, isLoading } = useAuth()
  const router = useRouter()
  const [properties, setProperties] = useState<Property[]>([])
  const [loading, setLoading] = useState(true)
  const [deletingId, setDeletingId] = useState<string | null>(null)

  useEffect(() => {
    if (isLoading) return
    
    if (!user) {
      router.push('/auth/login?redirect=/dashboard/properties')
      return
    }

    fetchProperties()
  }, [user, isLoading, router])

  const fetchProperties = async () => {
    try {
      setLoading(true)
      const response = await authFetch(`${API_BASE_URL}/properties/my-properties`)
      
      if (response.ok) {
        const data = await response.json()
        setProperties(data.items || data)
      } else {
        console.error('Failed to fetch properties')
      }
    } catch (error) {
      console.error('Error fetching properties:', error)
    } finally {
      setLoading(false)
    }
  }

  const handleDelete = async (propertyId: string) => {
    try {
      setDeletingId(propertyId)
      const response = await authFetch(`${API_BASE_URL}/properties/${propertyId}`, {
        method: 'DELETE'
      })

      if (response.ok) {
        setProperties(properties.filter(p => p.id !== propertyId))
      } else {
        console.error('Failed to delete property')
      }
    } catch (error) {
      console.error('Error deleting property:', error)
    } finally {
      setDeletingId(null)
    }
  }

  const formatPrice = (price?: number, currency: string = 'DOP') => {
    if (!price) return null
    const symbol = currency === 'USD' ? 'US$' : 'RD$'
    return `${symbol} ${price.toLocaleString()}`
  }

  const formatDate = (dateString: string) => {
    return new Date(dateString).toLocaleDateString('es-DO', {
      year: 'numeric',
      month: 'short',
      day: 'numeric'
    })
  }

  if (isLoading || loading) {
    return (
      <div className="container mx-auto px-4 py-8">
        <div className="animate-pulse">
          <div className="h-8 bg-gray-300 rounded mb-4"></div>
          <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-3">
            {[1, 2, 3].map(i => (
              <div key={i} className="h-64 bg-gray-300 rounded"></div>
            ))}
          </div>
        </div>
      </div>
    )
  }

  return (
    <div className="container mx-auto px-4 py-8">
      <div className="flex justify-between items-center mb-8">
        <div>
          <h1 className="text-3xl font-bold">Mis Propiedades</h1>
          <p className="text-gray-600 mt-2">
            Gestiona tus listados de propiedades
          </p>
        </div>
        <Button 
          onClick={() => router.push('/properties/new')}
          className="flex items-center gap-2"
        >
          <Plus className="h-4 w-4" />
          Nueva Propiedad
        </Button>
      </div>

      {properties.length === 0 ? (
        <Card className="text-center p-8">
          <CardHeader>
            <CardTitle>No tienes propiedades aún</CardTitle>
            <CardDescription>
              Comienza creando tu primera propiedad para mostrar a los usuarios
            </CardDescription>
          </CardHeader>
          <CardContent>
            <Button 
              onClick={() => router.push('/properties/new')}
              className="flex items-center gap-2 mx-auto"
            >
              <Plus className="h-4 w-4" />
              Crear Primera Propiedad
            </Button>
          </CardContent>
        </Card>
      ) : (
        <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-3">
          {properties.map((property) => (
            <Card key={property.id} className="overflow-hidden">
              <div className="relative">
                {property.primary_image_url ? (
                  <img
                    src={property.primary_image_url}
                    alt={property.title}
                    className="w-full h-48 object-cover"
                  />
                ) : (
                  <div className="w-full h-48 bg-gray-200 flex items-center justify-center">
                    <span className="text-gray-500">Sin imagen</span>
                  </div>
                )}
                
                <div className="absolute top-3 left-3 flex gap-2">
                  <Badge 
                    variant="secondary" 
                    className={statusColors[property.status as keyof typeof statusColors]}
                  >
                    {property.status.charAt(0).toUpperCase() + property.status.slice(1)}
                  </Badge>
                  {property.featured && (
                    <Badge variant="default" className="bg-yellow-500">
                      Destacada
                    </Badge>
                  )}
                </div>

                <div className="absolute top-3 right-3">
                  <DropdownMenu>
                    <DropdownMenuTrigger asChild>
                      <Button variant="secondary" size="sm">
                        <MoreVertical className="h-4 w-4" />
                      </Button>
                    </DropdownMenuTrigger>
                    <DropdownMenuContent align="end">
                      <DropdownMenuItem 
                        onClick={() => router.push(`/properties/${property.id}`)}
                      >
                        <Eye className="h-4 w-4 mr-2" />
                        Ver Detalles
                      </DropdownMenuItem>
                      <DropdownMenuItem 
                        onClick={() => router.push(`/dashboard/properties/${property.id}/edit`)}
                      >
                        <Edit3 className="h-4 w-4 mr-2" />
                        Editar
                      </DropdownMenuItem>
                      <AlertDialog>
                        <AlertDialogTrigger asChild>
                          <DropdownMenuItem onSelect={(e) => e.preventDefault()}>
                            <Trash2 className="h-4 w-4 mr-2" />
                            Eliminar
                          </DropdownMenuItem>
                        </AlertDialogTrigger>
                        <AlertDialogContent>
                          <AlertDialogHeader>
                            <AlertDialogTitle>¿Eliminar propiedad?</AlertDialogTitle>
                            <AlertDialogDescription>
                              Esta acción no se puede deshacer. La propiedad será eliminada permanentemente.
                            </AlertDialogDescription>
                          </AlertDialogHeader>
                          <AlertDialogFooter>
                            <AlertDialogCancel>Cancelar</AlertDialogCancel>
                            <AlertDialogAction
                              onClick={() => handleDelete(property.id)}
                              disabled={deletingId === property.id}
                              className="bg-red-500 hover:bg-red-600"
                            >
                              {deletingId === property.id ? 'Eliminando...' : 'Eliminar'}
                            </AlertDialogAction>
                          </AlertDialogFooter>
                        </AlertDialogContent>
                      </AlertDialog>
                    </DropdownMenuContent>
                  </DropdownMenu>
                </div>
              </div>

              <CardHeader className="pb-3">
                <div className="flex justify-between items-start">
                  <div>
                    <CardTitle className="text-lg line-clamp-1">
                      {property.title}
                    </CardTitle>
                    <CardDescription className="flex items-center gap-1 mt-1">
                      <MapPin className="h-3 w-3" />
                      {property.address_city}, {property.address_province}
                    </CardDescription>
                  </div>
                </div>
              </CardHeader>

              <CardContent className="pt-0">
                <div className="space-y-3">
                  <div className="flex justify-between items-center">
                    <span className="text-sm text-gray-600">
                      {propertyTypeLabels[property.property_type as keyof typeof propertyTypeLabels]} • {listingTypeLabels[property.listing_type as keyof typeof listingTypeLabels]}
                    </span>
                  </div>

                  <div className="space-y-1">
                    {property.price_sale && (
                      <div className="font-semibold text-lg text-green-600">
                        {formatPrice(property.price_sale, 'DOP')}
                        {property.price_usd_sale && (
                          <span className="text-sm text-gray-500 ml-2">
                            ({formatPrice(property.price_usd_sale, 'USD')})
                          </span>
                        )}
                      </div>
                    )}
                    {property.price_rent_monthly && (
                      <div className="font-semibold text-lg text-blue-600">
                        {formatPrice(property.price_rent_monthly, 'DOP')}/mes
                        {property.price_usd_rent_monthly && (
                          <span className="text-sm text-gray-500 ml-2">
                            ({formatPrice(property.price_usd_rent_monthly, 'USD')}/mes)
                          </span>
                        )}
                      </div>
                    )}
                  </div>

                  <div className="flex items-center gap-4 text-sm text-gray-600">
                    {property.bedrooms && (
                      <div className="flex items-center gap-1">
                        <BedDouble className="h-4 w-4" />
                        {property.bedrooms}
                      </div>
                    )}
                    {property.bathrooms && (
                      <div className="flex items-center gap-1">
                        <Bath className="h-4 w-4" />
                        {property.bathrooms}
                      </div>
                    )}
                    {property.parking_spots && (
                      <div className="flex items-center gap-1">
                        <Car className="h-4 w-4" />
                        {property.parking_spots}
                      </div>
                    )}
                  </div>

                  {property.area_total && (
                    <div className="text-sm text-gray-600">
                      {property.area_total} m²
                    </div>
                  )}

                  <div className="flex items-center justify-between pt-2 border-t">
                    <div className="flex items-center gap-3 text-sm text-gray-500">
                      <div className="flex items-center gap-1">
                        <Eye className="h-3 w-3" />
                        {property.views_count}
                      </div>
                      <div className="flex items-center gap-1">
                        <Heart className="h-3 w-3" />
                        {property.favorites_count}
                      </div>
                    </div>
                    <span className="text-xs text-gray-400">
                      {formatDate(property.updated_at)}
                    </span>
                  </div>
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      )}
    </div>
  )
}