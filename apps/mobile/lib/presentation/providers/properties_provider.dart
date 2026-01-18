import 'package:flutter/foundation.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../core/constants/app_constants.dart';
import '../../core/utils/app_logger.dart';
import '../../data/local/hive_service.dart';
import '../../data/services/api_service.dart';

class PropertiesFilters {
  final String? q; // Text search query
  final String? transaction; // 'venta' | 'alquiler'
  final String? type; // casa/apartamento/etc.
  final int? minPrice;
  final int? maxPrice;
  final String? city;
  final bool? featured;
  final String? sort;

  const PropertiesFilters({
    this.q,
    this.transaction,
    this.type,
    this.minPrice,
    this.maxPrice,
    this.city,
    this.featured,
    this.sort,
  });

  Map<String, dynamic> toQuery() {
    return {
      if (q != null && q!.isNotEmpty) 'q': q,
      if (transaction != null && transaction!.isNotEmpty)
        'listing_type': transaction,
      if (type != null && type!.isNotEmpty) 'property_type': type,
      if (minPrice != null) 'min_price': minPrice,
      if (maxPrice != null) 'max_price': maxPrice,
      if (city != null && city!.isNotEmpty) 'city': city,
      if (featured == true) 'featured': true,
      if (sort != null && sort!.isNotEmpty) 'sort': sort,
    };
  }

  PropertiesFilters copyWith({
    String? q,
    String? transaction,
    String? type,
    int? minPrice,
    int? maxPrice,
    String? city,
    bool? featured,
    String? sort,
  }) {
    return PropertiesFilters(
      q: q ?? this.q,
      transaction: transaction ?? this.transaction,
      type: type ?? this.type,
      minPrice: minPrice ?? this.minPrice,
      maxPrice: maxPrice ?? this.maxPrice,
      city: city ?? this.city,
      featured: featured ?? this.featured,
      sort: sort ?? this.sort,
    );
  }

  bool get hasActiveFilters =>
      q != null ||
      transaction != null ||
      type != null ||
      minPrice != null ||
      maxPrice != null ||
      city != null ||
      featured == true;
}

class PropertiesState {
  final bool loading;
  final String? error;
  final List<Map<String, dynamic>> items;
  final int page;
  final bool hasMore;
  final PropertiesFilters filters;

  const PropertiesState({
    this.loading = false,
    this.error,
    this.items = const [],
    this.page = 1,
    this.hasMore = true,
    this.filters = const PropertiesFilters(),
  });

  PropertiesState copyWith({
    bool? loading,
    String? error,
    List<Map<String, dynamic>>? items,
    int? page,
    bool? hasMore,
    PropertiesFilters? filters,
  }) {
    return PropertiesState(
      loading: loading ?? this.loading,
      error: error,
      items: items ?? this.items,
      page: page ?? this.page,
      hasMore: hasMore ?? this.hasMore,
      filters: filters ?? this.filters,
    );
  }
}

class PropertiesNotifier extends StateNotifier<PropertiesState> {
  PropertiesNotifier() : super(const PropertiesState());

  final _api = ApiService.instance;

  Future<void> refresh() async {
    state = state.copyWith(loading: true, error: null, page: 1);
    try {
      final qp = {
        'page': 1,
        'limit': AppConstants.defaultPageSize,
        ...state.filters.toQuery(),
      };
      final res = await _api.get('/properties', queryParameters: qp);

      final items = _mapApiList(res.data);
      state = state.copyWith(
        loading: false,
        items: items,
        page: 1,
        hasMore: items.length >= AppConstants.defaultPageSize,
      );

      // Optional: cache minimal items in Hive as JSON map in search box
      await HiveService.saveRecentSearch('last_properties_fetch');
    } catch (e) {
      final msg = ApiService.getErrorMessage(e);
      AppLogger.error('Fetch properties failed', e);
      state = state.copyWith(loading: false, error: msg);
    }
  }

  Future<void> loadMore() async {
    if (state.loading || !state.hasMore) return;
    final nextPage = state.page + 1;
    state = state.copyWith(loading: true, error: null);
    try {
      final qp = {
        'page': nextPage,
        'limit': AppConstants.defaultPageSize,
        ...state.filters.toQuery(),
      };
      final res = await _api.get('/properties', queryParameters: qp);
      final items = _mapApiList(res.data);
      state = state.copyWith(
        loading: false,
        items: [...state.items, ...items],
        page: nextPage,
        hasMore: items.length >= AppConstants.defaultPageSize,
      );
    } catch (e) {
      final msg = ApiService.getErrorMessage(e);
      AppLogger.error('Load more properties failed', e);
      state = state.copyWith(loading: false, error: msg);
    }
  }

  void setFilters(PropertiesFilters filters) {
    state = state.copyWith(filters: filters);
  }

  List<Map<String, dynamic>> _mapApiList(dynamic data) {
    // Expecting either {data: [...]} or [...]
    final List list = (data is Map<String, dynamic>)
        ? (data['data'] as List? ?? [])  // Changed from 'items' to 'data'
        : (data as List? ?? []);
    return list.map<Map<String, dynamic>>((raw) {
      final m = raw as Map<String, dynamic>;
      final id = m['id']?.toString() ?? '';
      // Normalize minimal fields needed by PropertyCard
      return {
        'id': id,
        'title': m['title'] ?? 'Propiedad',
        'image': m['primary_image_url'],
        'location': m['full_address'] ?? m['address_city'] ?? '',
        'bedrooms': m['bedrooms'],
        'bathrooms': m['bathrooms'],
        'area': m['area_total'],
        'price': m['price_sale'] ?? m['price_rent_monthly'],
        'type': m['listing_type'] == 'alquiler' ? 'rent' : 'sale',
        'isFeatured': m['featured'] == true,
        'isFavorite': false,
      };
    }).where((item) => item['id'].toString().isNotEmpty).toList();
  }
}

final propertiesProvider =
    StateNotifierProvider<PropertiesNotifier, PropertiesState>((ref) {
      final notifier = PropertiesNotifier();
      // Kick off initial load
      notifier.refresh();
      return notifier;
    });

// Featured properties (lightweight, one-shot)
final featuredPropertiesProvider =
    FutureProvider.autoDispose<List<Map<String, dynamic>>>((ref) async {
      debugPrint('🚀 featuredPropertiesProvider STARTED');
      try {
        debugPrint('📞 About to call API for featured properties...');
        AppLogger.info('Fetching featured properties...');
        final api = ApiService.instance;
        final res = await api.get(
          '/properties',
          queryParameters: {'featured': true, 'limit': 5, 'page': 1},
        );
        AppLogger.info('Featured properties response: ${res.statusCode}');
        debugPrint('📦 Featured API response data type: ${res.data.runtimeType}');
        debugPrint('📦 Featured API response data: ${res.data}');

        final List list = (res.data is Map<String, dynamic>)
            ? (res.data['data'] as List? ?? [])  // Changed from 'items' to 'data'
            : (res.data as List? ?? []);

        debugPrint('📊 Featured extracted list length: ${list.length}');
        AppLogger.info('Featured properties count: ${list.length}');

        // Limit to 5 items (API ignores limit parameter)
        final limitedList = list.take(5).toList();
        debugPrint('📊 Featured limited to: ${limitedList.length}');

        return limitedList.map<Map<String, dynamic>>((raw) {
          final m = raw as Map<String, dynamic>;
          final id = m['id']?.toString() ?? '';
          return {
            'id': id,
            'title': m['title'] ?? 'Propiedad',
            'image': m['primary_image_url'],
            'location': m['full_address'] ?? m['address_city'] ?? '',
            'bedrooms': m['bedrooms'],
            'bathrooms': m['bathrooms'],
            'area': m['area_total'],
            'price': m['price_sale'] ?? m['price_rent_monthly'],
            'type': m['listing_type'] == 'alquiler' ? 'rent' : 'sale',
            'isFeatured': m['featured'] == true,
            'isFavorite': false,
          };
        }).where((item) => item['id'].toString().isNotEmpty).toList();
      } catch (e, stackTrace) {
        AppLogger.error('Error fetching featured properties', e);
        AppLogger.error('Stack trace: $stackTrace');
        rethrow;
      }
    });

// Recent properties (newest first)
final recentPropertiesProvider =
    FutureProvider.autoDispose<List<Map<String, dynamic>>>((ref) async {
      debugPrint('🚀 recentPropertiesProvider STARTED');
      try {
        debugPrint('📞 About to call API for recent properties...');
        AppLogger.info('Fetching recent properties...');
        final api = ApiService.instance;
        final res = await api.get(
          '/properties',
          queryParameters: {'limit': 3, 'page': 1, 'sort': '-created_at'},
        );
        AppLogger.info('Recent properties response: ${res.statusCode}');
        debugPrint('📦 Recent API response data type: ${res.data.runtimeType}');
        debugPrint('📦 Recent API response data: ${res.data}');

        final List list = (res.data is Map<String, dynamic>)
            ? (res.data['data'] as List? ?? [])  // Changed from 'items' to 'data'
            : (res.data as List? ?? []);

        debugPrint('📊 Recent extracted list length: ${list.length}');
        AppLogger.info('Recent properties count: ${list.length}');

        // Limit to 3 items (API ignores limit parameter)
        final limitedList = list.take(3).toList();
        debugPrint('📊 Recent limited to: ${limitedList.length}');

        return limitedList.map<Map<String, dynamic>>((raw) {
          final m = raw as Map<String, dynamic>;
          final id = m['id']?.toString() ?? '';
          return {
            'id': id,
            'title': m['title'] ?? 'Propiedad',
            'image': m['primary_image_url'],
            'location': m['full_address'] ?? m['address_city'] ?? '',
            'bedrooms': m['bedrooms'],
            'bathrooms': m['bathrooms'],
            'area': m['area_total'],
            'price': m['price_sale'] ?? m['price_rent_monthly'],
            'type': m['listing_type'] == 'alquiler' ? 'rent' : 'sale',
            'isFeatured': m['featured'] == true,
            'isFavorite': false,
          };
        }).where((item) => item['id'].toString().isNotEmpty).toList();
      } catch (e, stackTrace) {
        AppLogger.error('Error fetching recent properties', e);
        AppLogger.error('Stack trace: $stackTrace');
        rethrow;
      }
    });
