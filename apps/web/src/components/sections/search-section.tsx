import { TrendingUp, Users, Award, Shield } from 'lucide-react'

export function SearchSection() {
  const features = [
    {
      icon: TrendingUp,
      title: 'Búsqueda Inteligente',
      description: 'Algoritmos avanzados que entienden lo que realmente buscas en tu hogar ideal.'
    },
    {
      icon: Users,
      title: 'Agentes Expertos',
      description: 'Conecta con agentes locales certificados que conocen cada rincón del mercado dominicano.'
    },
    {
      icon: Award,
      title: 'Propiedades Verificadas',
      description: 'Todas las propiedades pasan por nuestro proceso de verificación y validación legal.'
    },
    {
      icon: Shield,
      title: 'Transacciones Seguras',
      description: 'Protegemos cada paso del proceso con tecnología de seguridad de clase mundial.'
    }
  ]

  return (
    <section className="py-16 bg-background">
      <div className="container mx-auto px-4">
        <div className="text-center mb-12">
          <h2 className="text-3xl font-bold text-foreground mb-4">
            ¿Por qué elegir NiceHouse RD?
          </h2>
          <p className="text-muted-foreground max-w-2xl mx-auto">
            Somos la plataforma inmobiliaria más confiable de República Dominicana, 
            con tecnología de vanguardia y el mejor servicio al cliente.
          </p>
        </div>
        
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-8">
          {features.map((feature, index) => {
            const Icon = feature.icon
            return (
              <div 
                key={index}
                className="text-center p-6 rounded-xl bg-muted/50 hover:bg-muted/70 transition-colors"
              >
                <div className="w-16 h-16 bg-primary/10 rounded-full flex items-center justify-center mx-auto mb-4">
                  <Icon className="w-8 h-8 text-primary" />
                </div>
                <h3 className="text-lg font-semibold text-foreground mb-2">
                  {feature.title}
                </h3>
                <p className="text-sm text-muted-foreground leading-relaxed">
                  {feature.description}
                </p>
              </div>
            )
          })}
        </div>
      </div>
    </section>
  )
}
