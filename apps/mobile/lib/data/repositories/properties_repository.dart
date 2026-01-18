import 'package:latlong2/latlong.dart';

import '../models/property.dart';
import '../services/api_service.dart';
import '../../core/utils/app_logger.dart';

/// Repository for property data operations
class PropertiesRepository {
  static PropertiesRepository? _instance;
  static PropertiesRepository get instance {
    _instance ??= PropertiesRepository._();
    return _instance!;
  }

  PropertiesRepository._();

  /// Get properties with optional filters
  Future<List<Property>> getProperties({
    PropertyFilters? filters,
    int page = 1,
    int limit = 20,
  }) async {
    try {
      final queryParams = <String, dynamic>{'page': page, 'limit': limit};

      // Add filters to query parameters
      if (filters != null) {
        _addFiltersToQuery(queryParams, filters);
      }

      final response = await ApiService.instance.get<Map<String, dynamic>>(
        '/properties',
        queryParameters: queryParams,
      );

      if (response.statusCode == 200 && response.data != null) {
        final data = response.data!;
        final propertiesJson = data['items'] as List<dynamic>? ?? [];

        return propertiesJson.map((json) => Property.fromJson(json)).toList();
      }

      return [];
    } catch (e) {
      AppLogger.error('Failed to get properties', e);
      rethrow;
    }
  }

  /// Get properties within map bounds
  Future<List<Property>> getPropertiesInBounds(
    LatLngBounds bounds, {
    PropertyFilters? filters,
  }) async {
    try {
      final center = bounds.center;
      final radiusKm = _calculateRadiusFromBounds(bounds);

      final locationFilters = PropertyFilters(
        latitude: center.latitude,
        longitude: center.longitude,
        radius: radiusKm,
        type: filters?.type,
        status: filters?.status,
        minPrice: filters?.minPrice,
        maxPrice: filters?.maxPrice,
        minBedrooms: filters?.minBedrooms,
        maxBedrooms: filters?.maxBedrooms,
        minBathrooms: filters?.minBathrooms,
        maxBathrooms: filters?.maxBathrooms,
        minArea: filters?.minArea,
        maxArea: filters?.maxArea,
        city: filters?.city,
        province: filters?.province,
        amenities: filters?.amenities,
        isFeatured: filters?.isFeatured,
      );

      return getProperties(filters: locationFilters, limit: 100);
    } catch (e) {
      AppLogger.error('Failed to get properties in bounds', e);
      rethrow;
    }
  }

  /// Get property by ID
  Future<Property?> getPropertyById(String id) async {
    try {
      final response = await ApiService.instance.get<Map<String, dynamic>>(
        '/properties/$id',
      );

      if (response.statusCode == 200 && response.data != null) {
        return Property.fromJson(response.data!);
      }

      return null;
    } catch (e) {
      AppLogger.error('Failed to get property by ID: $id', e);
      return null;
    }
  }

  /// Search properties by query
  Future<List<Property>> searchProperties(
    String query, {
    LatLng? location,
    double radiusKm = 50.0,
    PropertyFilters? filters,
  }) async {
    try {
      final queryParams = <String, dynamic>{'q': query, 'limit': 50};

      if (location != null) {
        queryParams['lat'] = location.latitude;
        queryParams['lng'] = location.longitude;
        queryParams['radius'] = radiusKm;
      }

      if (filters != null) {
        _addFiltersToQuery(queryParams, filters);
      }

      final response = await ApiService.instance.get<Map<String, dynamic>>(
        '/properties/search',
        queryParameters: queryParams,
      );

      if (response.statusCode == 200 && response.data != null) {
        final data = response.data!;
        final propertiesJson = data['items'] as List<dynamic>? ?? [];

        return propertiesJson.map((json) => Property.fromJson(json)).toList();
      }

      return [];
    } catch (e) {
      AppLogger.error('Failed to search properties: $query', e);
      rethrow;
    }
  }

  /// Get featured properties
  Future<List<Property>> getFeaturedProperties({int limit = 10}) async {
    try {
      final filters = PropertyFilters(isFeatured: true);
      return getProperties(filters: filters, limit: limit);
    } catch (e) {
      AppLogger.error('Failed to get featured properties', e);
      rethrow;
    }
  }

  /// Get properties near location
  Future<List<Property>> getPropertiesNearLocation(
    LatLng location, {
    double radiusKm = 10.0,
    PropertyFilters? filters,
    int limit = 50,
  }) async {
    try {
      final locationFilters = PropertyFilters(
        latitude: location.latitude,
        longitude: location.longitude,
        radius: radiusKm,
        type: filters?.type,
        status: filters?.status,
        minPrice: filters?.minPrice,
        maxPrice: filters?.maxPrice,
        minBedrooms: filters?.minBedrooms,
        maxBedrooms: filters?.maxBedrooms,
        minBathrooms: filters?.minBathrooms,
        maxBathrooms: filters?.maxBathrooms,
        minArea: filters?.minArea,
        maxArea: filters?.maxArea,
        city: filters?.city,
        province: filters?.province,
        amenities: filters?.amenities,
        isFeatured: filters?.isFeatured,
      );

      return getProperties(filters: locationFilters, limit: limit);
    } catch (e) {
      AppLogger.error('Failed to get properties near location', e);
      rethrow;
    }
  }

  /// Add property to favorites
  Future<bool> addToFavorites(String propertyId) async {
    try {
      final response = await ApiService.instance.post(
        '/properties/$propertyId/favorite',
      );

      return response.statusCode == 200;
    } catch (e) {
      AppLogger.error('Failed to add property to favorites: $propertyId', e);
      return false;
    }
  }

  /// Remove property from favorites
  Future<bool> removeFromFavorites(String propertyId) async {
    try {
      final response = await ApiService.instance.delete(
        '/properties/$propertyId/favorite',
      );

      return response.statusCode == 200;
    } catch (e) {
      AppLogger.error(
        'Failed to remove property from favorites: $propertyId',
        e,
      );
      return false;
    }
  }

  /// Get user's favorite properties
  Future<List<Property>> getFavoriteProperties() async {
    try {
      final response = await ApiService.instance.get<Map<String, dynamic>>(
        '/properties/favorites',
      );

      if (response.statusCode == 200 && response.data != null) {
        final data = response.data!;
        final propertiesJson = data['items'] as List<dynamic>? ?? [];

        return propertiesJson.map((json) => Property.fromJson(json)).toList();
      }

      return [];
    } catch (e) {
      AppLogger.error('Failed to get favorite properties', e);
      rethrow;
    }
  }

  /// Private method to add filters to query parameters
  void _addFiltersToQuery(
    Map<String, dynamic> queryParams,
    PropertyFilters filters,
  ) {
    if (filters.type != null) {
      queryParams['type'] = filters.type!.name;
    }
    if (filters.status != null) {
      queryParams['status'] = filters.status!.name;
    }
    if (filters.minPrice != null) {
      queryParams['min_price'] = filters.minPrice;
    }
    if (filters.maxPrice != null) {
      queryParams['max_price'] = filters.maxPrice;
    }
    if (filters.minBedrooms != null) {
      queryParams['min_bedrooms'] = filters.minBedrooms;
    }
    if (filters.maxBedrooms != null) {
      queryParams['max_bedrooms'] = filters.maxBedrooms;
    }
    if (filters.minBathrooms != null) {
      queryParams['min_bathrooms'] = filters.minBathrooms;
    }
    if (filters.maxBathrooms != null) {
      queryParams['max_bathrooms'] = filters.maxBathrooms;
    }
    if (filters.minArea != null) {
      queryParams['min_area'] = filters.minArea;
    }
    if (filters.maxArea != null) {
      queryParams['max_area'] = filters.maxArea;
    }
    if (filters.city != null) {
      queryParams['city'] = filters.city;
    }
    if (filters.province != null) {
      queryParams['province'] = filters.province;
    }
    if (filters.amenities != null && filters.amenities!.isNotEmpty) {
      queryParams['amenities'] = filters.amenities!.join(',');
    }
    if (filters.isFeatured != null) {
      queryParams['featured'] = filters.isFeatured;
    }
    if (filters.latitude != null) {
      queryParams['lat'] = filters.latitude;
    }
    if (filters.longitude != null) {
      queryParams['lng'] = filters.longitude;
    }
    if (filters.radius != null) {
      queryParams['radius'] = filters.radius;
    }
  }

  /// Private method to calculate radius from bounds
  double _calculateRadiusFromBounds(LatLngBounds bounds) {
    const distance = Distance();
    final center = bounds.center;

    // Calculate distance from center to corner
    final cornerDistance = distance.as(
      LengthUnit.Kilometer,
      center,
      LatLng(bounds.north, bounds.east),
    );

    // Return radius with some padding
    return cornerDistance * 1.2;
  }
}
