# WhatsApp Business API Integration - Implementation Guide

## Overview

This document describes the implementation of WhatsApp Business API integration for NiceHouse RD, including Dominican Republic specific templates, opt-in/opt-out management, and delivery tracking.

## Features Implemented

### 1. Dominican Republic WhatsApp Templates

**Templates Created:**
- `property_alert_dr` - New property notifications with Dominican styling
- `tour_reminder_dr` - Tour appointment reminders
- `price_change_dr` - Price change alerts for favorited properties
- `verification_approved_dr` - Identity verification approval
- `chat_message_dr` - New chat message notifications
- `welcome_optin_dr` - Welcome message for new opt-ins

**Template Features:**
- Spanish language content optimized for Dominican market
- Dominican peso (RD$) currency formatting
- Local address formats and terminology
- Cultural context and tone appropriate for DR
- Interactive buttons for quick actions

### 2. Opt-in/Opt-out Management

**Opt-in Process:**
- Phone number validation for Dominican formats (809, 829, 849 area codes)
- Automatic formatting to international format (+1809XXXXXXX)
- Welcome message sent upon successful opt-in
- Tracking of opt-in source (web, mobile, api, admin)
- Database logging of opt-in events

**Opt-out Process:**
- Simple opt-out with optional reason
- Immediate cessation of WhatsApp notifications
- Retention of opt-out reason for analytics
- Compliance with WhatsApp Business policies

### 3. Message Delivery Tracking

**Tracking Features:**
- Real-time delivery status updates via webhooks
- Status tracking: sent, delivered, read, failed
- Message ID correlation between notifications and WhatsApp
- Delivery analytics and reporting
- Error handling and retry logic

**Database Models:**
- `WhatsAppMessageTracking` - Individual message tracking
- `WhatsAppOptInLog` - Opt-in/opt-out event logging
- `WhatsAppAnalytics` - Performance metrics and analytics

## API Endpoints

### WhatsApp Management Endpoints

```
POST /api/v1/whatsapp/opt-in
POST /api/v1/whatsapp/opt-out
GET  /api/v1/whatsapp/status
POST /api/v1/whatsapp/test-message
GET  /api/v1/whatsapp/delivery-status/{notification_id}
GET  /api/v1/whatsapp/templates
POST /api/v1/whatsapp/webhook
GET  /api/v1/whatsapp/webhook
```

### Usage Examples

#### Opt-in to WhatsApp Notifications
```bash
curl -X POST "https://api.nicehouse.do/api/v1/whatsapp/opt-in" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "phone_number": "809-555-1234",
    "source": "web"
  }'
```

#### Send Test Message
```bash
curl -X POST "https://api.nicehouse.do/api/v1/whatsapp/test-message" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "template_key": "property_alert",
    "parameters": [
      "Juan Pérez",
      "Santo Domingo Este",
      "2,500,000",
      "3",
      "2",
      "https://nicehouse.do/property/123"
    ]
  }'
```

## Configuration

### Environment Variables

```bash
# WhatsApp Business API Configuration
WHATSAPP_API_URL=https://graph.facebook.com/v18.0
WHATSAPP_PHONE_NUMBER_ID=your_phone_number_id
WHATSAPP_ACCESS_TOKEN=your_access_token
WHATSAPP_VERIFY_TOKEN=your_verify_token
WHATSAPP_APP_SECRET=your_app_secret
WHATSAPP_BUSINESS_ACCOUNT_ID=your_business_account_id
```

### Webhook Configuration

**Webhook URL:** `https://api.nicehouse.do/api/v1/whatsapp/webhook`

**Webhook Fields to Subscribe:**
- `messages` - For incoming messages
- `message_deliveries` - For delivery receipts
- `message_reads` - For read receipts

## Dominican Republic Specific Features

### Phone Number Handling

The system automatically handles various Dominican phone number formats:

```python
# Input formats supported:
"809-555-1234"    -> "+18095551234"
"8095551234"      -> "+18095551234"  
"555-1234"        -> "+18095551234"  # Defaults to 809
"+1-809-555-1234" -> "+18095551234"
"829-555-1234"    -> "+18295551234"  # Santiago area
"849-555-1234"    -> "+18495551234"  # Mobile numbers
```

### Template Localization

All templates use Dominican Spanish with:
- Local currency formatting (RD$)
- Dominican address conventions
- Cultural context and expressions
- Time zone considerations (America/Santo_Domingo)

### Compliance Features

- GDPR-compliant opt-in/opt-out tracking
- WhatsApp Business Policy compliance
- Message frequency limits
- Spam prevention measures
- User preference management

## Integration with Notification System

### Template Mapping

The notification service automatically maps notification categories to WhatsApp templates:

```python
template_mapping = {
    NotificationCategory.PROPERTY_ALERT: "property_alert",
    NotificationCategory.TOUR_REMINDER: "tour_reminder", 
    NotificationCategory.PRICE_CHANGE: "price_change",
    NotificationCategory.VERIFICATION_UPDATE: "verification_approved",
    NotificationCategory.CHAT_MESSAGE: "chat_message"
}
```

### Parameter Extraction

The system automatically extracts template parameters from notification metadata:

```python
# Property Alert Parameters
parameters = [
    metadata.get("user_name", "Usuario"),
    metadata.get("property_location", "Ubicación no disponible"),
    metadata.get("property_price", "Precio no disponible"),
    str(metadata.get("property_bedrooms", "N/A")),
    str(metadata.get("property_bathrooms", "N/A")),
    metadata.get("property_url", "https://nicehouse.do")
]
```

## Testing

### Test Script

Run the comprehensive test script:

```bash
cd apps/api
python scripts/test_whatsapp_integration.py
```

### Manual Testing

1. **Opt-in Flow:**
   - Use the `/whatsapp/opt-in` endpoint
   - Verify welcome message is sent
   - Check database for opt-in record

2. **Template Testing:**
   - Use the `/whatsapp/test-message` endpoint
   - Test different templates with various parameters
   - Verify message formatting and delivery

3. **Webhook Testing:**
   - Set up webhook endpoint in Facebook Developer Console
   - Send test messages and verify delivery receipts
   - Check webhook signature verification

## Production Deployment

### Prerequisites

1. **WhatsApp Business Account:**
   - Verified WhatsApp Business Account
   - Facebook Business Manager access
   - WhatsApp Business API access

2. **Template Approval:**
   - Submit all templates to Facebook for approval
   - Wait for approval (typically 24-48 hours)
   - Templates must be approved before use

3. **Webhook Setup:**
   - Configure webhook URL in Facebook Developer Console
   - Set up webhook verification token
   - Subscribe to required webhook fields

### Security Considerations

1. **Webhook Security:**
   - Verify webhook signatures using app secret
   - Use HTTPS for all webhook endpoints
   - Implement rate limiting

2. **Access Token Security:**
   - Store access tokens securely
   - Rotate tokens regularly
   - Use environment variables, never hardcode

3. **User Privacy:**
   - Respect opt-out requests immediately
   - Store minimal user data
   - Implement data retention policies

## Monitoring and Analytics

### Key Metrics

- **Delivery Rates:** Percentage of messages successfully delivered
- **Read Rates:** Percentage of delivered messages that are read
- **Opt-out Rates:** Percentage of users who opt out
- **Template Performance:** Which templates perform best
- **Error Rates:** Failed message delivery rates

### Logging

All WhatsApp operations are logged with:
- Request/response details
- Delivery status updates
- Error messages and stack traces
- Performance metrics

### Alerts

Set up alerts for:
- High failure rates (>5%)
- Webhook endpoint downtime
- Template approval status changes
- Unusual opt-out spikes

## Troubleshooting

### Common Issues

1. **Template Not Found:**
   - Verify template is approved in Facebook Business Manager
   - Check template name matches exactly
   - Ensure template is active

2. **Delivery Failures:**
   - Check phone number format
   - Verify user has opted in
   - Check WhatsApp Business API status

3. **Webhook Issues:**
   - Verify webhook URL is accessible
   - Check signature verification
   - Ensure proper HTTP response codes

### Debug Mode

Enable debug logging:

```python
import logging
logging.getLogger("app.services.whatsapp_service").setLevel(logging.DEBUG)
```

## Future Enhancements

### Planned Features

1. **Rich Media Support:**
   - Image attachments for property photos
   - Document sharing for contracts
   - Location sharing for property addresses

2. **Interactive Messages:**
   - Quick reply buttons
   - List messages for property options
   - Call-to-action buttons

3. **Advanced Analytics:**
   - Conversion tracking
   - A/B testing for templates
   - User engagement metrics

4. **Automation:**
   - Chatbot integration
   - Automated responses
   - Smart routing to agents

### Template Expansion

Additional templates planned:
- `contract_ready_dr` - Contract ready for signature
- `payment_reminder_dr` - Payment due reminders
- `property_update_dr` - Property status updates
- `market_report_dr` - Monthly market reports

## Support

For technical support or questions about the WhatsApp integration:

1. Check the logs for error details
2. Review the test script output
3. Verify configuration settings
4. Contact the development team with specific error messages

## Conclusion

The WhatsApp Business API integration provides a robust, scalable solution for reaching Dominican Republic users through their preferred messaging platform. The implementation includes comprehensive opt-in management, delivery tracking, and Dominican-specific templates that enhance user engagement and conversion rates.

The system is designed to be compliant with WhatsApp Business policies and provides the foundation for advanced messaging features in future releases.