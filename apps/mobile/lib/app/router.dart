import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../core/constants/route_constants.dart';
import '../presentation/providers/auth_provider.dart';
import '../presentation/screens/splash/splash_screen.dart';
import '../presentation/screens/onboarding/onboarding_screen.dart';
import '../presentation/screens/auth/login_screen.dart';
import '../presentation/screens/auth/register_screen.dart';
import '../presentation/screens/auth/forgot_password_screen.dart';
import '../presentation/screens/home/home_screen.dart';
import '../presentation/screens/properties/property_list_screen.dart';
import '../presentation/screens/properties/property_detail_screen.dart';
import '../presentation/screens/properties/filtered_properties_screen.dart';
import '../presentation/providers/properties_provider.dart';
import '../presentation/screens/search/search_screen.dart';
import '../presentation/screens/profile/profile_screen.dart';
import '../presentation/screens/favorites/favorites_screen.dart';
import '../presentation/screens/tours/tour_request_screen.dart';
import '../presentation/screens/tours/tour_management_screen.dart';
import '../presentation/screens/tours/user_tours_screen.dart';
import '../presentation/screens/tours/tour_feedback_screen.dart';
import '../presentation/screens/portfolio/portfolio_screen.dart';
import '../presentation/screens/portfolio/portfolio_property_detail_screen.dart';
import '../presentation/screens/portfolio/edit_portfolio_property_screen.dart';
import '../presentation/screens/analytics/analytics_screen.dart';
import '../presentation/screens/portfolio/add_portfolio_property_screen.dart';
import '../presentation/screens/properties/create_property_screen.dart';
import '../presentation/widgets/bottom_navigation_wrapper.dart';
import '../data/models/tour.dart';

final routerProvider = Provider<GoRouter>((ref) {
  final authState = ref.watch(authProvider);

  return GoRouter(
    initialLocation: RouteConstants.splash,
    debugLogDiagnostics: true,

    redirect: (context, state) {
      final isAuthenticated = authState.isAuthenticated;
      final isOnboarding = authState.isFirstTime;
      final currentPath = state.matchedLocation;

      // Handle splash screen logic
      if (currentPath == RouteConstants.splash) {
        return null; // Stay on splash
      }

      // Handle onboarding flow
      if (isOnboarding && !currentPath.startsWith('/onboarding')) {
        return RouteConstants.onboarding;
      }

      // Handle authentication flow
      if (!isAuthenticated &&
          !_isAuthRoute(currentPath) &&
          !_isPublicRoute(currentPath)) {
        return RouteConstants.login;
      }

      // Handle authenticated user accessing auth pages
      if (isAuthenticated && _isAuthRoute(currentPath)) {
        return RouteConstants.home;
      }

      return null; // No redirect needed
    },

    routes: [
      // Splash Screen
      GoRoute(
        path: RouteConstants.splash,
        name: 'splash',
        builder: (context, state) => const SplashScreen(),
      ),

      // Onboarding
      GoRoute(
        path: RouteConstants.onboarding,
        name: 'onboarding',
        builder: (context, state) => const OnboardingScreen(),
      ),

      // Authentication Routes
      GoRoute(
        path: RouteConstants.login,
        name: 'login',
        builder: (context, state) => const LoginScreen(),
      ),
      GoRoute(
        path: RouteConstants.register,
        name: 'register',
        builder: (context, state) => const RegisterScreen(),
      ),
      GoRoute(
        path: RouteConstants.forgotPassword,
        name: 'forgot-password',
        builder: (context, state) => const ForgotPasswordScreen(),
      ),

      // Portfolio Add Route (must be before ShellRoute to match first)
      GoRoute(
        path: RouteConstants.addPortfolioProperty,
        name: RouteConstants.addPortfolioPropertyName,
        builder: (context, state) => const AddPortfolioPropertyScreen(),
      ),

      // Portfolio Property Detail Route
      GoRoute(
        path: '${RouteConstants.portfolio}/:id',
        name: RouteConstants.portfolioPropertyDetailName,
        builder: (context, state) {
          final propertyId = state.pathParameters['id']!;
          return PortfolioPropertyDetailScreen(propertyId: propertyId);
        },
      ),

      // Portfolio Property Edit Route
      GoRoute(
        path: '${RouteConstants.portfolio}/:id/edit',
        name: RouteConstants.editPortfolioPropertyName,
        builder: (context, state) {
          final propertyId = state.pathParameters['id']!;
          return EditPortfolioPropertyScreen(propertyId: propertyId);
        },
      ),

      // Main App Shell with Bottom Navigation
      ShellRoute(
        builder: (context, state, child) =>
            BottomNavigationWrapper(child: child),
        routes: [
          GoRoute(
            path: RouteConstants.home,
            name: 'home',
            pageBuilder: (context, state) =>
                const NoTransitionPage(child: HomeScreen()),
          ),
          GoRoute(
            path: RouteConstants.search,
            name: 'search',
            pageBuilder: (context, state) =>
                const NoTransitionPage(child: SearchScreen()),
          ),
          GoRoute(
            path: RouteConstants.portfolio,
            name: 'portfolio',
            pageBuilder: (context, state) =>
                const NoTransitionPage(child: PortfolioScreen()),
          ),
          GoRoute(
            path: RouteConstants.profile,
            name: 'profile',
            pageBuilder: (context, state) =>
                const NoTransitionPage(child: ProfileScreen()),
          ),
        ],
      ),

      // Properties Routes (outside shell for full-screen experience)
      GoRoute(
        path: RouteConstants.properties,
        name: 'properties',
        builder: (context, state) {
          // Read query parameters from URL
          final queryParams = state.uri.queryParameters;
          final filters = PropertiesFilters(
            q: queryParams['q'],
            city: queryParams['location'],
            type: queryParams['type'],
            transaction: queryParams['transaction'],
            minPrice: int.tryParse(queryParams['min_price'] ?? ''),
            maxPrice: int.tryParse(queryParams['max_price'] ?? ''),
          );
          return PropertyListScreen(initialFilters: filters);
        },
      ),
      GoRoute(
        path: RouteConstants.featuredProperties,
        name: RouteConstants.featuredPropertiesName,
        builder: (context, state) => const FilteredPropertiesScreen(
          title: 'Propiedades Destacadas',
          filters: PropertiesFilters(featured: true),
        ),
      ),
      GoRoute(
        path: RouteConstants.recentProperties,
        name: RouteConstants.recentPropertiesName,
        builder: (context, state) => const FilteredPropertiesScreen(
          title: 'Propiedades Recientes',
          filters: PropertiesFilters(sort: '-created_at'),
        ),
      ),
      // Property Creation Route - must be BEFORE /:id to avoid matching "create" as an id
      GoRoute(
        path: RouteConstants.createProperty,
        name: RouteConstants.createPropertyName,
        builder: (context, state) => const CreatePropertyScreen(),
      ),
      GoRoute(
        path: '${RouteConstants.properties}/:id',
        name: 'property-detail',
        builder: (context, state) {
          final propertyId = state.pathParameters['id']!;
          return PropertyDetailScreen(propertyId: propertyId);
        },
      ),

      // Tour Routes
      GoRoute(
        path: '/tours/request/:propertyId',
        name: 'tour-request',
        builder: (context, state) {
          final propertyId = state.pathParameters['propertyId']!;
          final propertyTitle =
              state.uri.queryParameters['title'] ?? 'Propiedad';
          final propertyAddress = state.uri.queryParameters['address'] ?? '';
          return TourRequestScreen(
            propertyId: propertyId,
            propertyTitle: propertyTitle,
            propertyAddress: propertyAddress,
          );
        },
      ),
      GoRoute(
        path: '/tours/management',
        name: 'tour-management',
        builder: (context, state) => const TourManagementScreen(),
      ),
      GoRoute(
        path: '/tours/my-tours',
        name: 'user-tours',
        builder: (context, state) => const UserToursScreen(),
      ),
      GoRoute(
        path: '/tours/:tourId/feedback',
        name: 'tour-feedback',
        builder: (context, state) {
          final tourId = state.pathParameters['tourId']!;
          // In a real app, you'd fetch the tour data here
          // For now, we'll pass a placeholder tour
          return TourFeedbackScreen(
            tour: Tour(
              id: tourId,
              propertyId: 'property-id',
              requesterId: 'requester-id',
              ownerId: 'owner-id',
              tourType: TourType.presencial,
              status: TourStatus.completed,
              scheduledAt: DateTime.now(),
              durationMinutes: 60,
              createdAt: DateTime.now(),
              updatedAt: DateTime.now(),
            ),
          );
        },
      ),

      // Favorites Route (accessible from Profile)
      GoRoute(
        path: RouteConstants.favorites,
        name: 'favorites',
        builder: (context, state) => const FavoritesScreen(),
      ),

      // Dashboard Routes
      GoRoute(
        path: RouteConstants.analytics,
        name: RouteConstants.analyticsName,
        builder: (context, state) => const AnalyticsScreen(),
      ),
    ],

    errorPageBuilder: (context, state) => MaterialPage(
      key: state.pageKey,
      child: Scaffold(
        body: Center(
          child: Column(
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              const Icon(Icons.error_outline, size: 64, color: Colors.red),
              const SizedBox(height: 16),
              Text(
                'Página no encontrada',
                style: Theme.of(context).textTheme.headlineSmall,
              ),
              const SizedBox(height: 8),
              Text(
                'La página que buscas no existe',
                style: Theme.of(context).textTheme.bodyMedium,
              ),
              const SizedBox(height: 24),
              ElevatedButton(
                onPressed: () => context.go(RouteConstants.home),
                child: const Text('Volver al inicio'),
              ),
            ],
          ),
        ),
      ),
    ),
  );
});

bool _isAuthRoute(String path) {
  const authRoutes = [
    RouteConstants.login,
    RouteConstants.register,
    RouteConstants.forgotPassword,
  ];
  return authRoutes.contains(path);
}

bool _isPublicRoute(String path) {
  const publicRoutes = [RouteConstants.splash, RouteConstants.onboarding];
  return publicRoutes.contains(path) || _isAuthRoute(path);
}
