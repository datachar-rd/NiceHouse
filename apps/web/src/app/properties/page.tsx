import { PropertiesFilters } from '@/components/properties/properties-filters'
import { PropertiesGrid } from '@/components/properties/properties-grid'

type SP = string | string[] | undefined
const pick = (v: SP) => (Array.isArray(v) ? v[0] : v)

export default async function PropertiesPage({
  searchParams,
}: {
  searchParams: Promise<{ [key: string]: string | string[] | undefined }>
}) {
  const spRaw = await searchParams
  // Normalize to what Filters/Grid expect (optional strings)
  const sp = {
    q: pick(spRaw.q),
    location: pick(spRaw.location),
    type: pick(spRaw.type),
    transaction: (pick(spRaw.transaction) as 'venta' | 'alquiler' | undefined) ?? undefined,
    min_price: pick(spRaw.min_price),
    max_price: pick(spRaw.max_price),
    bedrooms: pick(spRaw.bedrooms),
    bathrooms: pick(spRaw.bathrooms),
    min_area: pick(spRaw.min_area),
    max_area: pick(spRaw.max_area),
    page: pick(spRaw.page),
    sort: pick(spRaw.sort),
  }

  return (
    <main className="min-h-screen bg-slate-50 dark:bg-slate-950">
      {/* Sticky Filters Header */}
      <div className="sticky top-0 z-30 bg-white/80 dark:bg-slate-900/80 backdrop-blur-xl border-b border-slate-200 dark:border-slate-800 shadow-sm">
        <div className="container mx-auto px-4 py-4">
          <PropertiesFilters searchParams={sp} />
        </div>
      </div>

      {/* Content */}
      <section className="container mx-auto px-4 py-12">
        <header className="mb-10 text-center md:text-left space-y-4">
          <div className="inline-flex items-center px-3 py-1 rounded-full bg-primary/10 text-primary text-sm font-medium mb-2">
            Explora el mercado
          </div>
          <h1 className="text-4xl md:text-5xl font-black text-slate-900 dark:text-white tracking-tighter uppercase italic">
            Propiedades <span className="text-primary not-italic font-black">Disponibles</span>
          </h1>
          <p className="text-lg text-slate-500 dark:text-slate-400 max-w-2xl">
            Encuentra tu próximo hogar entre nuestra selección exclusiva de propiedades en venta y alquiler en toda la República Dominicana.
          </p>
        </header>

        {/* Grid without rigid container */}
        <div className="animate-fade-in-up">
          <PropertiesGrid searchParams={sp} />
        </div>
      </section>
    </main>
  )
}
