import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import '../../../../lib/presentation/widgets/analytics/device_breakdown_widget.dart';

void main() {
  group('DeviceBreakdownWidget', () {
    final sampleDeviceData = {'mobile': 1500, 'desktop': 800, 'tablet': 200};

    testWidgets('displays device breakdown correctly', (
      WidgetTester tester,
    ) async {
      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: DeviceBreakdownWidget(viewsByDevice: sampleDeviceData),
          ),
        ),
      );

      expect(find.text('Views by Device'), findsOneWidget);
      expect(find.text('Mobile'), findsOneWidget);
      expect(find.text('Desktop'), findsOneWidget);
      expect(find.text('Tablet'), findsOneWidget);

      // Check percentages are calculated correctly
      expect(find.text('60.0%'), findsOneWidget); // Mobile: 1500/2500
      expect(find.text('32.0%'), findsOneWidget); // Desktop: 800/2500
      expect(find.text('8.0%'), findsOneWidget); // Tablet: 200/2500
    });

    testWidgets('displays correct device icons', (WidgetTester tester) async {
      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: DeviceBreakdownWidget(viewsByDevice: sampleDeviceData),
          ),
        ),
      );

      expect(find.byIcon(Icons.phone_android), findsOneWidget); // Mobile
      expect(find.byIcon(Icons.computer), findsOneWidget); // Desktop
      expect(find.byIcon(Icons.tablet), findsOneWidget); // Tablet
    });

    testWidgets('formats large numbers correctly', (WidgetTester tester) async {
      final largeNumbers = {'mobile': 1500000, 'desktop': 800000};

      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: DeviceBreakdownWidget(viewsByDevice: largeNumbers),
          ),
        ),
      );

      expect(find.text('1.5M'), findsOneWidget);
      expect(find.text('800K'), findsOneWidget);
    });

    testWidgets('handles empty data gracefully', (WidgetTester tester) async {
      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(body: DeviceBreakdownWidget(viewsByDevice: {})),
        ),
      );

      // Should not render anything when no data
      expect(find.text('Views by Device'), findsNothing);
    });

    testWidgets('uses custom title when provided', (WidgetTester tester) async {
      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: DeviceBreakdownWidget(
              viewsByDevice: sampleDeviceData,
              title: 'Custom Device Stats',
            ),
          ),
        ),
      );

      expect(find.text('Custom Device Stats'), findsOneWidget);
      expect(find.text('Views by Device'), findsNothing);
    });

    testWidgets('handles unknown device types', (WidgetTester tester) async {
      final unknownDeviceData = {'unknown': 100, 'smart_tv': 50};

      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: DeviceBreakdownWidget(viewsByDevice: unknownDeviceData),
          ),
        ),
      );

      expect(find.text('unknown'), findsOneWidget);
      expect(find.text('smart_tv'), findsOneWidget);
      expect(find.byIcon(Icons.devices), findsNWidgets(2)); // Default icon
    });

    testWidgets('displays progress bars with correct values', (
      WidgetTester tester,
    ) async {
      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: DeviceBreakdownWidget(viewsByDevice: sampleDeviceData),
          ),
        ),
      );

      // Check that LinearProgressIndicator widgets are present
      expect(find.byType(LinearProgressIndicator), findsNWidgets(3));
    });
  });

  group('DeviceBreakdownPieWidget', () {
    final sampleDeviceData = {'mobile': 1500, 'desktop': 800, 'tablet': 200};

    testWidgets('displays total views in center', (WidgetTester tester) async {
      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: DeviceBreakdownPieWidget(viewsByDevice: sampleDeviceData),
          ),
        ),
      );

      expect(find.text('2.5K'), findsOneWidget); // Total: 2500
      expect(find.text('Total Views'), findsOneWidget);
    });

    testWidgets('handles empty data', (WidgetTester tester) async {
      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(body: DeviceBreakdownPieWidget(viewsByDevice: {})),
        ),
      );

      expect(find.text('No data'), findsOneWidget);
    });

    testWidgets('uses custom size', (WidgetTester tester) async {
      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: DeviceBreakdownPieWidget(
              viewsByDevice: sampleDeviceData,
              size: 200,
            ),
          ),
        ),
      );

      final widget = tester.widget<Container>(find.byType(Container).first);
      expect(widget.constraints?.maxWidth, 200);
      expect(widget.constraints?.maxHeight, 200);
    });

    testWidgets('formats large numbers in center', (WidgetTester tester) async {
      final largeNumbers = {'mobile': 1500000, 'desktop': 800000};

      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: DeviceBreakdownPieWidget(viewsByDevice: largeNumbers),
          ),
        ),
      );

      expect(find.text('2.3M'), findsOneWidget); // Total: 2,300,000
    });

    testWidgets('renders CustomPaint for pie chart', (
      WidgetTester tester,
    ) async {
      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: DeviceBreakdownPieWidget(viewsByDevice: sampleDeviceData),
          ),
        ),
      );

      expect(find.byType(CustomPaint), findsOneWidget);
    });
  });
}
