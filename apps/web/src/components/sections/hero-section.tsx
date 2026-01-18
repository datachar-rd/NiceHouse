'use client'

import Link from 'next/link'
import Image from 'next/image'
import { motion, useScroll, useTransform, type Variants } from 'framer-motion'
import { Sparkles, TrendingUp, Building2, Users, MapPin } from 'lucide-react'

import { Button } from '@/components/ui/button'
import { SearchBar } from '@/components/search/search-bar'
import heroIllustration from '../../../assets/Hero.png'

export function HeroSection() {
  // Parallax setup
  const { scrollY } = useScroll()
  const y1 = useTransform(scrollY, [0, 500], [0, 150])
  const y2 = useTransform(scrollY, [0, 500], [0, -100])
  const opacity = useTransform(scrollY, [0, 300], [1, 0])

  const stats = [
    { icon: Building2, value: '2,500+', label: 'Propiedades' },
    { icon: Users, value: '150+', label: 'Agentes' },
    { icon: MapPin, value: '32', label: 'Provincias' },
  ]

  const containerVariants: Variants = {
    hidden: { opacity: 0 },
    visible: {
      opacity: 1,
      transition: {
        staggerChildren: 0.12,
        delayChildren: 0.2,
      },
    },
  }

  const itemVariants: Variants = {
    hidden: { opacity: 0, y: 30 },
    visible: {
      opacity: 1,
      y: 0,
      transition: { duration: 0.6, ease: [0.21, 0.47, 0.32, 0.98] },
    },
  }

  const imageVariants: Variants = {
    hidden: { opacity: 0, scale: 0.92, x: 40 },
    visible: {
      opacity: 1,
      scale: 1,
      x: 0,
      transition: { duration: 0.8, ease: [0.21, 0.47, 0.32, 0.98], delay: 0.3 },
    },
  }

  return (
    <section className="relative min-h-screen overflow-hidden bg-background">
      {/* Grain texture overlay */}
      <div
        className="absolute inset-0 opacity-[0.015] dark:opacity-[0.03] pointer-events-none z-10"
        style={{
          backgroundImage: `url("data:image/svg+xml,%3Csvg viewBox='0 0 256 256' xmlns='http://www.w3.org/2000/svg'%3E%3Cfilter id='noise'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.9' numOctaves='4' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23noise)'/%3E%3C/svg%3E")`,
        }}
      />

      {/* Parallax background blobs */}
      <motion.div
        style={{ y: y1 }}
        className="absolute top-0 right-0 w-[800px] h-[800px] bg-primary/8 rounded-full blur-[150px] -translate-y-1/3 translate-x-1/3"
      />
      <motion.div
        style={{ y: y2 }}
        className="absolute bottom-0 left-0 w-[600px] h-[600px] bg-ocean/10 rounded-full blur-[120px] translate-y-1/3 -translate-x-1/3"
      />
      <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[1000px] h-[1000px] bg-gradient-radial from-primary/5 to-transparent rounded-full" />

      <div className="container mx-auto px-4 relative z-20">
        <div className="grid lg:grid-cols-12 gap-8 lg:gap-12 items-center min-h-[calc(100vh-6rem)] py-16 lg:py-0">
          {/* Text content - 7 columns */}
          <motion.div
            initial="hidden"
            animate="visible"
            variants={containerVariants}
            className="lg:col-span-7 space-y-8"
          >
            {/* Eyebrow badge with pulsing indicator */}
            <motion.div variants={itemVariants}>
              <div className="inline-flex items-center gap-3 px-4 py-2 rounded-full border border-primary/20 bg-primary/5 backdrop-blur-md shadow-sm">
                <span className="relative flex h-2 w-2">
                  <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-primary opacity-75" />
                  <span className="relative inline-flex rounded-full h-2 w-2 bg-primary" />
                </span>
                <span className="text-sm font-medium text-primary">
                  La plataforma #1 en República Dominicana
                </span>
              </div>
            </motion.div>

            {/* Main headline with font-display and decorative underline */}
            <motion.div variants={itemVariants} className="space-y-4">
              <h1 className="font-display text-5xl md:text-6xl lg:text-7xl font-medium text-foreground leading-[1.05] tracking-tight">
                Encuentra tu{' '}
                <span className="relative inline-block">
                  <span className="text-transparent bg-clip-text bg-gradient-brand">
                    Lugar Ideal
                  </span>
                  <svg
                    className="absolute -bottom-2 left-0 w-full h-4 text-primary/30"
                    viewBox="0 0 200 12"
                    preserveAspectRatio="none"
                  >
                    <path
                      d="M0,8 Q50,0 100,8 T200,8"
                      fill="none"
                      stroke="currentColor"
                      strokeWidth="3"
                      strokeLinecap="round"
                    />
                  </svg>
                </span>
              </h1>

              <p className="text-lg md:text-xl text-muted-foreground max-w-xl leading-relaxed">
                Descubre propiedades exclusivas en el paraíso caribeño. Desde
                lujosas villas frente al mar hasta apartamentos modernos en el
                corazón de la ciudad.
              </p>
            </motion.div>

            {/* Search Bar */}
            <motion.div variants={itemVariants} className="relative z-20 max-w-2xl">
              <div className="p-2 glass rounded-[2rem] shadow-warm-lg border border-white/40 dark:border-white/10">
                <SearchBar variant="hero" />
              </div>
            </motion.div>

            {/* Quick stats row */}
            <motion.div variants={itemVariants}>
              <div className="flex flex-wrap gap-6 md:gap-10">
                {stats.map((stat) => (
                  <div key={stat.label} className="flex items-center gap-3">
                    <div className="w-10 h-10 rounded-xl bg-primary/10 flex items-center justify-center">
                      <stat.icon className="w-5 h-5 text-primary" />
                    </div>
                    <div>
                      <p className="text-2xl font-display font-semibold text-foreground tracking-tight">
                        {stat.value}
                      </p>
                      <p className="text-sm text-muted-foreground">{stat.label}</p>
                    </div>
                  </div>
                ))}
              </div>
            </motion.div>

            {/* Popular searches */}
            <motion.div variants={itemVariants} className="space-y-3 pt-2">
              <p className="text-xs font-medium text-muted-foreground uppercase tracking-widest">
                Búsquedas Populares
              </p>
              <div className="flex flex-wrap gap-2">
                {['Santo Domingo', 'Punta Cana', 'Las Terrenas', 'Santiago'].map(
                  (loc) => (
                    <Link
                      key={loc}
                      href={{
                        pathname: '/properties',
                        query: { location: loc.toLowerCase().replace(' ', '-') },
                      }}
                    >
                      <Button
                        variant="outline"
                        size="sm"
                        className="rounded-full hover:bg-primary hover:text-primary-foreground hover:border-primary transition-all duration-300 font-medium px-4 hover:shadow-glow"
                      >
                        {loc}
                      </Button>
                    </Link>
                  )
                )}
              </div>
            </motion.div>
          </motion.div>

          {/* Visual - 5 columns */}
          <motion.div
            initial="hidden"
            animate="visible"
            variants={imageVariants}
            className="lg:col-span-5 relative hidden lg:block"
          >
            <div className="relative aspect-[4/5] rounded-3xl overflow-hidden shadow-warm-xl border border-border/30">
              <Image
                src={heroIllustration}
                alt="Propiedades exclusivas en República Dominicana"
                fill
                className="object-cover"
                priority
              />
              <div className="absolute inset-0 bg-gradient-to-t from-background/60 via-transparent to-transparent" />

              {/* Floating "Verificadas" badge - top right */}
              <motion.div
                initial={{ opacity: 0, y: -20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.5, delay: 0.8 }}
                className="absolute top-6 right-6"
              >
                <div className="flex items-center gap-2 px-4 py-2 glass rounded-full shadow-warm-md">
                  <Sparkles className="w-4 h-4 text-primary" />
                  <span className="text-sm font-medium text-foreground">
                    Verificadas
                  </span>
                </div>
              </motion.div>

              {/* Floating price card - bottom */}
              <motion.div
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.5, delay: 1 }}
                className="absolute bottom-6 left-6 right-6"
              >
                <div className="p-5 glass rounded-2xl shadow-warm-lg">
                  <div className="flex justify-between items-center">
                    <div>
                      <p className="text-sm font-medium text-muted-foreground">
                        Precio Promedio
                      </p>
                      <p className="text-2xl font-display font-semibold text-foreground tracking-tight">
                        RD$4.5M
                      </p>
                    </div>
                    <div className="w-12 h-12 bg-gradient-brand rounded-xl flex items-center justify-center shadow-glow">
                      <TrendingUp className="w-6 h-6 text-primary-foreground" />
                    </div>
                  </div>
                </div>
              </motion.div>
            </div>

            {/* Decorative glow effects */}
            <div className="absolute -top-10 -right-10 w-40 h-40 bg-gradient-brand opacity-20 rounded-full blur-3xl animate-float" />
            <div className="absolute -bottom-10 -left-10 w-40 h-40 bg-primary/20 rounded-full blur-3xl" />
          </motion.div>
        </div>
      </div>

      {/* Scroll indicator */}
      <motion.div
        style={{ opacity }}
        className="absolute bottom-8 left-1/2 -translate-x-1/2 flex flex-col items-center gap-2 z-20"
        aria-hidden="true"
      >
        <span className="text-xs text-muted-foreground uppercase tracking-widest">
          Scroll
        </span>
        <motion.div
          animate={{ y: [0, 8, 0] }}
          transition={{ duration: 1.5, repeat: Infinity, ease: 'easeInOut' }}
          className="w-6 h-10 rounded-full border-2 border-muted-foreground/30 flex items-start justify-center p-2"
        >
          <div className="w-1.5 h-1.5 rounded-full bg-primary" />
        </motion.div>
      </motion.div>
    </section>
  )
}
