import 'package:geolocator/geolocator.dart';
import 'package:permission_handler/permission_handler.dart';
import 'package:latlong2/latlong.dart';

import '../../core/config/location_config.dart';
import '../../core/utils/app_logger.dart';
import 'maps_service.dart';

/// Enhanced location service for Dominican Republic
class LocationService {
  static LocationService? _instance;
  static LocationService get instance {
    _instance ??= LocationService._();
    return _instance!;
  }

  LocationService._();

  LatLng? _lastKnownLocation;
  DateTime? _lastLocationUpdate;
  bool _isLocationServiceEnabled = false;
  bool _hasLocationPermission = false;

  /// Get current location with Dominican Republic validation
  Future<LatLng?> getCurrentLocation({
    bool forceRefresh = false,
    Duration timeout = LocationConfig.locationTimeout,
  }) async {
    try {
      // Check if we can use cached location
      if (!forceRefresh && _canUseCachedLocation()) {
        return _lastKnownLocation;
      }

      // Check location service status
      await _checkLocationServiceStatus();

      if (!_isLocationServiceEnabled) {
        throw LocationServiceException(
          LocationServiceError.locationDisabled,
          LocationErrorMessages.getMessage(
            LocationServiceError.locationDisabled,
          ),
        );
      }

      if (!_hasLocationPermission) {
        throw LocationServiceException(
          LocationServiceError.permissionDenied,
          LocationErrorMessages.getMessage(
            LocationServiceError.permissionDenied,
          ),
        );
      }

      // Get current position
      final position = await Geolocator.getCurrentPosition(
        desiredAccuracy: LocationAccuracy.high,
        timeLimit: timeout,
      );

      final location = LatLng(position.latitude, position.longitude);

      // Validate location is within Dominican Republic
      if (!LocationConfig.isInDominicanRepublic(location)) {
        AppLogger.warning(
          'User location is outside Dominican Republic: $location',
        );
        throw LocationServiceException(
          LocationServiceError.outsideDominicanRepublic,
          LocationErrorMessages.getMessage(
            LocationServiceError.outsideDominicanRepublic,
          ),
        );
      }

      // Cache the location
      _lastKnownLocation = location;
      _lastLocationUpdate = DateTime.now();

      AppLogger.info('Location updated: $location');
      return location;
    } on LocationServiceException {
      rethrow;
    } catch (e) {
      AppLogger.error('Failed to get current location', e);

      if (e is TimeoutException) {
        throw LocationServiceException(
          LocationServiceError.timeout,
          LocationErrorMessages.getMessage(LocationServiceError.timeout),
        );
      }

      throw LocationServiceException(
        LocationServiceError.unknown,
        LocationErrorMessages.getMessage(LocationServiceError.unknown),
      );
    }
  }

  /// Request location permission
  Future<bool> requestLocationPermission() async {
    try {
      final status = await Permission.location.request();
      _hasLocationPermission = status.isGranted;

      if (status.isPermanentlyDenied) {
        AppLogger.warning('Location permission permanently denied');
        return false;
      }

      return _hasLocationPermission;
    } catch (e) {
      AppLogger.error('Failed to request location permission', e);
      return false;
    }
  }

  /// Check location permission status
  Future<bool> checkLocationPermission() async {
    try {
      final status = await Permission.location.status;
      _hasLocationPermission = status.isGranted;
      return _hasLocationPermission;
    } catch (e) {
      AppLogger.error('Failed to check location permission', e);
      return false;
    }
  }

  /// Check if location services are enabled
  Future<bool> checkLocationServiceEnabled() async {
    try {
      _isLocationServiceEnabled = await Geolocator.isLocationServiceEnabled();
      return _isLocationServiceEnabled;
    } catch (e) {
      AppLogger.error('Failed to check location service status', e);
      return false;
    }
  }

  /// Get distance between two points
  double getDistance(LatLng point1, LatLng point2) {
    const distance = Distance();
    return distance.as(LengthUnit.Kilometer, point1, point2);
  }

  /// Get bearing between two points
  double getBearing(LatLng point1, LatLng point2) {
    const distance = Distance();
    return distance.bearing(point1, point2);
  }

  /// Get the nearest major city to current location
  Future<String?> getNearestCity({LatLng? location}) async {
    try {
      final currentLocation = location ?? await getCurrentLocation();
      if (currentLocation == null) return null;

      return LocationConfig.getNearestCity(currentLocation);
    } catch (e) {
      AppLogger.error('Failed to get nearest city', e);
      return null;
    }
  }

  /// Geocode address with Dominican Republic focus
  Future<LatLng?> geocodeAddress(String address) async {
    try {
      final result = await MapsService.instance.geocodeAddress(
        address,
        biasPosition: _lastKnownLocation,
      );

      if (result != null) {
        final location = LatLng(result.latitude, result.longitude);

        // Validate result is within Dominican Republic
        if (LocationConfig.isInDominicanRepublic(location)) {
          return location;
        } else {
          AppLogger.warning(
            'Geocoded address is outside Dominican Republic: $address',
          );
        }
      }

      return null;
    } catch (e) {
      AppLogger.error('Failed to geocode address: $address', e);
      throw LocationServiceException(
        LocationServiceError.geocodingFailed,
        LocationErrorMessages.getMessage(LocationServiceError.geocodingFailed),
      );
    }
  }

  /// Reverse geocode coordinates to address
  Future<String?> reverseGeocode(LatLng location) async {
    try {
      if (!LocationConfig.isInDominicanRepublic(location)) {
        return null;
      }

      final result = await MapsService.instance.reverseGeocode(location);
      return result?.address;
    } catch (e) {
      AppLogger.error('Failed to reverse geocode location: $location', e);
      return null;
    }
  }

  /// Calculate route between two points
  Future<RouteResult?> calculateRoute(
    LatLng origin,
    LatLng destination, {
    String travelMode = LocationConfig.defaultTravelMode,
  }) async {
    try {
      // Validate both points are within Dominican Republic
      if (!LocationConfig.isInDominicanRepublic(origin) ||
          !LocationConfig.isInDominicanRepublic(destination)) {
        throw LocationServiceException(
          LocationServiceError.routingFailed,
          'Ambos puntos deben estar dentro de República Dominicana',
        );
      }

      return await MapsService.instance.calculateRoute(
        origin,
        destination,
        travelMode: travelMode,
      );
    } catch (e) {
      AppLogger.error('Failed to calculate route', e);
      throw LocationServiceException(
        LocationServiceError.routingFailed,
        LocationErrorMessages.getMessage(LocationServiceError.routingFailed),
      );
    }
  }

  /// Search for places near location
  Future<List<PlaceSearchResult>> searchNearbyPlaces(
    String query,
    LatLng location, {
    double radiusKm = LocationConfig.defaultSearchRadius,
    int maxResults = LocationConfig.maxPlaceResults,
  }) async {
    try {
      if (!LocationConfig.isInDominicanRepublic(location)) {
        return [];
      }

      return await MapsService.instance.searchPlaces(
        query,
        location,
        radiusKm: radiusKm,
        maxResults: maxResults,
      );
    } catch (e) {
      AppLogger.error('Failed to search nearby places: $query', e);
      return [];
    }
  }

  /// Get traffic information for current location
  Future<Map<String, dynamic>?> getTrafficInfo({LatLng? location}) async {
    try {
      final currentLocation = location ?? await getCurrentLocation();
      if (currentLocation == null) return null;

      final nearestCity = LocationConfig.getNearestCity(currentLocation);
      if (nearestCity == null) return null;

      final now = DateTime.now();
      final isRushHour = LocationConfig.isRushHour(nearestCity, now);
      final severity = LocationConfig.getTrafficSeverity(nearestCity, now);

      return {
        'city': nearestCity,
        'isRushHour': isRushHour,
        'severity': severity,
        'timestamp': now.toIso8601String(),
      };
    } catch (e) {
      AppLogger.error('Failed to get traffic info', e);
      return null;
    }
  }

  /// Get location status summary
  Future<Map<String, dynamic>> getLocationStatus() async {
    await _checkLocationServiceStatus();

    return {
      'hasPermission': _hasLocationPermission,
      'serviceEnabled': _isLocationServiceEnabled,
      'lastKnownLocation': _lastKnownLocation != null
          ? {
              'latitude': _lastKnownLocation!.latitude,
              'longitude': _lastKnownLocation!.longitude,
              'timestamp': _lastLocationUpdate?.toIso8601String(),
            }
          : null,
      'nearestCity': _lastKnownLocation != null
          ? LocationConfig.getNearestCity(_lastKnownLocation!)
          : null,
    };
  }

  /// Clear cached location data
  void clearCache() {
    _lastKnownLocation = null;
    _lastLocationUpdate = null;
    AppLogger.info('Location cache cleared');
  }

  /// Private method to check location service status
  Future<void> _checkLocationServiceStatus() async {
    await Future.wait([
      checkLocationPermission(),
      checkLocationServiceEnabled(),
    ]);
  }

  /// Private method to check if cached location can be used
  bool _canUseCachedLocation() {
    if (_lastKnownLocation == null || _lastLocationUpdate == null) {
      return false;
    }

    final age = DateTime.now().difference(_lastLocationUpdate!);
    return age.inMinutes < 5; // Use cached location for 5 minutes
  }
}

/// Custom exception for location service errors
class LocationServiceException implements Exception {
  final LocationServiceError error;
  final String message;

  const LocationServiceException(this.error, this.message);

  @override
  String toString() => 'LocationServiceException: $message';
}

/// Location service status
enum LocationServiceStatus {
  ready,
  permissionDenied,
  serviceDisabled,
  outsideDominicanRepublic,
  unknown,
}

/// Location accuracy levels
enum LocationAccuracyLevel {
  low, // ~1000m
  medium, // ~100m
  high, // ~10m
  best, // ~3m
}

/// Extension to convert LocationAccuracyLevel to Geolocator LocationAccuracy
extension LocationAccuracyLevelExtension on LocationAccuracyLevel {
  LocationAccuracy get geolocatorAccuracy {
    switch (this) {
      case LocationAccuracyLevel.low:
        return LocationAccuracy.low;
      case LocationAccuracyLevel.medium:
        return LocationAccuracy.medium;
      case LocationAccuracyLevel.high:
        return LocationAccuracy.high;
      case LocationAccuracyLevel.best:
        return LocationAccuracy.best;
    }
  }
}
