"use client"

import * as React from 'react'
import { signIn } from 'next-auth/react'
import { Home, Check, Loader2, ArrowRight, Sparkles } from 'lucide-react'
import Link from 'next/link'
import { motion } from 'framer-motion'

import { Button } from '@/components/ui/button'

export default function SignUpPage() {
  const [loading, setLoading] = React.useState(false)
  const [error, setError] = React.useState<string | null>(null)

  const handleGoogleSignIn = async () => {
    setError(null)
    setLoading(true)
    try {
      await signIn('google', { callbackUrl: '/' })
    } catch (e: any) {
      setError(e?.message || 'No se pudo redirigir a Google')
      setLoading(false)
    }
  }

  return (
    <main className="min-h-screen grid lg:grid-cols-2 bg-slate-50 dark:bg-slate-950">
      
      {/* Side panel - Modernized with better gradient and typography */}
      <div className="hidden lg:flex relative items-center justify-center p-12 overflow-hidden bg-slate-900">
        <div className="absolute inset-0 bg-gradient-to-br from-primary/20 via-slate-900 to-slate-950" />
        {/* Animated background element */}
        <div className="absolute top-0 right-0 w-[600px] h-[600px] bg-primary/10 rounded-full blur-[120px] -translate-y-1/2 translate-x-1/2" />
        
        <div className="relative z-10 max-w-md text-white space-y-10">
          <motion.div 
            initial={{ opacity: 0, x: -20 }}
            animate={{ opacity: 1, x: 0 }}
            className="flex items-center space-x-4"
          >
            <div className="w-12 h-12 bg-white/10 backdrop-blur-md rounded-2xl flex items-center justify-center border border-white/20 rotate-3">
              <Home className="w-6 h-6 text-primary" />
            </div>
            <div className="text-2xl font-black tracking-tighter italic uppercase">NiceHouse RD</div>
          </motion.div>

          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.2 }}
            className="space-y-6"
          >
            <h1 className="text-5xl font-black leading-[0.9] tracking-tighter uppercase italic">
              Crea tu cuenta y <span className="text-primary not-italic">Encuentra</span> tu hogar ideal
            </h1>
            <p className="text-xl text-slate-400 font-medium">Unete a la comunidad inmobiliaria mas grande de la Republica Dominicana.</p>
          </motion.div>

          <motion.ul 
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            transition={{ delay: 0.4 }}
            className="space-y-4"
          >
            {[
              "Busqueda avanzada por ubicacion y precio",
              "Favoritos y alertas personalizadas",
              "Solicita tours presenciales o virtuales"
            ].map((text, i) => (
              <li key={i} className="flex items-center text-slate-300 font-medium">
                <div className="w-6 h-6 rounded-full bg-primary/20 flex items-center justify-center mr-3 shrink-0">
                  <Check className="w-4 h-4 text-primary" />
                </div>
                {text}
              </li>
            ))}
          </motion.ul>
        </div>
      </div>

      {/* Form Side - Glassmorphism Feel */}
      <div className="flex items-center justify-center p-6 sm:p-12 relative overflow-hidden">
        {/* Decorative blobs for mobile/small screens background */}
        <div className="lg:hidden absolute top-0 right-0 w-64 h-64 bg-primary/5 rounded-full blur-3xl" />
        
        <motion.div 
          initial={{ opacity: 0, scale: 0.95 }}
          animate={{ opacity: 1, scale: 1 }}
          className="w-full max-w-md space-y-8 relative z-10"
        >
          <div className="space-y-2">
            <div className="inline-flex items-center px-3 py-1 rounded-full bg-primary/10 text-primary text-xs font-bold mb-2">
              <Sparkles className="w-3 h-3 mr-1.5" />
              EMPIEZA HOY
            </div>
            <h2 className="text-4xl font-black text-slate-900 dark:text-white tracking-tighter uppercase italic">Crear cuenta</h2>
            <p className="text-slate-500 dark:text-slate-400 font-medium">Registrate para comenzar tu busqueda</p>
          </div>

          <div className="space-y-3">
            <Button 
              variant="outline" 
              className="w-full h-12 rounded-xl border-slate-200 dark:border-slate-800 hover:bg-slate-50 dark:hover:bg-slate-900 text-slate-700 dark:text-slate-300 font-bold gap-3 transition-all" 
              onClick={handleGoogleSignIn}
              disabled={loading}
            >
              {loading ? (
                <Loader2 className="w-5 h-5 animate-spin" />
              ) : (
                <svg className="w-5 h-5" viewBox="0 0 24 24">
                  <path d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z" fill="#4285F4"/>
                  <path d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z" fill="#34A853"/>
                  <path d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.07H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.93l2.85-2.22.81-.62z" fill="#FBBC05"/>
                  <path d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.07l3.66 2.84c.87-2.6 3.3-4.53 6.16-4.53z" fill="#EA4335"/>
                </svg>
              )}
              Continuar con su cuenta de Gmail
            </Button>
          </div>

          {error && (
            <motion.div initial={{ opacity: 0, y: -10 }} animate={{ opacity: 1, y: 0 }} className="p-3 rounded-lg bg-red-50 dark:bg-red-900/20 text-red-600 dark:text-red-400 text-[11px] font-bold border border-red-100 dark:border-red-900/30">
              {error}
            </motion.div>
          )}

          <div className="text-center space-y-4">
            <p className="text-xs text-slate-500 leading-tight">
              Al continuar, aceptas los <Link className="font-bold text-slate-900 dark:text-slate-200 hover:underline" href="/terms">Terminos</Link> y la <Link className="font-bold text-slate-900 dark:text-slate-200 hover:underline" href="/privacy">Politica de Privacidad</Link>
            </p>
            <p className="text-sm text-slate-500 font-medium">
              Ya tienes cuenta?
              <Link href="/auth/signin" className="text-primary font-black hover:underline ml-1">
                Inicia sesion aqui
              </Link>
            </p>
          </div>
        </motion.div>
      </div>
    </main>
  )
}
