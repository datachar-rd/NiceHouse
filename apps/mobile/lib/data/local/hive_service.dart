import 'package:hive_flutter/hive_flutter.dart';

import '../../core/constants/app_constants.dart';
import '../../core/utils/app_logger.dart';
import '../models/property.dart';
import '../models/user.dart';
import '../models/hive_adapters.dart';

class HiveService {
  static bool _initialized = false;

  // Box references
  static late Box<String> _authBox;
  static late Box<User> _userBox;
  static late Box<Property> _propertiesBox;
  static late Box<List<String>> _favoritesBox;
  static late Box _searchBox;

  static Future<void> initialize() async {
    if (_initialized) return;

    try {
      // Register adapters (idempotent)
      _registerAdapters();

      // Open boxes
      _authBox = await Hive.openBox<String>(AppConstants.authBoxName);
      _userBox = await Hive.openBox<User>(AppConstants.userBoxName);
      _propertiesBox = await Hive.openBox<Property>(
        AppConstants.propertiesBoxName,
      );
      _favoritesBox = await Hive.openBox<List<String>>(
        AppConstants.favoritesBoxName,
      );
      _searchBox = await Hive.openBox(
        AppConstants.searchBoxName,
      );

      _initialized = true;
      AppLogger.info('Hive service initialized successfully');
    } catch (e) {
      AppLogger.error('Failed to initialize Hive service', e);
      rethrow;
    }
  }

  static void _registerAdapters() {
    if (!Hive.isAdapterRegistered(UserAdapter().typeId)) {
      Hive.registerAdapter(UserAdapter());
    }
    if (!Hive.isAdapterRegistered(PropertyAdapter().typeId)) {
      Hive.registerAdapter(PropertyAdapter());
    }
  }

  // Auth methods
  static Future<void> saveAuthToken(String token) async {
    await _authBox.put(AppConstants.tokenKey, token);
    AppLogger.debug('Auth token saved to Hive');
  }

  static String? getAuthToken() {
    return _authBox.get(AppConstants.tokenKey);
  }

  static Future<void> saveRefreshToken(String token) async {
    await _authBox.put(AppConstants.refreshTokenKey, token);
    AppLogger.debug('Refresh token saved to Hive');
  }

  static String? getRefreshToken() {
    return _authBox.get(AppConstants.refreshTokenKey);
  }

  static Future<void> clearAuthTokens() async {
    await _authBox.clear();
    AppLogger.info('Auth tokens cleared from Hive');
  }

  // User methods
  static Future<void> saveUser(User user) async {
    await _userBox.put('current_user', user);
    AppLogger.debug('User data saved to Hive');
  }

  static User? getUser() {
    return _userBox.get('current_user');
  }

  static Future<void> clearUser() async {
    await _userBox.clear();
    AppLogger.info('User data cleared from Hive');
  }

  // Properties methods
  static Future<void> saveProperties(List<Property> properties) async {
    final Map<String, Property> propertyMap = {
      for (var property in properties) property.id: property,
    };
    await _propertiesBox.putAll(propertyMap);
    AppLogger.debug('Saved ${properties.length} properties to Hive');
  }

  static Future<void> saveProperty(Property property) async {
    await _propertiesBox.put(property.id, property);
    AppLogger.debug('Property ${property.id} saved to Hive');
  }

  static Property? getProperty(String id) {
    return _propertiesBox.get(id);
  }

  static List<Property> getAllProperties() {
    return _propertiesBox.values.toList();
  }

  static Future<void> clearProperties() async {
    await _propertiesBox.clear();
    AppLogger.info('Properties cache cleared from Hive');
  }

  // Favorites methods
  static Future<void> saveFavorites(List<String> favoriteIds) async {
    await _favoritesBox.put('favorites', favoriteIds);
    AppLogger.debug('Favorites saved to Hive: ${favoriteIds.length} items');
  }

  static List<String> getFavorites() {
    return _favoritesBox.get('favorites') ?? [];
  }

  static Future<void> addFavorite(String propertyId) async {
    final favorites = getFavorites();
    if (!favorites.contains(propertyId)) {
      favorites.add(propertyId);
      await saveFavorites(favorites);
      AppLogger.debug('Property $propertyId added to favorites');
    }
  }

  static Future<void> removeFavorite(String propertyId) async {
    final favorites = getFavorites();
    if (favorites.remove(propertyId)) {
      await saveFavorites(favorites);
      AppLogger.debug('Property $propertyId removed from favorites');
    }
  }

  static bool isFavorite(String propertyId) {
    return getFavorites().contains(propertyId);
  }

  static Future<void> clearFavorites() async {
    await _favoritesBox.clear();
    AppLogger.info('Favorites cleared from Hive');
  }

  // Search methods
  static Future<void> saveRecentSearch(String query) async {
    final recentSearches = getRecentSearches();

    // Remove if already exists to avoid duplicates
    recentSearches.removeWhere((search) => search['query'] == query);

    // Add to the beginning
    recentSearches.insert(0, {
      'query': query,
      'timestamp': DateTime.now().millisecondsSinceEpoch,
    });

    // Keep only last 20 searches
    if (recentSearches.length > 20) {
      recentSearches.removeRange(20, recentSearches.length);
    }

    await _searchBox.put('recent_searches', recentSearches);
    AppLogger.debug('Recent search saved: $query');
  }

  static List<Map<String, dynamic>> getRecentSearches() {
    final searches = _searchBox.get('recent_searches');
    if (searches == null) return [];

    return (searches as List).map((e) => Map<String, dynamic>.from(e)).toList();
  }

  static Future<void> clearRecentSearches() async {
    await _searchBox.delete('recent_searches');
    AppLogger.info('Recent searches cleared from Hive');
  }

  static Future<void> saveSearchFilters(PropertyFilters filters) async {
    await _searchBox.put('saved_filters', filters.toJson());
    AppLogger.debug('Search filters saved to Hive');
  }

  static PropertyFilters? getSavedSearchFilters() {
    final filtersData = _searchBox.get('saved_filters');
    if (filtersData == null) return null;

    try {
      return PropertyFilters.fromJson(Map<String, dynamic>.from(filtersData));
    } catch (e) {
      AppLogger.error('Failed to parse saved search filters', e);
      return null;
    }
  }

  static Future<void> clearSearchFilters() async {
    await _searchBox.delete('saved_filters');
    AppLogger.info('Search filters cleared from Hive');
  }

  // General utility methods
  static Future<void> clearAllData() async {
    try {
      await Future.wait([
        clearAuthTokens(),
        clearUser(),
        clearProperties(),
        clearFavorites(),
        _searchBox.clear(),
      ]);
      AppLogger.info('All Hive data cleared successfully');
    } catch (e) {
      AppLogger.error('Failed to clear all Hive data', e);
      rethrow;
    }
  }

  static Future<void> compactAllBoxes() async {
    try {
      await Future.wait([
        _authBox.compact(),
        _userBox.compact(),
        _propertiesBox.compact(),
        _favoritesBox.compact(),
        _searchBox.compact(),
      ]);
      AppLogger.info('All Hive boxes compacted successfully');
    } catch (e) {
      AppLogger.error('Failed to compact Hive boxes', e);
    }
  }

  // Get storage usage information
  static Map<String, int> getStorageInfo() {
    return {
      'auth_entries': _authBox.length,
      'user_entries': _userBox.length,
      'properties_entries': _propertiesBox.length,
      'favorites_entries': _favoritesBox.length,
      'search_entries': _searchBox.length,
    };
  }

  static Future<void> dispose() async {
    if (!_initialized) return;

    try {
      await Future.wait([
        _authBox.close(),
        _userBox.close(),
        _propertiesBox.close(),
        _favoritesBox.close(),
        _searchBox.close(),
      ]);

      _initialized = false;
      AppLogger.info('Hive service disposed successfully');
    } catch (e) {
      AppLogger.error('Failed to dispose Hive service', e);
    }
  }
}
