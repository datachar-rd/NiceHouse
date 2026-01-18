import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';

import '../../../../lib/presentation/screens/analytics/property_performance_screen.dart';
import '../../../../lib/presentation/providers/analytics_provider.dart';

void main() {
  group('PropertyPerformanceScreen', () {
    late ProviderContainer container;
    const testPropertyId = 'test-property-id';
    const testPropertyTitle = 'Test Property Title';

    setUp(() {
      container = ProviderContainer();
    });

    tearDown(() {
      container.dispose();
    });

    testWidgets('displays property title in app bar', (
      WidgetTester tester,
    ) async {
      await tester.pumpWidget(
        UncontrolledProviderScope(
          container: container,
          child: MaterialApp(
            home: PropertyPerformanceScreen(
              propertyId: testPropertyId,
              propertyTitle: testPropertyTitle,
            ),
          ),
        ),
      );

      expect(find.text(testPropertyTitle), findsOneWidget);
    });

    testWidgets('displays app bar actions', (WidgetTester tester) async {
      await tester.pumpWidget(
        UncontrolledProviderScope(
          container: container,
          child: MaterialApp(
            home: PropertyPerformanceScreen(
              propertyId: testPropertyId,
              propertyTitle: testPropertyTitle,
            ),
          ),
        ),
      );

      expect(find.byIcon(Icons.date_range), findsOneWidget);
      expect(find.byIcon(Icons.refresh), findsOneWidget);
    });

    testWidgets('displays default date range', (WidgetTester tester) async {
      await tester.pumpWidget(
        UncontrolledProviderScope(
          container: container,
          child: MaterialApp(
            home: PropertyPerformanceScreen(
              propertyId: testPropertyId,
              propertyTitle: testPropertyTitle,
            ),
          ),
        ),
      );

      expect(find.text('Analysis Period'), findsOneWidget);
      expect(find.text('Change'), findsOneWidget);
    });

    testWidgets('displays loading state initially', (
      WidgetTester tester,
    ) async {
      await tester.pumpWidget(
        UncontrolledProviderScope(
          container: container,
          child: MaterialApp(
            home: PropertyPerformanceScreen(
              propertyId: testPropertyId,
              propertyTitle: testPropertyTitle,
            ),
          ),
        ),
      );

      expect(find.byType(CircularProgressIndicator), findsOneWidget);
    });

    testWidgets('displays error message when error occurs', (
      WidgetTester tester,
    ) async {
      container = ProviderContainer(
        overrides: [
          analyticsProvider.overrideWith((ref) {
            return AnalyticsNotifier()
              ..state = const AnalyticsState(
                loading: false,
                error: 'Failed to load property performance',
              );
          }),
        ],
      );

      await tester.pumpWidget(
        UncontrolledProviderScope(
          container: container,
          child: MaterialApp(
            home: PropertyPerformanceScreen(
              propertyId: testPropertyId,
              propertyTitle: testPropertyTitle,
            ),
          ),
        ),
      );

      expect(find.text('Failed to load property performance'), findsOneWidget);
      expect(find.byIcon(Icons.error_outline), findsOneWidget);
    });

    testWidgets('displays performance metrics when data is available', (
      WidgetTester tester,
    ) async {
      final mockPerformanceData = PropertyPerformanceData(
        propertyId: testPropertyId,
        metrics: PropertyPerformanceMetrics(
          totalViews: 1500,
          uniqueViews: 1200,
          tourRequests: 25,
          contactRequests: 15,
          favoritesAdded: 8,
          shares: 3,
          conversionRate: 6.5,
          avgViewDuration: 180,
        ),
        dailyTrends: [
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
          analyticsProvider.overrideWith((ref) {
            return AnalyticsNotifier()
              ..state = AnalyticsState(
                loading: false,
                propertyPerformance: {testPropertyId: mockPerformanceData},
              );
          }),
        ],
      );

      await tester.pumpWidget(
        UncontrolledProviderScope(
          container: container,
          child: MaterialApp(
            home: PropertyPerformanceScreen(
              propertyId: testPropertyId,
              propertyTitle: testPropertyTitle,
            ),
          ),
        ),
      );

      expect(find.text('Performance Metrics'), findsOneWidget);
      expect(find.text('1.5K'), findsOneWidget); // Total views
      expect(find.text('25'), findsOneWidget); // Tour requests
      expect(find.text('15'), findsOneWidget); // Contact requests
      expect(find.text('6.5%'), findsOneWidget); // Conversion rate
    });

    testWidgets('displays engagement metrics', (WidgetTester tester) async {
      final mockPerformanceData = PropertyPerformanceData(
        propertyId: testPropertyId,
        metrics: PropertyPerformanceMetrics(
          totalViews: 1000,
          uniqueViews: 800,
          tourRequests: 20,
          contactRequests: 10,
          favoritesAdded: 5,
          shares: 2,
          conversionRate: 5.0,
          avgViewDuration: 240, // 4 minutes
        ),
        dailyTrends: [],
      );

      container = ProviderContainer(
        overrides: [
          analyticsProvider.overrideWith((ref) {
            return AnalyticsNotifier()
              ..state = AnalyticsState(
                loading: false,
                propertyPerformance: {testPropertyId: mockPerformanceData},
              );
          }),
        ],
      );

      await tester.pumpWidget(
        UncontrolledProviderScope(
          container: container,
          child: MaterialApp(
            home: PropertyPerformanceScreen(
              propertyId: testPropertyId,
              propertyTitle: testPropertyTitle,
            ),
          ),
        ),
      );

      expect(find.text('Engagement'), findsOneWidget);
      expect(find.text('4m'), findsOneWidget); // Average view time in minutes
      expect(
        find.text('80%'),
        findsOneWidget,
      ); // Unique vs total views percentage
    });

    testWidgets('displays daily trends chart when data is available', (
      WidgetTester tester,
    ) async {
      final mockPerformanceData = PropertyPerformanceData(
        propertyId: testPropertyId,
        metrics: PropertyPerformanceMetrics(
          totalViews: 500,
          uniqueViews: 400,
          tourRequests: 10,
          contactRequests: 5,
          favoritesAdded: 2,
          shares: 1,
          conversionRate: 4.0,
          avgViewDuration: 120,
        ),
        dailyTrends: [
          DailyTrend(
            date: '2024-01-01',
            views: 100,
            uniqueViews: 80,
            tourRequests: 2,
            conversionRate: 2.0,
          ),
          DailyTrend(
            date: '2024-01-02',
            views: 150,
            uniqueViews: 120,
            tourRequests: 3,
            conversionRate: 2.5,
          ),
        ],
      );

      container = ProviderContainer(
        overrides: [
          analyticsProvider.overrideWith((ref) {
            return AnalyticsNotifier()
              ..state = AnalyticsState(
                loading: false,
                propertyPerformance: {testPropertyId: mockPerformanceData},
              );
          }),
        ],
      );

      await tester.pumpWidget(
        UncontrolledProviderScope(
          container: container,
          child: MaterialApp(
            home: PropertyPerformanceScreen(
              propertyId: testPropertyId,
              propertyTitle: testPropertyTitle,
            ),
          ),
        ),
      );

      expect(find.text('Daily Trends'), findsOneWidget);
      expect(find.text('Views'), findsOneWidget); // Legend
      expect(find.text('Tours'), findsOneWidget); // Legend
    });

    testWidgets('displays no data message when no performance data', (
      WidgetTester tester,
    ) async {
      container = ProviderContainer(
        overrides: [
          analyticsProvider.overrideWith((ref) {
            return AnalyticsNotifier()
              ..state = const AnalyticsState(
                loading: false,
                propertyPerformance: {},
              );
          }),
        ],
      );

      await tester.pumpWidget(
        UncontrolledProviderScope(
          container: container,
          child: MaterialApp(
            home: PropertyPerformanceScreen(
              propertyId: testPropertyId,
              propertyTitle: testPropertyTitle,
            ),
          ),
        ),
      );

      expect(find.text('No performance data available'), findsOneWidget);
      expect(find.byIcon(Icons.analytics_outlined), findsOneWidget);
    });

    testWidgets('handles pull to refresh', (WidgetTester tester) async {
      await tester.pumpWidget(
        UncontrolledProviderScope(
          container: container,
          child: MaterialApp(
            home: PropertyPerformanceScreen(
              propertyId: testPropertyId,
              propertyTitle: testPropertyTitle,
            ),
          ),
        ),
      );

      // Find the RefreshIndicator and trigger refresh
      await tester.fling(
        find.byType(RefreshIndicator),
        const Offset(0, 300),
        1000,
      );
      await tester.pump();

      expect(find.byType(RefreshIndicator), findsOneWidget);
    });

    testWidgets('opens date range picker when date range button is tapped', (
      WidgetTester tester,
    ) async {
      await tester.pumpWidget(
        UncontrolledProviderScope(
          container: container,
          child: MaterialApp(
            home: PropertyPerformanceScreen(
              propertyId: testPropertyId,
              propertyTitle: testPropertyTitle,
            ),
          ),
        ),
      );

      // Tap the Change button in date range card
      await tester.tap(find.text('Change'));
      await tester.pumpAndSettle();

      // Should open date range picker (this might not be fully testable in widget tests)
      // But we can verify the tap doesn't cause errors
      expect(find.text('Change'), findsOneWidget);
    });

    testWidgets('opens date range picker when app bar date icon is tapped', (
      WidgetTester tester,
    ) async {
      await tester.pumpWidget(
        UncontrolledProviderScope(
          container: container,
          child: MaterialApp(
            home: PropertyPerformanceScreen(
              propertyId: testPropertyId,
              propertyTitle: testPropertyTitle,
            ),
          ),
        ),
      );

      // Tap the date range icon in app bar
      await tester.tap(find.byIcon(Icons.date_range));
      await tester.pumpAndSettle();

      // Should not cause errors
      expect(find.byIcon(Icons.date_range), findsOneWidget);
    });

    testWidgets('truncates long property title in app bar', (
      WidgetTester tester,
    ) async {
      const longTitle =
          'This is a very long property title that should be truncated in the app bar';

      await tester.pumpWidget(
        UncontrolledProviderScope(
          container: container,
          child: MaterialApp(
            home: PropertyPerformanceScreen(
              propertyId: testPropertyId,
              propertyTitle: longTitle,
            ),
          ),
        ),
      );

      // The title should be present but may be truncated
      expect(find.textContaining('This is a very long'), findsOneWidget);
    });
  });
}
