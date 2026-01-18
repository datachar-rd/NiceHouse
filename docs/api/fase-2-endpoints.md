# Fase 2 API Documentation

## Overview

This document provides comprehensive API documentation for all new endpoints introduced in Fase 2 of NiceHouse RD. These endpoints support the core features: interactive maps, tours system, real-time chat, identity verification, notifications, and analytics.

## Authentication

All endpoints require authentication unless otherwise specified. Include the JWT token in the Authorization header:

```
Authorization: Bearer <jwt_token>
```

## Maps Service API

### Geocoding

#### POST /api/v1/maps/geocode
Convert addresses to coordinates using Amazon Location Service.

**Request:**
```json
{
  "address": "Calle El Conde, Santo Domingo, República Dominicana",
  "country": "DO"
}
```

**Response:**
```json
{
  "success": true,
  "data": {
    "coordinates": [-69.8849, 18.4861],
    "formatted_address": "Calle El Conde, Zona Colonial, Santo Domingo 10210, República Dominicana",
    "place_id": "place_123456",
    "confidence": 0.95
  }
}
```

#### POST /api/v1/maps/reverse-geocode
Convert coordinates to addresses.

**Request:**
```json
{
  "lat": 18.4861,
  "lng": -69.8849
}
```

**Response:**
```json
{
  "success": true,
  "data": {
    "address": "Calle El Conde, Zona Colonial, Santo Domingo",
    "components": {
      "street": "Calle El Conde",
      "neighborhood": "Zona Colonial",
      "city": "Santo Domingo",
      "province": "Distrito Nacional",
      "country": "República Dominicana",
      "postal_code": "10210"
    }
  }
}
```

### Route Calculation

#### POST /api/v1/maps/route
Calculate routes between two points.

**Request:**
```json
{
  "origin": "Santo Domingo, DO",
  "destination": "Santiago, DO",
  "travel_mode": "driving"
}
```

**Response:**
```json
{
  "success": true,
  "data": {
    "distance_km": 155.2,
    "duration_minutes": 120,
    "route_geometry": "encoded_polyline_string",
    "steps": [
      {
        "instruction": "Head north on Autopista Duarte",
        "distance_km": 2.5,
        "duration_minutes": 3
      }
    ]
  }
}
```

### Places Search

#### GET /api/v1/maps/places/search
Search for places near a location.

**Query Parameters:**
- `query`: Search term (e.g., "hospital", "escuela")
- `lat`: Latitude
- `lng`: Longitude  
- `radius`: Search radius in kilometers (default: 10)

**Response:**
```json
{
  "success": true,
  "data": {
    "places": [
      {
        "place_id": "place_789",
        "name": "Hospital General Plaza de la Salud",
        "category": "hospital",
        "coordinates": [-69.8849, 18.4861],
        "distance_km": 2.3,
        "rating": 4.2
      }
    ]
  }
}
```

## Tours Service API

### Tour Management

#### POST /api/v1/tours/request
Request a tour for a property.

**Request:**
```json
{
  "property_id": "uuid",
  "tour_type": "presencial",
  "preferred_date": "2025-09-01",
  "preferred_time": "14:00",
  "duration_minutes": 60,
  "notes": "Interested in the kitchen renovation"
}
```

**Response:**
```json
{
  "success": true,
  "data": {
    "tour_id": "uuid",
    "status": "pending",
    "scheduled_at": "2025-09-01T14:00:00-04:00",
    "meeting_link": null,
    "confirmation_required": true
  }
}
```

#### GET /api/v1/tours/availability
Get availability for tour scheduling.

**Query Parameters:**
- `user_id`: Owner/agent user ID
- `start_date`: Start of date range
- `end_date`: End of date range

**Response:**
```json
{
  "success": true,
  "data": {
    "available_slots": [
      {
        "date": "2025-09-01",
        "time_slots": ["09:00", "10:00", "14:00", "15:00"]
      }
    ]
  }
}
```

#### PATCH /api/v1/tours/{tour_id}/confirm
Confirm a tour request.

**Request:**
```json
{
  "confirmed": true,
  "meeting_link": "https://meet.google.com/abc-defg-hij"
}
```

#### GET /api/v1/tours/my
Get user's tours.

**Query Parameters:**
- `status`: Filter by status (pending, confirmed, cancelled, completed)
- `role`: Filter by role (requester, owner)

## Chat Service API

### Conversations

#### POST /api/v1/chat/conversations
Create or get conversation for a property.

**Request:**
```json
{
  "property_id": "uuid",
  "participant_id": "uuid"
}
```

**Response:**
```json
{
  "success": true,
  "data": {
    "conversation_id": "uuid",
    "property_id": "uuid",
    "participants": [
      {
        "user_id": "uuid",
        "name": "Juan Pérez",
        "avatar_url": "https://...",
        "is_online": true
      }
    ],
    "last_message": {
      "content": "¿Está disponible para una visita?",
      "created_at": "2025-08-30T10:30:00Z",
      "sender_id": "uuid"
    }
  }
}
```

#### GET /api/v1/chat/conversations
Get user's conversations.

**Response:**
```json
{
  "success": true,
  "data": {
    "conversations": [
      {
        "conversation_id": "uuid",
        "property_title": "Apartamento en Piantini",
        "unread_count": 2,
        "last_message": {
          "content": "Perfecto, nos vemos mañana",
          "created_at": "2025-08-30T15:45:00Z"
        }
      }
    ]
  }
}
```

### Messages

#### POST /api/v1/chat/conversations/{conversation_id}/messages
Send a message.

**Request:**
```json
{
  "message_type": "text",
  "content": "¿Cuál es el precio final?",
  "metadata": {}
}
```

#### GET /api/v1/chat/conversations/{conversation_id}/messages
Get conversation messages.

**Query Parameters:**
- `page`: Page number (default: 1)
- `limit`: Messages per page (default: 50)

## Verification Service API

### Identity Verification

#### POST /api/v1/verification/start
Start identity verification process.

**Request:**
```json
{
  "verification_type": "cedula",
  "document_number": "00112345678"
}
```

**Response:**
```json
{
  "success": true,
  "data": {
    "verification_id": "uuid",
    "status": "pending",
    "next_step": "upload_document_front"
  }
}
```

#### POST /api/v1/verification/{verification_id}/upload-document
Upload document image.

**Request:** Multipart form data
- `file`: Document image file
- `document_type`: "front" or "back"

**Response:**
```json
{
  "success": true,
  "data": {
    "document_url": "https://s3.../document.jpg",
    "next_step": "upload_document_back"
  }
}
```

#### POST /api/v1/verification/{verification_id}/upload-selfie
Upload selfie for verification.

**Request:** Multipart form data
- `file`: Selfie image file

#### GET /api/v1/verification/status
Get verification status for current user.

**Response:**
```json
{
  "success": true,
  "data": {
    "verification_status": "approved",
    "verified_at": "2025-08-30T12:00:00Z",
    "verification_level": "full",
    "expires_at": "2026-08-30T12:00:00Z"
  }
}
```

## Notification Service API

### Push Notifications

#### POST /api/v1/notifications/register-device
Register device for push notifications.

**Request:**
```json
{
  "device_token": "fcm_token_here",
  "platform": "android",
  "app_version": "1.2.0"
}
```

#### GET /api/v1/notifications/preferences
Get notification preferences.

**Response:**
```json
{
  "success": true,
  "data": {
    "push_enabled": true,
    "whatsapp_enabled": false,
    "email_enabled": true,
    "notification_types": ["new_message", "tour_reminder", "price_change"],
    "quiet_hours": {
      "start": "22:00",
      "end": "07:00"
    }
  }
}
```

#### PUT /api/v1/notifications/preferences
Update notification preferences.

### WhatsApp Integration

#### POST /api/v1/notifications/whatsapp/opt-in
Opt in to WhatsApp notifications.

**Request:**
```json
{
  "phone_number": "+18091234567",
  "verification_code": "123456"
}
```

## Analytics Service API

### Property Analytics

#### GET /api/v1/analytics/properties/{property_id}
Get analytics for a specific property.

**Response:**
```json
{
  "success": true,
  "data": {
    "views_total": 245,
    "views_unique": 189,
    "favorites_count": 12,
    "contacts_count": 8,
    "tours_requested": 3,
    "conversion_rate": 0.032,
    "trending_score": 7.8
  }
}
```

#### GET /api/v1/analytics/dashboard
Get dashboard analytics for user's properties.

**Query Parameters:**
- `period`: Time period (7d, 30d, 90d)
- `property_ids`: Comma-separated property IDs (optional)

### Market Insights

#### GET /api/v1/analytics/market-insights
Get market insights and comparisons.

**Query Parameters:**
- `location`: Geographic area
- `property_type`: Type of property
- `price_range`: Price range filter

## Error Responses

All endpoints return errors in this format:

```json
{
  "success": false,
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Invalid request parameters",
    "details": {
      "field": "email",
      "issue": "Invalid email format"
    }
  }
}
```

### Common Error Codes

- `AUTHENTICATION_REQUIRED`: Missing or invalid authentication
- `PERMISSION_DENIED`: User lacks required permissions
- `VALIDATION_ERROR`: Invalid request parameters
- `RESOURCE_NOT_FOUND`: Requested resource doesn't exist
- `RATE_LIMIT_EXCEEDED`: Too many requests
- `SERVICE_UNAVAILABLE`: External service temporarily unavailable

## Rate Limits

- General API: 1000 requests per hour per user
- Chat messages: 100 messages per minute per conversation
- File uploads: 10 uploads per minute per user
- Geocoding: 500 requests per hour per user

## WebSocket Events

### Chat Events

**Client to Server:**
- `join_conversation`: Join a conversation room
- `send_message`: Send a chat message
- `typing_start`: Indicate user is typing
- `typing_stop`: Stop typing indicator

**Server to Client:**
- `message_received`: New message in conversation
- `user_online`: User came online
- `user_offline`: User went offline
- `typing_indicator`: Someone is typing

### Notification Events

**Server to Client:**
- `notification_received`: New notification for user
- `tour_reminder`: Tour reminder notification
- `price_alert`: Price change alert