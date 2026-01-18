import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../providers/notification_preferences_provider.dart';
import '../../widgets/loading_overlay.dart';
import '../../../core/utils/app_logger.dart';

class NotificationPreferencesScreen extends StatefulWidget {
  const NotificationPreferencesScreen({Key? key}) : super(key: key);

  @override
  State<NotificationPreferencesScreen> createState() =>
      _NotificationPreferencesScreenState();
}

class _NotificationPreferencesScreenState
    extends State<NotificationPreferencesScreen> {
  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) {
      context.read<NotificationPreferencesProvider>().loadPreferences();
    });
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Preferencias de Notificaciones'),
        elevation: 0,
      ),
      body: Consumer<NotificationPreferencesProvider>(
        builder: (context, provider, child) {
          if (provider.isLoading) {
            return const LoadingOverlay(message: 'Cargando preferencias...');
          }

          return SingleChildScrollView(
            padding: const EdgeInsets.all(16),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                // Header
                Card(
                  child: Padding(
                    padding: const EdgeInsets.all(16),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Row(
                          children: [
                            Icon(
                              Icons.notifications,
                              color: Theme.of(context).primaryColor,
                            ),
                            const SizedBox(width: 8),
                            const Text(
                              'Configuración de Notificaciones',
                              style: TextStyle(
                                fontSize: 18,
                                fontWeight: FontWeight.bold,
                              ),
                            ),
                          ],
                        ),
                        const SizedBox(height: 8),
                        Text(
                          'Configura cómo y cuándo quieres recibir notificaciones',
                          style: TextStyle(
                            color: Colors.grey[600],
                            fontSize: 14,
                          ),
                        ),
                      ],
                    ),
                  ),
                ),

                const SizedBox(height: 16),

                // Notification Channels
                _buildChannelsSection(context, provider),

                const SizedBox(height: 16),

                // Notification Categories
                _buildCategoriesSection(context, provider),

                const SizedBox(height: 16),

                // Quiet Hours
                _buildQuietHoursSection(context, provider),

                const SizedBox(height: 16),

                // Frequency Limits
                _buildFrequencySection(context, provider),

                const SizedBox(height: 24),

                // Save Button
                if (provider.hasChanges)
                  SizedBox(
                    width: double.infinity,
                    child: ElevatedButton(
                      onPressed: provider.isSaving
                          ? null
                          : () => _savePreferences(context, provider),
                      child: provider.isSaving
                          ? const Row(
                              mainAxisAlignment: MainAxisAlignment.center,
                              children: [
                                SizedBox(
                                  width: 16,
                                  height: 16,
                                  child: CircularProgressIndicator(
                                    strokeWidth: 2,
                                  ),
                                ),
                                SizedBox(width: 8),
                                Text('Guardando...'),
                              ],
                            )
                          : const Text('Guardar Cambios'),
                    ),
                  ),
              ],
            ),
          );
        },
      ),
    );
  }

  Widget _buildChannelsSection(
    BuildContext context,
    NotificationPreferencesProvider provider,
  ) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Icon(
                  Icons.send,
                  color: Theme.of(context).primaryColor,
                  size: 20,
                ),
                const SizedBox(width: 8),
                const Text(
                  'Canales de Notificación',
                  style: TextStyle(fontSize: 16, fontWeight: FontWeight.bold),
                ),
              ],
            ),
            const SizedBox(height: 8),
            Text(
              'Elige cómo quieres recibir las notificaciones',
              style: TextStyle(color: Colors.grey[600], fontSize: 14),
            ),
            const SizedBox(height: 16),

            _buildSwitchTile(
              context,
              title: 'Notificaciones Push',
              subtitle: 'Notificaciones en tu dispositivo móvil',
              icon: Icons.smartphone,
              value: provider.preferences.pushEnabled,
              onChanged: (value) =>
                  provider.updatePreference('pushEnabled', value),
            ),

            _buildSwitchTile(
              context,
              title: 'Email',
              subtitle: 'Notificaciones por correo electrónico',
              icon: Icons.email,
              value: provider.preferences.emailEnabled,
              onChanged: (value) =>
                  provider.updatePreference('emailEnabled', value),
            ),

            _buildSwitchTile(
              context,
              title: 'WhatsApp',
              subtitle: 'Notificaciones por WhatsApp Business',
              icon: Icons.message,
              value: provider.preferences.whatsappEnabled,
              onChanged: (value) =>
                  provider.updatePreference('whatsappEnabled', value),
            ),

            _buildSwitchTile(
              context,
              title: 'En la App',
              subtitle: 'Notificaciones dentro de la aplicación',
              icon: Icons.notifications,
              value: provider.preferences.inAppEnabled,
              onChanged: (value) =>
                  provider.updatePreference('inAppEnabled', value),
            ),

            if (provider.preferences.whatsappEnabled)
              Container(
                margin: const EdgeInsets.only(top: 8),
                padding: const EdgeInsets.all(12),
                decoration: BoxDecoration(
                  color: Colors.blue[50],
                  borderRadius: BorderRadius.circular(8),
                  border: Border.all(color: Colors.blue[200]!),
                ),
                child: Row(
                  children: [
                    Icon(Icons.info, color: Colors.blue[600], size: 16),
                    const SizedBox(width: 8),
                    Expanded(
                      child: Text(
                        'Para recibir notificaciones por WhatsApp, asegúrate de tener tu número configurado en tu perfil.',
                        style: TextStyle(color: Colors.blue[700], fontSize: 12),
                      ),
                    ),
                  ],
                ),
              ),
          ],
        ),
      ),
    );
  }

  Widget _buildCategoriesSection(
    BuildContext context,
    NotificationPreferencesProvider provider,
  ) {
    final categories = [
      {
        'key': 'propertyAlerts',
        'title': 'Alertas de Propiedades',
        'subtitle': 'Nuevas propiedades que coinciden con tus búsquedas',
        'icon': Icons.home,
        'value': provider.preferences.propertyAlerts,
      },
      {
        'key': 'tourReminders',
        'title': 'Recordatorios de Tours',
        'subtitle': 'Recordatorios de tours programados y confirmaciones',
        'icon': Icons.calendar_today,
        'value': provider.preferences.tourReminders,
      },
      {
        'key': 'chatMessages',
        'title': 'Mensajes de Chat',
        'subtitle': 'Mensajes nuevos de propietarios y agentes',
        'icon': Icons.chat,
        'value': provider.preferences.chatMessages,
      },
      {
        'key': 'verificationUpdates',
        'title': 'Actualizaciones de Verificación',
        'subtitle': 'Actualizaciones sobre el estado de tu verificación',
        'icon': Icons.verified_user,
        'value': provider.preferences.verificationUpdates,
      },
      {
        'key': 'priceChanges',
        'title': 'Cambios de Precio',
        'subtitle': 'Cambios de precio en propiedades favoritas',
        'icon': Icons.attach_money,
        'value': provider.preferences.priceChanges,
      },
      {
        'key': 'systemUpdates',
        'title': 'Actualizaciones del Sistema',
        'subtitle': 'Actualizaciones importantes del sistema',
        'icon': Icons.system_update,
        'value': provider.preferences.systemUpdates,
      },
      {
        'key': 'marketing',
        'title': 'Marketing',
        'subtitle': 'Ofertas especiales y contenido promocional',
        'icon': Icons.local_offer,
        'value': provider.preferences.marketing,
        'optional': true,
      },
    ];

    return Card(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Icon(
                  Icons.category,
                  color: Theme.of(context).primaryColor,
                  size: 20,
                ),
                const SizedBox(width: 8),
                const Text(
                  'Tipos de Notificaciones',
                  style: TextStyle(fontSize: 16, fontWeight: FontWeight.bold),
                ),
              ],
            ),
            const SizedBox(height: 8),
            Text(
              'Controla qué tipos de notificaciones quieres recibir',
              style: TextStyle(color: Colors.grey[600], fontSize: 14),
            ),
            const SizedBox(height: 16),

            ...categories.map(
              (category) => _buildSwitchTile(
                context,
                title: category['title'] as String,
                subtitle: category['subtitle'] as String,
                icon: category['icon'] as IconData,
                value: category['value'] as bool,
                onChanged: (value) =>
                    provider.updatePreference(category['key'] as String, value),
                optional: category['optional'] as bool? ?? false,
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildQuietHoursSection(
    BuildContext context,
    NotificationPreferencesProvider provider,
  ) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Icon(
                  Icons.bedtime,
                  color: Theme.of(context).primaryColor,
                  size: 20,
                ),
                const SizedBox(width: 8),
                const Text(
                  'Horario de Silencio',
                  style: TextStyle(fontSize: 16, fontWeight: FontWeight.bold),
                ),
              ],
            ),
            const SizedBox(height: 8),
            Text(
              'Define un horario en el que no quieres recibir notificaciones (excepto urgentes)',
              style: TextStyle(color: Colors.grey[600], fontSize: 14),
            ),
            const SizedBox(height: 16),

            Row(
              children: [
                Expanded(
                  child: _buildTimeSelector(
                    context,
                    'Hora de Inicio',
                    provider.preferences.quietHoursStart,
                    (time) =>
                        provider.updatePreference('quietHoursStart', time),
                  ),
                ),
                const SizedBox(width: 16),
                Expanded(
                  child: _buildTimeSelector(
                    context,
                    'Hora de Fin',
                    provider.preferences.quietHoursEnd,
                    (time) => provider.updatePreference('quietHoursEnd', time),
                    enabled: provider.preferences.quietHoursStart != null,
                  ),
                ),
              ],
            ),

            const SizedBox(height: 16),

            _buildTimezoneSelector(context, provider),

            if (provider.preferences.quietHoursStart != null &&
                provider.preferences.quietHoursEnd != null)
              Container(
                margin: const EdgeInsets.only(top: 16),
                padding: const EdgeInsets.all(12),
                decoration: BoxDecoration(
                  color: Colors.orange[50],
                  borderRadius: BorderRadius.circular(8),
                  border: Border.all(color: Colors.orange[200]!),
                ),
                child: Row(
                  children: [
                    Icon(Icons.info, color: Colors.orange[600], size: 16),
                    const SizedBox(width: 8),
                    Expanded(
                      child: Text(
                        'Durante el horario de silencio solo recibirás notificaciones marcadas como urgentes.',
                        style: TextStyle(
                          color: Colors.orange[700],
                          fontSize: 12,
                        ),
                      ),
                    ),
                  ],
                ),
              ),
          ],
        ),
      ),
    );
  }

  Widget _buildFrequencySection(
    BuildContext context,
    NotificationPreferencesProvider provider,
  ) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Icon(
                  Icons.speed,
                  color: Theme.of(context).primaryColor,
                  size: 20,
                ),
                const SizedBox(width: 8),
                const Text(
                  'Límites de Frecuencia',
                  style: TextStyle(fontSize: 16, fontWeight: FontWeight.bold),
                ),
              ],
            ),
            const SizedBox(height: 8),
            Text(
              'Controla la cantidad máxima de notificaciones que puedes recibir',
              style: TextStyle(color: Colors.grey[600], fontSize: 14),
            ),
            const SizedBox(height: 16),

            Row(
              children: [
                Expanded(
                  child: _buildNumberField(
                    context,
                    'Máximo por día',
                    'Entre 1 y 200 notificaciones',
                    provider.preferences.maxDailyNotifications,
                    1,
                    200,
                    (value) => provider.updatePreference(
                      'maxDailyNotifications',
                      value,
                    ),
                  ),
                ),
                const SizedBox(width: 16),
                Expanded(
                  child: _buildNumberField(
                    context,
                    'Máximo por hora',
                    'Entre 1 y 50 notificaciones',
                    provider.preferences.maxHourlyNotifications,
                    1,
                    50,
                    (value) => provider.updatePreference(
                      'maxHourlyNotifications',
                      value,
                    ),
                  ),
                ),
              ],
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildSwitchTile(
    BuildContext context, {
    required String title,
    required String subtitle,
    required IconData icon,
    required bool value,
    required ValueChanged<bool> onChanged,
    bool optional = false,
  }) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 4),
      child: Row(
        children: [
          Icon(icon, size: 20, color: Colors.grey[600]),
          const SizedBox(width: 12),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  children: [
                    Text(
                      title,
                      style: const TextStyle(
                        fontSize: 14,
                        fontWeight: FontWeight.w500,
                      ),
                    ),
                    if (optional) ...[
                      const SizedBox(width: 8),
                      Container(
                        padding: const EdgeInsets.symmetric(
                          horizontal: 6,
                          vertical: 2,
                        ),
                        decoration: BoxDecoration(
                          color: Colors.grey[200],
                          borderRadius: BorderRadius.circular(10),
                        ),
                        child: const Text(
                          'Opcional',
                          style: TextStyle(fontSize: 10, color: Colors.grey),
                        ),
                      ),
                    ],
                  ],
                ),
                Text(
                  subtitle,
                  style: TextStyle(fontSize: 12, color: Colors.grey[600]),
                ),
              ],
            ),
          ),
          Switch(value: value, onChanged: onChanged),
        ],
      ),
    );
  }

  Widget _buildTimeSelector(
    BuildContext context,
    String label,
    String? value,
    ValueChanged<String?> onChanged, {
    bool enabled = true,
  }) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          label,
          style: const TextStyle(fontSize: 14, fontWeight: FontWeight.w500),
        ),
        const SizedBox(height: 8),
        InkWell(
          onTap: enabled ? () => _selectTime(context, value, onChanged) : null,
          child: Container(
            padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 16),
            decoration: BoxDecoration(
              border: Border.all(
                color: enabled ? Colors.grey[300]! : Colors.grey[200]!,
              ),
              borderRadius: BorderRadius.circular(8),
              color: enabled ? null : Colors.grey[50],
            ),
            child: Row(
              children: [
                Icon(
                  Icons.access_time,
                  size: 16,
                  color: enabled ? Colors.grey[600] : Colors.grey[400],
                ),
                const SizedBox(width: 8),
                Text(
                  value != null ? _formatTime(value) : 'Seleccionar',
                  style: TextStyle(
                    fontSize: 14,
                    color: enabled ? Colors.black87 : Colors.grey[400],
                  ),
                ),
              ],
            ),
          ),
        ),
      ],
    );
  }

  Widget _buildTimezoneSelector(
    BuildContext context,
    NotificationPreferencesProvider provider,
  ) {
    final timezones = [
      {'value': 'America/Santo_Domingo', 'label': 'Santo Domingo (GMT-4)'},
      {'value': 'America/New_York', 'label': 'New York (GMT-5)'},
      {'value': 'America/Los_Angeles', 'label': 'Los Angeles (GMT-8)'},
      {'value': 'Europe/Madrid', 'label': 'Madrid (GMT+1)'},
    ];

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const Text(
          'Zona Horaria',
          style: TextStyle(fontSize: 14, fontWeight: FontWeight.w500),
        ),
        const SizedBox(height: 8),
        DropdownButtonFormField<String>(
          value: provider.preferences.timezone,
          decoration: InputDecoration(
            border: OutlineInputBorder(borderRadius: BorderRadius.circular(8)),
            contentPadding: const EdgeInsets.symmetric(
              horizontal: 12,
              vertical: 16,
            ),
          ),
          items: timezones
              .map(
                (tz) => DropdownMenuItem(
                  value: tz['value'],
                  child: Text(tz['label']!),
                ),
              )
              .toList(),
          onChanged: (value) {
            if (value != null) {
              provider.updatePreference('timezone', value);
            }
          },
        ),
      ],
    );
  }

  Widget _buildNumberField(
    BuildContext context,
    String label,
    String hint,
    int value,
    int min,
    int max,
    ValueChanged<int> onChanged,
  ) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          label,
          style: const TextStyle(fontSize: 14, fontWeight: FontWeight.w500),
        ),
        const SizedBox(height: 8),
        TextFormField(
          initialValue: value.toString(),
          keyboardType: TextInputType.number,
          decoration: InputDecoration(
            border: OutlineInputBorder(borderRadius: BorderRadius.circular(8)),
            contentPadding: const EdgeInsets.symmetric(
              horizontal: 12,
              vertical: 16,
            ),
            hintText: hint,
            hintStyle: TextStyle(fontSize: 12, color: Colors.grey[500]),
          ),
          onChanged: (text) {
            final newValue = int.tryParse(text);
            if (newValue != null && newValue >= min && newValue <= max) {
              onChanged(newValue);
            }
          },
        ),
      ],
    );
  }

  Future<void> _selectTime(
    BuildContext context,
    String? currentValue,
    ValueChanged<String?> onChanged,
  ) async {
    TimeOfDay? initialTime;

    if (currentValue != null) {
      final parts = currentValue.split(':');
      if (parts.length == 2) {
        initialTime = TimeOfDay(
          hour: int.parse(parts[0]),
          minute: int.parse(parts[1]),
        );
      }
    }

    final time = await showTimePicker(
      context: context,
      initialTime: initialTime ?? TimeOfDay.now(),
    );

    if (time != null) {
      final timeString =
          '${time.hour.toString().padLeft(2, '0')}:${time.minute.toString().padLeft(2, '0')}';
      onChanged(timeString);
    }
  }

  String _formatTime(String timeString) {
    final parts = timeString.split(':');
    if (parts.length == 2) {
      final hour = int.parse(parts[0]);
      final minute = int.parse(parts[1]);
      final time = TimeOfDay(hour: hour, minute: minute);
      return time.format(context);
    }
    return timeString;
  }

  Future<void> _savePreferences(
    BuildContext context,
    NotificationPreferencesProvider provider,
  ) async {
    try {
      await provider.savePreferences();
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(
            content: Text('Preferencias guardadas correctamente'),
            backgroundColor: Colors.green,
          ),
        );
      }
    } catch (e) {
      AppLogger.error('Error saving notification preferences', e);
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(
            content: Text('Error al guardar preferencias'),
            backgroundColor: Colors.red,
          ),
        );
      }
    }
  }
}
