import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import 'package:intl/intl.dart';

import '../../providers/notification_history_provider.dart';
import '../../widgets/loading_overlay.dart';
import '../../../data/models/notification.dart';
import '../../../core/utils/app_logger.dart';

class NotificationHistoryScreen extends StatefulWidget {
  const NotificationHistoryScreen({Key? key}) : super(key: key);

  @override
  State<NotificationHistoryScreen> createState() =>
      _NotificationHistoryScreenState();
}

class _NotificationHistoryScreenState extends State<NotificationHistoryScreen> {
  final _scrollController = ScrollController();
  final _searchController = TextEditingController();

  @override
  void initState() {
    super.initState();
    _scrollController.addListener(_onScroll);
    WidgetsBinding.instance.addPostFrameCallback((_) {
      context.read<NotificationHistoryProvider>().loadNotifications();
      context.read<NotificationHistoryProvider>().loadStats();
    });
  }

  @override
  void dispose() {
    _scrollController.dispose();
    _searchController.dispose();
    super.dispose();
  }

  void _onScroll() {
    if (_scrollController.position.pixels >=
        _scrollController.position.maxScrollExtent - 200) {
      context.read<NotificationHistoryProvider>().loadMoreNotifications();
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Historial de Notificaciones'),
        elevation: 0,
        actions: [
          Consumer<NotificationHistoryProvider>(
            builder: (context, provider, child) {
              if (provider.stats?.unreadCount != null &&
                  provider.stats!.unreadCount > 0) {
                return IconButton(
                  icon: const Icon(Icons.done_all),
                  onPressed: () => _markAllAsRead(context, provider),
                  tooltip: 'Marcar todas como leídas',
                );
              }
              return const SizedBox.shrink();
            },
          ),
        ],
      ),
      body: Consumer<NotificationHistoryProvider>(
        builder: (context, provider, child) {
          if (provider.isLoading && provider.notifications.isEmpty) {
            return const LoadingOverlay(message: 'Cargando notificaciones...');
          }

          return RefreshIndicator(
            onRefresh: () => provider.refreshNotifications(),
            child: Column(
              children: [
                // Stats Section
                if (provider.stats != null) _buildStatsSection(provider.stats!),

                // Search and Filters
                _buildSearchAndFilters(context, provider),

                // Notifications List
                Expanded(child: _buildNotificationsList(context, provider)),
              ],
            ),
          );
        },
      ),
    );
  }

  Widget _buildStatsSection(NotificationStats stats) {
    return Container(
      margin: const EdgeInsets.all(16),
      child: Row(
        children: [
          Expanded(
            child: _buildStatCard(
              'Total',
              stats.totalNotifications.toString(),
              Icons.notifications,
              Colors.blue,
            ),
          ),
          const SizedBox(width: 8),
          Expanded(
            child: _buildStatCard(
              'Sin leer',
              stats.unreadCount.toString(),
              Icons.notifications_active,
              Colors.orange,
            ),
          ),
          const SizedBox(width: 8),
          Expanded(
            child: _buildStatCard(
              'Dispositivos',
              stats.activeDevices.toString(),
              Icons.devices,
              Colors.green,
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildStatCard(
    String label,
    String value,
    IconData icon,
    Color color,
  ) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(12),
        child: Column(
          children: [
            Icon(icon, color: color, size: 24),
            const SizedBox(height: 4),
            Text(
              value,
              style: TextStyle(
                fontSize: 18,
                fontWeight: FontWeight.bold,
                color: color,
              ),
            ),
            Text(
              label,
              style: TextStyle(fontSize: 12, color: Colors.grey[600]),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildSearchAndFilters(
    BuildContext context,
    NotificationHistoryProvider provider,
  ) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 16),
      child: Column(
        children: [
          // Search Bar
          TextField(
            controller: _searchController,
            decoration: InputDecoration(
              hintText: 'Buscar notificaciones...',
              prefixIcon: const Icon(Icons.search),
              suffixIcon: _searchController.text.isNotEmpty
                  ? IconButton(
                      icon: const Icon(Icons.clear),
                      onPressed: () {
                        _searchController.clear();
                        provider.setSearchTerm('');
                      },
                    )
                  : null,
              border: OutlineInputBorder(
                borderRadius: BorderRadius.circular(12),
              ),
              contentPadding: const EdgeInsets.symmetric(
                horizontal: 16,
                vertical: 12,
              ),
            ),
            onChanged: (value) {
              provider.setSearchTerm(value);
            },
          ),

          const SizedBox(height: 12),

          // Filter Chips
          SingleChildScrollView(
            scrollDirection: Axis.horizontal,
            child: Row(
              children: [
                FilterChip(
                  label: const Text('Todas'),
                  selected: provider.categoryFilter == 'all',
                  onSelected: (_) => provider.setCategoryFilter('all'),
                ),
                const SizedBox(width: 8),
                FilterChip(
                  label: const Text('Sin leer'),
                  selected: provider.unreadOnly,
                  onSelected: (selected) => provider.setUnreadOnly(selected),
                ),
                const SizedBox(width: 8),
                FilterChip(
                  label: const Text('Propiedades'),
                  selected: provider.categoryFilter == 'property_alert',
                  onSelected: (_) =>
                      provider.setCategoryFilter('property_alert'),
                ),
                const SizedBox(width: 8),
                FilterChip(
                  label: const Text('Tours'),
                  selected: provider.categoryFilter == 'tour_reminder',
                  onSelected: (_) =>
                      provider.setCategoryFilter('tour_reminder'),
                ),
                const SizedBox(width: 8),
                FilterChip(
                  label: const Text('Chat'),
                  selected: provider.categoryFilter == 'chat_message',
                  onSelected: (_) => provider.setCategoryFilter('chat_message'),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildNotificationsList(
    BuildContext context,
    NotificationHistoryProvider provider,
  ) {
    if (provider.notifications.isEmpty && !provider.isLoading) {
      return Center(
        child: Column(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            Icon(Icons.notifications_off, size: 64, color: Colors.grey[400]),
            const SizedBox(height: 16),
            Text(
              provider.unreadOnly
                  ? 'No tienes notificaciones sin leer'
                  : 'No hay notificaciones',
              style: TextStyle(fontSize: 16, color: Colors.grey[600]),
            ),
          ],
        ),
      );
    }

    return ListView.builder(
      controller: _scrollController,
      padding: const EdgeInsets.symmetric(horizontal: 16),
      itemCount: provider.notifications.length + (provider.hasMore ? 1 : 0),
      itemBuilder: (context, index) {
        if (index >= provider.notifications.length) {
          return const Padding(
            padding: EdgeInsets.all(16),
            child: Center(child: CircularProgressIndicator()),
          );
        }

        final notification = provider.notifications[index];
        return _buildNotificationCard(context, notification, provider);
      },
    );
  }

  Widget _buildNotificationCard(
    BuildContext context,
    NotificationItem notification,
    NotificationHistoryProvider provider,
  ) {
    final isUnread = notification.readAt == null;

    return Card(
      margin: const EdgeInsets.only(bottom: 8),
      color: isUnread ? Colors.blue[50] : null,
      child: InkWell(
        onTap: () => _handleNotificationTap(context, notification, provider),
        borderRadius: BorderRadius.circular(12),
        child: Padding(
          padding: const EdgeInsets.all(16),
          child: Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              // Category Icon
              Container(
                padding: const EdgeInsets.all(8),
                decoration: BoxDecoration(
                  color: _getCategoryColor(
                    notification.category,
                  ).withOpacity(0.1),
                  borderRadius: BorderRadius.circular(8),
                ),
                child: Icon(
                  _getCategoryIcon(notification.category),
                  color: _getCategoryColor(notification.category),
                  size: 20,
                ),
              ),

              const SizedBox(width: 12),

              // Content
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    // Title and Priority
                    Row(
                      children: [
                        Expanded(
                          child: Text(
                            notification.title,
                            style: TextStyle(
                              fontWeight: isUnread
                                  ? FontWeight.bold
                                  : FontWeight.w500,
                              fontSize: 14,
                            ),
                          ),
                        ),
                        if (isUnread)
                          Container(
                            width: 8,
                            height: 8,
                            decoration: const BoxDecoration(
                              color: Colors.blue,
                              shape: BoxShape.circle,
                            ),
                          ),
                      ],
                    ),

                    const SizedBox(height: 4),

                    // Body
                    Text(
                      notification.body,
                      style: TextStyle(color: Colors.grey[600], fontSize: 13),
                      maxLines: 2,
                      overflow: TextOverflow.ellipsis,
                    ),

                    const SizedBox(height: 8),

                    // Footer
                    Row(
                      children: [
                        // Category Badge
                        Container(
                          padding: const EdgeInsets.symmetric(
                            horizontal: 6,
                            vertical: 2,
                          ),
                          decoration: BoxDecoration(
                            color: Colors.grey[200],
                            borderRadius: BorderRadius.circular(10),
                          ),
                          child: Text(
                            _getCategoryLabel(notification.category),
                            style: const TextStyle(
                              fontSize: 10,
                              color: Colors.grey,
                            ),
                          ),
                        ),

                        const SizedBox(width: 8),

                        // Priority Badge
                        Container(
                          padding: const EdgeInsets.symmetric(
                            horizontal: 6,
                            vertical: 2,
                          ),
                          decoration: BoxDecoration(
                            color: _getPriorityColor(
                              notification.priority,
                            ).withOpacity(0.2),
                            borderRadius: BorderRadius.circular(10),
                          ),
                          child: Text(
                            _getPriorityLabel(notification.priority),
                            style: TextStyle(
                              fontSize: 10,
                              color: _getPriorityColor(notification.priority),
                            ),
                          ),
                        ),

                        const Spacer(),

                        // Time
                        Text(
                          _formatTime(notification.createdAt),
                          style: TextStyle(
                            fontSize: 11,
                            color: Colors.grey[500],
                          ),
                        ),
                      ],
                    ),
                  ],
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }

  IconData _getCategoryIcon(String category) {
    switch (category) {
      case 'property_alert':
        return Icons.home;
      case 'tour_reminder':
        return Icons.calendar_today;
      case 'chat_message':
        return Icons.chat;
      case 'verification_update':
        return Icons.verified_user;
      case 'price_change':
        return Icons.attach_money;
      case 'system_update':
        return Icons.system_update;
      case 'marketing':
        return Icons.local_offer;
      default:
        return Icons.notifications;
    }
  }

  Color _getCategoryColor(String category) {
    switch (category) {
      case 'property_alert':
        return Colors.blue;
      case 'tour_reminder':
        return Colors.green;
      case 'chat_message':
        return Colors.purple;
      case 'verification_update':
        return Colors.orange;
      case 'price_change':
        return Colors.red;
      case 'system_update':
        return Colors.grey;
      case 'marketing':
        return Colors.pink;
      default:
        return Colors.blue;
    }
  }

  String _getCategoryLabel(String category) {
    switch (category) {
      case 'property_alert':
        return 'Propiedad';
      case 'tour_reminder':
        return 'Tour';
      case 'chat_message':
        return 'Chat';
      case 'verification_update':
        return 'Verificación';
      case 'price_change':
        return 'Precio';
      case 'system_update':
        return 'Sistema';
      case 'marketing':
        return 'Marketing';
      default:
        return 'General';
    }
  }

  Color _getPriorityColor(String priority) {
    switch (priority) {
      case 'low':
        return Colors.grey;
      case 'normal':
        return Colors.blue;
      case 'high':
        return Colors.orange;
      case 'urgent':
        return Colors.red;
      default:
        return Colors.blue;
    }
  }

  String _getPriorityLabel(String priority) {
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

  String _formatTime(DateTime dateTime) {
    final now = DateTime.now();
    final difference = now.difference(dateTime);

    if (difference.inDays > 7) {
      return DateFormat('dd/MM/yyyy').format(dateTime);
    } else if (difference.inDays > 0) {
      return '${difference.inDays}d';
    } else if (difference.inHours > 0) {
      return '${difference.inHours}h';
    } else if (difference.inMinutes > 0) {
      return '${difference.inMinutes}m';
    } else {
      return 'Ahora';
    }
  }

  void _handleNotificationTap(
    BuildContext context,
    NotificationItem notification,
    NotificationHistoryProvider provider,
  ) {
    // Mark as read if unread
    if (notification.readAt == null) {
      provider.markAsRead(notification.id);
    }

    // Handle action URL
    if (notification.actionUrl != null) {
      _handleNotificationAction(context, notification);
    }
  }

  void _handleNotificationAction(
    BuildContext context,
    NotificationItem notification,
  ) {
    // Parse action URL and navigate accordingly
    final actionUrl = notification.actionUrl!;

    if (actionUrl.contains('/properties/')) {
      // Navigate to property details
      final propertyId = actionUrl.split('/properties/').last;
      AppLogger.info('Navigate to property: $propertyId');
      // TODO: Implement navigation
    } else if (actionUrl.contains('/tours/')) {
      // Navigate to tour details
      final tourId = actionUrl.split('/tours/').last;
      AppLogger.info('Navigate to tour: $tourId');
      // TODO: Implement navigation
    } else if (actionUrl.contains('/chat/')) {
      // Navigate to chat
      final conversationId = actionUrl.split('/chat/').last;
      AppLogger.info('Navigate to chat: $conversationId');
      // TODO: Implement navigation
    }
  }

  Future<void> _markAllAsRead(
    BuildContext context,
    NotificationHistoryProvider provider,
  ) async {
    try {
      await provider.markAllAsRead();
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(
            content: Text('Todas las notificaciones marcadas como leídas'),
            backgroundColor: Colors.green,
          ),
        );
      }
    } catch (e) {
      AppLogger.error('Error marking all notifications as read', e);
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(
            content: Text('Error al marcar todas como leídas'),
            backgroundColor: Colors.red,
          ),
        );
      }
    }
  }
}
