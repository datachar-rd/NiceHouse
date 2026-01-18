import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:shared_preferences/shared_preferences.dart';

import '../../core/config/app_config.dart';
import '../../core/utils/app_logger.dart';
import '../../data/models/auth_response_model.dart';
import '../../data/services/google_auth_service.dart';

/// Authentication state
enum AuthState {
  initial,
  authenticated,
  unauthenticated,
  loading,
  error,
}

/// Authentication state data
class AuthStateData {
  final AuthState state;
  final String? errorMessage;
  final AuthResponse? authResponse;

  AuthStateData({
    required this.state,
    this.errorMessage,
    this.authResponse,
  });

  bool get isAuthenticated => state == AuthState.authenticated;
  bool get isLoading => state == AuthState.loading;
  bool get hasError => state == AuthState.error;

  AuthStateData copyWith({
    AuthState? state,
    String? errorMessage,
    AuthResponse? authResponse,
  }) {
    return AuthStateData(
      state: state ?? this.state,
      errorMessage: errorMessage ?? this.errorMessage,
      authResponse: authResponse ?? this.authResponse,
    );
  }
}

/// Google Authentication Provider
class GoogleAuthNotifier extends StateNotifier<AuthStateData> {
  final GoogleAuthService _googleAuthService;
  final SharedPreferences _prefs;

  GoogleAuthNotifier(this._googleAuthService, this._prefs)
      : super(AuthStateData(state: AuthState.initial));

  /// Keys for SharedPreferences
  static const String _accessTokenKey = 'access_token';
  static const String _refreshTokenKey = 'refresh_token';
  static const String _userDataKey = 'user_data';

  /// Sign in with Google
  Future<void> signInWithGoogle() async {
    state = state.copyWith(state: AuthState.loading);

    try {
      // Perform Google Sign-In and backend authentication
      final authResponse = await _googleAuthService.authenticate();

      // Save tokens to local storage
      await _saveTokens(authResponse);

      // Update state
      state = AuthStateData(
        state: AuthState.authenticated,
        authResponse: authResponse,
      );

      AppLogger.info('User authenticated successfully: ${authResponse.email}');
    } catch (error) {
      AppLogger.error('Authentication failed', error);
      state = AuthStateData(
        state: AuthState.error,
        errorMessage: error.toString(),
      );
    }
  }

  /// Sign out
  Future<void> signOut() async {
    try {
      // Sign out from Google
      await _googleAuthService.signOut();

      // Clear tokens from local storage
      await _clearTokens();

      // Update state
      state = AuthStateData(state: AuthState.unauthenticated);

      AppLogger.info('User signed out successfully');
    } catch (error) {
      AppLogger.error('Sign out failed', error);
      state = state.copyWith(
        state: AuthState.error,
        errorMessage: 'Error al cerrar sesión: ${error.toString()}',
      );
    }
  }

  /// Check authentication status on app start
  Future<void> checkAuthStatus() async {
    state = state.copyWith(state: AuthState.loading);

    try {
      final accessToken = _prefs.getString(_accessTokenKey);

      if (accessToken != null) {
        // Token exists, consider user authenticated
        // CRITICAL: Sync with AppConfig so ApiService can access the token
        AppConfig.authToken = accessToken;

        // TODO: Validate token expiration
        state = state.copyWith(state: AuthState.authenticated);
        AppLogger.info('User session restored from local storage and synced with AppConfig');
      } else {
        state = AuthStateData(state: AuthState.unauthenticated);
        AppLogger.info('No saved session found');
      }
    } catch (error) {
      AppLogger.error('Error checking auth status', error);
      state = AuthStateData(state: AuthState.unauthenticated);
    }
  }

  /// Refresh access token (when expired)
  /// Note: Production API uses JWT tokens without separate refresh tokens
  Future<void> refreshToken() async {
    try {
      // Production API doesn't have a separate refresh token endpoint
      // Sign out and require re-authentication
      await signOut();
      AppLogger.warning('Token expired, user signed out');
    } catch (error) {
      AppLogger.error('Token refresh failed', error);
      await signOut();
    }
  }

  /// Get current access token
  String? getAccessToken() {
    return _prefs.getString(_accessTokenKey);
  }

  /// Get current refresh token
  String? getRefreshToken() {
    return _prefs.getString(_refreshTokenKey);
  }

  /// Save tokens to local storage
  Future<void> _saveTokens(AuthResponse authResponse) async {
    // Production API returns a single JWT token
    await _prefs.setString(_accessTokenKey, authResponse.token);

    // CRITICAL: Sync with AppConfig so ApiService can access the token
    AppConfig.authToken = authResponse.token;

    // Store user data for offline access
    await _prefs.setString('user_id', authResponse.id);
    await _prefs.setString('user_email', authResponse.email);
    await _prefs.setString('user_role', authResponse.role);
    AppLogger.info('Authentication data saved to local storage and AppConfig');
  }

  /// Clear tokens from local storage
  Future<void> _clearTokens() async {
    await _prefs.remove(_accessTokenKey);
    await _prefs.remove(_refreshTokenKey);
    await _prefs.remove(_userDataKey);
    await _prefs.remove('user_id');
    await _prefs.remove('user_email');
    await _prefs.remove('user_role');

    // CRITICAL: Also clear AppConfig to sync state
    await AppConfig.clearUserData();

    AppLogger.info('Authentication data cleared from local storage and AppConfig');
  }
}

/// Provider for GoogleAuthService
final googleAuthServiceProvider = Provider<GoogleAuthService>((ref) {
  return GoogleAuthService();
});

/// Provider for SharedPreferences (async)
final sharedPreferencesProvider = FutureProvider<SharedPreferences>((ref) async {
  return await SharedPreferences.getInstance();
});

/// Provider for GoogleAuthNotifier
final googleAuthProvider =
    StateNotifierProvider<GoogleAuthNotifier, AuthStateData>((ref) {
  final googleAuthService = ref.watch(googleAuthServiceProvider);
  final sharedPrefs = ref.watch(sharedPreferencesProvider);

  // Wait for SharedPreferences to be ready
  return sharedPrefs.when(
    data: (prefs) => GoogleAuthNotifier(googleAuthService, prefs),
    loading: () => throw Exception('SharedPreferences not ready'),
    error: (error, stack) => throw error,
  );
});
