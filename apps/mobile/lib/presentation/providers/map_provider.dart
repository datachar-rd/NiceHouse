import 'package:flutter/foundation.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:latlong2/latlong.dart';

import '../../data/models/property.dart';
import '../../data/services/maps_service.dart';
import '../../data/services/api_service.dart';
import '../../core/constants/app_constants.dart';
import '../../core/utils/app_logger.dart';

/// Map state model
class MapState {
  final LatLng center;
  final double zoom;
  final List<Property> properties;
  final List<Property> filteredProperties;
  final String? selectedPropertyId;
  final bool isLoading;
  final String? error;
  final PropertyFilters filters;
  final List<PlaceSearchResult> searchResults;
  final bool isSearching;
  final LatLng? userLocation;
  final bool hasLocationPermission;

  const MapState({
    required this.center,
    required this.zoom,
    this.properties = const [],
    this.filteredProperties = const [],
    this.selectedPropertyId,
    this.isLoading = false,
    this.error,
    this.filters = const PropertyFilters(),
    this.searchResults = const [],
    this.isSearching = false,
    this.userLocation,
    this.hasLocationPermission = false,
  });

  MapState copyWith({
    LatLng? center,
    double? zoom,
    List<Property>? properties,
    List<Property>? filteredProperties,
    String? selectedPropertyId,
    bool? isLoading,
    String? error,
    PropertyFilters? filters,
    List<PlaceSearchResult>? searchResults,
    bool? isSearching,
    LatLng? userLocation,
    bool? hasLocationPermission,
  }) {
    return MapState(
      center: center ?? this.center,
      zoom: zoom ?? this.zoom,
      properties: properties ?? this.properties,
      filteredProperties: filteredProperties ?? this.filteredProperties,
      selectedPropertyId: selectedPropertyId ?? this.selectedPropertyId,
      isLoading: isLoading ?? this.isLoading,
      error: error ?? this.error,
      filters: filters ?? this.filters,
      searchResults: searchResults ?? this.searchResults,
      isSearching: isSearching ?? this.isSearching,
      userLocation: userLocation ?? this.userLocation,
      hasLocationPermission:
          hasLocationPermission ?? this.hasLocationPermission,
    );
  }
}

/// Map provider for managing map state and property search
class MapNotifier extends StateNotifier<MapState> {
  MapNotifier()
    : super(
        MapState(
          center: const LatLng(
            AppConstants.defaultLatitude,
            AppConstants.defaultLongitude,
          ),
          zoom: AppConstants.defaultZoom,
        ),
      );

  /// Load properties within map bounds
  Future<void> loadPropertiesInBounds(LatLngBounds bounds) async {
    state = state.copyWith(isLoading: true, error: null);

    try {
      // Calculate search parameters from bounds
      final center = bounds.center;
      final radiusKm = _calculateRadiusFromBounds(bounds);

      // Create filters with location bounds
      final locationFilters = state.filters.copyWith(
        latitude: center.latitude,
        longitude: center.longitude,
        radius: radiusKm,
      );

      final properties = await _fetchProperties(locationFilters);
      final filteredProperties = _applyFilters(properties, state.filters);

      state = state.copyWith(
        properties: properties,
        filteredProperties: filteredProperties,
        isLoading: false,
      );

      AppLogger.info('Loaded ${properties.length} properties in bounds');
    } catch (e) {
      AppLogger.error('Failed to load properties in bounds', e);
      state = state.copyWith(
        isLoading: false,
        error: 'Error al cargar propiedades: ${ApiService.getErrorMessage(e)}',
      );
    }
  }

  /// Search for properties by query
  Future<void> searchProperties(String query) async {
    if (query.trim().isEmpty) {
      state = state.copyWith(
        filteredProperties: state.properties,
        searchResults: [],
        isSearching: false,
      );
      return;
    }

    state = state.copyWith(isSearching: true, error: null);

    try {
      // First try geocoding the query
      final geocodeResult = await MapsService.instance.geocodeAddress(
        query,
        biasPosition: state.userLocation ?? state.center,
      );

      if (geocodeResult != null) {
        // Search properties near the geocoded location
        final nearbyProperties = await _searchPropertiesNearLocation(
          geocodeResult.position,
          radiusKm: 10.0,
        );

        // Update map center to geocoded location
        state = state.copyWith(
          center: geocodeResult.position,
          zoom: 14.0,
          filteredProperties: nearbyProperties,
          isSearching: false,
        );
      } else {
        // Try place search
        final placeResults = await MapsService.instance.searchPlaces(
          query,
          state.userLocation ?? state.center,
          radiusKm: 50.0,
          maxResults: 10,
        );

        state = state.copyWith(searchResults: placeResults, isSearching: false);

        if (placeResults.isNotEmpty) {
          // Move map to first result
          final firstResult = placeResults.first;
          state = state.copyWith(center: firstResult.position, zoom: 15.0);
        }
      }

      AppLogger.info('Search completed for query: $query');
    } catch (e) {
      AppLogger.error('Search failed for query: $query', e);
      state = state.copyWith(
        isSearching: false,
        error: 'Error en la búsqueda: ${ApiService.getErrorMessage(e)}',
      );
    }
  }

  /// Apply filters to properties
  void applyFilters(PropertyFilters filters) {
    final filteredProperties = _applyFilters(state.properties, filters);

    state = state.copyWith(
      filters: filters,
      filteredProperties: filteredProperties,
    );

    AppLogger.info(
      'Applied filters, ${filteredProperties.length} properties match',
    );
  }

  /// Clear all filters
  void clearFilters() {
    state = state.copyWith(
      filters: const PropertyFilters(),
      filteredProperties: state.properties,
    );
  }

  /// Select a property
  void selectProperty(String? propertyId) {
    state = state.copyWith(selectedPropertyId: propertyId);

    if (propertyId != null) {
      final property = state.filteredProperties.firstWhere(
        (p) => p.id == propertyId,
        orElse: () => state.properties.firstWhere((p) => p.id == propertyId),
      );

      // Center map on selected property
      state = state.copyWith(
        center: LatLng(property.latitude, property.longitude),
        zoom: 16.0,
      );
    }
  }

  /// Update map position
  void updateMapPosition(LatLng center, double zoom) {
    state = state.copyWith(center: center, zoom: zoom);
  }

  /// Set user location
  void setUserLocation(LatLng? location, bool hasPermission) {
    state = state.copyWith(
      userLocation: location,
      hasLocationPermission: hasPermission,
    );
  }

  /// Clear search results
  void clearSearchResults() {
    state = state.copyWith(searchResults: []);
  }

  /// Clear error
  void clearError() {
    state = state.copyWith(error: null);
  }

  /// Private method to fetch properties from API
  Future<List<Property>> _fetchProperties(PropertyFilters filters) async {
    try {
      final queryParams = <String, dynamic>{};

      // Add location filters
      if (filters.latitude != null && filters.longitude != null) {
        queryParams['lat'] = filters.latitude;
        queryParams['lng'] = filters.longitude;
      }
      if (filters.radius != null) {
        queryParams['radius'] = filters.radius;
      }

      // Add property filters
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
      AppLogger.error('Failed to fetch properties', e);
      rethrow;
    }
  }

  /// Private method to search properties near a location
  Future<List<Property>> _searchPropertiesNearLocation(
    LatLng location, {
    double radiusKm = 10.0,
  }) async {
    final filters = PropertyFilters(
      latitude: location.latitude,
      longitude: location.longitude,
      radius: radiusKm,
    );

    return _fetchProperties(filters);
  }

  /// Private method to apply filters to properties list
  List<Property> _applyFilters(
    List<Property> properties,
    PropertyFilters filters,
  ) {
    return properties.where((property) {
      // Type filter
      if (filters.type != null && property.propertyType != filters.type) {
        return false;
      }

      // Status filter
      if (filters.status != null && property.status != filters.status) {
        return false;
      }

      // Price filters
      if (filters.minPrice != null && property.price < filters.minPrice!) {
        return false;
      }
      if (filters.maxPrice != null && property.price > filters.maxPrice!) {
        return false;
      }

      // Bedroom filters
      if (filters.minBedrooms != null &&
          (property.bedrooms == null ||
              property.bedrooms! < filters.minBedrooms!)) {
        return false;
      }
      if (filters.maxBedrooms != null &&
          (property.bedrooms == null ||
              property.bedrooms! > filters.maxBedrooms!)) {
        return false;
      }

      // Bathroom filters
      if (filters.minBathrooms != null &&
          (property.bathrooms == null ||
              property.bathrooms! < filters.minBathrooms!)) {
        return false;
      }
      if (filters.maxBathrooms != null &&
          (property.bathrooms == null ||
              property.bathrooms! > filters.maxBathrooms!)) {
        return false;
      }

      // Area filters
      if (filters.minArea != null &&
          (property.areaM2 == null || property.areaM2! < filters.minArea!)) {
        return false;
      }
      if (filters.maxArea != null &&
          (property.areaM2 == null || property.areaM2! > filters.maxArea!)) {
        return false;
      }

      // Location filters
      if (filters.city != null && property.municipality != filters.city) {
        return false;
      }
      if (filters.province != null && property.province != filters.province) {
        return false;
      }

      // Amenities filter
      if (filters.amenities != null && filters.amenities!.isNotEmpty) {
        final hasAllAmenities = filters.amenities!.every(
          (amenity) => property.amenities.contains(amenity),
        );
        if (!hasAllAmenities) {
          return false;
        }
      }

      // Featured filter
      if (filters.isFeatured != null &&
          property.isFeatured != filters.isFeatured) {
        return false;
      }

      return true;
    }).toList();
  }

  /// Private method to calculate radius from bounds
  double _calculateRadiusFromBounds(LatLngBounds bounds) {
    final distance = const Distance();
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

/// Map provider
final mapProvider = StateNotifierProvider<MapNotifier, MapState>((ref) {
  return MapNotifier();
});

/// Selected property provider
final selectedPropertyProvider = Provider<Property?>((ref) {
  final mapState = ref.watch(mapProvider);

  if (mapState.selectedPropertyId == null) {
    return null;
  }

  try {
    return mapState.filteredProperties.firstWhere(
      (p) => p.id == mapState.selectedPropertyId,
    );
  } catch (e) {
    try {
      return mapState.properties.firstWhere(
        (p) => p.id == mapState.selectedPropertyId,
      );
    } catch (e) {
      return null;
    }
  }
});

/// Properties count provider
final propertiesCountProvider = Provider<int>((ref) {
  final mapState = ref.watch(mapProvider);
  return mapState.filteredProperties.length;
});

/// Has active filters provider
final hasActiveFiltersProvider = Provider<bool>((ref) {
  final mapState = ref.watch(mapProvider);
  final filters = mapState.filters;

  return filters.type != null ||
      filters.status != null ||
      filters.minPrice != null ||
      filters.maxPrice != null ||
      filters.minBedrooms != null ||
      filters.maxBedrooms != null ||
      filters.minBathrooms != null ||
      filters.maxBathrooms != null ||
      filters.minArea != null ||
      filters.maxArea != null ||
      filters.city != null ||
      filters.province != null ||
      (filters.amenities != null && filters.amenities!.isNotEmpty) ||
      filters.isFeatured != null;
});
