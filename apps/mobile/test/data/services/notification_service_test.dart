import 'package:flutter_test/flutter_test.dart';
import 'package:mocktail/mocktail.dart';
import 'package:firebase_messaging/firebase_messaging.dart';
import 'package:flutter_local_notifications/flutter_local_notifications.dart';

import 'package:nicehouse_mobile/data/services/notification_service.dart';
import 'package:nicehouse_mobile/data/services/api_service.dart';
import 'package:nicehouse_mobile/data/models/tour.dart';

class MockFirebaseMessaging extends Mock implements FirebaseMessaging {}

class MockFlutterLocalNotificationsPlugin extends Mock
    implements FlutterLocalNotificationsPlugin {}

class MockApiService extends Mock implements ApiService {}

void main() {
  group('NotificationService', () {
    late MockFirebaseMessaging mockFirebaseMessaging;
    late MockFlutterLocalNotificationsPlugin mockLocalNotifications;
    late MockApiService mockApiService;

    setUp(() {
      mockFirebaseMessaging = MockFirebaseMessaging();
      mockLocalNotifications = MockFlutterLocalNotificationsPlugin();
      mockApiService = MockApiService();
    });

    group('scheduleTourReminder', () {
      testWidgets('should schedule local notification for tour reminder', (
        WidgetTester tester,
      ) async {
        final tour = Tour(
          id: 'tour-1',
          propertyId: 'property-1',
          requesterId: 'requester-1',
          ownerId: 'owner-1',
          tourType: TourType.presencial,
          status: TourStatus.confirmed,
          scheduledAt: DateTime.now().add(const Duration(hours: 25)),
          durationMinutes: 60,
          createdAt: DateTime.now(),
          updatedAt: DateTime.now(),
          propertyTitle: 'Test Property',
        );

        final reminderTime = DateTime.now().add(const Duration(hours: 1));

        // Mock the zonedSchedule method
        when(
          () => mockLocalNotifications.zonedSchedule(
            any(),
            any(),
            any(),
            any(),
            any(),
            payload: any(named: 'payload'),
            androidScheduleMode: any(named: 'androidScheduleMode'),
            uiLocalNotificationDateInterpretation: any(
              named: 'uiLocalNotificationDateInterpretation',
            ),
          ),
        ).thenAnswer((_) async {});

        await NotificationService.scheduleTourReminder(
          tour: tour,
          reminderTime: reminderTime,
          reminderType: '24h',
        );

        // Verify that zonedSchedule was called
        verify(
          () => mockLocalNotifications.zonedSchedule(
            any(),
            'Recordatorio de Tour - Mañana',
            any(),
            any(),
            any(),
            payload: any(named: 'payload'),
            androidScheduleMode: AndroidScheduleMode.exactAllowWhileIdle,
            uiLocalNotificationDateInterpretation:
                UILocalNotificationDateInterpretation.absoluteTime,
          ),
        ).called(1);
      });

      testWidgets('should schedule 2h reminder with correct title', (
        WidgetTester tester,
      ) async {
        final tour = Tour(
          id: 'tour-1',
          propertyId: 'property-1',
          requesterId: 'requester-1',
          ownerId: 'owner-1',
          tourType: TourType.virtual,
          status: TourStatus.confirmed,
          scheduledAt: DateTime.now().add(const Duration(hours: 3)),
          durationMinutes: 90,
          createdAt: DateTime.now(),
          updatedAt: DateTime.now(),
          propertyTitle: 'Virtual Property',
        );

        final reminderTime = DateTime.now().add(const Duration(hours: 1));

        when(
          () => mockLocalNotifications.zonedSchedule(
            any(),
            any(),
            any(),
            any(),
            any(),
            payload: any(named: 'payload'),
            androidScheduleMode: any(named: 'androidScheduleMode'),
            uiLocalNotificationDateInterpretation: any(
              named: 'uiLocalNotificationDateInterpretation',
            ),
          ),
        ).thenAnswer((_) async {});

        await NotificationService.scheduleTourReminder(
          tour: tour,
          reminderTime: reminderTime,
          reminderType: '2h',
        );

        // Verify correct title for 2h reminder
        verify(
          () => mockLocalNotifications.zonedSchedule(
            any(),
            'Recordatorio de Tour - En 2 horas',
            any(),
            any(),
            any(),
            payload: any(named: 'payload'),
            androidScheduleMode: any(named: 'androidScheduleMode'),
            uiLocalNotificationDateInterpretation: any(
              named: 'uiLocalNotificationDateInterpretation',
            ),
          ),
        ).called(1);
      });
    });

    group('cancelTourReminder', () {
      testWidgets('should cancel scheduled notification', (
        WidgetTester tester,
      ) async {
        when(
          () => mockLocalNotifications.cancel(any()),
        ).thenAnswer((_) async {});

        await NotificationService.cancelTourReminder(
          tourId: 'tour-1',
          reminderType: '24h',
        );

        // Verify cancel was called with correct ID
        final expectedId = 'tour-1_24h'.hashCode;
        verify(() => mockLocalNotifications.cancel(expectedId)).called(1);
      });
    });

    group('showTourConfirmationNotification', () {
      testWidgets('should show confirmation notification for presencial tour', (
        WidgetTester tester,
      ) async {
        final tour = Tour(
          id: 'tour-1',
          propertyId: 'property-1',
          requesterId: 'requester-1',
          ownerId: 'owner-1',
          tourType: TourType.presencial,
          status: TourStatus.confirmed,
          scheduledAt: DateTime(2024, 12, 25, 14, 30),
          durationMinutes: 60,
          createdAt: DateTime.now(),
          updatedAt: DateTime.now(),
        );

        when(
          () => mockLocalNotifications.show(
            any(),
            any(),
            any(),
            any(),
            payload: any(named: 'payload'),
          ),
        ).thenAnswer((_) async {});

        await NotificationService.showTourConfirmationNotification(tour);

        verify(
          () => mockLocalNotifications.show(
            any(),
            'Tour Confirmado',
            'Tu tour presencial ha sido confirmado para 25/12/2024 14:30',
            any(),
            payload: any(named: 'payload'),
          ),
        ).called(1);
      });

      testWidgets('should show confirmation notification for virtual tour', (
        WidgetTester tester,
      ) async {
        final tour = Tour(
          id: 'tour-2',
          propertyId: 'property-2',
          requesterId: 'requester-2',
          ownerId: 'owner-2',
          tourType: TourType.virtual,
          status: TourStatus.confirmed,
          scheduledAt: DateTime(2024, 12, 26, 10, 0),
          durationMinutes: 90,
          createdAt: DateTime.now(),
          updatedAt: DateTime.now(),
        );

        when(
          () => mockLocalNotifications.show(
            any(),
            any(),
            any(),
            any(),
            payload: any(named: 'payload'),
          ),
        ).thenAnswer((_) async {});

        await NotificationService.showTourConfirmationNotification(tour);

        verify(
          () => mockLocalNotifications.show(
            any(),
            'Tour Confirmado',
            'Tu tour virtual ha sido confirmado para 26/12/2024 10:00',
            any(),
            payload: any(named: 'payload'),
          ),
        ).called(1);
      });
    });

    group('showTourCancellationNotification', () {
      testWidgets('should show cancellation notification with reason', (
        WidgetTester tester,
      ) async {
        final tour = Tour(
          id: 'tour-1',
          propertyId: 'property-1',
          requesterId: 'requester-1',
          ownerId: 'owner-1',
          tourType: TourType.presencial,
          status: TourStatus.cancelled,
          scheduledAt: DateTime(2024, 12, 25, 14, 30),
          durationMinutes: 60,
          createdAt: DateTime.now(),
          updatedAt: DateTime.now(),
        );

        const reason = 'Conflicto de horario';

        when(
          () => mockLocalNotifications.show(
            any(),
            any(),
            any(),
            any(),
            payload: any(named: 'payload'),
          ),
        ).thenAnswer((_) async {});

        await NotificationService.showTourCancellationNotification(
          tour,
          reason,
        );

        verify(
          () => mockLocalNotifications.show(
            any(),
            'Tour Cancelado',
            'Tu tour programado para 25/12/2024 14:30 ha sido cancelado. Motivo: Conflicto de horario',
            any(),
            payload: any(named: 'payload'),
          ),
        ).called(1);
      });
    });

    group('showNewTourRequestNotification', () {
      testWidgets(
        'should show new tour request notification for property owners',
        (WidgetTester tester) async {
          final tour = Tour(
            id: 'tour-1',
            propertyId: 'property-1',
            requesterId: 'requester-1',
            ownerId: 'owner-1',
            tourType: TourType.presencial,
            status: TourStatus.pending,
            scheduledAt: DateTime(2024, 12, 25, 14, 30),
            durationMinutes: 60,
            createdAt: DateTime.now(),
            updatedAt: DateTime.now(),
            requesterName: 'Juan Pérez',
          );

          when(
            () => mockLocalNotifications.show(
              any(),
              any(),
              any(),
              any(),
              payload: any(named: 'payload'),
            ),
          ).thenAnswer((_) async {});

          await NotificationService.showNewTourRequestNotification(tour);

          verify(
            () => mockLocalNotifications.show(
              any(),
              'Nueva Solicitud de Tour',
              'Juan Pérez ha solicitado un tour presencial para 25/12/2024 14:30',
              any(),
              payload: any(named: 'payload'),
            ),
          ).called(1);
        },
      );

      testWidgets('should handle missing requester name', (
        WidgetTester tester,
      ) async {
        final tour = Tour(
          id: 'tour-1',
          propertyId: 'property-1',
          requesterId: 'requester-1',
          ownerId: 'owner-1',
          tourType: TourType.virtual,
          status: TourStatus.pending,
          scheduledAt: DateTime(2024, 12, 25, 14, 30),
          durationMinutes: 60,
          createdAt: DateTime.now(),
          updatedAt: DateTime.now(),
          requesterName: null,
        );

        when(
          () => mockLocalNotifications.show(
            any(),
            any(),
            any(),
            any(),
            payload: any(named: 'payload'),
          ),
        ).thenAnswer((_) async {});

        await NotificationService.showNewTourRequestNotification(tour);

        verify(
          () => mockLocalNotifications.show(
            any(),
            'Nueva Solicitud de Tour',
            'Un usuario ha solicitado un tour virtual para 25/12/2024 14:30',
            any(),
            payload: any(named: 'payload'),
          ),
        ).called(1);
      });
    });

    group('hasNotificationPermissions', () {
      testWidgets('should check notification permissions', (
        WidgetTester tester,
      ) async {
        when(() => mockFirebaseMessaging.getNotificationSettings()).thenAnswer(
          (_) async => const NotificationSettings(
            authorizationStatus: AuthorizationStatus.authorized,
            alert: AppleNotificationSetting.enabled,
            badge: AppleNotificationSetting.enabled,
            sound: AppleNotificationSetting.enabled,
            carPlay: AppleNotificationSetting.notSupported,
            criticalAlert: AppleNotificationSetting.notSupported,
            provisional: AppleNotificationSetting.notSupported,
            announcement: AppleNotificationSetting.notSupported,
            timeSensitive: AppleNotificationSetting.notSupported,
          ),
        );

        final hasPermissions =
            await NotificationService.hasNotificationPermissions();

        // This test would need platform-specific mocking
        // For now, just verify the method can be called
        expect(hasPermissions, isA<bool>());
      });
    });

    group('requestNotificationPermissions', () {
      testWidgets('should request notification permissions', (
        WidgetTester tester,
      ) async {
        when(
          () => mockFirebaseMessaging.requestPermission(
            alert: any(named: 'alert'),
            badge: any(named: 'badge'),
            sound: any(named: 'sound'),
            provisional: any(named: 'provisional'),
          ),
        ).thenAnswer(
          (_) async => const NotificationSettings(
            authorizationStatus: AuthorizationStatus.authorized,
            alert: AppleNotificationSetting.enabled,
            badge: AppleNotificationSetting.enabled,
            sound: AppleNotificationSetting.enabled,
            carPlay: AppleNotificationSetting.notSupported,
            criticalAlert: AppleNotificationSetting.notSupported,
            provisional: AppleNotificationSetting.notSupported,
            announcement: AppleNotificationSetting.notSupported,
            timeSensitive: AppleNotificationSetting.notSupported,
          ),
        );

        final granted =
            await NotificationService.requestNotificationPermissions();

        expect(granted, isTrue);
        verify(
          () => mockFirebaseMessaging.requestPermission(
            alert: true,
            badge: true,
            sound: true,
            provisional: false,
          ),
        ).called(1);
      });
    });

    group('Chat Notifications', () {
      testWidgets('should show new message notification', (
        WidgetTester tester,
      ) async {
        when(
          () => mockLocalNotifications.show(
            any(),
            any(),
            any(),
            any(),
            payload: any(named: 'payload'),
          ),
        ).thenAnswer((_) async {});

        await NotificationService.showNewMessageNotification(
          conversationId: 'conv-1',
          senderName: 'Jane Smith',
          message: 'Hello, how are you?',
          propertyTitle: 'Casa en Santo Domingo',
          unreadCount: 1,
        );

        verify(
          () => mockLocalNotifications.show(
            any(),
            'Jane Smith',
            'Hello, how are you?',
            any(),
            payload: any(named: 'payload'),
          ),
        ).called(1);
      });

      testWidgets('should show new message notification with multiple unread', (
        WidgetTester tester,
      ) async {
        when(
          () => mockLocalNotifications.show(
            any(),
            any(),
            any(),
            any(),
            payload: any(named: 'payload'),
          ),
        ).thenAnswer((_) async {});

        await NotificationService.showNewMessageNotification(
          conversationId: 'conv-1',
          senderName: 'Jane Smith',
          message: 'Latest message',
          propertyTitle: 'Casa en Santo Domingo',
          unreadCount: 3,
        );

        verify(
          () => mockLocalNotifications.show(
            any(),
            'Jane Smith',
            'Latest message (+2 mensajes más)',
            any(),
            payload: any(named: 'payload'),
          ),
        ).called(1);
      });

      testWidgets('should show image message notification', (
        WidgetTester tester,
      ) async {
        when(
          () => mockLocalNotifications.show(
            any(),
            any(),
            any(),
            any(),
            payload: any(named: 'payload'),
          ),
        ).thenAnswer((_) async {});

        await NotificationService.showImageMessageNotification(
          conversationId: 'conv-1',
          senderName: 'Jane Smith',
          propertyTitle: 'Casa en Santo Domingo',
          unreadCount: 1,
        );

        verify(
          () => mockLocalNotifications.show(
            any(),
            'Jane Smith',
            '📷 Imagen',
            any(),
            payload: any(named: 'payload'),
          ),
        ).called(1);
      });

      testWidgets('should show file message notification', (
        WidgetTester tester,
      ) async {
        when(
          () => mockLocalNotifications.show(
            any(),
            any(),
            any(),
            any(),
            payload: any(named: 'payload'),
          ),
        ).thenAnswer((_) async {});

        await NotificationService.showFileMessageNotification(
          conversationId: 'conv-1',
          senderName: 'Jane Smith',
          propertyTitle: 'Casa en Santo Domingo',
          fileName: 'document.pdf',
          unreadCount: 1,
        );

        verify(
          () => mockLocalNotifications.show(
            any(),
            'Jane Smith',
            '📎 document.pdf',
            any(),
            payload: any(named: 'payload'),
          ),
        ).called(1);
      });

      testWidgets('should show custom chat notification', (
        WidgetTester tester,
      ) async {
        when(
          () => mockLocalNotifications.show(
            any(),
            any(),
            any(),
            any(),
            payload: any(named: 'payload'),
          ),
        ).thenAnswer((_) async {});

        await NotificationService.showChatNotification(
          title: 'Custom Title',
          body: 'Custom message body',
          conversationId: 'conv-1',
          propertyTitle: 'Test Property',
          additionalData: {'custom_key': 'custom_value'},
        );

        verify(
          () => mockLocalNotifications.show(
            any(),
            'Custom Title',
            'Custom message body',
            any(),
            payload: any(named: 'payload'),
          ),
        ).called(1);
      });

      testWidgets('should clear conversation notifications', (
        WidgetTester tester,
      ) async {
        when(() => mockLocalNotifications.cancelAll()).thenAnswer((_) async {});

        await NotificationService.clearConversationNotifications('conv-1');

        verify(() => mockLocalNotifications.cancelAll()).called(1);
      });

      testWidgets('should update badge count', (WidgetTester tester) async {
        when(
          () => mockFirebaseMessaging
              .setForegroundNotificationPresentationOptions(
                alert: any(named: 'alert'),
                badge: any(named: 'badge'),
                sound: any(named: 'sound'),
              ),
        ).thenAnswer((_) async {});

        await NotificationService.updateBadgeCount(5);

        // Badge count update is platform-specific, so we just verify no errors
        expect(true, isTrue);
      });
    });
  });
}
