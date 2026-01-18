'use client'

import * as React from 'react'
import Link from 'next/link'
import { usePathname } from 'next/navigation'
import { Menu, X, Search, Home, HelpCircle, TrendingUp } from 'lucide-react'
import type { LucideIcon } from 'lucide-react'

import { Button } from '@/components/ui/button'
import { UserMenu } from '@/components/layout/user-menu'
import { ThemeToggle } from '@/components/theme-toggle'
import { useAuth } from '@/providers/auth-provider'

function cn(...classes: Array<string | false | null | undefined>) {
  return classes.filter(Boolean).join(' ')
}

const navigation: ReadonlyArray<{ name: string; href: string; icon: LucideIcon }> = [
  { name: 'Inicio', href: '/', icon: Home },
  { name: 'Propiedades', href: '/properties', icon: Search },
  { name: 'Nosotros', href: '/about', icon: Home },
  { name: 'Contacto', href: '/contact', icon: HelpCircle },
]

function LogoMark({ className }: { className?: string }) {
  return (
    <svg
      viewBox="0 0 32 32"
      className={className}
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      aria-hidden="true"
    >
      <rect width="32" height="32" rx="8" className="fill-primary"/>
      <path
        d="M16 6L26 14V26H20V18H12V26H6V14L16 6Z"
        className="fill-white"
      />
      <circle cx="16" cy="14" r="2" className="fill-primary"/>
    </svg>
  )
}

export function Header() {
  const pathname = usePathname()
  const [isMobileMenuOpen, setIsMobileMenuOpen] = React.useState(false)
  const [isSearchOpen, setIsSearchOpen] = React.useState(false)
  const { user, isAuthenticated, isLoading } = useAuth()
  const isHome = pathname === '/'
  const [scrolled, setScrolled] = React.useState(false)

  React.useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 12)
    onScroll()
    window.addEventListener('scroll', onScroll, { passive: true })
    return () => window.removeEventListener('scroll', onScroll)
  }, [])

  const useGlass = !isHome || scrolled
  const headerClass = useGlass ? 'sticky top-0' : 'fixed top-0'
  const wrapClass = useGlass ? 'floating-nav mt-3 mb-3 h-14 px-4' : 'h-16'
  const linkBase = useGlass ? 'text-muted-foreground hover:text-primary transition-colors duration-300' : 'text-white/90 hover:text-white transition-colors duration-300'

  return (
    <header className={`${headerClass} z-50 w-full bg-transparent`}>
      <div className="container mx-auto px-4">
        <div className={`${wrapClass} flex items-center justify-between`}>
          {/* Logo */}
          <div className="flex items-center space-x-4">
            <Link href="/" className="flex items-center gap-2.5 group">
              <LogoMark className="w-9 h-9 transition-transform duration-300 group-hover:scale-105" />
              <div className="hidden sm:flex items-baseline gap-1">
                <span className={cn(
                  'font-display text-xl font-semibold tracking-tight transition-colors',
                  useGlass ? 'text-foreground' : 'text-white'
                )}>
                  NiceHouse
                </span>
                <span className={cn(
                  'text-sm font-medium transition-colors',
                  useGlass ? 'text-primary' : 'text-white/80'
                )}>
                  RD
                </span>
              </div>
            </Link>
          </div>

          {/* Desktop Navigation */}
          <nav className="hidden lg:flex items-center space-x-6">
            {navigation.map((item) => {
              const isActive = pathname === item.href
              return (
                <Link
                  key={item.href}
                  href={{ pathname: item.href }}
                  className={cn(
                    'text-sm font-medium transition-colors relative py-2',
                    isActive ? (useGlass ? 'text-primary' : 'text-white') : linkBase
                  )}
                >
                  {item.name}
                  {isActive && (
                    <span className={cn('absolute bottom-0 left-0 w-full h-0.5 rounded-full', useGlass ? 'bg-primary' : 'bg-white/80')} />
                  )}
                </Link>
              )
            })}
          </nav>

          {/* Desktop Actions */}
          <div className="flex items-center space-x-2">
            {/* Mobile Search Toggle */}
            <Button
              variant="ghost"
              size="icon"
              className="lg:hidden"
              onClick={() => setIsSearchOpen(!isSearchOpen)}
            >
              <Search className={cn('w-5 h-5', useGlass ? '' : 'text-white')} />
              <span className="sr-only">Buscar</span>
            </Button>

            {/* Theme Toggle */}
            <ThemeToggle iconClassName={cn('w-5 h-5', useGlass ? '' : 'text-white')} />

            {/* CTA + Auth Actions */}
            {!isLoading && (
              <>
                {isAuthenticated ? (
                  <>
                    <Button size="sm" variant="brand" asChild className="hidden md:inline-flex">
                      <Link href={{ pathname: '/properties/new' }}>Publicar Propiedad</Link>
                    </Button>
                    <UserMenu user={user} />
                  </>
                ) : (
                  <>
                    <Button size="sm" variant="brand" asChild className="hidden md:inline-flex">
                      <Link href={{ pathname: '/auth/signup', query: { redirect: '/properties/new' } }}>Publicar Propiedad</Link>
                    </Button>
                    <Button variant="ghost" size="sm" asChild>
                      <Link href={{ pathname: '/auth/signin' }}>Iniciar Sesion</Link>
                    </Button>
                    <Button size="sm" variant="brand" asChild>
                      <Link href={{ pathname: '/auth/signup' }}>Registrarse</Link>
                    </Button>
                  </>
                )}
              </>
            )}

            {/* Mobile Menu Toggle */}
            <Button
              variant="ghost"
              size="icon"
              className="lg:hidden"
              onClick={() => setIsMobileMenuOpen(!isMobileMenuOpen)}
            >
              {isMobileMenuOpen ? (
                <X className="w-5 h-5" />
              ) : (
                <Menu className="w-5 h-5" />
              )}
              <span className="sr-only">Menu</span>
            </Button>
          </div>
        </div>

        {/* Mobile Search Bar */}
        {isSearchOpen && (
          <div className="lg:hidden py-4 border-t">
            <div className="relative">
              <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 text-muted-foreground w-4 h-4" />
              <input
                type="text"
                placeholder="Buscar propiedades..."
                className="w-full pl-10 pr-4 py-2.5 border border-border rounded-[10px] bg-transparent text-foreground placeholder:text-muted-foreground transition-all duration-300 focus:border-primary focus:ring-2 focus:ring-primary/20 focus:outline-none"
              />
            </div>
          </div>
        )}
      </div>

      {/* Mobile Menu */}
      {isMobileMenuOpen && (
        <>
          <div 
            className="fixed inset-0 bg-black/50 z-40 lg:hidden" 
            onClick={() => setIsMobileMenuOpen(false)}
          />
          <div className="fixed inset-y-0 right-0 z-50 w-full max-w-sm bg-card/95 backdrop-blur-xl border-l border-border shadow-2xl lg:hidden">
            <div className="flex h-full flex-col">
              <div className="flex items-center justify-between p-4 border-b">
                <h2 className="text-lg font-semibold text-foreground">Menu</h2>
                <Button variant="ghost" size="icon" onClick={() => setIsMobileMenuOpen(false)}>
                  <X className="w-5 h-5" />
                </Button>
              </div>

              <div className="flex-1 overflow-y-auto py-2">
                {navigation.map((item) => {
                  const isActive = pathname === item.href
                  const Icon = item.icon
                  
                  return (
                    <Link
                      key={item.href}
                      href={{ pathname: item.href }}
                      onClick={() => setIsMobileMenuOpen(false)}
                      className={cn(
                        'flex items-center space-x-3 px-4 py-3 text-sm font-medium transition-colors',
                        isActive
                          ? 'text-primary bg-primary/10 border-r-2 border-primary'
                          : 'text-muted-foreground hover:text-foreground hover:bg-muted/50'
                      )}
                    >
                      <Icon className="w-5 h-5" />
                      <span>{item.name}</span>
                    </Link>
                  )
                })}
              </div>

              <div className="border-t py-4 px-4 space-y-3">
                {!isLoading && (
                  <>
                    {isAuthenticated ? (
                      <>
                        <Button className="w-full" variant="brand" asChild>
                          <Link href={{ pathname: '/properties/new' }} onClick={() => setIsMobileMenuOpen(false)}>
                            Publicar Propiedad
                          </Link>
                        </Button>
                        <Button className="w-full" asChild>
                          <Link href={{ pathname: '/dashboard' }} onClick={() => setIsMobileMenuOpen(false)}>
                            Dashboard
                          </Link>
                        </Button>
                        <Button variant="outline" className="w-full" asChild>
                          <Link href={{ pathname: '/dashboard/portfolio' }} onClick={() => setIsMobileMenuOpen(false)}>
                            <TrendingUp className="mr-2 h-4 w-4" />
                            Mi Portafolio
                          </Link>
                        </Button>
                        <Button variant="outline" className="w-full" asChild>
                          <Link href={{ pathname: '/profile' }} onClick={() => setIsMobileMenuOpen(false)}>
                            Perfil
                          </Link>
                        </Button>
                      </>
                    ) : (
                      <>
                        <Button className="w-full" variant="brand" asChild>
                          <Link href={{ pathname: '/agents/signup' }} onClick={() => setIsMobileMenuOpen(false)}>
                            Publicar Propiedad
                          </Link>
                        </Button>
                        <Button className="w-full" asChild>
                          <Link href={{ pathname: '/auth/signup' }} onClick={() => setIsMobileMenuOpen(false)}>
                            Registrarse
                          </Link>
                        </Button>
                        <Button variant="outline" className="w-full" asChild>
                          <Link href={{ pathname: '/auth/signin' }} onClick={() => setIsMobileMenuOpen(false)}>
                            Iniciar Sesion
                          </Link>
                        </Button>
                      </>
                    )}
                  </>
                )}
              </div>
            </div>
          </div>
        </>
      )}
    </header>
  )
}
