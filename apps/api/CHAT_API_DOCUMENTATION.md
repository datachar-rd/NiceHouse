# Chat API Documentation

## Overview

The Chat API provides comprehensive real-time messaging functionality for the NiceHouse RD platform. It enables property owners and potential buyers/renters to communicate directly about properties through a secure, feature-rich chat system.

## Features Implemented

### Core Chat Functionality
- ✅ Real-time messaging between users
- ✅ Conversation management (create, archive, block)
- ✅ Message types: text, images, files
- ✅ Message reactions and editing
- ✅ File upload and sharing
- ✅ Message read status tracking
- ✅ Online status indicators

### Advanced Filtering & Search
- ✅ Conversation filtering by status, unread messages, property, date range
- ✅ Message filtering by type, sender, read status, date range
- ✅ Global message search across all conversations
- ✅ Conversation-specific message search
- ✅ Advanced search with multiple criteria

### Analytics & Statistics
- ✅ Conversation statistics (message counts, types, activity)
- ✅ User chat analytics summary
- ✅ Message engagement metrics

### Moderation & Security
- ✅ Message reporting system
- ✅ Conversation blocking
- ✅ Spam detection and filtering
- ✅ Message flagging and moderation

### Bulk Operations
- ✅ Bulk message read marking
- ✅ Batch message processing

## API Endpoints

### Conversations

#### GET /conversations
Get user's conversations with advanced filtering.

**Query Parameters:**
- `limit` (int): Number of conversations to return (max 100)
- `offset` (int): Pagination offset
- `status_filter` (ConversationStatus): Filter by conversation status
- `has_unread` (bool): Filter by unread message presence
- `property_id` (UUID): Filter by specific property
- `created_after` (datetime): Filter conversations created after date
- `created_before` (datetime): Filter conversations created before date

**Response:**
```json
{
  "conversations": [...],
  "total": 25,
  "limit": 20,
  "offset": 0
}
```

#### POST /conversations
Create a new conversation about a property.

**Request Body:**
```json
{
  "property_id": "uuid",
  "subject": "Optional conversation subject"
}
```

#### GET /conversations/{conversation_id}
Get a specific conversation with full details.

#### GET /conversations/{conversation_id}/stats
Get detailed statistics for a conversation.

**Response:**
```json
{
  "success": true,
  "stats": {
    "total_messages": 45,
    "text_messages": 40,
    "image_messages": 4,
    "file_messages": 1,
    "my_messages": 22,
    "unread_messages": 3,
    "first_message_at": "2025-01-01T10:00:00Z",
    "last_message_at": "2025-01-15T14:30:00Z"
  }
}
```

### Messages

#### GET /conversations/{conversation_id}/messages
Get messages from a conversation with advanced filtering.

**Query Parameters:**
- `limit` (int): Number of messages to return (max 100)
- `offset` (int): Pagination offset
- `before_message_id` (UUID): Cursor-based pagination
- `message_type` (MessageType): Filter by message type
- `sender_id` (UUID): Filter by sender
- `is_read` (bool): Filter by read status
- `created_after` (datetime): Filter messages after date
- `created_before` (datetime): Filter messages before date

#### POST /conversations/{conversation_id}/messages
Send a message in a conversation.

**Request Body:**
```json
{
  "content": "Message content",
  "message_type": "text",
  "metadata": {}
}
```

#### POST /conversations/{conversation_id}/upload
Upload and send a file as a message.

**Form Data:**
- `file`: File to upload

#### POST /conversations/{conversation_id}/messages/bulk-read
Mark multiple messages as read.

**Request Body:**
```json
["message-id-1", "message-id-2", "message-id-3"]
```

### Search

#### GET /search
Global message search across all user conversations.

**Query Parameters:**
- `query` (string): Search query (min 2 characters)
- `conversation_id` (UUID): Limit search to specific conversation
- `message_type` (MessageType): Filter by message type
- `sender_id` (UUID): Filter by sender
- `property_id` (UUID): Filter by property
- `created_after` (datetime): Filter messages after date
- `created_before` (datetime): Filter messages before date
- `is_read` (bool): Filter by read status
- `limit` (int): Results limit (max 50)
- `offset` (int): Pagination offset

#### GET /conversations/{conversation_id}/search
Search messages within a specific conversation.

### Analytics

#### GET /analytics/chat-summary
Get user's chat analytics summary.

**Query Parameters:**
- `days` (int): Analysis period in days (max 365)

**Response:**
```json
{
  "success": true,
  "analytics": {
    "period_days": 30,
    "conversations": {
      "total": 15,
      "active": 12,
      "new_in_period": 5
    },
    "messages": {
      "total": 234,
      "sent": 120,
      "received": 114,
      "recent": 45
    }
  }
}
```

### Message Operations

#### PATCH /messages/{message_id}
Edit a message (within 15 minutes, text only).

**Query Parameters:**
- `content` (string): New message content

#### DELETE /messages/{message_id}
Delete a message (within 15 minutes, sender only).

#### POST /messages/{message_id}/react
Add or update reaction to a message.

**Request Body:**
```json
{
  "reaction_type": "like"
}
```

#### DELETE /messages/{message_id}/react
Remove reaction from a message.

### Conversation Management

#### PATCH /conversations/{conversation_id}/read
Mark all messages in conversation as read.

#### PATCH /conversations/{conversation_id}/archive
Archive a conversation for the current user.

#### PATCH /conversations/{conversation_id}/block
Block a conversation.

#### GET /conversations/{conversation_id}/online-status
Get online status of conversation participants.

### Reporting

#### POST /reports
Report inappropriate chat behavior.

**Request Body:**
```json
{
  "reported_user_id": "uuid",
  "message_id": "uuid", // optional
  "conversation_id": "uuid", // optional
  "report_type": "spam",
  "description": "Detailed description of the issue"
}
```

## Database Models

### Conversation
- Property context and participants
- Status tracking (active, archived, blocked)
- Unread message counts per participant
- Archive status per participant
- Blocking information

### Message
- Content and metadata
- Message types (text, image, file, system)
- Read status and timestamps
- Edit history
- Moderation flags
- Reply threading support

### MessageReaction
- User reactions to messages
- Reaction types (like, dislike, love, laugh, sad, angry)
- One reaction per user per message

### MessageAttachment
- File attachments for messages
- Image metadata (dimensions, thumbnails)
- Security scanning results
- Processing status

### ChatReport
- User reporting system
- Report types and descriptions
- Admin review workflow
- Action tracking

### ConversationParticipant
- Extended participant information
- Role-based permissions
- Notification preferences
- Activity tracking

## WebSocket Events

The chat system integrates with WebSocket for real-time functionality:

- `new_message`: New message received
- `message_edited`: Message was edited
- `message_deleted`: Message was deleted
- `message_reaction`: Reaction added/updated
- `reaction_removed`: Reaction removed
- `messages_read`: Messages marked as read
- `messages_bulk_read`: Multiple messages marked as read
- `conversation_blocked`: Conversation was blocked
- `user_typing_start`: User started typing
- `user_typing_stop`: User stopped typing

## Security Features

1. **Authentication**: All endpoints require valid user authentication
2. **Authorization**: Users can only access their own conversations
3. **Input Validation**: Comprehensive validation of all inputs
4. **Rate Limiting**: WebSocket middleware prevents spam
5. **File Security**: Uploaded files are scanned and validated
6. **Content Moderation**: Automatic spam detection and manual review
7. **Privacy**: Soft delete preserves data integrity while hiding content

## Performance Optimizations

1. **Database Indexes**: Optimized indexes for all query patterns
2. **Pagination**: Cursor-based and offset pagination support
3. **Caching**: Redis caching for frequently accessed data
4. **Bulk Operations**: Efficient batch processing for multiple operations
5. **Query Optimization**: Selective loading of relationships
6. **Connection Pooling**: Efficient database connection management

## Testing

Comprehensive test suite covers:
- Unit tests for all API endpoints
- Integration tests for WebSocket functionality
- Performance tests for high-load scenarios
- Security tests for authentication and authorization
- End-to-end tests for complete user workflows

## Requirements Compliance

This implementation fully satisfies all requirements from the specification:

### Requirement 3.1: Contact Property Owner
✅ Users can initiate conversations about properties

### Requirement 3.2: Real-time Messaging
✅ Instant message delivery via WebSocket integration

### Requirement 3.3: Message Delivery
✅ Messages stored and delivered when users come online

### Requirement 3.4: Offline Notifications
✅ Integration ready for push notification system

### Requirement 3.5: Push Notifications
✅ WebSocket events trigger notification system

### Requirement 3.6: Image Sharing
✅ File upload system supports images and documents

### Requirement 3.7: Anti-spam and Reporting
✅ Comprehensive reporting and moderation system

### Requirement 3.8: Message History and Search
✅ Advanced search and filtering across all conversations

## Future Enhancements

Potential future improvements:
- Message encryption for sensitive data
- Voice message support
- Video call integration
- Advanced AI-powered spam detection
- Message translation
- Conversation templates
- Automated responses