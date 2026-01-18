'use client'

import * as React from 'react'
import { useRouter } from 'next/navigation'
import { ArrowLeft, User, Phone, Briefcase } from 'lucide-react'

import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Checkbox } from '@/components/ui/checkbox'
import { useToast } from '@/components/ui/use-toast'
import { useAuth } from '@/providers/auth-provider'
import { authFetch } from '@/lib/api/client'

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1'

export default function ProfilePage() {
  const router = useRouter()
  const { toast } = useToast()
  const { user, isAuthenticated, isLoading: authLoading, refreshUser } = useAuth()

  // Form state
  const [firstName, setFirstName] = React.useState('')
  const [lastName, setLastName] = React.useState('')
  const [phone, setPhone] = React.useState('')
  const [phoneWhatsApp, setPhoneWhatsApp] = React.useState('')
  const [sameNumber, setSameNumber] = React.useState(true)
  const [isAgent, setIsAgent] = React.useState(false)
  const [license, setLicense] = React.useState('')
  const [agency, setAgency] = React.useState('')

  const [loading, setLoading] = React.useState(false)
  const [initialLoading, setInitialLoading] = React.useState(true)

  // Load user data
  React.useEffect(() => {
    const loadProfile = async () => {
      if (!isAuthenticated || authLoading) return

      try {
        const res = await authFetch(`${API_BASE_URL}/users/me`)
        if (res.ok) {
          const data = await res.json()
          setFirstName(data.first_name || '')
          setLastName(data.last_name || '')
          setIsAgent(data.role === 'agent')

          if (data.profile) {
            setPhone(data.profile.phone_primary || '')
            setPhoneWhatsApp(data.profile.phone_whatsapp || '')
            setSameNumber(
              data.profile.phone_primary === data.profile.phone_whatsapp ||
              (!data.profile.phone_whatsapp && !!data.profile.phone_primary)
            )
            setAgency(data.profile.company || '')
            setLicense(data.profile.occupation === 'Real Estate Agent' ? 'verified' : '')
          }
        }
      } catch (err) {
        console.error('Error loading profile:', err)
      } finally {
        setInitialLoading(false)
      }
    }

    loadProfile()
  }, [isAuthenticated, authLoading])

  // Redirect if not authenticated
  React.useEffect(() => {
    if (!authLoading && !isAuthenticated) {
      router.push('/auth/signin?redirect=/profile')
    }
  }, [isAuthenticated, authLoading, router])

  // Sync WhatsApp number when checkbox changes
  React.useEffect(() => {
    if (sameNumber) {
      setPhoneWhatsApp(phone)
    }
  }, [sameNumber, phone])

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setLoading(true)

    try {
      // Update user basic info
      const userRes = await authFetch(`${API_BASE_URL}/users/me`, {
        method: 'PUT',
        body: JSON.stringify({
          first_name: firstName,
          last_name: lastName,
        }),
      })

      if (!userRes.ok) {
        throw new Error('Error al actualizar informacion personal')
      }

      // Update profile
      const profileRes = await authFetch(`${API_BASE_URL}/users/me/profile`, {
        method: 'POST',
        body: JSON.stringify({
          phone_primary: phone || undefined,
          phone_whatsapp: sameNumber ? phone : phoneWhatsApp || undefined,
          company: agency || undefined,
          occupation: isAgent ? 'Real Estate Agent' : undefined,
        }),
      })

      if (!profileRes.ok) {
        throw new Error('Error al actualizar perfil de contacto')
      }

      // Refresh user data in context
      if (refreshUser) {
        await refreshUser()
      }

      toast({
        title: 'Perfil actualizado',
        description: 'Tus cambios han sido guardados correctamente.',
      })
    } catch (err: any) {
      toast({
        variant: 'destructive',
        title: 'Error',
        description: err?.message || 'No se pudo actualizar el perfil',
      })
    } finally {
      setLoading(false)
    }
  }

  if (authLoading || initialLoading) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <p className="text-muted-foreground">Cargando...</p>
      </div>
    )
  }

  if (!isAuthenticated) {
    return null
  }

  return (
    <main className="min-h-screen bg-background">
      <div className="container mx-auto px-4 py-8 max-w-2xl">
        {/* Header */}
        <div className="mb-8">
          <Button variant="ghost" onClick={() => router.back()} className="mb-4">
            <ArrowLeft className="w-4 h-4 mr-2" />
            Volver
          </Button>

          <h1 className="text-3xl font-bold mb-2 text-foreground">Mi Perfil</h1>
          <p className="text-muted-foreground">
            Actualiza tu informacion personal y de contacto
          </p>
        </div>

        <form onSubmit={handleSubmit} className="space-y-6">
          {/* Personal Information */}
          <Card>
            <CardHeader>
              <div className="flex items-center gap-3">
                <div className="p-2 rounded-lg bg-primary/10">
                  <User className="w-5 h-5 text-primary" />
                </div>
                <div>
                  <CardTitle>Informacion Personal</CardTitle>
                  <CardDescription>Tu nombre y datos basicos</CardDescription>
                </div>
              </div>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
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
              </div>
              <div className="space-y-2">
                <Label htmlFor="email">Email</Label>
                <Input
                  id="email"
                  value={user?.email || ''}
                  disabled
                  className="bg-muted"
                />
                <p className="text-xs text-muted-foreground">
                  El email no puede ser modificado
                </p>
              </div>
            </CardContent>
          </Card>

          {/* Contact Information */}
          <Card>
            <CardHeader>
              <div className="flex items-center gap-3">
                <div className="p-2 rounded-lg bg-primary/10">
                  <Phone className="w-5 h-5 text-primary" />
                </div>
                <div>
                  <CardTitle>Contacto</CardTitle>
                  <CardDescription>
                    Informacion para que te contacten por tus propiedades
                  </CardDescription>
                </div>
              </div>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="space-y-2">
                <Label htmlFor="phone">Telefono</Label>
                <Input
                  id="phone"
                  value={phone}
                  onChange={(e) => setPhone(e.target.value)}
                  placeholder="+1 809 000 0000"
                />
              </div>

              <div className="flex items-center space-x-2">
                <Checkbox
                  id="sameNumber"
                  checked={sameNumber}
                  onCheckedChange={(checked) => setSameNumber(checked === true)}
                />
                <Label htmlFor="sameNumber" className="text-sm font-normal cursor-pointer">
                  Mismo numero para WhatsApp
                </Label>
              </div>

              {!sameNumber && (
                <div className="space-y-2">
                  <Label htmlFor="phoneWhatsApp">WhatsApp</Label>
                  <Input
                    id="phoneWhatsApp"
                    value={phoneWhatsApp}
                    onChange={(e) => setPhoneWhatsApp(e.target.value)}
                    placeholder="+1 809 000 0000"
                  />
                </div>
              )}
            </CardContent>
          </Card>

          {/* Professional Information */}
          <Card>
            <CardHeader>
              <div className="flex items-center gap-3">
                <div className="p-2 rounded-lg bg-primary/10">
                  <Briefcase className="w-5 h-5 text-primary" />
                </div>
                <div>
                  <CardTitle>Profesional (opcional)</CardTitle>
                  <CardDescription>
                    Indica si eres agente inmobiliario profesional
                  </CardDescription>
                </div>
              </div>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="flex items-center space-x-2">
                <Checkbox
                  id="isAgent"
                  checked={isAgent}
                  onCheckedChange={(checked) => setIsAgent(checked === true)}
                />
                <Label htmlFor="isAgent" className="text-sm font-normal cursor-pointer">
                  Soy agente inmobiliario
                </Label>
              </div>

              {isAgent && (
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4 pt-2">
                  <div className="space-y-2">
                    <Label htmlFor="license">Licencia (opcional)</Label>
                    <Input
                      id="license"
                      value={license}
                      onChange={(e) => setLicense(e.target.value)}
                      placeholder="Numero de licencia"
                    />
                  </div>
                  <div className="space-y-2">
                    <Label htmlFor="agency">Agencia (opcional)</Label>
                    <Input
                      id="agency"
                      value={agency}
                      onChange={(e) => setAgency(e.target.value)}
                      placeholder="Nombre de tu agencia"
                    />
                  </div>
                </div>
              )}
            </CardContent>
          </Card>

          {/* Submit */}
          <div className="flex justify-end">
            <Button type="submit" disabled={loading}>
              {loading ? 'Guardando...' : 'Guardar Cambios'}
            </Button>
          </div>
        </form>
      </div>
    </main>
  )
}
