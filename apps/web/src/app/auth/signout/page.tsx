"use client"

import { useEffect } from 'react'
import { signOut } from 'next-auth/react'

export default function SignOutPage() {
  useEffect(() => {
    signOut({ callbackUrl: '/' })
  }, [])

  return (
    <div className="min-h-[60vh] flex items-center justify-center">
      <div className="text-center space-y-2">
        <div className="text-2xl font-semibold">Cerrando sesion...</div>
        <div className="text-muted-foreground">Te redirigiremos en un momento</div>
      </div>
    </div>
  )
}
