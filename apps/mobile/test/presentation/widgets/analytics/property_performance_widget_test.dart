import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import '../../../../lib/presentation/widgets/analytics/property_performance_widget.dart';

void main() {
  group('PropertyPerformanceWidget', () {
    final sampleProperty = {
      'id': 'prop-123',
      'title': 'Beautiful Apartment in Santo Domingo',
      'views': 1250,
      'tour_requests': 15,
      'conversion_rate': 8.5,
    };

    testWidgets('displays property information correctly', (
      WidgetTester tester,
    ) async {
      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: PropertyPerformanceWidget(property: sampleProperty, rank: 1),
          ),
        ),
      );

      expect(find.text('Beautiful Apartment in Santo Domingo'), findsOneWidget);
      expect(find.text('1.3K views • 15 tours'), findsOneWidget);
      expect(find.text('8.5%'), findsOneWidget);
      expect(find.text('conversion'), findsOneWidget);
      expect(find.text('1'), findsOneWidget); // Rank badge
    });

    testWidgets('handles missing property data gracefully', (
      WidgetTester tester,
    ) async {
      final emptyProperty = <String, dynamic>{};

      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: PropertyPerformanceWidget(property: emptyProperty, rank: 2),
          ),
        ),
      );

      expect(find.text('Property'), findsOneWidget); // Default title
      expect(find.text('0 views • 0 tours'), findsOneWidget);
      expect(find.text('0.0%'), findsOneWidget);
      expect(find.text('2'), findsOneWidget); // Rank badge
    });

    testWidgets('formats large numbers correctly', (WidgetTester tester) async {
      final propertyWithLargeNumbers = {
        'title': 'Popular Property',
        'views': 1500000,
        'tour_requests': 2500,
        'conversion_rate': 12.3,
      };

      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: PropertyPerformanceWidget(
              property: propertyWithLargeNumbers,
              rank: 1,
            ),
          ),
        ),
      );

      expect(find.text('1.5M views • 2500 tours'), findsOneWidget);
    });

    testWidgets('applies correct rank colors', (WidgetTester tester) async {
      // Test rank 1 (gold)
      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: PropertyPerformanceWidget(property: sampleProperty, rank: 1),
          ),
        ),
      );

      // Find the rank badge container
      final rankBadge = tester.widget<Container>(
        find
            .descendant(
              of: find.byType(PropertyPerformanceWidget),
              matching: find.byType(Container),
            )
            .first,
      );

      expect((rankBadge.decoration as BoxDecoration).color, Colors.amber);
    });

    testWidgets('applies correct conversion rate colors', (
      WidgetTester tester,
    ) async {
      // Test high conversion rate (green)
      final highConversionProperty = {
        ...sampleProperty,
        'conversion_rate': 15.0,
      };

      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: PropertyPerformanceWidget(
              property: highConversionProperty,
              rank: 1,
            ),
          ),
        ),
      );

      final conversionText = tester.widget<Text>(find.text('15.0%'));
      expect(conversionText.style?.color, Colors.green);
    });

    testWidgets('handles tap events when onTap is provided', (
      WidgetTester tester,
    ) async {
      bool tapped = false;

      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: PropertyPerformanceWidget(
              property: sampleProperty,
              rank: 1,
              onTap: () {
                tapped = true;
              },
            ),
          ),
        ),
      );

      await tester.tap(find.byType(PropertyPerformanceWidget));
      expect(tapped, isTrue);
    });

    testWidgets('truncates long property titles', (WidgetTester tester) async {
      final propertyWithLongTitle = {
        ...sampleProperty,
        'title':
            'This is a very long property title that should be truncated when displayed in the widget',
      };

      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: SizedBox(
              width: 300, // Constrain width to force truncation
              child: PropertyPerformanceWidget(
                property: propertyWithLongTitle,
                rank: 1,
              ),
            ),
          ),
        ),
      );

      // The text should be present but truncated
      expect(find.textContaining('This is a very long'), findsOneWidget);
    });
  });

  group('PropertyPerformanceListWidget', () {
    final sampleProperties = [
      {
        'id': 'prop-1',
        'title': 'Property 1',
        'views': 1000,
        'tour_requests': 10,
        'conversion_rate': 5.0,
      },
      {
        'id': 'prop-2',
        'title': 'Property 2',
        'views': 800,
        'tour_requests': 8,
        'conversion_rate': 4.5,
      },
    ];

    testWidgets('displays list of properties', (WidgetTester tester) async {
      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: PropertyPerformanceListWidget(properties: sampleProperties),
          ),
        ),
      );

      expect(find.text('Property 1'), findsOneWidget);
      expect(find.text('Property 2'), findsOneWidget);
      expect(find.byType(PropertyPerformanceWidget), findsNWidgets(2));
    });

    testWidgets('shows empty state when no properties', (
      WidgetTester tester,
    ) async {
      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(body: PropertyPerformanceListWidget(properties: [])),
        ),
      );

      expect(find.text('No property performance data'), findsOneWidget);
      expect(find.byIcon(Icons.analytics_outlined), findsOneWidget);
      expect(find.byType(PropertyPerformanceWidget), findsNothing);
    });

    testWidgets('handles property tap events', (WidgetTester tester) async {
      String? tappedPropertyId;
      String? tappedPropertyTitle;

      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: PropertyPerformanceListWidget(
              properties: sampleProperties,
              onPropertyTap: (id, title) {
                tappedPropertyId = id;
                tappedPropertyTitle = title;
              },
            ),
          ),
        ),
      );

      await tester.tap(find.byType(PropertyPerformanceWidget).first);

      expect(tappedPropertyId, 'prop-1');
      expect(tappedPropertyTitle, 'Property 1');
    });

    testWidgets('assigns correct ranks to properties', (
      WidgetTester tester,
    ) async {
      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: PropertyPerformanceListWidget(properties: sampleProperties),
          ),
        ),
      );

      // Check that rank badges are displayed
      expect(find.text('1'), findsOneWidget); // First property rank
      expect(find.text('2'), findsOneWidget); // Second property rank
    });
  });
}
