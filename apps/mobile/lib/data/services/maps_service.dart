import 'package:dio/dio.dart';
import 'package:latlong2/latlong.dart';

import '../../core/utils/app_logger.dart';
import 'api_service.dart';

/// Service for maps and location functionality
class MapsService {
  static MapsService? _instance;
  static MapsService get instance {
    _instance ??= MapsService._();
    return _instance!;
  }

  MapsService._();

  /// Geocode an address to coordinates
  Future<GeocodeResult?> geocodeAddress(
    String address, {
    LatLng? biasPosition,
  }) async {
    try {
      final queryParams = <String, dynamic>{'address': address};

      if (biasPosition != null) {
        queryParams['bias_lat'] = biasPosition.latitude;
        queryParams['bias_lng'] = biasPosition.longitude;
      }

      final response = await ApiService.instance.get<Map<String, dynamic>>(
        '/maps/geocode',
        queryParameters: queryParams,
      );

      if (response.statusCode == 200 && response.data != null) {
        return GeocodeResult.fromJson(response.data!);
      }

      return null;
    } catch (e) {
      AppLogger.error('Geocoding failed for address: $address', e);
      return null;
    }
  }

  /// Reverse geocode coordinates to address
  Future<GeocodeResult?> reverseGeocode(LatLng position) async {
    try {
      final response = await ApiService.instance.get<Map<String, dynamic>>(
        '/maps/reverse-geocode',
        queryParameters: {'lat': position.latitude, 'lng': position.longitude},
      );

      if (response.statusCode == 200 && response.data != null) {
        return GeocodeResult.fromJson(response.data!);
      }

      return null;
    } catch (e) {
      AppLogger.error('Reverse geocoding failed for position: $position', e);
      return null;
    }
  }

  /// Calculate route between two points
  Future<RouteResult?> calculateRoute(
    LatLng origin,
    LatLng destination, {
    String travelMode = 'Car',
  }) async {
    try {
      final response = await ApiService.instance.get<Map<String, dynamic>>(
        '/maps/route',
        queryParameters: {
          'origin_lat': origin.latitude,
          'origin_lng': origin.longitude,
          'dest_lat': destination.latitude,
          'dest_lng': destination.longitude,
          'travel_mode': travelMode,
        },
      );

      if (response.statusCode == 200 && response.data != null) {
        return RouteResult.fromJson(response.data!);
      }

      return null;
    } catch (e) {
      AppLogger.error('Route calculation failed', e);
      return null;
    }
  }

  /// Search for places near a location
  Future<List<PlaceSearchResult>> searchPlaces(
    String query,
    LatLng position, {
    double radiusKm = 10.0,
    int maxResults = 20,
  }) async {
    try {
      final response = await ApiService.instance.get<List<dynamic>>(
        '/maps/places/search',
        queryParameters: {
          'query': query,
          'lat': position.latitude,
          'lng': position.longitude,
          'radius': radiusKm,
          'limit': maxResults,
        },
      );

      if (response.statusCode == 200 && response.data != null) {
        return response.data!
            .map((json) => PlaceSearchResult.fromJson(json))
            .toList();
      }

      return [];
    } catch (e) {
      AppLogger.error('Place search failed for query: $query', e);
      return [];
    }
  }

  /// Find nearby places of interest
  Future<Map<String, List<NearbyPlace>>> findNearbyPlaces(
    LatLng position, {
    List<String>? categories,
    double radiusKm = 5.0,
    int maxResults = 20,
  }) async {
    try {
      final queryParams = <String, dynamic>{
        'lat': position.latitude,
        'lng': position.longitude,
        'radius': radiusKm,
        'max_results': maxResults,
      };

      if (categories != null && categories.isNotEmpty) {
        queryParams['categories'] = categories.join(',');
      }

      final response = await ApiService.instance.get<Map<String, dynamic>>(
        '/maps/nearby-places',
        queryParameters: queryParams,
      );

      if (response.statusCode == 200 && response.data != null) {
        final result = <String, List<NearbyPlace>>{};

        response.data!.forEach((category, places) {
          if (places is List) {
            result[category] = places
                .map((json) => NearbyPlace.fromJson(json))
                .toList();
          }
        });

        return result;
      }

      return {};
    } catch (e) {
      AppLogger.error('Nearby places search failed', e);
      return {};
    }
  }

  /// Calculate straight-line distance between two points
  Future<double?> calculateStraightLineDistance(
    LatLng point1,
    LatLng point2,
  ) async {
    try {
      final response = await ApiService.instance.post<Map<String, dynamic>>(
        '/maps/distance/straight-line',
        queryParameters: {
          'point1_lat': point1.latitude,
          'point1_lng': point1.longitude,
          'point2_lat': point2.latitude,
          'point2_lng': point2.longitude,
        },
      );

      if (response.statusCode == 200 && response.data != null) {
        return response.data!['distance_km']?.toDouble();
      }

      return null;
    } catch (e) {
      AppLogger.error('Distance calculation failed', e);
      return null;
    }
  }
}

/// Geocoding result model
class GeocodeResult {
  final double latitude;
  final double longitude;
  final String address;
  final double confidence;
  final Map<String, dynamic>? components;

  const GeocodeResult({
    required this.latitude,
    required this.longitude,
    required this.address,
    required this.confidence,
    this.components,
  });

  factory GeocodeResult.fromJson(Map<String, dynamic> json) {
    return GeocodeResult(
      latitude: json['latitude']?.toDouble() ?? 0.0,
      longitude: json['longitude']?.toDouble() ?? 0.0,
      address: json['address'] ?? '',
      confidence: json['confidence']?.toDouble() ?? 0.0,
      components: json['components'],
    );
  }

  LatLng get position => LatLng(latitude, longitude);
}

/// Route calculation result model
class RouteResult {
  final double distanceKm;
  final int durationMinutes;
  final List<LatLng> geometry;
  final String summary;

  const RouteResult({
    required this.distanceKm,
    required this.durationMinutes,
    required this.geometry,
    required this.summary,
  });

  factory RouteResult.fromJson(Map<String, dynamic> json) {
    final geometryData = json['geometry'] as List<dynamic>? ?? [];
    final geometry = geometryData
        .map(
          (point) => LatLng(
            point['latitude']?.toDouble() ?? 0.0,
            point['longitude']?.toDouble() ?? 0.0,
          ),
        )
        .toList();

    return RouteResult(
      distanceKm: json['distance_km']?.toDouble() ?? 0.0,
      durationMinutes: json['duration_minutes']?.toInt() ?? 0,
      geometry: geometry,
      summary: json['summary'] ?? '',
    );
  }

  String get formattedDistance {
    if (distanceKm < 1) {
      return '${(distanceKm * 1000).toInt()} m';
    } else {
      return '${distanceKm.toStringAsFixed(1)} km';
    }
  }

  String get formattedDuration {
    if (durationMinutes < 60) {
      return '$durationMinutes min';
    } else {
      final hours = durationMinutes ~/ 60;
      final minutes = durationMinutes % 60;
      return '${hours}h ${minutes}min';
    }
  }
}

/// Place search result model
class PlaceSearchResult {
  final String name;
  final double latitude;
  final double longitude;
  final String? category;
  final String? address;
  final double? distanceKm;

  const PlaceSearchResult({
    required this.name,
    required this.latitude,
    required this.longitude,
    this.category,
    this.address,
    this.distanceKm,
  });

  factory PlaceSearchResult.fromJson(Map<String, dynamic> json) {
    return PlaceSearchResult(
      name: json['name'] ?? '',
      latitude: json['latitude']?.toDouble() ?? 0.0,
      longitude: json['longitude']?.toDouble() ?? 0.0,
      category: json['category'],
      address: json['address'],
      distanceKm: json['distance_km']?.toDouble(),
    );
  }

  LatLng get position => LatLng(latitude, longitude);
}

/// Nearby place model
class NearbyPlace {
  final String name;
  final double latitude;
  final double longitude;
  final String category;
  final String? address;
  final double distanceKm;
  final String? phone;
  final String? website;

  const NearbyPlace({
    required this.name,
    required this.latitude,
    required this.longitude,
    required this.category,
    this.address,
    required this.distanceKm,
    this.phone,
    this.website,
  });

  factory NearbyPlace.fromJson(Map<String, dynamic> json) {
    return NearbyPlace(
      name: json['name'] ?? '',
      latitude: json['latitude']?.toDouble() ?? 0.0,
      longitude: json['longitude']?.toDouble() ?? 0.0,
      category: json['category'] ?? '',
      address: json['address'],
      distanceKm: json['distance_km']?.toDouble() ?? 0.0,
      phone: json['phone'],
      website: json['website'],
    );
  }

  LatLng get position => LatLng(latitude, longitude);

  String get formattedDistance {
    if (distanceKm < 1) {
      return '${(distanceKm * 1000).toInt()} m';
    } else {
      return '${distanceKm.toStringAsFixed(1)} km';
    }
  }
}
