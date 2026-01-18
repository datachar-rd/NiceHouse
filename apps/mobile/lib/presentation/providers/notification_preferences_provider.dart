import 'package:flutter/foundation.dart';

import '../../data/models/notification_preferences.dart';
import '../../data/services/api_service.dart';
import '../../core/utils/app_logger.dart';

class NotificationPreferencesProvider extends ChangeNotifier {
  NotificationPreferences _preferences = NotificationPreferences();
  bool _isLoading = false;
  bool _isSaving = false;
  bool _hasChanges = false;
  String? _error;

  // Getters
  NotificationPreferences get preferences => _preferences;
  bool get isLoading => _isLoading;
  bool get isSaving => _isSaving;
  bool get hasChanges => _hasChanges;
  String? get error => _error;

  // Load preferences from API
  Future<void> loadPreferences() async {
    _isLoading = true;
    _error = null;
    notifyListeners();

    try {
      final response = await ApiService.instance.get(
        '/notifications/preferences',
      );

      if (response.statusCode == 200) {
        _preferences = NotificationPreferences.fromJson(response.data);
        _hasChanges = false;
        AppLogger.info('Notification preferences loaded successfully');
      } else {
        throw Exception('Failed to load preferences: ${response.statusCode}');
      }
    } catch (e) {
      _error = 'Error al cargar preferencias: ${e.toString()}';
      AppLogger.error('Failed to load notification preferences', e);
    } finally {
      _isLoading = false;
      notifyListeners();
    }
  }

  // Save preferences to API
  Future<void> savePreferences() async {
    if (!_hasChanges) return;

    _isSaving = true;
    _error = null;
    notifyListeners();

    try {
      final response = await ApiService.instance.patch(
        '/notifications/preferences',
        data: _preferences.toJson(),
      );

      if (response.statusCode == 200) {
        _hasChanges = false;
        AppLogger.info('Notification preferences saved successfully');
      } else {
        throw Exception('Failed to save preferences: ${response.statusCode}');
      }
    } catch (e) {
      _error = 'Error al guardar preferencias: ${e.toString()}';
      AppLogger.error('Failed to save notification preferences', e);
      rethrow;
    } finally {
      _isSaving = false;
      notifyListeners();
    }
  }

  // Update a specific preference
  void updatePreference(String key, dynamic value) {
    switch (key) {
      case 'pushEnabled':
        _preferences = _preferences.copyWith(pushEnabled: value as bool);
        break;
      case 'emailEnabled':
        _preferences = _preferences.copyWith(emailEnabled: value as bool);
        break;
      case 'smsEnabled':
        _preferences = _preferences.copyWith(smsEnabled: value as bool);
        break;
      case 'whatsappEnabled':
        _preferences = _preferences.copyWith(whatsappEnabled: value as bool);
        break;
      case 'inAppEnabled':
        _preferences = _preferences.copyWith(inAppEnabled: value as bool);
        break;
      case 'propertyAlerts':
        _preferences = _preferences.copyWith(propertyAlerts: value as bool);
        break;
      case 'tourReminders':
        _preferences = _preferences.copyWith(tourReminders: value as bool);
        break;
      case 'chatMessages':
        _preferences = _preferences.copyWith(chatMessages: value as bool);
        break;
      case 'verificationUpdates':
        _preferences = _preferences.copyWith(
          verificationUpdates: value as bool,
        );
        break;
      case 'priceChanges':
        _preferences = _preferences.copyWith(priceChanges: value as bool);
        break;
      case 'systemUpdates':
        _preferences = _preferences.copyWith(systemUpdates: value as bool);
        break;
      case 'marketing':
        _preferences = _preferences.copyWith(marketing: value as bool);
        break;
      case 'quietHoursStart':
        _preferences = _preferences.copyWith(quietHoursStart: value as String?);
        break;
      case 'quietHoursEnd':
        _preferences = _preferences.copyWith(quietHoursEnd: value as String?);
        break;
      case 'timezone':
        _preferences = _preferences.copyWith(timezone: value as String);
        break;
      case 'maxDailyNotifications':
        _preferences = _preferences.copyWith(
          maxDailyNotifications: value as int,
        );
        break;
      case 'maxHourlyNotifications':
        _preferences = _preferences.copyWith(
          maxHourlyNotifications: value as int,
        );
        break;
      default:
        AppLogger.warning('Unknown preference key: $key');
        return;
    }

    _hasChanges = true;
    notifyListeners();
  }

  // Reset preferences to defaults
  void resetToDefaults() {
    _preferences = NotificationPreferences();
    _hasChanges = true;
    notifyListeners();
  }

  // Clear error
  void clearError() {
    _error = null;
    notifyListeners();
  }

  // Check if notifications are enabled for a specific category
  bool isCategoryEnabled(String category) {
    switch (category) {
      case 'property_alert':
        return _preferences.propertyAlerts;
      case 'tour_reminder':
        return _preferences.tourReminders;
      case 'chat_message':
        return _preferences.chatMessages;
      case 'verification_update':
        return _preferences.verificationUpdates;
      case 'price_change':
        return _preferences.priceChanges;
      case 'system_update':
        return _preferences.systemUpdates;
      case 'marketing':
        return _preferences.marketing;
      default:
        return true;
    }
  }

  // Check if any notification channel is enabled
  bool get hasEnabledChannels {
    return _preferences.pushEnabled ||
        _preferences.emailEnabled ||
        _preferences.smsEnabled ||
        _preferences.whatsappEnabled ||
        _preferences.inAppEnabled;
  }

  // Get enabled channels count
  int get enabledChannelsCount {
    int count = 0;
    if (_preferences.pushEnabled) count++;
    if (_preferences.emailEnabled) count++;
    if (_preferences.smsEnabled) count++;
    if (_preferences.whatsappEnabled) count++;
    if (_preferences.inAppEnabled) count++;
    return count;
  }

  // Check if quiet hours are configured
  bool get hasQuietHours {
    return _preferences.quietHoursStart != null &&
        _preferences.quietHoursEnd != null;
  }

  // Get quiet hours display text
  String get quietHoursText {
    if (!hasQuietHours) return 'No configurado';
    return '${_preferences.quietHoursStart} - ${_preferences.quietHoursEnd}';
  }

  // Validate preferences
  List<String> validatePreferences() {
    final errors = <String>[];

    // Check if at least one channel is enabled
    if (!hasEnabledChannels) {
      errors.add('Debe habilitar al menos un canal de notificación');
    }

    // Validate frequency limits
    if (_preferences.maxDailyNotifications < 1 ||
        _preferences.maxDailyNotifications > 200) {
      errors.add('El límite diario debe estar entre 1 y 200');
    }

    if (_preferences.maxHourlyNotifications < 1 ||
        _preferences.maxHourlyNotifications > 50) {
      errors.add('El límite por hora debe estar entre 1 y 50');
    }

    // Validate quiet hours
    if (_preferences.quietHoursStart != null &&
        _preferences.quietHoursEnd == null) {
      errors.add(
        'Debe configurar tanto la hora de inicio como la de fin para el horario de silencio',
      );
    }

    if (_preferences.quietHoursEnd != null &&
        _preferences.quietHoursStart == null) {
      errors.add(
        'Debe configurar tanto la hora de inicio como la de fin para el horario de silencio',
      );
    }

    return errors;
  }

  // Get preferences summary for display
  Map<String, dynamic> getPreferencesSummary() {
    return {
      'channels': {
        'push': _preferences.pushEnabled,
        'email': _preferences.emailEnabled,
        'sms': _preferences.smsEnabled,
        'whatsapp': _preferences.whatsappEnabled,
        'inApp': _preferences.inAppEnabled,
      },
      'categories': {
        'propertyAlerts': _preferences.propertyAlerts,
        'tourReminders': _preferences.tourReminders,
        'chatMessages': _preferences.chatMessages,
        'verificationUpdates': _preferences.verificationUpdates,
        'priceChanges': _preferences.priceChanges,
        'systemUpdates': _preferences.systemUpdates,
        'marketing': _preferences.marketing,
      },
      'quietHours': {
        'enabled': hasQuietHours,
        'start': _preferences.quietHoursStart,
        'end': _preferences.quietHoursEnd,
        'timezone': _preferences.timezone,
      },
      'limits': {
        'daily': _preferences.maxDailyNotifications,
        'hourly': _preferences.maxHourlyNotifications,
      },
    };
  }
}
