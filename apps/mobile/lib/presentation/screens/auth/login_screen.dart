import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../app/theme.dart';
import '../../../core/constants/route_constants.dart';
import '../../../core/config/app_config.dart';
import '../../../data/local/hive_service.dart';
import '../../../data/models/user.dart';
import '../../providers/google_auth_provider.dart';
import '../../providers/auth_provider.dart';

class LoginScreen extends ConsumerWidget {
  const LoginScreen({super.key});

  Future<void> _handleGoogleLogin(BuildContext context, WidgetRef ref) async {
    try {
      print('🔵 Starting Google Sign-In process...');
      await ref.read(googleAuthProvider.notifier).signInWithGoogle();

      print('🔵 Google Sign-In completed, checking auth state...');
      final googleAuthState = ref.read(googleAuthProvider);
      print('🔵 Auth state: ${googleAuthState.isAuthenticated ? "AUTHENTICATED" : "NOT AUTHENTICATED"}');

      if (googleAuthState.isAuthenticated && context.mounted) {
        print('🔵 User is authenticated, preparing navigation...');
        // Google Sign-In successful, now update the main authProvider
        // Save token to AppConfig so authProvider can pick it up
        if (googleAuthState.authResponse != null) {
          final authResponse = googleAuthState.authResponse!;

          // Save token to AppConfig
          AppConfig.authToken = authResponse.token;

          // Create and save user object
          // Map role string to UserType enum
          UserType userType = UserType.buyer; // default
          if (authResponse.role == 'agent') {
            userType = UserType.agent;
          } else if (authResponse.role == 'owner') {
            userType = UserType.owner;
          } else if (authResponse.role == 'admin') {
            userType = UserType.admin;
          }

          final user = User(
            id: authResponse.id,
            email: authResponse.email,
            firstName: authResponse.email.split('@')[0],
            lastName: '',
            phone: null,
            cedula: null,
            type: userType,
            status: UserStatus.active,
            preferences: const Preferences(),
            createdAt: DateTime.now(),
            updatedAt: DateTime.now(),
            emailVerified: true,
          );

          print('🔵 Saving user and token to Hive...');
          await HiveService.saveUser(user);
          await HiveService.saveAuthToken(authResponse.token);
          print('🔵 User and token saved successfully');

          // Give SharedPreferences time to persist
          await Future.delayed(const Duration(milliseconds: 100));

          print('🔵 Invalidating authProvider...');
          // Invalidate authProvider to reload with new token
          ref.invalidate(authProvider);

          // Wait a bit for provider to reinitialize
          await Future.delayed(const Duration(milliseconds: 200));
          print('🔵 AuthProvider invalidated');
        }

        if (context.mounted) {
          print('🔵 Context is mounted, navigating to home...');
          // Navigate to home
          context.go(RouteConstants.home);
          print('🔵 Navigation to home initiated');
        } else {
          print('🔴 ERROR: Context not mounted, cannot navigate');
        }
      } else if (googleAuthState.hasError && context.mounted) {
        print('🔴 ERROR: Google auth has error: ${googleAuthState.errorMessage}');
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text(
              googleAuthState.errorMessage ?? 'Error al iniciar sesión con Google',
            ),
            backgroundColor: AppTheme.errorColor,
          ),
        );
      } else {
        print('🔴 ERROR: Auth state is neither authenticated nor error');
        print('🔴 isAuthenticated: ${googleAuthState.isAuthenticated}');
        print('🔴 hasError: ${googleAuthState.hasError}');
      }
    } catch (error, stackTrace) {
      print('🔴 EXCEPTION in _handleGoogleLogin: $error');
      print('🔴 Stack trace: $stackTrace');
      if (context.mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text('Error: ${error.toString()}'),
            backgroundColor: AppTheme.errorColor,
          ),
        );
      }
    }
  }

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final authState = ref.watch(googleAuthProvider);

    return Scaffold(
      backgroundColor: Colors.white,
      body: SafeArea(
        child: Padding(
          padding: const EdgeInsets.all(24),
          child: Column(
            mainAxisAlignment: MainAxisAlignment.center,
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              // Logo and welcome section
              Column(
                children: [
                  // Logo
                  Container(
                    width: 100,
                    height: 100,
                    decoration: BoxDecoration(
                      color: AppTheme.primaryColor,
                      borderRadius: BorderRadius.circular(20),
                      boxShadow: [
                        BoxShadow(
                          color: AppTheme.primaryColor.withOpacity(0.3),
                          blurRadius: 20,
                          offset: const Offset(0, 8),
                        ),
                      ],
                    ),
                    child: const Icon(
                      Icons.home_work_rounded,
                      size: 50,
                      color: AppTheme.textPrimary,
                    ),
                  ),

                  const SizedBox(height: 32),

                  // Welcome text
                  Text(
                    '¡Bienvenido a NiceHouse!',
                    style: Theme.of(context).textTheme.headlineMedium?.copyWith(
                          color: AppTheme.textPrimary,
                          fontWeight: FontWeight.bold,
                        ),
                    textAlign: TextAlign.center,
                  ),

                  const SizedBox(height: 12),

                  Text(
                    'Tu plataforma inmobiliaria en República Dominicana',
                    style: Theme.of(context).textTheme.bodyLarge?.copyWith(
                          color: AppTheme.textSecondary,
                        ),
                    textAlign: TextAlign.center,
                  ),
                ],
              ),

              const SizedBox(height: 64),

              // Google Sign-In button
              ElevatedButton.icon(
                onPressed: authState.isLoading
                    ? null
                    : () => _handleGoogleLogin(context, ref),
                icon: authState.isLoading
                    ? const SizedBox(
                        width: 20,
                        height: 20,
                        child: CircularProgressIndicator(
                          strokeWidth: 2,
                          valueColor: AlwaysStoppedAnimation<Color>(Colors.white),
                        ),
                      )
                    : Image.asset(
                        'assets/icons/google_logo.png',
                        width: 24,
                        height: 24,
                        errorBuilder: (context, error, stackTrace) {
                          return const Icon(
                            Icons.g_mobiledata,
                            size: 28,
                            color: Colors.white,
                          );
                        },
                      ),
                label: Text(
                  authState.isLoading
                      ? 'Iniciando sesión...'
                      : 'Continuar con Google',
                  style: const TextStyle(
                    fontSize: 16,
                    fontWeight: FontWeight.w600,
                  ),
                ),
                style: ElevatedButton.styleFrom(
                  backgroundColor: AppTheme.primaryColor,
                  foregroundColor: Colors.white,
                  padding: const EdgeInsets.symmetric(vertical: 16),
                  shape: RoundedRectangleBorder(
                    borderRadius: BorderRadius.circular(12),
                  ),
                  elevation: 2,
                ),
              ),

              const SizedBox(height: 24),

              // Info text
              Text(
                'Al continuar, aceptas nuestros Términos de Servicio y Política de Privacidad',
                style: Theme.of(context).textTheme.bodySmall?.copyWith(
                      color: AppTheme.textTertiary,
                    ),
                textAlign: TextAlign.center,
              ),
            ],
          ),
        ),
      ),
    );
  }
}
