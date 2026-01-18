import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mocktail/mocktail.dart';
import 'package:provider/provider.dart';

import 'package:nicehouse_mobile/presentation/screens/tours/tour_feedback_screen.dart';
import 'package:nicehouse_mobile/presentation/providers/tour_provider.dart';
import 'package:nicehouse_mobile/data/models/tour.dart';

class MockTourProvider extends Mock implements TourProvider {}

void main() {
  group('TourFeedbackScreen', () {
    late MockTourProvider mockTourProvider;
    late Tour testTour;

    setUp(() {
      mockTourProvider = MockTourProvider();

      testTour = Tour(
        id: 'tour-1',
        propertyId: 'property-1',
        requesterId: 'requester-1',
        ownerId: 'owner-1',
        tourType: TourType.presencial,
        status: TourStatus.completed,
        scheduledAt: DateTime.now().subtract(const Duration(hours: 2)),
        durationMinutes: 60,
        createdAt: DateTime.now(),
        updatedAt: DateTime.now(),
        propertyTitle: 'Test Property',
        propertyAddress: 'Test Address, Santo Domingo',
      );

      // Setup default mock behavior
      when(
        () => mockTourProvider.submitFeedback(any(), any()),
      ).thenAnswer((_) async {});
    });

    Widget createTestWidget() {
      return MaterialApp(
        home: ChangeNotifierProvider<TourProvider>.value(
          value: mockTourProvider,
          child: TourFeedbackScreen(tour: testTour),
        ),
      );
    }

    testWidgets('should display tour information', (WidgetTester tester) async {
      await tester.pumpWidget(createTestWidget());

      expect(find.text('Feedback del Tour'), findsOneWidget);
      expect(find.text('Test Property'), findsOneWidget);
      expect(find.text('Tour Presencial'), findsOneWidget);
    });

    testWidgets('should display property rating section', (
      WidgetTester tester,
    ) async {
      await tester.pumpWidget(createTestWidget());

      expect(find.text('Califica la Propiedad'), findsOneWidget);
      expect(
        find.text('¿Qué te pareció la propiedad en general?'),
        findsOneWidget,
      );

      // Should have 5 star rating buttons
      final starIcons = find.byIcon(Icons.star_border);
      expect(
        starIcons,
        findsNWidgets(10),
      ); // 5 for property + 5 for tour rating
    });

    testWidgets('should display tour rating section', (
      WidgetTester tester,
    ) async {
      await tester.pumpWidget(createTestWidget());

      expect(find.text('Califica el Tour'), findsOneWidget);
      expect(find.text('¿Cómo fue la experiencia del tour?'), findsOneWidget);
    });

    testWidgets('should display feedback text fields', (
      WidgetTester tester,
    ) async {
      await tester.pumpWidget(createTestWidget());

      expect(find.text('Comentarios sobre la Propiedad'), findsOneWidget);
      expect(find.text('Comentarios sobre el Tour'), findsOneWidget);
      expect(
        find.text('¿Qué te gustó o no te gustó de la propiedad?'),
        findsOneWidget,
      );
      expect(
        find.text(
          '¿Cómo fue la atención del agente? ¿El tour fue informativo?',
        ),
        findsOneWidget,
      );
    });

    testWidgets('should display interest level options', (
      WidgetTester tester,
    ) async {
      await tester.pumpWidget(createTestWidget());

      expect(find.text('Nivel de Interés'), findsOneWidget);
      expect(find.text('Muy interesado'), findsOneWidget);
      expect(find.text('Interesado'), findsOneWidget);
      expect(find.text('Poco interesado'), findsOneWidget);
    });

    testWidgets('should display followup checkbox', (
      WidgetTester tester,
    ) async {
      await tester.pumpWidget(createTestWidget());

      expect(
        find.text('Me gustaría recibir seguimiento sobre esta propiedad'),
        findsOneWidget,
      );
      expect(find.byType(Checkbox), findsOneWidget);
    });

    testWidgets('should allow rating property by tapping stars', (
      WidgetTester tester,
    ) async {
      await tester.pumpWidget(createTestWidget());

      // Find the first set of stars (property rating)
      final propertyStars = find.byIcon(Icons.star_border).first;

      // Tap the third star
      await tester.tap(propertyStars);
      await tester.pump();

      // Should show rating text
      expect(find.text('Regular'), findsOneWidget);
    });

    testWidgets('should show followup notes field when followup is checked', (
      WidgetTester tester,
    ) async {
      await tester.pumpWidget(createTestWidget());

      // Check the followup checkbox
      await tester.tap(find.byType(Checkbox));
      await tester.pump();

      // Should show followup notes field
      expect(find.text('Notas para el Seguimiento'), findsOneWidget);
      expect(
        find.text('¿Qué información adicional necesitas?'),
        findsOneWidget,
      );
    });

    testWidgets('should allow selecting interest level', (
      WidgetTester tester,
    ) async {
      await tester.pumpWidget(createTestWidget());

      // Find and tap "Muy interesado" radio button
      final highInterestRadio = find.byWidgetPredicate(
        (widget) => widget is RadioListTile<String> && widget.value == 'high',
      );

      await tester.tap(highInterestRadio);
      await tester.pump();

      // Verify selection
      final radioWidget = tester.widget<RadioListTile<String>>(
        highInterestRadio,
      );
      expect(radioWidget.groupValue, equals('high'));
    });

    testWidgets('should show validation error when ratings are missing', (
      WidgetTester tester,
    ) async {
      await tester.pumpWidget(createTestWidget());

      // Fill text fields but don't rate
      final textFields = find.byType(TextFormField);
      await tester.enterText(textFields.first, 'Property feedback');
      await tester.enterText(textFields.at(1), 'Tour feedback');

      // Try to submit
      await tester.tap(find.text('Enviar Feedback'));
      await tester.pump();

      expect(
        find.text('Por favor califica la propiedad y el tour'),
        findsOneWidget,
      );
    });

    testWidgets('should show validation error when feedback is empty', (
      WidgetTester tester,
    ) async {
      await tester.pumpWidget(createTestWidget());

      // Rate property and tour but leave feedback empty
      final propertyStars = find.byIcon(Icons.star_border);
      await tester.tap(propertyStars.first); // Rate property
      await tester.tap(propertyStars.at(5)); // Rate tour (second set of stars)
      await tester.pump();

      // Try to submit
      await tester.tap(find.text('Enviar Feedback'));
      await tester.pump();

      expect(
        find.text('Por favor comparte tu opinión sobre la propiedad'),
        findsOneWidget,
      );
    });

    testWidgets('should submit feedback when form is valid', (
      WidgetTester tester,
    ) async {
      await tester.pumpWidget(createTestWidget());

      // Rate property (4 stars)
      final propertyStars = find.byIcon(Icons.star_border);
      for (int i = 0; i < 4; i++) {
        await tester.tap(propertyStars.at(i));
        await tester.pump();
      }

      // Rate tour (5 stars)
      for (int i = 5; i < 10; i++) {
        await tester.tap(propertyStars.at(i));
        await tester.pump();
      }

      // Fill feedback fields
      final textFields = find.byType(TextFormField);
      await tester.enterText(textFields.first, 'Great property!');
      await tester.enterText(textFields.at(1), 'Excellent tour experience!');

      // Submit feedback
      await tester.tap(find.text('Enviar Feedback'));
      await tester.pump();

      // Verify submitFeedback was called with correct data
      verify(
        () => mockTourProvider.submitFeedback('tour-1', {
          'property_rating': 4,
          'property_feedback': 'Great property!',
          'tour_rating': 5,
          'tour_feedback': 'Excellent tour experience!',
          'interest_level': 'medium',
          'wants_followup': false,
          'followup_notes': null,
        }),
      ).called(1);
    });

    testWidgets(
      'should show success message and close screen on successful submission',
      (WidgetTester tester) async {
        await tester.pumpWidget(createTestWidget());

        // Fill valid form data
        final propertyStars = find.byIcon(Icons.star_border);
        await tester.tap(propertyStars.first); // Rate property
        await tester.tap(propertyStars.at(5)); // Rate tour

        final textFields = find.byType(TextFormField);
        await tester.enterText(textFields.first, 'Property feedback');
        await tester.enterText(textFields.at(1), 'Tour feedback');

        // Submit feedback
        await tester.tap(find.text('Enviar Feedback'));
        await tester.pumpAndSettle();

        // Should show success message
        expect(find.text('Feedback enviado exitosamente'), findsOneWidget);
      },
    );

    testWidgets('should show error message when submission fails', (
      WidgetTester tester,
    ) async {
      when(
        () => mockTourProvider.submitFeedback(any(), any()),
      ).thenThrow(Exception('Network error'));

      await tester.pumpWidget(createTestWidget());

      // Fill valid form data
      final propertyStars = find.byIcon(Icons.star_border);
      await tester.tap(propertyStars.first); // Rate property
      await tester.tap(propertyStars.at(5)); // Rate tour

      final textFields = find.byType(TextFormField);
      await tester.enterText(textFields.first, 'Property feedback');
      await tester.enterText(textFields.at(1), 'Tour feedback');

      // Submit feedback
      await tester.tap(find.text('Enviar Feedback'));
      await tester.pumpAndSettle();

      // Should show error message
      expect(find.text('Error: Exception: Network error'), findsOneWidget);
    });

    testWidgets('should include followup notes when followup is requested', (
      WidgetTester tester,
    ) async {
      await tester.pumpWidget(createTestWidget());

      // Fill ratings
      final propertyStars = find.byIcon(Icons.star_border);
      await tester.tap(propertyStars.first); // Rate property
      await tester.tap(propertyStars.at(5)); // Rate tour

      // Fill feedback
      final textFields = find.byType(TextFormField);
      await tester.enterText(textFields.first, 'Property feedback');
      await tester.enterText(textFields.at(1), 'Tour feedback');

      // Check followup checkbox
      await tester.tap(find.byType(Checkbox));
      await tester.pump();

      // Fill followup notes
      await tester.enterText(
        textFields.at(2),
        'Please contact me about financing options',
      );

      // Submit feedback
      await tester.tap(find.text('Enviar Feedback'));
      await tester.pump();

      // Verify submitFeedback was called with followup data
      verify(
        () => mockTourProvider.submitFeedback('tour-1', {
          'property_rating': 1,
          'property_feedback': 'Property feedback',
          'tour_rating': 1,
          'tour_feedback': 'Tour feedback',
          'interest_level': 'medium',
          'wants_followup': true,
          'followup_notes': 'Please contact me about financing options',
        }),
      ).called(1);
    });

    testWidgets('should allow skipping feedback', (WidgetTester tester) async {
      await tester.pumpWidget(createTestWidget());

      // Tap skip button
      await tester.tap(find.text('Omitir por ahora'));
      await tester.pump();

      // Should close the screen without submitting
      verifyNever(() => mockTourProvider.submitFeedback(any(), any()));
    });

    testWidgets('should show loading state during submission', (
      WidgetTester tester,
    ) async {
      // Make the submission take some time
      when(
        () => mockTourProvider.submitFeedback(any(), any()),
      ).thenAnswer((_) => Future.delayed(const Duration(seconds: 1)));

      await tester.pumpWidget(createTestWidget());

      // Fill valid form data
      final propertyStars = find.byIcon(Icons.star_border);
      await tester.tap(propertyStars.first);
      await tester.tap(propertyStars.at(5));

      final textFields = find.byType(TextFormField);
      await tester.enterText(textFields.first, 'Property feedback');
      await tester.enterText(textFields.at(1), 'Tour feedback');

      // Submit feedback
      await tester.tap(find.text('Enviar Feedback'));
      await tester.pump();

      // Should show loading indicator
      expect(find.byType(CircularProgressIndicator), findsOneWidget);

      // Submit button should be disabled
      final submitButton = find.byType(ElevatedButton).first;
      final buttonWidget = tester.widget<ElevatedButton>(submitButton);
      expect(buttonWidget.onPressed, isNull);
    });
  });
}
