"use client";

import { useState, useEffect } from 'react';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Textarea } from '@/components/ui/textarea';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogTrigger } from '@/components/ui/dialog';
import { Alert, AlertDescription } from '@/components/ui/alert';
import { Separator } from '@/components/ui/separator';
import { 
  Play, 
  Square, 
  Share, 
  Download, 
  Users, 
  Clock, 
  Video, 
  Mic,
  MicOff,
  VideoOff,
  Monitor,
  Phone,
  Settings,
  ExternalLink,
  Copy,
  Mail
} from 'lucide-react';
import { 
  startRecording, 
  stopRecording, 
  shareRecording, 
  createVirtualMeeting,
  getSupportedProviders 
} from '@/lib/api/tours';
import { useToast } from '@/components/ui/use-toast';

interface VirtualTourControlsProps {
  tourId: string;
  meetingData?: any;
  isHost?: boolean;
  onMeetingUpdate?: (meetingData: any) => void;
}

export function VirtualTourControls({ 
  tourId, 
  meetingData, 
  isHost = false, 
  onMeetingUpdate 
}: VirtualTourControlsProps) {
  const [recording, setRecording] = useState(false);
  const [recordingData, setRecordingData] = useState<any>(null);
  const [shareDialogOpen, setShareDialogOpen] = useState(false);
  const [shareEmails, setShareEmails] = useState('');
  const [shareExpiry, setShareExpiry] = useState(30);
  const [providers, setProviders] = useState<any[]>([]);
  const [selectedProvider, setSelectedProvider] = useState('jitsi');
  const [loading, setLoading] = useState(false);
  const { toast } = useToast();

  useEffect(() => {
    loadProviders();
  }, []);

  const loadProviders = async () => {
    try {
      const supportedProviders = await getSupportedProviders();
      setProviders(supportedProviders);
      if (supportedProviders.length > 0) {
        setSelectedProvider(supportedProviders[0].id);
      }
    } catch (error) {
      console.error('Error loading providers:', error);
    }
  };

  const handleStartRecording = async () => {
    if (!meetingData) {
      toast({
        title: "Error",
        description: "No hay datos de reunión disponibles",
        variant: "destructive"
      });
      return;
    }

    try {
      setLoading(true);
      const result = await startRecording(meetingData);
      setRecording(true);
      setRecordingData(result);
      
      toast({
        title: "Grabación iniciada",
        description: "La grabación del tour virtual ha comenzado"
      });
    } catch (error) {
      console.error('Error starting recording:', error);
      toast({
        title: "Error",
        description: "No se pudo iniciar la grabación",
        variant: "destructive"
      });
    } finally {
      setLoading(false);
    }
  };

  const handleStopRecording = async () => {
    if (!meetingData) return;

    try {
      setLoading(true);
      const result = await stopRecording(meetingData);
      setRecording(false);
      setRecordingData(result);
      
      toast({
        title: "Grabación detenida",
        description: "La grabación se ha guardado correctamente"
      });
    } catch (error) {
      console.error('Error stopping recording:', error);
      toast({
        title: "Error",
        description: "No se pudo detener la grabación",
        variant: "destructive"
      });
    } finally {
      setLoading(false);
    }
  };

  const handleShareRecording = async () => {
    if (!meetingData || !shareEmails.trim()) {
      toast({
        title: "Error",
        description: "Ingresa al menos un email para compartir",
        variant: "destructive"
      });
      return;
    }

    try {
      setLoading(true);
      const emails = shareEmails.split(',').map(email => email.trim()).filter(Boolean);
      const result = await shareRecording(meetingData, emails, shareExpiry);
      
      toast({
        title: "Grabación compartida",
        description: `Se ha compartido con ${emails.length} destinatarios`
      });
      
      setShareDialogOpen(false);
      setShareEmails('');
    } catch (error) {
      console.error('Error sharing recording:', error);
      toast({
        title: "Error",
        description: "No se pudo compartir la grabación",
        variant: "destructive"
      });
    } finally {
      setLoading(false);
    }
  };

  const copyMeetingLink = () => {
    if (meetingData?.meeting_link) {
      navigator.clipboard.writeText(meetingData.meeting_link);
      toast({
        title: "Enlace copiado",
        description: "El enlace de la reunión se ha copiado al portapapeles"
      });
    }
  };

  const copyMeetingInfo = () => {
    if (!meetingData) return;

    const info = `
Tour Virtual - NiceHouse RD

Enlace: ${meetingData.meeting_link}
${meetingData.meeting_password ? `Contraseña: ${meetingData.meeting_password}` : ''}
${meetingData.meeting_id ? `ID de reunión: ${meetingData.meeting_id}` : ''}

Fecha: ${new Date(meetingData.scheduled_at).toLocaleString('es-DO')}
Duración: ${meetingData.duration_minutes} minutos

Instrucciones:
${meetingData.instructions?.es || 'Haz clic en el enlace para unirte al tour virtual'}
    `.trim();

    navigator.clipboard.writeText(info);
    toast({
      title: "Información copiada",
      description: "La información completa de la reunión se ha copiado"
    });
  };

  if (!meetingData) {
    return (
      <Card>
        <CardHeader>
          <CardTitle>Controles del Tour Virtual</CardTitle>
          <CardDescription>
            No hay información de reunión disponible
          </CardDescription>
        </CardHeader>
        <CardContent>
          <Alert>
            <AlertCircle className="h-4 w-4" />
            <AlertDescription>
              La reunión virtual aún no ha sido configurada. 
              El propietario debe confirmar el tour primero.
            </AlertDescription>
          </Alert>
        </CardContent>
      </Card>
    );
  }

  return (
    <div className="space-y-6">
      {/* Meeting Info */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Video className="h-5 w-5" />
            Información de la Reunión
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="space-y-4">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div>
                <Label className="text-sm font-medium">Proveedor</Label>
                <div className="flex items-center gap-2 mt-1">
                  <Badge variant="secondary">{meetingData.provider}</Badge>
                  {meetingData.is_fallback && (
                    <Badge variant="outline">Respaldo</Badge>
                  )}
                </div>
              </div>
              
              <div>
                <Label className="text-sm font-medium">Estado</Label>
                <div className="flex items-center gap-2 mt-1">
                  <div className="w-2 h-2 bg-green-500 rounded-full"></div>
                  <span className="text-sm">Activa</span>
                </div>
              </div>
            </div>

            <Separator />

            <div className="space-y-3">
              <div>
                <Label className="text-sm font-medium">Enlace de la reunión</Label>
                <div className="flex items-center gap-2 mt-1">
                  <Input 
                    value={meetingData.meeting_link} 
                    readOnly 
                    className="text-sm"
                  />
                  <Button size="sm" variant="outline" onClick={copyMeetingLink}>
                    <Copy className="h-4 w-4" />
                  </Button>
                  <Button size="sm" variant="outline" asChild>
                    <a href={meetingData.meeting_link} target="_blank" rel="noopener noreferrer">
                      <ExternalLink className="h-4 w-4" />
                    </a>
                  </Button>
                </div>
              </div>

              {meetingData.meeting_password && (
                <div>
                  <Label className="text-sm font-medium">Contraseña</Label>
                  <Input 
                    value={meetingData.meeting_password} 
                    readOnly 
                    className="text-sm mt-1"
                  />
                </div>
              )}

              {meetingData.meeting_id && (
                <div>
                  <Label className="text-sm font-medium">ID de reunión</Label>
                  <Input 
                    value={meetingData.meeting_id} 
                    readOnly 
                    className="text-sm mt-1"
                  />
                </div>
              )}
            </div>

            <div className="flex gap-2">
              <Button onClick={copyMeetingInfo} variant="outline" size="sm">
                <Copy className="h-4 w-4 mr-2" />
                Copiar todo
              </Button>
              <Button variant="outline" size="sm" asChild>
                <a href={`mailto:?subject=Tour Virtual - NiceHouse RD&body=${encodeURIComponent(`
Enlace: ${meetingData.meeting_link}
${meetingData.meeting_password ? `Contraseña: ${meetingData.meeting_password}` : ''}
Fecha: ${new Date(meetingData.scheduled_at).toLocaleString('es-DO')}
                `)}`}>
                  <Mail className="h-4 w-4 mr-2" />
                  Enviar por email
                </a>
              </Button>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Recording Controls (Host only) */}
      {isHost && meetingData.recording_enabled && (
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Video className="h-5 w-5" />
              Control de Grabación
            </CardTitle>
            <CardDescription>
              Graba el tour virtual para compartir posteriormente
            </CardDescription>
          </CardHeader>
          <CardContent>
            <div className="space-y-4">
              <div className="flex items-center gap-4">
                {!recording ? (
                  <Button 
                    onClick={handleStartRecording} 
                    disabled={loading}
                    className="bg-red-600 hover:bg-red-700"
                  >
                    <Play className="h-4 w-4 mr-2" />
                    Iniciar grabación
                  </Button>
                ) : (
                  <Button 
                    onClick={handleStopRecording} 
                    disabled={loading}
                    variant="outline"
                  >
                    <Square className="h-4 w-4 mr-2" />
                    Detener grabación
                  </Button>
                )}

                {recording && (
                  <div className="flex items-center gap-2">
                    <div className="w-3 h-3 bg-red-500 rounded-full animate-pulse"></div>
                    <span className="text-sm font-medium">Grabando...</span>
                  </div>
                )}
              </div>

              {recordingData && (
                <Alert>
                  <Video className="h-4 w-4" />
                  <AlertDescription>
                    {recording 
                      ? "La grabación está en progreso. Se guardará automáticamente al finalizar."
                      : "Grabación completada. Estará disponible para compartir en unos minutos."
                    }
                  </AlertDescription>
                </Alert>
              )}

              {!recording && recordingData && (
                <Dialog open={shareDialogOpen} onOpenChange={setShareDialogOpen}>
                  <DialogTrigger asChild>
                    <Button variant="outline">
                      <Share className="h-4 w-4 mr-2" />
                      Compartir grabación
                    </Button>
                  </DialogTrigger>
                  <DialogContent>
                    <DialogHeader>
                      <DialogTitle>Compartir grabación del tour</DialogTitle>
                    </DialogHeader>
                    <div className="space-y-4">
                      <div>
                        <Label htmlFor="emails">Emails (separados por comas)</Label>
                        <Textarea
                          id="emails"
                          placeholder="email1@ejemplo.com, email2@ejemplo.com"
                          value={shareEmails}
                          onChange={(e) => setShareEmails(e.target.value)}
                          className="mt-1"
                        />
                      </div>
                      
                      <div>
                        <Label htmlFor="expiry">Días hasta expiración</Label>
                        <Input
                          id="expiry"
                          type="number"
                          min="1"
                          max="365"
                          value={shareExpiry}
                          onChange={(e) => setShareExpiry(parseInt(e.target.value))}
                          className="mt-1"
                        />
                      </div>

                      <div className="flex justify-end gap-2">
                        <Button 
                          variant="outline" 
                          onClick={() => setShareDialogOpen(false)}
                        >
                          Cancelar
                        </Button>
                        <Button 
                          onClick={handleShareRecording}
                          disabled={loading || !shareEmails.trim()}
                        >
                          <Share className="h-4 w-4 mr-2" />
                          Compartir
                        </Button>
                      </div>
                    </div>
                  </DialogContent>
                </Dialog>
              )}
            </div>
          </CardContent>
        </Card>
      )}

      {/* Meeting Features */}
      <Card>
        <CardHeader>
          <CardTitle>Características disponibles</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            {meetingData.features && Object.entries(meetingData.features).map(([feature, enabled]) => (
              <div key={feature} className="flex items-center gap-2">
                {enabled ? (
                  <CheckCircle className="h-4 w-4 text-green-500" />
                ) : (
                  <XCircle className="h-4 w-4 text-gray-400" />
                )}
                <span className="text-sm capitalize">
                  {feature.replace('_', ' ')}
                </span>
              </div>
            ))}
          </div>
        </CardContent>
      </Card>

      {/* Security Info */}
      {meetingData.security && (
        <Card>
          <CardHeader>
            <CardTitle>Configuración de seguridad</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="space-y-2">
              {Object.entries(meetingData.security).map(([setting, enabled]) => (
                <div key={setting} className="flex items-center justify-between">
                  <span className="text-sm capitalize">
                    {setting.replace('_', ' ')}
                  </span>
                  <Badge variant={enabled ? "default" : "secondary"}>
                    {enabled ? "Activado" : "Desactivado"}
                  </Badge>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      )}

      {/* Instructions */}
      {meetingData.instructions && (
        <Card>
          <CardHeader>
            <CardTitle>Instrucciones</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="space-y-2">
              <p className="text-sm">{meetingData.instructions.es}</p>
              {meetingData.mobile_instructions && (
                <div className="p-3 bg-blue-50 rounded-lg">
                  <p className="text-sm font-medium">Para dispositivos móviles:</p>
                  <p className="text-sm">{meetingData.mobile_instructions.es}</p>
                </div>
              )}
              {meetingData.troubleshooting && (
                <div className="p-3 bg-yellow-50 rounded-lg">
                  <p className="text-sm font-medium">Solución de problemas:</p>
                  <p className="text-sm">{meetingData.troubleshooting.es}</p>
                </div>
              )}
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  );
}
