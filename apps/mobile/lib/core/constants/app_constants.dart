import 'package:flutter/material.dart';

class AppConstants {
  static const String appName = 'NiceHouse RD';
  static const String appVersion = '1.0.0';
  static const String appBuildNumber = '1';

  // API Configuration
  static const String baseUrl = 'https://api.nicehouse.do';
  static const String apiVersion = 'v1';
  static const String apiTimeout = '30';

  // Storage Keys
  static const String tokenKey = 'auth_token';
  static const String refreshTokenKey = 'refresh_token';
  static const String userDataKey = 'user_data';
  static const String firstTimeKey = 'first_time';
  static const String biometricEnabledKey = 'biometric_enabled';
  static const String languageKey = 'language';
  static const String themeKey = 'theme_mode';

  // Hive Box Names
  static const String authBoxName = 'auth_box';
  static const String userBoxName = 'user_box';
  static const String propertiesBoxName = 'properties_box';
  static const String favoritesBoxName = 'favorites_box';
  static const String searchBoxName = 'search_box';

  // Default Values
  static const int defaultPageSize = 20;
  static const int maxImageUploadSize = 5 * 1024 * 1024; // 5MB
  static const int maxImagesPerProperty = 10;
  static const double defaultLatitude = 18.4861; // Santo Domingo
  static const double defaultLongitude = -69.9312; // Santo Domingo
  static const double defaultZoom = 12.0;

  // Dominican Republic Specific
  static const String countryCode = 'DO';
  static const String currencyCode = 'DOP';
  static const String currencySymbol = 'RD\$';
  static const String phonePrefix = '+1';
  static const String cedulaPattern = r'^\d{3}-?\d{7}-?\d{1}$';
  static const String phonePattern = r'^\+1\d{10}$';

  // Map Configuration
  static const String mapTileUrl =
      'https://tile.openstreetmap.org/{z}/{x}/{y}.png';
  static const String mapAttribution = '© OpenStreetMap contributors';
  static const double drMinLatitude = 17.5;
  static const double drMaxLatitude = 19.9;
  static const double drMinLongitude = -72.0;
  static const double drMaxLongitude = -68.3;

  // Dominican Colors (inspired by flag)
  static const int dominicanRedColor = 0xFFCE1126;
  static const int dominicanBlueColor = 0xFF002D62;
  static const int dominicanGoldColor = 0xFFFFD700;

  // Dominican color scheme
  static const DominicanColors dominicanColors = DominicanColors(
    primary: Color(dominicanBlueColor),
    secondary: Color(dominicanRedColor),
    accent: Color(dominicanGoldColor),
    success: Color(0xFF28A745),
    warning: Color(0xFFFFC107),
    error: Color(0xFFDC3545),
    info: Color(0xFF17A2B8),
  );

  // Major Dominican Cities
  static const Map<String, Map<String, double>> majorCities = {
    'Santo Domingo': {'lat': 18.4861, 'lng': -69.9312},
    'Santiago': {'lat': 19.4515, 'lng': -70.6969},
    'Puerto Plata': {'lat': 19.7930, 'lng': -70.6869},
    'Punta Cana': {'lat': 18.5601, 'lng': -68.3725},
    'La Romana': {'lat': 18.4273, 'lng': -68.9728},
    'Samaná': {'lat': 19.2044, 'lng': -69.3365},
    'Barahona': {'lat': 18.2208, 'lng': -71.0728},
    'Monte Cristi': {'lat': 19.8512, 'lng': -71.6440},
  };

  // Dominican Provinces
  static const List<String> dominicanProvinces = [
    'Distrito Nacional',
    'Azua',
    'Bahoruco',
    'Barahona',
    'Dajabón',
    'Duarte',
    'Elías Piña',
    'El Seibo',
    'Espaillat',
    'Hato Mayor',
    'Hermanas Mirabal',
    'Independencia',
    'La Altagracia',
    'La Romana',
    'La Vega',
    'María Trinidad Sánchez',
    'Monseñor Nouel',
    'Monte Cristi',
    'Monte Plata',
    'Pedernales',
    'Peravia',
    'Puerto Plata',
    'Samaná',
    'San Cristóbal',
    'San José de Ocoa',
    'San Juan',
    'San Pedro de Macorís',
    'Sánchez Ramírez',
    'Santiago',
    'Santiago Rodríguez',
    'Santo Domingo',
    'Valverde',
  ];

  // Property Types
  static const List<Map<String, String>> propertyTypes = [
    {'value': 'casa', 'label': 'Casa'},
    {'value': 'apartamento', 'label': 'Apartamento'},
    {'value': 'villa', 'label': 'Villa'},
    {'value': 'penthouse', 'label': 'Penthouse'},
    {'value': 'terreno', 'label': 'Terreno'},
    {'value': 'local_comercial', 'label': 'Local Comercial'},
    {'value': 'oficina', 'label': 'Oficina'},
    {'value': 'finca', 'label': 'Finca'},
  ];

  // Price Ranges for Sale (in DOP)
  static const List<Map<String, dynamic>> salePriceRanges = [
    {'min': 0, 'max': 1000000, 'label': 'Hasta RD\$1M'},
    {'min': 1000000, 'max': 3000000, 'label': 'RD\$1M - RD\$3M'},
    {'min': 3000000, 'max': 5000000, 'label': 'RD\$3M - RD\$5M'},
    {'min': 5000000, 'max': 10000000, 'label': 'RD\$5M - RD\$10M'},
    {'min': 10000000, 'max': null, 'label': 'Más de RD\$10M'},
  ];

  // Price Ranges for Rent (in DOP)
  static const List<Map<String, dynamic>> rentPriceRanges = [
    {'min': 0, 'max': 15000, 'label': 'Hasta RD\$15K'},
    {'min': 15000, 'max': 30000, 'label': 'RD\$15K - RD\$30K'},
    {'min': 30000, 'max': 50000, 'label': 'RD\$30K - RD\$50K'},
    {'min': 50000, 'max': 100000, 'label': 'RD\$50K - RD\$100K'},
    {'min': 100000, 'max': null, 'label': 'Más de RD\$100K'},
  ];

  // Image Configurations
  static const String placeholderImage =
      'assets/images/placeholder_property.png';
  static const String logoImage = 'assets/images/logo.png';
  static const String logoWhiteImage = 'assets/images/logo_white.png';

  // Animation Durations
  static const Duration shortAnimationDuration = Duration(milliseconds: 200);
  static const Duration mediumAnimationDuration = Duration(milliseconds: 400);
  static const Duration longAnimationDuration = Duration(milliseconds: 600);

  // Pagination
  static const int minSearchLength = 2;
  static const int debounceDelayMs = 500;

  // Error Messages
  static const String genericErrorMessage = 'Ha ocurrido un error inesperado';
  static const String networkErrorMessage =
      'Error de conexión. Verifica tu internet';
  static const String timeoutErrorMessage =
      'La conexión ha expirado. Intenta de nuevo';
  static const String unauthorizedErrorMessage =
      'Sesión expirada. Inicia sesión nuevamente';

  // Success Messages
  static const String loginSuccessMessage = 'Bienvenido a NiceHouse RD';
  static const String logoutSuccessMessage = 'Has cerrado sesión correctamente';
  static const String propertyFavoritedMessage =
      'Propiedad agregada a favoritos';
  static const String propertyUnfavoritedMessage =
      'Propiedad removida de favoritos';

  // Feature Flags
  static const bool enableBiometricAuth = true;
  static const bool enablePushNotifications = true;
  static const bool enableAnalytics = true;
  static const bool enableCrashReporting = true;
  static const bool enableDarkMode = false;

  // Social Media
  static const String facebookUrl = 'https://facebook.com/nicehouserd';
  static const String instagramUrl = 'https://instagram.com/nicehouserd';
  static const String twitterUrl = 'https://twitter.com/nicehouserd';
  static const String whatsappNumber = '+18094567890';

  // Contact Information
  static const String supportEmail = 'soporte@nicehouse.do';
  static const String supportPhone = '+1-809-456-7890';
  static const String companyAddress =
      'Av. Winston Churchill, Santo Domingo, República Dominicana';

  // Legal
  static const String privacyPolicyUrl = 'https://nicehouse.do/privacidad';
  static const String termsOfServiceUrl = 'https://nicehouse.do/terminos';

  // App Store URLs
  static const String appStoreUrl =
      'https://apps.apple.com/app/nicehouse-rd/id123456789';
  static const String playStoreUrl =
      'https://play.google.com/store/apps/details?id=com.nicehouse.rd';

  // Utility Methods
  static String formatPrice(double price) {
    if (price >= 1000000) {
      return '$currencySymbol${(price / 1000000).toStringAsFixed(1)}M';
    } else if (price >= 1000) {
      return '$currencySymbol${(price / 1000).toStringAsFixed(0)}K';
    } else {
      return '$currencySymbol${price.toStringAsFixed(0)}';
    }
  }

  static bool isInDominicanRepublic(double latitude, double longitude) {
    return latitude >= drMinLatitude &&
        latitude <= drMaxLatitude &&
        longitude >= drMinLongitude &&
        longitude <= drMaxLongitude;
  }
}

/// Dominican Republic color scheme
class DominicanColors {
  final Color primary;
  final Color secondary;
  final Color accent;
  final Color success;
  final Color warning;
  final Color error;
  final Color info;

  const DominicanColors({
    required this.primary,
    required this.secondary,
    required this.accent,
    required this.success,
    required this.warning,
    required this.error,
    required this.info,
  });
}
