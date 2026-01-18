import 'package:json_annotation/json_annotation.dart';
import 'package:equatable/equatable.dart';

part 'chat.g.dart';

enum MessageType {
  @JsonValue('text')
  text,
  @JsonValue('image')
  image,
  @JsonValue('file')
  file,
  @JsonValue('system')
  system,
}

enum ConversationStatus {
  @JsonValue('active')
  active,
  @JsonValue('archived')
  archived,
  @JsonValue('blocked')
  blocked,
}

@JsonSerializable()
class ChatParticipant extends Equatable {
  final String id;
  @JsonKey(name: 'first_name')
  final String firstName;
  @JsonKey(name: 'last_name')
  final String lastName;
  final String email;
  @JsonKey(name: 'profile_image_url')
  final String? profileImageUrl;
  @JsonKey(name: 'is_online')
  final bool? isOnline;

  const ChatParticipant({
    required this.id,
    required this.firstName,
    required this.lastName,
    required this.email,
    this.profileImageUrl,
    this.isOnline,
  });

  String get fullName => '$firstName $lastName';

  factory ChatParticipant.fromJson(Map<String, dynamic> json) =>
      _$ChatParticipantFromJson(json);

  Map<String, dynamic> toJson() => _$ChatParticipantToJson(this);

  @override
  List<Object?> get props => [
    id,
    firstName,
    lastName,
    email,
    profileImageUrl,
    isOnline,
  ];
}

@JsonSerializable()
class PropertySummary extends Equatable {
  final String id;
  final String title;
  @JsonKey(name: 'property_type')
  final String propertyType;
  final double? price;
  final String currency;
  @JsonKey(name: 'address_street')
  final String? addressStreet;
  @JsonKey(name: 'address_city')
  final String? addressCity;

  const PropertySummary({
    required this.id,
    required this.title,
    required this.propertyType,
    this.price,
    this.currency = 'DOP',
    this.addressStreet,
    this.addressCity,
  });

  factory PropertySummary.fromJson(Map<String, dynamic> json) =>
      _$PropertySummaryFromJson(json);

  Map<String, dynamic> toJson() => _$PropertySummaryToJson(this);

  @override
  List<Object?> get props => [
    id,
    title,
    propertyType,
    price,
    currency,
    addressStreet,
    addressCity,
  ];
}

@JsonSerializable()
class MessageAttachment extends Equatable {
  final String id;
  final String filename;
  @JsonKey(name: 'file_url')
  final String fileUrl;
  @JsonKey(name: 'file_size')
  final int fileSize;
  @JsonKey(name: 'mime_type')
  final String mimeType;
  @JsonKey(name: 'image_width')
  final int? imageWidth;
  @JsonKey(name: 'image_height')
  final int? imageHeight;
  @JsonKey(name: 'thumbnail_url')
  final String? thumbnailUrl;
  @JsonKey(name: 'is_processed')
  final bool isProcessed;

  const MessageAttachment({
    required this.id,
    required this.filename,
    required this.fileUrl,
    required this.fileSize,
    required this.mimeType,
    this.imageWidth,
    this.imageHeight,
    this.thumbnailUrl,
    required this.isProcessed,
  });

  bool get isImage => mimeType.startsWith('image/');

  String get displaySize {
    double size = fileSize.toDouble();
    const units = ['B', 'KB', 'MB', 'GB'];
    int unitIndex = 0;

    while (size >= 1024 && unitIndex < units.length - 1) {
      size /= 1024;
      unitIndex++;
    }

    return '${size.toStringAsFixed(1)} ${units[unitIndex]}';
  }

  factory MessageAttachment.fromJson(Map<String, dynamic> json) =>
      _$MessageAttachmentFromJson(json);

  Map<String, dynamic> toJson() => _$MessageAttachmentToJson(this);

  @override
  List<Object?> get props => [
    id,
    filename,
    fileUrl,
    fileSize,
    mimeType,
    imageWidth,
    imageHeight,
    thumbnailUrl,
    isProcessed,
  ];
}

@JsonSerializable()
class ChatMessage extends Equatable {
  final String id;
  @JsonKey(name: 'conversation_id')
  final String conversationId;
  @JsonKey(name: 'sender_id')
  final String senderId;
  final ChatParticipant sender;
  @JsonKey(name: 'message_type')
  final MessageType messageType;
  final String content;
  final Map<String, dynamic>? metadata;
  @JsonKey(name: 'is_read')
  final bool isRead;
  @JsonKey(name: 'read_at')
  final DateTime? readAt;
  @JsonKey(name: 'is_edited')
  final bool isEdited;
  @JsonKey(name: 'edited_at')
  final DateTime? editedAt;
  @JsonKey(name: 'is_flagged')
  final bool isFlagged;
  @JsonKey(name: 'created_at')
  final DateTime createdAt;
  @JsonKey(name: 'updated_at')
  final DateTime updatedAt;
  final List<MessageAttachment>? attachments;

  const ChatMessage({
    required this.id,
    required this.conversationId,
    required this.senderId,
    required this.sender,
    required this.messageType,
    required this.content,
    this.metadata,
    required this.isRead,
    this.readAt,
    required this.isEdited,
    this.editedAt,
    required this.isFlagged,
    required this.createdAt,
    required this.updatedAt,
    this.attachments,
  });

  bool get canBeEdited {
    if (isFlagged || messageType != MessageType.text) {
      return false;
    }

    final now = DateTime.now();
    final timeSinceCreation = now.difference(createdAt);
    return timeSinceCreation.inMinutes < 15; // 15 minutes
  }

  bool get isFileMessage =>
      messageType == MessageType.image || messageType == MessageType.file;

  factory ChatMessage.fromJson(Map<String, dynamic> json) =>
      _$ChatMessageFromJson(json);

  Map<String, dynamic> toJson() => _$ChatMessageToJson(this);

  @override
  List<Object?> get props => [
    id,
    conversationId,
    senderId,
    sender,
    messageType,
    content,
    metadata,
    isRead,
    readAt,
    isEdited,
    editedAt,
    isFlagged,
    createdAt,
    updatedAt,
    attachments,
  ];
}

@JsonSerializable()
class Conversation extends Equatable {
  final String id;
  @JsonKey(name: 'property_id')
  final String propertyId;
  final PropertySummary property;
  @JsonKey(name: 'participant_1_id')
  final String participant1Id;
  @JsonKey(name: 'participant_1')
  final ChatParticipant participant1;
  @JsonKey(name: 'participant_2_id')
  final String participant2Id;
  @JsonKey(name: 'participant_2')
  final ChatParticipant participant2;
  @JsonKey(name: 'other_participant')
  final ChatParticipant? otherParticipant;
  final ConversationStatus status;
  @JsonKey(name: 'unread_count')
  final int unreadCount;
  @JsonKey(name: 'last_message_at')
  final DateTime? lastMessageAt;
  final String? subject;
  @JsonKey(name: 'is_archived')
  final bool? isArchived;
  @JsonKey(name: 'created_at')
  final DateTime createdAt;
  @JsonKey(name: 'updated_at')
  final DateTime updatedAt;

  const Conversation({
    required this.id,
    required this.propertyId,
    required this.property,
    required this.participant1Id,
    required this.participant1,
    required this.participant2Id,
    required this.participant2,
    this.otherParticipant,
    required this.status,
    required this.unreadCount,
    this.lastMessageAt,
    this.subject,
    this.isArchived,
    required this.createdAt,
    required this.updatedAt,
  });

  bool get hasUnreadMessages => unreadCount > 0;
  bool get isBlocked => status == ConversationStatus.blocked;
  bool get isActive => status == ConversationStatus.active;

  factory Conversation.fromJson(Map<String, dynamic> json) =>
      _$ConversationFromJson(json);

  Map<String, dynamic> toJson() => _$ConversationToJson(this);

  @override
  List<Object?> get props => [
    id,
    propertyId,
    property,
    participant1Id,
    participant1,
    participant2Id,
    participant2,
    otherParticipant,
    status,
    unreadCount,
    lastMessageAt,
    subject,
    isArchived,
    createdAt,
    updatedAt,
  ];
}

@JsonSerializable()
class ConversationList extends Equatable {
  final List<Conversation> conversations;
  final int total;
  final int limit;
  final int offset;

  const ConversationList({
    required this.conversations,
    required this.total,
    required this.limit,
    required this.offset,
  });

  factory ConversationList.fromJson(Map<String, dynamic> json) =>
      _$ConversationListFromJson(json);

  Map<String, dynamic> toJson() => _$ConversationListToJson(this);

  @override
  List<Object?> get props => [conversations, total, limit, offset];
}

@JsonSerializable()
class MessageList extends Equatable {
  final List<ChatMessage> messages;
  final int total;
  final int limit;
  final int offset;
  @JsonKey(name: 'conversation_id')
  final String conversationId;

  const MessageList({
    required this.messages,
    required this.total,
    required this.limit,
    required this.offset,
    required this.conversationId,
  });

  factory MessageList.fromJson(Map<String, dynamic> json) =>
      _$MessageListFromJson(json);

  Map<String, dynamic> toJson() => _$MessageListToJson(this);

  @override
  List<Object?> get props => [messages, total, limit, offset, conversationId];
}

// WebSocket event models
@JsonSerializable()
class TypingIndicator extends Equatable {
  @JsonKey(name: 'conversation_id')
  final String conversationId;
  @JsonKey(name: 'user_id')
  final String userId;
  @JsonKey(name: 'is_typing')
  final bool isTyping;
  final DateTime timestamp;

  const TypingIndicator({
    required this.conversationId,
    required this.userId,
    required this.isTyping,
    required this.timestamp,
  });

  factory TypingIndicator.fromJson(Map<String, dynamic> json) =>
      _$TypingIndicatorFromJson(json);

  Map<String, dynamic> toJson() => _$TypingIndicatorToJson(this);

  @override
  List<Object?> get props => [conversationId, userId, isTyping, timestamp];
}

@JsonSerializable()
class OnlineStatus extends Equatable {
  @JsonKey(name: 'user_id')
  final String userId;
  @JsonKey(name: 'is_online')
  final bool isOnline;
  @JsonKey(name: 'last_seen')
  final DateTime? lastSeen;

  const OnlineStatus({
    required this.userId,
    required this.isOnline,
    this.lastSeen,
  });

  factory OnlineStatus.fromJson(Map<String, dynamic> json) =>
      _$OnlineStatusFromJson(json);

  Map<String, dynamic> toJson() => _$OnlineStatusToJson(this);

  @override
  List<Object?> get props => [userId, isOnline, lastSeen];
}

// Request models
@JsonSerializable()
class SendMessageRequest extends Equatable {
  @JsonKey(name: 'conversation_id')
  final String conversationId;
  final String content;
  @JsonKey(name: 'message_type')
  final MessageType messageType;
  final Map<String, dynamic>? metadata;

  const SendMessageRequest({
    required this.conversationId,
    required this.content,
    this.messageType = MessageType.text,
    this.metadata,
  });

  factory SendMessageRequest.fromJson(Map<String, dynamic> json) =>
      _$SendMessageRequestFromJson(json);

  Map<String, dynamic> toJson() => _$SendMessageRequestToJson(this);

  @override
  List<Object?> get props => [conversationId, content, messageType, metadata];
}

@JsonSerializable()
class CreateConversationRequest extends Equatable {
  @JsonKey(name: 'property_id')
  final String propertyId;
  final String? subject;

  const CreateConversationRequest({required this.propertyId, this.subject});

  factory CreateConversationRequest.fromJson(Map<String, dynamic> json) =>
      _$CreateConversationRequestFromJson(json);

  Map<String, dynamic> toJson() => _$CreateConversationRequestToJson(this);

  @override
  List<Object?> get props => [propertyId, subject];
}
