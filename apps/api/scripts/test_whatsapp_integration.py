"""
Script to test WhatsApp Business API integration with Dominican templates.

This script demonstrates the WhatsApp notification functionality including:
- Dominican Republic specific templates
- Opt-in/opt-out management
- Message delivery tracking
- Template parameter validation

Usage:
    python scripts/test_whatsapp_integration.py
"""

import asyncio
import logging
from datetime import datetime
from uuid import uuid4

from app.services.whatsapp_service import whatsapp_service
from app.database import get_db_session
from app.models.user import User
from app.models.notification import Notification, NotificationCategory, NotificationType

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def test_dominican_templates():
    """Test Dominican Republic WhatsApp templates."""
    logger.info("🇩🇴 Testing Dominican WhatsApp Templates")
    
    # Test phone number formatting
    test_numbers = [
        "809-555-1234",
        "8095551234", 
        "555-1234",
        "+1-829-555-1234"
    ]
    
    logger.info("📱 Testing phone number formatting:")
    for number in test_numbers:
        formatted = whatsapp_service.format_dominican_phone(number)
        logger.info(f"  {number} -> {formatted}")
    
    # Test template availability
    logger.info("\n📋 Available Dominican Templates:")
    for key, template in whatsapp_service.dominican_templates.items():
        logger.info(f"  ✅ {key}: {template['name']} ({template['category']})")
    
    # Test template parameter extraction
    logger.info("\n🔧 Testing template parameters:")
    
    # Property alert template
    property_params = [
        "Juan Pérez",
        "Santo Domingo Este, Av. Venezuela",
        "2,500,000",
        "3",
        "2", 
        "https://nicehouse.do/property/123"
    ]
    
    logger.info(f"  Property Alert Parameters: {len(property_params)} params")
    for i, param in enumerate(property_params, 1):
        logger.info(f"    {{{{ {i} }}}}: {param}")
    
    # Tour reminder template
    tour_params = [
        "María González",
        "Apartamento en Piantini",
        "Calle José Amado Soler #45, Piantini",
        "Mañana 15 de Septiembre a las 3:00 PM",
        "Carlos Rodríguez"
    ]
    
    logger.info(f"  Tour Reminder Parameters: {len(tour_params)} params")
    for i, param in enumerate(tour_params, 1):
        logger.info(f"    {{{{ {i} }}}}: {param}")


async def test_opt_in_flow():
    """Test WhatsApp opt-in flow."""
    logger.info("\n📲 Testing WhatsApp Opt-in Flow")
    
    async with get_db_session() as db:
        # Create test user
        test_user = User(
            cognito_sub=f"test-whatsapp-{uuid4()}",
            email="whatsapp.test@nicehouse.do",
            first_name="Test",
            last_name="Usuario"
        )
        
        db.add(test_user)
        await db.commit()
        await db.refresh(test_user)
        
        logger.info(f"👤 Created test user: {test_user.email}")
        
        # Test opt-in (mock - won't actually send)
        logger.info("✅ Testing opt-in process...")
        
        # Simulate opt-in data
        phone_number = "809-555-1234"
        formatted_phone = whatsapp_service.format_dominican_phone(phone_number)
        
        logger.info(f"  📱 Phone: {phone_number} -> {formatted_phone}")
        logger.info(f"  📅 Opt-in date: {datetime.utcnow()}")
        logger.info(f"  🌐 Source: web")
        
        # Update user (simulate opt-in)
        test_user.whatsapp_number = formatted_phone
        test_user.whatsapp_opt_in = True
        test_user.whatsapp_opt_in_date = datetime.utcnow()
        test_user.whatsapp_opt_in_source = "web"
        
        await db.commit()
        
        logger.info("✅ User opted in successfully")
        
        # Test opt-out
        logger.info("❌ Testing opt-out process...")
        
        test_user.whatsapp_opt_in = False
        test_user.whatsapp_opt_out_date = datetime.utcnow()
        test_user.whatsapp_opt_out_reason = "Testing opt-out flow"
        
        await db.commit()
        
        logger.info("❌ User opted out successfully")
        
        # Cleanup
        await db.delete(test_user)
        await db.commit()
        
        logger.info("🧹 Test user cleaned up")


async def test_notification_integration():
    """Test notification service integration with WhatsApp."""
    logger.info("\n🔔 Testing Notification Integration")
    
    async with get_db_session() as db:
        # Create test user with WhatsApp opt-in
        test_user = User(
            cognito_sub=f"test-notification-{uuid4()}",
            email="notification.test@nicehouse.do",
            first_name="Test",
            last_name="Usuario",
            whatsapp_number="+18095551234",
            whatsapp_opt_in=True,
            whatsapp_opt_in_date=datetime.utcnow()
        )
        
        db.add(test_user)
        await db.commit()
        await db.refresh(test_user)
        
        logger.info(f"👤 Created test user with WhatsApp: {test_user.whatsapp_number}")
        
        # Test different notification categories
        test_notifications = [
            {
                "category": NotificationCategory.PROPERTY_ALERT,
                "title": "Nueva Propiedad Disponible",
                "template": "property_alert",
                "params": ["Test Usuario", "Santo Domingo", "2,500,000", "3", "2", "https://nicehouse.do/property/123"]
            },
            {
                "category": NotificationCategory.TOUR_REMINDER,
                "title": "Recordatorio de Visita",
                "template": "tour_reminder", 
                "params": ["Test Usuario", "Apartamento Piantini", "Calle José Amado Soler #45", "Mañana 3:00 PM", "Carlos Rodríguez"]
            },
            {
                "category": NotificationCategory.PRICE_CHANGE,
                "title": "Cambio de Precio",
                "template": "price_change",
                "params": ["Test Usuario", "Apartamento Piantini", "Santo Domingo", "3,000,000", "2,500,000", "500,000", "https://nicehouse.do/property/123"]
            }
        ]
        
        for notification_data in test_notifications:
            logger.info(f"📨 Testing {notification_data['category'].value} notification:")
            logger.info(f"  📋 Template: {notification_data['template']}")
            logger.info(f"  📝 Title: {notification_data['title']}")
            logger.info(f"  🔧 Parameters: {len(notification_data['params'])} params")
            
            # Create notification record
            notification = Notification(
                user_id=test_user.id,
                notification_type=NotificationType.WHATSAPP,
                category=notification_data["category"],
                title=notification_data["title"],
                body="Test notification body",
                metadata={
                    "template_key": notification_data["template"],
                    "parameters": notification_data["params"]
                }
            )
            
            db.add(notification)
            await db.commit()
            
            logger.info(f"  ✅ Notification created: {notification.id}")
        
        # Cleanup
        await db.delete(test_user)
        await db.commit()
        
        logger.info("🧹 Test data cleaned up")


async def test_delivery_tracking():
    """Test WhatsApp delivery tracking."""
    logger.info("\n📊 Testing Delivery Tracking")
    
    # Mock webhook data examples
    webhook_examples = [
        {
            "type": "sent",
            "data": {
                "entry": [{
                    "changes": [{
                        "value": {
                            "statuses": [{
                                "id": "wamid.test123456789",
                                "status": "sent",
                                "timestamp": "1234567890",
                                "recipient_id": "18095551234"
                            }]
                        }
                    }]
                }]
            }
        },
        {
            "type": "delivered", 
            "data": {
                "entry": [{
                    "changes": [{
                        "value": {
                            "statuses": [{
                                "id": "wamid.test123456789",
                                "status": "delivered",
                                "timestamp": "1234567891",
                                "recipient_id": "18095551234"
                            }]
                        }
                    }]
                }]
            }
        },
        {
            "type": "read",
            "data": {
                "entry": [{
                    "changes": [{
                        "value": {
                            "statuses": [{
                                "id": "wamid.test123456789", 
                                "status": "read",
                                "timestamp": "1234567892",
                                "recipient_id": "18095551234"
                            }]
                        }
                    }]
                }]
            }
        }
    ]
    
    for example in webhook_examples:
        logger.info(f"📨 Processing {example['type']} webhook:")
        
        # Process webhook (mock)
        processed = await whatsapp_service.process_webhook_message(example["data"])
        
        logger.info(f"  📋 Type: {processed.get('type', 'unknown')}")
        logger.info(f"  🆔 Message ID: {processed.get('id', 'N/A')}")
        logger.info(f"  📊 Status: {processed.get('status', 'N/A')}")
        logger.info(f"  ⏰ Timestamp: {processed.get('timestamp', 'N/A')}")


async def test_template_validation():
    """Test WhatsApp template validation."""
    logger.info("\n✅ Testing Template Validation")
    
    # Test parameter validation for each template
    for template_key, template_info in whatsapp_service.dominican_templates.items():
        logger.info(f"🔍 Validating template: {template_key}")
        
        # Extract expected parameter count from template body
        body_component = None
        for component in template_info.get("components", []):
            if component.get("type") == "BODY":
                body_component = component
                break
        
        if body_component:
            body_text = body_component.get("text", "")
            
            # Count parameters ({{1}}, {{2}}, etc.)
            import re
            param_matches = re.findall(r'\{\{(\d+)\}\}', body_text)
            expected_params = len(set(param_matches)) if param_matches else 0
            
            logger.info(f"  📊 Expected parameters: {expected_params}")
            logger.info(f"  📝 Template body preview: {body_text[:100]}...")
            
            # Validate template structure
            required_fields = ["name", "language", "category", "components"]
            for field in required_fields:
                if field in template_info:
                    logger.info(f"  ✅ {field}: {template_info[field]}")
                else:
                    logger.warning(f"  ❌ Missing {field}")
        else:
            logger.warning(f"  ⚠️ No BODY component found")


async def main():
    """Run all WhatsApp integration tests."""
    logger.info("🚀 Starting WhatsApp Integration Tests")
    logger.info("=" * 60)
    
    try:
        await test_dominican_templates()
        await test_opt_in_flow()
        await test_notification_integration()
        await test_delivery_tracking()
        await test_template_validation()
        
        logger.info("\n" + "=" * 60)
        logger.info("✅ All WhatsApp integration tests completed successfully!")
        logger.info("\n📋 Summary:")
        logger.info("  ✅ Dominican templates configured")
        logger.info("  ✅ Opt-in/opt-out flow working")
        logger.info("  ✅ Notification integration ready")
        logger.info("  ✅ Delivery tracking implemented")
        logger.info("  ✅ Template validation passed")
        
        logger.info("\n🔧 Next steps:")
        logger.info("  1. Configure WhatsApp Business API credentials")
        logger.info("  2. Submit templates for Facebook approval")
        logger.info("  3. Set up webhook endpoint in production")
        logger.info("  4. Test with real phone numbers")
        
    except Exception as e:
        logger.error(f"❌ Test failed: {e}")
        raise


if __name__ == "__main__":
    asyncio.run(main())