import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:integration_test/integration_test.dart';
import 'package:provider/provider.dart';

import 'package:nicehouse_mobile/presentation/screens/tours/tour_request_screen.dart';
import 'package:nicehouse_mobile/presentation/screens/tours/tour_management_screen.dart';
import 'package:nicehouse_mobile/presentation/screens/tours/user_tours_screen.dart';
import 'package:nicehouse_mobile/presentation/screens/tours/tour_feedback_screen.dart';
import 'package:nicehouse_mobile/presentation/providers/tour_provider.dart';
import 'package:nicehouse_mobile/data/models/tour.dart';
import 'package:nicehouse_mobile/data/services/api_service.dart';

void main() {
  IntegrationTestWidgetsFlutterBinding.ensureInitialized();

  group('Tour Scheduling Integration Tests', () {
    testWidgets('Complete tour scheduling flow', (WidgetTester tester) async {
      // Create a mock tour provider for testing
      final tourProvider = TourProvider(ApiService.instance);

      await tester.pumpWidget(
        MaterialApp(
          home: ChangeNotifierProvider<TourProvider>.value(
            value: tourProvider,
            child: const TourRequestScreen(
              propertyId: 'test-property',
              propertyTitle: 'Test Property',
              propertyAddress: 'Test Address',
            ),
          ),
        ),
      );

      // Verify the tour request screen loads
      expect(find.text('Solicitar Tour'), findsOneWidget);
      expect(find.text('Test Property'), findsOneWidget);

      // Select tour type
      await tester.tap(find.text('Virtual'));
      await tester.pump();

      // Select date (tomorrow)
      await tester.tap(find.text('Seleccionar fecha'));
      await tester.pumpAndSettle();

      final tomorrow = DateTime.now().add(const Duration(days: 1));
      await tester.tap(find.text(tomorrow.day.toString()));
      await tester.tap(find.text('OK'));
      await tester.pumpAndSettle();

      // Select time
      await tester.tap(find.text('Seleccionar hora'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('OK'));
      await tester.pumpAndSettle();

      // Fill contact information
      final textFields = find.byType(TextField);
      await tester.enterText(textFields.first, '8091234567');
      await tester.enterText(textFields.at(1), 'test@example.com');

      // Add notes
      await tester.enterText(
        textFields.last,
        'Looking forward to the virtual tour',
      );

      // Submit the tour request
      await tester.tap(find.text('Solicitar Tour'));
      await tester.pumpAndSettle();

      // Note: In a real integration test, you would verify the API call
      // and navigation to the next screen
    });

    testWidgets('Tour management flow for property owners', (
      WidgetTester tester,
    ) async {
      final tourProvider = TourProvider(ApiService.instance);

      await tester.pumpWidget(
        MaterialApp(
          home: ChangeNotifierProvider<TourProvider>.value(
            value: tourProvider,
            child: const TourManagementScreen(),
          ),
        ),
      );

      // Verify the tour management screen loads
      expect(find.text('Gestión de Tours'), findsOneWidget);
      expect(find.text('Pendientes'), findsOneWidget);
      expect(find.text('Confirmados'), findsOneWidget);
      expect(find.text('Completados'), findsOneWidget);
      expect(find.text('Cancelados'), findsOneWidget);

      // Test tab navigation
      await tester.tap(find.text('Confirmados'));
      await tester.pumpAndSettle();

      await tester.tap(find.text('Completados'));
      await tester.pumpAndSettle();

      // Note: In a real integration test with data, you would test
      // tour confirmation, cancellation, and completion flows
    });

    testWidgets('User tours and feedback flow', (WidgetTester tester) async {
      final tourProvider = TourProvider(ApiService.instance);

      await tester.pumpWidget(
        MaterialApp(
          home: ChangeNotifierProvider<TourProvider>.value(
            value: tourProvider,
            child: const UserToursScreen(),
          ),
        ),
      );

      // Verify the user tours screen loads
      expect(find.text('Mis Tours'), findsOneWidget);
      expect(find.text('Próximos'), findsOneWidget);
      expect(find.text('Completados'), findsOneWidget);
      expect(find.text('Cancelados'), findsOneWidget);

      // Test tab navigation
      await tester.tap(find.text('Completados'));
      await tester.pumpAndSettle();

      // Note: In a real integration test with completed tours,
      // you would test the feedback submission flow
    });

    testWidgets('Tour feedback submission flow', (WidgetTester tester) async {
      final tourProvider = TourProvider(ApiService.instance);
      final testTour = Tour(
        id: 'test-tour',
        propertyId: 'test-property',
        requesterId: 'test-requester',
        ownerId: 'test-owner',
        tourType: TourType.presencial,
        status: TourStatus.completed,
        scheduledAt: DateTime.now().subtract(const Duration(hours: 2)),
        durationMinutes: 60,
        createdAt: DateTime.now(),
        updatedAt: DateTime.now(),
        propertyTitle: 'Test Property',
      );

      await tester.pumpWidget(
        MaterialApp(
          home: ChangeNotifierProvider<TourProvider>.value(
            value: tourProvider,
            child: TourFeedbackScreen(tour: testTour),
          ),
        ),
      );

      // Verify the feedback screen loads
      expect(find.text('Feedback del Tour'), findsOneWidget);
      expect(find.text('Test Property'), findsOneWidget);

      // Rate the property (4 stars)
      final propertyStars = find.byIcon(Icons.star_border);
      for (int i = 0; i < 4; i++) {
        await tester.tap(propertyStars.at(i));
        await tester.pump();
      }

      // Rate the tour (5 stars)
      for (int i = 5; i < 10; i++) {
        await tester.tap(propertyStars.at(i));
        await tester.pump();
      }

      // Fill feedback text
      final textFields = find.byType(TextFormField);
      await tester.enterText(
        textFields.first,
        'Great property with excellent location',
      );
      await tester.enterText(
        textFields.at(1),
        'Very professional and informative tour',
      );

      // Select high interest level
      await tester.tap(find.text('Muy interesado'));
      await tester.pump();

      // Request followup
      await tester.tap(find.byType(Checkbox));
      await tester.pump();

      // Add followup notes
      await tester.enterText(
        textFields.at(2),
        'Please send me financing options',
      );

      // Submit feedback
      await tester.tap(find.text('Enviar Feedback'));
      await tester.pumpAndSettle();

      // Note: In a real integration test, you would verify the API call
      // and success message
    });
  });
}
