import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:hive_flutter/hive_flutter.dart';

import 'app/app.dart';
import 'core/config/app_config.dart';
import 'core/utils/app_logger.dart';
import 'data/local/hive_service.dart';
import 'core/utils/firebase_init.dart';
import 'data/services/notification_service.dart';

void main() async {
  WidgetsFlutterBinding.ensureInitialized();

  // Initialize app logger
  AppLogger.initialize();

  // Initialize Hive
  await Hive.initFlutter();
  await HiveService.initialize();

  // Initialize app configuration
  await AppConfig.initialize();

  // Optional: Initialize Firebase (push notifications)
  await FirebaseInit.initialize();

  // Initialize notification service
  try {
    await NotificationService.initialize();
  } catch (e) {
    AppLogger.warning('Failed to initialize notifications', e);
  }

  // Set preferred orientations
  await SystemChrome.setPreferredOrientations([
    DeviceOrientation.portraitUp,
    DeviceOrientation.portraitDown,
  ]);

  // Set system UI overlay style
  SystemChrome.setSystemUIOverlayStyle(
    const SystemUiOverlayStyle(
      statusBarColor: Colors.transparent,
      statusBarIconBrightness: Brightness.dark,
      systemNavigationBarColor: Colors.white,
      systemNavigationBarIconBrightness: Brightness.dark,
    ),
  );

  AppLogger.info('Starting NiceHouse RD Mobile App');

  runApp(const ProviderScope(child: NiceHouseApp()));
}
