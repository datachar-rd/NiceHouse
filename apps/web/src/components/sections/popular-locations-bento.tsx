'use client'

import * as React from 'react'
import Image from 'next/image'
import Link from 'next/link'
import { motion } from 'framer-motion'
import { ArrowUpRight } from 'lucide-react'
import { cn } from '@/lib/utils'

const locations = [
  {
    id: 'punta-cana',
    name: 'Punta Cana',
    properties: '1,200+',
    image: 'https://images.unsplash.com/photo-1507525428034-b723cf961d3e?q=80&w=800&auto=format&fit=crop',
    className: 'md:col-span-2 md:row-span-2',
  },
  {
    id: 'santo-domingo',
    name: 'Santo Domingo',
    properties: '850+',
    image: 'https://images.unsplash.com/photo-1519046904884-53103b34b206?q=80&w=800&auto=format&fit=crop',
    className: 'md:col-span-1 md:row-span-1',
  },
  {
    id: 'las-terrenas',
    name: 'Las Terrenas',
    properties: '430+',
    image: 'https://images.unsplash.com/photo-1476514525535-07fb3b4ae5f1?q=80&w=800&auto=format&fit=crop',
    className: 'md:col-span-1 md:row-span-2',
  },
  {
    id: 'casa-de-campo',
    name: 'La Romana',
    properties: '210+',
    image: 'https://images.unsplash.com/photo-1506905925346-21bda4d32df4?q=80&w=800&auto=format&fit=crop',
    className: 'md:col-span-1 md:row-span-1',
  },
]

export function PopularLocationsBento() {
  return (
    <section className="py-24 bg-background relative overflow-hidden">
      {/* Decorative background similar to Hero */}
      <div className="absolute top-1/2 right-0 w-[500px] h-[500px] bg-primary/5 rounded-full blur-[120px] -translate-y-1/2 translate-x-1/2 pointer-events-none" />

      <div className="container mx-auto px-4 relative z-10">
        <div className="flex flex-col md:flex-row md:items-end justify-between mb-16 gap-8">
          <div className="space-y-4">
            <h2 className="text-4xl md:text-5xl font-black text-foreground tracking-tighter uppercase italic">
              Zonas <span className="text-transparent bg-clip-text bg-gradient-lineage not-italic font-black">Top</span> de RD
            </h2>
            <p className="text-lg text-muted-foreground max-w-xl font-medium leading-relaxed">
              Explora las ubicaciones más codiciadas de la isla. Desde el lujo costero hasta el corazón vibrante de la ciudad.
            </p>
          </div>
          <Link
            href="/properties"
            className="group flex items-center gap-3 font-bold text-foreground hover:text-primary transition-colors bg-card px-6 py-3 rounded-full shadow-sm hover:shadow-emerald border border-border"
          >
            Ver todo el mapa
            <div className="w-8 h-8 rounded-full bg-gradient-lineage flex items-center justify-center text-white shadow-sm group-hover:scale-110 transition-transform">
              <ArrowUpRight className="w-5 h-5" />
            </div>
          </Link>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-4 md:grid-rows-2 gap-6 h-[800px] md:h-[650px]">
          {locations.map((loc, idx) => (
            <motion.div
              key={loc.id}
              initial={{ opacity: 0, scale: 0.95 }}
              whileInView={{ opacity: 1, scale: 1 }}
              transition={{ duration: 0.5, delay: idx * 0.1 }}
              viewport={{ once: true }}
              className={cn(
                "relative rounded-[2rem] overflow-hidden group cursor-pointer border-4 border-card shadow-xl shadow-warm-lg hover:shadow-2xl hover:shadow-emerald/20 transition-all duration-500",
                loc.className
              )}
            >
              <Image
                src={loc.image}
                alt={loc.name}
                fill
                className="object-cover transition-transform duration-700 group-hover:scale-110"
              />
              <div className="absolute inset-0 bg-gradient-to-t from-slate-900/90 via-slate-900/20 to-transparent transition-opacity duration-300 group-hover:opacity-100" />

              {/* Hover Overlay Gradient */}
              <div className="absolute inset-0 bg-primary/20 opacity-0 group-hover:opacity-100 transition-opacity duration-500 mix-blend-overlay" />

              <div className="absolute bottom-0 left-0 p-8 w-full">
                <div className="flex items-end justify-between translate-y-2 group-hover:translate-y-0 transition-transform duration-300">
                  <div>
                    <div className="inline-flex items-center px-3 py-1 rounded-full bg-white/20 backdrop-blur-md text-xs font-bold text-white mb-3 border border-white/20">
                      {loc.properties} propiedades
                    </div>
                    <h3 className="text-3xl font-black text-white tracking-tight">{loc.name}</h3>
                  </div>
                  <div className="w-14 h-14 rounded-[1.2rem] bg-white/10 backdrop-blur-md border border-white/30 flex items-center justify-center text-white opacity-0 group-hover:opacity-100 transition-all duration-300 group-hover:rotate-12 hover:!rotate-0 hover:bg-white hover:text-primary">
                    <ArrowUpRight className="w-7 h-7" />
                  </div>
                </div>
              </div>
            </motion.div>
          ))}
        </div>
      </div>
    </section>
  )
}
