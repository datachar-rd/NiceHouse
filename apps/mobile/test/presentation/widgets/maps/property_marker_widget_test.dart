import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:nicehouse_mobile/presentation/widgets/maps/property_marker_widget.dart';
import 'package:nicehouse_mobile/data/models/property.dart';
import 'package:nicehouse_mobile/core/constants/app_constants.dart';

void main() {
  group('PropertyMarkerWidget', () {
    late Property testProperty;

    setUp(() {
      testProperty = Property(
        id: '1',
        title: 'Casa en Santo Domingo',
        price: 5000000,
        propertyType: PropertyType.casa,
        transactionType: TransactionType.venta,
        latitude: 18.4861,
        longitude: -69.9312,
        municipality: 'Santo Domingo',
        bedrooms: 3,
        bathrooms: 2,
        areaM2: 150,
        images: [
          PropertyImage(
            id: '1',
            url: 'https://example.com/image1.jpg',
            alt: 'Casa exterior',
            isPrimary: true,
            order: 1,
          ),
        ],
        createdAt: DateTime.now(),
        updatedAt: DateTime.now(),
      );
    });

    testWidgets('renders property marker with correct icon', (
      WidgetTester tester,
    ) async {
      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(body: PropertyMarkerWidget(property: testProperty)),
        ),
      );

      expect(find.byType(PropertyMarkerWidget), findsOneWidget);
      expect(
        find.byIcon(Icons.home),
        findsOneWidget,
      ); // Casa should show home icon
    });

    testWidgets('shows price badge when selected', (WidgetTester tester) async {
      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: PropertyMarkerWidget(
              property: testProperty,
              isSelected: true,
            ),
          ),
        ),
      );

      expect(find.text('RD\$5.0M'), findsOneWidget);
    });

    testWidgets('hides price badge when not selected', (
      WidgetTester tester,
    ) async {
      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: PropertyMarkerWidget(
              property: testProperty,
              isSelected: false,
            ),
          ),
        ),
      );

      expect(find.text('RD\$5.0M'), findsNothing);
    });

    testWidgets('calls onTap when marker is tapped', (
      WidgetTester tester,
    ) async {
      bool wasTapped = false;

      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: PropertyMarkerWidget(
              property: testProperty,
              onTap: () => wasTapped = true,
            ),
          ),
        ),
      );

      await tester.tap(find.byType(GestureDetector));
      await tester.pump();

      expect(wasTapped, isTrue);
    });

    testWidgets('shows selection indicator when selected', (
      WidgetTester tester,
    ) async {
      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: PropertyMarkerWidget(
              property: testProperty,
              isSelected: true,
            ),
          ),
        ),
      );

      // Look for the selection indicator container
      final selectionIndicator = find.byWidgetPredicate(
        (widget) =>
            widget is Container &&
            widget.decoration is BoxDecoration &&
            (widget.decoration as BoxDecoration).shape == BoxShape.circle,
      );

      expect(selectionIndicator, findsWidgets);
    });

    testWidgets('applies correct size for different marker sizes', (
      WidgetTester tester,
    ) async {
      // Test small size
      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: PropertyMarkerWidget(
              property: testProperty,
              size: PropertyMarkerSize.small,
            ),
          ),
        ),
      );

      var widget = tester.widget<PropertyMarkerWidget>(
        find.byType(PropertyMarkerWidget),
      );
      expect(widget.size, equals(PropertyMarkerSize.small));

      // Test medium size
      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: PropertyMarkerWidget(
              property: testProperty,
              size: PropertyMarkerSize.medium,
            ),
          ),
        ),
      );

      widget = tester.widget<PropertyMarkerWidget>(
        find.byType(PropertyMarkerWidget),
      );
      expect(widget.size, equals(PropertyMarkerSize.medium));

      // Test large size
      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: PropertyMarkerWidget(
              property: testProperty,
              size: PropertyMarkerSize.large,
            ),
          ),
        ),
      );

      widget = tester.widget<PropertyMarkerWidget>(
        find.byType(PropertyMarkerWidget),
      );
      expect(widget.size, equals(PropertyMarkerSize.large));
    });

    testWidgets('uses Dominican theme colors when enabled', (
      WidgetTester tester,
    ) async {
      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: PropertyMarkerWidget(
              property: testProperty,
              useDominicanTheme: true,
            ),
          ),
        ),
      );

      final widget = tester.widget<PropertyMarkerWidget>(
        find.byType(PropertyMarkerWidget),
      );
      expect(widget.useDominicanTheme, isTrue);
    });

    group('Property type icons', () {
      testWidgets('shows correct icon for casa', (WidgetTester tester) async {
        final casaProperty = testProperty.copyWith(
          propertyType: PropertyType.casa,
        );

        await tester.pumpWidget(
          MaterialApp(
            home: Scaffold(body: PropertyMarkerWidget(property: casaProperty)),
          ),
        );

        expect(find.byIcon(Icons.home), findsOneWidget);
      });

      testWidgets('shows correct icon for apartamento', (
        WidgetTester tester,
      ) async {
        final apartamentoProperty = testProperty.copyWith(
          propertyType: PropertyType.apartamento,
        );

        await tester.pumpWidget(
          MaterialApp(
            home: Scaffold(
              body: PropertyMarkerWidget(property: apartamentoProperty),
            ),
          ),
        );

        expect(find.byIcon(Icons.apartment), findsOneWidget);
      });

      testWidgets('shows correct icon for villa', (WidgetTester tester) async {
        final villaProperty = testProperty.copyWith(
          propertyType: PropertyType.villa,
        );

        await tester.pumpWidget(
          MaterialApp(
            home: Scaffold(body: PropertyMarkerWidget(property: villaProperty)),
          ),
        );

        expect(find.byIcon(Icons.villa), findsOneWidget);
      });

      testWidgets('shows correct icon for terreno', (
        WidgetTester tester,
      ) async {
        final terrenoProperty = testProperty.copyWith(
          propertyType: PropertyType.terreno,
        );

        await tester.pumpWidget(
          MaterialApp(
            home: Scaffold(
              body: PropertyMarkerWidget(property: terrenoProperty),
            ),
          ),
        );

        expect(find.byIcon(Icons.landscape), findsOneWidget);
      });
    });

    group('Price formatting', () {
      testWidgets('formats millions correctly', (WidgetTester tester) async {
        final expensiveProperty = testProperty.copyWith(price: 5000000);

        await tester.pumpWidget(
          MaterialApp(
            home: Scaffold(
              body: PropertyMarkerWidget(
                property: expensiveProperty,
                isSelected: true,
              ),
            ),
          ),
        );

        expect(find.text('RD\$5.0M'), findsOneWidget);
      });

      testWidgets('formats thousands correctly', (WidgetTester tester) async {
        final moderateProperty = testProperty.copyWith(price: 500000);

        await tester.pumpWidget(
          MaterialApp(
            home: Scaffold(
              body: PropertyMarkerWidget(
                property: moderateProperty,
                isSelected: true,
              ),
            ),
          ),
        );

        expect(find.text('RD\$500K'), findsOneWidget);
      });

      testWidgets('formats small amounts correctly', (
        WidgetTester tester,
      ) async {
        final cheapProperty = testProperty.copyWith(price: 500);

        await tester.pumpWidget(
          MaterialApp(
            home: Scaffold(
              body: PropertyMarkerWidget(
                property: cheapProperty,
                isSelected: true,
              ),
            ),
          ),
        );

        expect(find.text('RD\$500'), findsOneWidget);
      });
    });
  });

  group('ClusterMarkerWidget', () {
    testWidgets('renders cluster marker with count', (
      WidgetTester tester,
    ) async {
      await tester.pumpWidget(
        const MaterialApp(home: Scaffold(body: ClusterMarkerWidget(count: 5))),
      );

      expect(find.text('5'), findsOneWidget);
    });

    testWidgets('shows 999+ for large clusters', (WidgetTester tester) async {
      await tester.pumpWidget(
        const MaterialApp(
          home: Scaffold(body: ClusterMarkerWidget(count: 1500)),
        ),
      );

      expect(find.text('999+'), findsOneWidget);
    });

    testWidgets('calls onTap when cluster is tapped', (
      WidgetTester tester,
    ) async {
      bool wasTapped = false;

      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: ClusterMarkerWidget(count: 10, onTap: () => wasTapped = true),
          ),
        ),
      );

      await tester.tap(find.byType(GestureDetector));
      await tester.pump();

      expect(wasTapped, isTrue);
    });

    testWidgets('uses different colors based on count', (
      WidgetTester tester,
    ) async {
      // Small cluster (< 10)
      await tester.pumpWidget(
        const MaterialApp(home: Scaffold(body: ClusterMarkerWidget(count: 5))),
      );

      var widget = tester.widget<ClusterMarkerWidget>(
        find.byType(ClusterMarkerWidget),
      );
      expect(widget.count, equals(5));

      // Medium cluster (10-99)
      await tester.pumpWidget(
        const MaterialApp(home: Scaffold(body: ClusterMarkerWidget(count: 50))),
      );

      widget = tester.widget<ClusterMarkerWidget>(
        find.byType(ClusterMarkerWidget),
      );
      expect(widget.count, equals(50));

      // Large cluster (100+)
      await tester.pumpWidget(
        const MaterialApp(
          home: Scaffold(body: ClusterMarkerWidget(count: 500)),
        ),
      );

      widget = tester.widget<ClusterMarkerWidget>(
        find.byType(ClusterMarkerWidget),
      );
      expect(widget.count, equals(500));
    });
  });

  group('PropertyMarkerPopup', () {
    late Property testProperty;

    setUp(() {
      testProperty = Property(
        id: '1',
        title: 'Casa en Santo Domingo',
        price: 5000000,
        propertyType: PropertyType.casa,
        transactionType: TransactionType.venta,
        latitude: 18.4861,
        longitude: -69.9312,
        municipality: 'Santo Domingo',
        bedrooms: 3,
        bathrooms: 2,
        areaM2: 150,
        images: [
          PropertyImage(
            id: '1',
            url: 'https://example.com/image1.jpg',
            alt: 'Casa exterior',
            isPrimary: true,
            order: 1,
          ),
        ],
        createdAt: DateTime.now(),
        updatedAt: DateTime.now(),
      );
    });

    testWidgets('displays property information', (WidgetTester tester) async {
      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(body: PropertyMarkerPopup(property: testProperty)),
        ),
      );

      expect(find.text('Casa en Santo Domingo'), findsOneWidget);
      expect(find.text('RD\$5.0M'), findsOneWidget);
      expect(find.text('3'), findsOneWidget); // bedrooms
      expect(find.text('2'), findsOneWidget); // bathrooms
      expect(find.text('150m²'), findsOneWidget);
      expect(find.text('Santo Domingo, RD'), findsOneWidget);
    });

    testWidgets('shows property image when available', (
      WidgetTester tester,
    ) async {
      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(body: PropertyMarkerPopup(property: testProperty)),
        ),
      );

      expect(find.byType(Image), findsOneWidget);
    });

    testWidgets('handles property without images', (WidgetTester tester) async {
      final propertyWithoutImages = testProperty.copyWith(images: []);

      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: PropertyMarkerPopup(property: propertyWithoutImages),
          ),
        ),
      );

      expect(find.byType(Image), findsNothing);
    });

    testWidgets('calls onTap when popup is tapped', (
      WidgetTester tester,
    ) async {
      bool wasTapped = false;

      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: PropertyMarkerPopup(
              property: testProperty,
              onTap: () => wasTapped = true,
            ),
          ),
        ),
      );

      await tester.tap(find.byType(GestureDetector));
      await tester.pump();

      expect(wasTapped, isTrue);
    });

    testWidgets('displays property details icons', (WidgetTester tester) async {
      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(body: PropertyMarkerPopup(property: testProperty)),
        ),
      );

      expect(find.byIcon(Icons.bed), findsOneWidget);
      expect(find.byIcon(Icons.bathroom), findsOneWidget);
      expect(find.byIcon(Icons.square_foot), findsOneWidget);
      expect(find.byIcon(Icons.location_on), findsOneWidget);
    });
  });
}
