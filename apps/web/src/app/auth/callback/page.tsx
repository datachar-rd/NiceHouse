"use client"

import { useEffect } from 'react'
import { useRouter } from 'next/navigation'

/**
 * Auth callback page for NextAuth.
 * NextAuth handles the OAuth callback automatically via the [...nextauth] route.
 * This page serves as a fallback/loading state if needed.
 */
export default function AuthCallbackPage() {
  const router = useRouter()

  useEffect(() => {
    // NextAuth handles the callback automatically
    // This redirect is a fallback in case the user lands here directly
    const timer = setTimeout(() => {
      router.replace('/')
    }, 2000)

    return () => clearTimeout(timer)
  }, [router])

  return (
    <div className="min-h-[60vh] flex items-center justify-center">
      <div className="text-center space-y-3">
        <div className="text-2xl font-semibold">Procesando autenticacion...</div>
        <div className="text-muted-foreground">Estamos preparando tu cuenta en NiceHouse RD</div>
      </div>
    </div>
  )
}
