import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:latlong2/latlong.dart';

import '../../providers/map_provider.dart';
import '../../widgets/maps/interactive_map_widget.dart';
import '../../../data/models/property.dart';
import '../../../core/constants/app_constants.dart';

/// Map search screen with advanced filtering and search capabilities
class MapSearchScreen extends ConsumerStatefulWidget {
  final PropertyFilters? initialFilters;
  final LatLng? initialCenter;
  final String? initialQuery;
  
  const MapSearchScreen({
    super.key,
    this.initialFilters,
    this.initialCenter,
    this.initialQuery,
  });

  @override
  ConsumerState<MapSearchScreen> createState() => _MapSearchScreenState();
}

class _MapSearchScreenState extends ConsumerState<MapSearchScreen> {
  final TextEditingController _searchController = TextEditingController();
  bool _showFilters = false;
  
  @override
  void initState() {
    super.initState();
    
    // Initialize with provided parameters
    if (widget.initialQuery != null) {
      _searchController.text = widget.initialQuery!;
    }
    
    WidgetsBinding.instance.addPostFrameCallback((_) {
      final mapNotifier = ref.read(mapProvider.notifier);
      
      // Set initial center if provided
      if (widget.initialCenter != null) {
        mapNotifier.updateMapPosition(widget.initialCenter!, 14.0);
      }
      
      // Apply initial filters if provided
      if (widget.initialFilters != null) {
        mapNotifier.applyFilters(widget.initialFilters!);
      }
      
      // Perform initial search if query provided
      if (widget.initialQuery != null) {
        mapNotifier.searchProperties(widget.initialQuery!);
      }
    });
  }
  
  @override
  void dispose() {
    _searchController.dispose();
    super.dispose();
  }
  
  @override
  Widget build(BuildContext context) {
    final mapState = ref.watch(mapProvider);
    
    return Scaffold(
      appBar: AppBar(
        title: const Text('Buscar Propiedades'),
        backgroundColor: Colors.white,
        foregroundColor: Colors.black,
        elevation: 0,
        bottom: PreferredSize(
          preferredSize: const Size.fromHeight(60),
          child: _buildSearchBar(),
        ),
      ),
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
            showSearch: false, // We have our own search bar
            showLocationControls: true,
          ),
          
          // Filters panel
          if (_showFilters)
            Positioned(
              top: 0,
              left: 0,
              right: 0,
              child: _buildFiltersPanel(),
            ),
          
          // Results summary
          Positioned(
            bottom: 16,
            left: 16,
            right: 16,
            child: _buildResultsSummary(),
          ),
        ],
      ),
      floatingActionButton: _buildFiltersFAB(),
    );
  }
  
  /// Build search bar
  Widget _buildSearchBar() {
    return Container(
      padding: const EdgeInsets.all(16),
      child: TextField(
        controller: _searchController,
        decoration: InputDecoration(
          hintText: 'Buscar por ubicación, tipo de propiedad...',
          prefixIcon: const Icon(Icons.search),
          suffixIcon: _searchController.text.isNotEmpty
              ? IconButton(
                  icon: const Icon(Icons.clear),
                  onPressed: () {
                    _searchController.clear();
                    _onSearch('');
                  },
                )
              : null,
          border: OutlineInputBorder(
            borderRadius: BorderRadius.circular(12),
            borderSide: BorderSide.none,
          ),
          filled: true,
          fillColor: Colors.grey[100],
        ),
        onSubmitted: _onSearch,
        textInputAction: TextInputAction.search,
      ),
    );
  }
  
  /// Build filters panel
  Widget _buildFiltersPanel() {
    final mapState = ref.watch(mapProvider);
    
    return Container(
      margin: const EdgeInsets.all(16),
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(12),
        boxShadow: [
          BoxShadow(
            color: Colors.black.withOpacity(0.1),
            blurRadius: 8,
            offset: const Offset(0, 2),
          ),
        ],
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        mainAxisSize: MainAxisSize.min,
        children: [
          // Header
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              Text(
                'Filtros',
                style: Theme.of(context).textTheme.titleLarge?.copyWith(
                  fontWeight: FontWeight.bold,
                ),
              ),
              Row(
                children: [
                  TextButton(
                    onPressed: () {
                      ref.read(mapProvider.notifier).clearFilters();
                    },
                    child: const Text('Limpiar'),
                  ),
                  IconButton(
                    onPressed: () {
                      setState(() {
                        _showFilters = false;
                      });
                    },
                    icon: const Icon(Icons.close),
                  ),
                ],
              ),
            ],
          ),
          
          const SizedBox(height: 16),
          
          // Property type chips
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
              final isSelected = mapState.filters.type == type;
              return FilterChip(
                label: Text(_getPropertyTypeLabel(type)),
                selected: isSelected,
                onSelected: (selected) {
                  final newFilters = mapState.filters.copyWith(
                    type: selected ? type : null,
                  );
                  ref.read(mapProvider.notifier).applyFilters(newFilters);
                },
              );
            }).toList(),
          ),
          
          const SizedBox(height: 16),
          
          // Price range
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
                    labelText: 'Mínimo',
                    prefixText: 'RD\$ ',
                    border: OutlineInputBorder(),
                    isDense: true,
                  ),
                  keyboardType: TextInputType.number,
                  initialValue: mapState.filters.minPrice?.toString(),
                  onChanged: (value) {
                    final price = double.tryParse(value);
                    final newFilters = mapState.filters.copyWith(
                      minPrice: price,
                    );
                    ref.read(mapProvider.notifier).applyFilters(newFilters);
                  },
                ),
              ),
              const SizedBox(width: 16),
              Expanded(
                child: TextFormField(
                  decoration: const InputDecoration(
                    labelText: 'Máximo',
                    prefixText: 'RD\$ ',
                    border: OutlineInputBorder(),
                    isDense: true,
                  ),
                  keyboardType: TextInputType.number,
                  initialValue: mapState.filters.maxPrice?.toString(),
                  onChanged: (value) {
                    final price = double.tryParse(value);
                    final newFilters = mapState.filters.copyWith(
                      maxPrice: price,
                    );
                    ref.read(mapProvider.notifier).applyFilters(newFilters);
                  },
                ),
              ),
            ],
          ),
          
          const SizedBox(height: 16),
          
          // Bedrooms and bathrooms
          Row(
            children: [
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      'Habitaciones',
                      style: Theme.of(context).textTheme.titleSmall,
                    ),
                    const SizedBox(height: 4),
                    DropdownButtonFormField<int>(
                      decoration: const InputDecoration(
                        border: OutlineInputBorder(),
                        isDense: true,
                      ),
                      value: mapState.filters.minBedrooms,
                      items: [
                        const DropdownMenuItem(value: null, child: Text('Cualquiera')),
                        ...List.generate(6, (i) => i + 1).map(
                          (bedrooms) => DropdownMenuItem(
                            value: bedrooms,
                            child: Text('$bedrooms+'),
                          ),
                        ),
                      ],
                      onChanged: (value) {
                        final newFilters = mapState.filters.copyWith(
                          minBedrooms: value,
                        );
                        ref.read(mapProvider.notifier).applyFilters(newFilters);
                      },
                    ),
                  ],
                ),
              ),
              const SizedBox(width: 16),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      'Baños',
                      style: Theme.of(context).textTheme.titleSmall,
                    ),
                    const SizedBox(height: 4),
                    DropdownButtonFormField<int>(
                      decoration: const InputDecoration(
                        border: OutlineInputBorder(),
                        isDense: true,
                      ),
                      value: mapState.filters.minBathrooms,
                      items: [
                        const DropdownMenuItem(value: null, child: Text('Cualquiera')),
                        ...List.generate(5, (i) => i + 1).map(
                          (bathrooms) => DropdownMenuItem(
                            value: bathrooms,
                            child: Text('$bathrooms+'),
                          ),
                        ),
                      ],
                      onChanged: (value) {
                        final newFilters = mapState.filters.copyWith(
                          minBathrooms: value,
                        );
                        ref.read(mapProvider.notifier).applyFilters(newFilters);
                      },
                    ),
                  ],
                ),
              ),
            ],
          ),
        ],
      ),
    );
  }
  
  /// Build results summary
  Widget _buildResultsSummary() {
    final mapState = ref.watch(mapProvider);
    
    if (mapState.filteredProperties.isEmpty && !mapState.isLoading) {
      return Container(
        padding: const EdgeInsets.all(16),
        decoration: BoxDecoration(
          color: Colors.white,
          borderRadius: BorderRadius.circular(12),
          boxShadow: [
            BoxShadow(
              color: Colors.black.withOpacity(0.1),
              blurRadius: 8,
              offset: const Offset(0, 2),
            ),
          ],
        ),
        child: Row(
          children: [
            Icon(
              Icons.info_outline,
              color: Colors.grey[600],
            ),
            const SizedBox(width: 12),
            Expanded(
              child: Text(
                'No se encontraron propiedades con los filtros aplicados',
                style: Theme.of(context).textTheme.bodyMedium?.copyWith(
                  color: Colors.grey[600],
                ),
              ),
            ),
          ],
        ),
      );
    }
    
    if (mapState.filteredProperties.isNotEmpty) {
      return Container(
        padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
        decoration: BoxDecoration(
          color: AppConstants.dominicanColors.primary,
          borderRadius: BorderRadius.circular(12),
          boxShadow: [
            BoxShadow(
              color: Colors.black.withOpacity(0.1),
              blurRadius: 8,
              offset: const Offset(0, 2),
            ),
          ],
        ),
        child: Row(
          mainAxisSize: MainAxisSize.min,
          children: [
            const Icon(
              Icons.home,
              color: Colors.white,
              size: 20,
            ),
            const SizedBox(width: 8),
            Text(
              '${mapState.filteredProperties.length} propiedades encontradas',
              style: const TextStyle(
                color: Colors.white,
                fontWeight: FontWeight.w600,
              ),
            ),
          ],
        ),
      );
    }
    
    return const SizedBox.shrink();
  }
  
  /// Build filters FAB
  Widget _buildFiltersFAB() {
    final hasActiveFilters = ref.watch(hasActiveFiltersProvider);
    
    return FloatingActionButton(
      onPressed: () {
        setState(() {
          _showFilters = !_showFilters;
        });
      },
      backgroundColor: hasActiveFilters 
          ? AppConstants.dominicanColors.secondary
          : AppConstants.dominicanColors.primary,
      child: Stack(
        children: [
          const Center(
            child: Icon(
              Icons.tune,
              color: Colors.white,
            ),
          ),
          if (hasActiveFilters)
            Positioned(
              top: 8,
              right: 8,
              child: Container(
                width: 8,
                height: 8,
                decoration: const BoxDecoration(
                  color: Colors.white,
                  shape: BoxShape.circle,
                ),
              ),
            ),
        ],
      ),
    );
  }
  
  /// Handle search
  void _onSearch(String query) {
    ref.read(mapProvider.notifier).searchProperties(query);
  }
  
  /// Handle property tap
  void _onPropertyTap(Property property) {
    ref.read(mapProvider.notifier).selectProperty(property.id);
    _showPropertyDetails(property);
  }
  
  /// Handle map bounds change
  void _onMapBoundsChange(LatLngBounds bounds) {
    // Debounce the bounds change to avoid too many API calls
    Future.delayed(const Duration(milliseconds: 500), () {
      ref.read(mapProvider.notifier).loadPropertiesInBounds(bounds);
    });
  }
  
  /// Handle map move
  void _onMapMove(LatLng center, double zoom) {
    ref.read(mapProvider.notifier).updateMapPosition(center, zoom);
  }
  
  /// Show property details
  void _showPropertyDetails(Property property) {
    showModalBottomSheet(
      context: context,
      isScrollControlled: true,
      backgroundColor: Colors.transparent,
      builder: (context) => DraggableScrollableSheet(
        initialChildSize: 0.6,
        minChildSize: 0.3,
        maxChildSize: 0.9,
        builder: (context, scrollController) {
          return Container(
            decoration: const BoxDecoration(
              color: Colors.white,
              borderRadius: BorderRadius.vertical(top: Radius.circular(20)),
            ),
            child: SingleChildScrollView(
              controller: scrollController,
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  // Handle
                  Center(
                    child: Container(
                      margin: const EdgeInsets.only(top: 12),
                      width: 40,
                      height: 4,
                      decoration: BoxDecoration(
                        color: Colors.grey[300],
                        borderRadius: BorderRadius.circular(2),
                      ),
                    ),
                  ),
                  
                  // Property image
                  if (property.images.isNotEmpty)
                    Container(
                      height: 200,
                      margin: const EdgeInsets.all(16),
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
                                style: Theme.of(context).textTheme.headlineSmall?.copyWith(
                                  fontWeight: FontWeight.bold,
                                ),
                              ),
                            ),
                            Text(
                              AppConstants.formatPrice(property.price),
                              style: Theme.of(context).textTheme.headlineSmall?.copyWith(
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
                            Icon(
                              Icons.location_on,
                              size: 16,
                              color: Colors.grey[600],
                            ),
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
                        
                        const SizedBox(height: 16),
                        
                        // Property details
                        Row(
                          children: [
                            if (property.bedrooms != null) ...[
                              Icon(
                                Icons.bed,
                                size: 20,
                                color: Colors.grey[600],
                              ),
                              const SizedBox(width: 4),
                              Text('${property.bedrooms}'),
                              const SizedBox(width: 16),
                            ],
                            if (property.bathrooms != null) ...[
                              Icon(
                                Icons.bathroom,
                                size: 20,
                                color: Colors.grey[600],
                              ),
                              const SizedBox(width: 4),
                              Text('${property.bathrooms}'),
                              const SizedBox(width: 16),
                            ],
                            if (property.areaM2 != null) ...[
                              Icon(
                                Icons.square_foot,
                                size: 20,
                                color: Colors.grey[600],
                              ),
                              const SizedBox(width: 4),
                              Text('${property.areaM2!.toInt()}m²'),
                            ],
                          ],
                        ),
                        
                        const SizedBox(height: 24),
                        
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
                                  Navigator.of(context).pop();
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
            ),
          );
        },
      ),
    );
  }
  
  /// Get property type label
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