import Image from 'next/image'
import Link from 'next/link'
import { notFound } from 'next/navigation'
import { MapPin, Bed, Bath, Square, ArrowLeft, Heart, Share2, CheckCircle2, MessageCircle, Phone } from 'lucide-react'

import { fetchProperty } from '@/lib/api/properties'
import { formatCurrency, formatArea } from '@/lib/utils'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { Separator } from '@/components/ui/separator'
import { InvestmentDashboard } from '@/components/investment/investment-dashboard'
import { MortgageCalculator } from '@/components/mortgage'
import { VideoPlayer, isVideoMimeType, inferMimeType } from '@/components/ui/video-player'

export default async function PropertyDetailPage({ params }: { params: Promise<{ id: string }> }) {
  try {
    const { id } = await params
    const property = await fetchProperty(id)

    // Process media items with mime type detection
    const mediaItems = (property.images || []).map((img: any) => {
      const mimeType = img.mime_type || inferMimeType(img.public_url || '')
      return {
        ...img,
        mime_type: mimeType,
        isVideo: isVideoMimeType(mimeType),
      }
    })

    const mainMedia = mediaItems.find((img: any) => img.is_main) || mediaItems[0]
    const otherMedia = mediaItems.filter((img: any) => img !== mainMedia).slice(0, 3)

    return (
      <main className="min-h-screen bg-slate-50 dark:bg-slate-950 pb-20">
        {/* Navigation Breadcrumb */}
        <div className="container mx-auto px-4 py-6">
          <Link href="/properties" className="inline-flex items-center text-sm font-medium text-slate-500 hover:text-primary transition-colors">
            <ArrowLeft className="w-4 h-4 mr-2" />
            Volver a la búsqueda
          </Link>
        </div>

        {/* Gallery Section - Masonry/Grid feel with Video Support */}
        <section className="container mx-auto px-4 mb-10">
          <div className="grid grid-cols-1 lg:grid-cols-4 gap-4 h-[50vh] min-h-[400px] rounded-3xl overflow-hidden shadow-2xl shadow-slate-200/50 dark:shadow-black/20">
            <div className="lg:col-span-3 relative h-full bg-slate-200 dark:bg-slate-800">
              {mainMedia ? (
                mainMedia.isVideo ? (
                  <VideoPlayer
                    src={mainMedia.public_url}
                    poster={mainMedia.thumbnail_url}
                    alt={mainMedia.alt_text || property.title}
                    className="absolute inset-0 w-full h-full"
                    aspectRatio="4/3"
                  />
                ) : (
                  <Image
                    src={mainMedia.public_url}
                    alt={mainMedia.alt_text || property.title}
                    fill
                    className="object-cover"
                    priority
                    sizes="(max-width: 1024px) 100vw, 75vw"
                  />
                )
              ) : null}
              {/* Gradient overlay only for images */}
              {mainMedia && !mainMedia.isVideo && (
                <div className="absolute inset-0 bg-gradient-to-t from-black/60 via-transparent to-transparent opacity-60" />
              )}

              <div className="absolute bottom-6 left-6 right-6 text-white z-10 pointer-events-none">
                 <Badge className="mb-3 bg-primary/90 hover:bg-primary border-0 text-white backdrop-blur-md pointer-events-auto">
                    {property.transaction_type === 'venta' ? 'En Venta' : 'En Alquiler'}
                 </Badge>
                 <h1 className="text-3xl md:text-5xl font-black tracking-tighter leading-tight mb-2 text-balance drop-shadow-lg">
                    {property.title}
                 </h1>
                 <div className="flex items-center text-slate-200 font-medium text-lg drop-shadow-md">
                  <MapPin className="w-5 h-5 mr-2 text-primary" />
                  <span>
                    {property.location.neighborhood
                      ? `${property.location.neighborhood}, ${property.location.city || property.location.province}`
                      : `${property.location.city || property.location.province}`}
                  </span>
                </div>
              </div>
            </div>

            <div className="hidden lg:grid grid-rows-3 gap-4 h-full">
               {otherMedia.map((media: any, idx: number) => (
                 <div key={idx} className="relative w-full h-full bg-slate-200 dark:bg-slate-800 overflow-hidden">
                    {media.isVideo ? (
                      <VideoPlayer
                        src={media.public_url}
                        poster={media.thumbnail_url}
                        alt={media.alt_text || 'Video de propiedad'}
                        className="absolute inset-0 w-full h-full"
                      />
                    ) : (
                      <Image
                        src={media.public_url}
                        alt={media.alt_text || 'Imagen de propiedad'}
                        fill
                        className="object-cover hover:scale-110 transition-transform duration-700"
                        sizes="25vw"
                      />
                    )}
                 </div>
               ))}
               {(!otherMedia || otherMedia.length < 3) && (
                 <div className="relative w-full h-full bg-slate-100 dark:bg-slate-900 flex items-center justify-center text-slate-400">
                    <span className="text-xs font-semibold">Ver más fotos</span>
                 </div>
               )}
            </div>
          </div>
        </section>

        <section className="container mx-auto px-4">
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-12">
            
            {/* Main Content */}
            <div className="lg:col-span-8 space-y-12">
              
              {/* Key Specs */}
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
                 <div className="bg-card p-6 rounded-2xl border border-border shadow-sm flex flex-col items-center justify-center text-center">
                    <Bed className="w-8 h-8 text-primary mb-3" />
                    <span className="text-2xl font-bold text-foreground">{property.bedrooms || 0}</span>
                    <span className="text-sm text-muted-foreground font-medium">Habitaciones</span>
                 </div>
                 <div className="bg-card p-6 rounded-2xl border border-border shadow-sm flex flex-col items-center justify-center text-center">
                    <Bath className="w-8 h-8 text-primary mb-3" />
                    <span className="text-2xl font-bold text-foreground">{property.bathrooms || 0}</span>
                    <span className="text-sm text-muted-foreground font-medium">Baños</span>
                 </div>
                 <div className="bg-card p-6 rounded-2xl border border-border shadow-sm flex flex-col items-center justify-center text-center">
                    <Square className="w-8 h-8 text-primary mb-3" />
                    <span className="text-2xl font-bold text-foreground">{property.area_m2 ? formatArea(property.area_m2).replace('m²', '') : '-'}</span>
                    <span className="text-sm text-muted-foreground font-medium">Metros Cuadrados</span>
                 </div>
              </div>

              {/* Description */}
              <div className="space-y-6">
                <h3 className="text-2xl font-bold text-slate-900 dark:text-white tracking-tight">Sobre esta propiedad</h3>
                <div className="prose prose-slate dark:prose-invert max-w-none text-lg text-slate-600 dark:text-slate-300 leading-relaxed">
                  <p>{property.description || "No hay descripción disponible para esta propiedad."}</p>
                </div>
              </div>

              {/* Features */}
              {property.features && property.features.length > 0 && (
                <div className="space-y-6">
                  <h3 className="text-2xl font-bold text-slate-900 dark:text-white tracking-tight">Comodidades y Características</h3>
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                    {property.features.map((f: string, i: number) => (
                      <div key={i} className="flex items-center p-3 rounded-xl bg-slate-50 dark:bg-slate-900/50 border border-slate-100 dark:border-slate-800">
                        <CheckCircle2 className="w-5 h-5 text-green-500 mr-3 shrink-0" />
                        <span className="text-slate-700 dark:text-slate-200 font-medium capitalize">{f.replace(/_/g, ' ')}</span>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Investment Analytics Dashboard */}
              {property.transaction_type === 'venta' && (
                <div className="bg-white dark:bg-slate-900 p-6 md:p-8 rounded-3xl border border-slate-100 dark:border-slate-800 shadow-lg">
                  <InvestmentDashboard
                    propertyId={id}
                    price={property.price}
                    currency={property.currency}
                    areaM2={property.area_m2}
                    propertyType={property.property_type}
                    location={property.location}
                  />
                </div>
              )}

              {/* Mortgage Calculator */}
              {property.transaction_type === 'venta' && (
                <div className="bg-white dark:bg-slate-900 rounded-3xl border border-slate-100 dark:border-slate-800 shadow-lg overflow-hidden">
                  <MortgageCalculator
                    propertyPrice={property.price}
                    currency={property.currency as 'DOP' | 'USD'}
                  />
                </div>
              )}
            </div>

            {/* Sidebar Sticky */}
            <div className="lg:col-span-4">
              <div className="sticky top-24 space-y-6">
                {/* Price Card */}
                <div className="bg-white dark:bg-slate-900 p-8 rounded-3xl border border-slate-100 dark:border-slate-800 shadow-xl shadow-slate-200/20 dark:shadow-black/20">
                  <div className="mb-6">
                     <p className="text-slate-500 text-sm font-medium uppercase tracking-wider mb-1">Precio de {property.transaction_type}</p>
                     <div className="flex items-baseline">
                        <span className="text-4xl font-black text-slate-900 dark:text-white tracking-tight">
                          {formatCurrency(property.price, property.currency)}
                        </span>
                        {property.transaction_type === 'alquiler' && (
                          <span className="text-lg text-slate-500 ml-1 font-medium">/mes</span>
                        )}
                     </div>
                  </div>

                  <div className="flex gap-3 mb-6">
                    {property.agent?.phone && (
                      <Button
                        className="flex-1 rounded-xl h-12 text-base font-bold shadow-lg shadow-green-500/25 bg-green-600 hover:bg-green-700"
                        asChild
                      >
                        <a
                          href={`https://wa.me/${property.agent.phone.replace(/[^0-9]/g, '')}?text=${encodeURIComponent(`Hola, me interesa la propiedad: ${property.title}`)}`}
                          target="_blank"
                          rel="noopener noreferrer"
                        >
                          <MessageCircle className="w-5 h-5 mr-2" />
                          WhatsApp
                        </a>
                      </Button>
                    )}
                    <Button variant="outline" size="icon" className="rounded-xl h-12 w-12 border-slate-200 dark:border-slate-800">
                      <Heart className="w-5 h-5" />
                    </Button>
                    <Button variant="outline" size="icon" className="rounded-xl h-12 w-12 border-slate-200 dark:border-slate-800">
                      <Share2 className="w-5 h-5" />
                    </Button>
                  </div>

                  <Separator className="my-6 bg-slate-100 dark:bg-slate-800" />

                  {/* Owner/Agent Profile */}
                  <div className="space-y-4">
                    <p className="text-sm font-medium text-slate-500 uppercase tracking-wider">Contactar al Propietario</p>
                    <div className="flex items-center gap-4">
                      <div className="w-12 h-12 rounded-full bg-slate-200 dark:bg-slate-800 flex items-center justify-center overflow-hidden">
                        {property.agent?.photo_url ? (
                          <Image
                            src={property.agent.photo_url}
                            alt={property.agent.name || 'Propietario'}
                            width={48}
                            height={48}
                            className="object-cover"
                          />
                        ) : (
                          <span className="text-slate-500 font-bold">
                            {property.agent?.name?.charAt(0)?.toUpperCase() || 'P'}
                          </span>
                        )}
                      </div>
                      <div className="flex-1">
                        <p className="font-bold text-slate-900 dark:text-white">
                          {property.agent?.name || 'Propietario'}
                        </p>
                        {property.agent?.company && (
                          <p className="text-sm text-slate-500">{property.agent.company}</p>
                        )}
                      </div>
                    </div>

                    {property.agent?.phone && !property.agent.phone.includes('wa.me') && (
                      <Button variant="outline" className="w-full rounded-xl" asChild>
                        <a href={`tel:${property.agent.phone}`}>
                          <Phone className="w-4 h-4 mr-2" />
                          Llamar
                        </a>
                      </Button>
                    )}
                  </div>
                </div>

                {/* Safety Card */}
                <div className="bg-blue-50 dark:bg-blue-900/10 p-6 rounded-3xl border border-blue-100 dark:border-blue-900/20">
                   <h4 className="font-bold text-blue-900 dark:text-blue-100 mb-2">Compra Segura</h4>
                   <p className="text-sm text-blue-700 dark:text-blue-300 leading-relaxed">
                     Esta propiedad ha sido verificada por el equipo de NiceHouse RD. Todos los documentos están en regla.
                   </p>
                </div>
              </div>
            </div>

          </div>
        </section>
      </main>
    )
  } catch {
    notFound()
  }
}