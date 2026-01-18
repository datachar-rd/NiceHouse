import 'dart:io' show Platform;

import 'package:dio/dio.dart';
import 'package:google_sign_in/google_sign_in.dart';

import '../../core/config/app_config.dart';
import '../../core/config/google_config.dart';
import '../../core/utils/app_logger.dart';
import '../models/auth_response_model.dart';
import '../models/google_user_model.dart';

/// Service for Google OAuth authentication
class GoogleAuthService {
  late final GoogleSignIn _googleSignIn;
  final Dio _dio;

  GoogleAuthService({Dio? dio}) : _dio = dio ?? Dio() {
    // On Android, clientId must be null - it uses SHA-1 fingerprint from Google Cloud Console
    // On iOS, we need to explicitly provide the iOS client ID
    _googleSignIn = GoogleSignIn(
      clientId: Platform.isIOS ? GoogleConfig.iosClientId : null,
      serverClientId: GoogleConfig.webClientId,
      scopes: GoogleConfig.scopes,
    );
  }

  /// Sign in with Google
  ///
  /// Returns [GoogleUserModel] if successful, null otherwise
  Future<GoogleUserModel?> signInWithGoogle() async {
    try {
      // Trigger Google Sign-In flow
      final GoogleSignInAccount? account = await _googleSignIn.signIn();

      if (account == null) {
        // User canceled the sign-in
        AppLogger.info('Google Sign-In canceled by user');
        return null;
      }

      // Get authentication details
      final GoogleSignInAuthentication authentication =
          await account.authentication;

      final String? idToken = authentication.idToken;

      if (idToken == null) {
        AppLogger.error('Failed to get Google ID token');
        throw Exception('No se pudo obtener el token de Google');
      }

      // Create Google user model
      final googleUser = GoogleUserModel(
        id: account.id,
        email: account.email,
        displayName: account.displayName ?? account.email,
        photoUrl: account.photoUrl,
        idToken: idToken,
      );

      AppLogger.info('Google Sign-In successful: ${googleUser.email}');
      return googleUser;
    } catch (error) {
      AppLogger.error('Google Sign-In failed', error);
      rethrow;
    }
  }

  /// Send Google user data to backend for authentication
  ///
  /// Returns [AuthResponse] with access and refresh tokens
  Future<AuthResponse> sendTokenToBackend(GoogleUserModel googleUser) async {
    try {
      final String apiUrl = AppConfig.apiUrl;
      final String endpoint = '${apiUrl}${GoogleConfig.authEndpoint}';

      AppLogger.info('Sending Google user to backend: $endpoint');

      final response = await _dio.post(
        endpoint,
        data: {
          'id_token': googleUser.idToken,
          'email': googleUser.email,
          'google_id': googleUser.id,
          'name': googleUser.displayName,
          'picture': googleUser.photoUrl,
        },
        options: Options(
          headers: {'Content-Type': 'application/json'},
          validateStatus: (status) => status! < 500,
        ),
      );

      if (response.statusCode == 200 || response.statusCode == 201) {
        final authResponse = AuthResponse.fromJson(response.data);
        AppLogger.info('Backend authentication successful');
        return authResponse;
      } else {
        final errorMessage = response.data['detail'] ?? 'Error de autenticación';
        AppLogger.error('Backend authentication failed: $errorMessage');
        throw Exception(errorMessage);
      }
    } on DioException catch (e) {
      AppLogger.error('Network error during authentication', e);
      if (e.type == DioExceptionType.connectionTimeout ||
          e.type == DioExceptionType.receiveTimeout) {
        throw Exception('Tiempo de espera agotado. Verifica tu conexión.');
      } else if (e.type == DioExceptionType.connectionError) {
        throw Exception('Error de conexión. Verifica tu internet.');
      } else {
        throw Exception('Error de red: ${e.message}');
      }
    } catch (error) {
      AppLogger.error('Unexpected error during backend authentication', error);
      rethrow;
    }
  }

  /// Complete Google Sign-In flow (sign in + backend authentication)
  ///
  /// Returns [AuthResponse] with tokens and user data
  Future<AuthResponse> authenticate() async {
    // Step 1: Sign in with Google
    final googleUser = await signInWithGoogle();

    if (googleUser == null) {
      throw Exception('Inicio de sesión cancelado');
    }

    // Step 2: Send Google user data to backend
    final authResponse = await sendTokenToBackend(googleUser);

    return authResponse;
  }

  /// Sign out from Google
  Future<void> signOut() async {
    try {
      await _googleSignIn.signOut();
      AppLogger.info('Google Sign-Out successful');
    } catch (error) {
      AppLogger.error('Google Sign-Out failed', error);
      rethrow;
    }
  }

  /// Check if user is currently signed in
  Future<bool> isSignedIn() async {
    return await _googleSignIn.isSignedIn();
  }

  /// Get current signed-in user (without triggering sign-in flow)
  Future<GoogleSignInAccount?> getCurrentUser() async {
    return _googleSignIn.currentUser;
  }
}
