// GENERATED CODE - DO NOT MODIFY BY HAND

part of 'chat.dart';

// **************************************************************************
// JsonSerializableGenerator
// **************************************************************************

ChatParticipant _$ChatParticipantFromJson(Map<String, dynamic> json) =>
    ChatParticipant(
      id: json['id'] as String,
      firstName: json['first_name'] as String,
      lastName: json['last_name'] as String,
      email: json['email'] as String,
      profileImageUrl: json['profile_image_url'] as String?,
      isOnline: json['is_online'] as bool?,
    );

Map<String, dynamic> _$ChatParticipantToJson(ChatParticipant instance) =>
    <String, dynamic>{
      'id': instance.id,
      'first_name': instance.firstName,
      'last_name': instance.lastName,
      'email': instance.email,
      'profile_image_url': instance.profileImageUrl,
      'is_online': instance.isOnline,
    };

PropertySummary _$PropertySummaryFromJson(Map<String, dynamic> json) =>
    PropertySummary(
      id: json['id'] as String,
      title: json['title'] as String,
      propertyType: json['property_type'] as String,
      price: (json['price'] as num?)?.toDouble(),
      currency: json['currency'] as String? ?? 'DOP',
      addressStreet: json['address_street'] as String?,
      addressCity: json['address_city'] as String?,
    );

Map<String, dynamic> _$PropertySummaryToJson(PropertySummary instance) =>
    <String, dynamic>{
      'id': instance.id,
      'title': instance.title,
      'property_type': instance.propertyType,
      'price': instance.price,
      'currency': instance.currency,
      'address_street': instance.addressStreet,
      'address_city': instance.addressCity,
    };

MessageAttachment _$MessageAttachmentFromJson(Map<String, dynamic> json) =>
    MessageAttachment(
      id: json['id'] as String,
      filename: json['filename'] as String,
      fileUrl: json['file_url'] as String,
      fileSize: (json['file_size'] as num).toInt(),
      mimeType: json['mime_type'] as String,
      imageWidth: (json['image_width'] as num?)?.toInt(),
      imageHeight: (json['image_height'] as num?)?.toInt(),
      thumbnailUrl: json['thumbnail_url'] as String?,
      isProcessed: json['is_processed'] as bool,
    );

Map<String, dynamic> _$MessageAttachmentToJson(MessageAttachment instance) =>
    <String, dynamic>{
      'id': instance.id,
      'filename': instance.filename,
      'file_url': instance.fileUrl,
      'file_size': instance.fileSize,
      'mime_type': instance.mimeType,
      'image_width': instance.imageWidth,
      'image_height': instance.imageHeight,
      'thumbnail_url': instance.thumbnailUrl,
      'is_processed': instance.isProcessed,
    };

ChatMessage _$ChatMessageFromJson(Map<String, dynamic> json) => ChatMessage(
      id: json['id'] as String,
      conversationId: json['conversation_id'] as String,
      senderId: json['sender_id'] as String,
      sender: ChatParticipant.fromJson(json['sender'] as Map<String, dynamic>),
      messageType: $enumDecode(_$MessageTypeEnumMap, json['message_type']),
      content: json['content'] as String,
      metadata: json['metadata'] as Map<String, dynamic>?,
      isRead: json['is_read'] as bool,
      readAt: json['read_at'] == null
          ? null
          : DateTime.parse(json['read_at'] as String),
      isEdited: json['is_edited'] as bool,
      editedAt: json['edited_at'] == null
          ? null
          : DateTime.parse(json['edited_at'] as String),
      isFlagged: json['is_flagged'] as bool,
      createdAt: DateTime.parse(json['created_at'] as String),
      updatedAt: DateTime.parse(json['updated_at'] as String),
      attachments: (json['attachments'] as List<dynamic>?)
          ?.map((e) => MessageAttachment.fromJson(e as Map<String, dynamic>))
          .toList(),
    );

Map<String, dynamic> _$ChatMessageToJson(ChatMessage instance) =>
    <String, dynamic>{
      'id': instance.id,
      'conversation_id': instance.conversationId,
      'sender_id': instance.senderId,
      'sender': instance.sender,
      'message_type': _$MessageTypeEnumMap[instance.messageType]!,
      'content': instance.content,
      'metadata': instance.metadata,
      'is_read': instance.isRead,
      'read_at': instance.readAt?.toIso8601String(),
      'is_edited': instance.isEdited,
      'edited_at': instance.editedAt?.toIso8601String(),
      'is_flagged': instance.isFlagged,
      'created_at': instance.createdAt.toIso8601String(),
      'updated_at': instance.updatedAt.toIso8601String(),
      'attachments': instance.attachments,
    };

const _$MessageTypeEnumMap = {
  MessageType.text: 'text',
  MessageType.image: 'image',
  MessageType.file: 'file',
  MessageType.system: 'system',
};

Conversation _$ConversationFromJson(Map<String, dynamic> json) => Conversation(
      id: json['id'] as String,
      propertyId: json['property_id'] as String,
      property:
          PropertySummary.fromJson(json['property'] as Map<String, dynamic>),
      participant1Id: json['participant_1_id'] as String,
      participant1: ChatParticipant.fromJson(
          json['participant_1'] as Map<String, dynamic>),
      participant2Id: json['participant_2_id'] as String,
      participant2: ChatParticipant.fromJson(
          json['participant_2'] as Map<String, dynamic>),
      otherParticipant: json['other_participant'] == null
          ? null
          : ChatParticipant.fromJson(
              json['other_participant'] as Map<String, dynamic>),
      status: $enumDecode(_$ConversationStatusEnumMap, json['status']),
      unreadCount: (json['unread_count'] as num).toInt(),
      lastMessageAt: json['last_message_at'] == null
          ? null
          : DateTime.parse(json['last_message_at'] as String),
      subject: json['subject'] as String?,
      isArchived: json['is_archived'] as bool?,
      createdAt: DateTime.parse(json['created_at'] as String),
      updatedAt: DateTime.parse(json['updated_at'] as String),
    );

Map<String, dynamic> _$ConversationToJson(Conversation instance) =>
    <String, dynamic>{
      'id': instance.id,
      'property_id': instance.propertyId,
      'property': instance.property,
      'participant_1_id': instance.participant1Id,
      'participant_1': instance.participant1,
      'participant_2_id': instance.participant2Id,
      'participant_2': instance.participant2,
      'other_participant': instance.otherParticipant,
      'status': _$ConversationStatusEnumMap[instance.status]!,
      'unread_count': instance.unreadCount,
      'last_message_at': instance.lastMessageAt?.toIso8601String(),
      'subject': instance.subject,
      'is_archived': instance.isArchived,
      'created_at': instance.createdAt.toIso8601String(),
      'updated_at': instance.updatedAt.toIso8601String(),
    };

const _$ConversationStatusEnumMap = {
  ConversationStatus.active: 'active',
  ConversationStatus.archived: 'archived',
  ConversationStatus.blocked: 'blocked',
};

ConversationList _$ConversationListFromJson(Map<String, dynamic> json) =>
    ConversationList(
      conversations: (json['conversations'] as List<dynamic>)
          .map((e) => Conversation.fromJson(e as Map<String, dynamic>))
          .toList(),
      total: (json['total'] as num).toInt(),
      limit: (json['limit'] as num).toInt(),
      offset: (json['offset'] as num).toInt(),
    );

Map<String, dynamic> _$ConversationListToJson(ConversationList instance) =>
    <String, dynamic>{
      'conversations': instance.conversations,
      'total': instance.total,
      'limit': instance.limit,
      'offset': instance.offset,
    };

MessageList _$MessageListFromJson(Map<String, dynamic> json) => MessageList(
      messages: (json['messages'] as List<dynamic>)
          .map((e) => ChatMessage.fromJson(e as Map<String, dynamic>))
          .toList(),
      total: (json['total'] as num).toInt(),
      limit: (json['limit'] as num).toInt(),
      offset: (json['offset'] as num).toInt(),
      conversationId: json['conversation_id'] as String,
    );

Map<String, dynamic> _$MessageListToJson(MessageList instance) =>
    <String, dynamic>{
      'messages': instance.messages,
      'total': instance.total,
      'limit': instance.limit,
      'offset': instance.offset,
      'conversation_id': instance.conversationId,
    };

TypingIndicator _$TypingIndicatorFromJson(Map<String, dynamic> json) =>
    TypingIndicator(
      conversationId: json['conversation_id'] as String,
      userId: json['user_id'] as String,
      isTyping: json['is_typing'] as bool,
      timestamp: DateTime.parse(json['timestamp'] as String),
    );

Map<String, dynamic> _$TypingIndicatorToJson(TypingIndicator instance) =>
    <String, dynamic>{
      'conversation_id': instance.conversationId,
      'user_id': instance.userId,
      'is_typing': instance.isTyping,
      'timestamp': instance.timestamp.toIso8601String(),
    };

OnlineStatus _$OnlineStatusFromJson(Map<String, dynamic> json) => OnlineStatus(
      userId: json['user_id'] as String,
      isOnline: json['is_online'] as bool,
      lastSeen: json['last_seen'] == null
          ? null
          : DateTime.parse(json['last_seen'] as String),
    );

Map<String, dynamic> _$OnlineStatusToJson(OnlineStatus instance) =>
    <String, dynamic>{
      'user_id': instance.userId,
      'is_online': instance.isOnline,
      'last_seen': instance.lastSeen?.toIso8601String(),
    };

SendMessageRequest _$SendMessageRequestFromJson(Map<String, dynamic> json) =>
    SendMessageRequest(
      conversationId: json['conversation_id'] as String,
      content: json['content'] as String,
      messageType:
          $enumDecodeNullable(_$MessageTypeEnumMap, json['message_type']) ??
              MessageType.text,
      metadata: json['metadata'] as Map<String, dynamic>?,
    );

Map<String, dynamic> _$SendMessageRequestToJson(SendMessageRequest instance) =>
    <String, dynamic>{
      'conversation_id': instance.conversationId,
      'content': instance.content,
      'message_type': _$MessageTypeEnumMap[instance.messageType]!,
      'metadata': instance.metadata,
    };

CreateConversationRequest _$CreateConversationRequestFromJson(
        Map<String, dynamic> json) =>
    CreateConversationRequest(
      propertyId: json['property_id'] as String,
      subject: json['subject'] as String?,
    );

Map<String, dynamic> _$CreateConversationRequestToJson(
        CreateConversationRequest instance) =>
    <String, dynamic>{
      'property_id': instance.propertyId,
      'subject': instance.subject,
    };
