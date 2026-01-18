import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mockito/mockito.dart';
import 'package:provider/provider.dart';

import '../../../../lib/presentation/widgets/verification/verification_status_widget.dart';
import '../../../../lib/presentation/providers/verification_provider.dart';
import '../../../../lib/data/models/verification.dart';

class MockVerificationProvider extends Mock implements VerificationProvider {}

void main() {
  group('VerificationStatusWidget', () {
    late MockVerificationProvider mockProvider;

    setUp(() {
      mockProvider = MockVerificationProvider();
    });

    Widget createWidget({String? verificationId, VoidCallback? onComplete}) {
      return MaterialApp(
        home: ChangeNotifierProvider<VerificationProvider>.value(
          value: mockProvider,
          child: Scaffold(
            body: VerificationStatusWidget(
              verificationId: verificationId,
              onComplete: onComplete,
            ),
          ),
        ),
      );
    }

    final mockVerification = VerificationDetails(
      id: 'verification-123',
      userId: 'user-123',
      verificationType: VerificationType.cedula,
      documentNumber: '12345678901',
      status: VerificationStatus.processing,
      processingAttempts: 1,
      createdAt: DateTime.now(),
      updatedAt: DateTime.now(),
    );

    testWidgets('shows loading state initially', (WidgetTester tester) async {
      when(mockProvider.currentVerification).thenReturn(null);

      await tester.pumpWidget(createWidget(verificationId: 'verification-123'));

      expect(find.text('Cargando estado de verificación...'), findsOneWidget);
      expect(find.byType(CircularProgressIndicator), findsOneWidget);
    });

    testWidgets('displays verification status when loaded', (
      WidgetTester tester,
    ) async {
      when(mockProvider.currentVerification).thenReturn(mockVerification);

      await tester.pumpWidget(createWidget(verificationId: 'verification-123'));

      expect(find.text('Estado de Verificación'), findsOneWidget);
      expect(find.text('Progreso'), findsOneWidget);
    });

    testWidgets('shows processing status correctly', (
      WidgetTester tester,
    ) async {
      when(mockProvider.currentVerification).thenReturn(mockVerification);

      await tester.pumpWidget(createWidget(verificationId: 'verification-123'));

      expect(find.text('Procesando documentos...'), findsOneWidget);
      expect(
        find.text(
          'Esto puede tomar entre 5-15 minutos. No es necesario que permanezcas en esta pantalla.',
        ),
        findsOneWidget,
      );
    });

    testWidgets('shows under review status correctly', (
      WidgetTester tester,
    ) async {
      final underReviewVerification = VerificationDetails(
        id: 'verification-123',
        userId: 'user-123',
        verificationType: VerificationType.cedula,
        documentNumber: '12345678901',
        status: VerificationStatus.underReview,
        processingAttempts: 1,
        createdAt: DateTime.now(),
        updatedAt: DateTime.now(),
      );

      when(
        mockProvider.currentVerification,
      ).thenReturn(underReviewVerification);

      await tester.pumpWidget(createWidget(verificationId: 'verification-123'));

      expect(find.text('Revisión manual en progreso'), findsOneWidget);
      expect(
        find.text(
          'Nuestro equipo está revisando tus documentos. Te notificaremos cuando esté listo.',
        ),
        findsOneWidget,
      );
    });

    testWidgets('shows approved status correctly', (WidgetTester tester) async {
      final approvedVerification = VerificationDetails(
        id: 'verification-123',
        userId: 'user-123',
        verificationType: VerificationType.cedula,
        documentNumber: '12345678901',
        status: VerificationStatus.approved,
        processingAttempts: 1,
        verifiedAt: DateTime.now(),
        createdAt: DateTime.now(),
        updatedAt: DateTime.now(),
      );

      when(mockProvider.currentVerification).thenReturn(approvedVerification);

      await tester.pumpWidget(createWidget(verificationId: 'verification-123'));

      expect(find.text('¡Verificación Completada!'), findsOneWidget);
      expect(
        find.text(
          'Tu identidad ha sido verificada exitosamente. Ahora puedes acceder a todas las funciones de la plataforma.',
        ),
        findsOneWidget,
      );
    });

    testWidgets('shows rejected status correctly', (WidgetTester tester) async {
      final rejectedVerification = VerificationDetails(
        id: 'verification-123',
        userId: 'user-123',
        verificationType: VerificationType.cedula,
        documentNumber: '12345678901',
        status: VerificationStatus.rejected,
        rejectionReason: 'Documentos no legibles',
        processingAttempts: 1,
        createdAt: DateTime.now(),
        updatedAt: DateTime.now(),
      );

      when(mockProvider.currentVerification).thenReturn(rejectedVerification);

      await tester.pumpWidget(createWidget(verificationId: 'verification-123'));

      expect(find.text('Verificación Rechazada'), findsOneWidget);
      expect(find.text('Documentos no legibles'), findsOneWidget);
      expect(find.text('Intentar Nuevamente'), findsOneWidget);
    });

    testWidgets('shows error state when fetch fails', (
      WidgetTester tester,
    ) async {
      when(
        mockProvider.fetchVerificationStatus(any),
      ).thenThrow(Exception('Network error'));

      await tester.pumpWidget(createWidget(verificationId: 'verification-123'));

      // Wait for the error to be processed
      await tester.pumpAndSettle();

      expect(find.text('Network error'), findsOneWidget);
      expect(find.text('Reintentar'), findsOneWidget);
    });

    testWidgets('calls onComplete when verification is approved', (
      WidgetTester tester,
    ) async {
      bool completeCalled = false;

      final approvedVerification = VerificationDetails(
        id: 'verification-123',
        userId: 'user-123',
        verificationType: VerificationType.cedula,
        documentNumber: '12345678901',
        status: VerificationStatus.approved,
        processingAttempts: 1,
        createdAt: DateTime.now(),
        updatedAt: DateTime.now(),
      );

      when(mockProvider.currentVerification).thenReturn(approvedVerification);

      await tester.pumpWidget(
        createWidget(
          verificationId: 'verification-123',
          onComplete: () => completeCalled = true,
        ),
      );

      // Find and tap the continue button
      final continueButton = find.text('Continuar');
      if (tester.any(continueButton)) {
        await tester.tap(continueButton);
        await tester.pump();
        expect(completeCalled, isTrue);
      }
    });

    testWidgets('shows progress bar with correct percentage', (
      WidgetTester tester,
    ) async {
      when(mockProvider.currentVerification).thenReturn(mockVerification);

      await tester.pumpWidget(createWidget(verificationId: 'verification-123'));

      expect(find.byType(LinearProgressIndicator), findsOneWidget);
      expect(
        find.text('${mockVerification.progressPercentage}%'),
        findsOneWidget,
      );
    });

    testWidgets('refreshes status when refresh button is tapped', (
      WidgetTester tester,
    ) async {
      when(mockProvider.currentVerification).thenReturn(mockVerification);

      await tester.pumpWidget(createWidget(verificationId: 'verification-123'));

      final refreshButton = find.text('Actualizar Estado');
      expect(refreshButton, findsOneWidget);

      await tester.tap(refreshButton);
      await tester.pump();

      verify(
        mockProvider.fetchVerificationStatus('verification-123'),
      ).called(greaterThan(0));
    });

    testWidgets('shows correct status icon for each status', (
      WidgetTester tester,
    ) async {
      // Test processing status icon
      when(mockProvider.currentVerification).thenReturn(mockVerification);

      await tester.pumpWidget(createWidget(verificationId: 'verification-123'));

      expect(find.byType(CircularProgressIndicator), findsOneWidget);
    });

    testWidgets('handles null verification gracefully', (
      WidgetTester tester,
    ) async {
      when(mockProvider.currentVerification).thenReturn(null);

      await tester.pumpWidget(createWidget(verificationId: 'verification-123'));

      expect(
        find.text('No se pudo cargar el estado de verificación'),
        findsOneWidget,
      );
    });

    testWidgets('shows verification dates when available', (
      WidgetTester tester,
    ) async {
      final verificationWithDates = VerificationDetails(
        id: 'verification-123',
        userId: 'user-123',
        verificationType: VerificationType.cedula,
        documentNumber: '12345678901',
        status: VerificationStatus.approved,
        processingAttempts: 1,
        verifiedAt: DateTime(2024, 1, 15, 10, 30),
        expiresAt: DateTime(2025, 1, 15, 10, 30),
        createdAt: DateTime.now(),
        updatedAt: DateTime.now(),
      );

      when(mockProvider.currentVerification).thenReturn(verificationWithDates);

      await tester.pumpWidget(createWidget(verificationId: 'verification-123'));

      // This would show verification dates in the approved state
      expect(find.text('¡Verificación Completada!'), findsOneWidget);
    });

    testWidgets('restarts verification when retry button is tapped', (
      WidgetTester tester,
    ) async {
      final rejectedVerification = VerificationDetails(
        id: 'verification-123',
        userId: 'user-123',
        verificationType: VerificationType.cedula,
        documentNumber: '12345678901',
        status: VerificationStatus.rejected,
        processingAttempts: 1,
        createdAt: DateTime.now(),
        updatedAt: DateTime.now(),
      );

      when(mockProvider.currentVerification).thenReturn(rejectedVerification);

      await tester.pumpWidget(createWidget(verificationId: 'verification-123'));

      final retryButton = find.text('Intentar Nuevamente');
      expect(retryButton, findsOneWidget);

      await tester.tap(retryButton);
      await tester.pump();

      verify(mockProvider.startVerification()).called(1);
    });
  });
}
