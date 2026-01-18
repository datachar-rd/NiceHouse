"use client";

import { useState, useEffect } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { Dialog, DialogContent, DialogHeader, DialogTitle } from '@/components/ui/dialog';
import { Textarea } from '@/components/ui/textarea';
import { Label } from '@/components/ui/label';
import { Calendar, Clock, MapPin, Video, Star, MessageSquare, Search, ThumbsUp, ThumbsDown } from 'lucide-react';
import { format, isToday, isTomorrow, isPast } from 'date-fns';
import { es } from 'date-fns/locale';
import { getMyTours, submitTourFeedback } from '@/lib/api/tours';
import { useToast } from '@/components/ui/use-toast';

interface TourHistoryItem {
  id: string;
  property_title: string;
  property_address: string;
  property_image?: string;
  owner_name: string;
  tour_type: 'presencial' | 'virtual';
  scheduled_at: string;
  duration_minutes: number;
  status: 'pending' | 'confirmed' | 'cancelled' | 'completed';
  feedback?: {
    property_rating?: number;
    tour_rating?: number;
    property_feedback?: string;
    tour_feedback?: string;
    interest_level?: 'high' | 'medium' | 'low' | 'none';
  };
}

interface TourHistoryProps {
  initialTours?: TourHistoryItem[];
  onRefresh?: () => void;
}

export function TourHistory({ initialTours = [], onRefresh }: TourHistoryProps) {
  const [tours, setTours] = useState<TourHistoryItem[]>(initialTours);
  const [searchTerm, setSearchTerm] = useState('');
  const [statusFilter, setStatusFilter] = useState('all');
  const [typeFilter, setTypeFilter] = useState('all');
  const [isLoading, setIsLoading] = useState(false);
  const [feedbackDialog, setFeedbackDialog] = useState<{
    isOpen: boolean;
    tourId: string;
    mode: 'create' | 'view';
  }>({ isOpen: false, tourId: '', mode: 'create' });
  const [feedbackData, setFeedbackData] = useState({
    propertyRating: 0,
    tourRating: 0,
    propertyFeedback: '',
    tourFeedback: '',
    interestLevel: '' as 'high' | 'medium' | 'low' | 'none' | ''
  });
  const { toast } = useToast();

  useEffect(() => {
    loadTours();
  }, []);

  const loadTours = async () => {
    setIsLoading(true);
    try {
      const data = await getMyTours();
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

  const getInterestLevelColor = (level?: string) => {
    switch (level) {
      case 'high': return 'text-green-600';
      case 'medium': return 'text-yellow-600';
      case 'low': return 'text-orange-600';
      case 'none': return 'text-red-600';
      default: return 'text-gray-600';
    }
  };

  const getInterestLevelText = (level?: string) => {
    switch (level) {
      case 'high': return 'Alto interés';
      case 'medium': return 'Interés medio';
      case 'low': return 'Poco interés';
      case 'none': return 'Sin interés';
      default: return '';
    }
  };

  const filteredTours = tours.filter(tour => {
    const matchesSearch = tour.property_title.toLowerCase().includes(searchTerm.toLowerCase()) ||
                         tour.property_address.toLowerCase().includes(searchTerm.toLowerCase());
    const matchesStatus = statusFilter === 'all' || tour.status === statusFilter;
    const matchesType = typeFilter === 'all' || tour.tour_type === typeFilter;
    
    return matchesSearch && matchesStatus && matchesType;
  });

  const handleProvideFeedback = (tourId: string) => {
    setFeedbackDialog({ isOpen: true, tourId, mode: 'create' });
    setFeedbackData({
      propertyRating: 0,
      tourRating: 0,
      propertyFeedback: '',
      tourFeedback: '',
      interestLevel: ''
    });
  };

  const handleViewFeedback = (tourId: string) => {
    const tour = tours.find(t => t.id === tourId);
    if (tour?.feedback) {
      setFeedbackData({
        propertyRating: tour.feedback.property_rating || 0,
        tourRating: tour.feedback.tour_rating || 0,
        propertyFeedback: tour.feedback.property_feedback || '',
        tourFeedback: tour.feedback.tour_feedback || '',
        interestLevel: tour.feedback.interest_level || ''
      });
      setFeedbackDialog({ isOpen: true, tourId, mode: 'view' });
    }
  };

  const handleSubmitFeedback = async () => {
    try {
      const feedback = {
        property_rating: feedbackData.propertyRating,
        tour_rating: feedbackData.tourRating,
        property_feedback: feedbackData.propertyFeedback,
        tour_feedback: feedbackData.tourFeedback,
        interest_level: feedbackData.interestLevel
      };

      await submitTourFeedback(feedbackDialog.tourId, feedback);
      
      toast({
        title: "¡Feedback enviado!",
        description: "Gracias por tu feedback sobre el tour"
      });
      
      await loadTours();
      setFeedbackDialog({ isOpen: false, tourId: '', mode: 'create' });
    } catch (error) {
      toast({
        title: "Error",
        description: "No se pudo enviar el feedback",
        variant: "destructive"
      });
    }
  };

  const renderStars = (rating?: number, interactive = false, onChange?: (rating: number) => void) => {
    if (!rating && !interactive) return null;
    
    return (
      <div className="flex items-center gap-1">
        {[1, 2, 3, 4, 5].map((star) => (
          <Star
            key={star}
            className={`w-4 h-4 ${
              star <= (rating || 0) ? 'fill-yellow-400 text-yellow-400' : 'text-gray-300'
            } ${interactive ? 'cursor-pointer hover:text-yellow-400' : ''}`}
            onClick={interactive && onChange ? () => onChange(star) : undefined}
          />
        ))}
        {rating && !interactive && (
          <span className="text-sm text-gray-600 ml-1">({rating}/5)</span>
        )}
      </div>
    );
  };

  return (
    <div className="max-w-4xl mx-auto p-6">
      <div className="mb-6">
        <h1 className="text-2xl font-bold">Historial de Tours</h1>
        <p className="text-gray-600">Revisa todos tus tours solicitados y completados</p>
      </div>

      {/* Filters */}
      <Card className="mb-6">
        <CardContent className="p-4">
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div className="relative">
              <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 text-gray-400 w-4 h-4" />
              <Input
                placeholder="Buscar por propiedad o dirección..."
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                className="pl-10"
              />
            </div>
            
            <Select value={statusFilter} onValueChange={setStatusFilter}>
              <SelectTrigger>
                <SelectValue placeholder="Filtrar por estado" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="all">Todos los estados</SelectItem>
                <SelectItem value="pending">Pendientes</SelectItem>
                <SelectItem value="confirmed">Confirmados</SelectItem>
                <SelectItem value="completed">Completados</SelectItem>
                <SelectItem value="cancelled">Cancelados</SelectItem>
              </SelectContent>
            </Select>

            <Select value={typeFilter} onValueChange={setTypeFilter}>
              <SelectTrigger>
                <SelectValue placeholder="Filtrar por tipo" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="all">Todos los tipos</SelectItem>
                <SelectItem value="presencial">Presencial</SelectItem>
                <SelectItem value="virtual">Virtual</SelectItem>
              </SelectContent>
            </Select>
          </div>
        </CardContent>
      </Card>

      {/* Tours List */}
      <div className="space-y-4">
        {filteredTours.length === 0 ? (
          <Card>
            <CardContent className="text-center py-8">
              <p className="text-gray-500">
                {searchTerm || statusFilter !== 'all' || typeFilter !== 'all' 
                  ? 'No se encontraron tours con los filtros aplicados'
                  : 'No has solicitado ningún tour aún'
                }
              </p>
            </CardContent>
          </Card>
        ) : (
          filteredTours.map((tour) => (
            <Card key={tour.id}>
              <CardContent className="p-6">
                <div className="flex justify-between items-start mb-4">
                  <div className="flex-1">
                    <div className="flex items-start justify-between">
                      <div>
                        <h3 className="font-semibold text-lg">{tour.property_title}</h3>
                        <p className="text-gray-600 flex items-center gap-1 mt-1">
                          <MapPin className="w-4 h-4" />
                          {tour.property_address}
                        </p>
                        <p className="text-sm text-gray-500 mt-1">
                          Propietario: {tour.owner_name}
                        </p>
                      </div>
                      <Badge className={getStatusColor(tour.status)}>
                        {getStatusText(tour.status)}
                      </Badge>
                    </div>
                  </div>
                </div>

                {/* Tour Details */}
                <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-4">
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
                    <Calendar className="w-4 h-4 text-gray-600" />
                    <span className="text-sm">
                      {format(new Date(tour.scheduled_at), 'PPP', { locale: es })}
                    </span>
                  </div>
                  
                  <div className="flex items-center gap-2">
                    <Clock className="w-4 h-4 text-gray-600" />
                    <span className="text-sm">
                      {format(new Date(tour.scheduled_at), 'p', { locale: es })} ({tour.duration_minutes} min)
                    </span>
                  </div>
                </div>

                {/* Feedback Section */}
                {tour.feedback && (
                  <div className="bg-gray-50 p-4 rounded-lg mb-4">
                    <h4 className="font-medium mb-3">Mi Feedback</h4>
                    
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mb-3">
                      {tour.feedback.property_rating && (
                        <div>
                          <p className="text-sm font-medium mb-1">Calificación de la propiedad</p>
                          {renderStars(tour.feedback.property_rating)}
                        </div>
                      )}
                      
                      {tour.feedback.tour_rating && (
                        <div>
                          <p className="text-sm font-medium mb-1">Calificación del tour</p>
                          {renderStars(tour.feedback.tour_rating)}
                        </div>
                      )}
                    </div>

                    {tour.feedback.interest_level && (
                      <div className="mb-3">
                        <p className="text-sm font-medium mb-1">Nivel de interés</p>
                        <span className={`text-sm font-medium ${getInterestLevelColor(tour.feedback.interest_level)}`}>
                          {getInterestLevelText(tour.feedback.interest_level)}
                        </span>
                      </div>
                    )}

                    {tour.feedback.property_feedback && (
                      <div className="mb-3">
                        <p className="text-sm font-medium mb-1">Comentarios sobre la propiedad</p>
                        <p className="text-sm text-gray-600">{tour.feedback.property_feedback}</p>
                      </div>
                    )}

                    {tour.feedback.tour_feedback && (
                      <div>
                        <p className="text-sm font-medium mb-1">Comentarios sobre el tour</p>
                        <p className="text-sm text-gray-600">{tour.feedback.tour_feedback}</p>
                      </div>
                    )}
                  </div>
                )}

                {/* Actions */}
                <div className="flex gap-2">
                  {tour.status === 'completed' && !tour.feedback && (
                    <Button 
                      size="sm"
                      onClick={() => handleProvideFeedback(tour.id)}
                      className="flex items-center gap-2"
                    >
                      <MessageSquare className="w-4 h-4" />
                      Dar Feedback
                    </Button>
                  )}
                  
                  {tour.status === 'completed' && tour.feedback && (
                    <Button 
                      size="sm" 
                      variant="outline"
                      onClick={() => handleViewFeedback(tour.id)}
                      className="flex items-center gap-2"
                    >
                      <MessageSquare className="w-4 h-4" />
                      Ver Feedback Completo
                    </Button>
                  )}
                </div>
              </CardContent>
            </Card>
          ))
        )}
      </div>

      {/* Feedback Dialog */}
      <Dialog open={feedbackDialog.isOpen} onOpenChange={(open) => {
        if (!open) {
          setFeedbackDialog({ isOpen: false, tourId: '', mode: 'create' });
        }
      }}>
        <DialogContent className="max-w-lg">
          <DialogHeader>
            <DialogTitle>
              {feedbackDialog.mode === 'create' ? 'Dar Feedback del Tour' : 'Feedback del Tour'}
            </DialogTitle>
          </DialogHeader>

          <div className="space-y-6">
            {/* Property Rating */}
            <div>
              <Label className="text-sm font-medium">Calificación de la propiedad</Label>
              <div className="mt-2">
                {renderStars(
                  feedbackData.propertyRating, 
                  feedbackDialog.mode === 'create',
                  (rating) => setFeedbackData(prev => ({ ...prev, propertyRating: rating }))
                )}
              </div>
            </div>

            {/* Tour Rating */}
            <div>
              <Label className="text-sm font-medium">Calificación del tour</Label>
              <div className="mt-2">
                {renderStars(
                  feedbackData.tourRating,
                  feedbackDialog.mode === 'create',
                  (rating) => setFeedbackData(prev => ({ ...prev, tourRating: rating }))
                )}
              </div>
            </div>

            {/* Interest Level */}
            <div>
              <Label className="text-sm font-medium">Nivel de interés en la propiedad</Label>
              <div className="mt-2 grid grid-cols-2 gap-2">
                {[
                  { value: 'high', label: 'Alto interés', icon: ThumbsUp, color: 'text-green-600' },
                  { value: 'medium', label: 'Interés medio', icon: ThumbsUp, color: 'text-yellow-600' },
                  { value: 'low', label: 'Poco interés', icon: ThumbsDown, color: 'text-orange-600' },
                  { value: 'none', label: 'Sin interés', icon: ThumbsDown, color: 'text-red-600' }
                ].map((option) => (
                  <Button
                    key={option.value}
                    type="button"
                    variant={feedbackData.interestLevel === option.value ? 'default' : 'outline'}
                    size="sm"
                    onClick={() => feedbackDialog.mode === 'create' && 
                      setFeedbackData(prev => ({ ...prev, interestLevel: option.value as any }))}
                    disabled={feedbackDialog.mode === 'view'}
                    className="flex items-center gap-2 justify-start"
                  >
                    <option.icon className={`w-4 h-4 ${option.color}`} />
                    <span className="text-xs">{option.label}</span>
                  </Button>
                ))}
              </div>
            </div>

            {/* Property Feedback */}
            <div>
              <Label className="text-sm font-medium">Comentarios sobre la propiedad</Label>
              <Textarea
                value={feedbackData.propertyFeedback}
                onChange={(e) => feedbackDialog.mode === 'create' && 
                  setFeedbackData(prev => ({ ...prev, propertyFeedback: e.target.value }))}
                placeholder="¿Qué te pareció la propiedad? ¿Cumplió tus expectativas?"
                rows={3}
                disabled={feedbackDialog.mode === 'view'}
                className="mt-2"
              />
            </div>

            {/* Tour Feedback */}
            <div>
              <Label className="text-sm font-medium">Comentarios sobre el tour</Label>
              <Textarea
                value={feedbackData.tourFeedback}
                onChange={(e) => feedbackDialog.mode === 'create' && 
                  setFeedbackData(prev => ({ ...prev, tourFeedback: e.target.value }))}
                placeholder="¿Cómo fue la experiencia del tour? ¿El propietario fue servicial?"
                rows={3}
                disabled={feedbackDialog.mode === 'view'}
                className="mt-2"
              />
            </div>
          </div>

          <div className="flex gap-2 pt-4">
            <Button 
              variant="outline" 
              onClick={() => setFeedbackDialog({ isOpen: false, tourId: '', mode: 'create' })}
              className="flex-1"
            >
              {feedbackDialog.mode === 'create' ? 'Cancelar' : 'Cerrar'}
            </Button>
            {feedbackDialog.mode === 'create' && (
              <Button 
                onClick={handleSubmitFeedback}
                disabled={!feedbackData.propertyRating || !feedbackData.tourRating}
                className="flex-1"
              >
                Enviar Feedback
              </Button>
            )}
          </div>
        </DialogContent>
      </Dialog>
    </div>
  );
}
