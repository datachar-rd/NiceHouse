import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:local_auth/local_auth.dart';

import '../../core/config/app_config.dart';
import '../../core/utils/app_logger.dart';
import '../../data/local/hive_service.dart';
import '../../data/models/user.dart';
import '../../data/services/api_service.dart';

// Auth state class
class AuthState {
  final User? user;
  final bool isAuthenticated;
  final bool isLoading;
  final bool isFirstTime;
  final String? error;
  final AuthStatus status;

  const AuthState({
    this.user,
    this.isAuthenticated = false,
    this.isLoading = false,
    this.isFirstTime = true,
    this.error,
    this.status = AuthStatus.unknown,
  });

  AuthState copyWith({
    User? user,
    bool? isAuthenticated,
    bool? isLoading,
    bool? isFirstTime,
    String? error,
    AuthStatus? status,
  }) {
    return AuthState(
      user: user ?? this.user,
      isAuthenticated: isAuthenticated ?? this.isAuthenticated,
      isLoading: isLoading ?? this.isLoading,
      isFirstTime: isFirstTime ?? this.isFirstTime,
      error: error,
      status: status ?? this.status,
    );
  }
}

enum AuthStatus { unknown, authenticated, unauthenticated, loading, error }

// Auth notifier
class AuthNotifier extends StateNotifier<AuthState> {
  AuthNotifier() : super(const AuthState()) {
    _initialize();
  }

  final _apiService = ApiService.instance;
  final _localAuth = LocalAuthentication();

  Future<void> _initialize() async {
    try {
      state = state.copyWith(isLoading: true, status: AuthStatus.loading);

      // Check if first time
      final isFirstTime = AppConfig.isFirstTime;

      // Check for existing auth token
      final token = AppConfig.authToken;
      if (token != null) {
        // Try to get user data
        final userData = HiveService.getUser();
        if (userData != null) {
          state = state.copyWith(
            user: userData,
            isAuthenticated: true,
            isFirstTime: isFirstTime,
            isLoading: false,
            status: AuthStatus.authenticated,
          );
          AppLogger.info('User authenticated from local storage');
          return;
        }

        // If no local user data, try to fetch from API
        try {
          await _fetchUserProfile();
          return;
        } catch (e) {
          AppLogger.warning('Failed to fetch user profile, clearing token');
          await _clearAuth();
        }
      }

      // Not authenticated
      state = state.copyWith(
        isAuthenticated: false,
        isFirstTime: isFirstTime,
        isLoading: false,
        status: AuthStatus.unauthenticated,
      );

      AppLogger.info('User not authenticated');
    } catch (e) {
      AppLogger.error('Auth initialization failed', e);
      state = state.copyWith(
        isLoading: false,
        error: 'Error de inicialización',
        status: AuthStatus.error,
      );
    }
  }

  Future<bool> login(String email, String password) async {
    try {
      state = state.copyWith(
        isLoading: true,
        error: null,
        status: AuthStatus.loading,
      );

      final response = await _apiService.post(
        '/auth/login',
        data: {'email': email, 'password': password},
      );

      if (response.statusCode == 200) {
        final data = response.data;

        // Save tokens
        await _saveTokens(data['access_token'], data['refresh_token']);

        // Fetch user profile
        await _fetchUserProfile();

        AppLogger.info('User logged in successfully: $email');
        return true;
      } else {
        throw Exception('Login failed');
      }
    } catch (e) {
      final errorMessage = ApiService.getErrorMessage(e);
      AppLogger.error('Login failed for $email', e);

      state = state.copyWith(
        isLoading: false,
        error: errorMessage,
        status: AuthStatus.error,
      );

      return false;
    }
  }

  Future<bool> register({
    required String email,
    required String password,
    required String firstName,
    required String lastName,
    String? phone,
    String? cedula,
  }) async {
    try {
      state = state.copyWith(
        isLoading: true,
        error: null,
        status: AuthStatus.loading,
      );

      final response = await _apiService.post(
        '/auth/register',
        data: {
          'email': email,
          'password': password,
          'first_name': firstName,
          'last_name': lastName,
          if (phone != null) 'phone': phone,
          if (cedula != null) 'cedula': cedula,
        },
      );

      if (response.statusCode == 201) {
        final data = response.data;

        // Save tokens
        await _saveTokens(data['access_token'], data['refresh_token']);

        // Fetch user profile
        await _fetchUserProfile();

        AppLogger.info('User registered successfully: $email');
        return true;
      } else {
        throw Exception('Registration failed');
      }
    } catch (e) {
      final errorMessage = ApiService.getErrorMessage(e);
      AppLogger.error('Registration failed for $email', e);

      state = state.copyWith(
        isLoading: false,
        error: errorMessage,
        status: AuthStatus.error,
      );

      return false;
    }
  }

  Future<bool> forgotPassword(String email) async {
    try {
      state = state.copyWith(isLoading: true, error: null);

      final response = await _apiService.post(
        '/auth/forgot-password',
        data: {'email': email},
      );

      if (response.statusCode == 200) {
        AppLogger.info('Password reset email sent to: $email');
        state = state.copyWith(isLoading: false);
        return true;
      } else {
        throw Exception('Password reset failed');
      }
    } catch (e) {
      final errorMessage = ApiService.getErrorMessage(e);
      AppLogger.error('Password reset failed for $email', e);

      state = state.copyWith(isLoading: false, error: errorMessage);

      return false;
    }
  }

  Future<void> logout() async {
    try {
      state = state.copyWith(isLoading: true);

      // Call logout endpoint
      try {
        await _apiService.post('/auth/logout');
      } catch (e) {
        // Continue with local logout even if API call fails
        AppLogger.warning(
          'Logout API call failed, continuing with local logout',
          e,
        );
      }

      // Clear local authentication
      await _clearAuth();

      AppLogger.info('User logged out successfully');
    } catch (e) {
      AppLogger.error('Logout failed', e);
      // Force local logout even if there's an error
      await _clearAuth();
    }
  }

  Future<bool> loginWithBiometrics() async {
    if (!AppConfig.enableBiometricAuth || !AppConfig.biometricEnabled) {
      return false;
    }

    try {
      // Check if device supports biometrics
      final isAvailable = await _localAuth.canCheckBiometrics;
      if (!isAvailable) {
        AppLogger.warning('Biometrics not available on device');
        return false;
      }

      // Get available biometric types
      final availableBiometrics = await _localAuth.getAvailableBiometrics();
      if (availableBiometrics.isEmpty) {
        AppLogger.warning('No biometric authentication methods available');
        return false;
      }

      // Authenticate with biometrics
      final isAuthenticated = await _localAuth.authenticate(
        localizedReason: 'Usa tu huella dactilar o Face ID para acceder',
      );

      if (isAuthenticated) {
        // User is already authenticated via biometrics, just update state
        AppLogger.info('Biometric authentication successful');
        return true;
      } else {
        AppLogger.warning('Biometric authentication failed');
        return false;
      }
    } catch (e) {
      AppLogger.error('Biometric authentication error', e);
      return false;
    }
  }

  Future<void> enableBiometricAuth() async {
    if (!AppConfig.enableBiometricAuth) return;

    try {
      final canAuthenticate = await _localAuth.canCheckBiometrics;
      if (canAuthenticate) {
        AppConfig.biometricEnabled = true;
        AppLogger.info('Biometric authentication enabled');
      }
    } catch (e) {
      AppLogger.error('Failed to enable biometric auth', e);
    }
  }

  Future<void> disableBiometricAuth() async {
    try {
      AppConfig.biometricEnabled = false;
      AppLogger.info('Biometric authentication disabled');
    } catch (e) {
      AppLogger.error('Failed to disable biometric auth', e);
    }
  }

  void completeOnboarding() {
    AppConfig.isFirstTime = false;
    state = state.copyWith(isFirstTime: false);
    AppLogger.info('Onboarding completed');
  }

  void clearError() {
    state = state.copyWith(error: null);
  }

  Future<void> _fetchUserProfile() async {
    try {
      final response = await _apiService.get('/auth/profile');

      if (response.statusCode == 200) {
        final user = User.fromJson(response.data);

        // Save user to local storage
        await HiveService.saveUser(user);

        state = state.copyWith(
          user: user,
          isAuthenticated: true,
          isLoading: false,
          status: AuthStatus.authenticated,
        );

        AppLogger.info('User profile fetched successfully');
      } else {
        throw Exception('Failed to fetch user profile');
      }
    } catch (e) {
      AppLogger.error('Failed to fetch user profile', e);
      rethrow;
    }
  }

  Future<void> _saveTokens(String accessToken, String refreshToken) async {
    try {
      // Save to app config (SharedPreferences)
      AppConfig.authToken = accessToken;
      AppConfig.refreshToken = refreshToken;

      // Save to Hive for additional redundancy
      await HiveService.saveAuthToken(accessToken);
      await HiveService.saveRefreshToken(refreshToken);

      AppLogger.debug('Auth tokens saved successfully');
    } catch (e) {
      AppLogger.error('Failed to save auth tokens', e);
      rethrow;
    }
  }

  Future<void> _clearAuth() async {
    try {
      // Clear tokens from app config
      await AppConfig.clearUserData();

      // Clear from Hive
      await HiveService.clearAuthTokens();
      await HiveService.clearUser();

      // Reset state
      state = state.copyWith(
        user: null,
        isAuthenticated: false,
        isLoading: false,
        error: null,
        status: AuthStatus.unauthenticated,
      );

      AppLogger.info('Authentication data cleared');
    } catch (e) {
      AppLogger.error('Failed to clear auth data', e);
    }
  }
}

// Provider
final authProvider = StateNotifierProvider<AuthNotifier, AuthState>((ref) {
  return AuthNotifier();
});
