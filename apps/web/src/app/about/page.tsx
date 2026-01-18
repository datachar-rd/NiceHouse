import { Metadata } from 'next'
import Link from 'next/link'
import {
  Shield,
  MapPin,
  DollarSign,
  Users,
  Home,
  CheckCircle2,
  ArrowRight,
  Building2,
  Sparkles,
  Globe
} from 'lucide-react'

import { Button } from '@/components/ui/button'

export const metadata: Metadata = {
  title: 'Sobre Nosotros | NiceHouse RD',
  description: 'Conoce NiceHouse RD, el marketplace inmobiliario moderno para República Dominicana. Verificación de propiedades, búsquedas geoespaciales y precios transparentes.',
}

export default function AboutPage() {
  return (
    <main className="min-h-screen">
      {/* Hero Section */}
      <section className="py-16 lg:py-24 bg-gradient-to-b from-muted/50 to-background">
        <div className="container mx-auto px-4">
          <div className="max-w-3xl mx-auto text-center space-y-6">
            <div className="inline-flex items-center px-4 py-1.5 rounded-full bg-primary/10 text-sm font-semibold text-primary">
              <Sparkles className="w-4 h-4 mr-2" />
              Sobre Nosotros
            </div>
            <h1 className="text-4xl md:text-5xl lg:text-6xl font-black text-foreground tracking-tighter">
              El Marketplace Inmobiliario de{' '}
              <span className="text-transparent bg-clip-text bg-gradient-brand">
                República Dominicana
              </span>
            </h1>
            <p className="text-xl text-muted-foreground max-w-2xl mx-auto">
              Conectamos compradores, vendedores y agentes en la plataforma
              inmobiliaria más moderna y transparente del Caribe.
            </p>
          </div>
        </div>
      </section>

      {/* Mission Section */}
      <section className="py-16">
        <div className="container mx-auto px-4">
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-12 items-center">
            <div className="space-y-6">
              <h2 className="text-3xl md:text-4xl font-bold text-foreground">
                Nuestra Misión
              </h2>
              <p className="text-lg text-muted-foreground">
                Democratizar el acceso a propiedades en República Dominicana a través de
                tecnología de punta, verificación rigurosa y total transparencia en cada transacción.
              </p>
              <p className="text-lg text-muted-foreground">
                Creemos que encontrar el hogar o la inversión perfecta no debería ser
                complicado. Por eso, construimos herramientas que hacen el proceso más
                simple, seguro y eficiente para todos los dominicanos.
              </p>
              <div className="flex flex-wrap gap-4 pt-4">
                <div className="flex items-center gap-2 text-sm font-medium text-foreground">
                  <CheckCircle2 className="w-5 h-5 text-primary" />
                  <span>Propiedades verificadas</span>
                </div>
                <div className="flex items-center gap-2 text-sm font-medium text-foreground">
                  <CheckCircle2 className="w-5 h-5 text-primary" />
                  <span>Precios transparentes</span>
                </div>
                <div className="flex items-center gap-2 text-sm font-medium text-foreground">
                  <CheckCircle2 className="w-5 h-5 text-primary" />
                  <span>Soporte local</span>
                </div>
              </div>
            </div>
            <div className="grid grid-cols-2 gap-4">
              <div className="bg-card border border-border rounded-2xl p-6 space-y-2">
                <Building2 className="w-10 h-10 text-primary" />
                <div className="text-3xl font-bold text-foreground">5,000+</div>
                <div className="text-sm text-muted-foreground">Propiedades listadas</div>
              </div>
              <div className="bg-card border border-border rounded-2xl p-6 space-y-2">
                <Users className="w-10 h-10 text-primary" />
                <div className="text-3xl font-bold text-foreground">10,000+</div>
                <div className="text-sm text-muted-foreground">Usuarios activos</div>
              </div>
              <div className="bg-card border border-border rounded-2xl p-6 space-y-2">
                <MapPin className="w-10 h-10 text-primary" />
                <div className="text-3xl font-bold text-foreground">32</div>
                <div className="text-sm text-muted-foreground">Provincias cubiertas</div>
              </div>
              <div className="bg-card border border-border rounded-2xl p-6 space-y-2">
                <Globe className="w-10 h-10 text-primary" />
                <div className="text-3xl font-bold text-foreground">24/7</div>
                <div className="text-sm text-muted-foreground">Disponibilidad</div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Values Section */}
      <section className="py-16 bg-muted/30">
        <div className="container mx-auto px-4">
          <div className="text-center max-w-2xl mx-auto mb-12">
            <h2 className="text-3xl md:text-4xl font-bold text-foreground mb-4">
              Por Qué NiceHouse
            </h2>
            <p className="text-lg text-muted-foreground">
              Construido especialmente para el mercado dominicano, con características
              que importan.
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-8">
            <div className="bg-card border border-border rounded-2xl p-8 space-y-4 hover:shadow-lg hover:-translate-y-1 transition-all duration-300">
              <div className="w-14 h-14 rounded-2xl bg-primary/10 flex items-center justify-center">
                <Shield className="w-7 h-7 text-primary" />
              </div>
              <h3 className="text-xl font-bold text-foreground">
                Verificación de Cédula
              </h3>
              <p className="text-muted-foreground">
                Validamos la identidad de propietarios y agentes con verificación de
                cédula dominicana para mayor seguridad en cada transacción.
              </p>
            </div>

            <div className="bg-card border border-border rounded-2xl p-8 space-y-4 hover:shadow-lg hover:-translate-y-1 transition-all duration-300">
              <div className="w-14 h-14 rounded-2xl bg-primary/10 flex items-center justify-center">
                <MapPin className="w-7 h-7 text-primary" />
              </div>
              <h3 className="text-xl font-bold text-foreground">
                Búsqueda Geoespacial
              </h3>
              <p className="text-muted-foreground">
                Encuentra propiedades por ubicación exacta con mapas interactivos
                y búsquedas por radio. Explora cada barrio de RD con precisión.
              </p>
            </div>

            <div className="bg-card border border-border rounded-2xl p-8 space-y-4 hover:shadow-lg hover:-translate-y-1 transition-all duration-300">
              <div className="w-14 h-14 rounded-2xl bg-primary/10 flex items-center justify-center">
                <DollarSign className="w-7 h-7 text-primary" />
              </div>
              <h3 className="text-xl font-bold text-foreground">
                Precios en DOP y USD
              </h3>
              <p className="text-muted-foreground">
                Ve los precios en pesos dominicanos o dólares estadounidenses.
                Transparencia total sin conversiones ocultas ni sorpresas.
              </p>
            </div>

            <div className="bg-card border border-border rounded-2xl p-8 space-y-4 hover:shadow-lg hover:-translate-y-1 transition-all duration-300">
              <div className="w-14 h-14 rounded-2xl bg-primary/10 flex items-center justify-center">
                <Home className="w-7 h-7 text-primary" />
              </div>
              <h3 className="text-xl font-bold text-foreground">
                Verificación de Propiedades
              </h3>
              <p className="text-muted-foreground">
                Propiedades verificadas con documentación real. Certificados de
                título y matrículas validadas para tu tranquilidad.
              </p>
            </div>

            <div className="bg-card border border-border rounded-2xl p-8 space-y-4 hover:shadow-lg hover:-translate-y-1 transition-all duration-300">
              <div className="w-14 h-14 rounded-2xl bg-primary/10 flex items-center justify-center">
                <Users className="w-7 h-7 text-primary" />
              </div>
              <h3 className="text-xl font-bold text-foreground">
                Agentes Certificados
              </h3>
              <p className="text-muted-foreground">
                Trabaja con agentes inmobiliarios verificados y calificados.
                Revisa sus evaluaciones y experiencia antes de contactarlos.
              </p>
            </div>

            <div className="bg-card border border-border rounded-2xl p-8 space-y-4 hover:shadow-lg hover:-translate-y-1 transition-all duration-300">
              <div className="w-14 h-14 rounded-2xl bg-primary/10 flex items-center justify-center">
                <Sparkles className="w-7 h-7 text-primary" />
              </div>
              <h3 className="text-xl font-bold text-foreground">
                Tecnología Moderna
              </h3>
              <p className="text-muted-foreground">
                Plataforma rápida y moderna, optimizada para móviles.
                Notificaciones en tiempo real y chat integrado.
              </p>
            </div>
          </div>
        </div>
      </section>

      {/* CTA Section */}
      <section className="py-16 lg:py-24">
        <div className="container mx-auto px-4">
          <div className="bg-gradient-brand rounded-3xl p-8 md:p-12 lg:p-16 text-center">
            <h2 className="text-3xl md:text-4xl font-bold text-foreground mb-4">
              Comienza Tu Búsqueda Hoy
            </h2>
            <p className="text-lg text-foreground/80 max-w-2xl mx-auto mb-8">
              Ya sea que busques tu primer hogar, una inversión o quieras vender
              tu propiedad, NiceHouse RD está aquí para ayudarte.
            </p>
            <div className="flex flex-col sm:flex-row gap-4 justify-center">
              <Button size="lg" variant="secondary" asChild className="font-semibold">
                <Link href="/properties">
                  Explorar Propiedades
                  <ArrowRight className="w-4 h-4 ml-2" />
                </Link>
              </Button>
              <Button size="lg" variant="outline" asChild className="font-semibold bg-white/20 border-white/30 text-foreground hover:bg-white/30">
                <Link href="/dashboard/properties">
                  Publicar Propiedad
                </Link>
              </Button>
            </div>
          </div>
        </div>
      </section>
    </main>
  )
}
