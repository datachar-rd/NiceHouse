import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import '../../../../lib/presentation/widgets/analytics/metric_card_widget.dart';

void main() {
  group('MetricCardWidget', () {
    testWidgets('displays metric information correctly', (
      WidgetTester tester,
    ) async {
      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: MetricCardWidget(
              title: 'Total Views',
              value: '1.2K',
              icon: Icons.visibility,
              color: Colors.blue,
            ),
          ),
        ),
      );

      expect(find.text('Total Views'), findsOneWidget);
      expect(find.text('1.2K'), findsOneWidget);
      expect(
        find.byIcon(Icons.visibility),
        findsNWidgets(2),
      ); // Main icon and badge icon
    });

    testWidgets('displays subtitle when provided', (WidgetTester tester) async {
      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: MetricCardWidget(
              title: 'Total Views',
              value: '1.2K',
              icon: Icons.visibility,
              color: Colors.blue,
              subtitle: '800 unique',
            ),
          ),
        ),
      );

      expect(find.text('Total Views'), findsOneWidget);
      expect(find.text('1.2K'), findsOneWidget);
      expect(find.text('800 unique'), findsOneWidget);
    });

    testWidgets('shows loading state when isLoading is true', (
      WidgetTester tester,
    ) async {
      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: MetricCardWidget(
              title: 'Total Views',
              value: '1.2K',
              icon: Icons.visibility,
              color: Colors.blue,
              isLoading: true,
            ),
          ),
        ),
      );

      // Should not show the actual values when loading
      expect(find.text('Total Views'), findsNothing);
      expect(find.text('1.2K'), findsNothing);

      // Should show loading containers
      expect(find.byType(Container), findsWidgets);
    });

    testWidgets('handles tap events when onTap is provided', (
      WidgetTester tester,
    ) async {
      bool tapped = false;

      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: MetricCardWidget(
              title: 'Total Views',
              value: '1.2K',
              icon: Icons.visibility,
              color: Colors.blue,
              onTap: () {
                tapped = true;
              },
            ),
          ),
        ),
      );

      await tester.tap(find.byType(MetricCardWidget));
      expect(tapped, isTrue);
    });

    testWidgets('applies correct colors to icons and text', (
      WidgetTester tester,
    ) async {
      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: MetricCardWidget(
              title: 'Total Views',
              value: '1.2K',
              icon: Icons.visibility,
              color: Colors.red,
            ),
          ),
        ),
      );

      // Find the main value text and verify it has the correct color
      final valueText = tester.widget<Text>(find.text('1.2K'));
      expect(valueText.style?.color, Colors.red);
    });
  });

  group('MetricGridWidget', () {
    testWidgets('displays metrics in grid layout', (WidgetTester tester) async {
      final metrics = [
        MetricCardWidget(
          title: 'Views',
          value: '100',
          icon: Icons.visibility,
          color: Colors.blue,
        ),
        MetricCardWidget(
          title: 'Tours',
          value: '5',
          icon: Icons.calendar_today,
          color: Colors.orange,
        ),
        MetricCardWidget(
          title: 'Messages',
          value: '12',
          icon: Icons.message,
          color: Colors.green,
        ),
        MetricCardWidget(
          title: 'Favorites',
          value: '8',
          icon: Icons.favorite,
          color: Colors.red,
        ),
      ];

      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: MetricGridWidget(metrics: metrics, crossAxisCount: 2),
          ),
        ),
      );

      expect(find.text('Views'), findsOneWidget);
      expect(find.text('Tours'), findsOneWidget);
      expect(find.text('Messages'), findsOneWidget);
      expect(find.text('Favorites'), findsOneWidget);

      expect(find.byType(MetricCardWidget), findsNWidgets(4));
    });

    testWidgets('handles empty metrics list', (WidgetTester tester) async {
      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(body: MetricGridWidget(metrics: [])),
        ),
      );

      expect(find.byType(MetricCardWidget), findsNothing);
    });

    testWidgets('uses custom crossAxisCount', (WidgetTester tester) async {
      final metrics = List.generate(
        6,
        (index) => MetricCardWidget(
          title: 'Metric $index',
          value: '$index',
          icon: Icons.analytics,
          color: Colors.blue,
        ),
      );

      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: MetricGridWidget(metrics: metrics, crossAxisCount: 3),
          ),
        ),
      );

      expect(find.byType(MetricCardWidget), findsNWidgets(6));
    });
  });
}
