import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import '../../../../lib/presentation/widgets/analytics/analytics_chart_widget.dart';
import '../../../../lib/presentation/providers/analytics_provider.dart';

void main() {
  group('AnalyticsChartWidget', () {
    testWidgets('displays no data message when trends list is empty', (
      WidgetTester tester,
    ) async {
      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: AnalyticsChartWidget(trends: const [], title: 'Test Chart'),
          ),
        ),
      );

      expect(find.text('No data available'), findsOneWidget);
      expect(find.text('Test Chart'), findsOneWidget);
    });

    testWidgets('displays chart with data when trends are provided', (
      WidgetTester tester,
    ) async {
      final trends = [
        DailyTrend(
          date: '2024-01-01',
          views: 100,
          uniqueViews: 80,
          tourRequests: 5,
          conversionRate: 5.0,
        ),
        DailyTrend(
          date: '2024-01-02',
          views: 150,
          uniqueViews: 120,
          tourRequests: 8,
          conversionRate: 5.3,
        ),
      ];

      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: AnalyticsChartWidget(trends: trends, title: 'Daily Views'),
          ),
        ),
      );

      expect(find.text('Daily Views'), findsOneWidget);
      expect(find.text('No data available'), findsNothing);

      // Check that chart bars are rendered
      expect(find.byType(Container), findsWidgets);
    });

    testWidgets('displays legend when showSecondaryData is true', (
      WidgetTester tester,
    ) async {
      final trends = [
        DailyTrend(
          date: '2024-01-01',
          views: 100,
          uniqueViews: 80,
          tourRequests: 5,
          conversionRate: 5.0,
        ),
      ];

      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: AnalyticsChartWidget(
              trends: trends,
              title: 'Views vs Tours',
              showSecondaryData: true,
            ),
          ),
        ),
      );

      expect(find.text('Views'), findsOneWidget);
      expect(find.text('Tours'), findsOneWidget);
    });

    testWidgets('formats dates correctly', (WidgetTester tester) async {
      final trends = [
        DailyTrend(
          date: '2024-01-15',
          views: 100,
          uniqueViews: 80,
          tourRequests: 5,
          conversionRate: 5.0,
        ),
      ];

      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: AnalyticsChartWidget(trends: trends, title: 'Test Chart'),
          ),
        ),
      );

      expect(find.text('15/1'), findsOneWidget);
    });

    testWidgets('uses custom colors when provided', (
      WidgetTester tester,
    ) async {
      final trends = [
        DailyTrend(
          date: '2024-01-01',
          views: 100,
          uniqueViews: 80,
          tourRequests: 5,
          conversionRate: 5.0,
        ),
      ];

      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: AnalyticsChartWidget(
              trends: trends,
              title: 'Custom Colors',
              primaryColor: Colors.red,
              secondaryColor: Colors.green,
              showSecondaryData: true,
            ),
          ),
        ),
      );

      // Widget should render without errors
      expect(find.text('Custom Colors'), findsOneWidget);
    });

    testWidgets('handles invalid date format gracefully', (
      WidgetTester tester,
    ) async {
      final trends = [
        DailyTrend(
          date: 'invalid-date',
          views: 100,
          uniqueViews: 80,
          tourRequests: 5,
          conversionRate: 5.0,
        ),
      ];

      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: AnalyticsChartWidget(
              trends: trends,
              title: 'Invalid Date Test',
            ),
          ),
        ),
      );

      // Should display the original string when date parsing fails
      expect(find.text('invalid-date'), findsOneWidget);
    });
  });
}
