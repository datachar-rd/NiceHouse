import 'dart:math';
import 'package:latlong2/latlong.dart';

/// Configuration for Amazon Location Service integration
class LocationConfig {
  // Dominican Republic bounds
  static const LatLngBounds dominicanRepublicBounds = LatLngBounds(
    LatLng(17.5, -72.0), // Southwest
    LatLng(19.9, -68.3), // Northeast
  );

  // Default map center (Santo Domingo)
  static const LatLng defaultCenter = LatLng(18.4861, -69.9312);

  // Default zoom levels
  static const double defaultZoom = 12.0;
  static const double minZoom = 8.0;
  static const double maxZoom = 18.0;
  static const double propertyDetailZoom = 16.0;
  static const double searchResultZoom = 14.0;

  // Search configuration
  static const double defaultSearchRadius = 10.0; // km
  static const double maxSearchRadius = 100.0; // km
  static const int maxSearchResults = 50;
  static const int maxPlaceResults = 20;

  // Location service configuration
  static const Duration locationTimeout = Duration(seconds: 10);
  static const Duration geocodingTimeout = Duration(seconds: 5);
  static const Duration routeTimeout = Duration(seconds: 10);

  // Cache configuration
  static const Duration geocodingCacheDuration = Duration(hours: 24);
  static const Duration routeCacheDuration = Duration(hours: 1);
  static const int maxCacheSize = 1000;

  // Dominican Republic specific places categories
  static const List<String> dominicanPlaceCategories = [
    'hospital',
    'school',
    'university',
    'bank',
    'supermarket',
    'pharmacy',
    'gas_station',
    'beach',
    'mall',
    'restaurant',
    'church',
    'police',
    'fire_station',
    'airport',
    'bus_station',
    'metro_station',
    'park',
    'museum',
    'hotel',
    'gym',
  ];

  // Major Dominican cities with coordinates
  static const Map<String, LatLng> majorCities = {
    'Santo Domingo': LatLng(18.4861, -69.9312),
    'Santiago': LatLng(19.4515, -70.6969),
    'Puerto Plata': LatLng(19.7930, -70.6869),
    'Punta Cana': LatLng(18.5601, -68.3725),
    'La Romana': LatLng(18.4273, -68.9728),
    'Samaná': LatLng(19.2044, -69.3365),
    'Barahona': LatLng(18.2208, -71.0728),
    'Monte Cristi': LatLng(19.8512, -71.6440),
    'San Pedro de Macorís': LatLng(18.4539, -69.2975),
    'La Vega': LatLng(19.2225, -70.5290),
    'Moca': LatLng(19.3932, -70.5255),
    'Higüey': LatLng(18.6151, -68.7075),
    'Boca Chica': LatLng(18.4500, -69.6167),
    'Juan Dolio': LatLng(18.4167, -69.4167),
    'Jarabacoa': LatLng(19.1167, -70.6333),
    'Constanza': LatLng(18.9167, -70.7500),
  };

  // Dominican provinces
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

  // Popular neighborhoods in major cities
  static const Map<String, List<String>> popularNeighborhoods = {
    'Santo Domingo': [
      'Zona Colonial',
      'Piantini',
      'Naco',
      'Bella Vista',
      'Gazcue',
      'Serrallés',
      'Los Cacicazgos',
      'Paraíso',
      'Mirador Sur',
      'Evaristo Morales',
      'La Esperilla',
      'Julieta Morales',
      'Los Prados',
      'Arroyo Hondo',
      'Los Ríos',
    ],
    'Santiago': [
      'Centro',
      'Los Jardines',
      'Cerros de Gurabo',
      'Jardines Metropolitanos',
      'Bella Vista',
      'Los Álamos',
      'Quintas del Norte',
      'Tamboril',
      'Villa Olga',
      'Reparto Universitario',
    ],
    'Puerto Plata': [
      'Centro',
      'Playa Dorada',
      'Costa Dorada',
      'Cofresí',
      'Maimón',
      'Costambar',
    ],
  };

  // Travel modes for routing
  static const List<String> travelModes = ['Car', 'Walking', 'Truck'];

  // Default travel mode
  static const String defaultTravelMode = 'Car';

  // Traffic patterns for major cities (rush hours)
  static const Map<String, List<Map<String, dynamic>>> trafficPatterns = {
    'Santo Domingo': [
      {'start': '07:00', 'end': '09:00', 'severity': 'high'},
      {'start': '12:00', 'end': '13:00', 'severity': 'medium'},
      {'start': '17:00', 'end': '19:00', 'severity': 'high'},
    ],
    'Santiago': [
      {'start': '07:30', 'end': '08:30', 'severity': 'medium'},
      {'start': '12:00', 'end': '13:00', 'severity': 'medium'},
      {'start': '17:30', 'end': '18:30', 'severity': 'medium'},
    ],
  };

  /// Check if coordinates are within Dominican Republic bounds
  static bool isInDominicanRepublic(LatLng coordinates) {
    return dominicanRepublicBounds.contains(coordinates);
  }

  /// Get the nearest major city to given coordinates
  static String? getNearestCity(LatLng coordinates) {
    if (!isInDominicanRepublic(coordinates)) {
      return null;
    }

    const distance = Distance();
    String? nearestCity;
    double minDistance = double.infinity;

    for (final entry in majorCities.entries) {
      final cityDistance = distance.as(
        LengthUnit.Kilometer,
        coordinates,
        entry.value,
      );

      if (cityDistance < minDistance) {
        minDistance = cityDistance;
        nearestCity = entry.key;
      }
    }

    return nearestCity;
  }

  /// Get city coordinates by name
  static LatLng? getCityCoordinates(String cityName) {
    return majorCities[cityName];
  }

  /// Get neighborhoods for a city
  static List<String> getNeighborhoods(String cityName) {
    return popularNeighborhoods[cityName] ?? [];
  }

  /// Check if current time is during rush hour for a city
  static bool isRushHour(String cityName, DateTime dateTime) {
    final patterns = trafficPatterns[cityName];
    if (patterns == null) return false;

    final timeString =
        '${dateTime.hour.toString().padLeft(2, '0')}:${dateTime.minute.toString().padLeft(2, '0')}';

    for (final pattern in patterns) {
      final start = pattern['start'] as String;
      final end = pattern['end'] as String;

      if (timeString.compareTo(start) >= 0 && timeString.compareTo(end) <= 0) {
        return true;
      }
    }

    return false;
  }

  /// Get traffic severity for a city at given time
  static String getTrafficSeverity(String cityName, DateTime dateTime) {
    final patterns = trafficPatterns[cityName];
    if (patterns == null) return 'low';

    final timeString =
        '${dateTime.hour.toString().padLeft(2, '0')}:${dateTime.minute.toString().padLeft(2, '0')}';

    for (final pattern in patterns) {
      final start = pattern['start'] as String;
      final end = pattern['end'] as String;

      if (timeString.compareTo(start) >= 0 && timeString.compareTo(end) <= 0) {
        return pattern['severity'] as String;
      }
    }

    return 'low';
  }

  /// Calculate appropriate zoom level based on radius
  static double getZoomForRadius(double radiusKm) {
    if (radiusKm <= 1) return 16.0;
    if (radiusKm <= 5) return 14.0;
    if (radiusKm <= 10) return 13.0;
    if (radiusKm <= 25) return 12.0;
    if (radiusKm <= 50) return 11.0;
    return 10.0;
  }

  /// Get bounds for a radius around a center point
  static LatLngBounds getBoundsForRadius(LatLng center, double radiusKm) {
    const kmPerDegree = 111.0; // Approximate km per degree
    final deltaLat = radiusKm / kmPerDegree;
    final deltaLng = radiusKm / (kmPerDegree * cos(center.latitude * pi / 180));

    return LatLngBounds(
      LatLng(center.latitude - deltaLat, center.longitude - deltaLng),
      LatLng(center.latitude + deltaLat, center.longitude + deltaLng),
    );
  }
}

/// Location service error types
enum LocationServiceError {
  permissionDenied,
  locationDisabled,
  timeout,
  networkError,
  outsideDominicanRepublic,
  geocodingFailed,
  routingFailed,
  unknown,
}

/// Location service error messages in Spanish
class LocationErrorMessages {
  static const Map<LocationServiceError, String> messages = {
    LocationServiceError.permissionDenied:
        'Permiso de ubicación denegado. Habilítalo en configuración.',
    LocationServiceError.locationDisabled:
        'Los servicios de ubicación están deshabilitados.',
    LocationServiceError.timeout:
        'Tiempo de espera agotado al obtener la ubicación.',
    LocationServiceError.networkError:
        'Error de conexión. Verifica tu internet.',
    LocationServiceError.outsideDominicanRepublic:
        'Tu ubicación está fuera de República Dominicana.',
    LocationServiceError.geocodingFailed:
        'No se pudo encontrar la dirección especificada.',
    LocationServiceError.routingFailed: 'No se pudo calcular la ruta.',
    LocationServiceError.unknown: 'Ha ocurrido un error inesperado.',
  };

  static String getMessage(LocationServiceError error) {
    return messages[error] ?? messages[LocationServiceError.unknown]!;
  }
}
