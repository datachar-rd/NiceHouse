import 'package:shared_preferences/shared_preferences.dart';

/// Application configuration
///
/// Contains environment-specific configuration like API URLs,
/// feature flags, and other app-wide settings.
class AppConfig {
  static SharedPreferences? _prefs;
  static bool _initialized = false;

  /// Initialize app configuration
  /// Call this before using any config values
  static Future<void> initialize() async {
    if (_initialized) return;
    
    try {
      _prefs = await SharedPreferences.getInstance();
      
      // Load saved tokens
      _authToken = _prefs?.getString('auth_token');
      _refreshToken = _prefs?.getString('refresh_token');
      _biometricEnabled = _prefs?.getBool('biometric_enabled') ?? false;
      _isFirstTime = _prefs?.getBool('is_first_time') ?? true;
      
      _initialized = true;
    } catch (e) {
      // If SharedPreferences fails, continue with defaults
      _initialized = true;
      print('Warning: SharedPreferences initialization failed: $e');
    }
  }

  /// API URLs
  // Using production API in AWS
  static const String apiUrl = 'https://api.rentem.click';
  static const String baseUrl = 'https://api.rentem.click/api';
  static const String apiBaseUrl = 'https://api.rentem.click/api'; // Alias for baseUrl
  static const String apiVersion = 'v1';
  static const String productionApiUrl = 'https://api.rentem.click';

  /// App info
  static const String appName = 'NiceHouse RD';
  static const String appVersion = '1.0.0';
  
  /// Features
  static const bool debugMode = true;
  static const bool enableLogging = true;
  static const bool enableBiometricAuth = true;
  static const bool enablePushNotifications = true;
  
  /// Timeouts and limits
  static const Duration apiTimeout = Duration(seconds: 30);
  static const int maxFileUploadSize = 10 * 1024 * 1024;
  
  // Runtime state (persisted)
  static String? _authToken;
  static String? _refreshToken;
  static bool _biometricEnabled = false;
  static bool _isFirstTime = true;
  
  /// Check if initialized (for safety checks)
  static bool get isInitialized => _initialized;
  
  /// Authentication tokens
  static String? get authToken => _authToken;
  static set authToken(String? token) {
    _authToken = token;
    if (_initialized && token != null) {
      _prefs?.setString('auth_token', token);
    } else if (_initialized) {
      _prefs?.remove('auth_token');
    }
  }
  
  static String? get refreshToken => _refreshToken;
  static set refreshToken(String? token) {
    _refreshToken = token;
    if (_initialized && token != null) {
      _prefs?.setString('refresh_token', token);
    } else if (_initialized) {
      _prefs?.remove('refresh_token');
    }
  }
  
  /// Biometric authentication
  static bool get biometricEnabled => _biometricEnabled;
  static set biometricEnabled(bool value) {
    _biometricEnabled = value;
    if (_initialized) {
      _prefs?.setBool('biometric_enabled', value);
    }
  }
  
  /// First time user flag
  static bool get isFirstTime => _isFirstTime;
  static set isFirstTime(bool value) {
    _isFirstTime = value;
    if (_initialized) {
      _prefs?.setBool('is_first_time', value);
    }
  }
  
  /// Clear all user data
  static Future<void> clearUserData() async {
    _authToken = null;
    _refreshToken = null;
    _biometricEnabled = false;
    
    if (_initialized) {
      await _prefs?.remove('auth_token');
      await _prefs?.remove('refresh_token');
      await _prefs?.remove('biometric_enabled');
    }
  }
}
