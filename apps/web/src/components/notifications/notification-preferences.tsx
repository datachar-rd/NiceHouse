"use client";

import React, { useState, useEffect } from 'react';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Switch } from '@/components/ui/switch';
import { Label } from '@/components/ui/label';
import { Input } from '@/components/ui/input';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { Badge } from '@/components/ui/badge';
import { Alert, AlertDescription } from '@/components/ui/alert';
import { Loader2, Bell, BellOff, Clock, Smartphone, Mail, MessageSquare } from 'lucide-react';
import { toast } from 'sonner';

interface NotificationPreferences {
  push_enabled: boolean;
  email_enabled: boolean;
  sms_enabled: boolean;
  whatsapp_enabled: boolean;
  in_app_enabled: boolean;
  
  property_alerts: boolean;
  tour_reminders: boolean;
  chat_messages: boolean;
  verification_updates: boolean;
  price_changes: boolean;
  system_updates: boolean;
  marketing: boolean;
  
  quiet_hours_start: string | null;
  quiet_hours_end: string | null;
  timezone: string;
  max_daily_notifications: number;
  max_hourly_notifications: number;
}

const defaultPreferences: NotificationPreferences = {
  push_enabled: true,
  email_enabled: true,
  sms_enabled: false,
  whatsapp_enabled: false,
  in_app_enabled: true,
  
  property_alerts: true,
  tour_reminders: true,
  chat_messages: true,
  verification_updates: true,
  price_changes: true,
  system_updates: true,
  marketing: false,
  
  quiet_hours_start: null,
  quiet_hours_end: null,
  timezone: 'America/Santo_Domingo',
  max_daily_notifications: 50,
  max_hourly_notifications: 10,
};

const timezones = [
  { value: 'America/Santo_Domingo', label: 'Santo Domingo (GMT-4)' },
  { value: 'America/New_York', label: 'New York (GMT-5)' },
  { value: 'America/Los_Angeles', label: 'Los Angeles (GMT-8)' },
  { value: 'Europe/Madrid', label: 'Madrid (GMT+1)' },
];

const categoryDescriptions = {
  property_alerts: 'Nuevas propiedades que coinciden con tus búsquedas guardadas',
  tour_reminders: 'Recordatorios de tours programados y confirmaciones',
  chat_messages: 'Mensajes nuevos de propietarios y agentes',
  verification_updates: 'Actualizaciones sobre el estado de tu verificación',
  price_changes: 'Cambios de precio en propiedades favoritas',
  system_updates: 'Actualizaciones importantes del sistema',
  marketing: 'Ofertas especiales y contenido promocional',
};

export function NotificationPreferences() {
  const [preferences, setPreferences] = useState<NotificationPreferences>(defaultPreferences);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [hasChanges, setHasChanges] = useState(false);

  useEffect(() => {
    loadPreferences();
  }, []);

  const loadPreferences = async () => {
    try {
      const response = await fetch('/api/notifications/preferences', {
        headers: {
          'Authorization': `Bearer ${localStorage.getItem('token')}`,
        },
      });

      if (response.ok) {
        const data = await response.json();
        setPreferences(data);
      } else {
        toast.error('Error al cargar preferencias de notificaciones');
      }
    } catch (error) {
      console.error('Error loading notification preferences:', error);
      toast.error('Error al cargar preferencias');
    } finally {
      setLoading(false);
    }
  };

  const savePreferences = async () => {
    setSaving(true);
    try {
      const response = await fetch('/api/notifications/preferences', {
        method: 'PATCH',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${localStorage.getItem('token')}`,
        },
        body: JSON.stringify(preferences),
      });

      if (response.ok) {
        toast.success('Preferencias guardadas correctamente');
        setHasChanges(false);
      } else {
        toast.error('Error al guardar preferencias');
      }
    } catch (error) {
      console.error('Error saving notification preferences:', error);
      toast.error('Error al guardar preferencias');
    } finally {
      setSaving(false);
    }
  };

  const updatePreference = (key: keyof NotificationPreferences, value: any) => {
    setPreferences(prev => ({ ...prev, [key]: value }));
    setHasChanges(true);
  };

  const generateTimeOptions = () => {
    const options = [];
    for (let hour = 0; hour < 24; hour++) {
      for (let minute = 0; minute < 60; minute += 30) {
        const timeString = `${hour.toString().padStart(2, '0')}:${minute.toString().padStart(2, '0')}`;
        const displayTime = new Date(`2000-01-01T${timeString}`).toLocaleTimeString('es-DO', {
          hour: 'numeric',
          minute: '2-digit',
          hour12: true,
        });
        options.push({ value: timeString, label: displayTime });
      }
    }
    return options;
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center p-8">
        <Loader2 className="h-8 w-8 animate-spin" />
        <span className="ml-2">Cargando preferencias...</span>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold">Preferencias de Notificaciones</h2>
          <p className="text-muted-foreground">
            Configura cómo y cuándo quieres recibir notificaciones
          </p>
        </div>
        {hasChanges && (
          <Button onClick={savePreferences} disabled={saving}>
            {saving ? (
              <>
                <Loader2 className="h-4 w-4 animate-spin mr-2" />
                Guardando...
              </>
            ) : (
              'Guardar Cambios'
            )}
          </Button>
        )}
      </div>

      {/* Notification Channels */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Bell className="h-5 w-5" />
            Canales de Notificación
          </CardTitle>
          <CardDescription>
            Elige cómo quieres recibir las notificaciones
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <Smartphone className="h-4 w-4" />
                <Label htmlFor="push-notifications">Notificaciones Push</Label>
              </div>
              <Switch
                id="push-notifications"
                checked={preferences.push_enabled}
                onCheckedChange={(checked) => updatePreference('push_enabled', checked)}
              />
            </div>

            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <Mail className="h-4 w-4" />
                <Label htmlFor="email-notifications">Email</Label>
              </div>
              <Switch
                id="email-notifications"
                checked={preferences.email_enabled}
                onCheckedChange={(checked) => updatePreference('email_enabled', checked)}
              />
            </div>

            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <MessageSquare className="h-4 w-4" />
                <Label htmlFor="whatsapp-notifications">WhatsApp</Label>
              </div>
              <Switch
                id="whatsapp-notifications"
                checked={preferences.whatsapp_enabled}
                onCheckedChange={(checked) => updatePreference('whatsapp_enabled', checked)}
              />
            </div>

            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <Bell className="h-4 w-4" />
                <Label htmlFor="in-app-notifications">En la App</Label>
              </div>
              <Switch
                id="in-app-notifications"
                checked={preferences.in_app_enabled}
                onCheckedChange={(checked) => updatePreference('in_app_enabled', checked)}
              />
            </div>
          </div>

          {preferences.whatsapp_enabled && (
            <Alert>
              <AlertDescription>
                Para recibir notificaciones por WhatsApp, asegúrate de tener tu número configurado en tu perfil.
              </AlertDescription>
            </Alert>
          )}
        </CardContent>
      </Card>

      {/* Notification Categories */}
      <Card>
        <CardHeader>
          <CardTitle>Tipos de Notificaciones</CardTitle>
          <CardDescription>
            Controla qué tipos de notificaciones quieres recibir
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          {Object.entries(categoryDescriptions).map(([key, description]) => (
            <div key={key} className="flex items-start justify-between">
              <div className="flex-1">
                <div className="flex items-center gap-2">
                  <Label htmlFor={key} className="font-medium">
                    {key === 'property_alerts' && 'Alertas de Propiedades'}
                    {key === 'tour_reminders' && 'Recordatorios de Tours'}
                    {key === 'chat_messages' && 'Mensajes de Chat'}
                    {key === 'verification_updates' && 'Actualizaciones de Verificación'}
                    {key === 'price_changes' && 'Cambios de Precio'}
                    {key === 'system_updates' && 'Actualizaciones del Sistema'}
                    {key === 'marketing' && 'Marketing'}
                  </Label>
                  {key === 'marketing' && (
                    <Badge variant="secondary" className="text-xs">
                      Opcional
                    </Badge>
                  )}
                </div>
                <p className="text-sm text-muted-foreground mt-1">
                  {description}
                </p>
              </div>
              <Switch
                id={key}
                checked={preferences[key as keyof NotificationPreferences] as boolean}
                onCheckedChange={(checked) => updatePreference(key as keyof NotificationPreferences, checked)}
              />
            </div>
          ))}
        </CardContent>
      </Card>

      {/* Quiet Hours */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Clock className="h-5 w-5" />
            Horario de Silencio
          </CardTitle>
          <CardDescription>
            Define un horario en el que no quieres recibir notificaciones (excepto urgentes)
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div>
              <Label htmlFor="quiet-start">Hora de Inicio</Label>
              <Select
                value={preferences.quiet_hours_start || undefined}
                onValueChange={(value) => updatePreference('quiet_hours_start', value === 'any' ? null : value)}
              >
                <SelectTrigger>
                  <SelectValue placeholder="Seleccionar hora" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="any">Sin horario de silencio</SelectItem>
                  {generateTimeOptions().map((option) => (
                    <SelectItem key={option.value} value={option.value}>
                      {option.label}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>

            <div>
              <Label htmlFor="quiet-end">Hora de Fin</Label>
              <Select
                value={preferences.quiet_hours_end || undefined}
                onValueChange={(value) => updatePreference('quiet_hours_end', value === 'any' ? null : value)}
                disabled={!preferences.quiet_hours_start}
              >
                <SelectTrigger>
                  <SelectValue placeholder="Seleccionar hora" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="any">Sin horario de silencio</SelectItem>
                  {generateTimeOptions().map((option) => (
                    <SelectItem key={option.value} value={option.value}>
                      {option.label}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>

            <div>
              <Label htmlFor="timezone">Zona Horaria</Label>
              <Select
                value={preferences.timezone}
                onValueChange={(value) => updatePreference('timezone', value)}
              >
                <SelectTrigger>
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  {timezones.map((tz) => (
                    <SelectItem key={tz.value} value={tz.value}>
                      {tz.label}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
          </div>

          {preferences.quiet_hours_start && preferences.quiet_hours_end && (
            <Alert>
              <AlertDescription>
                Durante el horario de silencio solo recibirás notificaciones marcadas como urgentes.
              </AlertDescription>
            </Alert>
          )}
        </CardContent>
      </Card>

      {/* Frequency Limits */}
      <Card>
        <CardHeader>
          <CardTitle>Límites de Frecuencia</CardTitle>
          <CardDescription>
            Controla la cantidad máxima de notificaciones que puedes recibir
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <Label htmlFor="daily-limit">Máximo por día</Label>
              <Input
                id="daily-limit"
                type="number"
                min="1"
                max="200"
                value={preferences.max_daily_notifications}
                onChange={(e) => updatePreference('max_daily_notifications', parseInt(e.target.value))}
              />
              <p className="text-sm text-muted-foreground mt-1">
                Entre 1 y 200 notificaciones por día
              </p>
            </div>

            <div>
              <Label htmlFor="hourly-limit">Máximo por hora</Label>
              <Input
                id="hourly-limit"
                type="number"
                min="1"
                max="50"
                value={preferences.max_hourly_notifications}
                onChange={(e) => updatePreference('max_hourly_notifications', parseInt(e.target.value))}
              />
              <p className="text-sm text-muted-foreground mt-1">
                Entre 1 y 50 notificaciones por hora
              </p>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Save Button */}
      {hasChanges && (
        <div className="flex justify-end">
          <Button onClick={savePreferences} disabled={saving} size="lg">
            {saving ? (
              <>
                <Loader2 className="h-4 w-4 animate-spin mr-2" />
                Guardando...
              </>
            ) : (
              'Guardar Cambios'
            )}
          </Button>
        </div>
      )}
    </div>
  );
}
