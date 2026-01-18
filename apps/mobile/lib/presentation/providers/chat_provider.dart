import 'dart:async';
import 'dart:io';
import 'package:flutter/foundation.dart';
import 'package:flutter/services.dart';
import 'package:collection/collection.dart';

import '../../data/models/chat.dart';
import '../../data/services/chat_service.dart';
import '../../data/services/notification_service.dart';
import '../../core/utils/app_logger.dart';

class ChatProvider extends ChangeNotifier {
  final ChatService _chatService = ChatService();

  // State
  List<Conversation> _conversations = [];
  Map<String, List<ChatMessage>> _conversationMessages = {};
  Map<String, bool> _typingUsers = {};
  Map<String, bool> _onlineUsers = {};
  bool _isConnected = false;
  bool _isLoading = false;
  String? _error;

  // Current conversation
  String? _currentConversationId;
  bool _isLoadingMessages = false;
  bool _isSendingMessage = false;

  // Subscriptions
  StreamSubscription? _messageSubscription;
  StreamSubscription? _typingSubscription;
  StreamSubscription? _onlineStatusSubscription;
  StreamSubscription? _connectionSubscription;

  // Getters
  List<Conversation> get conversations => _conversations;
  Map<String, List<ChatMessage>> get conversationMessages =>
      _conversationMessages;
  Map<String, bool> get typingUsers => _typingUsers;
  Map<String, bool> get onlineUsers => _onlineUsers;
  bool get isConnected => _isConnected;
  bool get isLoading => _isLoading;
  String? get error => _error;
  String? get currentConversationId => _currentConversationId;
  bool get isLoadingMessages => _isLoadingMessages;
  bool get isSendingMessage => _isSendingMessage;

  List<ChatMessage> getCurrentMessages() {
    if (_currentConversationId == null) return [];
    return _conversationMessages[_currentConversationId!] ?? [];
  }

  Conversation? getCurrentConversation() {
    if (_currentConversationId == null) return null;
    return _conversations.firstWhereOrNull(
      (c) => c.id == _currentConversationId,
    );
  }

  int get totalUnreadCount {
    return _conversations.fold(0, (sum, conv) => sum + conv.unreadCount);
  }

  // Initialize
  Future<void> initialize(String authToken, {String? currentUserId}) async {
    try {
      _currentUserId = currentUserId;
      await _chatService.initialize(authToken);
      _setupSubscriptions();
      await loadConversations();
    } catch (e) {
      _error = e.toString();
      AppLogger.error('Failed to initialize chat provider: $e');
      notifyListeners();
    }
  }

  // Setup stream subscriptions
  void _setupSubscriptions() {
    _messageSubscription = _chatService.messageStream.listen(
      _handleNewMessage,
      onError: (error) {
        AppLogger.error('Message stream error: $error');
      },
    );

    _typingSubscription = _chatService.typingStream.listen(
      _handleTypingIndicator,
      onError: (error) {
        AppLogger.error('Typing stream error: $error');
      },
    );

    _onlineStatusSubscription = _chatService.onlineStatusStream.listen(
      _handleOnlineStatus,
      onError: (error) {
        AppLogger.error('Online status stream error: $error');
      },
    );

    _connectionSubscription = _chatService.connectionStream.listen(
      _handleConnectionChange,
      onError: (error) {
        AppLogger.error('Connection stream error: $error');
      },
    );
  }

  // Handle new message
  void _handleNewMessage(ChatMessage message) {
    // Add message to conversation
    final conversationId = message.conversationId;
    if (!_conversationMessages.containsKey(conversationId)) {
      _conversationMessages[conversationId] = [];
    }

    // Check if message already exists (avoid duplicates)
    final existingIndex = _conversationMessages[conversationId]!.indexWhere(
      (m) => m.id == message.id,
    );

    if (existingIndex >= 0) {
      // Update existing message
      _conversationMessages[conversationId]![existingIndex] = message;
    } else {
      // Add new message
      _conversationMessages[conversationId]!.add(message);
      _conversationMessages[conversationId]!.sort(
        (a, b) => a.createdAt.compareTo(b.createdAt),
      );
    }

    // Update conversation last message time and unread count
    final conversationIndex = _conversations.indexWhere(
      (c) => c.id == conversationId,
    );
    final isFromOtherUser = message.senderId != _getCurrentUserId();
    final isViewingConversation = conversationId == _currentConversationId;

    if (conversationIndex >= 0) {
      final conversation = _conversations[conversationIndex];
      final newUnreadCount = isViewingConversation
          ? conversation
                .unreadCount // Don't increment if viewing
          : conversation.unreadCount + (isFromOtherUser ? 1 : 0);

      final updatedConversation = Conversation(
        id: conversation.id,
        propertyId: conversation.propertyId,
        property: conversation.property,
        participant1Id: conversation.participant1Id,
        participant1: conversation.participant1,
        participant2Id: conversation.participant2Id,
        participant2: conversation.participant2,
        otherParticipant: conversation.otherParticipant,
        status: conversation.status,
        unreadCount: newUnreadCount,
        lastMessageAt: message.createdAt,
        subject: conversation.subject,
        isArchived: conversation.isArchived,
        createdAt: conversation.createdAt,
        updatedAt: DateTime.now(),
      );

      _conversations[conversationIndex] = updatedConversation;

      // Sort conversations by last message time
      _conversations.sort((a, b) {
        final aTime = a.lastMessageAt ?? a.createdAt;
        final bTime = b.lastMessageAt ?? b.createdAt;
        return bTime.compareTo(aTime);
      });

      // Show notification for new message from other user
      if (isFromOtherUser && !isViewingConversation) {
        _showMessageNotification(message, updatedConversation);
      }
    }

    // Auto-mark as read if viewing this conversation
    if (isViewingConversation && isFromOtherUser) {
      _chatService.markMessagesReadWs(conversationId, [message.id]);
    }

    notifyListeners();
  }

  // Handle typing indicator
  void _handleTypingIndicator(TypingIndicator indicator) {
    final key = '${indicator.conversationId}_${indicator.userId}';
    _typingUsers[key] = indicator.isTyping;
    notifyListeners();
  }

  // Handle online status
  void _handleOnlineStatus(OnlineStatus status) {
    _onlineUsers[status.userId] = status.isOnline;
    notifyListeners();
  }

  // Handle connection change
  void _handleConnectionChange(bool connected) {
    _isConnected = connected;
    notifyListeners();
  }

  // Load conversations
  Future<void> loadConversations({bool refresh = false}) async {
    if (_isLoading && !refresh) return;

    try {
      _isLoading = true;
      _error = null;
      notifyListeners();

      final conversationList = await _chatService.getConversations(limit: 50);
      _conversations = conversationList.conversations;

      // Sort by last message time
      _conversations.sort((a, b) {
        final aTime = a.lastMessageAt ?? a.createdAt;
        final bTime = b.lastMessageAt ?? b.createdAt;
        return bTime.compareTo(aTime);
      });
    } catch (e) {
      _error = e.toString();
      AppLogger.error('Failed to load conversations: $e');
    } finally {
      _isLoading = false;
      notifyListeners();
    }
  }

  // Create conversation
  Future<Conversation?> createConversation(
    String propertyId, {
    String? subject,
  }) async {
    try {
      final request = CreateConversationRequest(
        propertyId: propertyId,
        subject: subject,
      );

      final conversation = await _chatService.createConversation(request);

      // Add to conversations list if not exists
      final existingIndex = _conversations.indexWhere(
        (c) => c.id == conversation.id,
      );
      if (existingIndex >= 0) {
        _conversations[existingIndex] = conversation;
      } else {
        _conversations.insert(0, conversation);
      }

      notifyListeners();
      return conversation;
    } catch (e) {
      _error = e.toString();
      AppLogger.error('Failed to create conversation: $e');
      notifyListeners();
      return null;
    }
  }

  // Select conversation and load messages
  Future<void> selectConversation(String conversationId) async {
    if (_currentConversationId == conversationId) return;

    // Leave previous conversation
    if (_currentConversationId != null) {
      _chatService.leaveConversation(_currentConversationId!);
    }

    _currentConversationId = conversationId;
    _chatService.joinConversation(conversationId);

    // Load messages if not already loaded
    if (!_conversationMessages.containsKey(conversationId)) {
      await loadMessages(conversationId);
    }

    // Mark messages as read
    await markConversationRead(conversationId);

    notifyListeners();
  }

  // Load messages for conversation
  Future<void> loadMessages(
    String conversationId, {
    bool refresh = false,
  }) async {
    if (_isLoadingMessages && !refresh) return;

    try {
      _isLoadingMessages = true;
      notifyListeners();

      final messageList = await _chatService.getMessages(
        conversationId,
        limit: 50,
      );
      _conversationMessages[conversationId] = messageList.messages;
    } catch (e) {
      _error = e.toString();
      AppLogger.error('Failed to load messages: $e');
    } finally {
      _isLoadingMessages = false;
      notifyListeners();
    }
  }

  // Send message
  Future<void> sendMessage(String conversationId, String content) async {
    if (content.trim().isEmpty || _isSendingMessage) return;

    try {
      _isSendingMessage = true;
      notifyListeners();

      // Send via WebSocket if connected, otherwise HTTP
      if (_isConnected) {
        _chatService.sendMessage(conversationId, content);
      } else {
        final request = SendMessageRequest(
          conversationId: conversationId,
          content: content,
        );
        await _chatService.sendMessageHttp(request);
      }
    } catch (e) {
      _error = e.toString();
      AppLogger.error('Failed to send message: $e');
    } finally {
      _isSendingMessage = false;
      notifyListeners();
    }
  }

  // Upload file
  Future<void> uploadFile(String conversationId, File file) async {
    try {
      final message = await _chatService.uploadFile(conversationId, file);
      _handleNewMessage(message);
    } catch (e) {
      _error = e.toString();
      AppLogger.error('Failed to upload file: $e');
      notifyListeners();
    }
  }

  // Start typing
  void startTyping(String conversationId) {
    _chatService.startTyping(conversationId);
  }

  // Stop typing
  void stopTyping(String conversationId) {
    _chatService.stopTyping(conversationId);
  }

  // Mark conversation as read
  Future<void> markConversationRead(String conversationId) async {
    try {
      // Mark via WebSocket if connected
      if (_isConnected) {
        _chatService.markMessagesReadWs(conversationId);
      } else {
        await _chatService.markMessagesRead(conversationId);
      }

      // Update local state
      final conversationIndex = _conversations.indexWhere(
        (c) => c.id == conversationId,
      );
      if (conversationIndex >= 0) {
        final conversation = _conversations[conversationIndex];
        final updatedConversation = Conversation(
          id: conversation.id,
          propertyId: conversation.propertyId,
          property: conversation.property,
          participant1Id: conversation.participant1Id,
          participant1: conversation.participant1,
          participant2Id: conversation.participant2Id,
          participant2: conversation.participant2,
          otherParticipant: conversation.otherParticipant,
          status: conversation.status,
          unreadCount: 0,
          lastMessageAt: conversation.lastMessageAt,
          subject: conversation.subject,
          isArchived: conversation.isArchived,
          createdAt: conversation.createdAt,
          updatedAt: conversation.updatedAt,
        );

        _conversations[conversationIndex] = updatedConversation;
        notifyListeners();
      }
    } catch (e) {
      AppLogger.error('Failed to mark conversation as read: $e');
    }
  }

  // Archive conversation
  Future<void> archiveConversation(String conversationId) async {
    try {
      await _chatService.archiveConversation(conversationId);

      // Remove from local list
      _conversations.removeWhere((c) => c.id == conversationId);
      notifyListeners();
    } catch (e) {
      _error = e.toString();
      AppLogger.error('Failed to archive conversation: $e');
      notifyListeners();
    }
  }

  // Block conversation
  Future<void> blockConversation(String conversationId) async {
    try {
      await _chatService.blockConversation(conversationId);

      // Update local state
      final conversationIndex = _conversations.indexWhere(
        (c) => c.id == conversationId,
      );
      if (conversationIndex >= 0) {
        final conversation = _conversations[conversationIndex];
        final updatedConversation = Conversation(
          id: conversation.id,
          propertyId: conversation.propertyId,
          property: conversation.property,
          participant1Id: conversation.participant1Id,
          participant1: conversation.participant1,
          participant2Id: conversation.participant2Id,
          participant2: conversation.participant2,
          otherParticipant: conversation.otherParticipant,
          status: ConversationStatus.blocked,
          unreadCount: conversation.unreadCount,
          lastMessageAt: conversation.lastMessageAt,
          subject: conversation.subject,
          isArchived: conversation.isArchived,
          createdAt: conversation.createdAt,
          updatedAt: DateTime.now(),
        );

        _conversations[conversationIndex] = updatedConversation;
        notifyListeners();
      }
    } catch (e) {
      _error = e.toString();
      AppLogger.error('Failed to block conversation: $e');
      notifyListeners();
    }
  }

  // Clear current conversation
  void clearCurrentConversation() {
    if (_currentConversationId != null) {
      _chatService.leaveConversation(_currentConversationId!);
      _currentConversationId = null;
      notifyListeners();
    }
  }

  // Check if user is typing in conversation
  bool isUserTyping(String conversationId, String userId) {
    final key = '${conversationId}_$userId';
    return _typingUsers[key] ?? false;
  }

  // Check if user is online
  bool isUserOnline(String userId) {
    return _onlineUsers[userId] ?? false;
  }

  // Get current user ID from auth provider
  String? _getCurrentUserId() {
    // This will be injected via constructor or context
    return _currentUserId;
  }

  String? _currentUserId;

  // Set current user ID
  void setCurrentUserId(String? userId) {
    _currentUserId = userId;
  }

  // Show notification for new message
  void _showMessageNotification(
    ChatMessage message,
    Conversation conversation,
  ) {
    try {
      // Don't show notification if app is in foreground and user is viewing the conversation
      if (_currentConversationId == message.conversationId) {
        return;
      }

      // Vibrate device
      HapticFeedback.lightImpact();

      // Show push notification
      NotificationService.showNewMessageNotification(
        conversationId: message.conversationId,
        senderName: message.sender.fullName,
        message: _getNotificationMessage(message),
        propertyTitle: conversation.property.title,
        unreadCount: conversation.unreadCount,
      );

      AppLogger.info('Showed notification for message: ${message.id}');
    } catch (e) {
      AppLogger.error('Failed to show message notification: $e');
    }
  }

  // Get notification message text
  String _getNotificationMessage(ChatMessage message) {
    switch (message.messageType) {
      case MessageType.text:
        return message.content;
      case MessageType.image:
        return '📷 Imagen';
      case MessageType.file:
        return '📎 Archivo';
      case MessageType.system:
        return message.content;
    }
  }

  // Clear error
  void clearError() {
    _error = null;
    notifyListeners();
  }

  // Dispose
  @override
  void dispose() {
    _messageSubscription?.cancel();
    _typingSubscription?.cancel();
    _onlineStatusSubscription?.cancel();
    _connectionSubscription?.cancel();
    _chatService.disconnect();
    super.dispose();
  }
}
