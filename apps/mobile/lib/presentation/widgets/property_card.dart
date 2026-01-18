import 'package:flutter/material.dart';
import 'package:cached_network_image/cached_network_image.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_svg/flutter_svg.dart';

import '../../app/theme.dart';
import '../providers/favorites_provider.dart';
import '../../core/widgets/glass_container.dart';

class PropertyCard extends ConsumerWidget {
  final dynamic property;
  final void Function(dynamic property) onTap;
  final bool showFavoriteButton;

  const PropertyCard({
    super.key,
    required this.property,
    required this.onTap,
    this.showFavoriteButton = true,
  });

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final favs = ref.watch(favoritesProvider);
    final id = property['id']?.toString() ?? '';
    final isFav = id.isNotEmpty
        ? favs.ids.contains(id)
        : (property['isFavorite'] == true);

    return motionContainer(
      child: GestureDetector(
        onTap: () => onTap(property),
        child: Container(
          decoration: BoxDecoration(
            color: Theme.of(context).cardTheme.color,
            borderRadius: BorderRadius.circular(24),
            border: Border.all(color: Colors.black.withOpacity(0.05)),
            boxShadow: [
              BoxShadow(
                color: Colors.black.withOpacity(0.04),
                blurRadius: 20,
                offset: const Offset(0, 10),
              ),
            ],
          ),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            mainAxisSize: MainAxisSize.min,
            children: [
              _buildImage(context, isFav, id, ref),
              _buildContent(context),
            ],
          ),
        ),
      ),
    );
  }

  Widget motionContainer({required Widget child}) {
    return child; // Simplified for now, can add TweenAnimationBuilder later
  }

  Widget _buildImage(BuildContext context, bool isFav, String id, WidgetRef ref) {
    return AspectRatio(
      aspectRatio: 4 / 3,
      child: Stack(
        children: [
          ClipRRect(
            borderRadius: const BorderRadius.vertical(top: Radius.circular(24)),
            child: property['image'] != null
                ? CachedNetworkImage(
                    imageUrl: property['image'],
                    width: double.infinity,
                    height: double.infinity,
                    fit: BoxFit.cover,
                  )
                : SvgPicture.asset(
                    'assets/illustrations/placeholders/property_placeholder.svg',
                    width: double.infinity,
                    height: double.infinity,
                    fit: BoxFit.cover,
                  ),
          ),
          
          // Gradient Overlay
          Positioned.fill(
            child: Container(
              decoration: BoxDecoration(
                gradient: LinearGradient(
                  begin: Alignment.topCenter,
                  end: Alignment.bottomCenter,
                  colors: [
                    Colors.black.withOpacity(0.1),
                    Colors.black.withOpacity(0.4),
                  ],
                ),
              ),
            ),
          ),

          // Badges
          Positioned(
            top: 12,
            left: 12,
            child: Row(
              children: [
                _buildBadge(
                  text: property['type'] == 'rent' ? 'ALQUILER' : 'VENTA',
                  color: AppTheme.primaryColor,
                ),
                if (property['isFeatured'] == true) ...[
                  const SizedBox(width: 8),
                  _buildBadge(
                    text: '⭐ DESTACADA',
                    color: Colors.amber.shade700,
                  ),
                ],
              ],
            ),
          ),

          // Favorite Button
          if (showFavoriteButton)
            Positioned(
              top: 12,
              right: 12,
              child: GlassContainer(
                borderRadius: 100,
                blur: 8,
                opacity: 0.2,
                child: SizedBox(
                  width: 40,
                  height: 40,
                  child: IconButton(
                    icon: Icon(
                      isFav ? Icons.favorite_rounded : Icons.favorite_border_rounded,
                      size: 20,
                      color: isFav ? Colors.red : Colors.white,
                    ),
                    onPressed: () {
                      if (id.isEmpty) return;
                      ref.read(favoritesProvider.notifier).toggle(id);
                    },
                  ),
                ),
              ),
            ),
        ],
      ),
    );
  }

  Widget _buildBadge({required String text, required Color color}) {
    return GlassContainer(
      borderRadius: 8,
      blur: 4,
      opacity: 0.8,
      color: Colors.white.withOpacity(0.9),
      border: Border.all(color: Colors.white.withOpacity(0.2)),
      child: Padding(
        padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
        child: Text(
          text,
          style: TextStyle(
            color: color,
            fontSize: 10,
            fontWeight: FontWeight.w900,
            letterSpacing: 0.5,
          ),
        ),
      ),
    );
  }

  Widget _buildContent(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.all(16),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              Text(
                _formatPrice(property['price']),
                style: Theme.of(context).textTheme.titleLarge?.copyWith(
                  color: AppTheme.primaryColor,
                  fontWeight: FontWeight.w900,
                  fontSize: 22,
                ),
              ),
              if (property['type'] == 'rent')
                const Text('/mes', style: TextStyle(fontSize: 12, color: AppTheme.textSecondary)),
            ],
          ),
          const SizedBox(height: 4),
          Text(
            property['title'] ?? 'Propiedad',
            style: Theme.of(context).textTheme.titleMedium?.copyWith(
              fontWeight: FontWeight.w700,
            ),
            maxLines: 1,
            overflow: TextOverflow.ellipsis,
          ),
          const SizedBox(height: 4),
          Row(
            children: [
              const Icon(Icons.location_on_rounded, size: 14, color: AppTheme.primaryColor),
              const SizedBox(width: 4),
              Expanded(
                child: Text(
                  property['location'] ?? '',
                  style: Theme.of(context).textTheme.bodySmall,
                  maxLines: 1,
                ),
              ),
            ],
          ),
          const SizedBox(height: 12),
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              _infoIcon(Icons.king_bed_outlined, '${property['bedrooms'] ?? 0}'),
              _infoIcon(Icons.bathtub_outlined, '${property['bathrooms'] ?? 0}'),
              _infoIcon(Icons.square_foot_rounded, '${property['area'] ?? 0}m²'),
            ],
          ),
        ],
      ),
    );
  }

  Widget _infoIcon(IconData icon, String label) {
    return Row(
      children: [
        Icon(icon, size: 16, color: AppTheme.textSecondary),
        const SizedBox(width: 4),
        Text(
          label,
          style: const TextStyle(
            fontSize: 13,
            fontWeight: FontWeight.w600,
            color: AppTheme.textSecondary,
          ),
        ),
      ],
    );
  }

  String _formatPrice(dynamic price) {
    if (price == null) return 'RD\$-';
    final p = price is String ? double.parse(price) : price.toDouble();
    if (p >= 1000000) return 'RD\$${(p / 1000000).toStringAsFixed(1)}M';
    if (p >= 1000) return 'RD\$${(p / 1000).toStringAsFixed(0)}K';
    return 'RD\$${p.toStringAsFixed(0)}';
  }
}