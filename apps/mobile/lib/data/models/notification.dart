import 'package:json_annotation/json_annotation.dart';

part 'notification.g.dart';

@JsonSerializable()
class NotificationItem {
  final String id;
  final String title;
  final String body;
  final String category;
  final String priority;

  @JsonKey(name: 'action_url')
  final String? actionUrl;

  @JsonKey(name: 'image_url')
  final String? imageUrl;

  @JsonKey(name: 'read_at')
  final DateTime? readAt;

  @JsonKey(name: 'created_at')
  final DateTime createdAt;

  const NotificationItem({
    required this.id,
    required this.title,
    required this.body,
    required this.category,
    required this.priority,
    this.actionUrl,
    this.imageUrl,
    this.readAt,
    required this.createdAt,
  });

  factory NotificationItem.fromJson(Map<String, dynamic> json) =>
      _$NotificationItemFromJson(json);

  Map<String, dynamic> toJson() => _$NotificationItemToJson(this);

  NotificationItem copyWith({
    String? id,
    String? title,
    String? body,
    String? category,
    String? priority,
    String? actionUrl,
    String? imageUrl,
    DateTime? readAt,
    DateTime? createdAt,
  }) {
    return NotificationItem(
      id: id ?? this.id,
      title: title ?? this.title,
      body: body ?? this.body,
      category: category ?? this.category,
      priority: priority ?? this.priority,
      actionUrl: actionUrl ?? this.actionUrl,
      imageUrl: imageUrl ?? this.imageUrl,
      readAt: readAt ?? this.readAt,
      createdAt: createdAt ?? this.createdAt,
    );
  }

  @override
  bool operator ==(Object other) {
    if (identical(this, other)) return true;

    return other is NotificationItem &&
        other.id == id &&
        other.title == title &&
        other.body == body &&
        other.category == category &&
        other.priority == priority &&
        other.actionUrl == actionUrl &&
        other.imageUrl == imageUrl &&
        other.readAt == readAt &&
        other.createdAt == createdAt;
  }

  @override
  int get hashCode {
    return Object.hash(
      id,
      title,
      body,
      category,
      priority,
      actionUrl,
      imageUrl,
      readAt,
      createdAt,
    );
  }

  @override
  String toString() {
    return 'NotificationItem('
        'id: $id, '
        'title: $title, '
        'body: $body, '
        'category: $category, '
        'priority: $priority, '
        'actionUrl: $actionUrl, '
        'imageUrl: $imageUrl, '
        'readAt: $readAt, '
        'createdAt: $createdAt'
        ')';
  }

  // Helper methods
  bool get isUnread => readAt == null;
  bool get isRead => readAt != null;
  bool get hasAction => actionUrl != null && actionUrl!.isNotEmpty;
  bool get hasImage => imageUrl != null && imageUrl!.isNotEmpty;

  String get categoryLabel {
    switch (category) {
      case 'property_alert':
        return 'Alerta de Propiedad';
      case 'tour_reminder':
        return 'Recordatorio de Tour';
      case 'chat_message':
        return 'Mensaje de Chat';
      case 'verification_update':
        return 'Actualización de Verificación';
      case 'price_change':
        return 'Cambio de Precio';
      case 'system_update':
        return 'Actualización del Sistema';
      case 'marketing':
        return 'Marketing';
      default:
        return 'Notificación';
    }
  }

  String get priorityLabel {
    switch (priority) {
      case 'low':
        return 'Baja';
      case 'normal':
        return 'Normal';
      case 'high':
        return 'Alta';
      case 'urgent':
        return 'Urgente';
      default:
        return 'Normal';
    }
  }

  bool get isHighPriority => priority == 'high' || priority == 'urgent';
  bool get isUrgent => priority == 'urgent';
}

@JsonSerializable()
class NotificationStats {
  @JsonKey(name: 'total_notifications')
  final int totalNotifications;

  @JsonKey(name: 'unread_count')
  final int unreadCount;

  @JsonKey(name: 'active_devices')
  final int activeDevices;

  @JsonKey(name: 'status_counts')
  final Map<String, int> statusCounts;

  const NotificationStats({
    required this.totalNotifications,
    required this.unreadCount,
    required this.activeDevices,
    required this.statusCounts,
  });

  factory NotificationStats.fromJson(Map<String, dynamic> json) =>
      _$NotificationStatsFromJson(json);

  Map<String, dynamic> toJson() => _$NotificationStatsToJson(this);

  NotificationStats copyWith({
    int? totalNotifications,
    int? unreadCount,
    int? activeDevices,
    Map<String, int>? statusCounts,
  }) {
    return NotificationStats(
      totalNotifications: totalNotifications ?? this.totalNotifications,
      unreadCount: unreadCount ?? this.unreadCount,
      activeDevices: activeDevices ?? this.activeDevices,
      statusCounts: statusCounts ?? this.statusCounts,
    );
  }

  @override
  bool operator ==(Object other) {
    if (identical(this, other)) return true;

    return other is NotificationStats &&
        other.totalNotifications == totalNotifications &&
        other.unreadCount == unreadCount &&
        other.activeDevices == activeDevices &&
        _mapEquals(other.statusCounts, statusCounts);
  }

  @override
  int get hashCode {
    return Object.hash(
      totalNotifications,
      unreadCount,
      activeDevices,
      statusCounts,
    );
  }

  @override
  String toString() {
    return 'NotificationStats('
        'totalNotifications: $totalNotifications, '
        'unreadCount: $unreadCount, '
        'activeDevices: $activeDevices, '
        'statusCounts: $statusCounts'
        ')';
  }

  // Helper methods
  int get readCount => totalNotifications - unreadCount;
  double get readPercentage =>
      totalNotifications > 0 ? (readCount / totalNotifications) * 100 : 0;
  int get deliveredCount => statusCounts['delivered'] ?? 0;
  int get failedCount => statusCounts['failed'] ?? 0;
  int get pendingCount => statusCounts['pending'] ?? 0;

  bool get hasUnreadNotifications => unreadCount > 0;
  bool get hasActiveDevices => activeDevices > 0;
}

// Helper function to compare maps
bool _mapEquals<K, V>(Map<K, V>? a, Map<K, V>? b) {
  if (a == null) return b == null;
  if (b == null || a.length != b.length) return false;
  if (identical(a, b)) return true;
  for (final K key in a.keys) {
    if (!b.containsKey(key) || b[key] != a[key]) {
      return false;
    }
  }
  return true;
}

// Notification list response model
@JsonSerializable()
class NotificationListResponse {
  final List<NotificationItem> notifications;
  final int total;
  final int limit;
  final int offset;

  @JsonKey(name: 'unread_count')
  final int unreadCount;

  const NotificationListResponse({
    required this.notifications,
    required this.total,
    required this.limit,
    required this.offset,
    required this.unreadCount,
  });

  factory NotificationListResponse.fromJson(Map<String, dynamic> json) =>
      _$NotificationListResponseFromJson(json);

  Map<String, dynamic> toJson() => _$NotificationListResponseToJson(this);

  @override
  bool operator ==(Object other) {
    if (identical(this, other)) return true;

    return other is NotificationListResponse &&
        _listEquals(other.notifications, notifications) &&
        other.total == total &&
        other.limit == limit &&
        other.offset == offset &&
        other.unreadCount == unreadCount;
  }

  @override
  int get hashCode {
    return Object.hash(notifications, total, limit, offset, unreadCount);
  }

  @override
  String toString() {
    return 'NotificationListResponse('
        'notifications: ${notifications.length} items, '
        'total: $total, '
        'limit: $limit, '
        'offset: $offset, '
        'unreadCount: $unreadCount'
        ')';
  }

  // Helper methods
  bool get hasMore => offset + notifications.length < total;
  int get nextOffset => offset + limit;
}

// Helper function to compare lists
bool _listEquals<T>(List<T>? a, List<T>? b) {
  if (a == null) return b == null;
  if (b == null || a.length != b.length) return false;
  if (identical(a, b)) return true;
  for (int index = 0; index < a.length; index += 1) {
    if (a[index] != b[index]) return false;
  }
  return true;
}
