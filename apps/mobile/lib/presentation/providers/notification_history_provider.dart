import 'package:flutter/foundation.dart';

import '../../data/models/notification.dart';
import '../../data/services/api_service.dart';
import '../../core/utils/app_logger.dart';

class NotificationHistoryProvider extends ChangeNotifier {
  List<NotificationItem> _notifications = [];
  NotificationStats? _stats;
  bool _isLoading = false;
  bool _isLoadingMore = false;
  bool _hasMore = true;
  String? _error;

  // Filters
  String _searchTerm = '';
  String _categoryFilter = 'all';
  bool _unreadOnly = false;

  // Pagination
  int _offset = 0;
  final int _limit = 20;

  // Getters
  List<NotificationItem> get notifications => _notifications;
  NotificationStats? get stats => _stats;
  bool get isLoading => _isLoading;
  bool get isLoadingMore => _isLoadingMore;
  bool get hasMore => _hasMore;
  String? get error => _error;
  String get searchTerm => _searchTerm;
  String get categoryFilter => _categoryFilter;
  bool get unreadOnly => _unreadOnly;

  // Load notifications from API
  Future<void> loadNotifications({bool reset = false}) async {
    if (reset) {
      _isLoading = true;
      _offset = 0;
      _hasMore = true;
    } else {
      _isLoadingMore = true;
    }

    _error = null;
    notifyListeners();

    try {
      final params = {
        'limit': _limit.toString(),
        'offset': _offset.toString(),
        'unread_only': _unreadOnly.toString(),
      };

      final response = await ApiService.instance.get(
        '/notifications',
        queryParameters: params,
      );

      if (response.statusCode == 200) {
        final data = response.data;
        final newNotifications = (data['notifications'] as List)
            .map((json) => NotificationItem.fromJson(json))
            .toList();

        // Apply filters
        final filteredNotifications = _applyFilters(newNotifications);

        if (reset) {
          _notifications = filteredNotifications;
        } else {
          _notifications.addAll(filteredNotifications);
        }

        _offset += _limit;
        _hasMore = newNotifications.length == _limit;

        AppLogger.info('Loaded ${newNotifications.length} notifications');
      } else {
        throw Exception('Failed to load notifications: ${response.statusCode}');
      }
    } catch (e) {
      _error = 'Error al cargar notificaciones: ${e.toString()}';
      AppLogger.error('Failed to load notifications', e);
    } finally {
      _isLoading = false;
      _isLoadingMore = false;
      notifyListeners();
    }
  }

  // Load more notifications (pagination)
  Future<void> loadMoreNotifications() async {
    if (_isLoadingMore || !_hasMore) return;
    await loadNotifications(reset: false);
  }

  // Refresh notifications
  Future<void> refreshNotifications() async {
    await loadNotifications(reset: true);
    await loadStats();
  }

  // Load notification statistics
  Future<void> loadStats() async {
    try {
      final response = await ApiService.instance.get('/notifications/stats');

      if (response.statusCode == 200) {
        _stats = NotificationStats.fromJson(response.data);
        AppLogger.info('Loaded notification stats');
      } else {
        throw Exception('Failed to load stats: ${response.statusCode}');
      }
    } catch (e) {
      AppLogger.error('Failed to load notification stats', e);
    }

    notifyListeners();
  }

  // Mark notification as read
  Future<void> markAsRead(String notificationId) async {
    try {
      final response = await ApiService.instance.patch(
        '/notifications/$notificationId/read',
      );

      if (response.statusCode == 200) {
        // Update local notification
        final index = _notifications.indexWhere((n) => n.id == notificationId);
        if (index != -1) {
          _notifications[index] = _notifications[index].copyWith(
            readAt: DateTime.now(),
          );
        }

        // Update stats
        if (_stats != null) {
          _stats = _stats!.copyWith(
            unreadCount: (_stats!.unreadCount - 1)
                .clamp(0, double.infinity)
                .toInt(),
          );
        }

        AppLogger.info('Marked notification as read: $notificationId');
      } else {
        throw Exception('Failed to mark as read: ${response.statusCode}');
      }
    } catch (e) {
      AppLogger.error('Failed to mark notification as read', e);
      rethrow;
    }

    notifyListeners();
  }

  // Mark all notifications as read
  Future<void> markAllAsRead() async {
    try {
      final response = await ApiService.instance.patch(
        '/notifications/mark-all-read',
      );

      if (response.statusCode == 200) {
        // Update all local notifications
        _notifications = _notifications
            .map((n) => n.copyWith(readAt: n.readAt ?? DateTime.now()))
            .toList();

        // Update stats
        if (_stats != null) {
          _stats = _stats!.copyWith(unreadCount: 0);
        }

        AppLogger.info('Marked all notifications as read');
      } else {
        throw Exception('Failed to mark all as read: ${response.statusCode}');
      }
    } catch (e) {
      AppLogger.error('Failed to mark all notifications as read', e);
      rethrow;
    }

    notifyListeners();
  }

  // Set search term
  void setSearchTerm(String term) {
    if (_searchTerm != term) {
      _searchTerm = term;
      _debounceSearch();
    }
  }

  // Set category filter
  void setCategoryFilter(String category) {
    if (_categoryFilter != category) {
      _categoryFilter = category;
      loadNotifications(reset: true);
    }
  }

  // Set unread only filter
  void setUnreadOnly(bool unreadOnly) {
    if (_unreadOnly != unreadOnly) {
      _unreadOnly = unreadOnly;
      loadNotifications(reset: true);
    }
  }

  // Apply filters to notifications
  List<NotificationItem> _applyFilters(List<NotificationItem> notifications) {
    var filtered = notifications;

    // Apply category filter
    if (_categoryFilter != 'all') {
      filtered = filtered.where((n) => n.category == _categoryFilter).toList();
    }

    // Apply search filter
    if (_searchTerm.isNotEmpty) {
      final searchLower = _searchTerm.toLowerCase();
      filtered = filtered
          .where(
            (n) =>
                n.title.toLowerCase().contains(searchLower) ||
                n.body.toLowerCase().contains(searchLower),
          )
          .toList();
    }

    return filtered;
  }

  // Debounce search to avoid too many API calls
  void _debounceSearch() {
    Future.delayed(const Duration(milliseconds: 500), () {
      if (mounted) {
        loadNotifications(reset: true);
      }
    });
  }

  // Clear error
  void clearError() {
    _error = null;
    notifyListeners();
  }

  // Get unread count for specific category
  int getUnreadCountForCategory(String category) {
    if (category == 'all') {
      return _notifications.where((n) => n.readAt == null).length;
    }
    return _notifications
        .where((n) => n.category == category && n.readAt == null)
        .length;
  }

  // Get notifications for specific category
  List<NotificationItem> getNotificationsForCategory(String category) {
    if (category == 'all') {
      return _notifications;
    }
    return _notifications.where((n) => n.category == category).toList();
  }

  // Check if notification exists
  bool hasNotification(String notificationId) {
    return _notifications.any((n) => n.id == notificationId);
  }

  // Get notification by ID
  NotificationItem? getNotificationById(String notificationId) {
    try {
      return _notifications.firstWhere((n) => n.id == notificationId);
    } catch (e) {
      return null;
    }
  }

  // Remove notification (for testing purposes)
  void removeNotification(String notificationId) {
    _notifications.removeWhere((n) => n.id == notificationId);
    notifyListeners();
  }

  // Add notification (for real-time updates)
  void addNotification(NotificationItem notification) {
    _notifications.insert(0, notification);

    // Update stats
    if (_stats != null) {
      _stats = _stats!.copyWith(
        totalNotifications: _stats!.totalNotifications + 1,
        unreadCount: _stats!.unreadCount + 1,
      );
    }

    notifyListeners();
  }

  // Update notification (for real-time updates)
  void updateNotification(NotificationItem notification) {
    final index = _notifications.indexWhere((n) => n.id == notification.id);
    if (index != -1) {
      _notifications[index] = notification;
      notifyListeners();
    }
  }

  @override
  void dispose() {
    super.dispose();
  }
}
