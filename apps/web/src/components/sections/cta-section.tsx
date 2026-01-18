import Link from 'next/link'
import { ArrowRight, Building2, Users, TrendingUp, Shield } from 'lucide-react'

import { Button } from '@/components/ui/button'

export function CTASection() {
  const benefits = [
    {
      icon: Building2,
      title: 'Herramientas Profesionales',
      description: 'Acceso a CRM, analytics y herramientas de marketing',
    },
    {
      icon: Users,
      title: 'Red de Clientes',
      description: 'Conecta con miles de compradores activos',
    },
    {
      icon: TrendingUp,
      title: 'Aumenta tus Ventas',
      description: 'Agentes reportan 40% más ventas en promedio',
    },
    {
      icon: Shield,
      title: 'Soporte Completo',
      description: 'Capacitación y apoyo constante de nuestro equipo',
    },
  ]

  return (
    <section className="py-16 bg-gradient-brand text-primary-foreground relative overflow-hidden">
      {/* Background Pattern */}
      <div className="absolute inset-0 opacity-10">
        <div
          className="absolute inset-0"
          style={{
            backgroundImage:
              `url("data:image/svg+xml,%3Csvg width='40' height='40' viewBox='0 0 40 40' xmlns='http://www.w3.org/2000/svg'%3E%3Cg fill='%23082b27' fill-opacity='0.1'%3E%3Cpath d='M20 20c0 11.046-8.954 20-20 20v-1c10.995 0 20-8.954 20-20s-8.954-20-20-20V0c11.046 0 20 8.954 20 20z'/%3E%3C/g%3E%3C/svg%3E")`,
          }}
        />
      </div>

      <div className="container mx-auto px-4 relative">
        <div className="grid lg:grid-cols-2 gap-12 items-center">
          {/* Content */}
          <div className="space-y-8">
            <div className="space-y-6">
              <div className="inline-flex items-center px-3 py-1 rounded-full bg-primary-foreground/5 border border-primary-foreground/10 text-sm font-medium">
                <TrendingUp className="w-4 h-4 mr-2" />
                <span>¡Únete a los agentes más exitosos!</span>
              </div>

              <h2 className="text-4xl lg:text-5xl font-bold leading-tight">
                ¿Eres Agente
                <span className="block">Inmobiliario?</span>
              </h2>

              <p className="text-xl text-primary-foreground/80 leading-relaxed">
                Únete a la plataforma inmobiliaria #1 de República Dominicana y lleva tu carrera al siguiente nivel.
              </p>
            </div>

            {/* Benefits Grid */}
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              {benefits.map((benefit, index) => {
                const Icon = benefit.icon
                return (
                  <div key={index} className="flex items-start space-x-3">
                    <div className="w-8 h-8 bg-primary-foreground/5 border border-primary-foreground/10 rounded-lg flex items-center justify-center flex-shrink-0 mt-1">
                      <Icon className="w-4 h-4" />
                    </div>
                    <div>
                      <h3 className="font-semibold text-sm mb-1">{benefit.title}</h3>
                      <p className="text-xs text-primary-foreground/70">{benefit.description}</p>
                    </div>
                  </div>
                )
              })}
            </div>

            {/* CTAs */}
            <div className="flex flex-col sm:flex-row gap-4">
              <Button size="lg" variant="default" className="group bg-primary-foreground text-primary hover:bg-primary-foreground/90" asChild>
                <Link href="/agents/signup">
                  Únete Ahora
                  <ArrowRight className="w-4 h-4 ml-2 group-hover:translate-x-1 transition-transform" />
                </Link>
              </Button>

              <Button
                size="lg"
                variant="outline"
                className="bg-transparent border-primary-foreground text-primary-foreground hover:bg-primary-foreground/10"
                asChild
              >
                <Link href="/agents/info">Más Información</Link>
              </Button>
            </div>
          </div>

          {/* Stats/Visual */}
          <div className="relative">
            <div className="bg-white/40 backdrop-blur-md rounded-2xl p-8 border border-white/50 shadow-xl">
              <div className="space-y-6">
                <div className="text-center">
                  <div className="text-4xl font-bold text-primary-foreground mb-2">500+</div>
                  <div className="text-primary-foreground/80">Agentes activos en la plataforma</div>
                </div>

                <div className="grid grid-cols-2 gap-4">
                  <div className="text-center">
                    <div className="text-2xl font-bold text-primary-950 mb-1">40%</div>
                    <div className="text-xs text-primary-foreground/70">Más ventas en promedio</div>
                  </div>
                  <div className="text-center">
                    <div className="text-2xl font-bold text-primary-950 mb-1">RD$8M+</div>
                    <div className="text-xs text-primary-foreground/70">Volumen mensual promedio</div>
                  </div>
                </div>

                <div className="pt-4 border-t border-primary-foreground/10">
                  <div className="flex items-center justify-center space-x-4 text-xs text-primary-foreground/70">
                    <span>✓ Comisiones competitivas</span>
                    <span>✓ Sin costos ocultos</span>
                  </div>
                </div>
              </div>
            </div>

            {/* Decorative elements */}
            <div className="absolute -top-4 -right-4 w-20 h-20 bg-primary-foreground/5 rounded-full blur-2xl" />
            <div className="absolute -bottom-4 -left-4 w-16 h-16 bg-primary-foreground/5 rounded-full blur-2xl" />
          </div>
        </div>

        {/* Bottom CTA */}
        <div className="mt-12 pt-8 border-t border-primary-foreground/20 text-center">
          <p className="text-primary-foreground/80 mb-4">¿Tienes preguntas? Nuestro equipo está aquí para ayudarte</p>
          <div className="flex flex-col sm:flex-row justify-center items-center gap-4 text-sm">
            <div className="flex items-center space-x-2">
              <span>📞</span>
              <span>(809) 123-4567</span>
            </div>
            <div className="flex items-center space-x-2">
              <span>📧</span>
              <span>agentes@nicehouse.do</span>
            </div>
          </div>
        </div>
      </div>
    </section>
  )
}

