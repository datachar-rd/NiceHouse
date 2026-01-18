import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';

import '../../../../lib/presentation/screens/analytics/analytics_dashboard_screen.dart';
import '../../../../lib/presentation/providers/analytics_provider.dart';

void main() {
  group('AnalyticsDashboardScreen', () {
    late ProviderContainer container;

    setUp(() {
      container = ProviderContainer();
    });

    tearDown(() {
      container.dispose();
    });

    testWidgets('displays loading state initially', (
      WidgetTester tester,
    ) async {
      await tester.pumpWidget(
        UncontrolledProviderScope(
          container: container,
          child: MaterialApp(home: AnalyticsDashboardScreen()),
        ),
      );

      expect(find.text('Analytics'), findsOneWidget);
      expect(find.byType(CircularProgressIndicator), findsOneWidget);
    });

    testWidgets('displays refresh button in app bar', (
      WidgetTester tester,
    ) async {
      await tester.pumpWidget(
        UncontrolledProviderScope(
          container: container,
          child: MaterialApp(home: AnalyticsDashboardScreen()),
        ),
      );

      expect(find.byIcon(Icons.refresh), findsOneWidget);
    });

    testWidgets('displays error message when error occurs', (
      WidgetTester tester,
    ) async {
      // Override the provider to return an error state
      container = ProviderContainer(
        overrides: [
          analyticsProvider.overrideWith((ref) {
            return AnalyticsNotifier()
              ..state = const AnalyticsState(
                loading: false,
                error: 'Failed to load analytics data',
              );
          }),
        ],
      );

      await tester.pumpWidget(
        UncontrolledProviderScope(
          container: container,
          child: MaterialApp(home: AnalyticsDashboardScreen()),
        ),
      );

      expect(find.text('Failed to load analytics data'), findsOneWidget);
      expect(find.byIcon(Icons.error_outline), findsOneWidget);
      expect(find.byIcon(Icons.close), findsOneWidget);
    });

    testWidgets('can dismiss error message', (WidgetTester tester) async {
      container = ProviderContainer(
        overrides: [
          analyticsProvider.overrideWith((ref) {
            return AnalyticsNotifier()
              ..state = const AnalyticsState(
                loading: false,
                error: 'Test error',
              );
          }),
        ],
      );

      await tester.pumpWidget(
        UncontrolledProviderScope(
          container: container,
          child: MaterialApp(home: AnalyticsDashboardScreen()),
        ),
      );

      expect(find.text('Test error'), findsOneWidget);

      // Tap the close button
      await tester.tap(find.byIcon(Icons.close));
      await tester.pump();

      // Error should be dismissed
      expect(find.text('Test error'), findsNothing);
    });

    testWidgets('displays dashboard content when data is available', (
      WidgetTester tester,
    ) async {
      final mockSummary = DashboardSummary(
        totalProperties: 10,
        totalViews: 1500,
        totalTourRequests: 25,
        totalMessages: 50,
        avgConversionRate: 5.5,
        topPerformingProperties: [
          {
            'id': 'prop-1',
            'title': 'Test Property',
            'views': 500,
            'tour_requests': 10,
            'conversion_rate': 8.0,
          },
        ],
        viewsByDevice: {'mobile': 1000, 'desktop': 500},
        recentTrends: [
          DailyTrend(
            date: '2024-01-01',
            views: 100,
            uniqueViews: 80,
            tourRequests: 5,
            conversionRate: 5.0,
          ),
        ],
      );

      container = ProviderContainer(
        overrides: [
          dashboardSummaryProvider.overrideWith((ref) async => mockSummary),
        ],
      );

      await tester.pumpWidget(
        UncontrolledProviderScope(
          container: container,
          child: MaterialApp(home: AnalyticsDashboardScreen()),
        ),
      );

      await tester.pumpAndSettle();

      expect(find.text('Key Metrics'), findsOneWidget);
      expect(find.text('10'), findsOneWidget); // Total properties
      expect(find.text('1.5K'), findsOneWidget); // Total views formatted
      expect(find.text('25'), findsOneWidget); // Tour requests
      expect(find.text('5.5%'), findsOneWidget); // Conversion rate
    });

    testWidgets('displays top performing properties section', (
      WidgetTester tester,
    ) async {
      final mockSummary = DashboardSummary(
        totalProperties: 5,
        totalViews: 1000,
        totalTourRequests: 20,
        totalMessages: 30,
        avgConversionRate: 4.0,
        topPerformingProperties: [
          {
            'id': 'prop-1',
            'title': 'Best Property',
            'views': 300,
            'tour_requests': 8,
            'conversion_rate': 10.0,
          },
          {
            'id': 'prop-2',
            'title': 'Second Property',
            'views': 200,
            'tour_requests': 5,
            'conversion_rate': 7.5,
          },
        ],
        viewsByDevice: {},
        recentTrends: [],
      );

      container = ProviderContainer(
        overrides: [
          dashboardSummaryProvider.overrideWith((ref) async => mockSummary),
        ],
      );

      await tester.pumpWidget(
        UncontrolledProviderScope(
          container: container,
          child: MaterialApp(home: AnalyticsDashboardScreen()),
        ),
      );

      await tester.pumpAndSettle();

      expect(find.text('Top Performing Properties'), findsOneWidget);
      expect(find.text('Best Property'), findsOneWidget);
      expect(find.text('Second Property'), findsOneWidget);
      expect(find.text('1'), findsOneWidget); // Rank badge
      expect(find.text('2'), findsOneWidget); // Rank badge
    });

    testWidgets('displays device breakdown section', (
      WidgetTester tester,
    ) async {
      final mockSummary = DashboardSummary(
        totalProperties: 5,
        totalViews: 1000,
        totalTourRequests: 20,
        totalMessages: 30,
        avgConversionRate: 4.0,
        topPerformingProperties: [],
        viewsByDevice: {'mobile': 600, 'desktop': 300, 'tablet': 100},
        recentTrends: [],
      );

      container = ProviderContainer(
        overrides: [
          dashboardSummaryProvider.overrideWith((ref) async => mockSummary),
        ],
      );

      await tester.pumpWidget(
        UncontrolledProviderScope(
          container: container,
          child: MaterialApp(home: AnalyticsDashboardScreen()),
        ),
      );

      await tester.pumpAndSettle();

      expect(find.text('Views by Device'), findsOneWidget);
      expect(find.text('Mobile'), findsOneWidget);
      expect(find.text('Desktop'), findsOneWidget);
      expect(find.text('Tablet'), findsOneWidget);
    });

    testWidgets('displays recent trends chart', (WidgetTester tester) async {
      final mockSummary = DashboardSummary(
        totalProperties: 5,
        totalViews: 1000,
        totalTourRequests: 20,
        totalMessages: 30,
        avgConversionRate: 4.0,
        topPerformingProperties: [],
        viewsByDevice: {},
        recentTrends: [
          DailyTrend(
            date: '2024-01-01',
            views: 100,
            uniqueViews: 80,
            tourRequests: 5,
            conversionRate: 5.0,
          ),
          DailyTrend(
            date: '2024-01-02',
            views: 120,
            uniqueViews: 95,
            tourRequests: 6,
            conversionRate: 5.5,
          ),
        ],
      );

      container = ProviderContainer(
        overrides: [
          dashboardSummaryProvider.overrideWith((ref) async => mockSummary),
        ],
      );

      await tester.pumpWidget(
        UncontrolledProviderScope(
          container: container,
          child: MaterialApp(home: AnalyticsDashboardScreen()),
        ),
      );

      await tester.pumpAndSettle();

      expect(find.text('Recent Trends (Last 7 Days)'), findsOneWidget);
    });

    testWidgets('handles pull to refresh', (WidgetTester tester) async {
      await tester.pumpWidget(
        UncontrolledProviderScope(
          container: container,
          child: MaterialApp(home: AnalyticsDashboardScreen()),
        ),
      );

      // Find the RefreshIndicator and trigger refresh
      await tester.fling(
        find.byType(RefreshIndicator),
        const Offset(0, 300),
        1000,
      );
      await tester.pump();

      // Should trigger a refresh (loading state)
      expect(find.byType(RefreshIndicator), findsOneWidget);
    });

    testWidgets('displays no data message when summary is null', (
      WidgetTester tester,
    ) async {
      container = ProviderContainer(
        overrides: [dashboardSummaryProvider.overrideWith((ref) async => null)],
      );

      await tester.pumpWidget(
        UncontrolledProviderScope(
          container: container,
          child: MaterialApp(home: AnalyticsDashboardScreen()),
        ),
      );

      await tester.pumpAndSettle();

      expect(find.text('No analytics data available'), findsOneWidget);
    });
  });
}
