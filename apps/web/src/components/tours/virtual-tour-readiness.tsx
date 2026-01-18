"use client";

import { useState, useEffect } from 'react';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Alert, AlertDescription } from '@/components/ui/alert';
import { Progress } from '@/components/ui/progress';
import { Separator } from '@/components/ui/separator';
import { 
  CheckCircle, 
  AlertCircle, 
  XCircle, 
  Wifi, 
  Video, 
  Mic, 
  Phone, 
  Clock,
  Monitor,
  Headphones,
  RefreshCw,
  ExternalLink
} from 'lucide-react';
import { checkVirtualTourReadiness, testConnectionQuality, handleVirtualTourIssues } from '@/lib/api/tours';
import { useToast } from '@/components/ui/use-toast';

interface VirtualTourReadinessProps {
  tourId: string;
  onReady?: (readinessData: any) => void;
}

export function VirtualTourReadiness({ tourId, onReady }: VirtualTourReadinessProps) {
  const [readinessData, setReadinessData] = useState<any>(null);
  const [connectionQuality, setConnectionQuality] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [testing, setTesting] = useState(false);
  const [selectedIssue, setSelectedIssue] = useState<string | null>(null);
  const [issueHelp, setIssueHelp] = useState<any>(null);
  const { toast } = useToast();

  useEffect(() => {
    checkReadiness();
  }, [tourId]);

  const checkReadiness = async () => {
    try {
      setLoading(true);
      const [readiness, quality] = await Promise.all([
        checkVirtualTourReadiness(tourId),
        testConnectionQuality()
      ]);
      
      setReadinessData(readiness);
      setConnectionQuality(quality);
      
      if (onReady) {
        onReady(readiness);
      }
    } catch (error) {
      console.error('Error checking readiness:', error);
      toast({
        title: "Error",
        description: "No se pudo verificar la preparación del tour virtual",
        variant: "destructive"
      });
    } finally {
      setLoading(false);
    }
  };

  const retestConnection = async () => {
    try {
      setTesting(true);
      const quality = await testConnectionQuality();
      setConnectionQuality(quality);
      
      toast({
        title: "Prueba completada",
        description: "Se ha actualizado la información de conexión"
      });
    } catch (error) {
      console.error('Error retesting connection:', error);
      toast({
        title: "Error",
        description: "No se pudo probar la conexión",
        variant: "destructive"
      });
    } finally {
      setTesting(false);
    }
  };

  const getIssueHelp = async (issueType: string) => {
    try {
      const help = await handleVirtualTourIssues(tourId, issueType);
      setIssueHelp(help);
      setSelectedIssue(issueType);
    } catch (error) {
      console.error('Error getting issue help:', error);
      toast({
        title: "Error",
        description: "No se pudo obtener ayuda para este problema",
        variant: "destructive"
      });
    }
  };

  const getQualityColor = (score: number) => {
    if (score >= 80) return 'text-green-600';
    if (score >= 60) return 'text-yellow-600';
    if (score >= 40) return 'text-orange-600';
    return 'text-red-600';
  };

  const getQualityBadgeVariant = (rating: string) => {
    switch (rating) {
      case 'excellent': return 'default';
      case 'good': return 'secondary';
      case 'fair': return 'outline';
      case 'poor': return 'destructive';
      default: return 'secondary';
    }
  };

  if (loading) {
    return (
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <RefreshCw className="h-5 w-5 animate-spin" />
            Verificando preparación del tour virtual...
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="space-y-4">
            <div className="animate-pulse">
              <div className="h-4 bg-gray-200 rounded w-3/4 mb-2"></div>
              <div className="h-4 bg-gray-200 rounded w-1/2"></div>
            </div>
          </div>
        </CardContent>
      </Card>
    );
  }

  if (!readinessData || !connectionQuality) {
    return (
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <XCircle className="h-5 w-5 text-red-500" />
            Error al verificar preparación
          </CardTitle>
        </CardHeader>
        <CardContent>
          <Button onClick={checkReadiness} variant="outline">
            <RefreshCw className="h-4 w-4 mr-2" />
            Intentar de nuevo
          </Button>
        </CardContent>
      </Card>
    );
  }

  return (
    <div className="space-y-6">
      {/* Overall Readiness Status */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            {readinessData.ready ? (
              <CheckCircle className="h-5 w-5 text-green-500" />
            ) : (
              <AlertCircle className="h-5 w-5 text-yellow-500" />
            )}
            Estado del Tour Virtual
          </CardTitle>
          <CardDescription>
            {readinessData.ready 
              ? "Tu sistema está listo para el tour virtual"
              : "Se requieren algunas mejoras para una mejor experiencia"
            }
          </CardDescription>
        </CardHeader>
        <CardContent>
          <div className="space-y-4">
            {/* Meeting Info */}
            <div className="p-4 bg-gray-50 rounded-lg">
              <h4 className="font-medium mb-2">Información de la reunión</h4>
              <div className="space-y-2 text-sm">
                <div className="flex items-center gap-2">
                  <Clock className="h-4 w-4" />
                  <span>{new Date(readinessData.scheduled_at).toLocaleString('es-DO')}</span>
                </div>
                <div className="flex items-center gap-2">
                  <Video className="h-4 w-4" />
                  <span>{readinessData.duration_minutes} minutos</span>
                </div>
                {readinessData.meeting_link && (
                  <div className="flex items-center gap-2">
                    <ExternalLink className="h-4 w-4" />
                    <a 
                      href={readinessData.meeting_link} 
                      target="_blank" 
                      rel="noopener noreferrer"
                      className="text-blue-600 hover:underline"
                    >
                      Enlace de la reunión
                    </a>
                  </div>
                )}
              </div>
            </div>

            {/* Connection Quality */}
            <div className="space-y-3">
              <div className="flex items-center justify-between">
                <h4 className="font-medium">Calidad de conexión</h4>
                <Button 
                  onClick={retestConnection} 
                  variant="outline" 
                  size="sm"
                  disabled={testing}
                >
                  {testing ? (
                    <RefreshCw className="h-4 w-4 mr-2 animate-spin" />
                  ) : (
                    <RefreshCw className="h-4 w-4 mr-2" />
                  )}
                  Probar de nuevo
                </Button>
              </div>
              
              <div className="space-y-2">
                <div className="flex items-center justify-between">
                  <span className="text-sm">Puntuación general</span>
                  <div className="flex items-center gap-2">
                    <span className={`font-medium ${getQualityColor(connectionQuality.quality_score)}`}>
                      {connectionQuality.quality_score}/100
                    </span>
                    <Badge variant={getQualityBadgeVariant(connectionQuality.quality_rating)}>
                      {connectionQuality.quality_rating}
                    </Badge>
                  </div>
                </div>
                <Progress value={connectionQuality.quality_score} className="h-2" />
              </div>

              <div className="grid grid-cols-2 gap-4 text-sm">
                <div>
                  <span className="text-gray-600">Ancho de banda:</span>
                  <span className="ml-2 font-medium">{connectionQuality.network_info.estimated_bandwidth}</span>
                </div>
                <div>
                  <span className="text-gray-600">Latencia:</span>
                  <span className="ml-2 font-medium">{connectionQuality.network_info.latency}</span>
                </div>
              </div>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Pre-meeting Checklist */}
      <Card>
        <CardHeader>
          <CardTitle>Lista de verificación pre-reunión</CardTitle>
          <CardDescription>
            Completa estos pasos para asegurar la mejor experiencia
          </CardDescription>
        </CardHeader>
        <CardContent>
          <div className="space-y-3">
            {readinessData.pre_meeting_checklist.map((item: any, index: number) => (
              <div key={index} className="flex items-start gap-3 p-3 border rounded-lg">
                <div className="mt-0.5">
                  {item.completed ? (
                    <CheckCircle className="h-5 w-5 text-green-500" />
                  ) : (
                    <AlertCircle className="h-5 w-5 text-yellow-500" />
                  )}
                </div>
                <div className="flex-1">
                  <div className="font-medium">{item.item}</div>
                  {item.description && (
                    <div className="text-sm text-gray-600 mt-1">{item.description}</div>
                  )}
                  {item.url && (
                    <a 
                      href={item.url} 
                      target="_blank" 
                      rel="noopener noreferrer"
                      className="text-sm text-blue-600 hover:underline mt-1 inline-block"
                    >
                      Probar ahora →
                    </a>
                  )}
                </div>
              </div>
            ))}
          </div>
        </CardContent>
      </Card>

      {/* Recommendations */}
      {connectionQuality.recommendations && connectionQuality.recommendations.length > 0 && (
        <Card>
          <CardHeader>
            <CardTitle>Recomendaciones</CardTitle>
          </CardHeader>
          <CardContent>
            <ul className="space-y-2">
              {connectionQuality.recommendations.map((rec: string, index: number) => (
                <li key={index} className="flex items-start gap-2">
                  <CheckCircle className="h-4 w-4 text-green-500 mt-0.5 flex-shrink-0" />
                  <span className="text-sm">{rec}</span>
                </li>
              ))}
            </ul>
          </CardContent>
        </Card>
      )}

      {/* Fallback Options */}
      {readinessData.fallback_options && readinessData.fallback_options.length > 0 && (
        <Card>
          <CardHeader>
            <CardTitle>Opciones de respaldo</CardTitle>
            <CardDescription>
              Si experimentas problemas durante el tour
            </CardDescription>
          </CardHeader>
          <CardContent>
            <div className="space-y-3">
              {readinessData.fallback_options.map((option: any, index: number) => (
                <div key={index} className="p-3 border rounded-lg">
                  <div className="font-medium">{option.description}</div>
                  {option.instructions && (
                    <div className="text-sm text-gray-600 mt-1">{option.instructions}</div>
                  )}
                  {option.phone_numbers && (
                    <div className="text-sm mt-2">
                      <strong>Números de teléfono:</strong>
                      <ul className="list-disc list-inside ml-2">
                        {option.phone_numbers.map((number: string, i: number) => (
                          <li key={i}>{number}</li>
                        ))}
                      </ul>
                    </div>
                  )}
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      )}

      {/* Troubleshooting */}
      <Card>
        <CardHeader>
          <CardTitle>¿Tienes problemas técnicos?</CardTitle>
          <CardDescription>
            Obtén ayuda para problemas comunes
          </CardDescription>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-2 gap-2">
            {[
              { type: 'connection_failed', label: 'Conexión fallida', icon: Wifi },
              { type: 'audio_issues', label: 'Problemas de audio', icon: Mic },
              { type: 'video_issues', label: 'Problemas de video', icon: Video },
              { type: 'meeting_not_starting', label: 'Reunión no inicia', icon: Clock },
              { type: 'poor_quality', label: 'Mala calidad', icon: Monitor },
              { type: 'browser_compatibility', label: 'Navegador', icon: ExternalLink }
            ].map(({ type, label, icon: Icon }) => (
              <Button
                key={type}
                variant="outline"
                size="sm"
                onClick={() => getIssueHelp(type)}
                className="justify-start"
              >
                <Icon className="h-4 w-4 mr-2" />
                {label}
              </Button>
            ))}
          </div>

          {/* Issue Help Modal/Section */}
          {issueHelp && selectedIssue && (
            <div className="mt-4 p-4 border rounded-lg bg-blue-50">
              <h4 className="font-medium mb-3">Soluciones para: {selectedIssue.replace('_', ' ')}</h4>
              <div className="space-y-3">
                {issueHelp.solutions?.map((solution: any, index: number) => (
                  <div key={index} className="flex gap-3">
                    <div className="flex-shrink-0 w-6 h-6 bg-blue-100 rounded-full flex items-center justify-center text-sm font-medium">
                      {solution.step}
                    </div>
                    <div>
                      <div className="font-medium">{solution.action}</div>
                      <div className="text-sm text-gray-600">{solution.description}</div>
                      {solution.meeting_id && (
                        <div className="text-sm mt-1">
                          <strong>ID de reunión:</strong> {solution.meeting_id}
                        </div>
                      )}
                    </div>
                  </div>
                ))}
              </div>
              
              {issueHelp.test_url && (
                <div className="mt-3">
                  <a 
                    href={issueHelp.test_url} 
                    target="_blank" 
                    rel="noopener noreferrer"
                    className="text-blue-600 hover:underline text-sm"
                  >
                    Probar configuración →
                  </a>
                </div>
              )}
              
              <Button 
                variant="ghost" 
                size="sm" 
                onClick={() => setIssueHelp(null)}
                className="mt-3"
              >
                Cerrar ayuda
              </Button>
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
