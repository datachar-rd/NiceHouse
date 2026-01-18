'use client'

import Link from 'next/link'
import { Home, Mail, Phone, MapPin, Facebook, Instagram, Twitter } from 'lucide-react'
import { Button } from '@/components/ui/button'

export function Footer() {
  const currentYear = new Date().getFullYear()

  return (
    <footer className="bg-gradient-to-b from-muted/50 to-background border-t">
      <div className="container mx-auto px-4 py-12">
        {/* Newsletter Section */}
        <div className="relative overflow-hidden rounded-2xl bg-gradient-brand p-8 lg:p-12 mb-16">
          {/* Decorative pattern */}
          <div className="absolute inset-0 opacity-10" aria-hidden="true">
            <svg className="w-full h-full" xmlns="http://www.w3.org/2000/svg">
              <pattern id="footer-pattern" width="40" height="40" patternUnits="userSpaceOnUse">
                <circle cx="20" cy="20" r="1.5" fill="currentColor"/>
              </pattern>
              <rect width="100%" height="100%" fill="url(#footer-pattern)"/>
            </svg>
          </div>

          <div className="relative flex flex-col lg:flex-row items-center justify-between gap-6">
            <div className="text-center lg:text-left">
              <h3 className="text-2xl lg:text-3xl font-display font-semibold text-white mb-2">
                Recibe las mejores propiedades
              </h3>
              <p className="text-white/80">
                Suscríbete para ofertas exclusivas cada semana
              </p>
            </div>

            <form className="flex w-full max-w-md gap-2" onSubmit={(e) => e.preventDefault()}>
              <input
                type="email"
                placeholder="tu@email.com"
                className="flex-1 px-4 py-3 rounded-xl bg-white/10 border border-white/20 text-white placeholder:text-white/50 focus:bg-white/20 focus:outline-none transition-colors"
                aria-label="Correo electrónico"
                name="email"
              />
              <Button type="submit" className="bg-white text-primary hover:bg-white/90 px-6">
                Suscribirse
              </Button>
            </form>
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-8">
          {/* Brand Section */}
          <div className="space-y-4">
            <Link
              href={{ pathname: '/' as const }}
              className="flex items-center space-x-2 font-display font-bold text-xl text-primary"
            >
              <div className="w-8 h-8 bg-gradient-dominican rounded-lg flex items-center justify-center">
                <Home className="w-5 h-5 text-white" />
              </div>
              <span>NiceHouse</span>
              <span className="text-caribbean-coral font-medium">RD</span>
            </Link>
            <p className="text-muted-foreground text-sm max-w-xs">
              El marketplace inmobiliario más completo de República Dominicana.
              Encuentra tu hogar perfecto.
            </p>
            <div className="flex space-x-4">
              <Link
                href="https://facebook.com/nicehouserd"
                className="text-muted-foreground hover:text-primary hover:scale-110 transition-all duration-200"
                target="_blank"
                rel="noopener noreferrer"
              >
                <Facebook className="w-5 h-5" />
                <span className="sr-only">Facebook</span>
              </Link>
              <Link
                href="https://instagram.com/nicehouserd"
                className="text-muted-foreground hover:text-primary hover:scale-110 transition-all duration-200"
                target="_blank"
                rel="noopener noreferrer"
              >
                <Instagram className="w-5 h-5" />
                <span className="sr-only">Instagram</span>
              </Link>
              <Link
                href="https://twitter.com/nicehouserd"
                className="text-muted-foreground hover:text-primary hover:scale-110 transition-all duration-200"
                target="_blank"
                rel="noopener noreferrer"
              >
                <Twitter className="w-5 h-5" />
                <span className="sr-only">Twitter</span>
              </Link>
            </div>
          </div>

          {/* Properties Links */}
          <div className="space-y-4">
            <h3 className="font-display font-semibold text-foreground">Propiedades</h3>
            <ul className="space-y-2">
              <li>
                <Link
                  href={{ pathname: '/properties', query: { type: 'casa' } }}
                  className="text-muted-foreground hover:text-foreground transition-colors text-sm"
                >
                  Casas en Venta
                </Link>
              </li>
              <li>
                <Link
                  href={{ pathname: '/properties', query: { type: 'apartamento' } }}
                  className="text-muted-foreground hover:text-foreground transition-colors text-sm"
                >
                  Apartamentos
                </Link>
              </li>
              <li>
                <Link
                  href={{ pathname: '/properties', query: { type: 'villa' } }}
                  className="text-muted-foreground hover:text-foreground transition-colors text-sm"
                >
                  Villas de Lujo
                </Link>
              </li>
              <li>
                <Link
                  href={{ pathname: '/properties', query: { transaction: 'alquiler' } }}
                  className="text-muted-foreground hover:text-foreground transition-colors text-sm"
                >
                  Propiedades en Alquiler
                </Link>
              </li>
              <li>
                <Link
                  href={{ pathname: '/properties', query: { type: 'terreno' } }}
                  className="text-muted-foreground hover:text-foreground transition-colors text-sm"
                >
                  Terrenos
                </Link>
              </li>
            </ul>
          </div>

          {/* Locations */}
          <div className="space-y-4">
            <h3 className="font-display font-semibold text-foreground">Ubicaciones</h3>
            <ul className="space-y-2">
              <li>
                <Link
                  href={{ pathname: '/properties', query: { location: 'santo-domingo' } }}
                  className="text-muted-foreground hover:text-foreground transition-colors text-sm"
                >
                  Santo Domingo
                </Link>
              </li>
              <li>
                <Link
                  href={{ pathname: '/properties', query: { location: 'santiago' } }}
                  className="text-muted-foreground hover:text-foreground transition-colors text-sm"
                >
                  Santiago
                </Link>
              </li>
              <li>
                <Link
                  href={{ pathname: '/properties', query: { location: 'punta-cana' } }}
                  className="text-muted-foreground hover:text-foreground transition-colors text-sm"
                >
                  Punta Cana
                </Link>
              </li>
              <li>
                <Link
                  href={{ pathname: '/properties', query: { location: 'puerto-plata' } }}
                  className="text-muted-foreground hover:text-foreground transition-colors text-sm"
                >
                  Puerto Plata
                </Link>
              </li>
              <li>
                <Link
                  href={{ pathname: '/properties', query: { location: 'la-romana' } }}
                  className="text-muted-foreground hover:text-foreground transition-colors text-sm"
                >
                  La Romana
                </Link>
              </li>
            </ul>
          </div>

          {/* Company Info */}
          <div className="space-y-4">
            <h3 className="font-display font-semibold text-foreground">Empresa</h3>
            <ul className="space-y-2">
              <li>
                <Link
                  href={{ pathname: '/about' as const }}
                  className="text-muted-foreground hover:text-foreground transition-colors text-sm"
                >
                  Acerca de Nosotros
                </Link>
              </li>
              <li>
                <Link
                  href={{ pathname: '/contact' as const }}
                  className="text-muted-foreground hover:text-foreground transition-colors text-sm"
                >
                  Contacto
                </Link>
              </li>
              <li>
                <Link
                  href={{ pathname: '/careers' as const }}
                  className="text-muted-foreground hover:text-foreground transition-colors text-sm"
                >
                  Carreras
                </Link>
              </li>
              <li>
                <Link
                  href={{ pathname: '/help' as const }}
                  className="text-muted-foreground hover:text-foreground transition-colors text-sm"
                >
                  Centro de Ayuda
                </Link>
              </li>
              <li>
                <Link
                  href={{ pathname: '/agents' as const }}
                  className="text-muted-foreground hover:text-foreground transition-colors text-sm"
                >
                  Para Agentes
                </Link>
              </li>
            </ul>
          </div>
        </div>

        {/* Contact Info */}
        <div className="mt-8 pt-8 border-t">
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            <div className="flex items-center space-x-3 text-sm text-muted-foreground">
              <Phone className="w-4 h-4 flex-shrink-0" />
              <span>+1 (809) 123-4567</span>
            </div>
            <div className="flex items-center space-x-3 text-sm text-muted-foreground">
              <Mail className="w-4 h-4 flex-shrink-0" />
              <span>info@nicehouse.do</span>
            </div>
            <div className="flex items-center space-x-3 text-sm text-muted-foreground">
              <MapPin className="w-4 h-4 flex-shrink-0" />
              <span>Santo Domingo, República Dominicana</span>
            </div>
          </div>
        </div>

        {/* Bottom Section */}
        <div className="mt-8 pt-8 border-t flex flex-col md:flex-row justify-between items-center">
          <div className="text-sm text-muted-foreground">
            © {currentYear} NiceHouse RD. Todos los derechos reservados.
          </div>
          <div className="flex space-x-6 mt-4 md:mt-0">
            <Link
              href={{ pathname: '/privacy' as const }}
              className="text-sm text-muted-foreground hover:text-foreground transition-colors"
            >
              Privacidad
            </Link>
            <Link
              href={{ pathname: '/terms' as const }}
              className="text-sm text-muted-foreground hover:text-foreground transition-colors"
            >
              Términos
            </Link>
            <Link
              href={{ pathname: '/cookies' as const }}
              className="text-sm text-muted-foreground hover:text-foreground transition-colors"
            >
              Cookies
            </Link>
          </div>
        </div>
      </div>
    </footer>
  )
}
