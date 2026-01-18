import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mockito/mockito.dart';
import 'package:provider/provider.dart';

import 'package:nicehouse_app/presentation/screens/notifications/notification_preferences_screen.dart';
import 'package:nicehouse_app/presentation/providers/notification_preferences_provider.dart';
import 'package:nicehouse_app/data/models/notification_preferences.dart';

class MockNotificationPreferencesProvider extends Mock
    implements NotificationPreferencesProvider {}

void main() {
  group('NotificationPreferencesScreen', () {
    late MockNotificationPreferencesProvider mockProvider;

    setUp(() {
      mockProvider = MockNotificationPreferencesProvider();
    });

    Widget createTestWidget() {
      return MaterialApp(
        home: ChangeNotifierProvider<NotificationPreferencesProvider>.value(
          value: mockProvider,
          child: const NotificationPreferencesScreen(),
        ),
      );
    }

    testWidgets('displays loading state initially', (
      WidgetTester tester,
    ) async {
      when(mockProvider.isLoading).thenReturn(true);
      when(
        mockProvider.preferences,
      ).thenReturn(const NotificationPreferences());
      when(mockProvider.hasChanges).thenReturn(false);
      when(mockProvider.isSaving).thenReturn(false);

      await tester.pumpWidget(createTestWidget());

      expect(find.text('Cargando preferencias...'), findsOneWidget);
      expect(find.byType(CircularProgressIndicator), findsOneWidget);
    });

    testWidgets('displays notification preferences form when loaded', (
      WidgetTester tester,
    ) async {
      when(mockProvider.isLoading).thenReturn(false);
      when(
        mockProvider.preferences,
      ).thenReturn(const NotificationPreferences());
      when(mockProvider.hasChanges).thenReturn(false);
      when(mockProvider.isSaving).thenReturn(false);

      await tester.pumpWidget(createTestWidget());

      expect(find.text('Configuración de Notificaciones'), findsOneWidget);
      expect(find.text('Canales de Notificación'), findsOneWidget);
      expect(find.text('Tipos de Notificaciones'), findsOneWidget);
      expect(find.text('Horario de Silencio'), findsOneWidget);
      expect(find.text('Límites de Frecuencia'), findsOneWidget);
    });

    testWidgets('displays notification channel switches', (
      WidgetTester tester,
    ) async {
      when(mockProvider.isLoading).thenReturn(false);
      when(mockProvider.preferences).thenReturn(
        const NotificationPreferences(
          pushEnabled: true,
          emailEnabled: false,
          whatsappEnabled: true,
          inAppEnabled: true,
        ),
      );
      when(mockProvider.hasChanges).thenReturn(false);
      when(mockProvider.isSaving).thenReturn(false);

      await tester.pumpWidget(createTestWidget());

      expect(find.text('Notificaciones Push'), findsOneWidget);
      expect(find.text('Email'), findsOneWidget);
      expect(find.text('WhatsApp'), findsOneWidget);
      expect(find.text('En la App'), findsOneWidget);

      // Check switch states
      final pushSwitch = find.widgetWithText(Switch, 'Notificaciones Push');
      expect(pushSwitch, findsNothing); // Text is not directly on Switch widget

      // Find switches by their position in the widget tree
      final switches = find.byType(Switch);
      expect(switches, findsNWidgets(11)); // 4 channels + 7 categories
    });

    testWidgets('displays notification category switches', (
      WidgetTester tester,
    ) async {
      when(mockProvider.isLoading).thenReturn(false);
      when(mockProvider.preferences).thenReturn(
        const NotificationPreferences(
          propertyAlerts: true,
          tourReminders: false,
          chatMessages: true,
          verificationUpdates: true,
          priceChanges: false,
          systemUpdates: true,
          marketing: false,
        ),
      );
      when(mockProvider.hasChanges).thenReturn(false);
      when(mockProvider.isSaving).thenReturn(false);

      await tester.pumpWidget(createTestWidget());

      expect(find.text('Alertas de Propiedades'), findsOneWidget);
      expect(find.text('Recordatorios de Tours'), findsOneWidget);
      expect(find.text('Mensajes de Chat'), findsOneWidget);
      expect(find.text('Actualizaciones de Verificación'), findsOneWidget);
      expect(find.text('Cambios de Precio'), findsOneWidget);
      expect(find.text('Actualizaciones del Sistema'), findsOneWidget);
      expect(find.text('Marketing'), findsOneWidget);
    });

    testWidgets('shows WhatsApp warning when enabled', (
      WidgetTester tester,
    ) async {
      when(mockProvider.isLoading).thenReturn(false);
      when(
        mockProvider.preferences,
      ).thenReturn(const NotificationPreferences(whatsappEnabled: true));
      when(mockProvider.hasChanges).thenReturn(false);
      when(mockProvider.isSaving).thenReturn(false);

      await tester.pumpWidget(createTestWidget());

      expect(
        find.textContaining('Para recibir notificaciones por WhatsApp'),
        findsOneWidget,
      );
    });

    testWidgets('displays quiet hours configuration', (
      WidgetTester tester,
    ) async {
      when(mockProvider.isLoading).thenReturn(false);
      when(mockProvider.preferences).thenReturn(
        const NotificationPreferences(
          quietHoursStart: '22:00',
          quietHoursEnd: '08:00',
        ),
      );
      when(mockProvider.hasChanges).thenReturn(false);
      when(mockProvider.isSaving).thenReturn(false);

      await tester.pumpWidget(createTestWidget());

      expect(find.text('Hora de Inicio'), findsOneWidget);
      expect(find.text('Hora de Fin'), findsOneWidget);
      expect(find.text('Zona Horaria'), findsOneWidget);
    });

    testWidgets('shows quiet hours warning when configured', (
      WidgetTester tester,
    ) async {
      when(mockProvider.isLoading).thenReturn(false);
      when(mockProvider.preferences).thenReturn(
        const NotificationPreferences(
          quietHoursStart: '22:00',
          quietHoursEnd: '08:00',
        ),
      );
      when(mockProvider.hasChanges).thenReturn(false);
      when(mockProvider.isSaving).thenReturn(false);

      await tester.pumpWidget(createTestWidget());

      expect(
        find.textContaining('Durante el horario de silencio'),
        findsOneWidget,
      );
    });

    testWidgets('displays frequency limit fields', (WidgetTester tester) async {
      when(mockProvider.isLoading).thenReturn(false);
      when(mockProvider.preferences).thenReturn(
        const NotificationPreferences(
          maxDailyNotifications: 75,
          maxHourlyNotifications: 15,
        ),
      );
      when(mockProvider.hasChanges).thenReturn(false);
      when(mockProvider.isSaving).thenReturn(false);

      await tester.pumpWidget(createTestWidget());

      expect(find.text('Máximo por día'), findsOneWidget);
      expect(find.text('Máximo por hora'), findsOneWidget);
      expect(find.text('75'), findsOneWidget);
      expect(find.text('15'), findsOneWidget);
    });

    testWidgets('shows save button when there are changes', (
      WidgetTester tester,
    ) async {
      when(mockProvider.isLoading).thenReturn(false);
      when(
        mockProvider.preferences,
      ).thenReturn(const NotificationPreferences());
      when(mockProvider.hasChanges).thenReturn(true);
      when(mockProvider.isSaving).thenReturn(false);

      await tester.pumpWidget(createTestWidget());

      expect(find.text('Guardar Cambios'), findsOneWidget);
      expect(find.byType(ElevatedButton), findsOneWidget);
    });

    testWidgets('hides save button when no changes', (
      WidgetTester tester,
    ) async {
      when(mockProvider.isLoading).thenReturn(false);
      when(
        mockProvider.preferences,
      ).thenReturn(const NotificationPreferences());
      when(mockProvider.hasChanges).thenReturn(false);
      when(mockProvider.isSaving).thenReturn(false);

      await tester.pumpWidget(createTestWidget());

      expect(find.text('Guardar Cambios'), findsNothing);
    });

    testWidgets('shows saving state when saving', (WidgetTester tester) async {
      when(mockProvider.isLoading).thenReturn(false);
      when(
        mockProvider.preferences,
      ).thenReturn(const NotificationPreferences());
      when(mockProvider.hasChanges).thenReturn(true);
      when(mockProvider.isSaving).thenReturn(true);

      await tester.pumpWidget(createTestWidget());

      expect(find.text('Guardando...'), findsOneWidget);

      final saveButton = find.byType(ElevatedButton);
      expect(saveButton, findsOneWidget);

      final button = tester.widget<ElevatedButton>(saveButton);
      expect(button.onPressed, isNull); // Button should be disabled
    });

    testWidgets('calls updatePreference when switch is toggled', (
      WidgetTester tester,
    ) async {
      when(mockProvider.isLoading).thenReturn(false);
      when(
        mockProvider.preferences,
      ).thenReturn(const NotificationPreferences(pushEnabled: false));
      when(mockProvider.hasChanges).thenReturn(false);
      when(mockProvider.isSaving).thenReturn(false);

      await tester.pumpWidget(createTestWidget());

      // Find the first switch (should be push notifications)
      final switches = find.byType(Switch);
      expect(switches, findsNWidgets(11));

      // Tap the first switch
      await tester.tap(switches.first);
      await tester.pump();

      // Verify that updatePreference was called
      verify(mockProvider.updatePreference('pushEnabled', true)).called(1);
    });

    testWidgets('calls savePreferences when save button is tapped', (
      WidgetTester tester,
    ) async {
      when(mockProvider.isLoading).thenReturn(false);
      when(
        mockProvider.preferences,
      ).thenReturn(const NotificationPreferences());
      when(mockProvider.hasChanges).thenReturn(true);
      when(mockProvider.isSaving).thenReturn(false);
      when(mockProvider.savePreferences()).thenAnswer((_) async {});

      await tester.pumpWidget(createTestWidget());

      final saveButton = find.text('Guardar Cambios');
      expect(saveButton, findsOneWidget);

      await tester.tap(saveButton);
      await tester.pump();

      verify(mockProvider.savePreferences()).called(1);
    });

    testWidgets('shows success message after saving', (
      WidgetTester tester,
    ) async {
      when(mockProvider.isLoading).thenReturn(false);
      when(
        mockProvider.preferences,
      ).thenReturn(const NotificationPreferences());
      when(mockProvider.hasChanges).thenReturn(true);
      when(mockProvider.isSaving).thenReturn(false);
      when(mockProvider.savePreferences()).thenAnswer((_) async {});

      await tester.pumpWidget(createTestWidget());

      final saveButton = find.text('Guardar Cambios');
      await tester.tap(saveButton);
      await tester.pumpAndSettle();

      expect(find.text('Preferencias guardadas correctamente'), findsOneWidget);
    });

    testWidgets('shows error message when saving fails', (
      WidgetTester tester,
    ) async {
      when(mockProvider.isLoading).thenReturn(false);
      when(
        mockProvider.preferences,
      ).thenReturn(const NotificationPreferences());
      when(mockProvider.hasChanges).thenReturn(true);
      when(mockProvider.isSaving).thenReturn(false);
      when(mockProvider.savePreferences()).thenThrow(Exception('Save failed'));

      await tester.pumpWidget(createTestWidget());

      final saveButton = find.text('Guardar Cambios');
      await tester.tap(saveButton);
      await tester.pumpAndSettle();

      expect(find.text('Error al guardar preferencias'), findsOneWidget);
    });

    testWidgets('opens time picker when time selector is tapped', (
      WidgetTester tester,
    ) async {
      when(mockProvider.isLoading).thenReturn(false);
      when(
        mockProvider.preferences,
      ).thenReturn(const NotificationPreferences());
      when(mockProvider.hasChanges).thenReturn(false);
      when(mockProvider.isSaving).thenReturn(false);

      await tester.pumpWidget(createTestWidget());

      // Find the time selector for quiet hours start
      final timeSelector = find.text('Seleccionar').first;
      await tester.tap(timeSelector);
      await tester.pumpAndSettle();

      // Should open time picker dialog
      expect(find.byType(TimePickerDialog), findsOneWidget);
    });

    testWidgets('updates frequency limits when text field changes', (
      WidgetTester tester,
    ) async {
      when(mockProvider.isLoading).thenReturn(false);
      when(
        mockProvider.preferences,
      ).thenReturn(const NotificationPreferences(maxDailyNotifications: 50));
      when(mockProvider.hasChanges).thenReturn(false);
      when(mockProvider.isSaving).thenReturn(false);

      await tester.pumpWidget(createTestWidget());

      // Find the daily limit text field
      final dailyLimitField = find.widgetWithText(TextFormField, '50');
      expect(dailyLimitField, findsOneWidget);

      await tester.enterText(dailyLimitField, '75');
      await tester.pump();

      verify(
        mockProvider.updatePreference('maxDailyNotifications', 75),
      ).called(1);
    });

    testWidgets('calls loadPreferences on init', (WidgetTester tester) async {
      when(mockProvider.isLoading).thenReturn(false);
      when(
        mockProvider.preferences,
      ).thenReturn(const NotificationPreferences());
      when(mockProvider.hasChanges).thenReturn(false);
      when(mockProvider.isSaving).thenReturn(false);

      await tester.pumpWidget(createTestWidget());
      await tester.pump(); // Allow post-frame callback to execute

      verify(mockProvider.loadPreferences()).called(1);
    });

    testWidgets('shows optional badge for marketing category', (
      WidgetTester tester,
    ) async {
      when(mockProvider.isLoading).thenReturn(false);
      when(
        mockProvider.preferences,
      ).thenReturn(const NotificationPreferences());
      when(mockProvider.hasChanges).thenReturn(false);
      when(mockProvider.isSaving).thenReturn(false);

      await tester.pumpWidget(createTestWidget());

      expect(find.text('Marketing'), findsOneWidget);
      expect(find.text('Opcional'), findsOneWidget);
    });

    testWidgets('displays timezone dropdown', (WidgetTester tester) async {
      when(mockProvider.isLoading).thenReturn(false);
      when(mockProvider.preferences).thenReturn(
        const NotificationPreferences(timezone: 'America/Santo_Domingo'),
      );
      when(mockProvider.hasChanges).thenReturn(false);
      when(mockProvider.isSaving).thenReturn(false);

      await tester.pumpWidget(createTestWidget());

      expect(find.byType(DropdownButtonFormField<String>), findsOneWidget);
      expect(find.text('Santo Domingo (GMT-4)'), findsOneWidget);
    });
  });
}
