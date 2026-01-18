import 'dart:convert';
import 'dart:io';

import 'package:firebase_messaging/firebase_messaging.dart';
import 'package:flutter/foundation.dart';
import 'package:flutter_local_notifications/flutter_local_notifications.dart';
import 'package:timezone/timezone.dart' as tz;
import 'package:timezone/data/latest.dart' as tz_data;

import '../../core/config/app_config.dart';
import '../../core/utils/app_logger.dart';
import '../models/tour.dart';
import 'api_service.dart';

class NotificationService {
  static NotificationService? _instance;
  static final FlutterLocalNotificationsPlugin _localNotifications =
      FlutterLocalNotificationsPlugin();
  static final FirebaseMessaging _firebaseMessaging =
      FirebaseMessaging.instance;

  NotificationService._();

  static NotificationService get instance {
    _instance ??= NotificationService._();
    return _instance!;
  }

  // Initialize notification service
  static Future<void> initialize() async {
    if (!AppConfig.enablePushNotifications) return;

    try {
      // Initialize timezone data
      await initializeTimezone();

      // Initialize local notifications
      await _initializeLocalNotifications();

      // Initialize Firebase messaging
      await _initializeFirebaseMessaging();

      AppLogger.info('NotificationService initialized successfully');
    } catch (e) {
      AppLogger.error('Failed to initialize NotificationService', e);
    }
  }

  static Future<void> _initializeLocalNotifications() async {
    const androidSettings = AndroidInitializationSettings(
      '@mipmap/ic_launcher',
    );
    const iosSettings = DarwinInitializationSettings(
      requestAlertPermission: true,
      requestBadgePermission: true,
      requestSoundPermission: true,
    );

    const initSettings = InitializationSettings(
      android: androidSettings,
      iOS: iosSettings,
    );

    await _localNotifications.initialize(
      initSettings,
      onDidReceiveNotificationResponse: _onNotificationTapped,
    );

    // Create notification channels for Android
    if (Platform.isAndroid) {
      await _createNotificationChannels();
    }
  }

  static Future<void> _createNotificationChannels() async {
    const tourChannel = AndroidNotificationChannel(
      'tour_notifications',
      'Tour Notifications',
      description: 'Notifications for tour scheduling and reminders',
      importance: Importance.high,
      sound: RawResourceAndroidNotificationSound('notification'),
    );

    const chatChannel = AndroidNotificationChannel(
      'chat_notifications',
      'Chat Messages',
      description: 'Notifications for new chat messages',
      importance: Importance.high,
      sound: RawResourceAndroidNotificationSound('notification'),
    );

    const generalChannel = AndroidNotificationChannel(
      'general_notifications',
      'General Notifications',
      description: 'General app notifications',
      importance: Importance.defaultImportance,
    );

    await _localNotifications
        .resolvePlatformSpecificImplementation<
          AndroidFlutterLocalNotificationsPlugin
        >()
        ?.createNotificationChannel(tourChannel);

    await _localNotifications
        .resolvePlatformSpecificImplementation<
          AndroidFlutterLocalNotificationsPlugin
        >()
        ?.createNotificationChannel(chatChannel);

    await _localNotifications
        .resolvePlatformSpecificImplementation<
          AndroidFlutterLocalNotificationsPlugin
        >()
        ?.createNotificationChannel(generalChannel);
  }

  static Future<void> _initializeFirebaseMessaging() async {
    // Request permissions
    final settings = await _firebaseMessaging.requestPermission(
      alert: true,
      badge: true,
      sound: true,
      provisional: false,
    );

    AppLogger.info(
      'Push notification permission: ${settings.authorizationStatus}',
    );

    // Get FCM token and send to backend
    final token = await _firebaseMessaging.getToken();
    if (token != null) {
      await _sendTokenToBackend(token);
    }

    // Listen for token refresh
    _firebaseMessaging.onTokenRefresh.listen(_sendTokenToBackend);

    // Handle foreground messages
    FirebaseMessaging.onMessage.listen(_handleForegroundMessage);

    // Handle notification taps when app is in background
    FirebaseMessaging.onMessageOpenedApp.listen(_handleNotificationTap);

    // Handle notification tap when app is terminated
    final initialMessage = await _firebaseMessaging.getInitialMessage();
    if (initialMessage != null) {
      _handleNotificationTap(initialMessage);
    }
  }

  static Future<void> _sendTokenToBackend(String token) async {
    try {
      await ApiService.instance.post(
        '/notifications/register-token',
        data: {
          'fcm_token': token,
          'platform': Platform.isIOS ? 'ios' : 'android',
        },
      );
      AppLogger.info('FCM token sent to backend successfully');
    } catch (e) {
      AppLogger.error('Failed to send FCM token to backend', e);
    }
  }

  static Future<void> _handleForegroundMessage(RemoteMessage message) async {
    AppLogger.info('Received foreground message: ${message.messageId}');

    // Show local notification when app is in foreground
    await _showLocalNotification(
      title: message.notification?.title ?? 'NiceHouse RD',
      body: message.notification?.body ?? '',
      payload: jsonEncode(message.data),
      channelId: _getChannelId(message.data['type']),
    );
  }

  static void _handleNotificationTap(RemoteMessage message) {
    AppLogger.info('Notification tapped: ${message.messageId}');
    _navigateFromNotification(message.data);
  }

  static void _onNotificationTapped(NotificationResponse response) {
    AppLogger.info('Local notification tapped: ${response.id}');
    if (response.payload != null) {
      final data = jsonDecode(response.payload!);
      _navigateFromNotification(data);
    }
  }

  static String _getChannelId(String? type) {
    switch (type) {
      case 'tour':
      case 'tour_reminder':
      case 'tour_confirmation':
        return 'tour_notifications';
      case 'chat':
      case 'message':
        return 'chat_notifications';
      default:
        return 'general_notifications';
    }
  }

  static void _navigateFromNotification(Map<String, dynamic> data) {
    final type = data['type'];
    final id = data['id'];

    switch (type) {
      case 'tour':
      case 'tour_reminder':
      case 'tour_confirmation':
        // Navigate to tour details or management screen
        AppLogger.info('Navigate to tour: $id');
        _navigateToTour(id);
        break;
      case 'chat':
      case 'message':
        // Navigate to chat screen
        final conversationId = data['conversation_id'];
        AppLogger.info('Navigate to chat conversation: $conversationId');
        _navigateToChat(conversationId);
        break;
      case 'property':
        // Navigate to property details
        final propertyId = data['property_id'];
        AppLogger.info('Navigate to property: $propertyId');
        _navigateToProperty(propertyId);
        break;
      default:
        AppLogger.info('Unknown notification type: $type');
    }
  }

  static void _navigateToTour(String tourId) {
    // TODO: Implement navigation to tour screen
    // This would typically use a navigation service or router
    AppLogger.info('Navigating to tour: $tourId');
  }

  static void _navigateToChat(String conversationId) {
    // TODO: Implement navigation to chat screen
    // This would typically use a navigation service or router
    AppLogger.info('Navigating to chat: $conversationId');
  }

  static void _navigateToProperty(String propertyId) {
    // TODO: Implement navigation to property screen
    // This would typically use a navigation service or router
    AppLogger.info('Navigating to property: $propertyId');
  }

  // Schedule local notification for tour reminders
  static Future<void> scheduleTourReminder({
    required Tour tour,
    required DateTime reminderTime,
    required String reminderType, // '24h' or '2h'
  }) async {
    try {
      final id = '${tour.id}_$reminderType'.hashCode;
      final title = reminderType == '24h'
          ? 'Recordatorio de Tour - Mañana'
          : 'Recordatorio de Tour - En 2 horas';

      final body =
          'Tour ${tour.tourType == TourType.virtual ? 'virtual' : 'presencial'} '
          'programado para ${_formatDateTime(tour.scheduledAt)}\n'
          '${tour.propertyTitle ?? 'Propiedad'}';

      await _localNotifications.zonedSchedule(
        id,
        title,
        body,
        tz.TZDateTime.from(reminderTime, tz.local),
        const NotificationDetails(
          android: AndroidNotificationDetails(
            'tour_notifications',
            'Tour Notifications',
            channelDescription:
                'Notifications for tour scheduling and reminders',
            importance: Importance.high,
            priority: Priority.high,
            icon: '@mipmap/ic_launcher',
          ),
          iOS: DarwinNotificationDetails(
            presentAlert: true,
            presentBadge: true,
            presentSound: true,
          ),
        ),
        payload: jsonEncode({
          'type': 'tour_reminder',
          'tour_id': tour.id,
          'reminder_type': reminderType,
        }),
        androidScheduleMode: AndroidScheduleMode.exactAllowWhileIdle,
      );

      AppLogger.info('Tour reminder scheduled: ${tour.id} - $reminderType');
    } catch (e) {
      AppLogger.error('Failed to schedule tour reminder', e);
    }
  }

  // Cancel tour reminder
  static Future<void> cancelTourReminder({
    required String tourId,
    required String reminderType,
  }) async {
    try {
      final id = '${tourId}_$reminderType'.hashCode;
      await _localNotifications.cancel(id);
      AppLogger.info('Tour reminder cancelled: $tourId - $reminderType');
    } catch (e) {
      AppLogger.error('Failed to cancel tour reminder', e);
    }
  }

  // Show immediate notification
  static Future<void> _showLocalNotification({
    required String title,
    required String body,
    String? payload,
    String channelId = 'general_notifications',
  }) async {
    try {
      await _localNotifications.show(
        DateTime.now().millisecondsSinceEpoch ~/ 1000,
        title,
        body,
        NotificationDetails(
          android: AndroidNotificationDetails(
            channelId,
            _getChannelName(channelId),
            channelDescription: _getChannelDescription(channelId),
            importance: Importance.high,
            priority: Priority.high,
            icon: '@mipmap/ic_launcher',
          ),
          iOS: const DarwinNotificationDetails(
            presentAlert: true,
            presentBadge: true,
            presentSound: true,
          ),
        ),
        payload: payload,
      );
    } catch (e) {
      AppLogger.error('Failed to show local notification', e);
    }
  }

  static String _getChannelName(String channelId) {
    switch (channelId) {
      case 'tour_notifications':
        return 'Tour Notifications';
      case 'chat_notifications':
        return 'Chat Messages';
      default:
        return 'General Notifications';
    }
  }

  static String _getChannelDescription(String channelId) {
    switch (channelId) {
      case 'tour_notifications':
        return 'Notifications for tour scheduling and reminders';
      case 'chat_notifications':
        return 'Notifications for new chat messages';
      default:
        return 'General app notifications';
    }
  }

  // Show tour confirmation notification
  static Future<void> showTourConfirmationNotification(Tour tour) async {
    final title = 'Tour Confirmado';
    final body =
        'Tu tour ${tour.tourType == TourType.virtual ? 'virtual' : 'presencial'} '
        'ha sido confirmado para ${_formatDateTime(tour.scheduledAt)}';

    await _showLocalNotification(
      title: title,
      body: body,
      payload: jsonEncode({'type': 'tour_confirmation', 'tour_id': tour.id}),
      channelId: 'tour_notifications',
    );
  }

  // Show tour cancellation notification
  static Future<void> showTourCancellationNotification(
    Tour tour,
    String reason,
  ) async {
    final title = 'Tour Cancelado';
    final body =
        'Tu tour programado para ${_formatDateTime(tour.scheduledAt)} '
        'ha sido cancelado. Motivo: $reason';

    await _showLocalNotification(
      title: title,
      body: body,
      payload: jsonEncode({'type': 'tour_cancellation', 'tour_id': tour.id}),
      channelId: 'tour_notifications',
    );
  }

  // Show new tour request notification (for property owners)
  static Future<void> showNewTourRequestNotification(Tour tour) async {
    final title = 'Nueva Solicitud de Tour';
    final body =
        '${tour.requesterName ?? 'Un usuario'} ha solicitado un tour '
        '${tour.tourType == TourType.virtual ? 'virtual' : 'presencial'} '
        'para ${_formatDateTime(tour.scheduledAt)}';

    await _showLocalNotification(
      title: title,
      body: body,
      payload: jsonEncode({'type': 'tour_request', 'tour_id': tour.id}),
      channelId: 'tour_notifications',
    );
  }

  // Show new chat message notification
  static Future<void> showNewMessageNotification({
    required String conversationId,
    required String senderName,
    required String message,
    required String propertyTitle,
    int unreadCount = 1,
  }) async {
    final title = senderName;
    final body = unreadCount > 1
        ? '$message (+${unreadCount - 1} mensajes más)'
        : message;

    await _showLocalNotification(
      title: title,
      body: body,
      payload: jsonEncode({
        'type': 'chat',
        'conversation_id': conversationId,
        'property_title': propertyTitle,
      }),
      channelId: 'chat_notifications',
    );
  }

  // Show chat notification with custom data
  static Future<void> showChatNotification({
    required String title,
    required String body,
    required String conversationId,
    String? propertyTitle,
    Map<String, dynamic>? additionalData,
  }) async {
    final payload = {
      'type': 'chat',
      'conversation_id': conversationId,
      if (propertyTitle != null) 'property_title': propertyTitle,
      ...?additionalData,
    };

    await _showLocalNotification(
      title: title,
      body: body,
      payload: jsonEncode(payload),
      channelId: 'chat_notifications',
    );
  }

  // Show typing notification (for testing purposes)
  static Future<void> showTypingNotification({
    required String senderName,
    required String conversationId,
  }) async {
    await _showLocalNotification(
      title: senderName,
      body: 'Está escribiendo...',
      payload: jsonEncode({
        'type': 'typing',
        'conversation_id': conversationId,
      }),
      channelId: 'chat_notifications',
    );
  }

  // Show image message notification
  static Future<void> showImageMessageNotification({
    required String senderName,
    required String conversationId,
    required String propertyTitle,
    int unreadCount = 1,
  }) async {
    final body = unreadCount > 1
        ? '📷 Imagen (+${unreadCount - 1} mensajes más)'
        : '📷 Imagen';

    await showNewMessageNotification(
      conversationId: conversationId,
      senderName: senderName,
      message: body,
      propertyTitle: propertyTitle,
      unreadCount: unreadCount,
    );
  }

  // Show file message notification
  static Future<void> showFileMessageNotification({
    required String senderName,
    required String conversationId,
    required String propertyTitle,
    required String fileName,
    int unreadCount = 1,
  }) async {
    final body = unreadCount > 1
        ? '📎 $fileName (+${unreadCount - 1} mensajes más)'
        : '📎 $fileName';

    await showNewMessageNotification(
      conversationId: conversationId,
      senderName: senderName,
      message: body,
      propertyTitle: propertyTitle,
      unreadCount: unreadCount,
    );
  }

  // Clear notifications for conversation
  static Future<void> clearConversationNotifications(
    String conversationId,
  ) async {
    try {
      // Cancel all notifications for this conversation
      // This is a simplified approach - in a real app you'd track notification IDs
      await _localNotifications.cancelAll();
      AppLogger.info('Cleared notifications for conversation: $conversationId');
    } catch (e) {
      AppLogger.error('Failed to clear conversation notifications', e);
    }
  }

  // Update notification badge count
  static Future<void> updateBadgeCount(int count) async {
    try {
      if (Platform.isIOS) {
        await _firebaseMessaging.setForegroundNotificationPresentationOptions(
          alert: true,
          badge: true,
          sound: true,
        );
      }
      AppLogger.info('Updated badge count: $count');
    } catch (e) {
      AppLogger.error('Failed to update badge count', e);
    }
  }

  // Utility methods
  static String _formatDateTime(DateTime dateTime) {
    return '${dateTime.day}/${dateTime.month}/${dateTime.year} '
        '${dateTime.hour.toString().padLeft(2, '0')}:'
        '${dateTime.minute.toString().padLeft(2, '0')}';
  }

  // Initialize timezone data
  static Future<void> initializeTimezone() async {
    try {
      tz_data.initializeTimeZones();
    } catch (e) {
      AppLogger.error('Failed to initialize timezone data', e);
    }
  }

  // Check notification permissions
  static Future<bool> hasNotificationPermissions() async {
    if (Platform.isIOS) {
      final settings = await _firebaseMessaging.getNotificationSettings();
      return settings.authorizationStatus == AuthorizationStatus.authorized;
    } else {
      // For Android, check if notifications are enabled
      return await _localNotifications
              .resolvePlatformSpecificImplementation<
                AndroidFlutterLocalNotificationsPlugin
              >()
              ?.areNotificationsEnabled() ??
          false;
    }
  }

  // Request notification permissions
  static Future<bool> requestNotificationPermissions() async {
    final settings = await _firebaseMessaging.requestPermission(
      alert: true,
      badge: true,
      sound: true,
      provisional: false,
    );

    return settings.authorizationStatus == AuthorizationStatus.authorized;
  }
}
