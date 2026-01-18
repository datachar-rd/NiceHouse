import React from 'react';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { vi, describe, it, expect, beforeEach, afterEach } from 'vitest';
import { NotificationHistory } from '../notification-history';

// Mock fetch
const mockFetch = vi.fn();
global.fetch = mockFetch;

// Mock localStorage
const mockLocalStorage = {
  getItem: vi.fn(),
  setItem: vi.fn(),
  removeItem: vi.fn(),
  clear: vi.fn(),
};
Object.defineProperty(window, 'localStorage', {
  value: mockLocalStorage,
});

// Mock toast
vi.mock('sonner', () => ({
  toast: {
    success: vi.fn(),
    error: vi.fn(),
  },
}));

// Mock date-fns
vi.mock('date-fns', () => ({
  formatDistanceToNow: vi.fn(() => 'hace 2 horas'),
}));

vi.mock('date-fns/locale', () => ({
  es: {},
}));

const mockNotifications = [
  {
    id: '1',
    title: 'Nueva propiedad disponible',
    body: 'Se ha encontrado una nueva propiedad que coincide con tus criterios de búsqueda.',
    category: 'property_alert',
    priority: 'normal',
    action_url: '/properties/123',
    image_url: null,
    read_at: null,
    created_at: '2024-01-15T10:00:00Z',
  },
  {
    id: '2',
    title: 'Recordatorio de tour',
    body: 'Tu tour está programado para mañana a las 2:00 PM.',
    category: 'tour_reminder',
    priority: 'high',
    action_url: '/tours/456',
    image_url: null,
    read_at: '2024-01-15T11:00:00Z',
    created_at: '2024-01-14T15:00:00Z',
  },
];

const mockStats = {
  total_notifications: 25,
  unread_count: 3,
  active_devices: 2,
  status_counts: {
    delivered: 20,
    pending: 3,
    failed: 2,
  },
};

describe('NotificationHistory', () => {
  beforeEach(() => {
    mockLocalStorage.getItem.mockReturnValue('mock-token');
    mockFetch.mockClear();
  });

  afterEach(() => {
    vi.clearAllMocks();
  });

  it('renders notification history interface', async () => {
    mockFetch
      .mockResolvedValueOnce({
        ok: true,
        json: async () => ({
          notifications: mockNotifications,
          total: 2,
          limit: 20,
          offset: 0,
          unread_count: 1,
        }),
      })
      .mockResolvedValueOnce({
        ok: true,
        json: async () => mockStats,
      });

    render(<NotificationHistory />);

    await waitFor(() => {
      expect(screen.getByText('Historial de Notificaciones')).toBeInTheDocument();
    });

    expect(screen.getByText('Gestiona y revisa tus notificaciones')).toBeInTheDocument();
  });

  it('loads notifications and stats on mount', async () => {
    mockFetch
      .mockResolvedValueOnce({
        ok: true,
        json: async () => ({
          notifications: mockNotifications,
          total: 2,
          limit: 20,
          offset: 0,
          unread_count: 1,
        }),
      })
      .mockResolvedValueOnce({
        ok: true,
        json: async () => mockStats,
      });

    render(<NotificationHistory />);

    await waitFor(() => {
      expect(mockFetch).toHaveBeenCalledWith(
        expect.stringContaining('/api/notifications'),
        expect.objectContaining({
          headers: {
            'Authorization': 'Bearer mock-token',
          },
        })
      );
    });

    await waitFor(() => {
      expect(mockFetch).toHaveBeenCalledWith('/api/notifications/stats', {
        headers: {
          'Authorization': 'Bearer mock-token',
        },
      });
    });
  });

  it('displays loading state initially', () => {
    mockFetch.mockImplementation(() => new Promise(() => {})); // Never resolves

    render(<NotificationHistory />);

    expect(screen.getByText('Cargando notificaciones...')).toBeInTheDocument();
  });

  it('displays notification stats cards', async () => {
    mockFetch
      .mockResolvedValueOnce({
        ok: true,
        json: async () => ({
          notifications: mockNotifications,
          total: 2,
          limit: 20,
          offset: 0,
          unread_count: 1,
        }),
      })
      .mockResolvedValueOnce({
        ok: true,
        json: async () => mockStats,
      });

    render(<NotificationHistory />);

    await waitFor(() => {
      expect(screen.getByText('25')).toBeInTheDocument(); // Total
      expect(screen.getByText('3')).toBeInTheDocument(); // Unread
      expect(screen.getByText('2')).toBeInTheDocument(); // Devices
      expect(screen.getByText('20')).toBeInTheDocument(); // Delivered
    });

    expect(screen.getByText('Total')).toBeInTheDocument();
    expect(screen.getByText('Sin leer')).toBeInTheDocument();
    expect(screen.getByText('Dispositivos')).toBeInTheDocument();
    expect(screen.getByText('Entregadas')).toBeInTheDocument();
  });

  it('displays notifications list', async () => {
    mockFetch
      .mockResolvedValueOnce({
        ok: true,
        json: async () => ({
          notifications: mockNotifications,
          total: 2,
          limit: 20,
          offset: 0,
          unread_count: 1,
        }),
      })
      .mockResolvedValueOnce({
        ok: true,
        json: async () => mockStats,
      });

    render(<NotificationHistory />);

    await waitFor(() => {
      expect(screen.getByText('Nueva propiedad disponible')).toBeInTheDocument();
      expect(screen.getByText('Recordatorio de tour')).toBeInTheDocument();
    });

    expect(screen.getByText('Se ha encontrado una nueva propiedad')).toBeInTheDocument();
    expect(screen.getByText('Tu tour está programado para mañana')).toBeInTheDocument();
  });

  it('shows unread indicator for unread notifications', async () => {
    mockFetch
      .mockResolvedValueOnce({
        ok: true,
        json: async () => ({
          notifications: mockNotifications,
          total: 2,
          limit: 20,
          offset: 0,
          unread_count: 1,
        }),
      })
      .mockResolvedValueOnce({
        ok: true,
        json: async () => mockStats,
      });

    render(<NotificationHistory />);

    await waitFor(() => {
      expect(screen.getByText('Nueva propiedad disponible')).toBeInTheDocument();
    });

    // First notification is unread, should have blue border styling
    const unreadNotification = screen.getByText('Nueva propiedad disponible').closest('.border-l-blue-500');
    expect(unreadNotification).toBeInTheDocument();
  });

  it('filters notifications by search term', async () => {
    mockFetch
      .mockResolvedValueOnce({
        ok: true,
        json: async () => ({
          notifications: mockNotifications,
          total: 2,
          limit: 20,
          offset: 0,
          unread_count: 1,
        }),
      })
      .mockResolvedValueOnce({
        ok: true,
        json: async () => mockStats,
      });

    render(<NotificationHistory />);

    await waitFor(() => {
      expect(screen.getByPlaceholderText('Buscar notificaciones...')).toBeInTheDocument();
    });

    const searchInput = screen.getByPlaceholderText('Buscar notificaciones...');
    fireEvent.change(searchInput, { target: { value: 'tour' } });

    // Should trigger a new API call after debounce
    await waitFor(() => {
      expect(mockFetch).toHaveBeenCalledTimes(3); // Initial load + stats + search
    }, { timeout: 1000 });
  });

  it('filters notifications by category', async () => {
    mockFetch
      .mockResolvedValueOnce({
        ok: true,
        json: async () => ({
          notifications: mockNotifications,
          total: 2,
          limit: 20,
          offset: 0,
          unread_count: 1,
        }),
      })
      .mockResolvedValueOnce({
        ok: true,
        json: async () => mockStats,
      })
      .mockResolvedValueOnce({
        ok: true,
        json: async () => ({
          notifications: [mockNotifications[0]],
          total: 1,
          limit: 20,
          offset: 0,
          unread_count: 1,
        }),
      });

    render(<NotificationHistory />);

    await waitFor(() => {
      expect(screen.getByText('Filtrar por categoría')).toBeInTheDocument();
    });

    // Click on category filter
    const categorySelect = screen.getByText('Filtrar por categoría');
    fireEvent.click(categorySelect);

    // Should show category options
    await waitFor(() => {
      expect(screen.getByText('Alerta de Propiedad')).toBeInTheDocument();
    });

    fireEvent.click(screen.getByText('Alerta de Propiedad'));

    // Should trigger new API call
    await waitFor(() => {
      expect(mockFetch).toHaveBeenCalledTimes(3);
    });
  });

  it('toggles unread only filter', async () => {
    mockFetch
      .mockResolvedValueOnce({
        ok: true,
        json: async () => ({
          notifications: mockNotifications,
          total: 2,
          limit: 20,
          offset: 0,
          unread_count: 1,
        }),
      })
      .mockResolvedValueOnce({
        ok: true,
        json: async () => mockStats,
      })
      .mockResolvedValueOnce({
        ok: true,
        json: async () => ({
          notifications: [mockNotifications[0]],
          total: 1,
          limit: 20,
          offset: 0,
          unread_count: 1,
        }),
      });

    render(<NotificationHistory />);

    await waitFor(() => {
      expect(screen.getByText('Sin leer')).toBeInTheDocument();
    });

    const unreadButton = screen.getByText('Sin leer');
    fireEvent.click(unreadButton);

    // Should trigger new API call with unread_only=true
    await waitFor(() => {
      expect(mockFetch).toHaveBeenCalledWith(
        expect.stringContaining('unread_only=true'),
        expect.any(Object)
      );
    });
  });

  it('marks notification as read when clicked', async () => {
    mockFetch
      .mockResolvedValueOnce({
        ok: true,
        json: async () => ({
          notifications: mockNotifications,
          total: 2,
          limit: 20,
          offset: 0,
          unread_count: 1,
        }),
      })
      .mockResolvedValueOnce({
        ok: true,
        json: async () => mockStats,
      })
      .mockResolvedValueOnce({
        ok: true,
        json: async () => ({ success: true }),
      });

    render(<NotificationHistory />);

    await waitFor(() => {
      expect(screen.getByText('Nueva propiedad disponible')).toBeInTheDocument();
    });

    const unreadNotification = screen.getByText('Nueva propiedad disponible');
    fireEvent.click(unreadNotification);

    await waitFor(() => {
      expect(mockFetch).toHaveBeenCalledWith('/api/notifications/1/read', {
        method: 'PATCH',
        headers: {
          'Authorization': 'Bearer mock-token',
        },
      });
    });
  });

  it('marks all notifications as read', async () => {
    mockFetch
      .mockResolvedValueOnce({
        ok: true,
        json: async () => ({
          notifications: mockNotifications,
          total: 2,
          limit: 20,
          offset: 0,
          unread_count: 1,
        }),
      })
      .mockResolvedValueOnce({
        ok: true,
        json: async () => mockStats,
      })
      .mockResolvedValueOnce({
        ok: true,
        json: async () => ({ success: true }),
      });

    render(<NotificationHistory />);

    await waitFor(() => {
      expect(screen.getByText('Marcar todas como leídas')).toBeInTheDocument();
    });

    const markAllButton = screen.getByText('Marcar todas como leídas');
    fireEvent.click(markAllButton);

    await waitFor(() => {
      expect(mockFetch).toHaveBeenCalledWith('/api/notifications/mark-all-read', {
        method: 'PATCH',
        headers: {
          'Authorization': 'Bearer mock-token',
        },
      });
    });
  });

  it('shows empty state when no notifications', async () => {
    mockFetch
      .mockResolvedValueOnce({
        ok: true,
        json: async () => ({
          notifications: [],
          total: 0,
          limit: 20,
          offset: 0,
          unread_count: 0,
        }),
      })
      .mockResolvedValueOnce({
        ok: true,
        json: async () => ({ ...mockStats, total_notifications: 0, unread_count: 0 }),
      });

    render(<NotificationHistory />);

    await waitFor(() => {
      expect(screen.getByText('No hay notificaciones')).toBeInTheDocument();
    });

    expect(screen.getByText('Aún no has recibido notificaciones')).toBeInTheDocument();
  });

  it('shows load more button when there are more notifications', async () => {
    mockFetch
      .mockResolvedValueOnce({
        ok: true,
        json: async () => ({
          notifications: mockNotifications,
          total: 25,
          limit: 20,
          offset: 0,
          unread_count: 1,
        }),
      })
      .mockResolvedValueOnce({
        ok: true,
        json: async () => mockStats,
      });

    render(<NotificationHistory />);

    await waitFor(() => {
      expect(screen.getByText('Cargar más')).toBeInTheDocument();
    });
  });

  it('refreshes notifications when refresh button is clicked', async () => {
    mockFetch
      .mockResolvedValueOnce({
        ok: true,
        json: async () => ({
          notifications: mockNotifications,
          total: 2,
          limit: 20,
          offset: 0,
          unread_count: 1,
        }),
      })
      .mockResolvedValueOnce({
        ok: true,
        json: async () => mockStats,
      })
      .mockResolvedValueOnce({
        ok: true,
        json: async () => ({
          notifications: mockNotifications,
          total: 2,
          limit: 20,
          offset: 0,
          unread_count: 1,
        }),
      });

    render(<NotificationHistory />);

    await waitFor(() => {
      expect(screen.getByText('Actualizar')).toBeInTheDocument();
    });

    const refreshButton = screen.getByText('Actualizar');
    fireEvent.click(refreshButton);

    await waitFor(() => {
      expect(mockFetch).toHaveBeenCalledTimes(3); // Initial load + stats + refresh
    });
  });

  it('handles API errors gracefully', async () => {
    const { toast } = await import('sonner');

    mockFetch.mockRejectedValueOnce(new Error('Network error'));

    render(<NotificationHistory />);

    await waitFor(() => {
      expect(toast.error).toHaveBeenCalledWith('Error al cargar notificaciones');
    });
  });
});