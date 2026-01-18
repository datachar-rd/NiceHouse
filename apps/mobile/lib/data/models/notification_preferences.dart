import 'package:json_annotation/json_annotation.dart';

part 'notification_preferences.g.dart';

@JsonSerializable()
class NotificationPreferences {
  @JsonKey(name: 'push_enabled')
  final bool pushEnabled;

  @JsonKey(name: 'email_enabled')
  final bool emailEnabled;

  @JsonKey(name: 'sms_enabled')
  final bool smsEnabled;

  @JsonKey(name: 'whatsapp_enabled')
  final bool whatsappEnabled;

  @JsonKey(name: 'in_app_enabled')
  final bool inAppEnabled;

  @JsonKey(name: 'property_alerts')
  final bool propertyAlerts;

  @JsonKey(name: 'tour_reminders')
  final bool tourReminders;

  @JsonKey(name: 'chat_messages')
  final bool chatMessages;

  @JsonKey(name: 'verification_updates')
  final bool verificationUpdates;

  @JsonKey(name: 'price_changes')
  final bool priceChanges;

  @JsonKey(name: 'system_updates')
  final bool systemUpdates;

  @JsonKey(name: 'marketing')
  final bool marketing;

  @JsonKey(name: 'quiet_hours_start')
  final String? quietHoursStart;

  @JsonKey(name: 'quiet_hours_end')
  final String? quietHoursEnd;

  @JsonKey(name: 'timezone')
  final String timezone;

  @JsonKey(name: 'max_daily_notifications')
  final int maxDailyNotifications;

  @JsonKey(name: 'max_hourly_notifications')
  final int maxHourlyNotifications;

  const NotificationPreferences({
    this.pushEnabled = true,
    this.emailEnabled = true,
    this.smsEnabled = false,
    this.whatsappEnabled = false,
    this.inAppEnabled = true,
    this.propertyAlerts = true,
    this.tourReminders = true,
    this.chatMessages = true,
    this.verificationUpdates = true,
    this.priceChanges = true,
    this.systemUpdates = true,
    this.marketing = false,
    this.quietHoursStart,
    this.quietHoursEnd,
    this.timezone = 'America/Santo_Domingo',
    this.maxDailyNotifications = 50,
    this.maxHourlyNotifications = 10,
  });

  factory NotificationPreferences.fromJson(Map<String, dynamic> json) =>
      _$NotificationPreferencesFromJson(json);

  Map<String, dynamic> toJson() => _$NotificationPreferencesToJson(this);

  NotificationPreferences copyWith({
    bool? pushEnabled,
    bool? emailEnabled,
    bool? smsEnabled,
    bool? whatsappEnabled,
    bool? inAppEnabled,
    bool? propertyAlerts,
    bool? tourReminders,
    bool? chatMessages,
    bool? verificationUpdates,
    bool? priceChanges,
    bool? systemUpdates,
    bool? marketing,
    String? quietHoursStart,
    String? quietHoursEnd,
    String? timezone,
    int? maxDailyNotifications,
    int? maxHourlyNotifications,
  }) {
    return NotificationPreferences(
      pushEnabled: pushEnabled ?? this.pushEnabled,
      emailEnabled: emailEnabled ?? this.emailEnabled,
      smsEnabled: smsEnabled ?? this.smsEnabled,
      whatsappEnabled: whatsappEnabled ?? this.whatsappEnabled,
      inAppEnabled: inAppEnabled ?? this.inAppEnabled,
      propertyAlerts: propertyAlerts ?? this.propertyAlerts,
      tourReminders: tourReminders ?? this.tourReminders,
      chatMessages: chatMessages ?? this.chatMessages,
      verificationUpdates: verificationUpdates ?? this.verificationUpdates,
      priceChanges: priceChanges ?? this.priceChanges,
      systemUpdates: systemUpdates ?? this.systemUpdates,
      marketing: marketing ?? this.marketing,
      quietHoursStart: quietHoursStart ?? this.quietHoursStart,
      quietHoursEnd: quietHoursEnd ?? this.quietHoursEnd,
      timezone: timezone ?? this.timezone,
      maxDailyNotifications:
          maxDailyNotifications ?? this.maxDailyNotifications,
      maxHourlyNotifications:
          maxHourlyNotifications ?? this.maxHourlyNotifications,
    );
  }

  @override
  bool operator ==(Object other) {
    if (identical(this, other)) return true;

    return other is NotificationPreferences &&
        other.pushEnabled == pushEnabled &&
        other.emailEnabled == emailEnabled &&
        other.smsEnabled == smsEnabled &&
        other.whatsappEnabled == whatsappEnabled &&
        other.inAppEnabled == inAppEnabled &&
        other.propertyAlerts == propertyAlerts &&
        other.tourReminders == tourReminders &&
        other.chatMessages == chatMessages &&
        other.verificationUpdates == verificationUpdates &&
        other.priceChanges == priceChanges &&
        other.systemUpdates == systemUpdates &&
        other.marketing == marketing &&
        other.quietHoursStart == quietHoursStart &&
        other.quietHoursEnd == quietHoursEnd &&
        other.timezone == timezone &&
        other.maxDailyNotifications == maxDailyNotifications &&
        other.maxHourlyNotifications == maxHourlyNotifications;
  }

  @override
  int get hashCode {
    return Object.hash(
      pushEnabled,
      emailEnabled,
      smsEnabled,
      whatsappEnabled,
      inAppEnabled,
      propertyAlerts,
      tourReminders,
      chatMessages,
      verificationUpdates,
      priceChanges,
      systemUpdates,
      marketing,
      quietHoursStart,
      quietHoursEnd,
      timezone,
      maxDailyNotifications,
      maxHourlyNotifications,
    );
  }

  @override
  String toString() {
    return 'NotificationPreferences('
        'pushEnabled: $pushEnabled, '
        'emailEnabled: $emailEnabled, '
        'smsEnabled: $smsEnabled, '
        'whatsappEnabled: $whatsappEnabled, '
        'inAppEnabled: $inAppEnabled, '
        'propertyAlerts: $propertyAlerts, '
        'tourReminders: $tourReminders, '
        'chatMessages: $chatMessages, '
        'verificationUpdates: $verificationUpdates, '
        'priceChanges: $priceChanges, '
        'systemUpdates: $systemUpdates, '
        'marketing: $marketing, '
        'quietHoursStart: $quietHoursStart, '
        'quietHoursEnd: $quietHoursEnd, '
        'timezone: $timezone, '
        'maxDailyNotifications: $maxDailyNotifications, '
        'maxHourlyNotifications: $maxHourlyNotifications'
        ')';
  }

  // Helper methods
  bool get hasQuietHours => quietHoursStart != null && quietHoursEnd != null;

  bool get hasEnabledChannels =>
      pushEnabled ||
      emailEnabled ||
      smsEnabled ||
      whatsappEnabled ||
      inAppEnabled;

  int get enabledChannelsCount {
    int count = 0;
    if (pushEnabled) count++;
    if (emailEnabled) count++;
    if (smsEnabled) count++;
    if (whatsappEnabled) count++;
    if (inAppEnabled) count++;
    return count;
  }

  List<String> get enabledChannels {
    final channels = <String>[];
    if (pushEnabled) channels.add('push');
    if (emailEnabled) channels.add('email');
    if (smsEnabled) channels.add('sms');
    if (whatsappEnabled) channels.add('whatsapp');
    if (inAppEnabled) channels.add('in_app');
    return channels;
  }

  bool isCategoryEnabled(String category) {
    switch (category) {
      case 'property_alert':
        return propertyAlerts;
      case 'tour_reminder':
        return tourReminders;
      case 'chat_message':
        return chatMessages;
      case 'verification_update':
        return verificationUpdates;
      case 'price_change':
        return priceChanges;
      case 'system_update':
        return systemUpdates;
      case 'marketing':
        return marketing;
      default:
        return true;
    }
  }

  String get quietHoursDisplay {
    if (!hasQuietHours) return 'No configurado';
    return '$quietHoursStart - $quietHoursEnd';
  }
}
