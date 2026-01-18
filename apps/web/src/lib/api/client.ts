// Lightweight authenticated fetch helper that adds JWT when available
// Safe on SSR: falls back to no token when window is undefined

import { getSession } from 'next-auth/react'

const DEMO_MODE = process.env.NEXT_PUBLIC_DEMO_MODE === '1'

// Helper to get auth token from NextAuth session
async function getAuthToken(): Promise<string | null> {
  if (typeof window === 'undefined') return null

  try {
    const session = await getSession()
    // TODO(auth-debug): Remove after production diagnosis - expires 2026-01-18
    if (process.env.NODE_ENV !== 'production') {
      console.log('🔍 DEBUG Session:', session)
      console.log('🔍 DEBUG Token:', session?.accessToken)
      console.log('🔍 DEBUG User:', session?.user)
    }
    return session?.accessToken || null
  } catch (err) {
    console.warn('authFetch: Failed to get token:', err instanceof Error ? err.message : 'Unknown error')
    return null
  }
}

export async function authFetch(input: RequestInfo | URL, init: RequestInit = {}) {
  const token = await getAuthToken()

  const headers = new Headers(init.headers || {})
  if (!headers.has('Content-Type')) headers.set('Content-Type', 'application/json')

  // Warn when no token available
  if (!token && typeof window !== 'undefined') {
    console.warn('⚠️ authFetch: No access token available, request may fail')
  }

  // Add Authorization header if token exists
  if (token && !headers.has('Authorization')) {
    headers.set('Authorization', `Bearer ${token}`)
    if (process.env.NODE_ENV !== 'production') {
      console.log('✅ authFetch: Added Authorization header')
    }
  }

  // Log request details
  if (process.env.NODE_ENV !== 'production') {
    console.log('🌐 authFetch:', {
      url: typeof input === 'string' ? input : input.toString(),
      method: init.method || 'GET',
      hasToken: !!token,
    })
  }

  // In demo mode, avoid hitting the network. Return a synthetic response
  // so feature modules can fall back to mocks gracefully.
  if (DEMO_MODE) {
    return new Response(JSON.stringify({ demo: true }), {
      status: 503,
      headers: { 'Content-Type': 'application/json' },
    })
  }

  // Explicitly set CORS mode and credentials
  const fetchOptions: RequestInit = {
    ...init,
    headers,
    mode: 'cors',
    credentials: 'include',
  }

  try {
    const response = await fetch(input, fetchOptions)

    if (process.env.NODE_ENV !== 'production') {
      console.log('📡 authFetch response:', {
        status: response.status,
        ok: response.ok,
      })
    }

    return response
  } catch (error) {
    console.error('❌ authFetch error:', error)
    throw error
  }
}

export function buildQuery(params: Record<string, any>) {
  const sp = new URLSearchParams()
  Object.entries(params).forEach(([k, v]) => {
    if (v === undefined || v === null || v === '') return
    if (Array.isArray(v)) v.forEach((vv) => sp.append(k, String(vv)))
    else sp.append(k, String(v))
  })
  return sp.toString()
}
