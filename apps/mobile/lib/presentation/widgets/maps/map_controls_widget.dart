import 'package:flutter/material.dart';

/// Map controls widget with search and location functionality
class MapControlsWidget extends StatefulWidget {
  /// Callback when search is performed
  final Function(String)? onSearch;

  /// Callback to fit map to all properties
  final VoidCallback? onFitToProperties;

  /// Callback to get user location
  final VoidCallback? onGetLocation;

  /// Whether location is being fetched
  final bool isLocating;

  /// Whether location permission is granted
  final bool hasLocationPermission;

  /// Number of properties currently displayed
  final int propertiesCount;

  /// Show search controls
  final bool showSearch;

  /// Show location controls
  final bool showLocationControls;

  const MapControlsWidget({
    super.key,
    this.onSearch,
    this.onFitToProperties,
    this.onGetLocation,
    this.isLocating = false,
    this.hasLocationPermission = false,
    this.propertiesCount = 0,
    this.showSearch = true,
    this.showLocationControls = true,
  });

  @override
  State<MapControlsWidget> createState() => _MapControlsWidgetState();
}

class _MapControlsWidgetState extends State<MapControlsWidget> {
  final TextEditingController _searchController = TextEditingController();
  bool _isSearchExpanded = false;

  @override
  void dispose() {
    _searchController.dispose();
    super.dispose();
  }

  /// Handle search submission
  void _handleSearch() {
    final query = _searchController.text.trim();
    if (query.isNotEmpty) {
      widget.onSearch?.call(query);
      _collapseSearch();
    }
  }

  /// Expand search input
  void _expandSearch() {
    setState(() {
      _isSearchExpanded = true;
    });
  }

  /// Collapse search input
  void _collapseSearch() {
    setState(() {
      _isSearchExpanded = false;
    });
    _searchController.clear();
    FocusScope.of(context).unfocus();
  }

  @override
  Widget build(BuildContext context) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        // Search controls
        if (widget.showSearch)
          AnimatedContainer(
            duration: const Duration(milliseconds: 300),
            width: _isSearchExpanded ? double.infinity : 56,
            height: 56,
            child: _isSearchExpanded
                ? _buildExpandedSearch()
                : _buildCollapsedSearch(),
          ),

        const SizedBox(height: 12),

        // Action buttons row
        Row(
          children: [
            // Location button
            if (widget.showLocationControls) _buildLocationButton(),

            const SizedBox(width: 12),

            // Fit to properties button
            if (widget.propertiesCount > 0) _buildFitToPropertiesButton(),

            const Spacer(),

            // Properties count badge
            if (widget.propertiesCount > 0) _buildPropertiesCountBadge(),
          ],
        ),
      ],
    );
  }

  Widget _buildCollapsedSearch() {
    return Container(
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
          onTap: _expandSearch,
          borderRadius: BorderRadius.circular(28),
          child: const SizedBox(
            width: 56,
            height: 56,
            child: Icon(Icons.search, color: Colors.grey),
          ),
        ),
      ),
    );
  }

  Widget _buildExpandedSearch() {
    return Container(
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
      child: Row(
        children: [
          // Search input
          Expanded(
            child: TextField(
              controller: _searchController,
              autofocus: true,
              decoration: const InputDecoration(
                hintText: 'Buscar en República Dominicana...',
                border: InputBorder.none,
                contentPadding: EdgeInsets.symmetric(
                  horizontal: 20,
                  vertical: 16,
                ),
              ),
              onSubmitted: (_) => _handleSearch(),
              textInputAction: TextInputAction.search,
            ),
          ),

          // Search button
          Material(
            color: Colors.transparent,
            child: InkWell(
              onTap: _handleSearch,
              borderRadius: const BorderRadius.only(
                topRight: Radius.circular(28),
                bottomRight: Radius.circular(28),
              ),
              child: const Padding(
                padding: EdgeInsets.all(16),
                child: Icon(Icons.search, color: Colors.blue),
              ),
            ),
          ),

          // Close button
          Material(
            color: Colors.transparent,
            child: InkWell(
              onTap: _collapseSearch,
              borderRadius: const BorderRadius.only(
                topRight: Radius.circular(28),
                bottomRight: Radius.circular(28),
              ),
              child: const Padding(
                padding: EdgeInsets.all(16),
                child: Icon(Icons.close, color: Colors.grey),
              ),
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildLocationButton() {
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
          onTap: widget.isLocating ? null : widget.onGetLocation,
          borderRadius: BorderRadius.circular(28),
          child: widget.isLocating
              ? const Padding(
                  padding: EdgeInsets.all(16),
                  child: CircularProgressIndicator(strokeWidth: 2),
                )
              : Icon(
                  widget.hasLocationPermission
                      ? Icons.my_location
                      : Icons.location_disabled,
                  color: widget.hasLocationPermission
                      ? Colors.blue
                      : Colors.grey,
                ),
        ),
      ),
    );
  }

  Widget _buildFitToPropertiesButton() {
    return Container(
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
          onTap: widget.onFitToProperties,
          borderRadius: BorderRadius.circular(28),
          child: Padding(
            padding: const EdgeInsets.symmetric(horizontal: 16),
            child: Row(
              mainAxisSize: MainAxisSize.min,
              children: [
                const Icon(Icons.fit_screen, color: Colors.blue, size: 20),
                const SizedBox(width: 8),
                Text(
                  'Ver Todas',
                  style: Theme.of(context).textTheme.bodyMedium?.copyWith(
                    color: Colors.blue,
                    fontWeight: FontWeight.w600,
                  ),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }

  Widget _buildPropertiesCountBadge() {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
      decoration: BoxDecoration(
        color: Colors.blue,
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
        '${widget.propertiesCount}',
        style: Theme.of(context).textTheme.bodySmall?.copyWith(
          color: Colors.white,
          fontWeight: FontWeight.bold,
        ),
      ),
    );
  }
}

/// Map filter controls widget
class MapFilterControlsWidget extends StatefulWidget {
  /// Current filter values
  final MapFilters filters;

  /// Callback when filters change
  final Function(MapFilters)? onFiltersChange;

  const MapFilterControlsWidget({
    super.key,
    required this.filters,
    this.onFiltersChange,
  });

  @override
  State<MapFilterControlsWidget> createState() =>
      _MapFilterControlsWidgetState();
}

class _MapFilterControlsWidgetState extends State<MapFilterControlsWidget> {
  bool _isExpanded = false;
  late MapFilters _localFilters;

  @override
  void initState() {
    super.initState();
    _localFilters = widget.filters;
  }

  /// Toggle filter panel
  void _toggleFilters() {
    setState(() {
      _isExpanded = !_isExpanded;
    });
  }

  /// Apply filters
  void _applyFilters() {
    widget.onFiltersChange?.call(_localFilters);
    _toggleFilters();
  }

  /// Clear all filters
  void _clearFilters() {
    setState(() {
      _localFilters = const MapFilters();
    });
    widget.onFiltersChange?.call(_localFilters);
  }

  /// Count active filters
  int get _activeFiltersCount {
    int count = 0;
    if (_localFilters.propertyTypes.isNotEmpty) count++;
    if (_localFilters.transactionType != null) count++;
    if (_localFilters.priceRange != null) count++;
    if (_localFilters.bedrooms != null) count++;
    if (_localFilters.bathrooms != null) count++;
    return count;
  }

  @override
  Widget build(BuildContext context) {
    return Column(
      children: [
        // Filter toggle button
        Container(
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
              onTap: _toggleFilters,
              borderRadius: BorderRadius.circular(28),
              child: Stack(
                children: [
                  const Center(child: Icon(Icons.tune, color: Colors.blue)),
                  if (_activeFiltersCount > 0)
                    Positioned(
                      top: 8,
                      right: 8,
                      child: Container(
                        width: 16,
                        height: 16,
                        decoration: const BoxDecoration(
                          color: Colors.red,
                          shape: BoxShape.circle,
                        ),
                        child: Center(
                          child: Text(
                            '$_activeFiltersCount',
                            style: const TextStyle(
                              color: Colors.white,
                              fontSize: 10,
                              fontWeight: FontWeight.bold,
                            ),
                          ),
                        ),
                      ),
                    ),
                ],
              ),
            ),
          ),
        ),

        // Filter panel
        if (_isExpanded)
          Container(
            margin: const EdgeInsets.only(top: 12),
            padding: const EdgeInsets.all(16),
            decoration: BoxDecoration(
              color: Colors.white,
              borderRadius: BorderRadius.circular(16),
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
              children: [
                // Header
                Row(
                  mainAxisAlignment: MainAxisAlignment.spaceBetween,
                  children: [
                    Text(
                      'Filtros',
                      style: Theme.of(context).textTheme.titleMedium?.copyWith(
                        fontWeight: FontWeight.bold,
                      ),
                    ),
                    if (_activeFiltersCount > 0)
                      TextButton(
                        onPressed: _clearFilters,
                        child: const Text('Limpiar'),
                      ),
                  ],
                ),

                const SizedBox(height: 16),

                // Transaction type
                Text(
                  'Tipo de Transacción',
                  style: Theme.of(context).textTheme.titleSmall,
                ),
                const SizedBox(height: 8),
                Row(
                  children: [
                    _buildFilterChip(
                      'Venta',
                      _localFilters.transactionType == 'venta',
                      () => setState(() {
                        _localFilters = _localFilters.copyWith(
                          transactionType:
                              _localFilters.transactionType == 'venta'
                              ? null
                              : 'venta',
                        );
                      }),
                    ),
                    const SizedBox(width: 8),
                    _buildFilterChip(
                      'Alquiler',
                      _localFilters.transactionType == 'alquiler',
                      () => setState(() {
                        _localFilters = _localFilters.copyWith(
                          transactionType:
                              _localFilters.transactionType == 'alquiler'
                              ? null
                              : 'alquiler',
                        );
                      }),
                    ),
                  ],
                ),

                const SizedBox(height: 16),

                // Apply button
                SizedBox(
                  width: double.infinity,
                  child: ElevatedButton(
                    onPressed: _applyFilters,
                    child: Text(
                      _activeFiltersCount > 0
                          ? 'Aplicar Filtros ($_activeFiltersCount)'
                          : 'Aplicar Filtros',
                    ),
                  ),
                ),
              ],
            ),
          ),
      ],
    );
  }

  Widget _buildFilterChip(String label, bool isSelected, VoidCallback onTap) {
    return GestureDetector(
      onTap: onTap,
      child: Container(
        padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
        decoration: BoxDecoration(
          color: isSelected ? Colors.blue : Colors.grey[200],
          borderRadius: BorderRadius.circular(16),
        ),
        child: Text(
          label,
          style: TextStyle(
            color: isSelected ? Colors.white : Colors.grey[700],
            fontSize: 12,
            fontWeight: FontWeight.w500,
          ),
        ),
      ),
    );
  }
}

/// Map filters data class
class MapFilters {
  final List<String> propertyTypes;
  final String? transactionType;
  final PriceRange? priceRange;
  final int? bedrooms;
  final int? bathrooms;

  const MapFilters({
    this.propertyTypes = const [],
    this.transactionType,
    this.priceRange,
    this.bedrooms,
    this.bathrooms,
  });

  MapFilters copyWith({
    List<String>? propertyTypes,
    String? transactionType,
    PriceRange? priceRange,
    int? bedrooms,
    int? bathrooms,
  }) {
    return MapFilters(
      propertyTypes: propertyTypes ?? this.propertyTypes,
      transactionType: transactionType ?? this.transactionType,
      priceRange: priceRange ?? this.priceRange,
      bedrooms: bedrooms ?? this.bedrooms,
      bathrooms: bathrooms ?? this.bathrooms,
    );
  }
}

/// Price range data class
class PriceRange {
  final double? min;
  final double? max;

  const PriceRange({this.min, this.max});
}
