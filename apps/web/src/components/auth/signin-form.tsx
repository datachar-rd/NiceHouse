'use client'

import * as React from 'react'
import { signIn } from 'next-auth/react'
import { Chrome, Loader2 } from 'lucide-react'

import { Button } from '@/components/ui/button'
import { LoadingSpinner } from '@/components/ui/loading-spinner'
import { useToast } from '@/components/ui/use-toast'

export function SignInForm() {
  const { toast } = useToast()
  const [isGoogleLoading, setIsGoogleLoading] = React.useState(false)
  
  const handleGoogleSignIn = async () => {
    setIsGoogleLoading(true)
    
    try {
      await signIn('google', { callbackUrl: '/dashboard' })
    } catch (error) {
      console.error('Google sign in error:', error)
      toast({
        title: 'Error',
        description: 'No se pudo iniciar sesion con Google. Intenta de nuevo.',
        variant: 'destructive'
      })
      setIsGoogleLoading(false)
    }
  }

  return (
    <div className="space-y-6">
      {/* Google Sign In */}
      <Button
        type="button"
        variant="outline"
        className="w-full"
        onClick={handleGoogleSignIn}
        disabled={isGoogleLoading}
      >
        {isGoogleLoading ? (
          <LoadingSpinner size="small" className="mr-2" />
        ) : (
          <Chrome className="w-4 h-4 mr-2" />
        )}
        Continuar con Google
      </Button>

      <p className="text-center text-sm text-muted-foreground">
        Al continuar, aceptas nuestros terminos de servicio y politica de privacidad.
      </p>
    </div>
  )
}
