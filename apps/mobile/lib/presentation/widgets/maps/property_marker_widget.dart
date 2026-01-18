import 'package:flutter/material.dart';
import '../../../data/models/property.dart';
import '../../../core/constants/app_constants.dart';

/// Property marker widget with Dominican Republic styling
class PropertyMarkerWidget extends StatefulWidget {
  /// Property data
  final Property property;

  /// Whether this marker is selected
  final bool isSelected;

  /// Callback when marker is tapped
  final VoidCallback? onTap;

  /// Marker size
  final PropertyMarkerSize size;

  /// Dominican Republic styling theme
  final bool useDominicanTheme;

  const PropertyMarkerWidget({
    super.key,
    required this.property,
    this.isSelected = false,
    this.onTap,
    this.size = PropertyMarkerSize.medium,
    this.useDominicanTheme = false,
  });

  @override
  State<PropertyMarkerWidget> createState() => _PropertyMarkerWidgetState();
}

class _PropertyMarkerWidgetState extends State<PropertyMarkerWidget>
    with SingleTickerProviderStateMixin {
  late AnimationController _animationController;
  late Animation<double> _scaleAnimation;
  bool _showPrice = false;

  @override
  void initState() {
    super.initState();
    _animationController = AnimationController(
      duration: const Duration(milliseconds: 200),
      vsync: this,
    );
    _scaleAnimation = Tween<double>(begin: 1.0, end: 1.2).animate(
      CurvedAnimation(parent: _animationController, curve: Curves.easeInOut),
    );

    // Show price for selected markers
    _showPrice = widget.isSelected;
  }

  @override
  void didUpdateWidget(PropertyMarkerWidget oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (widget.isSelected != oldWidget.isSelected) {
      setState(() {
        _showPrice = widget.isSelected;
      });

      if (widget.isSelected) {
        _animationController.forward();
      } else {
        _animationController.reverse();
      }
    }
  }

  @override
  void dispose() {
    _animationController.dispose();
    super.dispose();
  }

  /// Get property type icon
  IconData _getPropertyIcon() {
    switch (widget.property.propertyType) {
      case PropertyType.casa:
        return Icons.home;
      case PropertyType.apartamento:
        return Icons.apartment;
      case PropertyType.villa:
        return Icons.villa;
      case PropertyType.penthouse:
        return Icons.business;
      case PropertyType.duplex:
        return Icons.home_work;
      case PropertyType.estudio:
        return Icons.meeting_room;
      case PropertyType.localComercial:
        return Icons.store;
      case PropertyType.oficina:
        return Icons.business_center;
      case PropertyType.terreno:
        return Icons.landscape;
    }
  }

  /// Get property type color
  Color _getPropertyColor() {
    if (widget.useDominicanTheme) {
      return AppConstants.dominicanColors.primary;
    }

    switch (widget.property.propertyType) {
      case PropertyType.casa:
        return Colors.green;
      case PropertyType.apartamento:
        return Colors.blue;
      case PropertyType.villa:
        return Colors.green[700]!;
      case PropertyType.penthouse:
        return Colors.purple;
      case PropertyType.duplex:
        return Colors.teal;
      case PropertyType.estudio:
        return Colors.cyan;
      case PropertyType.localComercial:
        return Colors.orange;
      case PropertyType.oficina:
        return Colors.indigo;
      case PropertyType.terreno:
        return Colors.amber;
    }
  }

  /// Get marker size dimensions
  double _getMarkerSize() {
    switch (widget.size) {
      case PropertyMarkerSize.small:
        return 32;
      case PropertyMarkerSize.medium:
        return 40;
      case PropertyMarkerSize.large:
        return 48;
    }
  }

  /// Format price for display
  String _formatPrice() {
    final price = widget.property.price;
    if (price >= 1000000) {
      return '\$${(price / 1000000).toStringAsFixed(1)}M';
    } else if (price >= 1000) {
      return '\$${(price / 1000).toStringAsFixed(0)}K';
    } else {
      return '\$${price.toStringAsFixed(0)}';
    }
  }

  @override
  Widget build(BuildContext context) {
    final markerSize = _getMarkerSize();
    final propertyColor = _getPropertyColor();
    final propertyIcon = _getPropertyIcon();

    return GestureDetector(
      onTap: () {
        widget.onTap?.call();
        _animationController.forward().then((_) {
          _animationController.reverse();
        });
      },
      child: AnimatedBuilder(
        animation: _scaleAnimation,
        builder: (context, child) {
          return Transform.scale(
            scale: _scaleAnimation.value,
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                // Price badge
                AnimatedContainer(
                  duration: const Duration(milliseconds: 200),
                  height: _showPrice ? 24 : 0,
                  child: AnimatedOpacity(
                    duration: const Duration(milliseconds: 200),
                    opacity: _showPrice ? 1.0 : 0.0,
                    child: Container(
                      padding: const EdgeInsets.symmetric(
                        horizontal: 8,
                        vertical: 4,
                      ),
                      decoration: BoxDecoration(
                        color: propertyColor,
                        borderRadius: BorderRadius.circular(12),
                        boxShadow: [
                          BoxShadow(
                            color: Colors.black.withOpacity(0.2),
                            blurRadius: 4,
                            offset: const Offset(0, 2),
                          ),
                        ],
                      ),
                      child: Text(
                        _formatPrice(),
                        style: const TextStyle(
                          color: Colors.white,
                          fontSize: 10,
                          fontWeight: FontWeight.bold,
                        ),
                      ),
                    ),
                  ),
                ),

                // Main marker
                Container(
                  width: markerSize,
                  height: markerSize,
                  decoration: BoxDecoration(
                    color: propertyColor,
                    shape: BoxShape.circle,
                    border: Border.all(color: Colors.white, width: 3),
                    boxShadow: [
                      BoxShadow(
                        color: Colors.black.withOpacity(0.3),
                        blurRadius: 8,
                        offset: const Offset(0, 4),
                      ),
                      if (widget.isSelected)
                        BoxShadow(
                          color: propertyColor.withOpacity(0.4),
                          blurRadius: 16,
                          spreadRadius: 4,
                        ),
                    ],
                  ),
                  child: Icon(
                    propertyIcon,
                    color: Colors.white,
                    size: markerSize * 0.5,
                  ),
                ),

                // Selection indicator
                if (widget.isSelected)
                  Container(
                    margin: const EdgeInsets.only(top: 4),
                    width: 8,
                    height: 8,
                    decoration: BoxDecoration(
                      color: Colors.white,
                      shape: BoxShape.circle,
                      border: Border.all(color: propertyColor, width: 2),
                    ),
                  ),
              ],
            ),
          );
        },
      ),
    );
  }
}

/// Property marker size options
enum PropertyMarkerSize { small, medium, large }

/// Cluster marker widget for grouped properties
class ClusterMarkerWidget extends StatelessWidget {
  /// Number of properties in cluster
  final int count;

  /// Callback when cluster is tapped
  final VoidCallback? onTap;

  const ClusterMarkerWidget({super.key, required this.count, this.onTap});

  /// Get cluster color based on count
  Color _getClusterColor() {
    if (count < 10) {
      return Colors.blue;
    } else if (count < 100) {
      return Colors.orange;
    } else {
      return Colors.red;
    }
  }

  /// Get cluster size based on count
  double _getClusterSize() {
    if (count < 10) {
      return 40;
    } else if (count < 100) {
      return 50;
    } else {
      return 60;
    }
  }

  @override
  Widget build(BuildContext context) {
    final clusterColor = _getClusterColor();
    final clusterSize = _getClusterSize();
    final displayCount = count > 999 ? '999+' : count.toString();

    return GestureDetector(
      onTap: onTap,
      child: Container(
        width: clusterSize,
        height: clusterSize,
        decoration: BoxDecoration(
          color: clusterColor,
          shape: BoxShape.circle,
          border: Border.all(color: Colors.white, width: 3),
          boxShadow: [
            BoxShadow(
              color: Colors.black.withOpacity(0.3),
              blurRadius: 8,
              offset: const Offset(0, 4),
            ),
          ],
        ),
        child: Center(
          child: Text(
            displayCount,
            style: TextStyle(
              color: Colors.white,
              fontSize: clusterSize * 0.25,
              fontWeight: FontWeight.bold,
            ),
          ),
        ),
      ),
    );
  }
}

/// Property marker popup widget
class PropertyMarkerPopup extends StatelessWidget {
  /// Property data
  final Property property;

  /// Callback when popup is tapped
  final VoidCallback? onTap;

  const PropertyMarkerPopup({super.key, required this.property, this.onTap});

  @override
  Widget build(BuildContext context) {
    return GestureDetector(
      onTap: onTap,
      child: Container(
        width: 200,
        padding: const EdgeInsets.all(12),
        decoration: BoxDecoration(
          color: Colors.white,
          borderRadius: BorderRadius.circular(12),
          boxShadow: [
            BoxShadow(
              color: Colors.black.withOpacity(0.2),
              blurRadius: 8,
              offset: const Offset(0, 4),
            ),
          ],
        ),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          mainAxisSize: MainAxisSize.min,
          children: [
            // Property image
            if (property.images.isNotEmpty)
              ClipRRect(
                borderRadius: BorderRadius.circular(8),
                child: Image.network(
                  property.images.first.url,
                  height: 80,
                  width: double.infinity,
                  fit: BoxFit.cover,
                  errorBuilder: (context, error, stackTrace) {
                    return Container(
                      height: 80,
                      color: Colors.grey[200],
                      child: const Icon(
                        Icons.image_not_supported,
                        color: Colors.grey,
                      ),
                    );
                  },
                ),
              ),

            const SizedBox(height: 8),

            // Property title
            Text(
              property.title,
              style: Theme.of(
                context,
              ).textTheme.titleSmall?.copyWith(fontWeight: FontWeight.w600),
              maxLines: 2,
              overflow: TextOverflow.ellipsis,
            ),

            const SizedBox(height: 4),

            // Price
            Text(
              AppConstants.formatPrice(property.price),
              style: Theme.of(context).textTheme.titleMedium?.copyWith(
                color: Colors.green[700],
                fontWeight: FontWeight.bold,
              ),
            ),

            const SizedBox(height: 4),

            // Property details
            Row(
              children: [
                if (property.bedrooms != null) ...[
                  Icon(Icons.bed, size: 14, color: Colors.grey[600]),
                  const SizedBox(width: 2),
                  Text(
                    '${property.bedrooms}',
                    style: Theme.of(context).textTheme.bodySmall,
                  ),
                  const SizedBox(width: 8),
                ],
                if (property.bathrooms != null) ...[
                  Icon(Icons.bathroom, size: 14, color: Colors.grey[600]),
                  const SizedBox(width: 2),
                  Text(
                    '${property.bathrooms}',
                    style: Theme.of(context).textTheme.bodySmall,
                  ),
                  const SizedBox(width: 8),
                ],
                if (property.areaM2 != null) ...[
                  Icon(Icons.square_foot, size: 14, color: Colors.grey[600]),
                  const SizedBox(width: 2),
                  Text(
                    '${property.areaM2!.toInt()}m²',
                    style: Theme.of(context).textTheme.bodySmall,
                  ),
                ],
              ],
            ),

            const SizedBox(height: 4),

            // Location
            if (property.municipality != null)
              Row(
                children: [
                  Icon(Icons.location_on, size: 14, color: Colors.grey[600]),
                  const SizedBox(width: 2),
                  Expanded(
                    child: Text(
                      '${property.municipality}, RD',
                      style: Theme.of(context).textTheme.bodySmall?.copyWith(
                        color: Colors.blue[700],
                        fontWeight: FontWeight.w500,
                      ),
                      overflow: TextOverflow.ellipsis,
                    ),
                  ),
                ],
              ),
          ],
        ),
      ),
    );
  }
}
