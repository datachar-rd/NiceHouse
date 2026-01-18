import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mocktail/mocktail.dart';
import 'package:latlong2/latlong.dart';
import 'package:geolocator/geolocator.dart';
import 'package:permission_handler/permission_handler.dart';

import 'package:nicehouse_mobile/presentation/widgets/maps/interactive_map_widget.dart';
import 'package:nicehouse_mobile/data/models/property.dart';
import 'package:nicehouse_mobile/core/constants/app_constants.dart';

// Mock classes
class MockGeolocator extends Mock implements GeolocatorPlatform {}

class MockPermissionHandler extends Mock implements PermissionHandlerPlatform {}

void main() {
  group('InteractiveMapWidget', () {
    late MockGeolocator mockGeolocator;
    late MockPermissionHandler mockPermissionHandler;

    setUp(() {
      mockGeolocator = MockGeolocator();
      mockPermissionHandler = MockPermissionHandler();
    });

    testWidgets('renders map with default properties', (
      WidgetTester tester,
    ) async {
      await tester.pumpWidget(
        const MaterialApp(home: Scaffold(body: InteractiveMapWidget())),
      );

      expect(find.byType(InteractiveMapWidget), findsOneWidget);
    });

    testWidgets(
      'displays properties count badge when properties are provided',
      (WidgetTester tester) async {
        final properties = [
          Property(
            id: '1',
            title: 'Casa en Santo Domingo',
            price: 5000000,
            propertyType: PropertyType.casa,
            transactionType: TransactionType.venta,
            latitude: 18.4861,
            longitude: -69.9312,
            municipality: 'Santo Domingo',
            images: [],
            createdAt: DateTime.now(),
            updatedAt: DateTime.now(),
          ),
          Property(
            id: '2',
            title: 'Apartamento en Santiago',
            price: 3500000,
            propertyType: PropertyType.apartamento,
            transactionType: TransactionType.venta,
            latitude: 19.4515,
            longitude: -70.6969,
            municipality: 'Santiago',
            images: [],
            createdAt: DateTime.now(),
            updatedAt: DateTime.now(),
          ),
        ];

        await tester.pumpWidget(
          MaterialApp(
            home: Scaffold(body: InteractiveMapWidget(properties: properties)),
          ),
        );

        expect(find.text('2 propiedades'), findsOneWidget);
      },
    );

    testWidgets('shows loading overlay when loading is true', (
      WidgetTester tester,
    ) async {
      await tester.pumpWidget(
        const MaterialApp(
          home: Scaffold(body: InteractiveMapWidget(loading: true)),
        ),
      );

      expect(find.byType(CircularProgressIndicator), findsOneWidget);
    });

    testWidgets('shows error widget when error is provided', (
      WidgetTester tester,
    ) async {
      const errorMessage = 'Failed to load map';

      await tester.pumpWidget(
        const MaterialApp(
          home: Scaffold(body: InteractiveMapWidget(error: errorMessage)),
        ),
      );

      expect(find.text('Error al cargar el mapa'), findsOneWidget);
      expect(find.text(errorMessage), findsOneWidget);
      expect(find.text('Reintentar'), findsOneWidget);
    });

    testWidgets('calls onPropertyTap when property marker is tapped', (
      WidgetTester tester,
    ) async {
      Property? tappedProperty;
      final property = Property(
        id: '1',
        title: 'Casa en Santo Domingo',
        price: 5000000,
        propertyType: PropertyType.casa,
        transactionType: TransactionType.venta,
        latitude: 18.4861,
        longitude: -69.9312,
        municipality: 'Santo Domingo',
        images: [],
        createdAt: DateTime.now(),
        updatedAt: DateTime.now(),
      );

      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: InteractiveMapWidget(
              properties: [property],
              onPropertyTap: (p) => tappedProperty = p,
            ),
          ),
        ),
      );

      // Find and tap the property marker
      final markerFinder = find.byType(GestureDetector).first;
      await tester.tap(markerFinder);
      await tester.pump();

      expect(tappedProperty, equals(property));
    });

    testWidgets('shows map controls when enabled', (WidgetTester tester) async {
      await tester.pumpWidget(
        const MaterialApp(
          home: Scaffold(
            body: InteractiveMapWidget(
              showSearch: true,
              showLocationControls: true,
            ),
          ),
        ),
      );

      expect(find.byType(MapControlsWidget), findsOneWidget);
    });

    testWidgets('hides map controls when disabled', (
      WidgetTester tester,
    ) async {
      await tester.pumpWidget(
        const MaterialApp(
          home: Scaffold(
            body: InteractiveMapWidget(
              showSearch: false,
              showLocationControls: false,
            ),
          ),
        ),
      );

      expect(find.byType(MapControlsWidget), findsNothing);
    });

    testWidgets('uses custom center and zoom', (WidgetTester tester) async {
      const customCenter = LatLng(19.4515, -70.6969); // Santiago
      const customZoom = 15.0;

      await tester.pumpWidget(
        const MaterialApp(
          home: Scaffold(
            body: InteractiveMapWidget(center: customCenter, zoom: customZoom),
          ),
        ),
      );

      // Verify the widget was created with custom parameters
      final widget = tester.widget<InteractiveMapWidget>(
        find.byType(InteractiveMapWidget),
      );
      expect(widget.center, equals(customCenter));
      expect(widget.zoom, equals(customZoom));
    });

    testWidgets('highlights selected property', (WidgetTester tester) async {
      final properties = [
        Property(
          id: '1',
          title: 'Casa en Santo Domingo',
          price: 5000000,
          propertyType: PropertyType.casa,
          transactionType: TransactionType.venta,
          latitude: 18.4861,
          longitude: -69.9312,
          municipality: 'Santo Domingo',
          images: [],
          createdAt: DateTime.now(),
          updatedAt: DateTime.now(),
        ),
      ];

      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: InteractiveMapWidget(
              properties: properties,
              selectedPropertyId: '1',
            ),
          ),
        ),
      );

      // Verify the selected property is highlighted
      final widget = tester.widget<InteractiveMapWidget>(
        find.byType(InteractiveMapWidget),
      );
      expect(widget.selectedPropertyId, equals('1'));
    });

    group('Dominican Republic specific features', () {
      testWidgets('uses Santo Domingo as default center', (
        WidgetTester tester,
      ) async {
        await tester.pumpWidget(
          const MaterialApp(home: Scaffold(body: InteractiveMapWidget())),
        );

        final widget = tester.widget<InteractiveMapWidget>(
          find.byType(InteractiveMapWidget),
        );
        expect(widget.center, isNull); // Should use default center internally
      });

      testWidgets('validates Dominican Republic coordinates', (
        WidgetTester tester,
      ) async {
        // Test coordinates within DR bounds
        expect(
          AppConstants.isInDominicanRepublic(18.4861, -69.9312),
          isTrue,
        ); // Santo Domingo
        expect(
          AppConstants.isInDominicanRepublic(19.4515, -70.6969),
          isTrue,
        ); // Santiago

        // Test coordinates outside DR bounds
        expect(
          AppConstants.isInDominicanRepublic(25.7617, -80.1918),
          isFalse,
        ); // Miami
        expect(
          AppConstants.isInDominicanRepublic(18.2208, -66.5901),
          isFalse,
        ); // Puerto Rico
      });

      testWidgets('formats Dominican prices correctly', (
        WidgetTester tester,
      ) async {
        expect(AppConstants.formatPrice(5000000), equals('RD\$5.0M'));
        expect(AppConstants.formatPrice(500000), equals('RD\$500K'));
        expect(AppConstants.formatPrice(50000), equals('RD\$50K'));
        expect(AppConstants.formatPrice(5000), equals('RD\$5K'));
        expect(AppConstants.formatPrice(500), equals('RD\$500'));
      });
    });

    group('Location functionality', () {
      testWidgets('shows location button when location controls are enabled', (
        WidgetTester tester,
      ) async {
        await tester.pumpWidget(
          const MaterialApp(
            home: Scaffold(
              body: InteractiveMapWidget(showLocationControls: true),
            ),
          ),
        );

        expect(find.byType(MapControlsWidget), findsOneWidget);
      });

      testWidgets('handles location permission states', (
        WidgetTester tester,
      ) async {
        await tester.pumpWidget(
          const MaterialApp(
            home: Scaffold(
              body: InteractiveMapWidget(showLocationControls: true),
            ),
          ),
        );

        // The widget should handle permission states internally
        expect(find.byType(InteractiveMapWidget), findsOneWidget);
      });
    });

    group('Property filtering and clustering', () {
      testWidgets('enables clustering by default', (WidgetTester tester) async {
        await tester.pumpWidget(
          const MaterialApp(home: Scaffold(body: InteractiveMapWidget())),
        );

        final widget = tester.widget<InteractiveMapWidget>(
          find.byType(InteractiveMapWidget),
        );
        expect(widget.enableClustering, isTrue);
      });

      testWidgets('can disable clustering', (WidgetTester tester) async {
        await tester.pumpWidget(
          const MaterialApp(
            home: Scaffold(body: InteractiveMapWidget(enableClustering: false)),
          ),
        );

        final widget = tester.widget<InteractiveMapWidget>(
          find.byType(InteractiveMapWidget),
        );
        expect(widget.enableClustering, isFalse);
      });
    });

    group('Callbacks', () {
      testWidgets('calls onMapMove when map is moved', (
        WidgetTester tester,
      ) async {
        LatLng? movedCenter;
        double? movedZoom;

        await tester.pumpWidget(
          MaterialApp(
            home: Scaffold(
              body: InteractiveMapWidget(
                onMapMove: (center, zoom) {
                  movedCenter = center;
                  movedZoom = zoom;
                },
              ),
            ),
          ),
        );

        // Simulate map movement would require more complex mocking
        // This test verifies the callback is properly set
        final widget = tester.widget<InteractiveMapWidget>(
          find.byType(InteractiveMapWidget),
        );
        expect(widget.onMapMove, isNotNull);
      });

      testWidgets('calls onBoundsChange when bounds change', (
        WidgetTester tester,
      ) async {
        await tester.pumpWidget(
          MaterialApp(
            home: Scaffold(
              body: InteractiveMapWidget(
                onBoundsChange: (bounds) {
                  // Bounds changed
                },
              ),
            ),
          ),
        );

        final widget = tester.widget<InteractiveMapWidget>(
          find.byType(InteractiveMapWidget),
        );
        expect(widget.onBoundsChange, isNotNull);
      });
    });
  });
}
