'use client'

import { SessionProvider, useSession, signOut as nextAuthSignOut } from 'next-auth/react'
import { ReactNode } from 'react'

interface AuthProviderProps {
  children: ReactNode
}

export function AuthProvider({ children }: AuthProviderProps) {
  return <SessionProvider>{children}</SessionProvider>
}

/**
 * Hook to access authentication state from NextAuth session.
 * Provides backwards-compatible interface for existing code.
 */
export function useAuth() {
  const { data: session, status } = useSession()

  const isLoading = status === 'loading'
  const isAuthenticated = status === 'authenticated'

  const user = session?.user ? {
    id: session.user.id,
    email: session.user.email || '',
    name: session.user.name || undefined,
    picture: session.user.image || undefined,
    emailVerified: true,
  } : null

  const signOut = async () => {
    await nextAuthSignOut({ callbackUrl: '/' })
  }

  const getValidToken = async (): Promise<string | null> => {
    return session?.accessToken || null
  }

  const refreshUser = async () => {
    // NextAuth handles session refresh automatically
    // This is a no-op for backwards compatibility
  }

  return {
    user,
    isLoading,
    isAuthenticated,
    signOut,
    refreshUser,
    getValidToken,
  }
}

/**
 * Hook to check if user should be redirected to login.
 */
export function useRequireAuth() {
  const { isAuthenticated, isLoading } = useAuth()
  return {
    isAuthenticated,
    isLoading,
    shouldRedirect: !isLoading && !isAuthenticated
  }
}
