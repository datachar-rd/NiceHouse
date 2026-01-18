import { HeroSection } from '@/components/sections/hero-section'
import { StatsSection } from '@/components/sections/stats-section'
import { FeaturedProperties } from '@/components/sections/featured-properties'
import { SearchSection } from '@/components/sections/search-section'
import { TestimonialsSection } from '@/components/sections/testimonials-section'
import { CTASection } from '@/components/sections/cta-section'
import { PopularLocationsBento } from '@/components/sections/popular-locations-bento'

export default function HomePage() {
  return (
    <div className="min-h-screen">
      <HeroSection />
      <StatsSection />
      <PopularLocationsBento />
      <section className="py-24">
        <div className="container mx-auto px-4">
          <div className="text-center mb-16 space-y-4">
            <h2 className="text-4xl md:text-5xl font-semibold text-foreground tracking-tight">
              Propiedades <span className="text-primary">Destacadas</span>
            </h2>
            <p className="text-lg text-muted-foreground max-w-2xl mx-auto leading-relaxed">
              Selección exclusiva de los mejores hogares disponibles hoy en la isla.
            </p>
          </div>
          <FeaturedProperties />
        </div>
      </section>
      <SearchSection />
      <TestimonialsSection />
      <CTASection />
    </div>
  )
}
