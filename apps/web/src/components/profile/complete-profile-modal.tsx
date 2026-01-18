'use client'

import * as React from 'react'
import { useRouter } from 'next/navigation'

import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Checkbox } from '@/components/ui/checkbox'
import { authFetch } from '@/lib/api/client'

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1'

interface CompleteProfileModalProps {
  open: boolean
  missingFields: string[]
  currentUser?: {
    first_name?: string
    last_name?: string
    profile?: {
      phone_primary?: string
      phone_whatsapp?: string
    }
  }
  onComplete: () => void
}

export function CompleteProfileModal({
  open,
  missingFields,
  currentUser,
  onComplete,
}: CompleteProfileModalProps) {
  const router = useRouter()
  const [firstName, setFirstName] = React.useState(currentUser?.first_name || '')
  const [lastName, setLastName] = React.useState(currentUser?.last_name || '')
  const [phone, setPhone] = React.useState(
    currentUser?.profile?.phone_whatsapp || currentUser?.profile?.phone_primary || ''
  )
  const [useForWhatsApp, setUseForWhatsApp] = React.useState(true)
  const [loading, setLoading] = React.useState(false)
  const [error, setError] = React.useState<string | null>(null)

  const needsName = missingFields.includes('first_name') || missingFields.includes('last_name')
  const needsPhone = missingFields.includes('phone')

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError(null)
    setLoading(true)

    try {
      // Update user name if needed
      if (needsName && (firstName || lastName)) {
        const userRes = await authFetch(`${API_BASE_URL}/users/me`, {
          method: 'PUT',
          body: JSON.stringify({
            first_name: firstName,
            last_name: lastName,
          }),
        })
        if (!userRes.ok) {
          throw new Error('Error al actualizar nombre')
        }
      }

      // Update profile phone if needed
      if (needsPhone && phone) {
        const profileRes = await authFetch(`${API_BASE_URL}/users/me/profile`, {
          method: 'POST',
          body: JSON.stringify({
            phone_primary: phone,
            phone_whatsapp: useForWhatsApp ? phone : undefined,
          }),
        })
        if (!profileRes.ok) {
          throw new Error('Error al actualizar telefono')
        }
      }

      onComplete()
    } catch (err: any) {
      setError(err?.message || 'Error al guardar el perfil')
    } finally {
      setLoading(false)
    }
  }

  const handleCancel = () => {
    router.back()
  }

  return (
    <Dialog open={open} onOpenChange={() => {}}>
      <DialogContent className="sm:max-w-md" onPointerDownOutside={(e) => e.preventDefault()}>
        <DialogHeader>
          <DialogTitle>Completa tu Perfil</DialogTitle>
          <DialogDescription>
            Para publicar propiedades necesitamos tu informacion de contacto.
          </DialogDescription>
        </DialogHeader>

        <form onSubmit={handleSubmit} className="space-y-4">
          {needsName && (
            <>
              <div className="space-y-2">
                <Label htmlFor="firstName">Nombre *</Label>
                <Input
                  id="firstName"
                  value={firstName}
                  onChange={(e) => setFirstName(e.target.value)}
                  placeholder="Tu nombre"
                  required
                />
              </div>
              <div className="space-y-2">
                <Label htmlFor="lastName">Apellido *</Label>
                <Input
                  id="lastName"
                  value={lastName}
                  onChange={(e) => setLastName(e.target.value)}
                  placeholder="Tu apellido"
                  required
                />
              </div>
            </>
          )}

          {needsPhone && (
            <>
              <div className="space-y-2">
                <Label htmlFor="phone">Telefono/WhatsApp *</Label>
                <Input
                  id="phone"
                  value={phone}
                  onChange={(e) => setPhone(e.target.value)}
                  placeholder="+1 809 000 0000"
                  required
                />
              </div>
              <div className="flex items-center space-x-2">
                <Checkbox
                  id="useWhatsApp"
                  checked={useForWhatsApp}
                  onCheckedChange={(checked) => setUseForWhatsApp(checked === true)}
                />
                <Label htmlFor="useWhatsApp" className="text-sm font-normal cursor-pointer">
                  Usar este numero para WhatsApp
                </Label>
              </div>
            </>
          )}

          {error && <p className="text-sm text-destructive">{error}</p>}

          <div className="flex justify-end gap-3 pt-2">
            <Button type="button" variant="outline" onClick={handleCancel}>
              Cancelar
            </Button>
            <Button type="submit" disabled={loading}>
              {loading ? 'Guardando...' : 'Guardar y Continuar'}
            </Button>
          </div>
        </form>
      </DialogContent>
    </Dialog>
  )
}
