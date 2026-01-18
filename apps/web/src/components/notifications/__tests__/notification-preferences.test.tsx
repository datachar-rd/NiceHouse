import React from 'react';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { vi, describe, it, expect, beforeEach, afterEach } from 'vitest';
import { NotificationPreferences } from '../notification-preferences';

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

const mockPreferences = {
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

describe('NotificationPreferences', () => {
  beforeEach(() => {
    mockLocalStorage.getItem.mockReturnValue('mock-token');
    mockFetch.mockClear();
  });

  afterEach(() => {
    vi.clearAllMocks();
  });

  it('renders notification preferences form', async () => {
    mockFetch.mockResolvedValueOnce({
      ok: true,
      json: async () => mockPreferences,
    });

    render(<NotificationPreferences />);

    await waitFor(() => {
      expect(screen.getByText('Preferencias de Notificaciones')).toBeInTheDocument();
    });

    expect(screen.getByText('Canales de Notificación')).toBeInTheDocument();
    expect(screen.getByText('Tipos de Notificaciones')).toBeInTheDocument();
    expect(screen.getByText('Horario de Silencio')).toBeInTheDocument();
    expect(screen.getByText('Límites de Frecuencia')).toBeInTheDocument();
  });

  it('loads preferences on mount', async () => {
    mockFetch.mockResolvedValueOnce({
      ok: true,
      json: async () => mockPreferences,
    });

    render(<NotificationPreferences />);

    await waitFor(() => {
      expect(mockFetch).toHaveBeenCalledWith('/api/notifications/preferences', {
        headers: {
          'Authorization': 'Bearer mock-token',
        },
      });
    });
  });

  it('displays loading state initially', () => {
    mockFetch.mockImplementation(() => new Promise(() => {})); // Never resolves

    render(<NotificationPreferences />);

    expect(screen.getByText('Cargando preferencias...')).toBeInTheDocument();
  });

  it('toggles notification channels', async () => {
    mockFetch.mockResolvedValueOnce({
      ok: true,
      json: async () => mockPreferences,
    });

    render(<NotificationPreferences />);

    await waitFor(() => {
      expect(screen.getByLabelText('Notificaciones Push')).toBeInTheDocument();
    });

    const pushSwitch = screen.getByLabelText('Notificaciones Push');
    expect(pushSwitch).toBeChecked();

    fireEvent.click(pushSwitch);
    expect(pushSwitch).not.toBeChecked();

    // Should show save button when changes are made
    await waitFor(() => {
      expect(screen.getByText('Guardar Cambios')).toBeInTheDocument();
    });
  });

  it('toggles notification categories', async () => {
    mockFetch.mockResolvedValueOnce({
      ok: true,
      json: async () => mockPreferences,
    });

    render(<NotificationPreferences />);

    await waitFor(() => {
      expect(screen.getByLabelText('Alertas de Propiedades')).toBeInTheDocument();
    });

    const propertyAlertsSwitch = screen.getByLabelText('Alertas de Propiedades');
    expect(propertyAlertsSwitch).toBeChecked();

    fireEvent.click(propertyAlertsSwitch);
    expect(propertyAlertsSwitch).not.toBeChecked();
  });

  it('shows WhatsApp warning when enabled', async () => {
    const preferencesWithWhatsApp = {
      ...mockPreferences,
      whatsapp_enabled: true,
    };

    mockFetch.mockResolvedValueOnce({
      ok: true,
      json: async () => preferencesWithWhatsApp,
    });

    render(<NotificationPreferences />);

    await waitFor(() => {
      expect(screen.getByText(/Para recibir notificaciones por WhatsApp/)).toBeInTheDocument();
    });
  });

  it('updates frequency limits', async () => {
    mockFetch.mockResolvedValueOnce({
      ok: true,
      json: async () => mockPreferences,
    });

    render(<NotificationPreferences />);

    await waitFor(() => {
      expect(screen.getByDisplayValue('50')).toBeInTheDocument();
    });

    const dailyLimitInput = screen.getByDisplayValue('50');
    fireEvent.change(dailyLimitInput, { target: { value: '75' } });

    expect(dailyLimitInput).toHaveValue('75');
  });

  it('saves preferences when save button is clicked', async () => {
    mockFetch
      .mockResolvedValueOnce({
        ok: true,
        json: async () => mockPreferences,
      })
      .mockResolvedValueOnce({
        ok: true,
        json: async () => ({ success: true }),
      });

    render(<NotificationPreferences />);

    await waitFor(() => {
      expect(screen.getByLabelText('Notificaciones Push')).toBeInTheDocument();
    });

    // Make a change
    const pushSwitch = screen.getByLabelText('Notificaciones Push');
    fireEvent.click(pushSwitch);

    // Wait for save button to appear
    await waitFor(() => {
      expect(screen.getByText('Guardar Cambios')).toBeInTheDocument();
    });

    // Click save
    const saveButton = screen.getByText('Guardar Cambios');
    fireEvent.click(saveButton);

    await waitFor(() => {
      expect(mockFetch).toHaveBeenCalledWith('/api/notifications/preferences', {
        method: 'PATCH',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': 'Bearer mock-token',
        },
        body: expect.stringContaining('"push_enabled":false'),
      });
    });
  });

  it('handles save error gracefully', async () => {
    const { toast } = await import('sonner');

    mockFetch
      .mockResolvedValueOnce({
        ok: true,
        json: async () => mockPreferences,
      })
      .mockResolvedValueOnce({
        ok: false,
        status: 500,
      });

    render(<NotificationPreferences />);

    await waitFor(() => {
      expect(screen.getByLabelText('Notificaciones Push')).toBeInTheDocument();
    });

    // Make a change
    const pushSwitch = screen.getByLabelText('Notificaciones Push');
    fireEvent.click(pushSwitch);

    // Wait for save button and click it
    await waitFor(() => {
      expect(screen.getByText('Guardar Cambios')).toBeInTheDocument();
    });

    const saveButton = screen.getByText('Guardar Cambios');
    fireEvent.click(saveButton);

    await waitFor(() => {
      expect(toast.error).toHaveBeenCalledWith('Error al guardar preferencias');
    });
  });

  it('validates time format for quiet hours', async () => {
    mockFetch.mockResolvedValueOnce({
      ok: true,
      json: async () => mockPreferences,
    });

    render(<NotificationPreferences />);

    await waitFor(() => {
      expect(screen.getByText('Horario de Silencio')).toBeInTheDocument();
    });

    // The time selectors should be present
    expect(screen.getByText('Hora de Inicio')).toBeInTheDocument();
    expect(screen.getByText('Hora de Fin')).toBeInTheDocument();
  });

  it('shows quiet hours warning when configured', async () => {
    const preferencesWithQuietHours = {
      ...mockPreferences,
      quiet_hours_start: '22:00',
      quiet_hours_end: '08:00',
    };

    mockFetch.mockResolvedValueOnce({
      ok: true,
      json: async () => preferencesWithQuietHours,
    });

    render(<NotificationPreferences />);

    await waitFor(() => {
      expect(screen.getByText(/Durante el horario de silencio/)).toBeInTheDocument();
    });
  });

  it('validates frequency limit ranges', async () => {
    mockFetch.mockResolvedValueOnce({
      ok: true,
      json: async () => mockPreferences,
    });

    render(<NotificationPreferences />);

    await waitFor(() => {
      expect(screen.getByDisplayValue('50')).toBeInTheDocument();
    });

    const dailyLimitInput = screen.getByDisplayValue('50');
    
    // Test minimum value
    fireEvent.change(dailyLimitInput, { target: { value: '0' } });
    expect(dailyLimitInput).toHaveAttribute('min', '1');

    // Test maximum value
    fireEvent.change(dailyLimitInput, { target: { value: '250' } });
    expect(dailyLimitInput).toHaveAttribute('max', '200');
  });

  it('shows marketing as optional', async () => {
    mockFetch.mockResolvedValueOnce({
      ok: true,
      json: async () => mockPreferences,
    });

    render(<NotificationPreferences />);

    await waitFor(() => {
      expect(screen.getByText('Marketing')).toBeInTheDocument();
    });

    expect(screen.getByText('Opcional')).toBeInTheDocument();
  });

  it('handles network error gracefully', async () => {
    const { toast } = await import('sonner');

    mockFetch.mockRejectedValueOnce(new Error('Network error'));

    render(<NotificationPreferences />);

    await waitFor(() => {
      expect(toast.error).toHaveBeenCalledWith('Error al cargar preferencias');
    });
  });

  it('disables save button while saving', async () => {
    mockFetch
      .mockResolvedValueOnce({
        ok: true,
        json: async () => mockPreferences,
      })
      .mockImplementation(() => new Promise(() => {})); // Never resolves

    render(<NotificationPreferences />);

    await waitFor(() => {
      expect(screen.getByLabelText('Notificaciones Push')).toBeInTheDocument();
    });

    // Make a change
    const pushSwitch = screen.getByLabelText('Notificaciones Push');
    fireEvent.click(pushSwitch);

    // Wait for save button and click it
    await waitFor(() => {
      expect(screen.getByText('Guardar Cambios')).toBeInTheDocument();
    });

    const saveButton = screen.getByText('Guardar Cambios');
    fireEvent.click(saveButton);

    // Should show saving state
    await waitFor(() => {
      expect(screen.getByText('Guardando...')).toBeInTheDocument();
    });

    const savingButton = screen.getByText('Guardando...');
    expect(savingButton).toBeDisabled();
  });
});