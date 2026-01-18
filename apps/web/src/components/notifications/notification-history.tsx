"use client";

import React, { useState, useEffect } from 'react';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Input } from '@/components/ui/input';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { Separator } from '@/components/ui/separator';
import { Alert, AlertDescription } from '@/components/ui/alert';
import { 
  Loader2, 
  Bell, 
  BellOff, 
  Search, 
  Filter, 
  Calendar,
  MessageSquare,
  Home,
  Shield,
  DollarSign,
  Settings,
  Gift,
  Eye,
  EyeOff,
  Trash2,
  RefreshCw
} from 'lucide-react';
import { toast } from 'sonner';
import { formatDistanceToNow } from 'date-fns';
import { es } from 'date-fns/locale';

interface Notification {
  id: string;
  title: string;
  body: string;
  category: string;
  priority: string;
  action_url?: string;
  image_url?: string;
  read_at?: string;
  created_at: string;
}

interface NotificationStats {
  total_notifications: number;
  unread_count: number;
  active_devices: number;
  status_counts: Record<string, number>;
}

const categoryIcons = {
  property_alert: Home,
  tour_reminder: Calendar,
  chat_message: MessageSquare,
  verification_update: Shield,
  price_change: DollarSign,
  system_update: Settings,
  marketing: Gift,
};

const categoryLabels = {
  property_alert: 'Alerta de Propiedad',
  tour_reminder: 'Recordatorio de Tour',
  chat_message: 'Mensaje de Chat',
  verification_update: 'Actualización de Verificación',
  price_change: 'Cambio de Precio',
  system_update: 'Actualización del Sistema',
  marketing: 'Marketing',
};

const priorityColors = {
  low: 'bg-gray-100 text-gray-800',
  normal: 'bg-blue-100 text-blue-800',
  high: 'bg-orange-100 text-orange-800',
  urgent: 'bg-red-100 text-red-800',
};

export function NotificationHistory() {
  const [notifications, setNotifications] = useState<Notification[]>([]);
  const [stats, setStats] = useState<NotificationStats | null>(null);
  const [loading, setLoading] = useState(true);
  const [loadingMore, setLoadingMore] = useState(false);
  const [searchTerm, setSearchTerm] = useState('');
  const [categoryFilter, setCategoryFilter] = useState('all');
  const [unreadOnly, setUnreadOnly] = useState(false);
  const [offset, setOffset] = useState(0);
  const [hasMore, setHasMore] = useState(true);
  const limit = 20;

  useEffect(() => {
    loadNotifications(true);
    loadStats();
  }, [unreadOnly, categoryFilter]);

  useEffect(() => {
    const delayedSearch = setTimeout(() => {
      if (searchTerm !== '') {
        loadNotifications(true);
      }
    }, 500);

    return () => clearTimeout(delayedSearch);
  }, [searchTerm]);

  const loadNotifications = async (reset = false) => {
    const currentOffset = reset ? 0 : offset;
    
    if (reset) {
      setLoading(true);
    } else {
      setLoadingMore(true);
    }

    try {
      const params = new URLSearchParams({
        limit: limit.toString(),
        offset: currentOffset.toString(),
        unread_only: unreadOnly.toString(),
      });

      const response = await fetch(`/api/notifications?${params}`, {
        headers: {
          'Authorization': `Bearer ${localStorage.getItem('token')}`,
        },
      });

      if (response.ok) {
        const data = await response.json();
        
        let filteredNotifications = data.notifications;
        
        // Apply category filter
        if (categoryFilter !== 'all') {
          filteredNotifications = filteredNotifications.filter(
            (n: Notification) => n.category === categoryFilter
          );
        }
        
        // Apply search filter
        if (searchTerm) {
          filteredNotifications = filteredNotifications.filter(
            (n: Notification) => 
              n.title.toLowerCase().includes(searchTerm.toLowerCase()) ||
              n.body.toLowerCase().includes(searchTerm.toLowerCase())
          );
        }

        if (reset) {
          setNotifications(filteredNotifications);
          setOffset(limit);
        } else {
          setNotifications(prev => [...prev, ...filteredNotifications]);
          setOffset(prev => prev + limit);
        }

        setHasMore(data.notifications.length === limit);
      } else {
        toast.error('Error al cargar notificaciones');
      }
    } catch (error) {
      console.error('Error loading notifications:', error);
      toast.error('Error al cargar notificaciones');
    } finally {
      setLoading(false);
      setLoadingMore(false);
    }
  };

  const loadStats = async () => {
    try {
      const response = await fetch('/api/notifications/stats', {
        headers: {
          'Authorization': `Bearer ${localStorage.getItem('token')}`,
        },
      });

      if (response.ok) {
        const data = await response.json();
        setStats(data);
      }
    } catch (error) {
      console.error('Error loading notification stats:', error);
    }
  };

  const markAsRead = async (notificationId: string) => {
    try {
      const response = await fetch(`/api/notifications/${notificationId}/read`, {
        method: 'PATCH',
        headers: {
          'Authorization': `Bearer ${localStorage.getItem('token')}`,
        },
      });

      if (response.ok) {
        setNotifications(prev =>
          prev.map(n =>
            n.id === notificationId
              ? { ...n, read_at: new Date().toISOString() }
              : n
          )
        );
        
        // Update stats
        if (stats) {
          setStats(prev => prev ? { ...prev, unread_count: prev.unread_count - 1 } : null);
        }
      } else {
        toast.error('Error al marcar como leída');
      }
    } catch (error) {
      console.error('Error marking notification as read:', error);
      toast.error('Error al marcar como leída');
    }
  };

  const markAllAsRead = async () => {
    try {
      const response = await fetch('/api/notifications/mark-all-read', {
        method: 'PATCH',
        headers: {
          'Authorization': `Bearer ${localStorage.getItem('token')}`,
        },
      });

      if (response.ok) {
        setNotifications(prev =>
          prev.map(n => ({ ...n, read_at: new Date().toISOString() }))
        );
        
        if (stats) {
          setStats(prev => prev ? { ...prev, unread_count: 0 } : null);
        }
        
        toast.success('Todas las notificaciones marcadas como leídas');
      } else {
        toast.error('Error al marcar todas como leídas');
      }
    } catch (error) {
      console.error('Error marking all notifications as read:', error);
      toast.error('Error al marcar todas como leídas');
    }
  };

  const handleNotificationClick = (notification: Notification) => {
    if (!notification.read_at) {
      markAsRead(notification.id);
    }

    if (notification.action_url) {
      window.open(notification.action_url, '_blank');
    }
  };

  const getCategoryIcon = (category: string) => {
    const IconComponent = categoryIcons[category as keyof typeof categoryIcons] || Bell;
    return <IconComponent className="h-4 w-4" />;
  };

  const formatDate = (dateString: string) => {
    return formatDistanceToNow(new Date(dateString), {
      addSuffix: true,
      locale: es,
    });
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center p-8">
        <Loader2 className="h-8 w-8 animate-spin" />
        <span className="ml-2">Cargando notificaciones...</span>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header with Stats */}
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold">Historial de Notificaciones</h2>
          <p className="text-muted-foreground">
            Gestiona y revisa tus notificaciones
          </p>
        </div>
        
        {stats && stats.unread_count > 0 && (
          <Button onClick={markAllAsRead} variant="outline">
            <EyeOff className="h-4 w-4 mr-2" />
            Marcar todas como leídas
          </Button>
        )}
      </div>

      {/* Stats Cards */}
      {stats && (
        <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
          <Card>
            <CardContent className="p-4">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-sm text-muted-foreground">Total</p>
                  <p className="text-2xl font-bold">{stats.total_notifications}</p>
                </div>
                <Bell className="h-8 w-8 text-muted-foreground" />
              </div>
            </CardContent>
          </Card>

          <Card>
            <CardContent className="p-4">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-sm text-muted-foreground">Sin leer</p>
                  <p className="text-2xl font-bold text-orange-600">{stats.unread_count}</p>
                </div>
                <BellOff className="h-8 w-8 text-orange-600" />
              </div>
            </CardContent>
          </Card>

          <Card>
            <CardContent className="p-4">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-sm text-muted-foreground">Dispositivos</p>
                  <p className="text-2xl font-bold">{stats.active_devices}</p>
                </div>
                <Settings className="h-8 w-8 text-muted-foreground" />
              </div>
            </CardContent>
          </Card>

          <Card>
            <CardContent className="p-4">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-sm text-muted-foreground">Entregadas</p>
                  <p className="text-2xl font-bold text-green-600">
                    {stats.status_counts.delivered || 0}
                  </p>
                </div>
                <Eye className="h-8 w-8 text-green-600" />
              </div>
            </CardContent>
          </Card>
        </div>
      )}

      {/* Filters */}
      <Card>
        <CardContent className="p-4">
          <div className="flex flex-col md:flex-row gap-4">
            <div className="flex-1">
              <div className="relative">
                <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 h-4 w-4 text-muted-foreground" />
                <Input
                  placeholder="Buscar notificaciones..."
                  value={searchTerm}
                  onChange={(e) => setSearchTerm(e.target.value)}
                  className="pl-10"
                />
              </div>
            </div>

            <Select value={categoryFilter} onValueChange={setCategoryFilter}>
              <SelectTrigger className="w-full md:w-48">
                <SelectValue placeholder="Filtrar por categoría" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="all">Todas las categorías</SelectItem>
                {Object.entries(categoryLabels).map(([key, label]) => (
                  <SelectItem key={key} value={key}>
                    {label}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>

            <Button
              variant={unreadOnly ? "default" : "outline"}
              onClick={() => setUnreadOnly(!unreadOnly)}
              className="w-full md:w-auto"
            >
              <Filter className="h-4 w-4 mr-2" />
              {unreadOnly ? 'Todas' : 'Sin leer'}
            </Button>

            <Button
              variant="outline"
              onClick={() => loadNotifications(true)}
              className="w-full md:w-auto"
            >
              <RefreshCw className="h-4 w-4 mr-2" />
              Actualizar
            </Button>
          </div>
        </CardContent>
      </Card>

      {/* Notifications List */}
      <div className="space-y-2">
        {notifications.length === 0 ? (
          <Card>
            <CardContent className="p-8 text-center">
              <BellOff className="h-12 w-12 text-muted-foreground mx-auto mb-4" />
              <h3 className="text-lg font-semibold mb-2">No hay notificaciones</h3>
              <p className="text-muted-foreground">
                {unreadOnly 
                  ? 'No tienes notificaciones sin leer'
                  : 'Aún no has recibido notificaciones'
                }
              </p>
            </CardContent>
          </Card>
        ) : (
          notifications.map((notification) => (
            <Card
              key={notification.id}
              className={`cursor-pointer transition-colors hover:bg-muted/50 ${
                !notification.read_at ? 'border-l-4 border-l-blue-500 bg-blue-50/50' : ''
              }`}
              onClick={() => handleNotificationClick(notification)}
            >
              <CardContent className="p-4">
                <div className="flex items-start gap-3">
                  <div className="flex-shrink-0 mt-1">
                    {getCategoryIcon(notification.category)}
                  </div>
                  
                  <div className="flex-1 min-w-0">
                    <div className="flex items-start justify-between gap-2">
                      <div className="flex-1">
                        <h4 className="font-semibold text-sm mb-1">
                          {notification.title}
                        </h4>
                        <p className="text-sm text-muted-foreground mb-2">
                          {notification.body}
                        </p>
                        
                        <div className="flex items-center gap-2 text-xs text-muted-foreground">
                          <Badge variant="secondary" className="text-xs">
                            {categoryLabels[notification.category as keyof typeof categoryLabels]}
                          </Badge>
                          
                          <Badge 
                            className={`text-xs ${priorityColors[notification.priority as keyof typeof priorityColors]}`}
                          >
                            {notification.priority === 'low' && 'Baja'}
                            {notification.priority === 'normal' && 'Normal'}
                            {notification.priority === 'high' && 'Alta'}
                            {notification.priority === 'urgent' && 'Urgente'}
                          </Badge>
                          
                          <span>{formatDate(notification.created_at)}</span>
                        </div>
                      </div>
                      
                      <div className="flex items-center gap-2">
                        {!notification.read_at && (
                          <div className="w-2 h-2 bg-blue-500 rounded-full" />
                        )}
                        
                        {notification.action_url && (
                          <Button
                            size="sm"
                            variant="ghost"
                            onClick={(e) => {
                              e.stopPropagation();
                              window.open(notification.action_url, '_blank');
                            }}
                          >
                            Ver
                          </Button>
                        )}
                      </div>
                    </div>
                  </div>
                </div>
              </CardContent>
            </Card>
          ))
        )}
      </div>

      {/* Load More */}
      {hasMore && notifications.length > 0 && (
        <div className="flex justify-center">
          <Button
            onClick={() => loadNotifications(false)}
            disabled={loadingMore}
            variant="outline"
          >
            {loadingMore ? (
              <>
                <Loader2 className="h-4 w-4 animate-spin mr-2" />
                Cargando...
              </>
            ) : (
              'Cargar más'
            )}
          </Button>
        </div>
      )}
    </div>
  );
}