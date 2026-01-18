class RouteConstants {
  // Auth Routes
  static const String splash = '/splash';
  static const String onboarding = '/onboarding';
  static const String login = '/login';
  static const String register = '/register';
  static const String forgotPassword = '/forgot-password';

  // Main Navigation Routes
  static const String home = '/home';
  static const String search = '/search';
  static const String favorites = '/favorites';
  static const String profile = '/profile';

  // Property Routes
  static const String properties = '/properties';
  static const String propertyDetail = '/properties/:id';
  static const String featuredProperties = '/properties/featured';
  static const String recentProperties = '/properties/recent';

  // Dashboard Routes
  static const String portfolio = '/portfolio';
  static const String addPortfolioProperty = '/portfolio/add';
  static const String portfolioPropertyDetail = '/portfolio/:id';
  static const String editPortfolioProperty = '/portfolio/:id/edit';
  static const String analytics = '/dashboard/analytics';

  // Portfolio utility methods
  static String portfolioPropertyDetailPath(String id) => '/portfolio/$id';
  static String editPortfolioPropertyPath(String id) => '/portfolio/$id/edit';

  // Tour Routes
  static const String tourRequest = '/tours/request';
  static const String tourManagement = '/tours/management';
  static const String userTours = '/tours/my-tours';
  static const String tourFeedback = '/tours/:tourId/feedback';

  // Utility Methods
  static String propertyDetailPath(String id) => '/properties/$id';
  static String tourRequestPath(
    String propertyId, {
    String? title,
    String? address,
  }) {
    var path = '/tours/request/$propertyId';
    final params = <String>[];
    if (title != null) params.add('title=${Uri.encodeComponent(title)}');
    if (address != null) params.add('address=${Uri.encodeComponent(address)}');
    if (params.isNotEmpty) path += '?${params.join('&')}';
    return path;
  }

  static String tourFeedbackPath(String tourId) => '/tours/$tourId/feedback';

  // Route Names (for navigation)
  static const String splashName = 'splash';
  static const String onboardingName = 'onboarding';
  static const String loginName = 'login';
  static const String registerName = 'register';
  static const String forgotPasswordName = 'forgot-password';
  static const String homeName = 'home';
  static const String searchName = 'search';
  static const String favoritesName = 'favorites';
  static const String profileName = 'profile';
  static const String propertiesName = 'properties';
  static const String propertyDetailName = 'property-detail';
  static const String featuredPropertiesName = 'featured-properties';
  static const String recentPropertiesName = 'recent-properties';
  static const String portfolioName = 'portfolio';
  static const String addPortfolioPropertyName = 'add-portfolio-property';
  static const String portfolioPropertyDetailName = 'portfolio-property-detail';
  static const String editPortfolioPropertyName = 'edit-portfolio-property';
  static const String analyticsName = 'analytics';
  static const String tourRequestName = 'tour-request';
  static const String tourManagementName = 'tour-management';
  static const String userToursName = 'user-tours';
  static const String tourFeedbackName = 'tour-feedback';

  // Property Creation Routes
  static const String createProperty = '/properties/create';
  static const String createPropertyName = 'create-property';
  static const String myListings = '/properties/my-listings';
  static const String myListingsName = 'my-listings';
}
