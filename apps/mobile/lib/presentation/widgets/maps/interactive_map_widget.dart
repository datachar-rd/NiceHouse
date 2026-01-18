import 'package:flutter/material.dart';
import 'package:flutter_map/flutter_map.dart';
import 'package:latlong2/latlong.dart';
import 'package:geolocator/geolocator.dart';
import 'package:permission_handler/permission_handler.dart';

import '../../../data/models/property.dart';
import '../../../data/services/maps_service.dart';
import '../../../core/constants/app_constants.dart';
import '../../../core/utils/app_logger.dart';
import 'property_marker_widget.dart';
import 'map_controls_widget.dart';

/// Interactive map widget with Dominican Republic focus
class InteractiveMapWidget extends StatefulWidget {
  /// Properties to display on the map
  final List<Property> properties;

  /// Initial center coordinates
  final LatLng? center;

  /// Initial zoom level
  final double zoom;

  /// Selected property ID
  final String? selectedPropertyId;

  /// Callback when a property marker is tapped
  final Function(Property)? onPropertyTap;

  /// Callback when map bounds change
  final Function(LatLngBounds)? onBoundsChange;

  /// Callback when map is moved
  final Function(LatLng, double)? onMapMove;

  /// Callback when search is performed
  final Function(String)? onSearch;

  /// Show search controls
  final bool showSearch;

  /// Show location controls
  final bool showLocationControls;

  /// Enable clustering for many properties
  final bool enableClustering;

  /// Maximum zoom level
  final double maxZoom;

  /// Minimum zoom level
  final double minZoom;

  /// Loading state
  final bool loading;

  /// Error message
  final String? error;

  const InteractiveMapWidget({
    super.key,
    this.properties = const [],
    this.center,
    this.zoom = 10.0,
    this.selectedPropertyId,
    this.onPropertyTap,
    this.onBoundsChange,
    this.onMapMove,
    this.onSearch,
    this.showSearch = true,
    this.showLocationControls = true,
    this.enableClustering = true,
    this.maxZoom = 18.0,
    this.minZoom = 8.0,
    this.loading = false,
    this.error,
  });

  @override
  State<InteractiveMapWidget> createState() => _InteractiveMapWidgetState();
}

class _InteractiveMapWidgetState extends State<InteractiveMapWidget>
    with TickerProviderStateMixin {
  late final MapController _mapController;
  late AnimationController _animationController;

  LatLng? _userLocation;
  bool _isLocating = false;
  bool _hasLocationPermission = false;
  bool _isSearching = false;
  List<PlaceSearchResult> _searchResults = [];

  // Dominican Republic bounds
  static const LatLngBounds _drBounds = LatLngBounds(
    LatLng(17.5, -72.0), // Southwest
    LatLng(19.9, -68.3), // Northeast
  );

  // Default center (Santo Domingo)
  static const LatLng _defaultCenter = LatLng(18.4861, -69.9312);

  @override
  void initState() {
    super.initState();
    _mapController = MapController();
    _animationController = AnimationController(
      duration: const Duration(milliseconds: 500),
      vsync: this,
    );

    _checkLocationPermission();
  }

  @override
  void dispose() {
    _animationController.dispose();
    super.dispose();
  }

  /// Check and request location permission
  Future<void> _checkLocationPermission() async {
    final status = await Permission.location.status;
    setState(() {
      _hasLocationPermission = status.isGranted;
    });
  }

  /// Request location permission
  Future<bool> _requestLocationPermission() async {
    final status = await Permission.location.request();
    final granted = status.isGranted;

    setState(() {
      _hasLocationPermission = granted;
    });

    return granted;
  }

  /// Get user's current location
  Future<void> _getCurrentLocation() async {
    if (!_hasLocationPermission) {
      final granted = await _requestLocationPermission();
      if (!granted) {
        _showLocationPermissionDialog();
        return;
      }
    }

    setState(() {
      _isLocating = true;
    });

    try {
      final position = await Geolocator.getCurrentPosition(
        desiredAccuracy: LocationAccuracy.high,
        timeLimit: const Duration(seconds: 10),
      );

      final userLatLng = LatLng(position.latitude, position.longitude);

      // Check if location is within Dominican Republic
      if (_isInDominicanRepublic(userLatLng)) {
        setState(() {
          _userLocation = userLatLng;
        });

        // Animate to user location
        _animateToLocation(userLatLng, 14.0);
      } else {
        _showLocationOutsideDRDialog();
      }
    } catch (e) {
      _showLocationErrorDialog(e.toString());
    } finally {
      setState(() {
        _isLocating = false;
      });
    }
  }

  /// Check if coordinates are within Dominican Republic bounds
  bool _isInDominicanRepublic(LatLng location) {
    return _drBounds.contains(location);
  }

  /// Animate map to specific location
  void _animateToLocation(LatLng location, double zoom) {
    _mapController.move(location, zoom);
    _animationController.forward().then((_) {
      _animationController.reverse();
    });
  }

  /// Fit map to show all properties
  void _fitToProperties() {
    if (widget.properties.isEmpty) return;

    final bounds = _calculateBounds(widget.properties);
    _mapController.fitBounds(
      bounds,
      options: const FitBoundsOptions(padding: EdgeInsets.all(50.0)),
    );
  }

  /// Calculate bounds for a list of properties
  LatLngBounds _calculateBounds(List<Property> properties) {
    if (properties.isEmpty) return _drBounds;

    double minLat = properties.first.latitude;
    double maxLat = properties.first.latitude;
    double minLng = properties.first.longitude;
    double maxLng = properties.first.longitude;

    for (final property in properties) {
      minLat = minLat < property.latitude ? minLat : property.latitude;
      maxLat = maxLat > property.latitude ? maxLat : property.latitude;
      minLng = minLng < property.longitude ? minLng : property.longitude;
      maxLng = maxLng > property.longitude ? maxLng : property.longitude;
    }

    return LatLngBounds(LatLng(minLat, minLng), LatLng(maxLat, maxLng));
  }

  /// Handle map position change
  void _onPositionChanged(MapPosition position, bool hasGesture) {
    if (hasGesture) {
      widget.onMapMove?.call(position.center!, position.zoom!);

      // Calculate bounds and notify parent
      final bounds = _mapController.bounds;
      if (bounds != null) {
        widget.onBoundsChange?.call(bounds);
      }
    }
  }

  /// Handle property marker tap
  void _onPropertyMarkerTap(Property property) {
    // Animate to property location
    _animateToLocation(LatLng(property.latitude, property.longitude), 16.0);

    widget.onPropertyTap?.call(property);
  }

  /// Handle search query
  Future<void> _handleSearch(String query) async {
    if (query.trim().isEmpty) {
      setState(() {
        _searchResults = [];
        _isSearching = false;
      });
      return;
    }

    setState(() {
      _isSearching = true;
    });

    try {
      // Use current map center or user location as bias
      final biasPosition =
          _userLocation ?? _mapController.center ?? _defaultCenter;

      // First try geocoding the address
      final geocodeResult = await MapsService.instance.geocodeAddress(
        query,
        biasPosition: biasPosition,
      );

      if (geocodeResult != null) {
        // Animate to geocoded location
        _animateToLocation(geocodeResult.position, 15.0);

        // Notify parent about search
        widget.onSearch?.call(query);
      } else {
        // If geocoding fails, try place search
        final placeResults = await MapsService.instance.searchPlaces(
          query,
          biasPosition,
          radiusKm: 50.0,
          maxResults: 10,
        );

        setState(() {
          _searchResults = placeResults;
        });

        if (placeResults.isNotEmpty) {
          // Animate to first result
          _animateToLocation(placeResults.first.position, 15.0);
        }
      }
    } catch (e) {
      AppLogger.error('Search failed for query: $query', e);
      _showSearchErrorDialog(query);
    } finally {
      setState(() {
        _isSearching = false;
      });
    }
  }

  /// Show location permission dialog
  void _showLocationPermissionDialog() {
    showDialog(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('Permiso de Ubicación'),
        content: const Text(
          'Para mostrar tu ubicación en el mapa, necesitamos acceso a tu ubicación. '
          'Puedes habilitarlo en la configuración de la aplicación.',
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(context).pop(),
            child: const Text('Cancelar'),
          ),
          TextButton(
            onPressed: () {
              Navigator.of(context).pop();
              openAppSettings();
            },
            child: const Text('Configuración'),
          ),
        ],
      ),
    );
  }

  /// Show location outside DR dialog
  void _showLocationOutsideDRDialog() {
    showDialog(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('Ubicación Fuera de RD'),
        content: const Text(
          'Tu ubicación actual está fuera de República Dominicana. '
          'Esta aplicación está enfocada en propiedades dominicanas.',
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(context).pop(),
            child: const Text('Entendido'),
          ),
        ],
      ),
    );
  }

  /// Show location error dialog
  void _showLocationErrorDialog(String error) {
    showDialog(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('Error de Ubicación'),
        content: Text(
          'No se pudo obtener tu ubicación: $error\n\n'
          'Asegúrate de que el GPS esté activado y tengas conexión.',
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(context).pop(),
            child: const Text('Cerrar'),
          ),
        ],
      ),
    );
  }

  /// Show search error dialog
  void _showSearchErrorDialog(String query) {
    showDialog(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('Error de Búsqueda'),
        content: Text(
          'No se pudo buscar "$query".\n\n'
          'Verifica tu conexión a internet e intenta de nuevo.',
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(context).pop(),
            child: const Text('Cerrar'),
          ),
        ],
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    if (widget.error != null) {
      return _buildErrorWidget();
    }

    return Stack(
      children: [
        // Map
        FlutterMap(
          mapController: _mapController,
          options: MapOptions(
            center: widget.center ?? _defaultCenter,
            zoom: widget.zoom,
            minZoom: widget.minZoom,
            maxZoom: widget.maxZoom,
            bounds: _drBounds,
            boundsOptions: const BoundsOptions(
              boundsMode: BoundsMode.bounceBack,
            ),
            onPositionChanged: _onPositionChanged,
            interactiveFlags: InteractiveFlag.all,
          ),
          children: [
            // Tile layer
            TileLayer(
              urlTemplate: AppConstants.mapTileUrl,
              userAgentPackageName: 'com.nicehouse.mobile',
              maxZoom: widget.maxZoom,
              backgroundColor: Colors.grey[100],
            ),

            // User location marker
            if (_userLocation != null)
              MarkerLayer(
                markers: [
                  Marker(
                    point: _userLocation!,
                    width: 20,
                    height: 20,
                    builder: (context) => AnimatedBuilder(
                      animation: _animationController,
                      builder: (context, child) => Transform.scale(
                        scale: 1.0 + (_animationController.value * 0.3),
                        child: Container(
                          decoration: BoxDecoration(
                            color: Colors.blue,
                            shape: BoxShape.circle,
                            border: Border.all(color: Colors.white, width: 3),
                            boxShadow: [
                              BoxShadow(
                                color: Colors.blue.withOpacity(0.3),
                                blurRadius: 10,
                                spreadRadius: 5,
                              ),
                            ],
                          ),
                        ),
                      ),
                    ),
                  ),
                ],
              ),

            // Search result markers
            if (_searchResults.isNotEmpty)
              MarkerLayer(
                markers: _searchResults.map((result) {
                  return Marker(
                    point: result.position,
                    width: 30,
                    height: 30,
                    builder: (context) => Container(
                      decoration: BoxDecoration(
                        color: Colors.orange,
                        shape: BoxShape.circle,
                        border: Border.all(color: Colors.white, width: 2),
                        boxShadow: [
                          BoxShadow(
                            color: Colors.black.withOpacity(0.3),
                            blurRadius: 4,
                            offset: const Offset(0, 2),
                          ),
                        ],
                      ),
                      child: const Icon(
                        Icons.place,
                        color: Colors.white,
                        size: 16,
                      ),
                    ),
                  );
                }).toList(),
              ),

            // Property markers
            if (widget.properties.isNotEmpty)
              MarkerLayer(
                markers: widget.properties.map((property) {
                  return Marker(
                    point: LatLng(property.latitude, property.longitude),
                    width: 40,
                    height: 50,
                    builder: (context) => PropertyMarkerWidget(
                      property: property,
                      isSelected: property.id == widget.selectedPropertyId,
                      onTap: () => _onPropertyMarkerTap(property),
                      useDominicanTheme: true,
                    ),
                  );
                }).toList(),
              ),
          ],
        ),

        // Loading overlay
        if (widget.loading || _isSearching)
          Container(
            color: Colors.white.withOpacity(0.8),
            child: Center(
              child: Column(
                mainAxisSize: MainAxisSize.min,
                children: [
                  const CircularProgressIndicator(),
                  if (_isSearching) ...[
                    const SizedBox(height: 16),
                    const Text('Buscando...'),
                  ],
                ],
              ),
            ),
          ),

        // Map controls
        if (widget.showSearch || widget.showLocationControls)
          Positioned(
            top: MediaQuery.of(context).padding.top + 16,
            left: 16,
            right: 16,
            child: MapControlsWidget(
              onSearch: _handleSearch,
              onFitToProperties: _fitToProperties,
              onGetLocation: _getCurrentLocation,
              isLocating: _isLocating,
              hasLocationPermission: _hasLocationPermission,
              propertiesCount: widget.properties.length,
              showSearch: widget.showSearch,
              showLocationControls: widget.showLocationControls,
            ),
          ),

        // Properties count badge
        if (widget.properties.isNotEmpty)
          Positioned(
            bottom: 16,
            left: 16,
            child: Container(
              padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
              decoration: BoxDecoration(
                color: Colors.white,
                borderRadius: BorderRadius.circular(20),
                boxShadow: [
                  BoxShadow(
                    color: Colors.black.withOpacity(0.1),
                    blurRadius: 8,
                    offset: const Offset(0, 2),
                  ),
                ],
              ),
              child: Text(
                '${widget.properties.length} propiedades',
                style: Theme.of(
                  context,
                ).textTheme.bodySmall?.copyWith(fontWeight: FontWeight.w600),
              ),
            ),
          ),
      ],
    );
  }

  Widget _buildErrorWidget() {
    return Container(
      color: Colors.grey[100],
      child: Center(
        child: Column(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            Icon(Icons.error_outline, size: 64, color: Colors.red[400]),
            const SizedBox(height: 16),
            Text(
              'Error al cargar el mapa',
              style: Theme.of(context).textTheme.headlineSmall?.copyWith(
                color: Colors.red[700],
                fontWeight: FontWeight.w600,
              ),
            ),
            const SizedBox(height: 8),
            Padding(
              padding: const EdgeInsets.symmetric(horizontal: 32),
              child: Text(
                widget.error!,
                textAlign: TextAlign.center,
                style: Theme.of(
                  context,
                ).textTheme.bodyMedium?.copyWith(color: Colors.grey[600]),
              ),
            ),
            const SizedBox(height: 24),
            ElevatedButton(
              onPressed: () {
                // TODO: Implement retry functionality
              },
              child: const Text('Reintentar'),
            ),
          ],
        ),
      ),
    );
  }
}
