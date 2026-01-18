"use client";

import { useState, useEffect } from 'react';
import { Dialog, DialogContent, DialogHeader, DialogTitle } from '@/components/ui/dialog';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Textarea } from '@/components/ui/textarea';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { Calendar } from '@/components/ui/calendar';
import { Popover, PopoverContent, PopoverTrigger } from '@/components/ui/popover';
import { CalendarIcon, Clock, MapPin, Video, AlertCircle, CheckCircle, Wifi, Phone } from 'lucide-react';
import { format, addDays, isWeekend, isBefore, startOfDay } from 'date-fns';
import { es } from 'date-fns/locale';
import { requestTour, getTourAvailability, testConnectionQuality } from '@/lib/api/tours';
import { useToast } from '@/components/ui/use-toast';

interface TourRequestModalProps {
  isOpen: boolean;
  onClose: () => void;
  propertyId: string;
  propertyTitle: string;
  propertyAddress: string;
  onSubmit: (tourData: any) => void;
}

export function TourRequestModal({
  isOpen,
  onClose,
  propertyId,
  propertyTitle,
  propertyAddress,
  onSubmit
}: TourRequestModalProps) {
  const [tourType, setTourType] = useState<'presencial' | 'virtual'>('presencial');
  const [selectedDate, setSelectedDate] = useState<Date>();
  const [selectedTime, setSelectedTime] = useState('');
  const [duration, setDuration] = useState('60');
  const [notes, setNotes] = useState('');
  const [phone, setPhone] = useState('');
  const [email, setEmail] = useState('');
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [availableSlots, setAvailableSlots] = useState<string[]>([]);
  const [isLoadingAvailability, setIsLoadingAvailability] = useState(false);
  const { toast } = useToast();

  const allTimeSlots = [
    '09:00', '09:30', '10:00', '10:30', '11:00', '11:30',
    '12:00', '12:30', '13:00', '13:30', '14:00', '14:30',
    '15:00', '15:30', '16:00', '16:30', '17:00', '17:30'
  ];

  // Load availability when date changes
  useEffect(() => {
    if (selectedDate) {
      loadAvailability();
    }
  }, [selectedDate]);

  const loadAvailability = async () => {
    if (!selectedDate) return;
    
    setIsLoadingAvailability(true);
    try {
      // In a real app, you'd get the owner ID from the property data
      const ownerId = 'owner-id'; // This should come from property data
      const dateRange = {
        start: format(selectedDate, 'yyyy-MM-dd'),
        end: format(selectedDate, 'yyyy-MM-dd')
      };
      
      const availability = await getTourAvailability(ownerId, dateRange);
      // For now, we'll simulate some unavailable slots
      const unavailableSlots = ['10:00', '14:00', '16:30'];
      const available = allTimeSlots.filter(slot => !unavailableSlots.includes(slot));
      setAvailableSlots(available);
    } catch (error) {
      console.error('Error loading availability:', error);
      // Fallback to all slots available
      setAvailableSlots(allTimeSlots);
    } finally {
      setIsLoadingAvailability(false);
    }
  };

  const isDateDisabled = (date: Date) => {
    // Disable past dates
    if (isBefore(date, startOfDay(new Date()))) return true;
    
    // Disable dates more than 30 days in the future
    if (isBefore(addDays(new Date(), 30), date)) return true;
    
    // For presencial tours, disable weekends (optional business rule)
    if (tourType === 'presencial' && isWeekend(date)) return true;
    
    return false;
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedDate || !selectedTime) {
      toast({
        title: "Error",
        description: "Por favor selecciona una fecha y hora para el tour",
        variant: "destructive"
      });
      return;
    }

    if (!email && !phone) {
      toast({
        title: "Error", 
        description: "Por favor proporciona al menos un método de contacto",
        variant: "destructive"
      });
      return;
    }

    setIsSubmitting(true);
    
    const scheduledAt = new Date(selectedDate);
    const [hours, minutes] = selectedTime.split(':');
    scheduledAt.setHours(parseInt(hours), parseInt(minutes));

    const tourData = {
      property_id: propertyId,
      tour_type: tourType,
      scheduled_at: scheduledAt.toISOString(),
      duration_minutes: parseInt(duration),
      requester_notes: notes,
      requester_phone: phone,
      requester_email: email
    };

    try {
      await requestTour(tourData);
      toast({
        title: "¡Tour solicitado!",
        description: "Tu solicitud de tour ha sido enviada. El propietario te contactará pronto."
      });
      
      // Reset form
      setSelectedDate(undefined);
      setSelectedTime('');
      setNotes('');
      setPhone('');
      setEmail('');
      
      onClose();
      if (onSubmit) await onSubmit(tourData);
    } catch (error) {
      console.error('Error submitting tour request:', error);
      toast({
        title: "Error",
        description: "No se pudo enviar la solicitud. Por favor intenta de nuevo.",
        variant: "destructive"
      });
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <Dialog open={isOpen} onOpenChange={onClose}>
      <DialogContent className="max-w-md">
        <DialogHeader>
          <DialogTitle>Solicitar Tour</DialogTitle>
        </DialogHeader>

        <div className="mb-4">
          <h4 className="font-medium">{propertyTitle}</h4>
          <p className="text-sm text-gray-600 flex items-center gap-1">
            <MapPin className="w-4 h-4" />
            {propertyAddress}
          </p>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4">
          {/* Tour Type */}
          <div>
            <Label>Tipo de Tour</Label>
            <div className="grid grid-cols-2 gap-2 mt-1">
              <Button
                type="button"
                variant={tourType === 'presencial' ? 'default' : 'outline'}
                onClick={() => setTourType('presencial')}
                className="flex items-center gap-2"
              >
                <MapPin className="w-4 h-4" />
                Presencial
              </Button>
              <Button
                type="button"
                variant={tourType === 'virtual' ? 'default' : 'outline'}
                onClick={() => setTourType('virtual')}
                className="flex items-center gap-2"
              >
                <Video className="w-4 h-4" />
                Virtual
              </Button>
            </div>
          </div>

          {/* Date Selection */}
          <div>
            <Label>Fecha</Label>
            <Popover>
              <PopoverTrigger asChild>
                <Button variant="outline" className="w-full justify-start">
                  <CalendarIcon className="mr-2 h-4 w-4" />
                  {selectedDate ? format(selectedDate, 'PPP', { locale: es }) : 'Seleccionar fecha'}
                </Button>
              </PopoverTrigger>
              <PopoverContent className="w-auto p-0">
                <Calendar
                  mode="single"
                  selected={selectedDate}
                  onSelect={(date) => {
                    setSelectedDate(date);
                    setSelectedTime(''); // Reset time when date changes
                  }}
                  disabled={isDateDisabled}
                  initialFocus
                />
              </PopoverContent>
            </Popover>
          </div>

          {/* Time Selection */}
          <div>
            <Label>Hora</Label>
            {selectedDate && (
              <div className="text-xs text-gray-500 mb-1">
                {isLoadingAvailability ? 'Cargando disponibilidad...' : `${availableSlots.length} horarios disponibles`}
              </div>
            )}
            <Select 
              value={selectedTime} 
              onValueChange={setSelectedTime}
              disabled={!selectedDate || isLoadingAvailability}
            >
              <SelectTrigger>
                <SelectValue placeholder={
                  !selectedDate ? "Primero selecciona una fecha" : 
                  isLoadingAvailability ? "Cargando..." : 
                  "Seleccionar hora"
                } />
              </SelectTrigger>
              <SelectContent>
                {availableSlots.map((time) => (
                  <SelectItem key={time} value={time}>
                    <div className="flex items-center gap-2">
                      <Clock className="w-3 h-3" />
                      {time}
                    </div>
                  </SelectItem>
                ))}
                {selectedDate && availableSlots.length === 0 && !isLoadingAvailability && (
                  <div className="p-2 text-sm text-gray-500 text-center">
                    No hay horarios disponibles para esta fecha
                  </div>
                )}
              </SelectContent>
            </Select>
          </div>

          {/* Duration */}
          <div>
            <Label>Duración</Label>
            <Select value={duration} onValueChange={setDuration}>
              <SelectTrigger>
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="30">30 minutos</SelectItem>
                <SelectItem value="60">1 hora</SelectItem>
                <SelectItem value="90">1.5 horas</SelectItem>
                <SelectItem value="120">2 horas</SelectItem>
              </SelectContent>
            </Select>
          </div>

          {/* Contact Info */}
          <div>
            <Label className="flex items-center gap-1">
              Información de Contacto
              <AlertCircle className="w-3 h-3 text-amber-500" />
            </Label>
            <p className="text-xs text-gray-500 mb-2">
              Proporciona al menos un método de contacto
            </p>
            <div className="grid grid-cols-2 gap-2">
              <div>
                <Label className="text-xs">Teléfono</Label>
                <Input
                  type="tel"
                  value={phone}
                  onChange={(e) => setPhone(e.target.value)}
                  placeholder="+1 809 123 4567"
                />
              </div>
              <div>
                <Label className="text-xs">Email</Label>
                <Input
                  type="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="tu@email.com"
                />
              </div>
            </div>
          </div>

          {/* Notes */}
          <div>
            <Label>Notas (opcional)</Label>
            <Textarea
              value={notes}
              onChange={(e) => setNotes(e.target.value)}
              placeholder="Información adicional sobre el tour..."
              rows={3}
            />
          </div>

          {/* Submit */}
          <div className="flex gap-2 pt-4">
            <Button type="button" variant="outline" onClick={onClose} className="flex-1">
              Cancelar
            </Button>
            <Button 
              type="submit" 
              disabled={!selectedDate || !selectedTime || isSubmitting}
              className="flex-1"
            >
              {isSubmitting ? 'Enviando...' : 'Solicitar Tour'}
            </Button>
          </div>
        </form>
      </DialogContent>
    </Dialog>
  );
}
