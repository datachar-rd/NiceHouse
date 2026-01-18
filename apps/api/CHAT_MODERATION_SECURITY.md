# Chat Moderation and Security Features

This document describes the comprehensive chat moderation and security features implemented in NiceHouse RD's messaging system.

## Overview

The chat system includes multiple layers of security and moderation to ensure a safe and trustworthy communication environment for property transactions in the Dominican Republic.

## Features Implemented

### 1. Spam Detection and Content Filtering

#### Dominican Republic Specific Patterns
- **Scam Detection**: Identifies common Dominican scam phrases like "envía dinero urgente", "oportunidad única", "herencia millonaria"
- **Fake Listing Detection**: Detects suspicious property listing language
- **Contact Spam**: Identifies excessive sharing of phone numbers, WhatsApp, Telegram contacts
- **Inappropriate Content**: Filters explicit content, drug references, weapons mentions

#### Technical Implementation
- Pattern-based detection using regex
- Machine learning-ready architecture for future enhancements
- Confidence scoring (0.0 to 1.0)
- Multiple spam type classification

```python
# Example usage
result = await chat_moderation_service.moderate_message(
    content="Envía dinero urgente por favor",
    user_id=user_id,
    conversation_id=conversation_id
)
# Result: action=QUARANTINE, confidence=0.8, spam_types=[SCAM_PATTERNS]
```

### 2. User Blocking and Reporting

#### Blocking Types
- **Conversation-level blocking**: Block user in specific conversation
- **Global blocking**: Block user across all interactions
- **Temporary blocking**: Time-limited blocks with automatic expiration

#### Reporting System
- Multiple report types: spam, harassment, inappropriate content, scam attempts
- Detailed report descriptions
- Automatic priority scoring based on user history and report type
- Admin review workflow

```python
# Block user in conversation
await user_blocking_service.block_user_in_conversation(
    blocker_id=current_user.id,
    blocked_id=other_user.id,
    conversation_id=conversation_id,
    reason=BlockReason.SPAM
)

# Report user
report = ChatReport(
    reporter_id=current_user.id,
    reported_user_id=reported_user.id,
    report_type="harassment",
    description="User sending inappropriate messages"
)
```

### 3. Admin Moderation Tools

#### Admin Dashboard Features
- **Pending Reports Queue**: Prioritized list of reports requiring review
- **User Moderation History**: Complete history of warnings, suspensions, bans
- **Bulk Actions**: Process multiple reports or take actions on multiple users
- **Statistics Dashboard**: Comprehensive moderation metrics and trends

#### Admin Actions
- **Message Actions**: Delete, flag, restore messages
- **User Actions**: Warn, suspend (temporary/permanent), ban users
- **Report Processing**: Approve, dismiss, escalate reports
- **Bulk Operations**: Delete all messages from user, mass suspensions

```python
# Process report with admin action
await admin_moderation_service.process_report(
    report_id=report_id,
    admin_id=admin_user.id,
    action=AdminAction.DELETE_MESSAGE,
    notes="Inappropriate content violating community guidelines"
)
```

### 4. Message Encryption

#### Encryption Types
- **Symmetric Encryption**: AES-256-CBC for regular messages
- **Hybrid Encryption**: RSA + AES for enhanced security
- **Automatic Detection**: Encrypts messages containing sensitive information

#### Sensitive Data Detection
Automatically encrypts messages containing:
- Phone numbers (Dominican and international formats)
- Email addresses
- Cédula numbers (Dominican ID format)
- Credit card numbers
- Passwords and PINs

```python
# Automatic encryption for sensitive content
message = "Mi número es 809-555-1234"
encrypted = await message_encryption_service.encrypt_message_symmetric(
    message=message,
    conversation_id=conversation_id,
    sender_id=sender_id,
    recipient_id=recipient_id
)
```

### 5. Rate Limiting and Security

#### Multi-tier Rate Limiting
- **Connection limits**: 10 connections per minute per IP
- **Message limits**: 60 messages per minute per user
- **Conversation limits**: 30 room joins per minute
- **Typing indicators**: 120 events per minute

#### Security Features
- **IP-based blocking**: Automatic blocking of suspicious IPs
- **Suspicious activity detection**: Pattern recognition for abuse
- **WebSocket security**: Authentication, rate limiting, input validation
- **Content sanitization**: XSS prevention, HTML tag removal

## API Endpoints

### Chat Endpoints
```
POST   /api/v1/conversations                    # Create conversation
GET    /api/v1/conversations                    # List conversations
POST   /api/v1/conversations/{id}/messages      # Send message
GET    /api/v1/conversations/{id}/messages      # Get messages
POST   /api/v1/conversations/{id}/block         # Block user
DELETE /api/v1/conversations/{id}/block         # Unblock user
POST   /api/v1/reports                          # Report user/message
GET    /api/v1/blocked-users                    # Get blocked users
```

### Admin Moderation Endpoints
```
GET    /api/v1/admin/chat/reports/pending       # Get pending reports
POST   /api/v1/admin/chat/reports/{id}/process  # Process report
GET    /api/v1/admin/chat/reports/{id}          # Get report details
DELETE /api/v1/admin/chat/messages/{id}         # Delete message
POST   /api/v1/admin/chat/users/{id}/warn       # Warn user
POST   /api/v1/admin/chat/users/{id}/suspend    # Suspend user
POST   /api/v1/admin/chat/users/{id}/ban        # Ban user
GET    /api/v1/admin/chat/stats                 # Moderation stats
GET    /api/v1/admin/chat/moderation-queue      # Flagged messages
```

## Database Schema

### Core Tables
- `conversations`: Chat conversations with blocking status
- `messages`: Individual messages with moderation flags
- `chat_reports`: User reports and admin responses
- `message_reactions`: Message reactions and engagement
- `message_attachments`: File attachments with security scanning

### Moderation Tables
- User warnings, suspensions, and bans stored in Redis
- Moderation logs and audit trails
- Block relationships and expiration tracking
- Encryption key management

## Configuration

### Environment Variables
```bash
# Redis for caching and rate limiting
REDIS_URL=redis://localhost:6379

# Encryption settings
ENCRYPTION_MASTER_KEY=base64_encoded_key

# Rate limiting
MAX_CONNECTIONS_PER_USER=5
MAX_MESSAGES_PER_MINUTE=60

# Moderation settings
AUTO_BLOCK_THRESHOLD=5
SPAM_CONFIDENCE_THRESHOLD=0.7
```

### Feature Flags
```python
CHAT_MODERATION_ENABLED = True
MESSAGE_ENCRYPTION_ENABLED = True
AUTO_BLOCKING_ENABLED = True
ADMIN_MODERATION_TOOLS_ENABLED = True
```

## Monitoring and Analytics

### Metrics Tracked
- **Moderation Metrics**: Messages flagged, users suspended, reports processed
- **Security Metrics**: Blocked IPs, rate limit violations, encryption usage
- **Performance Metrics**: Response times, throughput, error rates
- **User Metrics**: Active conversations, message volume, user engagement

### Alerts and Notifications
- High spam detection rates
- Unusual user behavior patterns
- System performance degradation
- Failed encryption operations

## Testing

### Test Coverage
- **Unit Tests**: Individual service functionality
- **Integration Tests**: End-to-end moderation workflows
- **Security Tests**: Penetration testing, input validation
- **Performance Tests**: Load testing, stress testing

### Test Categories
```bash
# Run moderation tests
pytest apps/api/tests/test_chat_security.py

# Run performance tests
pytest apps/api/tests/test_chat_security.py::TestChatSecurityPerformance

# Run integration tests
pytest apps/api/tests/test_chat_security.py::TestChatSecurityIntegration
```

## Deployment Considerations

### Infrastructure Requirements
- **Redis Cluster**: For caching, rate limiting, and real-time data
- **ElasticSearch**: For advanced analytics and search
- **WebSocket Support**: Load balancer with sticky sessions
- **Background Workers**: Celery for async processing

### Security Hardening
- **Network Security**: VPC, security groups, WAF
- **Data Encryption**: At rest and in transit
- **Access Control**: Role-based permissions, API authentication
- **Monitoring**: Real-time alerts, audit logging

### Scaling Considerations
- **Horizontal Scaling**: Multiple WebSocket servers with Redis
- **Database Optimization**: Read replicas, connection pooling
- **Caching Strategy**: Multi-level caching for performance
- **Background Processing**: Distributed task queues

## Future Enhancements

### Planned Features
- **AI-powered Moderation**: Machine learning for better spam detection
- **Advanced Analytics**: User behavior analysis, trend detection
- **Mobile Push Notifications**: Real-time alerts for mobile apps
- **Voice Message Support**: Audio message moderation and encryption

### Integration Opportunities
- **WhatsApp Business API**: Extend moderation to WhatsApp
- **Social Media Integration**: Cross-platform user verification
- **Legal Compliance**: GDPR, Dominican data protection laws
- **Third-party Services**: External moderation APIs, AI services

## Support and Maintenance

### Monitoring Dashboard
- Real-time moderation queue status
- System health and performance metrics
- User activity and engagement trends
- Security incident tracking

### Maintenance Tasks
- Regular cleanup of expired blocks and warnings
- Encryption key rotation
- Performance optimization
- Security audit and updates

For technical support or questions about the chat moderation system, contact the development team or refer to the API documentation.