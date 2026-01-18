import 'dart:math';

import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:latlong2/latlong.dart';
import 'package:geolocator/geolocator.dart';
import 'package:permission_handler/permission_handler.dart';

import '../../providers/map_provider.dart';
import '../../widgets/maps/interactive_map_widget.dart';
import '../../widgets/maps/map_controls_widget.dart';
import '../../../data/models/property.dart';
import '../../../core/constants/app_constants.dart';
import '../../../core/utils/app_logger.dart';

/// Map screen with property search and filtering
class MapScreen extends ConsumerStatefulWidget {
  const MapScreen({super.key});

  @override
  ConsumerState<MapScreen> createState() => _MapScreenState();
}

class _MapScreenState extends ConsumerState<MapScreen> {
  bool _isInitialized = false;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) {
      _initializeMap();
    });
  }

  /// Initialize map with user location and initial properties
  Future<void> _initializeMap() async {
    if (_isInitialized) return;

    try {
      // Check and request location permission
      final hasPermission = await _checkLocationPermission();

      LatLng? userLocation;
      if (hasPermission) {
        userLocation = await _getCurrentLocation();
      }

      // Update map provider with user location
      ref
          .read(mapProvider.notifier)
          .setUserLocation(userLocation, hasPermission);

      // Load initial properties
      final initialBounds = _getInitialBounds(userLocation);
      await ref
          .read(mapProvider.notifier)
          .loadPropertiesInBounds(initialBounds);

      setState(() {
        _isInitialized = true;
      });

      AppLogger.info('Map initialized successfully');
    } catch (e) {
      AppLogger.error('Failed to initialize map', e);
    }
  }

  /// Check and request location permission
  Future<bool> _checkLocationPermission() async {
    try {
      final status = await Permission.location.status;

      if (status.isGranted) {
        return true;
      } else if (status.isDenied) {
        final result = await Permission.location.request();
        return result.isGranted;
      }

      return false;
    } catch (e) {
      AppLogger.error('Location permission check failed', e);
      return false;
    }
  }

  /// Get current user location
  Future<LatLng?> _getCurrentLocation() async {
    try {
      final position = await Geolocator.getCurrentPosition(
        desiredAccuracy: LocationAccuracy.high,
        timeLimit: const Duration(seconds: 10),
      );

      final userLatLng = LatLng(position.latitude, position.longitude);

      // Check if location is within Dominican Republic
      if (AppConstants.isInDominicanRepublic(
        position.latitude,
        position.longitude,
      )) {
        return userLatLng;
      } else {
        AppLogger.warning('User location is outside Dominican Republic');
        return null;
      }
    } catch (e) {
      AppLogger.error('Failed to get current location', e);
      return null;
    }
  }

  /// Get initial bounds for loading properties
  LatLngBounds _getInitialBounds(LatLng? userLocation) {
    if (userLocation != null) {
      // Create bounds around user location (10km radius)
      const radiusKm = 10.0;
      const kmPerDegree = 111.0; // Approximate km per degree
      final deltaLat = radiusKm / kmPerDegree;
      final deltaLng =
          radiusKm / (kmPerDegree * cos(userLocation.latitude * pi / 180));

      return LatLngBounds(
        LatLng(
          userLocation.latitude - deltaLat,
          userLocation.longitude - deltaLng,
        ),
        LatLng(
          userLocation.latitude + deltaLat,
          userLocation.longitude + deltaLng,
        ),
      );
    } else {
      // Use default Dominican Republic bounds
      return const LatLngBounds(
        LatLng(AppConstants.drMinLatitude, AppConstants.drMinLongitude),
        LatLng(AppConstants.drMaxLatitude, AppConstants.drMaxLongitude),
      );
    }
  }

  /// Handle map bounds change
  void _onMapBoundsChange(LatLngBounds bounds) {
    // Load properties in new bounds with debouncing
    Future.delayed(const Duration(milliseconds: 500), () {
      ref.read(mapProvider.notifier).loadPropertiesInBounds(bounds);
    });
  }

  /// Handle map position change
  void _onMapMove(LatLng center, double zoom) {
    ref.read(mapProvider.notifier).updateMapPosition(center, zoom);
  }

  /// Handle property tap
  void _onPropertyTap(Property property) {
    ref.read(mapProvider.notifier).selectProperty(property.id);
    _showPropertyBottomSheet(property);
  }

  /// Handle search
  void _onSearch(String query) {
    ref.read(mapProvider.notifier).searchProperties(query);
  }

  /// Show property details bottom sheet
  void _showPropertyBottomSheet(Property property) {
    showModalBottomSheet(
      context: context,
      isScrollControlled: true,
      backgroundColor: Colors.transparent,
      builder: (context) => _PropertyBottomSheet(property: property),
    );
  }

  /// Show filters bottom sheet
  void _showFiltersBottomSheet() {
    showModalBottomSheet(
      context: context,
      isScrollControlled: true,
      backgroundColor: Colors.transparent,
      builder: (context) => const _FiltersBottomSheet(),
    );
  }

  @override
  Widget build(BuildContext context) {
    final mapState = ref.watch(mapProvider);

    return Scaffold(
      body: Stack(
        children: [
          // Map
          InteractiveMapWidget(
            properties: mapState.filteredProperties,
            center: mapState.center,
            zoom: mapState.zoom,
            selectedPropertyId: mapState.selectedPropertyId,
            onPropertyTap: _onPropertyTap,
            onBoundsChange: _onMapBoundsChange,
            onMapMove: _onMapMove,
            onSearch: _onSearch,
            loading: mapState.isLoading,
            error: mapState.error,
            showSearch: true,
            showLocationControls: true,
          ),

          // Filters button
          Positioned(
            top: MediaQuery.of(context).padding.top + 80,
            right: 16,
            child: _buildFiltersButton(),
          ),

          // Error snackbar
          if (mapState.error != null)
            Positioned(
              bottom: 100,
              left: 16,
              right: 16,
              child: _buildErrorCard(mapState.error!),
            ),
        ],
      ),
    );
  }

  /// Build filters button
  Widget _buildFiltersButton() {
    final hasActiveFilters = ref.watch(hasActiveFiltersProvider);

    return Container(
      width: 56,
      height: 56,
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(28),
        boxShadow: [
          BoxShadow(
            color: Colors.black.withOpacity(0.1),
            blurRadius: 8,
            offset: const Offset(0, 2),
          ),
        ],
      ),
      child: Material(
        color: Colors.transparent,
        child: InkWell(
          onTap: _showFiltersBottomSheet,
          borderRadius: BorderRadius.circular(28),
          child: Stack(
            children: [
              const Center(child: Icon(Icons.tune, color: Colors.blue)),
              if (hasActiveFilters)
                Positioned(
                  top: 8,
                  right: 8,
                  child: Container(
                    width: 12,
                    height: 12,
                    decoration: const BoxDecoration(
                      color: Colors.red,
                      shape: BoxShape.circle,
                    ),
                  ),
                ),
            ],
          ),
        ),
      ),
    );
  }

  /// Build error card
  Widget _buildErrorCard(String error) {
    return Card(
      color: Colors.red[50],
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Row(
          children: [
            Icon(Icons.error_outline, color: Colors.red[700]),
            const SizedBox(width: 12),
            Expanded(
              child: Text(
                error,
                style: TextStyle(
                  color: Colors.red[700],
                  fontWeight: FontWeight.w500,
                ),
              ),
            ),
            IconButton(
              onPressed: () {
                ref.read(mapProvider.notifier).clearError();
              },
              icon: Icon(Icons.close, color: Colors.red[700]),
            ),
          ],
        ),
      ),
    );
  }
}

/// Property bottom sheet widget
class _PropertyBottomSheet extends StatelessWidget {
  final Property property;

  const _PropertyBottomSheet({required this.property});

  @override
  Widget build(BuildContext context) {
    return Container(
      margin: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(16),
      ),
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          // Handle
          Container(
            margin: const EdgeInsets.only(top: 12),
            width: 40,
            height: 4,
            decoration: BoxDecoration(
              color: Colors.grey[300],
              borderRadius: BorderRadius.circular(2),
            ),
          ),

          // Property image
          if (property.images.isNotEmpty)
            Container(
              margin: const EdgeInsets.all(16),
              height: 200,
              decoration: BoxDecoration(
                borderRadius: BorderRadius.circular(12),
                image: DecorationImage(
                  image: NetworkImage(property.images.first.url),
                  fit: BoxFit.cover,
                ),
              ),
            ),

          // Property details
          Padding(
            padding: const EdgeInsets.all(16),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                // Title and price
                Row(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Expanded(
                      child: Text(
                        property.title,
                        style: Theme.of(context).textTheme.titleLarge?.copyWith(
                          fontWeight: FontWeight.bold,
                        ),
                      ),
                    ),
                    Text(
                      AppConstants.formatPrice(property.price),
                      style: Theme.of(context).textTheme.titleLarge?.copyWith(
                        color: Colors.green[700],
                        fontWeight: FontWeight.bold,
                      ),
                    ),
                  ],
                ),

                const SizedBox(height: 8),

                // Location
                Row(
                  children: [
                    Icon(Icons.location_on, size: 16, color: Colors.grey[600]),
                    const SizedBox(width: 4),
                    Expanded(
                      child: Text(
                        property.fullAddress,
                        style: Theme.of(context).textTheme.bodyMedium?.copyWith(
                          color: Colors.grey[600],
                        ),
                      ),
                    ),
                  ],
                ),

                const SizedBox(height: 12),

                // Property details
                Row(
                  children: [
                    if (property.bedrooms != null) ...[
                      Icon(Icons.bed, size: 16, color: Colors.grey[600]),
                      const SizedBox(width: 4),
                      Text('${property.bedrooms}'),
                      const SizedBox(width: 16),
                    ],
                    if (property.bathrooms != null) ...[
                      Icon(Icons.bathroom, size: 16, color: Colors.grey[600]),
                      const SizedBox(width: 4),
                      Text('${property.bathrooms}'),
                      const SizedBox(width: 16),
                    ],
                    if (property.areaM2 != null) ...[
                      Icon(
                        Icons.square_foot,
                        size: 16,
                        color: Colors.grey[600],
                      ),
                      const SizedBox(width: 4),
                      Text('${property.areaM2!.toInt()}m²'),
                    ],
                  ],
                ),

                const SizedBox(height: 16),

                // Action buttons
                Row(
                  children: [
                    Expanded(
                      child: OutlinedButton.icon(
                        onPressed: () {
                          // TODO: Implement contact functionality
                        },
                        icon: const Icon(Icons.phone),
                        label: const Text('Contactar'),
                      ),
                    ),
                    const SizedBox(width: 12),
                    Expanded(
                      child: ElevatedButton.icon(
                        onPressed: () {
                          // TODO: Navigate to property details
                        },
                        icon: const Icon(Icons.visibility),
                        label: const Text('Ver Detalles'),
                      ),
                    ),
                  ],
                ),

                const SizedBox(height: 16),
              ],
            ),
          ),
        ],
      ),
    );
  }
}

/// Filters bottom sheet widget
class _FiltersBottomSheet extends ConsumerStatefulWidget {
  const _FiltersBottomSheet();

  @override
  ConsumerState<_FiltersBottomSheet> createState() =>
      _FiltersBottomSheetState();
}

class _FiltersBottomSheetState extends ConsumerState<_FiltersBottomSheet> {
  late PropertyFilters _localFilters;

  @override
  void initState() {
    super.initState();
    _localFilters = ref.read(mapProvider).filters;
  }

  @override
  Widget build(BuildContext context) {
    return Container(
      margin: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(16),
      ),
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          // Handle
          Container(
            margin: const EdgeInsets.only(top: 12),
            width: 40,
            height: 4,
            decoration: BoxDecoration(
              color: Colors.grey[300],
              borderRadius: BorderRadius.circular(2),
            ),
          ),

          // Header
          Padding(
            padding: const EdgeInsets.all(16),
            child: Row(
              mainAxisAlignment: MainAxisAlignment.spaceBetween,
              children: [
                Text(
                  'Filtros',
                  style: Theme.of(
                    context,
                  ).textTheme.titleLarge?.copyWith(fontWeight: FontWeight.bold),
                ),
                TextButton(
                  onPressed: () {
                    setState(() {
                      _localFilters = const PropertyFilters();
                    });
                  },
                  child: const Text('Limpiar'),
                ),
              ],
            ),
          ),

          // Filters content
          Flexible(
            child: SingleChildScrollView(
              padding: const EdgeInsets.symmetric(horizontal: 16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  // Property type filter
                  Text(
                    'Tipo de Propiedad',
                    style: Theme.of(context).textTheme.titleMedium?.copyWith(
                      fontWeight: FontWeight.w600,
                    ),
                  ),
                  const SizedBox(height: 8),
                  Wrap(
                    spacing: 8,
                    children: PropertyType.values.map((type) {
                      final isSelected = _localFilters.type == type;
                      return FilterChip(
                        label: Text(_getPropertyTypeLabel(type)),
                        selected: isSelected,
                        onSelected: (selected) {
                          setState(() {
                            _localFilters = _localFilters.copyWith(
                              type: selected ? type : null,
                            );
                          });
                        },
                      );
                    }).toList(),
                  ),

                  const SizedBox(height: 24),

                  // Price range filter
                  Text(
                    'Rango de Precio',
                    style: Theme.of(context).textTheme.titleMedium?.copyWith(
                      fontWeight: FontWeight.w600,
                    ),
                  ),
                  const SizedBox(height: 8),
                  Row(
                    children: [
                      Expanded(
                        child: TextFormField(
                          decoration: const InputDecoration(
                            labelText: 'Precio mínimo',
                            prefixText: 'RD\$ ',
                            border: OutlineInputBorder(),
                          ),
                          keyboardType: TextInputType.number,
                          initialValue: _localFilters.minPrice?.toString(),
                          onChanged: (value) {
                            final price = double.tryParse(value);
                            setState(() {
                              _localFilters = _localFilters.copyWith(
                                minPrice: price,
                              );
                            });
                          },
                        ),
                      ),
                      const SizedBox(width: 16),
                      Expanded(
                        child: TextFormField(
                          decoration: const InputDecoration(
                            labelText: 'Precio máximo',
                            prefixText: 'RD\$ ',
                            border: OutlineInputBorder(),
                          ),
                          keyboardType: TextInputType.number,
                          initialValue: _localFilters.maxPrice?.toString(),
                          onChanged: (value) {
                            final price = double.tryParse(value);
                            setState(() {
                              _localFilters = _localFilters.copyWith(
                                maxPrice: price,
                              );
                            });
                          },
                        ),
                      ),
                    ],
                  ),

                  const SizedBox(height: 24),
                ],
              ),
            ),
          ),

          // Action buttons
          Padding(
            padding: const EdgeInsets.all(16),
            child: Row(
              children: [
                Expanded(
                  child: OutlinedButton(
                    onPressed: () => Navigator.of(context).pop(),
                    child: const Text('Cancelar'),
                  ),
                ),
                const SizedBox(width: 12),
                Expanded(
                  child: ElevatedButton(
                    onPressed: () {
                      ref
                          .read(mapProvider.notifier)
                          .applyFilters(_localFilters);
                      Navigator.of(context).pop();
                    },
                    child: const Text('Aplicar'),
                  ),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  String _getPropertyTypeLabel(PropertyType type) {
    switch (type) {
      case PropertyType.casa:
        return 'Casa';
      case PropertyType.apartamento:
        return 'Apartamento';
      case PropertyType.villa:
        return 'Villa';
      case PropertyType.penthouse:
        return 'Penthouse';
      case PropertyType.duplex:
        return 'Duplex';
      case PropertyType.estudio:
        return 'Estudio';
      case PropertyType.localComercial:
        return 'Local Comercial';
      case PropertyType.oficina:
        return 'Oficina';
      case PropertyType.terreno:
        return 'Terreno';
    }
  }
}
