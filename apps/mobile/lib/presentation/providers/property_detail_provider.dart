import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../core/utils/app_logger.dart';
import '../../data/services/api_service.dart';

class PropertyDetailState {
  final bool loading;
  final String? error;
  final Map<String, dynamic>? item;

  const PropertyDetailState({this.loading = false, this.error, this.item});

  PropertyDetailState copyWith({
    bool? loading,
    String? error,
    Map<String, dynamic>? item,
  }) {
    return PropertyDetailState(
      loading: loading ?? this.loading,
      error: error,
      item: item ?? this.item,
    );
  }
}

class PropertyDetailNotifier extends StateNotifier<PropertyDetailState> {
  PropertyDetailNotifier(this.id)
    : super(const PropertyDetailState(loading: true)) {
    fetch();
  }

  final String id;
  final _api = ApiService.instance;

  Future<void> fetch() async {
    state = state.copyWith(loading: true, error: null);
    try {
      final res = await _api.get('/properties/$id');
      final raw = (res.data is Map<String, dynamic>)
          ? res.data as Map<String, dynamic>
          : <String, dynamic>{};
      state = state.copyWith(loading: false, item: _normalize(raw));
    } catch (e) {
      final msg = ApiService.getErrorMessage(e);
      AppLogger.error('Fetch property detail failed', e);
      state = state.copyWith(loading: false, error: msg);
    }
  }

  Map<String, dynamic> _normalize(Map<String, dynamic> m) {
    final images = (m['images'] is List) ? (m['images'] as List) : [];
    double? lat;
    double? lon;
    final loc = m['location'] is Map<String, dynamic>
        ? m['location'] as Map<String, dynamic>
        : {};
    if (loc.isNotEmpty) {
      lat = (loc['latitude'] ?? loc['lat'])?.toDouble();
      lon = (loc['longitude'] ?? loc['lon'] ?? loc['lng'])?.toDouble();
    }
    return {
      'id': m['id']?.toString() ?? id,
      'title': m['title'] ?? 'Propiedad',
      'description': m['description'] ?? '',
      'price': m['price_dop'] ?? m['price'] ?? m['price_usd'],
      'transaction': (m['transaction_type'] ?? m['status'] ?? 'sale')
          .toString(),
      'bedrooms': m['bedrooms'] ?? m['details']?['bedrooms'],
      'bathrooms': m['bathrooms'] ?? m['details']?['bathrooms'],
      'area': m['area_m2'] ?? m['details']?['area_m2'],
      'address': loc['address'] ?? m['address'] ?? '',
      'city': loc['city'] ?? m['city'],
      'province': loc['province'] ?? m['province'],
      'latitude': lat,
      'longitude': lon,
      'media': _extractMedia(m, images),
      // Keep images for backwards compatibility
      'images': _extractMedia(m, images).map((e) => e['url'] as String).toList(),
      'amenities': (m['amenities'] is List)
          ? (m['amenities'] as List).cast<String>()
          : <String>[],
    };
  }

  /// Extract media items (images and videos) with their mime types
  List<Map<String, dynamic>> _extractMedia(Map<String, dynamic> m, List items) {
    final extractedMedia = items
        .map<Map<String, dynamic>?>((e) {
          if (e is Map<String, dynamic>) {
            final url = (e['image_url'] ?? e['url'] ?? e['public_url'] ?? '') as String;
            if (url.isEmpty) return null;

            // Get mime_type from API or infer from URL
            String mimeType = (e['mime_type'] ?? '') as String;
            if (mimeType.isEmpty) {
              mimeType = _inferMimeType(url);
            }

            return {
              'url': url,
              'mime_type': mimeType,
              'thumbnail_url': e['thumbnail_url'] ?? e['small_url'],
              'is_primary': e['is_primary'] ?? false,
            };
          }
          // If it's just a string URL
          final url = e.toString();
          if (url.isEmpty) return null;
          return {
            'url': url,
            'mime_type': _inferMimeType(url),
            'thumbnail_url': null,
            'is_primary': false,
          };
        })
        .where((e) => e != null)
        .cast<Map<String, dynamic>>()
        .toList();

    // If no media extracted, fallback to primary_image_url
    if (extractedMedia.isEmpty) {
      final primaryUrl = m['primary_image_url'] as String?;
      if (primaryUrl != null && primaryUrl.isNotEmpty) {
        return [
          {
            'url': primaryUrl,
            'mime_type': _inferMimeType(primaryUrl),
            'thumbnail_url': null,
            'is_primary': true,
          }
        ];
      }
    }

    return extractedMedia;
  }

  /// Infer MIME type from URL extension
  String _inferMimeType(String url) {
    final lowerUrl = url.toLowerCase();
    if (lowerUrl.contains('.mp4')) return 'video/mp4';
    if (lowerUrl.contains('.webm')) return 'video/webm';
    if (lowerUrl.contains('.mov')) return 'video/quicktime';
    if (lowerUrl.contains('.avi')) return 'video/x-msvideo';
    if (lowerUrl.contains('.mkv')) return 'video/x-matroska';
    if (lowerUrl.contains('.png')) return 'image/png';
    if (lowerUrl.contains('.gif')) return 'image/gif';
    if (lowerUrl.contains('.webp')) return 'image/webp';
    // Default to jpeg for images
    return 'image/jpeg';
  }
}

final propertyDetailProvider =
    StateNotifierProvider.family<
      PropertyDetailNotifier,
      PropertyDetailState,
      String
    >((ref, id) {
      return PropertyDetailNotifier(id);
    });
