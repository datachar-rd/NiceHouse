import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mocktail/mocktail.dart';
import 'package:provider/provider.dart';

import 'package:nicehouse_mobile/presentation/screens/tours/tour_management_screen.dart';
import 'package:nicehouse_mobile/presentation/providers/tour_provider.dart';
import 'package:nicehouse_mobile/data/models/tour.dart';

class MockTourProvider extends Mock implements TourProvider {}

void main() {
  group('TourManagementScreen', () {
    late MockTourProvider mockTourProvider;

    setUp(() {
      mockTourProvider = MockTourProvider();

      // Setup default mock behavior
      when(() => mockTourProvider.isLoading).thenReturn(false);
      when(() => mockTourProvider.error).thenReturn(null);
      when(() => mockTourProvider.pendingTours).thenReturn([]);
      when(() => mockTourProvider.confirmedTours).thenReturn([]);
      when(() => mockTourProvider.completedTours).thenReturn([]);
      when(() => mockTourProvider.cancelledTours).thenReturn([]);
      when(() => mockTourProvider.loadOwnerTours()).thenAnswer((_) async {});
    });

    Widget createTestWidget() {
      return MaterialApp(
        home: ChangeNotifierProvider<TourProvider>.value(
          value: mockTourProvider,
          child: const TourManagementScreen(),
        ),
      );
    }

    testWidgets('should display app bar with title and tabs', (
      WidgetTester tester,
    ) async {
      await tester.pumpWidget(createTestWidget());

      expect(find.text('Gestión de Tours'), findsOneWidget);
      expect(find.text('Pendientes'), findsOneWidget);
      expect(find.text('Confirmados'), findsOneWidget);
      expect(find.text('Completados'), findsOneWidget);
      expect(find.text('Cancelados'), findsOneWidget);
    });

    testWidgets('should show loading indicator when loading', (
      WidgetTester tester,
    ) async {
      when(() => mockTourProvider.isLoading).thenReturn(true);

      await tester.pumpWidget(createTestWidget());

      expect(find.byType(CircularProgressIndicator), findsOneWidget);
    });

    testWidgets('should show empty state when no tours', (
      WidgetTester tester,
    ) async {
      await tester.pumpWidget(createTestWidget());

      expect(find.text('No hay tours en esta categoría'), findsOneWidget);
      expect(find.byIcon(Icons.event_busy), findsOneWidget);
    });

    testWidgets('should display pending tours with correct actions', (
      WidgetTester tester,
    ) async {
      final pendingTour = Tour(
        id: 'tour-1',
        propertyId: 'property-1',
        requesterId: 'requester-1',
        ownerId: 'owner-1',
        tourType: TourType.presencial,
        status: TourStatus.pending,
        scheduledAt: DateTime.now().add(const Duration(days: 1)),
        durationMinutes: 60,
        createdAt: DateTime.now(),
        updatedAt: DateTime.now(),
        propertyTitle: 'Test Property',
        propertyAddress: 'Test Address',
        requesterName: 'Test Requester',
      );

      when(() => mockTourProvider.pendingTours).thenReturn([pendingTour]);

      await tester.pumpWidget(createTestWidget());

      // Should display tour information
      expect(find.text('Test Property'), findsOneWidget);
      expect(find.text('Test Address'), findsOneWidget);
      expect(find.text('Test Requester'), findsOneWidget);
      expect(find.text('Pendiente'), findsOneWidget);
      expect(find.text('Tour Presencial'), findsOneWidget);

      // Should display action buttons for pending tours
      expect(find.text('Confirmar'), findsOneWidget);
      expect(find.text('Cancelar'), findsOneWidget);
    });

    testWidgets('should display confirmed tours with correct actions', (
      WidgetTester tester,
    ) async {
      final confirmedTour = Tour(
        id: 'tour-2',
        propertyId: 'property-2',
        requesterId: 'requester-2',
        ownerId: 'owner-2',
        tourType: TourType.virtual,
        status: TourStatus.confirmed,
        scheduledAt: DateTime.now().add(const Duration(hours: 2)),
        durationMinutes: 90,
        createdAt: DateTime.now(),
        updatedAt: DateTime.now(),
        propertyTitle: 'Virtual Property',
        meetingLink: 'https://meet.example.com/room123',
      );

      when(() => mockTourProvider.confirmedTours).thenReturn([confirmedTour]);

      await tester.pumpWidget(createTestWidget());

      // Navigate to confirmed tours tab
      await tester.tap(find.text('Confirmados'));
      await tester.pumpAndSettle();

      // Should display tour information
      expect(find.text('Virtual Property'), findsOneWidget);
      expect(find.text('Confirmado'), findsOneWidget);
      expect(find.text('Tour Virtual'), findsOneWidget);
      expect(find.text('https://meet.example.com/room123'), findsOneWidget);

      // Should display action buttons for confirmed tours
      expect(find.text('Marcar Completado'), findsOneWidget);
      expect(find.text('Cancelar'), findsOneWidget);
    });

    testWidgets('should display completed tours with feedback button', (
      WidgetTester tester,
    ) async {
      final completedTour = Tour(
        id: 'tour-3',
        propertyId: 'property-3',
        requesterId: 'requester-3',
        ownerId: 'owner-3',
        tourType: TourType.presencial,
        status: TourStatus.completed,
        scheduledAt: DateTime.now().subtract(const Duration(days: 1)),
        durationMinutes: 60,
        createdAt: DateTime.now(),
        updatedAt: DateTime.now(),
        propertyTitle: 'Completed Property',
      );

      when(() => mockTourProvider.completedTours).thenReturn([completedTour]);

      await tester.pumpWidget(createTestWidget());

      // Navigate to completed tours tab
      await tester.tap(find.text('Completados'));
      await tester.pumpAndSettle();

      // Should display tour information
      expect(find.text('Completed Property'), findsOneWidget);
      expect(find.text('Completado'), findsOneWidget);

      // Should display feedback button
      expect(find.text('Ver Feedback'), findsOneWidget);
    });

    testWidgets('should call confirmTour when confirm button is tapped', (
      WidgetTester tester,
    ) async {
      final pendingTour = Tour(
        id: 'tour-1',
        propertyId: 'property-1',
        requesterId: 'requester-1',
        ownerId: 'owner-1',
        tourType: TourType.presencial,
        status: TourStatus.pending,
        scheduledAt: DateTime.now().add(const Duration(days: 1)),
        durationMinutes: 60,
        createdAt: DateTime.now(),
        updatedAt: DateTime.now(),
        propertyTitle: 'Test Property',
      );

      when(() => mockTourProvider.pendingTours).thenReturn([pendingTour]);
      when(
        () => mockTourProvider.confirmTour(any(), any()),
      ).thenAnswer((_) async {});

      await tester.pumpWidget(createTestWidget());

      // Tap confirm button
      await tester.tap(find.text('Confirmar'));
      await tester.pump();

      // Verify confirmTour was called
      verify(() => mockTourProvider.confirmTour('tour-1', {})).called(1);
    });

    testWidgets('should show cancel dialog when cancel button is tapped', (
      WidgetTester tester,
    ) async {
      final pendingTour = Tour(
        id: 'tour-1',
        propertyId: 'property-1',
        requesterId: 'requester-1',
        ownerId: 'owner-1',
        tourType: TourType.presencial,
        status: TourStatus.pending,
        scheduledAt: DateTime.now().add(const Duration(days: 1)),
        durationMinutes: 60,
        createdAt: DateTime.now(),
        updatedAt: DateTime.now(),
        propertyTitle: 'Test Property',
      );

      when(() => mockTourProvider.pendingTours).thenReturn([pendingTour]);

      await tester.pumpWidget(createTestWidget());

      // Tap cancel button
      await tester.tap(find.text('Cancelar'));
      await tester.pumpAndSettle();

      // Should show cancel dialog
      expect(find.text('Cancelar Tour'), findsOneWidget);
      expect(find.text('¿Por qué deseas cancelar este tour?'), findsOneWidget);
      expect(find.byType(TextField), findsOneWidget);
    });

    testWidgets('should call cancelTour when cancel is confirmed', (
      WidgetTester tester,
    ) async {
      final pendingTour = Tour(
        id: 'tour-1',
        propertyId: 'property-1',
        requesterId: 'requester-1',
        ownerId: 'owner-1',
        tourType: TourType.presencial,
        status: TourStatus.pending,
        scheduledAt: DateTime.now().add(const Duration(days: 1)),
        durationMinutes: 60,
        createdAt: DateTime.now(),
        updatedAt: DateTime.now(),
        propertyTitle: 'Test Property',
      );

      when(() => mockTourProvider.pendingTours).thenReturn([pendingTour]);
      when(
        () => mockTourProvider.cancelTour(any(), any()),
      ).thenAnswer((_) async {});

      await tester.pumpWidget(createTestWidget());

      // Tap cancel button
      await tester.tap(find.text('Cancelar'));
      await tester.pumpAndSettle();

      // Enter cancellation reason
      await tester.enterText(
        find.byType(TextField),
        'Test cancellation reason',
      );

      // Confirm cancellation
      await tester.tap(find.text('Confirmar'));
      await tester.pump();

      // Verify cancelTour was called
      verify(
        () => mockTourProvider.cancelTour('tour-1', 'Test cancellation reason'),
      ).called(1);
    });

    testWidgets('should call completeTour when complete button is tapped', (
      WidgetTester tester,
    ) async {
      final confirmedTour = Tour(
        id: 'tour-2',
        propertyId: 'property-2',
        requesterId: 'requester-2',
        ownerId: 'owner-2',
        tourType: TourType.presencial,
        status: TourStatus.confirmed,
        scheduledAt: DateTime.now().add(const Duration(hours: 2)),
        durationMinutes: 60,
        createdAt: DateTime.now(),
        updatedAt: DateTime.now(),
        propertyTitle: 'Test Property',
      );

      when(() => mockTourProvider.confirmedTours).thenReturn([confirmedTour]);
      when(() => mockTourProvider.completeTour(any())).thenAnswer((_) async {});

      await tester.pumpWidget(createTestWidget());

      // Navigate to confirmed tours tab
      await tester.tap(find.text('Confirmados'));
      await tester.pumpAndSettle();

      // Tap complete button
      await tester.tap(find.text('Marcar Completado'));
      await tester.pump();

      // Verify completeTour was called
      verify(() => mockTourProvider.completeTour('tour-2')).called(1);
    });

    testWidgets('should refresh tours when pull to refresh', (
      WidgetTester tester,
    ) async {
      await tester.pumpWidget(createTestWidget());

      // Perform pull to refresh
      await tester.fling(find.byType(ListView), const Offset(0, 300), 1000);
      await tester.pumpAndSettle();

      // Verify loadOwnerTours was called
      verify(
        () => mockTourProvider.loadOwnerTours(),
      ).called(2); // Once on init, once on refresh
    });

    testWidgets('should show success message when tour is confirmed', (
      WidgetTester tester,
    ) async {
      final pendingTour = Tour(
        id: 'tour-1',
        propertyId: 'property-1',
        requesterId: 'requester-1',
        ownerId: 'owner-1',
        tourType: TourType.presencial,
        status: TourStatus.pending,
        scheduledAt: DateTime.now().add(const Duration(days: 1)),
        durationMinutes: 60,
        createdAt: DateTime.now(),
        updatedAt: DateTime.now(),
        propertyTitle: 'Test Property',
      );

      when(() => mockTourProvider.pendingTours).thenReturn([pendingTour]);
      when(
        () => mockTourProvider.confirmTour(any(), any()),
      ).thenAnswer((_) async {});

      await tester.pumpWidget(createTestWidget());

      // Tap confirm button
      await tester.tap(find.text('Confirmar'));
      await tester.pumpAndSettle();

      // Should show success message
      expect(find.text('Tour confirmado exitosamente'), findsOneWidget);
    });

    testWidgets('should show error message when operation fails', (
      WidgetTester tester,
    ) async {
      final pendingTour = Tour(
        id: 'tour-1',
        propertyId: 'property-1',
        requesterId: 'requester-1',
        ownerId: 'owner-1',
        tourType: TourType.presencial,
        status: TourStatus.pending,
        scheduledAt: DateTime.now().add(const Duration(days: 1)),
        durationMinutes: 60,
        createdAt: DateTime.now(),
        updatedAt: DateTime.now(),
        propertyTitle: 'Test Property',
      );

      when(() => mockTourProvider.pendingTours).thenReturn([pendingTour]);
      when(
        () => mockTourProvider.confirmTour(any(), any()),
      ).thenThrow(Exception('Network error'));

      await tester.pumpWidget(createTestWidget());

      // Tap confirm button
      await tester.tap(find.text('Confirmar'));
      await tester.pumpAndSettle();

      // Should show error message
      expect(find.text('Error: Exception: Network error'), findsOneWidget);
    });
  });
}
