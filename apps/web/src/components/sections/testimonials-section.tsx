import Image from 'next/image'
import { Star } from 'lucide-react'

// Use generated avatar/people asset as placeholder
import person1 from '../../../assets/person1.png'

export function TestimonialsSection() {
  const testimonials = [
    {
      name: 'María González',
      role: 'Compradora de casa',
      location: 'Santo Domingo',
      content:
        'Encontré mi casa perfecta en solo 2 semanas. El proceso fue súper fácil y los agentes muy profesionales. ¡Recomiendo NiceHouse RD al 100%!',
      rating: 5,
      image: person1,
    },
    {
      name: 'Carlos Rodríguez',
      role: 'Inversionista inmobiliario',
      location: 'Santiago',
      content:
        'He comprado 3 propiedades a través de la plataforma. La calidad de las propiedades y la transparencia en los procesos es excepcional.',
      rating: 5,
      image: person1,
    },
    {
      name: 'Ana Martínez',
      role: 'Propietaria',
      location: 'Punta Cana',
      content:
        'Vendí mi villa en tiempo récord. Las herramientas de marketing y la exposición que dan a las propiedades es impresionante.',
      rating: 5,
      image: person1,
    },
    {
      name: 'Roberto Peña',
      role: 'Agente inmobiliario',
      location: 'Puerto Plata',
      content:
        'Como agente, valoro muchísimo las herramientas que me proporciona NiceHouse RD. Mis ventas han aumentado un 40% desde que me uní.',
      rating: 5,
      image: person1,
    },
  ]

  return (
    <section className="py-24 bg-muted">
      <div className="container mx-auto px-4">
        <div className="text-center mb-16 space-y-4">
          <h2 className="text-4xl font-black text-foreground tracking-tighter uppercase italic">
            Lo que dicen <span className="text-transparent bg-clip-text bg-gradient-lineage not-italic font-black">nuestros clientes</span>
          </h2>
          <p className="text-xl text-muted-foreground max-w-2xl mx-auto font-medium text-balance">
            Miles de familias dominicanas ya han encontrado su hogar ideal con nosotros
          </p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
          {testimonials.map((t, i) => (
            <div key={i} className="group bg-card rounded-[2rem] p-8 shadow-sm hover:shadow-emerald border border-border transition-all duration-300 hover:-translate-y-1">
              <div className="flex items-center mb-6">
                <div className="flex bg-yellow-400/10 px-2 py-1 rounded-lg">
                  {Array.from({ length: t.rating }).map((_, j) => (
                    <Star key={j} className="w-3.5 h-3.5 text-yellow-500 fill-current" />
                  ))}
                </div>
              </div>

              <blockquote className="text-base text-muted-foreground mb-8 leading-relaxed font-medium">"{t.content}"</blockquote>

              <div className="flex items-center space-x-4 pt-6 border-t border-border">
                <div className="relative w-12 h-12 rounded-full overflow-hidden ring-2 ring-primary/20 group-hover:ring-primary/50 transition-all">
                  <Image src={t.image} alt={t.name} fill className="object-cover" />
                </div>
                <div className="flex-1 min-w-0">
                  <div className="text-sm font-bold text-foreground truncate group-hover:text-primary transition-colors">{t.name}</div>
                  <div className="text-xs font-semibold text-muted-foreground">{t.role}</div>
                  <div className="text-xs text-primary/80">{t.location}</div>
                </div>
              </div>
            </div>
          ))}
        </div>

        <div className="mt-16 text-center">
          <div className="inline-flex items-center space-x-3 px-8 py-4 bg-card rounded-full shadow-lg shadow-emerald/10 border border-emerald-100 dark:border-emerald-900/50">
            <div className="flex items-center -space-x-1">
              {Array.from({ length: 5 }).map((_, i) => (
                <div key={i} className="bg-yellow-400 p-1 rounded-full border-2 border-card">
                  <Star className="w-3 h-3 text-white fill-current" />
                </div>
              ))}
            </div>
            <span className="text-sm font-bold text-foreground">
              <span className="text-emerald-600 dark:text-emerald-400 text-base mr-1">4.9/5</span>
              basado en 1,247+ reseñas
            </span>
          </div>
        </div>
      </div>
    </section>
  )
}

