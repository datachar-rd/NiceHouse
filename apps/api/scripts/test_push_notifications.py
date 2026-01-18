#!/usr/bin/env python3
"""
Test script for enhanced push notification service.

This script tests the core functionality of the push notification service
including targeting, personalization, scheduling, and analytics.
"""

import asyncio
import logging
import sys
import os
from datetime import datetime, timedelta
from uuid import uuid4
from pathlib import Path

# Add the app directory to Python path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.database import get_db_session
from app.models.user import User
from app.models.notification import NotificationDevice, NotificationPreference
from app.services.push_notification_service import (
    push_notification_service, NotificationTarget, PersonalizationConfig,
    SchedulingConfig, TargetingCriteria, PersonalizationLevel
)
from app.models.notification import NotificationCategory, NotificationPriority

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


async def create_test_users():
    """Create test users for push notification testing."""
    
    logger.info("Creating test users...")
    
    async with get_db_session() as db:
        users = []
        
        # Create test users with different characteristics
        test_users_data = [
            {
                "email": "test_user_1@nicehouse.com",
                "first_name": "Maria",
                "last_name": "Rodriguez",
                "city": "Santo Domingo",
                "province": "Distrito Nacional",
                "is_verified": True,
                "last_seen_at": datetime.utcnow() - timedelta(hours=2)
            },
            {
                "email": "test_user_2@nicehouse.com",
                "first_name": "Carlos",
                "last_name": "Perez",
                "city": "Santiago",
                "province": "Santiago",
                "is_verified": False,
                "created_at": datetime.utcnow() - timedelta(days=2)
            },
            {
                "email": "test_user_3@nicehouse.com",
                "first_name": "Ana",
                "last_name": "Martinez",
                "city": "La Romana",
                "province": "La Romana",
                "is_verified": True,
                "last_seen_at": datetime.utcnow() - timedelta(days=10)
            }
        ]
        
        for user_data in test_users_data:
            # Create user
            user = User(
                id=uuid4(),
                **user_data
            )
            db.add(user)
            users.append(user)
            
            # Create notification device
            device = NotificationDevice(
                user_id=user.id,
                device_token=f"test_token_{user.id}",
                device_type="android",
                is_active=True,
                last_used_at=datetime.utcnow()
            )
            db.add(device)
            
            # Create notification preferences
            preferences = NotificationPreference(
                user_id=user.id,
                push_enabled=True,
                email_enabled=True,
                property_alerts=True,
                tour_reminders=True,
                chat_messages=True
            )
            db.add(preferences)
        
        await db.commit()
        logger.info(f"Created {len(users)} test users")
        return users


async def test_basic_targeting():
    """Test basic targeting functionality."""
    
    logger.info("Testing basic targeting...")
    
    target = NotificationTarget(
        criteria=TargetingCriteria.ALL_USERS,
        filters={},
        max_recipients=None
    )
    
    personalization = PersonalizationConfig(
        level=PersonalizationLevel.BASIC,
        use_user_name=True,
        use_location=True
    )
    
    scheduling = SchedulingConfig(
        respect_quiet_hours=False,
        optimize_for_engagement=False
    )
    
    try:
        result = await push_notification_service.send_targeted_notification(
            title_template="¡Hola {{user_name}}!",
            body_template="Bienvenido a NiceHouse RD en {{user_city}}",
            target=target,
            personalization=personalization,
            scheduling=scheduling,
            category=NotificationCategory.SYSTEM_UPDATE,
            priority=NotificationPriority.NORMAL,
            metadata={"test_type": "basic_targeting"}
        )
        
        logger.info(f"Basic targeting result: {result}")
        return result["success"]
        
    except Exception as e:
        logger.error(f"Basic targeting test failed: {e}")
        return False


async def test_verified_users_targeting():
    """Test targeting only verified users."""
    
    logger.info("Testing verified users targeting...")
    
    target = NotificationTarget(
        criteria=TargetingCriteria.VERIFIED_USERS,
        filters={}
    )
    
    personalization = PersonalizationConfig(
        level=PersonalizationLevel.BASIC,
        use_user_name=True
    )
    
    scheduling = SchedulingConfig(
        respect_quiet_hours=False,
        optimize_for_engagement=False
    )
    
    try:
        result = await push_notification_service.send_targeted_notification(
            title_template="Mensaje para usuarios verificados",
            body_template="{{user_name}}, tienes acceso a funciones especiales",
            target=target,
            personalization=personalization,
            scheduling=scheduling,
            category=NotificationCategory.VERIFICATION_UPDATE,
            priority=NotificationPriority.HIGH,
            metadata={"test_type": "verified_targeting"}
        )
        
        logger.info(f"Verified users targeting result: {result}")
        return result["success"]
        
    except Exception as e:
        logger.error(f"Verified users targeting test failed: {e}")
        return False


async def test_behavioral_personalization():
    """Test behavioral personalization."""
    
    logger.info("Testing behavioral personalization...")
    
    target = NotificationTarget(
        criteria=TargetingCriteria.ALL_USERS,
        filters={},
        max_recipients=1
    )
    
    personalization = PersonalizationConfig(
        level=PersonalizationLevel.BEHAVIORAL,
        use_user_name=True,
        use_behavior=True,
        custom_variables={
            "favorite_property_type": "apartamento",
            "price_preference": "moderado"
        }
    )
    
    scheduling = SchedulingConfig(
        respect_quiet_hours=False,
        optimize_for_engagement=False
    )
    
    try:
        result = await push_notification_service.send_targeted_notification(
            title_template="Nuevo {{favorite_property_type}} disponible",
            body_template="{{user_name}}, encontramos un {{favorite_property_type}} {{price_preference}} perfecto para ti",
            target=target,
            personalization=personalization,
            scheduling=scheduling,
            category=NotificationCategory.PROPERTY_ALERT,
            priority=NotificationPriority.NORMAL,
            metadata={"test_type": "behavioral_personalization"}
        )
        
        logger.info(f"Behavioral personalization result: {result}")
        return result["success"]
        
    except Exception as e:
        logger.error(f"Behavioral personalization test failed: {e}")
        return False


async def test_scheduling_optimization():
    """Test scheduling optimization."""
    
    logger.info("Testing scheduling optimization...")
    
    target = NotificationTarget(
        criteria=TargetingCriteria.ALL_USERS,
        filters={},
        max_recipients=1
    )
    
    personalization = PersonalizationConfig(
        level=PersonalizationLevel.BASIC,
        use_user_name=True
    )
    
    scheduling = SchedulingConfig(
        respect_quiet_hours=True,
        optimize_for_engagement=True,
        max_delay_hours=12,
        fallback_time="09:00"
    )
    
    try:
        result = await push_notification_service.send_targeted_notification(
            title_template="Notificación optimizada",
            body_template="{{user_name}}, esta notificación fue programada para el momento óptimo",
            target=target,
            personalization=personalization,
            scheduling=scheduling,
            category=NotificationCategory.SYSTEM_UPDATE,
            priority=NotificationPriority.NORMAL,
            metadata={"test_type": "scheduling_optimization"}
        )
        
        logger.info(f"Scheduling optimization result: {result}")
        return result["success"]
        
    except Exception as e:
        logger.error(f"Scheduling optimization test failed: {e}")
        return False


async def test_device_registration():
    """Test device registration."""
    
    logger.info("Testing device registration...")
    
    async with get_db_session() as db:
        # Get first test user
        from sqlalchemy import select
        result = await db.execute(
            select(User).where(User.email.like("test_user_%@nicehouse.com")).limit(1)
        )
        user = result.scalar_one_or_none()
        
        if not user:
            logger.error("No test user found for device registration test")
            return False
        
        try:
            result = await push_notification_service.register_device(
                user_id=user.id,
                device_token="test_device_token_new",
                device_type="ios",
                device_id="iPhone_Test",
                app_version="1.0.0",
                db=db
            )
            
            logger.info(f"Device registration result: {result}")
            return result["success"]
            
        except Exception as e:
            logger.error(f"Device registration test failed: {e}")
            return False


async def test_campaign_analytics():
    """Test campaign analytics."""
    
    logger.info("Testing campaign analytics...")
    
    # First create a campaign
    target = NotificationTarget(
        criteria=TargetingCriteria.ALL_USERS,
        filters={},
        max_recipients=2
    )
    
    personalization = PersonalizationConfig(
        level=PersonalizationLevel.BASIC
    )
    
    scheduling = SchedulingConfig(
        respect_quiet_hours=False,
        optimize_for_engagement=False
    )
    
    try:
        # Create campaign
        campaign_result = await push_notification_service.send_targeted_notification(
            title_template="Campaña de prueba",
            body_template="Esta es una campaña para probar analytics",
            target=target,
            personalization=personalization,
            scheduling=scheduling,
            category=NotificationCategory.SYSTEM_UPDATE,
            priority=NotificationPriority.NORMAL,
            metadata={"test_type": "analytics_test"}
        )
        
        if not campaign_result["success"]:
            logger.error("Failed to create campaign for analytics test")
            return False
        
        campaign_id = campaign_result["campaign_id"]
        
        # Wait a moment for campaign to be processed
        await asyncio.sleep(1)
        
        # Get analytics
        analytics = await push_notification_service.get_campaign_analytics(
            campaign_id=campaign_id
        )
        
        logger.info(f"Campaign analytics result: {analytics}")
        
        if "error" in analytics:
            logger.error(f"Analytics error: {analytics['error']}")
            return False
        
        return analytics.get("total_notifications", 0) > 0
        
    except Exception as e:
        logger.error(f"Campaign analytics test failed: {e}")
        return False


async def test_notification_interaction_tracking():
    """Test notification interaction tracking."""
    
    logger.info("Testing notification interaction tracking...")
    
    async with get_db_session() as db:
        # Create a test notification
        from app.models.notification import Notification, NotificationStatus
        
        # Get first test user
        from sqlalchemy import select
        result = await db.execute(
            select(User).where(User.email.like("test_user_%@nicehouse.com")).limit(1)
        )
        user = result.scalar_one_or_none()
        
        if not user:
            logger.error("No test user found for interaction tracking test")
            return False
        
        notification = Notification(
            id=uuid4(),
            user_id=user.id,
            notification_type="push",
            category=NotificationCategory.PROPERTY_ALERT,
            priority=NotificationPriority.NORMAL,
            title="Test Notification",
            body="Test body",
            status=NotificationStatus.DELIVERED,
            delivered_at=datetime.utcnow()
        )
        db.add(notification)
        await db.commit()
        
        try:
            # Track opened interaction
            result = await push_notification_service.track_notification_interaction(
                notification_id=notification.id,
                interaction_type="opened",
                metadata={"source": "test_script"},
                db=db
            )
            
            logger.info(f"Interaction tracking result: {result}")
            return result["success"]
            
        except Exception as e:
            logger.error(f"Interaction tracking test failed: {e}")
            return False


async def cleanup_test_data():
    """Clean up test data."""
    
    logger.info("Cleaning up test data...")
    
    async with get_db_session() as db:
        try:
            # Delete test users and related data
            from sqlalchemy import delete
            
            # Get test user IDs
            result = await db.execute(
                select(User.id).where(User.email.like("test_user_%@nicehouse.com"))
            )
            user_ids = [row[0] for row in result.fetchall()]
            
            if user_ids:
                # Delete related data
                await db.execute(
                    delete(NotificationDevice).where(NotificationDevice.user_id.in_(user_ids))
                )
                await db.execute(
                    delete(NotificationPreference).where(NotificationPreference.user_id.in_(user_ids))
                )
                
                # Delete notifications
                from app.models.notification import Notification
                await db.execute(
                    delete(Notification).where(Notification.user_id.in_(user_ids))
                )
                
                # Delete users
                await db.execute(
                    delete(User).where(User.id.in_(user_ids))
                )
                
                await db.commit()
                logger.info(f"Cleaned up {len(user_ids)} test users and related data")
            
        except Exception as e:
            logger.error(f"Cleanup failed: {e}")
            await db.rollback()


async def main():
    """Run all push notification tests."""
    
    logger.info("Starting push notification service tests...")
    
    test_results = {}
    
    try:
        # Create test data
        await create_test_users()
        
        # Run tests
        test_results["basic_targeting"] = await test_basic_targeting()
        test_results["verified_users_targeting"] = await test_verified_users_targeting()
        test_results["behavioral_personalization"] = await test_behavioral_personalization()
        test_results["scheduling_optimization"] = await test_scheduling_optimization()
        test_results["device_registration"] = await test_device_registration()
        test_results["campaign_analytics"] = await test_campaign_analytics()
        test_results["interaction_tracking"] = await test_notification_interaction_tracking()
        
        # Print results
        logger.info("\n" + "="*50)
        logger.info("PUSH NOTIFICATION SERVICE TEST RESULTS")
        logger.info("="*50)
        
        passed = 0
        total = len(test_results)
        
        for test_name, result in test_results.items():
            status = "PASS" if result else "FAIL"
            logger.info(f"{test_name:<30} {status}")
            if result:
                passed += 1
        
        logger.info("="*50)
        logger.info(f"SUMMARY: {passed}/{total} tests passed")
        
        if passed == total:
            logger.info("🎉 All tests passed!")
            return True
        else:
            logger.warning(f"⚠️ {total - passed} tests failed")
            return False
        
    except Exception as e:
        logger.error(f"Test execution failed: {e}")
        return False
    
    finally:
        # Clean up test data
        await cleanup_test_data()


if __name__ == "__main__":
    # Run tests
    success = asyncio.run(main())
    
    # Exit with appropriate code
    sys.exit(0 if success else 1)