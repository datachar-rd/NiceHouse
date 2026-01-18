import 'dart:io';

import 'package:firebase_core/firebase_core.dart';
import 'package:firebase_messaging/firebase_messaging.dart';

import '../config/app_config.dart';
import 'app_logger.dart';

@pragma('vm:entry-point')
Future<void> firebaseMessagingBackgroundHandler(RemoteMessage message) async {
  // Ensure Firebase is initialized in background
  try {
    await Firebase.initializeApp();
  } catch (_) {}
  AppLogger.info('BG Message: \\${message.messageId}');
}

class FirebaseInit {
  static bool _initialized = false;

  static Future<void> initialize() async {
    if (_initialized || !AppConfig.enablePushNotifications) return;
    try {
      await Firebase.initializeApp();

      // Request permissions (iOS/macOS)
      if (Platform.isIOS || Platform.isMacOS) {
        final settings = await FirebaseMessaging.instance.requestPermission(
          alert: true,
          announcement: false,
          badge: true,
          carPlay: false,
          criticalAlert: false,
          provisional: false,
          sound: true,
        );
        AppLogger.info(
          'Push permission status: \\${settings.authorizationStatus}',
        );
      }

      // Set background handler
      FirebaseMessaging.onBackgroundMessage(firebaseMessagingBackgroundHandler);

      // Get FCM token (optional)
      final token = await FirebaseMessaging.instance.getToken();
      AppLogger.debug('FCM token: \\${token ?? 'none'}');

      _initialized = true;
      AppLogger.info('Firebase initialized');
    } catch (e) {
      AppLogger.warning('Firebase init skipped (missing config?)', e);
    }
  }
}
