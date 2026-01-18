import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../core/config/app_config.dart';
import '../../../core/constants/route_constants.dart';
import '../../../app/theme.dart';
import '../../providers/google_auth_provider.dart';

/// Splash screen that ensures app is properly initialized before showing login
class SplashScreen extends ConsumerStatefulWidget {
  const SplashScreen({super.key});

  @override
  ConsumerState<SplashScreen> createState() => _SplashScreenState();
}

class _SplashScreenState extends ConsumerState<SplashScreen> {
  @override
  void initState() {
    super.initState();
    _initialize();
  }

  Future<void> _initialize() async {
    // Wait for AppConfig to be fully initialized
    while (!AppConfig.isInitialized) {
      await Future.delayed(const Duration(milliseconds: 100));
    }

    // Wait for SharedPreferences provider to be ready
    bool prefsReady = false;
    while (!prefsReady && mounted) {
      final prefsAsync = ref.read(sharedPreferencesProvider);
      prefsReady = prefsAsync.hasValue;
      if (!prefsReady) {
        await Future.delayed(const Duration(milliseconds: 100));
      }
    }

    // Small delay to show splash screen
    await Future.delayed(const Duration(milliseconds: 500));

    if (mounted) {
      context.go(RouteConstants.login);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: AppTheme.primaryColor,
      body: Center(
        child: Column(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            // App logo
            Container(
              width: 120,
              height: 120,
              decoration: BoxDecoration(
                color: Colors.white,
                borderRadius: BorderRadius.circular(24),
                boxShadow: [
                  BoxShadow(
                    color: Colors.black.withOpacity(0.1),
                    blurRadius: 20,
                    offset: const Offset(0, 10),
                  ),
                ],
              ),
              child: Icon(
                Icons.home_work_rounded,
                size: 60,
                color: AppTheme.primaryColor,
              ),
            ),

            const SizedBox(height: 32),

            // App name
            const Text(
              'NiceHouse RD',
              style: TextStyle(
                fontSize: 28,
                fontWeight: FontWeight.bold,
                color: Colors.white,
              ),
            ),

            const SizedBox(height: 48),

            // Loading indicator
            const CircularProgressIndicator(
              valueColor: AlwaysStoppedAnimation<Color>(Colors.white),
            ),
          ],
        ),
      ),
    );
  }
}
