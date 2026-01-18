import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mockito/mockito.dart';
import 'package:provider/provider.dart';

import 'package:nicehouse_app/presentation/screens/notifications/notification_history_screen.dart';
import 'package:nicehouse_app/presentation/providers/notification_history_provider.dart';
import 'package:nicehouse_app/data/models/notification.dart';

class MockNotificationHistoryProvider extends Mock
    implements NotificationHistoryProvider {}

void main() {
  group('NotificationHistoryScreen', () {
    late MockNotificationHistoryProvider mockProvider;

    setUp(() {
      mockProvider = MockNotificationHistoryProvider();
    });

    Widget createTestWidget() {
      return MaterialApp(
        home: ChangeNotifierProvider<NotificationHistoryProvider>.value(
          value: mockProvider,
          child: const NotificationHistoryScreen(),
        ),
      );
    }

    final mockNotifications = [
      NotificationItem(
        id: '1',
        title: 'Nueva propiedad disponible',
        body:
            'Se ha encontrado una nueva propiedad que coincide con tus criterios.',
        category: 'property_alert',
        priority: 'normal',
        actionUrl: '/properties/123',
        readAt: null,
        createdAt: DateTime.now().subtract(const Duration(hours: 2)),
      ),
      NotificationItem(
        id: '2',
        title: 'Recordatorio de tour',
        body: 'Tu tour está programado para mañana a las 2:00 PM.',
        category: 'tour_reminder',
        priority: 'high',
        actionUrl: '/tours/456',
        readAt: DateTime.now().subtract(const Duration(minutes: 30)),
        createdAt: DateTime.now().subtract(const Duration(hours: 24)),
      ),
    ];

    final mockStats = NotificationStats(
      totalNotifications: 25,
      unreadCount: 3,
      activeDevices: 2,
      statusCounts: const {'delivered': 20, 'pending': 3, 'failed': 2},
    );

    testWidgets('displays loading state initially', (
      WidgetTester tester,
    ) async {
      when(mockProvider.isLoading).thenReturn(true);
      when(mockProvider.notifications).thenReturn([]);
      when(mockProvider.stats).thenReturn(null);
      when(mockProvider.hasMore).thenReturn(false);

      await tester.pumpWidget(createTestWidget());

      expect(find.text('Cargando notificaciones...'), findsOneWidget);
      expect(find.byType(CircularProgressIndicator), findsOneWidget);
    });

    testWidgets('displays notification history interface when loaded', (
      WidgetTester tester,
    ) async {
      when(mockProvider.isLoading).thenReturn(false);
      when(mockProvider.notifications).thenReturn(mockNotifications);
      when(mockProvider.stats).thenReturn(mockStats);
      when(mockProvider.hasMore).thenReturn(false);
      when(mockProvider.unreadOnly).thenReturn(false);
      when(mockProvider.categoryFilter).thenReturn('all');

      await tester.pumpWidget(createTestWidget());

      expect(find.text('Historial de Notificaciones'), findsOneWidget);
      expect(find.byType(AppBar), findsOneWidget);
    });

    testWidgets('displays notification stats cards', (
      WidgetTester tester,
    ) async {
      when(mockProvider.isLoading).thenReturn(false);
      when(mockProvider.notifications).thenReturn(mockNotifications);
      when(mockProvider.stats).thenReturn(mockStats);
      when(mockProvider.hasMore).thenReturn(false);
      when(mockProvider.unreadOnly).thenReturn(false);
      when(mockProvider.categoryFilter).thenReturn('all');

      await tester.pumpWidget(createTestWidget());

      expect(find.text('Total'), findsOneWidget);
      expect(find.text('Sin leer'), findsOneWidget);
      expect(find.text('Dispositivos'), findsOneWidget);
      expect(find.text('25'), findsOneWidget);
      expect(find.text('3'), findsOneWidget);
      expect(find.text('2'), findsOneWidget);
    });

    testWidgets('displays search and filter controls', (
      WidgetTester tester,
    ) async {
      when(mockProvider.isLoading).thenReturn(false);
      when(mockProvider.notifications).thenReturn(mockNotifications);
      when(mockProvider.stats).thenReturn(mockStats);
      when(mockProvider.hasMore).thenReturn(false);
      when(mockProvider.unreadOnly).thenReturn(false);
      when(mockProvider.categoryFilter).thenReturn('all');

      await tester.pumpWidget(createTestWidget());

      expect(find.byType(TextField), findsOneWidget);
      expect(find.text('Buscar notificaciones...'), findsOneWidget);
      expect(find.text('Todas'), findsOneWidget);
      expect(find.text('Sin leer'), findsOneWidget);
      expect(find.text('Propiedades'), findsOneWidget);
      expect(find.text('Tours'), findsOneWidget);
      expect(find.text('Chat'), findsOneWidget);
    });

    testWidgets('displays notifications list', (WidgetTester tester) async {
      when(mockProvider.isLoading).thenReturn(false);
      when(mockProvider.notifications).thenReturn(mockNotifications);
      when(mockProvider.stats).thenReturn(mockStats);
      when(mockProvider.hasMore).thenReturn(false);
      when(mockProvider.unreadOnly).thenReturn(false);
      when(mockProvider.categoryFilter).thenReturn('all');

      await tester.pumpWidget(createTestWidget());

      expect(find.text('Nueva propiedad disponible'), findsOneWidget);
      expect(find.text('Recordatorio de tour'), findsOneWidget);
      expect(
        find.textContaining('Se ha encontrado una nueva propiedad'),
        findsOneWidget,
      );
      expect(find.textContaining('Tu tour está programado'), findsOneWidget);
    });

    testWidgets('shows unread indicator for unread notifications', (
      WidgetTester tester,
    ) async {
      when(mockProvider.isLoading).thenReturn(false);
      when(mockProvider.notifications).thenReturn(mockNotifications);
      when(mockProvider.stats).thenReturn(mockStats);
      when(mockProvider.hasMore).thenReturn(false);
      when(mockProvider.unreadOnly).thenReturn(false);
      when(mockProvider.categoryFilter).thenReturn('all');

      await tester.pumpWidget(createTestWidget());

      // First notification is unread, should have blue dot indicator
      final unreadIndicators = find.byWidgetPredicate(
        (widget) =>
            widget is Container &&
            widget.decoration is BoxDecoration &&
            (widget.decoration as BoxDecoration).color == Colors.blue,
      );
      expect(unreadIndicators, findsAtLeastNWidgets(1));
    });

    testWidgets(
      'shows mark all as read button when there are unread notifications',
      (WidgetTester tester) async {
        when(mockProvider.isLoading).thenReturn(false);
        when(mockProvider.notifications).thenReturn(mockNotifications);
        when(mockProvider.stats).thenReturn(mockStats);
        when(mockProvider.hasMore).thenReturn(false);
        when(mockProvider.unreadOnly).thenReturn(false);
        when(mockProvider.categoryFilter).thenReturn('all');

        await tester.pumpWidget(createTestWidget());

        expect(find.byIcon(Icons.done_all), findsOneWidget);
      },
    );

    testWidgets('hides mark all as read button when no unread notifications', (
      WidgetTester tester,
    ) async {
      final statsWithNoUnread = mockStats.copyWith(unreadCount: 0);

      when(mockProvider.isLoading).thenReturn(false);
      when(mockProvider.notifications).thenReturn(mockNotifications);
      when(mockProvider.stats).thenReturn(statsWithNoUnread);
      when(mockProvider.hasMore).thenReturn(false);
      when(mockProvider.unreadOnly).thenReturn(false);
      when(mockProvider.categoryFilter).thenReturn('all');

      await tester.pumpWidget(createTestWidget());

      expect(find.byIcon(Icons.done_all), findsNothing);
    });

    testWidgets('shows empty state when no notifications', (
      WidgetTester tester,
    ) async {
      when(mockProvider.isLoading).thenReturn(false);
      when(mockProvider.notifications).thenReturn([]);
      when(
        mockProvider.stats,
      ).thenReturn(mockStats.copyWith(totalNotifications: 0));
      when(mockProvider.hasMore).thenReturn(false);
      when(mockProvider.unreadOnly).thenReturn(false);
      when(mockProvider.categoryFilter).thenReturn('all');

      await tester.pumpWidget(createTestWidget());

      expect(find.byIcon(Icons.notifications_off), findsOneWidget);
      expect(find.text('No hay notificaciones'), findsOneWidget);
    });

    testWidgets('shows unread empty state when filtering by unread', (
      WidgetTester tester,
    ) async {
      when(mockProvider.isLoading).thenReturn(false);
      when(mockProvider.notifications).thenReturn([]);
      when(mockProvider.stats).thenReturn(mockStats);
      when(mockProvider.hasMore).thenReturn(false);
      when(mockProvider.unreadOnly).thenReturn(true);
      when(mockProvider.categoryFilter).thenReturn('all');

      await tester.pumpWidget(createTestWidget());

      expect(find.text('No tienes notificaciones sin leer'), findsOneWidget);
    });

    testWidgets('calls setSearchTerm when search text changes', (
      WidgetTester tester,
    ) async {
      when(mockProvider.isLoading).thenReturn(false);
      when(mockProvider.notifications).thenReturn(mockNotifications);
      when(mockProvider.stats).thenReturn(mockStats);
      when(mockProvider.hasMore).thenReturn(false);
      when(mockProvider.unreadOnly).thenReturn(false);
      when(mockProvider.categoryFilter).thenReturn('all');

      await tester.pumpWidget(createTestWidget());

      final searchField = find.byType(TextField);
      await tester.enterText(searchField, 'tour');
      await tester.pump();

      verify(mockProvider.setSearchTerm('tour')).called(1);
    });

    testWidgets('calls setCategoryFilter when category filter is tapped', (
      WidgetTester tester,
    ) async {
      when(mockProvider.isLoading).thenReturn(false);
      when(mockProvider.notifications).thenReturn(mockNotifications);
      when(mockProvider.stats).thenReturn(mockStats);
      when(mockProvider.hasMore).thenReturn(false);
      when(mockProvider.unreadOnly).thenReturn(false);
      when(mockProvider.categoryFilter).thenReturn('all');

      await tester.pumpWidget(createTestWidget());

      final propertyFilter = find.text('Propiedades');
      await tester.tap(propertyFilter);
      await tester.pump();

      verify(mockProvider.setCategoryFilter('property_alert')).called(1);
    });

    testWidgets('calls setUnreadOnly when unread filter is tapped', (
      WidgetTester tester,
    ) async {
      when(mockProvider.isLoading).thenReturn(false);
      when(mockProvider.notifications).thenReturn(mockNotifications);
      when(mockProvider.stats).thenReturn(mockStats);
      when(mockProvider.hasMore).thenReturn(false);
      when(mockProvider.unreadOnly).thenReturn(false);
      when(mockProvider.categoryFilter).thenReturn('all');

      await tester.pumpWidget(createTestWidget());

      final unreadFilter = find.text('Sin leer');
      await tester.tap(unreadFilter);
      await tester.pump();

      verify(mockProvider.setUnreadOnly(true)).called(1);
    });

    testWidgets('calls markAsRead when unread notification is tapped', (
      WidgetTester tester,
    ) async {
      when(mockProvider.isLoading).thenReturn(false);
      when(mockProvider.notifications).thenReturn(mockNotifications);
      when(mockProvider.stats).thenReturn(mockStats);
      when(mockProvider.hasMore).thenReturn(false);
      when(mockProvider.unreadOnly).thenReturn(false);
      when(mockProvider.categoryFilter).thenReturn('all');

      await tester.pumpWidget(createTestWidget());

      final unreadNotification = find.text('Nueva propiedad disponible');
      await tester.tap(unreadNotification);
      await tester.pump();

      verify(mockProvider.markAsRead('1')).called(1);
    });

    testWidgets('calls markAllAsRead when mark all button is tapped', (
      WidgetTester tester,
    ) async {
      when(mockProvider.isLoading).thenReturn(false);
      when(mockProvider.notifications).thenReturn(mockNotifications);
      when(mockProvider.stats).thenReturn(mockStats);
      when(mockProvider.hasMore).thenReturn(false);
      when(mockProvider.unreadOnly).thenReturn(false);
      when(mockProvider.categoryFilter).thenReturn('all');
      when(mockProvider.markAllAsRead()).thenAnswer((_) async {});

      await tester.pumpWidget(createTestWidget());

      final markAllButton = find.byIcon(Icons.done_all);
      await tester.tap(markAllButton);
      await tester.pump();

      verify(mockProvider.markAllAsRead()).called(1);
    });

    testWidgets('shows success message after marking all as read', (
      WidgetTester tester,
    ) async {
      when(mockProvider.isLoading).thenReturn(false);
      when(mockProvider.notifications).thenReturn(mockNotifications);
      when(mockProvider.stats).thenReturn(mockStats);
      when(mockProvider.hasMore).thenReturn(false);
      when(mockProvider.unreadOnly).thenReturn(false);
      when(mockProvider.categoryFilter).thenReturn('all');
      when(mockProvider.markAllAsRead()).thenAnswer((_) async {});

      await tester.pumpWidget(createTestWidget());

      final markAllButton = find.byIcon(Icons.done_all);
      await tester.tap(markAllButton);
      await tester.pumpAndSettle();

      expect(
        find.text('Todas las notificaciones marcadas como leídas'),
        findsOneWidget,
      );
    });

    testWidgets('shows error message when marking all as read fails', (
      WidgetTester tester,
    ) async {
      when(mockProvider.isLoading).thenReturn(false);
      when(mockProvider.notifications).thenReturn(mockNotifications);
      when(mockProvider.stats).thenReturn(mockStats);
      when(mockProvider.hasMore).thenReturn(false);
      when(mockProvider.unreadOnly).thenReturn(false);
      when(mockProvider.categoryFilter).thenReturn('all');
      when(mockProvider.markAllAsRead()).thenThrow(Exception('Network error'));

      await tester.pumpWidget(createTestWidget());

      final markAllButton = find.byIcon(Icons.done_all);
      await tester.tap(markAllButton);
      await tester.pumpAndSettle();

      expect(find.text('Error al marcar todas como leídas'), findsOneWidget);
    });

    testWidgets('shows load more indicator when loading more notifications', (
      WidgetTester tester,
    ) async {
      when(mockProvider.isLoading).thenReturn(false);
      when(mockProvider.notifications).thenReturn(mockNotifications);
      when(mockProvider.stats).thenReturn(mockStats);
      when(mockProvider.hasMore).thenReturn(true);
      when(mockProvider.isLoadingMore).thenReturn(true);
      when(mockProvider.unreadOnly).thenReturn(false);
      when(mockProvider.categoryFilter).thenReturn('all');

      await tester.pumpWidget(createTestWidget());

      // Should show loading indicator at the bottom
      expect(find.byType(CircularProgressIndicator), findsOneWidget);
    });

    testWidgets('calls loadNotifications and loadStats on init', (
      WidgetTester tester,
    ) async {
      when(mockProvider.isLoading).thenReturn(false);
      when(mockProvider.notifications).thenReturn(mockNotifications);
      when(mockProvider.stats).thenReturn(mockStats);
      when(mockProvider.hasMore).thenReturn(false);
      when(mockProvider.unreadOnly).thenReturn(false);
      when(mockProvider.categoryFilter).thenReturn('all');

      await tester.pumpWidget(createTestWidget());
      await tester.pump(); // Allow post-frame callback to execute

      verify(mockProvider.loadNotifications()).called(1);
      verify(mockProvider.loadStats()).called(1);
    });

    testWidgets('calls refreshNotifications on pull to refresh', (
      WidgetTester tester,
    ) async {
      when(mockProvider.isLoading).thenReturn(false);
      when(mockProvider.notifications).thenReturn(mockNotifications);
      when(mockProvider.stats).thenReturn(mockStats);
      when(mockProvider.hasMore).thenReturn(false);
      when(mockProvider.unreadOnly).thenReturn(false);
      when(mockProvider.categoryFilter).thenReturn('all');
      when(mockProvider.refreshNotifications()).thenAnswer((_) async {});

      await tester.pumpWidget(createTestWidget());

      // Find the RefreshIndicator and trigger refresh
      final refreshIndicator = find.byType(RefreshIndicator);
      expect(refreshIndicator, findsOneWidget);

      await tester.fling(refreshIndicator, const Offset(0, 300), 1000);
      await tester.pump();
      await tester.pump(const Duration(seconds: 1));

      verify(mockProvider.refreshNotifications()).called(1);
    });

    testWidgets('displays correct category icons and colors', (
      WidgetTester tester,
    ) async {
      when(mockProvider.isLoading).thenReturn(false);
      when(mockProvider.notifications).thenReturn(mockNotifications);
      when(mockProvider.stats).thenReturn(mockStats);
      when(mockProvider.hasMore).thenReturn(false);
      when(mockProvider.unreadOnly).thenReturn(false);
      when(mockProvider.categoryFilter).thenReturn('all');

      await tester.pumpWidget(createTestWidget());

      // Should show appropriate icons for different categories
      expect(find.byIcon(Icons.home), findsOneWidget); // property_alert
      expect(
        find.byIcon(Icons.calendar_today),
        findsOneWidget,
      ); // tour_reminder
    });

    testWidgets('displays priority badges correctly', (
      WidgetTester tester,
    ) async {
      when(mockProvider.isLoading).thenReturn(false);
      when(mockProvider.notifications).thenReturn(mockNotifications);
      when(mockProvider.stats).thenReturn(mockStats);
      when(mockProvider.hasMore).thenReturn(false);
      when(mockProvider.unreadOnly).thenReturn(false);
      when(mockProvider.categoryFilter).thenReturn('all');

      await tester.pumpWidget(createTestWidget());

      expect(find.text('Normal'), findsOneWidget);
      expect(find.text('Alta'), findsOneWidget);
    });

    testWidgets('calls loadMoreNotifications when scrolled to bottom', (
      WidgetTester tester,
    ) async {
      when(mockProvider.isLoading).thenReturn(false);
      when(mockProvider.notifications).thenReturn(mockNotifications);
      when(mockProvider.stats).thenReturn(mockStats);
      when(mockProvider.hasMore).thenReturn(true);
      when(mockProvider.isLoadingMore).thenReturn(false);
      when(mockProvider.unreadOnly).thenReturn(false);
      when(mockProvider.categoryFilter).thenReturn('all');

      await tester.pumpWidget(createTestWidget());

      // Scroll to bottom
      final listView = find.byType(ListView);
      await tester.fling(listView, const Offset(0, -500), 1000);
      await tester.pumpAndSettle();

      verify(mockProvider.loadMoreNotifications()).called(1);
    });
  });
}
