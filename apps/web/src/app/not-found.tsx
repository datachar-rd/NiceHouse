"use client"

import Link from 'next/link'
import Image from 'next/image'
import { Home, Search, ArrowLeft } from 'lucide-react'
import { Button } from '@/components/ui/button'
import drsearch from '../../assets/drsearch.png'

export default function NotFound() {
  return (
    <div className="min-h-screen flex items-center justify-center bg-background px-4">
      <div className="max-w-md mx-auto text-center">
        <div className="mb-8 flex flex-col items-center">
          <div className="relative w-40 h-40">
            <Image src={drsearch} alt="No encontrado" fill className="object-contain" />
          </div>
        </div>

        <h1 className="text-2xl font-bold text-foreground mb-4">Página no encontrada</h1>
        <p className="text-muted-foreground mb-8">
          Lo sentimos, no pudimos encontrar la página que estás buscando. Es posible que haya sido movida o no exista.
        </p>

        <div className="space-y-4">
          <Button asChild className="w-full">
            <Link href="/">
              <Home className="w-4 h-4 mr-2" />
              Ir al Inicio
            </Link>
          </Button>

          <Button variant="outline" asChild className="w-full">
            <Link href="/properties">
              <Search className="w-4 h-4 mr-2" />
              Ver Propiedades
            </Link>
          </Button>

          <Button variant="ghost" onClick={() => window.history.back()} className="w-full">
            <ArrowLeft className="w-4 h-4 mr-2" />
            Volver Atrás
          </Button>
        </div>

        <div className="mt-8 text-sm text-muted-foreground">
          <p>¿Necesitas ayuda? Contáctanos:</p>
          <div className="mt-2 space-y-1">
            <p>📞 (809) 123-4567</p>
            <p>📧 soporte@nicehouse.do</p>
          </div>
        </div>
      </div>
    </div>
  )
}
