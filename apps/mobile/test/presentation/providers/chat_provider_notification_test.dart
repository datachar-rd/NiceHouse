import 'dart:async';
import 'package:flutter_test/flutter_test.dart';
import 'package:mockito/mockito.dart';
import 'package:mockito/annotations.dart';

import 'package:nicehouse_mobile/presentation/providers/chat_provider.dart';
import 'package:nicehouse_mobile/data/services/chat_service.dart';
import 'package:nicehouse_mobile/data/services/notification_service.dart';
import 'package:nicehouse_mobile/data/models/chat.dart';

import 'chat_provider_notification_test.mocks.dart';

@GenerateMocks([ChatService, NotificationService])
void main() {
  group('ChatProvider Notification Integration Tests', () {
    late ChatProvider chatProvider;
    late MockChatService mockChatService;
    late StreamController<ChatMessage> messageStreamController;
    late StreamController<TypingIndicator> typingStreamController;
    late StreamController<OnlineStatus> onlineStatusStreamController;
    late StreamController<bool> connectionStreamController;

    setUp(() {
      mockChatService = MockChatService();
      chatProvider = ChatProvider();

      // Create stream controllers
      messageStreamController = StreamController<ChatMessage>.broadcast();
      typingStreamController = StreamController<TypingIndicator>.broadcast();
      onlineStatusStreamController = StreamController<OnlineStatus>.broadcast();
      connectionStreamController = StreamController<bool>.broadcast();

      // Setup mock streams
      when(
        mockChatService.messageStream,
      ).thenAnswer((_) => messageStreamController.stream);
      when(
        mockChatService.typingStream,
      ).thenAnswer((_) => typingStreamController.stream);
      when(
        mockChatService.onlineStatusStream,
      ).thenAnswer((_) => onlineStatusStreamController.stream);
      when(
        mockChatService.connectionStream,
      ).thenAnswer((_) => connectionStreamController.stream);
      when(mockChatService.isConnected).thenReturn(true);

      // Setup default mock behaviors
      when(mockChatService.initialize(any)).thenAnswer((_) async {});
      when(
        mockChatService.getConversations(limit: anyNamed('limit')),
      ).thenAnswer(
        (_) async => const ConversationList(conversations: [], total: 0),
      );
    });

    tearDown(() {
      messageStreamController.close();
      typingStreamController.close();
      onlineStatusStreamController.close();
      connectionStreamController.close();
    });

    testWidgets('should show notification for new message from other user', (
      tester,
    ) async {
      // Initialize chat provider
      chatProvider.setCurrentUserId('user-1');

      // Create test message from other user
      final testMessage = ChatMessage(
        id: 'msg-1',
        conversationId: 'conv-1',
        senderId: 'user-2',
        sender: const ChatParticipant(
          id: 'user-2',
          firstName: 'Jane',
          lastName: 'Smith',
          email: 'jane@example.com',
        ),
        messageType: MessageType.text,
        content: 'Hello from Jane',
        isRead: false,
        isEdited: false,
        isFlagged: false,
        createdAt: DateTime.now(),
        updatedAt: DateTime.now(),
      );

      // Add test conversation
      final testConversation = Conversation(
        id: 'conv-1',
        propertyId: 'prop-1',
        property: const PropertySummary(
          id: 'prop-1',
          title: 'Test Property',
          propertyType: 'house',
          price: 100000,
          addressCity: 'Santo Domingo',
        ),
        participant1Id: 'user-1',
        participant1: const ChatParticipant(
          id: 'user-1',
          firstName: 'John',
          lastName: 'Doe',
          email: 'john@example.com',
        ),
        participant2Id: 'user-2',
        participant2: const ChatParticipant(
          id: 'user-2',
          firstName: 'Jane',
          lastName: 'Smith',
          email: 'jane@example.com',
        ),
        otherParticipant: const ChatParticipant(
          id: 'user-2',
          firstName: 'Jane',
          lastName: 'Smith',
          email: 'jane@example.com',
        ),
        status: ConversationStatus.active,
        unreadCount: 0,
        createdAt: DateTime.now(),
        updatedAt: DateTime.now(),
      );

      chatProvider.conversations.add(testConversation);

      // Simulate receiving message
      messageStreamController.add(testMessage);

      // Wait for processing
      await tester.pump();

      // Verify notification would be shown (in real implementation)
      expect(chatProvider.conversations.first.unreadCount, equals(1));
    });

    testWidgets('should not show notification for own messages', (
      tester,
    ) async {
      // Initialize chat provider
      chatProvider.setCurrentUserId('user-1');

      // Create test message from current user
      final testMessage = ChatMessage(
        id: 'msg-1',
        conversationId: 'conv-1',
        senderId: 'user-1', // Same as current user
        sender: const ChatParticipant(
          id: 'user-1',
          firstName: 'John',
          lastName: 'Doe',
          email: 'john@example.com',
        ),
        messageType: MessageType.text,
        content: 'Hello from me',
        isRead: false,
        isEdited: false,
        isFlagged: false,
        createdAt: DateTime.now(),
        updatedAt: DateTime.now(),
      );

      // Add test conversation
      final testConversation = Conversation(
        id: 'conv-1',
        propertyId: 'prop-1',
        property: const PropertySummary(
          id: 'prop-1',
          title: 'Test Property',
          propertyType: 'house',
          price: 100000,
          addressCity: 'Santo Domingo',
        ),
        participant1Id: 'user-1',
        participant1: const ChatParticipant(
          id: 'user-1',
          firstName: 'John',
          lastName: 'Doe',
          email: 'john@example.com',
        ),
        participant2Id: 'user-2',
        participant2: const ChatParticipant(
          id: 'user-2',
          firstName: 'Jane',
          lastName: 'Smith',
          email: 'jane@example.com',
        ),
        otherParticipant: const ChatParticipant(
          id: 'user-2',
          firstName: 'Jane',
          lastName: 'Smith',
          email: 'jane@example.com',
        ),
        status: ConversationStatus.active,
        unreadCount: 0,
        createdAt: DateTime.now(),
        updatedAt: DateTime.now(),
      );

      chatProvider.conversations.add(testConversation);

      // Simulate receiving own message
      messageStreamController.add(testMessage);

      // Wait for processing
      await tester.pump();

      // Verify no notification is shown (unread count should not increase)
      expect(chatProvider.conversations.first.unreadCount, equals(0));
    });

    testWidgets('should not show notification when viewing conversation', (
      tester,
    ) async {
      // Initialize chat provider
      chatProvider.setCurrentUserId('user-1');

      // Set current conversation
      chatProvider.currentConversationId = 'conv-1';

      // Create test message from other user
      final testMessage = ChatMessage(
        id: 'msg-1',
        conversationId: 'conv-1', // Same as current conversation
        senderId: 'user-2',
        sender: const ChatParticipant(
          id: 'user-2',
          firstName: 'Jane',
          lastName: 'Smith',
          email: 'jane@example.com',
        ),
        messageType: MessageType.text,
        content: 'Hello from Jane',
        isRead: false,
        isEdited: false,
        isFlagged: false,
        createdAt: DateTime.now(),
        updatedAt: DateTime.now(),
      );

      // Add test conversation
      final testConversation = Conversation(
        id: 'conv-1',
        propertyId: 'prop-1',
        property: const PropertySummary(
          id: 'prop-1',
          title: 'Test Property',
          propertyType: 'house',
          price: 100000,
          addressCity: 'Santo Domingo',
        ),
        participant1Id: 'user-1',
        participant1: const ChatParticipant(
          id: 'user-1',
          firstName: 'John',
          lastName: 'Doe',
          email: 'john@example.com',
        ),
        participant2Id: 'user-2',
        participant2: const ChatParticipant(
          id: 'user-2',
          firstName: 'Jane',
          lastName: 'Smith',
          email: 'jane@example.com',
        ),
        otherParticipant: const ChatParticipant(
          id: 'user-2',
          firstName: 'Jane',
          lastName: 'Smith',
          email: 'jane@example.com',
        ),
        status: ConversationStatus.active,
        unreadCount: 0,
        createdAt: DateTime.now(),
        updatedAt: DateTime.now(),
      );

      chatProvider.conversations.add(testConversation);

      // Simulate receiving message while viewing conversation
      messageStreamController.add(testMessage);

      // Wait for processing
      await tester.pump();

      // Verify no notification is shown (unread count should not increase)
      expect(chatProvider.conversations.first.unreadCount, equals(0));
    });

    testWidgets('should handle image message notifications', (tester) async {
      // Initialize chat provider
      chatProvider.setCurrentUserId('user-1');

      // Create test image message
      final testMessage = ChatMessage(
        id: 'msg-1',
        conversationId: 'conv-1',
        senderId: 'user-2',
        sender: const ChatParticipant(
          id: 'user-2',
          firstName: 'Jane',
          lastName: 'Smith',
          email: 'jane@example.com',
        ),
        messageType: MessageType.image,
        content: 'Image message',
        attachments: [
          const MessageAttachment(
            id: 'att-1',
            filename: 'image.jpg',
            fileUrl: 'https://example.com/image.jpg',
            thumbnailUrl: 'https://example.com/thumb.jpg',
            fileSize: 1024,
            mimeType: 'image/jpeg',
          ),
        ],
        isRead: false,
        isEdited: false,
        isFlagged: false,
        createdAt: DateTime.now(),
        updatedAt: DateTime.now(),
      );

      // Add test conversation
      final testConversation = Conversation(
        id: 'conv-1',
        propertyId: 'prop-1',
        property: const PropertySummary(
          id: 'prop-1',
          title: 'Test Property',
          propertyType: 'house',
          price: 100000,
          addressCity: 'Santo Domingo',
        ),
        participant1Id: 'user-1',
        participant1: const ChatParticipant(
          id: 'user-1',
          firstName: 'John',
          lastName: 'Doe',
          email: 'john@example.com',
        ),
        participant2Id: 'user-2',
        participant2: const ChatParticipant(
          id: 'user-2',
          firstName: 'Jane',
          lastName: 'Smith',
          email: 'jane@example.com',
        ),
        otherParticipant: const ChatParticipant(
          id: 'user-2',
          firstName: 'Jane',
          lastName: 'Smith',
          email: 'jane@example.com',
        ),
        status: ConversationStatus.active,
        unreadCount: 0,
        createdAt: DateTime.now(),
        updatedAt: DateTime.now(),
      );

      chatProvider.conversations.add(testConversation);

      // Simulate receiving image message
      messageStreamController.add(testMessage);

      // Wait for processing
      await tester.pump();

      // Verify message is processed correctly
      expect(chatProvider.conversationMessages['conv-1']?.length, equals(1));
      expect(
        chatProvider.conversationMessages['conv-1']?.first.messageType,
        equals(MessageType.image),
      );
    });

    testWidgets('should handle file message notifications', (tester) async {
      // Initialize chat provider
      chatProvider.setCurrentUserId('user-1');

      // Create test file message
      final testMessage = ChatMessage(
        id: 'msg-1',
        conversationId: 'conv-1',
        senderId: 'user-2',
        sender: const ChatParticipant(
          id: 'user-2',
          firstName: 'Jane',
          lastName: 'Smith',
          email: 'jane@example.com',
        ),
        messageType: MessageType.file,
        content: 'File message',
        attachments: [
          const MessageAttachment(
            id: 'att-1',
            filename: 'document.pdf',
            fileUrl: 'https://example.com/document.pdf',
            fileSize: 2048,
            mimeType: 'application/pdf',
          ),
        ],
        isRead: false,
        isEdited: false,
        isFlagged: false,
        createdAt: DateTime.now(),
        updatedAt: DateTime.now(),
      );

      // Add test conversation
      final testConversation = Conversation(
        id: 'conv-1',
        propertyId: 'prop-1',
        property: const PropertySummary(
          id: 'prop-1',
          title: 'Test Property',
          propertyType: 'house',
          price: 100000,
          addressCity: 'Santo Domingo',
        ),
        participant1Id: 'user-1',
        participant1: const ChatParticipant(
          id: 'user-1',
          firstName: 'John',
          lastName: 'Doe',
          email: 'john@example.com',
        ),
        participant2Id: 'user-2',
        participant2: const ChatParticipant(
          id: 'user-2',
          firstName: 'Jane',
          lastName: 'Smith',
          email: 'jane@example.com',
        ),
        otherParticipant: const ChatParticipant(
          id: 'user-2',
          firstName: 'Jane',
          lastName: 'Smith',
          email: 'jane@example.com',
        ),
        status: ConversationStatus.active,
        unreadCount: 0,
        createdAt: DateTime.now(),
        updatedAt: DateTime.now(),
      );

      chatProvider.conversations.add(testConversation);

      // Simulate receiving file message
      messageStreamController.add(testMessage);

      // Wait for processing
      await tester.pump();

      // Verify message is processed correctly
      expect(chatProvider.conversationMessages['conv-1']?.length, equals(1));
      expect(
        chatProvider.conversationMessages['conv-1']?.first.messageType,
        equals(MessageType.file),
      );
    });

    testWidgets('should update total unread count correctly', (tester) async {
      // Initialize chat provider
      chatProvider.setCurrentUserId('user-1');

      // Add test conversations with different unread counts
      final conversations = [
        Conversation(
          id: 'conv-1',
          propertyId: 'prop-1',
          property: const PropertySummary(
            id: 'prop-1',
            title: 'Property 1',
            propertyType: 'house',
            price: 100000,
            addressCity: 'Santo Domingo',
          ),
          participant1Id: 'user-1',
          participant1: const ChatParticipant(
            id: 'user-1',
            firstName: 'John',
            lastName: 'Doe',
            email: 'john@example.com',
          ),
          participant2Id: 'user-2',
          participant2: const ChatParticipant(
            id: 'user-2',
            firstName: 'Jane',
            lastName: 'Smith',
            email: 'jane@example.com',
          ),
          otherParticipant: const ChatParticipant(
            id: 'user-2',
            firstName: 'Jane',
            lastName: 'Smith',
            email: 'jane@example.com',
          ),
          status: ConversationStatus.active,
          unreadCount: 3,
          createdAt: DateTime.now(),
          updatedAt: DateTime.now(),
        ),
        Conversation(
          id: 'conv-2',
          propertyId: 'prop-2',
          property: const PropertySummary(
            id: 'prop-2',
            title: 'Property 2',
            propertyType: 'apartment',
            price: 80000,
            addressCity: 'Santiago',
          ),
          participant1Id: 'user-1',
          participant1: const ChatParticipant(
            id: 'user-1',
            firstName: 'John',
            lastName: 'Doe',
            email: 'john@example.com',
          ),
          participant2Id: 'user-3',
          participant2: const ChatParticipant(
            id: 'user-3',
            firstName: 'Bob',
            lastName: 'Johnson',
            email: 'bob@example.com',
          ),
          otherParticipant: const ChatParticipant(
            id: 'user-3',
            firstName: 'Bob',
            lastName: 'Johnson',
            email: 'bob@example.com',
          ),
          status: ConversationStatus.active,
          unreadCount: 2,
          createdAt: DateTime.now(),
          updatedAt: DateTime.now(),
        ),
      ];

      chatProvider.conversations.addAll(conversations);

      // Verify total unread count
      expect(chatProvider.totalUnreadCount, equals(5));
    });
  });
}
