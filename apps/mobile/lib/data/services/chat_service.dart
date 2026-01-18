import 'dart:async';
import 'dart:convert';
import 'dart:io';
import 'package:dio/dio.dart';
import 'package:socket_io_client/socket_io_client.dart' as IO;
import 'package:flutter/foundation.dart';
import 'package:path/path.dart' as path;

import '../models/chat.dart';
import '../../core/config/app_config.dart';
import '../../core/utils/app_logger.dart';

class ChatService {
  static final ChatService _instance = ChatService._internal();
  factory ChatService() => _instance;
  ChatService._internal();

  final Dio _dio = Dio();
  IO.Socket? _socket;
  String? _authToken;

  // Stream controllers for real-time events
  final _messageStreamController = StreamController<ChatMessage>.broadcast();
  final _typingStreamController = StreamController<TypingIndicator>.broadcast();
  final _onlineStatusStreamController =
      StreamController<OnlineStatus>.broadcast();
  final _connectionStreamController = StreamController<bool>.broadcast();
  final _conversationUpdateStreamController =
      StreamController<Conversation>.broadcast();

  // Getters for streams
  Stream<ChatMessage> get messageStream => _messageStreamController.stream;
  Stream<TypingIndicator> get typingStream => _typingStreamController.stream;
  Stream<OnlineStatus> get onlineStatusStream =>
      _onlineStatusStreamController.stream;
  Stream<bool> get connectionStream => _connectionStreamController.stream;
  Stream<Conversation> get conversationUpdateStream =>
      _conversationUpdateStreamController.stream;

  bool get isConnected => _socket?.connected ?? false;

  // Initialize service
  Future<void> initialize(String authToken) async {
    _authToken = authToken;

    // Configure Dio
    _dio.options.baseUrl = AppConfig.apiBaseUrl;
    _dio.options.headers['Authorization'] = 'Bearer $authToken';
    _dio.options.connectTimeout = const Duration(seconds: 30);
    _dio.options.receiveTimeout = const Duration(seconds: 30);

    // Add logging interceptor in debug mode
    if (kDebugMode) {
      _dio.interceptors.add(
        LogInterceptor(
          requestBody: true,
          responseBody: true,
          logPrint: (obj) => AppLogger.debug('HTTP: $obj'),
        ),
      );
    }

    // Connect to WebSocket
    await _connectWebSocket();
  }

  // Connect to WebSocket
  Future<void> _connectWebSocket() async {
    try {
      if (_socket?.connected == true) {
        return;
      }

      final wsUrl = AppConfig.apiBaseUrl.replaceAll('/api/v1', '');

      _socket = IO.io(
        wsUrl,
        IO.OptionBuilder()
            .setPath('/ws/socket.io')
            .setAuth({'token': _authToken})
            .setTransports(['websocket', 'polling'])
            .enableUpgrade()
            .enableRememberUpgrade()
            .setTimeout(20000)
            .enableReconnection()
            .setReconnectionDelay(1000)
            .setReconnectionDelayMax(5000)
            .setMaxReconnectionAttempts(5)
            .build(),
      );

      _setupSocketListeners();

      AppLogger.info('WebSocket connecting to: $wsUrl');
    } catch (e) {
      AppLogger.error('Failed to connect WebSocket: $e');
      _connectionStreamController.add(false);
    }
  }

  // Setup socket event listeners
  void _setupSocketListeners() {
    if (_socket == null) return;

    // Connection events
    _socket!.onConnect((_) {
      AppLogger.info('✅ WebSocket connected');
      _connectionStreamController.add(true);
    });

    _socket!.onDisconnect((reason) {
      AppLogger.warning('❌ WebSocket disconnected: $reason');
      _connectionStreamController.add(false);

      // Auto-reconnect on unexpected disconnection
      if (reason != 'io server disconnect') {
        Timer(const Duration(seconds: 2), () {
          if (_socket?.connected != true) {
            _connectWebSocket();
          }
        });
      }
    });

    _socket!.onConnectError((error) {
      AppLogger.error('❌ WebSocket connection error: $error');
      _connectionStreamController.add(false);
    });

    // Chat events
    _socket!.on('new_message', (data) {
      try {
        final message = ChatMessage.fromJson(data);
        _messageStreamController.add(message);
        AppLogger.debug('Received new message: ${message.id}');
      } catch (e) {
        AppLogger.error('Failed to parse new message: $e');
      }
    });

    _socket!.on('message_sent', (data) {
      try {
        final message = ChatMessage.fromJson(data);
        _messageStreamController.add(message);
        AppLogger.debug('Message sent confirmation: ${message.id}');
      } catch (e) {
        AppLogger.error('Failed to parse message sent: $e');
      }
    });

    _socket!.on('user_typing_start', (data) {
      try {
        final typing = TypingIndicator.fromJson({
          ...data,
          'is_typing': true,
          'timestamp': DateTime.now().toIso8601String(),
        });
        _typingStreamController.add(typing);
      } catch (e) {
        AppLogger.error('Failed to parse typing start: $e');
      }
    });

    _socket!.on('user_typing_stop', (data) {
      try {
        final typing = TypingIndicator.fromJson({
          ...data,
          'is_typing': false,
          'timestamp': DateTime.now().toIso8601String(),
        });
        _typingStreamController.add(typing);
      } catch (e) {
        AppLogger.error('Failed to parse typing stop: $e');
      }
    });

    _socket!.on('user_online', (data) {
      try {
        final status = OnlineStatus.fromJson({...data, 'is_online': true});
        _onlineStatusStreamController.add(status);
      } catch (e) {
        AppLogger.error('Failed to parse user online: $e');
      }
    });

    _socket!.on('user_offline', (data) {
      try {
        final status = OnlineStatus.fromJson({...data, 'is_online': false});
        _onlineStatusStreamController.add(status);
      } catch (e) {
        AppLogger.error('Failed to parse user offline: $e');
      }
    });

    _socket!.on('conversation_blocked', (data) {
      AppLogger.info('Conversation blocked: ${data['conversation_id']}');
      // Handle conversation blocking
    });

    _socket!.on('error', (error) {
      AppLogger.error('WebSocket error: $error');
    });
  }

  // API Methods

  // Get user conversations
  Future<ConversationList> getConversations({
    int limit = 20,
    int offset = 0,
    ConversationStatus? statusFilter,
  }) async {
    try {
      final queryParams = <String, dynamic>{'limit': limit, 'offset': offset};

      if (statusFilter != null) {
        queryParams['status_filter'] = statusFilter.name;
      }

      final response = await _dio.get(
        '/conversations',
        queryParameters: queryParams,
      );
      return ConversationList.fromJson(response.data);
    } catch (e) {
      AppLogger.error('Failed to get conversations: $e');
      rethrow;
    }
  }

  // Get specific conversation
  Future<Conversation> getConversation(String conversationId) async {
    try {
      final response = await _dio.get('/conversations/$conversationId');
      return Conversation.fromJson(response.data);
    } catch (e) {
      AppLogger.error('Failed to get conversation: $e');
      rethrow;
    }
  }

  // Create new conversation
  Future<Conversation> createConversation(
    CreateConversationRequest request,
  ) async {
    try {
      final response = await _dio.post(
        '/conversations',
        data: request.toJson(),
      );
      return Conversation.fromJson(response.data);
    } catch (e) {
      AppLogger.error('Failed to create conversation: $e');
      rethrow;
    }
  }

  // Get conversation messages
  Future<MessageList> getMessages(
    String conversationId, {
    int limit = 50,
    int offset = 0,
    String? beforeMessageId,
  }) async {
    try {
      final queryParams = <String, dynamic>{'limit': limit, 'offset': offset};

      if (beforeMessageId != null) {
        queryParams['before_message_id'] = beforeMessageId;
      }

      final response = await _dio.get(
        '/conversations/$conversationId/messages',
        queryParameters: queryParams,
      );
      return MessageList.fromJson(response.data);
    } catch (e) {
      AppLogger.error('Failed to get messages: $e');
      rethrow;
    }
  }

  // Send message via HTTP (fallback)
  Future<ChatMessage> sendMessageHttp(SendMessageRequest request) async {
    try {
      final response = await _dio.post(
        '/conversations/${request.conversationId}/messages',
        data: request.toJson(),
      );
      return ChatMessage.fromJson(response.data);
    } catch (e) {
      AppLogger.error('Failed to send message via HTTP: $e');
      rethrow;
    }
  }

  // Upload file
  Future<ChatMessage> uploadFile(String conversationId, File file) async {
    try {
      final fileName = path.basename(file.path);
      final formData = FormData.fromMap({
        'file': await MultipartFile.fromFile(file.path, filename: fileName),
      });

      final response = await _dio.post(
        '/conversations/$conversationId/upload',
        data: formData,
        options: Options(headers: {'Content-Type': 'multipart/form-data'}),
      );

      return ChatMessage.fromJson(response.data['message']);
    } catch (e) {
      AppLogger.error('Failed to upload file: $e');
      rethrow;
    }
  }

  // Mark messages as read
  Future<void> markMessagesRead(String conversationId) async {
    try {
      await _dio.patch('/conversations/$conversationId/read');
    } catch (e) {
      AppLogger.error('Failed to mark messages as read: $e');
      rethrow;
    }
  }

  // Archive conversation
  Future<void> archiveConversation(String conversationId) async {
    try {
      await _dio.patch('/conversations/$conversationId/archive');
    } catch (e) {
      AppLogger.error('Failed to archive conversation: $e');
      rethrow;
    }
  }

  // Block conversation
  Future<void> blockConversation(String conversationId) async {
    try {
      await _dio.patch('/conversations/$conversationId/block');
    } catch (e) {
      AppLogger.error('Failed to block conversation: $e');
      rethrow;
    }
  }

  // WebSocket Methods

  // Join conversation
  void joinConversation(String conversationId) {
    if (_socket?.connected == true) {
      _socket!.emit('join_conversation', {'conversation_id': conversationId});
      AppLogger.debug('Joined conversation: $conversationId');
    }
  }

  // Leave conversation
  void leaveConversation(String conversationId) {
    if (_socket?.connected == true) {
      _socket!.emit('leave_conversation', {'conversation_id': conversationId});
      AppLogger.debug('Left conversation: $conversationId');
    }
  }

  // Send message via WebSocket
  void sendMessage(
    String conversationId,
    String content, {
    MessageType type = MessageType.text,
  }) {
    if (_socket?.connected == true && content.trim().isNotEmpty) {
      _socket!.emit('send_message', {
        'conversation_id': conversationId,
        'content': content.trim(),
        'message_type': type.name,
        'metadata': {},
      });
      AppLogger.debug('Sent message to conversation: $conversationId');
    }
  }

  // Start typing indicator
  void startTyping(String conversationId) {
    if (_socket?.connected == true) {
      _socket!.emit('typing_start', {'conversation_id': conversationId});
    }
  }

  // Stop typing indicator
  void stopTyping(String conversationId) {
    if (_socket?.connected == true) {
      _socket!.emit('typing_stop', {'conversation_id': conversationId});
    }
  }

  // Mark messages as read via WebSocket
  void markMessagesReadWs(String conversationId, [List<String>? messageIds]) {
    if (_socket?.connected == true) {
      _socket!.emit('mark_messages_read', {
        'conversation_id': conversationId,
        'message_ids': messageIds ?? [],
      });
    }
  }

  // Get online users
  void getOnlineUsers(List<String> userIds) {
    if (_socket?.connected == true) {
      _socket!.emit('get_online_users', {'user_ids': userIds});
    }
  }

  // Disconnect and cleanup
  Future<void> disconnect() async {
    _socket?.disconnect();
    _socket?.dispose();
    _socket = null;

    await _messageStreamController.close();
    await _typingStreamController.close();
    await _onlineStatusStreamController.close();
    await _connectionStreamController.close();
    await _conversationUpdateStreamController.close();

    AppLogger.info('Chat service disconnected and cleaned up');
  }

  // Reconnect
  Future<void> reconnect() async {
    await disconnect();
    if (_authToken != null) {
      await initialize(_authToken!);
    }
  }

  // Update auth token
  Future<void> updateAuthToken(String newToken) async {
    _authToken = newToken;
    _dio.options.headers['Authorization'] = 'Bearer $newToken';

    // Reconnect WebSocket with new token
    await reconnect();
  }
}
