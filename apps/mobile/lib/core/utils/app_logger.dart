import 'dart:developer' as developer;
import 'package:flutter/foundation.dart';

enum LogLevel { debug, info, warning, error, fatal }

class AppLogger {
  static bool _initialized = false;
  static LogLevel _minLevel = kDebugMode ? LogLevel.debug : LogLevel.info;

  static void initialize({LogLevel minLevel = LogLevel.debug}) {
    _minLevel = minLevel;
    _initialized = true;
    info('AppLogger initialized with minLevel: ${minLevel.name}');
  }

  static void debug(String message, [Object? error, StackTrace? stackTrace]) {
    _log(LogLevel.debug, message, error, stackTrace);
  }

  static void info(String message, [Object? error, StackTrace? stackTrace]) {
    _log(LogLevel.info, message, error, stackTrace);
  }

  static void warning(String message, [Object? error, StackTrace? stackTrace]) {
    _log(LogLevel.warning, message, error, stackTrace);
  }

  static void error(String message, [Object? error, StackTrace? stackTrace]) {
    _log(LogLevel.error, message, error, stackTrace);
  }

  static void fatal(String message, [Object? error, StackTrace? stackTrace]) {
    _log(LogLevel.fatal, message, error, stackTrace);
  }

  static void _log(
    LogLevel level,
    String message, [
    Object? error,
    StackTrace? stackTrace,
  ]) {
    if (!_initialized || level.index < _minLevel.index) return;

    final timestamp = DateTime.now().toIso8601String();
    final levelString = level.name.toUpperCase().padRight(7);
    final formattedMessage = '[$timestamp] $levelString: $message';

    if (kDebugMode) {
      // Use developer.log for better debugging in development
      developer.log(
        formattedMessage,
        name: 'NiceHouse',
        error: error,
        stackTrace: stackTrace,
        level: _getLevelValue(level),
      );
    } else {
      // Use print for release builds (will be filtered out in production)
      print(formattedMessage);
      if (error != null) {
        print('Error: $error');
      }
      if (stackTrace != null) {
        print('StackTrace: $stackTrace');
      }
    }

    // TODO: Send logs to crash reporting service in production
    // if (kReleaseMode && level.index >= LogLevel.error.index) {
    //   _sendToAnalytics(level, message, error, stackTrace);
    // }
  }

  static int _getLevelValue(LogLevel level) {
    switch (level) {
      case LogLevel.debug:
        return 500;
      case LogLevel.info:
        return 800;
      case LogLevel.warning:
        return 900;
      case LogLevel.error:
        return 1000;
      case LogLevel.fatal:
        return 1200;
    }
  }

  // TODO: Implement analytics integration
  // static void _sendToAnalytics(LogLevel level, String message, Object? error, StackTrace? stackTrace) {
  //   // Implement crash reporting service integration
  // }
}
