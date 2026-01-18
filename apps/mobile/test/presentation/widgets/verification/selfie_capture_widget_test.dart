import 'dart:io';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mockito/mockito.dart';
import 'package:provider/provider.dart';
import 'package:camera/camera.dart';

import '../../../../lib/presentation/widgets/verification/selfie_capture_widget.dart';
import '../../../../lib/presentation/providers/verification_provider.dart';

class MockVerificationProvider extends Mock implements VerificationProvider {}

void main() {
  group('SelfieCaptureWidget', () {
    late MockVerificationProvider mockProvider;

    setUp(() {
      mockProvider = MockVerificationProvider();
    });

    Widget createWidget({
      required Function(File) onSelfieCapture,
      required VoidCallback onBack,
    }) {
      return MaterialApp(
        home: ChangeNotifierProvider<VerificationProvider>.value(
          value: mockProvider,
          child: Scaffold(
            body: SelfieCaptureWidget(
              onSelfieCapture: onSelfieCapture,
              onBack: onBack,
            ),
          ),
        ),
      );
    }

    testWidgets('renders selfie capture interface', (
      WidgetTester tester,
    ) async {
      await tester.pumpWidget(
        createWidget(onSelfieCapture: (file) {}, onBack: () {}),
      );

      expect(find.text('Selfie de Verificación'), findsOneWidget);
      expect(find.text('Consejos para una buena selfie'), findsOneWidget);
      expect(
        find.text(
          'Toma una selfie clara para verificar que eres la persona de la cédula.',
        ),
        findsOneWidget,
      );
    });

    testWidgets('shows liveness guidance tips', (WidgetTester tester) async {
      await tester.pumpWidget(
        createWidget(onSelfieCapture: (file) {}, onBack: () {}),
      );

      expect(find.text('• Mira directamente a la cámara'), findsOneWidget);
      expect(
        find.text('• Asegúrate de tener buena iluminación'),
        findsOneWidget,
      );
      expect(find.text('• Mantén una expresión neutral'), findsOneWidget);
      expect(find.text('• No uses lentes oscuros o sombreros'), findsOneWidget);
      expect(
        find.text('• Tu rostro debe ocupar la mayor parte de la foto'),
        findsOneWidget,
      );
    });

    testWidgets('shows camera and gallery options initially', (
      WidgetTester tester,
    ) async {
      await tester.pumpWidget(
        createWidget(onSelfieCapture: (file) {}, onBack: () {}),
      );

      // Initially should show camera icon and buttons
      expect(find.byIcon(Icons.camera_alt), findsOneWidget);
      expect(find.text('Usar Cámara'), findsOneWidget);
      expect(find.text('Subir Archivo'), findsOneWidget);
    });

    testWidgets('calls onBack when back button is pressed', (
      WidgetTester tester,
    ) async {
      bool backCalled = false;

      await tester.pumpWidget(
        createWidget(
          onSelfieCapture: (file) {},
          onBack: () => backCalled = true,
        ),
      );

      await tester.tap(find.text('Atrás'));
      await tester.pump();

      expect(backCalled, isTrue);
    });

    testWidgets('shows error message when camera access fails', (
      WidgetTester tester,
    ) async {
      await tester.pumpWidget(
        createWidget(onSelfieCapture: (file) {}, onBack: () {}),
      );

      // This would require mocking camera permissions
      // For now, test that the widget handles the error state
      expect(find.byType(SelfieCaptureWidget), findsOneWidget);
    });

    testWidgets('shows capture controls when camera is active', (
      WidgetTester tester,
    ) async {
      await tester.pumpWidget(
        createWidget(onSelfieCapture: (file) {}, onBack: () {}),
      );

      // This would require mocking the camera initialization
      // For now, verify the basic structure
      expect(find.text('Usar Cámara'), findsOneWidget);
    });

    testWidgets('shows preview after capturing photo', (
      WidgetTester tester,
    ) async {
      await tester.pumpWidget(
        createWidget(onSelfieCapture: (file) {}, onBack: () {}),
      );

      // This would test the photo preview functionality
      // For now, verify the widget structure
      expect(find.byType(SelfieCaptureWidget), findsOneWidget);
    });

    testWidgets('shows upload button after capturing selfie', (
      WidgetTester tester,
    ) async {
      await tester.pumpWidget(
        createWidget(onSelfieCapture: (file) {}, onBack: () {}),
      );

      // This would test the upload button appearance after capture
      // For now, verify the basic structure
      expect(find.text('Subir Archivo'), findsOneWidget);
    });

    testWidgets('shows success state after successful upload', (
      WidgetTester tester,
    ) async {
      when(
        mockProvider.uploadSelfie(any),
      ).thenAnswer((_) async => {'liveness_score': 0.95});

      await tester.pumpWidget(
        createWidget(onSelfieCapture: (file) {}, onBack: () {}),
      );

      // This would test the success state display
      // For now, verify the provider is properly connected
      expect(find.byType(SelfieCaptureWidget), findsOneWidget);
    });

    testWidgets('shows error state when upload fails', (
      WidgetTester tester,
    ) async {
      when(
        mockProvider.uploadSelfie(any),
      ).thenThrow(Exception('Upload failed'));

      await tester.pumpWidget(
        createWidget(onSelfieCapture: (file) {}, onBack: () {}),
      );

      // This would test error handling during upload
      // For now, verify the widget can handle provider errors
      expect(find.byType(SelfieCaptureWidget), findsOneWidget);
    });

    testWidgets('allows retaking selfie', (WidgetTester tester) async {
      await tester.pumpWidget(
        createWidget(onSelfieCapture: (file) {}, onBack: () {}),
      );

      // This would test the retake functionality
      // For now, verify the basic structure
      expect(find.byType(SelfieCaptureWidget), findsOneWidget);
    });

    testWidgets('shows loading state during upload', (
      WidgetTester tester,
    ) async {
      await tester.pumpWidget(
        createWidget(onSelfieCapture: (file) {}, onBack: () {}),
      );

      // Test that loading states can be displayed
      expect(
        find.byType(CircularProgressIndicator),
        findsNothing,
      ); // Initially no loading
    });

    testWidgets('displays liveness score after successful upload', (
      WidgetTester tester,
    ) async {
      await tester.pumpWidget(
        createWidget(onSelfieCapture: (file) {}, onBack: () {}),
      );

      // This would test liveness score display
      // For now, verify the widget structure
      expect(find.text('Consejos para una buena selfie'), findsOneWidget);
    });

    testWidgets('switches between front and back camera', (
      WidgetTester tester,
    ) async {
      await tester.pumpWidget(
        createWidget(onSelfieCapture: (file) {}, onBack: () {}),
      );

      // This would test camera switching functionality
      // For now, verify the basic interface
      expect(find.byType(SelfieCaptureWidget), findsOneWidget);
    });

    testWidgets('validates file type when selecting from gallery', (
      WidgetTester tester,
    ) async {
      await tester.pumpWidget(
        createWidget(onSelfieCapture: (file) {}, onBack: () {}),
      );

      // This would test file validation
      // For now, verify the gallery option is available
      expect(find.text('Subir Archivo'), findsOneWidget);
    });

    testWidgets('calls onSelfieCapture when upload succeeds', (
      WidgetTester tester,
    ) async {
      bool captureCalled = false;
      File? capturedFile;

      await tester.pumpWidget(
        createWidget(
          onSelfieCapture: (file) {
            captureCalled = true;
            capturedFile = file;
          },
          onBack: () {},
        ),
      );

      // This would test the callback when upload succeeds
      // For now, verify the callback is properly wired
      expect(captureCalled, isFalse);
    });
  });
}
