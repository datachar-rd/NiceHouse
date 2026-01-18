'use client'

import * as React from 'react'
import Link from 'next/link'
import { usePathname } from 'next/navigation'
import { 
  User, 
  Heart, 
  Settings, 
  Plus, 
  LogOut, 
  Home,
  Search,
  Building
} from 'lucide-react'

import { Button } from '@/components/ui/button'
import { cn } from '@/lib/utils'
import { useAuth } from '@/providers/auth-provider'

interface MobileMenuProps {
  isOpen: boolean
  onClose: () => void
  navigation: Array<{ name: string; href: string; icon: any }>
  isAuthenticated: boolean
  user: any
}

export function MobileMenu({ 
  isOpen, 
  onClose, 
  navigation, 
  isAuthenticated, 
  user 
}: MobileMenuProps) {
  const pathname = usePathname()
  const { signOut } = useAuth()

  const handleSignOut = async () => {
    try {
      await signOut()
      onClose()
    } catch (error) {
      console.error('Sign out error:', error)
    }
  }

  if (!isOpen) return null

  return (
    <>
      {/* Backdrop */}
      <div 
        className="fixed inset-0 bg-black/50 z-40 lg:hidden" 
        onClick={onClose}
      />
      
      {/* Menu Panel */}
      <div className="fixed inset-y-0 right-0 z-50 w-full max-w-sm bg-background shadow-xl lg:hidden">
        <div className="flex h-full flex-col">
          {/* Header */}
          <div className="flex items-center justify-between p-4 border-b">
            <h2 className="text-lg font-semibold text-foreground">
              Menú
            </h2>
            <Button variant="ghost" size="icon" onClick={onClose}>
              <span className="sr-only">Cerrar menú</span>
              ×
            </Button>
          </div>

          {/* Content */}
          <div className="flex-1 overflow-y-auto">
            {isAuthenticated && user && (
              <div className="p-4 border-b bg-muted/50">
                <div className="flex items-center space-x-3">
                  <div className="w-10 h-10 bg-primary rounded-full flex items-center justify-center">
                    <User className="w-5 h-5 text-primary-foreground" />
                  </div>
                  <div className="flex-1 min-w-0">
                    <p className="text-sm font-medium text-foreground truncate">
                      {user.name || user.email}
                    </p>
                    <p className="text-xs text-muted-foreground truncate">
                      {user.email}
                    </p>
                  </div>
                </div>
              </div>
            )}

            {/* Navigation */}
            <div className="py-2">
              {navigation.map((item) => {
                const isActive = pathname === item.href
                const Icon = item.icon
                
                return (
                  <Link
                    key={item.href}
                    href={item.href}
                    onClick={onClose}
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

            {isAuthenticated ? (
              <>
                <div className="border-t py-2">
                  <Link
                    href="/properties/new"
                    onClick={onClose}
                    className="flex items-center space-x-3 px-4 py-3 text-sm font-medium text-muted-foreground hover:text-foreground hover:bg-muted/50 transition-colors"
                  >
                    <Plus className="w-5 h-5" />
                    <span>Publicar Propiedad</span>
                  </Link>
                  <Link
                    href="/dashboard/favorites"
                    onClick={onClose}
                    className="flex items-center space-x-3 px-4 py-3 text-sm font-medium text-muted-foreground hover:text-foreground hover:bg-muted/50 transition-colors"
                  >
                    <Heart className="w-5 h-5" />
                    <span>Favoritos</span>
                  </Link>
                  <Link
                    href="/dashboard"
                    onClick={onClose}
                    className="flex items-center space-x-3 px-4 py-3 text-sm font-medium text-muted-foreground hover:text-foreground hover:bg-muted/50 transition-colors"
                  >
                    <Building className="w-5 h-5" />
                    <span>Mis Propiedades</span>
                  </Link>
                  <Link
                    href="/profile"
                    onClick={onClose}
                    className="flex items-center space-x-3 px-4 py-3 text-sm font-medium text-muted-foreground hover:text-foreground hover:bg-muted/50 transition-colors"
                  >
                    <Settings className="w-5 h-5" />
                    <span>Configuración</span>
                  </Link>
                </div>

                <div className="border-t py-2">
                  <button
                    onClick={handleSignOut}
                    className="flex items-center space-x-3 px-4 py-3 text-sm font-medium text-destructive hover:bg-destructive/10 transition-colors w-full text-left"
                  >
                    <LogOut className="w-5 h-5" />
                    <span>Cerrar Sesión</span>
                  </button>
                </div>
              </>
            ) : (
              <div className="border-t py-4 px-4 space-y-3">
                <Button 
                  className="w-full" 
                  asChild
                >
                  <Link href="/auth/signup" onClick={onClose}>
                    Registrarse
                  </Link>
                </Button>
                <Button 
                  variant="outline" 
                  className="w-full" 
                  asChild
                >
                  <Link href="/auth/signin" onClick={onClose}>
                    Iniciar Sesión
                  </Link>
                </Button>
              </div>
            )}
          </div>

          {/* Footer */}
          <div className="border-t p-4">
            <div className="text-center text-xs text-muted-foreground">
              © 2024 NiceHouse RD
            </div>
          </div>
        </div>
      </div>
    </>
  )
}
