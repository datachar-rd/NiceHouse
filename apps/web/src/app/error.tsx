'use client'

import { useEffect } from 'react'
import { AlertTriangle, RefreshCw, Home } from 'lucide-react'
import { Button } from '@/components/ui/button'
import Link from 'next/link'

interface ErrorProps {
  error: Error & { digest?: string }
  reset: () => void
}

export default function Error({ error, reset }: ErrorProps) {
  useEffect(() => {
    // Log error to monitoring service
    console.error('Application Error:', error)

    // Report to error tracking service if available
    if (typeof window !== 'undefined' && (window as any).gtag) {
      ;(window as any).gtag('event', 'exception', {
        description: error.message,
        fatal: false,
      })
    }
  }, [error])

  return (
    <div className="min-h-screen flex items-center justify-center bg-background px-4">
      <div className="max-w-md mx-auto text-center">
        {/* Error Icon */}
        <div className="mb-8">
          <div className="w-20 h-20 mx-auto mb-6 bg-destructive/10 rounded-full flex items-center justify-center">
            <AlertTriangle className="w-8 h-8 text-destructive" />
          </div>
        </div>

        {/* Content */}
        <h1 className="text-2xl font-bold text-foreground mb-4">¡Oops! Algo salió mal</h1>
        <p className="text-muted-foreground mb-8">
          Ocurrió un error inesperado. Nuestro equipo ha sido notificado y está trabajando para solucionarlo.
        </p>

        {/* Error Details (only in development) */}
        {process.env.NODE_ENV === 'development' && (
          <div className="mb-8 p-4 bg-muted rounded-lg text-left">
            <details>
              <summary className="cursor-pointer text-sm font-medium mb-2">Detalles técnicos</summary>
              <pre className="text-xs text-muted-foreground overflow-auto">
                {error.message}
                {error.digest && `
Digest: ${error.digest}`}
              </pre>
            </details>
          </div>
        )}

        {/* Actions */}
        <div className="space-y-4">
          <Button onClick={reset} className="w-full">
            <RefreshCw className="w-4 h-4 mr-2" />
            Intentar de nuevo
          </Button>

          <Button variant="outline" asChild className="w-full">
            <Link href="/">
              <Home className="w-4 h-4 mr-2" />
              Ir al Inicio
            </Link>
          </Button>
        </div>

        {/* Help Text */}
        <div className="mt-8 text-sm text-muted-foreground">
          <p>Si el problema persiste, contáctanos:</p>
          <div className="mt-2 space-y-1">
            <p>📞 (809) 123-4567</p>
            <p>📧 soporte@nicehouse.do</p>
          </div>
        </div>
      </div>
    </div>
  )
}

