import Link from 'next/link'
import { ShieldCheck, MapPin, Sparkles, Clock } from 'lucide-react'
import { SearchBar } from '@/components/search/search-bar'
import type { ReactNode } from 'react'

export default function SearchPage() {
  return (
    <main className="min-h-screen">
      {/* Hero */}
      <section className="relative overflow-hidden">
        <div className="absolute inset-0 bg-gradient-to-br from-[#1E40AF]/5 via-emerald-100/10 to-white" />
        <div className="container mx-auto px-4 py-16 md:py-24 relative">
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-10 items-center">
            {/* Left: headline + search */}
            <div>
              <span className="inline-flex items-center px-3 py-1 mb-4 rounded-full bg-[#1E40AF]/10 text-[#1E40AF] text-xs font-medium">
                Encuentra tu hogar ideal
              </span>
              <h1 className="text-4xl md:text-5xl font-extrabold tracking-tight text-gray-900 max-w-xl">
                Propiedades modernas en RD
              </h1>
              <p className="mt-4 text-lg text-gray-600 leading-relaxed max-w-xl">
                Compra o alquila con total confianza. Filtros potentes, resultados reales y una experiencia moderna y fluida.
              </p>

              <div className="mt-8">
                <SearchBar variant="hero" />
              </div>

              <div className="mt-6 flex items-center gap-4 text-sm text-gray-600">
                <div className="flex items-center gap-2">
                  <span className="inline-block h-2 w-2 rounded-full bg-[#059669]" />
                  Publicaciones verificadas
                </div>
                <div className="flex items-center gap-2">
                  <span className="inline-block h-2 w-2 rounded-full bg-[#1E40AF]" />
                  Datos actualizados
                </div>
              </div>
            </div>

            {/* Right: vector/isometric illustration (no real photos) */}
            <div className="relative">
              <div className="absolute -top-12 -right-10 h-64 w-64 rounded-full bg-[#1E40AF]/20 blur-3xl" />
              <div className="absolute -bottom-10 -left-10 h-64 w-64 rounded-full bg-[#059669]/20 blur-3xl" />
              <div className="relative rounded-2xl border bg-white shadow-xl p-6">
                {/* Simple inline SVG illustration */}
                <svg
                  viewBox="0 0 400 240"
                  role="img"
                  aria-label="Ilustración de casa moderna"
                  className="w-full h-auto"
                >
                  <defs>
                    <linearGradient id="roof" x1="0" x2="1">
                      <stop offset="0%" stopColor="#1E40AF" />
                      <stop offset="100%" stopColor="#059669" />
                    </linearGradient>
                    <linearGradient id="body" x1="0" x2="1">
                      <stop offset="0%" stopColor="#F8FAFC" />
                      <stop offset="100%" stopColor="#EEF2FF" />
                    </linearGradient>
                    <linearGradient id="door" x1="0" x2="1">
                      <stop offset="0%" stopColor="#CBD5E1" />
                      <stop offset="100%" stopColor="#94A3B8" />
                    </linearGradient>
                  </defs>
                  {/* ground */}
                  <ellipse cx="200" cy="210" rx="150" ry="12" fill="#E2E8F0" />
                  {/* house body */}
                  <rect x="100" y="90" width="200" height="110" rx="10" fill="url(#body)" stroke="#E5E7EB" />
                  {/* roof */}
                  <polygon points="90,100 200,40 310,100" fill="url(#roof)" />
                  {/* door */}
                  <rect x="185" y="140" width="30" height="60" rx="4" fill="url(#door)" />
                  {/* windows */}
                  <rect x="120" y="110" width="40" height="30" rx="3" fill="#FFFFFF" stroke="#E2E8F0" />
                  <rect x="240" y="110" width="40" height="30" rx="3" fill="#FFFFFF" stroke="#E2E8F0" />
                  {/* trees */}
                  <circle cx="80" cy="150" r="16" fill="#059669" opacity={0.85} />
                  <rect x="77" y="150" width="6" height="18" rx="2" fill="#16A34A" />
                  <circle cx="320" cy="160" r="14" fill="#059669" opacity={0.85} />
                  <rect x="317" y="160" width="6" height="18" rx="2" fill="#16A34A" />
                </svg>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Benefits */}
      <section className="container mx-auto px-4 py-14">
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-5">
          <BenefitCard
            icon={<ShieldCheck className="h-5 w-5 text-[#059669]" />}
            title="Verificado y seguro"
            desc="Publicaciones y datos con estándares de calidad."
          />
          <BenefitCard
            icon={<MapPin className="h-5 w-5 text-[#1E40AF]" />}
            title="Búsqueda precisa"
            desc="Filtra por ubicación, precio, tipo y más."
          />
          <BenefitCard
            icon={<Clock className="h-5 w-5 text-gray-700" />}
            title="Actualizado"
            desc="Información en tiempo real para mejores decisiones."
          />
          <BenefitCard
            icon={<Sparkles className="h-5 w-5 text-[#DC2626]" />}
            title="Experiencia moderna"
            desc="Interfaz fluida, microinteracciones y accesible."
          />
        </div>
      </section>

      {/* Final CTA */}
      <section className="container mx-auto px-4 pb-16">
        <div className="relative overflow-hidden rounded-2xl bg-gradient-to-r from-[#1E40AF] to-[#059669] text-white p-8 md:p-10">
          <div className="max-w-2xl">
            <h2 className="text-2xl md:text-3xl font-bold">¿Listo para encontrar tu próximo hogar?</h2>
            <p className="mt-2 text-white/90">
              Explora el catálogo completo y usa filtros avanzados para descubrir la propiedad perfecta.
            </p>
            <div className="mt-6">
              <Link
                href={{ pathname: '/properties' as const }}
                className="inline-flex items-center rounded-full bg-white/95 px-6 py-3 text-sm font-semibold text-[#1E40AF] shadow-md transition-all duration-200 hover:bg-white focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-white/80"
              >
                Ver propiedades
              </Link>
            </div>
          </div>

          {/* decorative */}
          <div className="pointer-events-none absolute -right-10 -bottom-10 h-56 w-56 rounded-full bg-white/15 blur-2xl" />
        </div>
      </section>
    </main>
  )
}

function BenefitCard({
  icon,
  title,
  desc,
}: {
  icon: ReactNode
  title: string
  desc: string
}) {
  return (
    <div className="group rounded-xl bg-white p-5 shadow-sm ring-1 ring-black/5 transition-all duration-200 hover:-translate-y-0.5 hover:shadow-md focus-within:ring-2 focus-within:ring-[#1E40AF]/30">
      <div className="flex items-start gap-3">
        <div className="inline-flex h-9 w-9 items-center justify-center rounded-lg bg-gray-50 ring-1 ring-gray-200">
          {icon}
        </div>
        <div>
          <h3 className="font-semibold text-gray-900">{title}</h3>
          <p className="mt-1 text-sm text-gray-600">{desc}</p>
        </div>
      </div>
    </div>
  )
}
