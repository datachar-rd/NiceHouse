// GENERATED CODE - DO NOT MODIFY BY HAND

part of 'notification_preferences.dart';

// **************************************************************************
// JsonSerializableGenerator
// **************************************************************************

NotificationPreferences _$NotificationPreferencesFromJson(
        Map<String, dynamic> json) =>
    NotificationPreferences(
      pushEnabled: json['push_enabled'] as bool? ?? true,
      emailEnabled: json['email_enabled'] as bool? ?? true,
      smsEnabled: json['sms_enabled'] as bool? ?? false,
      whatsappEnabled: json['whatsapp_enabled'] as bool? ?? false,
      inAppEnabled: json['in_app_enabled'] as bool? ?? true,
      propertyAlerts: json['property_alerts'] as bool? ?? true,
      tourReminders: json['tour_reminders'] as bool? ?? true,
      chatMessages: json['chat_messages'] as bool? ?? true,
      verificationUpdates: json['verification_updates'] as bool? ?? true,
      priceChanges: json['price_changes'] as bool? ?? true,
      systemUpdates: json['system_updates'] as bool? ?? true,
      marketing: json['marketing'] as bool? ?? false,
      quietHoursStart: json['quiet_hours_start'] as String?,
      quietHoursEnd: json['quiet_hours_end'] as String?,
      timezone: json['timezone'] as String? ?? 'America/Santo_Domingo',
      maxDailyNotifications:
          (json['max_daily_notifications'] as num?)?.toInt() ?? 50,
      maxHourlyNotifications:
          (json['max_hourly_notifications'] as num?)?.toInt() ?? 10,
    );

Map<String, dynamic> _$NotificationPreferencesToJson(
        NotificationPreferences instance) =>
    <String, dynamic>{
      'push_enabled': instance.pushEnabled,
      'email_enabled': instance.emailEnabled,
      'sms_enabled': instance.smsEnabled,
      'whatsapp_enabled': instance.whatsappEnabled,
      'in_app_enabled': instance.inAppEnabled,
      'property_alerts': instance.propertyAlerts,
      'tour_reminders': instance.tourReminders,
      'chat_messages': instance.chatMessages,
      'verification_updates': instance.verificationUpdates,
      'price_changes': instance.priceChanges,
      'system_updates': instance.systemUpdates,
      'marketing': instance.marketing,
      'quiet_hours_start': instance.quietHoursStart,
      'quiet_hours_end': instance.quietHoursEnd,
      'timezone': instance.timezone,
      'max_daily_notifications': instance.maxDailyNotifications,
      'max_hourly_notifications': instance.maxHourlyNotifications,
    };
