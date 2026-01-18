"use client";

import { useState, useEffect } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { Dialog, DialogContent, DialogHeader, DialogTitle } from '@/components/ui/dialog';
import { Textarea } from '@/components/ui/textarea';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Calendar, Clock, MapPin, Video, Phone, Mail, MessageSquare, CheckCircle, XCircle, AlertCircle } from 'lucide-react';
import { format, isToday, isTomorrow, isPast } from 'date-fns';
import { es } from 'date-fns/locale';
import { getPropertyTours, confirmTour, cancelTour, completeTour } from '@/lib/api/tours';
import { useToast } from '@/components/ui/use-toast';

interface Tour {
  id: string;
  property_title: string;
  property_address: string;
  requester_name: string;
  requester_email: string;
  requester_phone: string;
  tour_type: 'presencial' | 'virtual';
  scheduled_at: string;
  duration_minutes: number;
  status: 'pending' | 'confirmed' | 'cancelled' | 'completed';
  requester_notes?: string;
  owner_notes?: string;
  meeting_link?: string;
}

interface TourManagementDashboardProps {
  initialTours?: Tour[];
  onRefresh?: () => void;
}

export function TourManagementDashboard({
  initialTours = [],
  onRefresh
}: TourManagementDashboardProps) {
  const [activeTab, setActiveTab] = useState('pending');
  const [tours, setTours] = useState<Tour[]>(initialTours);
  const [isLoading, setIsLoading] = useState(false);
  const [confirmDialog, setConfirmDialog] = useState<{
    isOpen: boolean;
    tourId: string;
    type: 'confirm' | 'cancel' | 'complete';
  }>({ isOpen: false, tourId: '', type: 'confirm' });
  const [confirmationData, setConfirmationData] = useState({
    ownerNotes: '',
    meetingLink: '',
    cancelReason: ''
  });
  const { toast } = useToast();

  useEffect(() => {
    loadTours();
  }, []);

  const loadTours = async () => {
    setIsLoading(true);
    try {
      const data = await getPropertyTours();
      setTours(data);
    } catch (error) {
      console.error('Error loading tours:', error);
      toast({
        title: "Error",
        description: "No se pudieron cargar los tours",
        variant: "destructive"
      });
    } finally {
      setIsLoading(false);
    }
  };

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'pending': return 'bg-yellow-100 text-yellow-800';
      case 'confirmed': return 'bg-green-100 text-green-800';
      case 'cancelled': return 'bg-red-100 text-red-800';
      case 'completed': return 'bg-blue-100 text-blue-800';
      default: return 'bg-gray-100 text-gray-800';
    }
  };

  const getStatusText = (status: string) => {
    switch (status) {
      case 'pending': return 'Pendiente';
      case 'confirmed': return 'Confirmado';
      case 'cancelled': return 'Cancelado';
      case 'completed': return 'Completado';
      default: return status;
    }
  };

  const filterTours = (status: string) => {
    return tours.filter(tour => tour.status === status);
  };

  const handleConfirmTour = async () => {
    try {
      const tourData = {
        owner_notes: confirmationData.ownerNotes,
        meeting_link: confirmationData.meetingLink
      };
      
      await confirmTour(confirmDialog.tourId, tourData);
      
      toast({
        title: "Tour confirmado",
        description: "El tour ha sido confirmado exitosamente"
      });
      
      await loadTours();
      setConfirmDialog({ isOpen: false, tourId: '', type: 'confirm' });
      setConfirmationData({ ownerNotes: '', meetingLink: '', cancelReason: '' });
    } catch (error) {
      toast({
        title: "Error",
        description: "No se pudo confirmar el tour",
        variant: "destructive"
      });
    }
  };

  const handleCancelTour = async () => {
    try {
      await cancelTour(confirmDialog.tourId, confirmationData.cancelReason);
      
      toast({
        title: "Tour cancelado",
        description: "El tour ha sido cancelado"
      });
      
      await loadTours();
      setConfirmDialog({ isOpen: false, tourId: '', type: 'cancel' });
      setConfirmationData({ ownerNotes: '', meetingLink: '', cancelReason: '' });
    } catch (error) {
      toast({
        title: "Error",
        description: "No se pudo cancelar el tour",
        variant: "destructive"
      });
    }
  };

  const handleCompleteTour = async () => {
    try {
      await completeTour(confirmDialog.tourId);
      
      toast({
        title: "Tour completado",
        description: "El tour ha sido marcado como completado"
      });
      
      await loadTours();
      setConfirmDialog({ isOpen: false, tourId: '', type: 'complete' });
    } catch (error) {
      toast({
        title: "Error",
        description: "No se pudo completar el tour",
        variant: "destructive"
      });
    }
  };

  const getDateBadge = (scheduledAt: string) => {
    const date = new Date(scheduledAt);
    if (isPast(date)) return { text: 'Pasado', color: 'bg-gray-100 text-gray-800' };
    if (isToday(date)) return { text: 'Hoy', color: 'bg-blue-100 text-blue-800' };
    if (isTomorrow(date)) return { text: 'Mañana', color: 'bg-green-100 text-green-800' };
    return null;
  };

  const TourCard = ({ tour }: { tour: Tour }) => (
    <Card className="mb-4">
      <CardHeader className="pb-3">
        <div className="flex justify-between items-start">
          <div>
            <CardTitle className="text-lg">{tour.property_title}</CardTitle>
            <p className="text-sm text-gray-600 flex items-center gap-1 mt-1">
              <MapPin className="w-4 h-4" />
              {tour.property_address}
            </p>
          </div>
          <Badge className={getStatusColor(tour.status)}>
            {getStatusText(tour.status)}
          </Badge>
        </div>
      </CardHeader>

      <CardContent className="space-y-4">
        {/* Tour Details */}
        <div className="grid grid-cols-2 gap-4">
          <div className="flex items-center gap-2">
            {tour.tour_type === 'virtual' ? (
              <Video className="w-4 h-4 text-blue-600" />
            ) : (
              <MapPin className="w-4 h-4 text-green-600" />
            )}
            <span className="text-sm">
              {tour.tour_type === 'virtual' ? 'Tour Virtual' : 'Tour Presencial'}
            </span>
          </div>
          <div className="flex items-center gap-2">
            <Clock className="w-4 h-4 text-gray-600" />
            <span className="text-sm">{tour.duration_minutes} min</span>
          </div>
        </div>

        {/* Schedule */}
        <div className="flex items-center gap-2 flex-wrap">
          <div className="flex items-center gap-2">
            <Calendar className="w-4 h-4 text-gray-600" />
            <span className="text-sm">
              {format(new Date(tour.scheduled_at), 'PPP p', { locale: es })}
            </span>
          </div>
          {getDateBadge(tour.scheduled_at) && (
            <Badge className={getDateBadge(tour.scheduled_at)!.color}>
              {getDateBadge(tour.scheduled_at)!.text}
            </Badge>
          )}
        </div>

        {/* Requester Info */}
        <div className="bg-gray-50 p-3 rounded-lg">
          <h4 className="font-medium text-sm mb-2">Solicitante</h4>
          <div className="space-y-1">
            <p className="text-sm">{tour.requester_name}</p>
            <div className="flex items-center gap-4">
              <div className="flex items-center gap-1">
                <Mail className="w-3 h-3" />
                <span className="text-xs">{tour.requester_email}</span>
              </div>
              {tour.requester_phone && (
                <div className="flex items-center gap-1">
                  <Phone className="w-3 h-3" />
                  <span className="text-xs">{tour.requester_phone}</span>
                </div>
              )}
            </div>
          </div>
        </div>

        {/* Notes */}
        {tour.requester_notes && (
          <div>
            <h4 className="font-medium text-sm mb-1">Notas del solicitante</h4>
            <p className="text-sm text-gray-600">{tour.requester_notes}</p>
          </div>
        )}

        {tour.owner_notes && (
          <div>
            <h4 className="font-medium text-sm mb-1">Mis notas</h4>
            <p className="text-sm text-gray-600">{tour.owner_notes}</p>
          </div>
        )}

        {/* Meeting Link for Virtual Tours */}
        {tour.tour_type === 'virtual' && tour.meeting_link && (
          <div className="bg-blue-50 p-3 rounded-lg">
            <h4 className="font-medium text-sm mb-1">Enlace de reunión</h4>
            <a 
              href={tour.meeting_link} 
              target="_blank" 
              rel="noopener noreferrer"
              className="text-sm text-blue-600 hover:underline"
            >
              {tour.meeting_link}
            </a>
          </div>
        )}

        {/* Actions */}
        <div className="flex gap-2 pt-2">
          {tour.status === 'pending' && (
            <>
              <Button 
                size="sm" 
                onClick={() => {
                  setConfirmDialog({ isOpen: true, tourId: tour.id, type: 'confirm' });
                  setConfirmationData({ 
                    ownerNotes: '', 
                    meetingLink: tour.tour_type === 'virtual' ? '' : '',
                    cancelReason: '' 
                  });
                }}
                className="flex-1"
              >
                <CheckCircle className="w-4 h-4 mr-1" />
                Confirmar
              </Button>
              <Button 
                size="sm" 
                variant="outline"
                onClick={() => {
                  setConfirmDialog({ isOpen: true, tourId: tour.id, type: 'cancel' });
                  setConfirmationData({ ownerNotes: '', meetingLink: '', cancelReason: '' });
                }}
                className="flex-1"
              >
                <XCircle className="w-4 h-4 mr-1" />
                Cancelar
              </Button>
            </>
          )}

          {tour.status === 'confirmed' && (
            <>
              <Button 
                size="sm"
                onClick={() => {
                  setConfirmDialog({ isOpen: true, tourId: tour.id, type: 'complete' });
                }}
                className="flex-1"
              >
                <CheckCircle className="w-4 h-4 mr-1" />
                Completar
              </Button>
              <Button 
                size="sm" 
                variant="outline"
                onClick={() => {
                  setConfirmDialog({ isOpen: true, tourId: tour.id, type: 'cancel' });
                  setConfirmationData({ ownerNotes: '', meetingLink: '', cancelReason: '' });
                }}
              >
                <XCircle className="w-4 h-4 mr-1" />
                Cancelar
              </Button>
            </>
          )}

          {tour.status === 'completed' && (
            <Button size="sm" variant="outline" className="flex-1">
              <MessageSquare className="w-4 h-4 mr-1" />
              Ver Feedback
            </Button>
          )}
        </div>
      </CardContent>
    </Card>
  );

  return (
    <div className="max-w-4xl mx-auto p-6">
      <div className="mb-6">
        <h1 className="text-2xl font-bold">Gestión de Tours</h1>
        <p className="text-gray-600">Administra las solicitudes de tours para tus propiedades</p>
      </div>

      <Tabs value={activeTab} onValueChange={setActiveTab}>
        <TabsList className="grid w-full grid-cols-4">
          <TabsTrigger value="pending">
            Pendientes ({filterTours('pending').length})
          </TabsTrigger>
          <TabsTrigger value="confirmed">
            Confirmados ({filterTours('confirmed').length})
          </TabsTrigger>
          <TabsTrigger value="completed">
            Completados ({filterTours('completed').length})
          </TabsTrigger>
          <TabsTrigger value="cancelled">
            Cancelados ({filterTours('cancelled').length})
          </TabsTrigger>
        </TabsList>

        <TabsContent value="pending" className="mt-6">
          <div>
            {filterTours('pending').length === 0 ? (
              <Card>
                <CardContent className="text-center py-8">
                  <p className="text-gray-500">No hay tours pendientes</p>
                </CardContent>
              </Card>
            ) : (
              filterTours('pending').map(tour => (
                <TourCard key={tour.id} tour={tour} />
              ))
            )}
          </div>
        </TabsContent>

        <TabsContent value="confirmed" className="mt-6">
          <div>
            {filterTours('confirmed').length === 0 ? (
              <Card>
                <CardContent className="text-center py-8">
                  <p className="text-gray-500">No hay tours confirmados</p>
                </CardContent>
              </Card>
            ) : (
              filterTours('confirmed').map(tour => (
                <TourCard key={tour.id} tour={tour} />
              ))
            )}
          </div>
        </TabsContent>

        <TabsContent value="completed" className="mt-6">
          <div>
            {filterTours('completed').length === 0 ? (
              <Card>
                <CardContent className="text-center py-8">
                  <p className="text-gray-500">No hay tours completados</p>
                </CardContent>
              </Card>
            ) : (
              filterTours('completed').map(tour => (
                <TourCard key={tour.id} tour={tour} />
              ))
            )}
          </div>
        </TabsContent>

        <TabsContent value="cancelled" className="mt-6">
          <div>
            {filterTours('cancelled').length === 0 ? (
              <Card>
                <CardContent className="text-center py-8">
                  <p className="text-gray-500">No hay tours cancelados</p>
                </CardContent>
              </Card>
            ) : (
              filterTours('cancelled').map(tour => (
                <TourCard key={tour.id} tour={tour} />
              ))
            )}
          </div>
        </TabsContent>
      </Tabs>

      {/* Confirmation Dialogs */}
      <Dialog open={confirmDialog.isOpen} onOpenChange={(open) => {
        if (!open) {
          setConfirmDialog({ isOpen: false, tourId: '', type: 'confirm' });
          setConfirmationData({ ownerNotes: '', meetingLink: '', cancelReason: '' });
        }
      }}>
        <DialogContent className="max-w-md">
          <DialogHeader>
            <DialogTitle>
              {confirmDialog.type === 'confirm' && 'Confirmar Tour'}
              {confirmDialog.type === 'cancel' && 'Cancelar Tour'}
              {confirmDialog.type === 'complete' && 'Completar Tour'}
            </DialogTitle>
          </DialogHeader>

          <div className="space-y-4">
            {confirmDialog.type === 'confirm' && (
              <>
                <div>
                  <Label>Notas para el solicitante (opcional)</Label>
                  <Textarea
                    value={confirmationData.ownerNotes}
                    onChange={(e) => setConfirmationData(prev => ({ ...prev, ownerNotes: e.target.value }))}
                    placeholder="Información adicional sobre el tour..."
                    rows={3}
                  />
                </div>
                
                {/* Find the tour to check if it's virtual */}
                {tours.find(t => t.id === confirmDialog.tourId)?.tour_type === 'virtual' && (
                  <div>
                    <Label>Enlace de reunión</Label>
                    <Input
                      value={confirmationData.meetingLink}
                      onChange={(e) => setConfirmationData(prev => ({ ...prev, meetingLink: e.target.value }))}
                      placeholder="https://meet.google.com/..."
                    />
                  </div>
                )}
              </>
            )}

            {confirmDialog.type === 'cancel' && (
              <div>
                <Label>Motivo de cancelación</Label>
                <Textarea
                  value={confirmationData.cancelReason}
                  onChange={(e) => setConfirmationData(prev => ({ ...prev, cancelReason: e.target.value }))}
                  placeholder="Explica brevemente por qué cancelas el tour..."
                  rows={3}
                  required
                />
              </div>
            )}

            {confirmDialog.type === 'complete' && (
              <div className="text-center py-4">
                <AlertCircle className="w-12 h-12 text-green-600 mx-auto mb-2" />
                <p className="text-sm text-gray-600">
                  ¿Estás seguro de que el tour se ha completado? Esta acción permitirá al solicitante dejar feedback.
                </p>
              </div>
            )}
          </div>

          <div className="flex gap-2 pt-4">
            <Button 
              variant="outline" 
              onClick={() => setConfirmDialog({ isOpen: false, tourId: '', type: 'confirm' })}
              className="flex-1"
            >
              Cancelar
            </Button>
            <Button 
              onClick={() => {
                if (confirmDialog.type === 'confirm') handleConfirmTour();
                else if (confirmDialog.type === 'cancel') handleCancelTour();
                else if (confirmDialog.type === 'complete') handleCompleteTour();
              }}
              disabled={confirmDialog.type === 'cancel' && !confirmationData.cancelReason.trim()}
              className="flex-1"
            >
              {confirmDialog.type === 'confirm' && 'Confirmar Tour'}
              {confirmDialog.type === 'cancel' && 'Cancelar Tour'}
              {confirmDialog.type === 'complete' && 'Completar Tour'}
            </Button>
          </div>
        </DialogContent>
      </Dialog>
    </div>
  );
}
