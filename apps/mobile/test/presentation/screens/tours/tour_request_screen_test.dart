import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mocktail/mocktail.dart';
import 'package:provider/provider.dart';

import 'package:nicehouse_mobile/presentation/screens/tours/tour_request_screen.dart';
import 'package:nicehouse_mobile/presentation/providers/tour_provider.dart';
import 'package:nicehouse_mobile/data/services/api_service.dart';

class MockTourProvider extends Mock implements TourProvider {}

class MockApiService extends Mock implements ApiService {}

void main() {
  group('TourRequestScreen', () {
    late MockTourProvider mockTourProvider;
    late MockApiService mockApiService;

    setUp(() {
      mockTourProvider = MockTourProvider();
      mockApiService = MockApiService();

      // Setup default mock behavior
      when(() => mockTourProvider.isLoading).thenReturn(false);
      when(() => mockTourProvider.error).thenReturn(null);
    });

    Widget createTestWidget() {
      return MaterialApp(
        home: ChangeNotifierProvider<TourProvider>.value(
          value: mockTourProvider,
          child: const TourRequestScreen(
            propertyId: 'test-property-id',
            propertyTitle: 'Test Property',
            propertyAddress: 'Test Address, Santo Domingo',
          ),
        ),
      );
    }

    testWidgets('should display property information', (
      WidgetTester tester,
    ) async {
      await tester.pumpWidget(createTestWidget());

      expect(find.text('Test Property'), findsOneWidget);
      expect(find.text('Test Address, Santo Domingo'), findsOneWidget);
      expect(find.text('Solicitar Tour'), findsAtLeastOneWidget);
    });

    testWidgets('should display tour type options', (
      WidgetTester tester,
    ) async {
      await tester.pumpWidget(createTestWidget());

      expect(find.text('Tipo de Tour'), findsOneWidget);
      expect(find.text('Presencial'), findsOneWidget);
      expect(find.text('Virtual'), findsOneWidget);
    });

    testWidgets('should display date and time selection fields', (
      WidgetTester tester,
    ) async {
      await tester.pumpWidget(createTestWidget());

      expect(find.text('Fecha'), findsOneWidget);
      expect(find.text('Hora'), findsOneWidget);
      expect(find.text('Seleccionar fecha'), findsOneWidget);
      expect(find.text('Seleccionar hora'), findsOneWidget);
    });

    testWidgets('should display duration dropdown', (
      WidgetTester tester,
    ) async {
      await tester.pumpWidget(createTestWidget());

      expect(find.text('Duración'), findsOneWidget);
      expect(find.text('1 hora'), findsOneWidget);
    });

    testWidgets('should display contact information fields', (
      WidgetTester tester,
    ) async {
      await tester.pumpWidget(createTestWidget());

      expect(find.text('Información de Contacto'), findsOneWidget);
      expect(find.byType(TextField), findsAtLeast(2)); // Phone and email fields
    });

    testWidgets('should display notes field', (WidgetTester tester) async {
      await tester.pumpWidget(createTestWidget());

      expect(find.text('Notas (opcional)'), findsOneWidget);
      expect(
        find.text('Información adicional sobre el tour...'),
        findsOneWidget,
      );
    });

    testWidgets('should allow selecting tour type', (
      WidgetTester tester,
    ) async {
      await tester.pumpWidget(createTestWidget());

      // Initially presencial should be selected
      final presencialRadio = find.byWidgetPredicate(
        (widget) =>
            widget is RadioListTile<String> && widget.value == 'presencial',
      );
      final virtualRadio = find.byWidgetPredicate(
        (widget) =>
            widget is RadioListTile<String> && widget.value == 'virtual',
      );

      expect(presencialRadio, findsOneWidget);
      expect(virtualRadio, findsOneWidget);

      // Tap virtual tour option
      await tester.tap(virtualRadio);
      await tester.pump();

      // Verify virtual tour is now selected
      final virtualRadioWidget = tester.widget<RadioListTile<String>>(
        virtualRadio,
      );
      expect(virtualRadioWidget.groupValue, equals('virtual'));
    });

    testWidgets('should open date picker when date field is tapped', (
      WidgetTester tester,
    ) async {
      await tester.pumpWidget(createTestWidget());

      final dateField = find.text('Seleccionar fecha');
      await tester.tap(dateField);
      await tester.pumpAndSettle();

      // Should show date picker dialog
      expect(find.byType(DatePickerDialog), findsOneWidget);
    });

    testWidgets('should open time picker when time field is tapped', (
      WidgetTester tester,
    ) async {
      await tester.pumpWidget(createTestWidget());

      final timeField = find.text('Seleccionar hora');
      await tester.tap(timeField);
      await tester.pumpAndSettle();

      // Should show time picker dialog
      expect(find.byType(TimePickerDialog), findsOneWidget);
    });

    testWidgets('should show error when submitting without date/time', (
      WidgetTester tester,
    ) async {
      await tester.pumpWidget(createTestWidget());

      // Fill required fields except date/time
      final phoneField = find.byType(TextField).first;
      await tester.enterText(phoneField, '8091234567');

      final submitButton = find.text('Solicitar Tour');
      await tester.tap(submitButton);
      await tester.pump();

      expect(find.text('Por favor selecciona fecha y hora'), findsOneWidget);
    });

    testWidgets('should call requestTour when form is valid', (
      WidgetTester tester,
    ) async {
      // Setup mock to return successful response
      when(
        () => mockTourProvider.requestTour(
          propertyId: any(named: 'propertyId'),
          tourType: any(named: 'tourType'),
          scheduledAt: any(named: 'scheduledAt'),
          durationMinutes: any(named: 'durationMinutes'),
          requesterNotes: any(named: 'requesterNotes'),
          requesterPhone: any(named: 'requesterPhone'),
          requesterEmail: any(named: 'requesterEmail'),
        ),
      ).thenAnswer((_) async {});

      await tester.pumpWidget(createTestWidget());

      // Select date
      final dateField = find.text('Seleccionar fecha');
      await tester.tap(dateField);
      await tester.pumpAndSettle();

      // Select tomorrow's date
      final tomorrow = DateTime.now().add(const Duration(days: 1));
      await tester.tap(find.text(tomorrow.day.toString()));
      await tester.tap(find.text('OK'));
      await tester.pumpAndSettle();

      // Select time
      final timeField = find.text('Seleccionar hora');
      await tester.tap(timeField);
      await tester.pumpAndSettle();
      await tester.tap(find.text('OK'));
      await tester.pumpAndSettle();

      // Fill contact info
      final textFields = find.byType(TextField);
      await tester.enterText(textFields.at(0), '8091234567'); // Phone
      await tester.enterText(textFields.at(1), 'test@example.com'); // Email

      // Submit form
      final submitButton = find.text('Solicitar Tour');
      await tester.tap(submitButton);
      await tester.pump();

      // Verify requestTour was called
      verify(
        () => mockTourProvider.requestTour(
          propertyId: 'test-property-id',
          tourType: 'presencial',
          scheduledAt: any(named: 'scheduledAt'),
          durationMinutes: 60,
          requesterNotes: '',
          requesterPhone: '8091234567',
          requesterEmail: 'test@example.com',
        ),
      ).called(1);
    });

    testWidgets('should show loading state when submitting', (
      WidgetTester tester,
    ) async {
      when(() => mockTourProvider.isLoading).thenReturn(true);

      await tester.pumpWidget(createTestWidget());

      final submitButton = find.byType(ElevatedButton);
      final buttonWidget = tester.widget<ElevatedButton>(submitButton);

      expect(buttonWidget.onPressed, isNull); // Button should be disabled
      expect(find.byType(CircularProgressIndicator), findsOneWidget);
    });

    testWidgets('should show error message when request fails', (
      WidgetTester tester,
    ) async {
      when(
        () => mockTourProvider.requestTour(
          propertyId: any(named: 'propertyId'),
          tourType: any(named: 'tourType'),
          scheduledAt: any(named: 'scheduledAt'),
          durationMinutes: any(named: 'durationMinutes'),
          requesterNotes: any(named: 'requesterNotes'),
          requesterPhone: any(named: 'requesterPhone'),
          requesterEmail: any(named: 'requesterEmail'),
        ),
      ).thenThrow(Exception('Network error'));

      await tester.pumpWidget(createTestWidget());

      // Fill form with valid data
      final dateField = find.text('Seleccionar fecha');
      await tester.tap(dateField);
      await tester.pumpAndSettle();

      final tomorrow = DateTime.now().add(const Duration(days: 1));
      await tester.tap(find.text(tomorrow.day.toString()));
      await tester.tap(find.text('OK'));
      await tester.pumpAndSettle();

      final timeField = find.text('Seleccionar hora');
      await tester.tap(timeField);
      await tester.pumpAndSettle();
      await tester.tap(find.text('OK'));
      await tester.pumpAndSettle();

      final textFields = find.byType(TextField);
      await tester.enterText(textFields.at(0), '8091234567');
      await tester.enterText(textFields.at(1), 'test@example.com');

      // Submit form
      final submitButton = find.text('Solicitar Tour');
      await tester.tap(submitButton);
      await tester.pump();

      // Should show error message
      expect(find.text('Error: Exception: Network error'), findsOneWidget);
    });

    testWidgets('should allow changing duration', (WidgetTester tester) async {
      await tester.pumpWidget(createTestWidget());

      final durationDropdown = find.byType(DropdownButtonFormField<int>);
      await tester.tap(durationDropdown);
      await tester.pumpAndSettle();

      // Select 2 hours option
      await tester.tap(find.text('2 horas'));
      await tester.pumpAndSettle();

      // Verify selection
      expect(find.text('2 horas'), findsOneWidget);
    });
  });
}
