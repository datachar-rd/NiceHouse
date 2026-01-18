import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:integration_test/integration_test.dart';
import 'package:mockito/mockito.dart';
import 'package:provider/provider.dart';
import 'package:http/http.dart' as http;

import 'package:nicehouse_mobile/main.dart' as app;
import 'package:nicehouse_mobile/presentation/providers/auth_provider.dart';
import 'package:nicehouse_mobile/presentation/providers/properties_provider.dart';
import 'package:nicehouse_mobile/presentation/providers/chat_provider.dart';
import 'package:nicehouse_mobile/presentation/providers/tour_provider.dart';
import 'package:nicehouse_mobile/presentation/providers/verification_provider.dart';
import 'package:nicehouse_mobile/presentation/providers/notification_preferences_provider.dart';
import 'package:nicehouse_mobile/data/services/api_service.dart';
import 'package:nicehouse_mobile/data/services/chat_service.dart';
import 'package:nicehouse_mobile/data/services/notification_service.dart';

// Mock classes
class MockApiService extends Mock implements ApiService {}

class MockChatService extends Mock implements ChatService {}

class MockNotificationService extends Mock implements NotificationService {}

class MockHttpClient extends Mock implements http.Client {}

void main() {
  IntegrationTestWidgetsFlutterBinding.ensureInitialized();

  group('E2E User Journey Integration Tests', () {
    late MockApiService mockApiService;
    late MockChatService mockChatService;
    late MockNotificationService mockNotificationService;

    setUp(() {
      mockApiService = MockApiService();
      mockChatService = MockChatService();
      mockNotificationService = MockNotificationService();
    });

    testWidgets('Complete property search to tour booking flow', (
      tester,
    ) async {
      // Mock API responses
      when(mockApiService.searchProperties(any)).thenAnswer(
        (_) async => {
          'properties': [
            {
              'id': 'prop-1',
              'title': 'Apartamento en Piantini',
              'price': 150000,
              'location': {'lat': 18.4861, 'lng': -69.9312},
              'images': ['image1.jpg'],
              'property_type': 'apartment',
              'bedrooms': 2,
              'bathrooms': 2,
              'owner_id': 'owner-1',
            },
          ],
          'total': 1,
        },
      );

      when(mockApiService.createConversation(any)).thenAnswer(
        (_) async => {
          'id': 'conv-1',
          'property_id': 'prop-1',
          'participant_1_id': 'user-1',
          'participant_2_id': 'owner-1',
        },
      );

      when(mockApiService.requestTour(any)).thenAnswer(
        (_) async => {
          'id': 'tour-1',
          'property_id': 'prop-1',
          'tour_type': 'presencial',
          'status': 'pending',
        },
      );

      // Launch app with mocked services
      await tester.pumpWidget(
        MultiProvider(
          providers: [
            ChangeNotifierProvider(create: (_) => AuthProvider(mockApiService)),
            ChangeNotifierProvider(
              create: (_) => PropertiesProvider(mockApiService),
            ),
            ChangeNotifierProvider(
              create: (_) => ChatProvider(mockChatService),
            ),
            ChangeNotifierProvider(create: (_) => TourProvider(mockApiService)),
          ],
          child: const app.MyApp(),
        ),
      );

      await tester.pumpAndSettle();

      // Step 1: Navigate to search screen
      final searchTab = find.byIcon(Icons.search);
      await tester.tap(searchTab);
      await tester.pumpAndSettle();

      // Step 2: Search for properties
      final searchField = find.byType(TextField).first;
      await tester.enterText(searchField, 'Piantini');
      await tester.testTextInput.receiveAction(TextInputAction.search);
      await tester.pumpAndSettle();

      // Verify property appears in results
      expect(find.text('Apartamento en Piantini'), findsOneWidget);
      expect(find.text('\$150,000'), findsOneWidget);

      // Step 3: Tap on property to view details
      final propertyCard = find.text('Apartamento en Piantini');
      await tester.tap(propertyCard);
      await tester.pumpAndSettle();

      // Verify property details screen
      expect(find.text('Detalles de la Propiedad'), findsOneWidget);
      expect(find.text('2 habitaciones'), findsOneWidget);
      expect(find.text('2 baños'), findsOneWidget);

      // Step 4: Contact property owner
      final contactButton = find.text('Contactar Propietario');
      await tester.tap(contactButton);
      await tester.pumpAndSettle();

      // Enter initial message
      final messageField = find.byType(TextField).last;
      await tester.enterText(
        messageField,
        'Estoy interesado en esta propiedad',
      );

      final sendButton = find.byIcon(Icons.send);
      await tester.tap(sendButton);
      await tester.pumpAndSettle();

      // Verify conversation was created
      verify(mockApiService.createConversation(any)).called(1);

      // Step 5: Schedule tour
      final scheduleButton = find.text('Programar Tour');
      await tester.tap(scheduleButton);
      await tester.pumpAndSettle();

      // Select tour type
      final tourTypeDropdown = find.byType(DropdownButton<String>);
      await tester.tap(tourTypeDropdown);
      await tester.pumpAndSettle();

      final presencialOption = find.text('Presencial').last;
      await tester.tap(presencialOption);
      await tester.pumpAndSettle();

      // Select date (tomorrow)
      final dateField = find.text('Seleccionar Fecha');
      await tester.tap(dateField);
      await tester.pumpAndSettle();

      // Tap on tomorrow's date (assuming it's available)
      final tomorrow = DateTime.now().add(const Duration(days: 1));
      final tomorrowButton = find.text(tomorrow.day.toString());
      await tester.tap(tomorrowButton.first);
      await tester.pumpAndSettle();

      final okButton = find.text('OK');
      await tester.tap(okButton);
      await tester.pumpAndSettle();

      // Select time
      final timeField = find.text('Seleccionar Hora');
      await tester.tap(timeField);
      await tester.pumpAndSettle();

      // Select 2:00 PM
      final timeOkButton = find.text('OK');
      await tester.tap(timeOkButton);
      await tester.pumpAndSettle();

      // Submit tour request
      final submitTourButton = find.text('Solicitar Tour');
      await tester.tap(submitTourButton);
      await tester.pumpAndSettle();

      // Verify tour was requested
      verify(mockApiService.requestTour(any)).called(1);

      // Verify success message
      expect(find.text('Tour solicitado exitosamente'), findsOneWidget);
    });

    testWidgets('Real-time chat integration test', (tester) async {
      // Mock WebSocket connection
      when(mockChatService.connect()).thenAnswer((_) async => true);
      when(mockChatService.joinConversation(any)).thenAnswer((_) async => {});
      when(mockChatService.sendMessage(any, any)).thenAnswer(
        (_) async => {
          'id': 'msg-1',
          'content': 'Test message',
          'sender_id': 'user-1',
          'created_at': DateTime.now().toIso8601String(),
        },
      );

      // Mock conversation data
      when(mockApiService.getConversations()).thenAnswer(
        (_) async => {
          'conversations': [
            {
              'id': 'conv-1',
              'property_id': 'prop-1',
              'participant_1_id': 'user-1',
              'participant_2_id': 'owner-1',
              'last_message_at': DateTime.now().toIso8601String(),
              'unread_count': 1,
            },
          ],
        },
      );

      when(mockApiService.getMessages(any)).thenAnswer(
        (_) async => {
          'messages': [
            {
              'id': 'msg-1',
              'content': 'Hola, ¿está disponible la propiedad?',
              'sender_id': 'user-1',
              'created_at': DateTime.now().toIso8601String(),
            },
          ],
        },
      );

      await tester.pumpWidget(
        MultiProvider(
          providers: [
            ChangeNotifierProvider(create: (_) => AuthProvider(mockApiService)),
            ChangeNotifierProvider(
              create: (_) => ChatProvider(mockChatService),
            ),
          ],
          child: const app.MyApp(),
        ),
      );

      await tester.pumpAndSettle();

      // Navigate to chat screen
      final chatTab = find.byIcon(Icons.chat);
      await tester.tap(chatTab);
      await tester.pumpAndSettle();

      // Verify conversations list
      expect(find.text('Conversaciones'), findsOneWidget);

      // Tap on conversation
      final conversationTile = find.byType(ListTile).first;
      await tester.tap(conversationTile);
      await tester.pumpAndSettle();

      // Verify chat screen
      expect(find.text('Hola, ¿está disponible la propiedad?'), findsOneWidget);

      // Send a message
      final messageInput = find.byType(TextField);
      await tester.enterText(messageInput, 'Sí, me interesa mucho');

      final sendButton = find.byIcon(Icons.send);
      await tester.tap(sendButton);
      await tester.pumpAndSettle();

      // Verify message was sent
      verify(
        mockChatService.sendMessage('conv-1', 'Sí, me interesa mucho'),
      ).called(1);

      // Simulate receiving a message
      final chatProvider = tester
          .widget<ChangeNotifierProvider<ChatProvider>>(
            find.byType(ChangeNotifierProvider<ChatProvider>),
          )
          .create(null);

      chatProvider.onMessageReceived({
        'id': 'msg-2',
        'conversation_id': 'conv-1',
        'content': 'Perfecto, ¿cuándo te gustaría visitarla?',
        'sender_id': 'owner-1',
        'created_at': DateTime.now().toIso8601String(),
      });

      await tester.pumpAndSettle();

      // Verify received message appears
      expect(
        find.text('Perfecto, ¿cuándo te gustaría visitarla?'),
        findsOneWidget,
      );
    });

    testWidgets('Notification preferences integration test', (tester) async {
      // Mock notification preferences
      when(mockApiService.getNotificationPreferences()).thenAnswer(
        (_) async => {
          'push_enabled': true,
          'whatsapp_enabled': false,
          'notification_types': ['tour_confirmed', 'chat_message'],
        },
      );

      when(
        mockApiService.updateNotificationPreferences(any),
      ).thenAnswer((_) async => {'success': true});

      await tester.pumpWidget(
        MultiProvider(
          providers: [
            ChangeNotifierProvider(create: (_) => AuthProvider(mockApiService)),
            ChangeNotifierProvider(
              create: (_) => NotificationPreferencesProvider(mockApiService),
            ),
          ],
          child: const app.MyApp(),
        ),
      );

      await tester.pumpAndSettle();

      // Navigate to profile/settings
      final profileTab = find.byIcon(Icons.person);
      await tester.tap(profileTab);
      await tester.pumpAndSettle();

      // Navigate to notification preferences
      final notificationSettings = find.text('Preferencias de Notificaciones');
      await tester.tap(notificationSettings);
      await tester.pumpAndSettle();

      // Verify current settings
      expect(find.text('Notificaciones Push'), findsOneWidget);
      expect(find.text('Notificaciones WhatsApp'), findsOneWidget);

      // Toggle WhatsApp notifications
      final whatsappSwitch = find.byType(Switch).last;
      await tester.tap(whatsappSwitch);
      await tester.pumpAndSettle();

      // Enter WhatsApp number
      final phoneField = find.byType(TextField);
      await tester.enterText(phoneField, '+18091234567');

      // Save preferences
      final saveButton = find.text('Guardar');
      await tester.tap(saveButton);
      await tester.pumpAndSettle();

      // Verify API call was made
      verify(mockApiService.updateNotificationPreferences(any)).called(1);

      // Verify success message
      expect(find.text('Preferencias guardadas exitosamente'), findsOneWidget);
    });

    testWidgets('Verification workflow integration test', (tester) async {
      // Mock verification API calls
      when(
        mockApiService.startVerification(any),
      ).thenAnswer((_) async => {'id': 'verification-1', 'status': 'pending'});

      when(mockApiService.uploadDocument(any, any, any)).thenAnswer(
        (_) async => {
          'success': true,
          'url': 'https://s3.amazonaws.com/bucket/document.jpg',
        },
      );

      when(mockApiService.getVerificationStatus(any)).thenAnswer(
        (_) async => {
          'verification_status': 'processing',
          'extracted_data': {
            'document_number': '00112345678',
            'full_name': 'JUAN CARLOS RODRIGUEZ',
          },
        },
      );

      await tester.pumpWidget(
        MultiProvider(
          providers: [
            ChangeNotifierProvider(create: (_) => AuthProvider(mockApiService)),
            ChangeNotifierProvider(
              create: (_) => VerificationProvider(mockApiService),
            ),
          ],
          child: const app.MyApp(),
        ),
      );

      await tester.pumpAndSettle();

      // Navigate to verification screen
      final profileTab = find.byIcon(Icons.person);
      await tester.tap(profileTab);
      await tester.pumpAndSettle();

      final verificationOption = find.text('Verificar Identidad');
      await tester.tap(verificationOption);
      await tester.pumpAndSettle();

      // Start verification process
      final startButton = find.text('Iniciar Verificación');
      await tester.tap(startButton);
      await tester.pumpAndSettle();

      // Enter document number
      final documentField = find.byType(TextField);
      await tester.enterText(documentField, '00112345678');

      final continueButton = find.text('Continuar');
      await tester.tap(continueButton);
      await tester.pumpAndSettle();

      // Upload document front
      final uploadFrontButton = find.text('Subir Frente');
      await tester.tap(uploadFrontButton);
      await tester.pumpAndSettle();

      // Simulate camera/gallery selection
      final cameraOption = find.text('Cámara');
      await tester.tap(cameraOption);
      await tester.pumpAndSettle();

      // Verify upload was called
      verify(mockApiService.uploadDocument(any, any, 'front')).called(1);

      // Upload document back
      final uploadBackButton = find.text('Subir Reverso');
      await tester.tap(uploadBackButton);
      await tester.pumpAndSettle();

      await tester.tap(cameraOption);
      await tester.pumpAndSettle();

      // Upload selfie
      final uploadSelfieButton = find.text('Subir Selfie');
      await tester.tap(uploadSelfieButton);
      await tester.pumpAndSettle();

      await tester.tap(cameraOption);
      await tester.pumpAndSettle();

      // Submit verification
      final submitButton = find.text('Enviar Verificación');
      await tester.tap(submitButton);
      await tester.pumpAndSettle();

      // Verify success message
      expect(find.text('Verificación enviada exitosamente'), findsOneWidget);
      expect(
        find.text('Tu verificación está siendo procesada'),
        findsOneWidget,
      );

      // Verify all API calls were made
      verify(mockApiService.startVerification(any)).called(1);
      verify(
        mockApiService.uploadDocument(any, any, any),
      ).called(3); // front, back, selfie
    });

    testWidgets('Map integration with property search test', (tester) async {
      // Mock location service
      when(mockApiService.searchProperties(any)).thenAnswer(
        (_) async => {
          'properties': [
            {
              'id': 'prop-1',
              'title': 'Apartamento en Piantini',
              'price': 150000,
              'location': {'lat': 18.4861, 'lng': -69.9312},
              'images': ['image1.jpg'],
              'property_type': 'apartment',
            },
            {
              'id': 'prop-2',
              'title': 'Casa en Bella Vista',
              'price': 250000,
              'location': {'lat': 18.4661, 'lng': -69.9412},
              'images': ['image2.jpg'],
              'property_type': 'house',
            },
          ],
          'total': 2,
        },
      );

      await tester.pumpWidget(
        MultiProvider(
          providers: [
            ChangeNotifierProvider(create: (_) => AuthProvider(mockApiService)),
            ChangeNotifierProvider(
              create: (_) => PropertiesProvider(mockApiService),
            ),
          ],
          child: const app.MyApp(),
        ),
      );

      await tester.pumpAndSettle();

      // Navigate to map screen
      final mapTab = find.byIcon(Icons.map);
      await tester.tap(mapTab);
      await tester.pumpAndSettle();

      // Verify map is displayed
      expect(find.text('Mapa de Propiedades'), findsOneWidget);

      // Wait for properties to load on map
      await tester.pumpAndSettle(const Duration(seconds: 2));

      // Verify property markers are displayed
      expect(find.text('Apartamento en Piantini'), findsOneWidget);
      expect(find.text('Casa en Bella Vista'), findsOneWidget);

      // Tap on a property marker
      final propertyMarker = find.text('Apartamento en Piantini');
      await tester.tap(propertyMarker);
      await tester.pumpAndSettle();

      // Verify property popup/details
      expect(find.text('\$150,000'), findsOneWidget);
      expect(find.text('Ver Detalles'), findsOneWidget);

      // Test map controls
      final zoomInButton = find.byIcon(Icons.zoom_in);
      await tester.tap(zoomInButton);
      await tester.pumpAndSettle();

      final zoomOutButton = find.byIcon(Icons.zoom_out);
      await tester.tap(zoomOutButton);
      await tester.pumpAndSettle();

      // Test search on map
      final searchButton = find.byIcon(Icons.search);
      await tester.tap(searchButton);
      await tester.pumpAndSettle();

      final searchField = find.byType(TextField);
      await tester.enterText(searchField, 'Piantini');
      await tester.testTextInput.receiveAction(TextInputAction.search);
      await tester.pumpAndSettle();

      // Verify search results update map
      verify(mockApiService.searchProperties(any)).called(greaterThan(1));
    });

    testWidgets('Performance test with large dataset', (tester) async {
      // Create large property dataset
      final largePropertyList = List.generate(
        100,
        (index) => {
          'id': 'prop-$index',
          'title': 'Propiedad $index',
          'price': 100000 + (index * 1000),
          'location': {
            'lat': 18.4861 + (index * 0.001),
            'lng': -69.9312 + (index * 0.001),
          },
          'images': ['image$index.jpg'],
          'property_type': 'apartment',
        },
      );

      when(mockApiService.searchProperties(any)).thenAnswer(
        (_) async => {'properties': largePropertyList, 'total': 100},
      );

      final stopwatch = Stopwatch()..start();

      await tester.pumpWidget(
        MultiProvider(
          providers: [
            ChangeNotifierProvider(create: (_) => AuthProvider(mockApiService)),
            ChangeNotifierProvider(
              create: (_) => PropertiesProvider(mockApiService),
            ),
          ],
          child: const app.MyApp(),
        ),
      );

      await tester.pumpAndSettle();

      // Navigate to search
      final searchTab = find.byIcon(Icons.search);
      await tester.tap(searchTab);
      await tester.pumpAndSettle();

      // Perform search
      final searchField = find.byType(TextField).first;
      await tester.enterText(searchField, 'Propiedad');
      await tester.testTextInput.receiveAction(TextInputAction.search);
      await tester.pumpAndSettle();

      stopwatch.stop();

      // Verify performance (should complete within 3 seconds)
      expect(stopwatch.elapsedMilliseconds, lessThan(3000));

      // Verify first few properties are displayed
      expect(find.text('Propiedad 0'), findsOneWidget);
      expect(find.text('Propiedad 1'), findsOneWidget);

      // Test scrolling performance
      final listView = find.byType(ListView);
      await tester.fling(listView, const Offset(0, -500), 1000);
      await tester.pumpAndSettle();

      // Verify scrolling worked and more properties are visible
      expect(find.text('Propiedad 5'), findsOneWidget);
    });
  });

  group('Error Handling Integration Tests', () {
    testWidgets('Handles network errors gracefully', (tester) async {
      final mockApiService = MockApiService();

      // Mock network error
      when(
        mockApiService.searchProperties(any),
      ).thenThrow(Exception('Network error'));

      await tester.pumpWidget(
        MultiProvider(
          providers: [
            ChangeNotifierProvider(create: (_) => AuthProvider(mockApiService)),
            ChangeNotifierProvider(
              create: (_) => PropertiesProvider(mockApiService),
            ),
          ],
          child: const app.MyApp(),
        ),
      );

      await tester.pumpAndSettle();

      // Navigate to search
      final searchTab = find.byIcon(Icons.search);
      await tester.tap(searchTab);
      await tester.pumpAndSettle();

      // Perform search that will fail
      final searchField = find.byType(TextField).first;
      await tester.enterText(searchField, 'test');
      await tester.testTextInput.receiveAction(TextInputAction.search);
      await tester.pumpAndSettle();

      // Verify error message is displayed
      expect(find.text('Error de conexión'), findsOneWidget);
      expect(find.text('Reintentar'), findsOneWidget);

      // Test retry functionality
      final retryButton = find.text('Reintentar');
      await tester.tap(retryButton);
      await tester.pumpAndSettle();

      // Verify retry was attempted
      verify(mockApiService.searchProperties(any)).called(2);
    });

    testWidgets('Handles authentication errors', (tester) async {
      final mockApiService = MockApiService();

      // Mock authentication error
      when(
        mockApiService.searchProperties(any),
      ).thenThrow(Exception('Unauthorized'));

      await tester.pumpWidget(
        MultiProvider(
          providers: [
            ChangeNotifierProvider(create: (_) => AuthProvider(mockApiService)),
            ChangeNotifierProvider(
              create: (_) => PropertiesProvider(mockApiService),
            ),
          ],
          child: const app.MyApp(),
        ),
      );

      await tester.pumpAndSettle();

      // Perform action that requires authentication
      final searchTab = find.byIcon(Icons.search);
      await tester.tap(searchTab);
      await tester.pumpAndSettle();

      // Verify user is redirected to login
      expect(find.text('Iniciar Sesión'), findsOneWidget);
    });
  });
}
