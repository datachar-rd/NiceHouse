"""Firebase Cloud Messaging service for push notifications."""

import json
import logging
from datetime import datetime
from typing import Any, Dict, List, Optional

import firebase_admin
from firebase_admin import credentials, messaging
from pydantic_settings import BaseSettings

from ..models.notification import Notification, NotificationDevice, NotificationStatus
from ..utils.exceptions import NiceHouseError

logger = logging.getLogger(__name__)


class FirebaseSettings(BaseSettings):
    """Firebase configuration settings."""

    firebase_credentials_path: Optional[str] = None
    firebase_credentials_json: Optional[str] = None
    firebase_project_id: str = "nicehouse-app"

    class Config:
        env_file = ".env"
        extra = "ignore"


class FirebaseError(NiceHouseError):
    """Firebase service errors."""

    pass


class FirebaseService:
    """Service for Firebase Cloud Messaging operations."""

    def __init__(self):
        self.settings = FirebaseSettings()
        self._app = None
        self._initialize_firebase()

    def _initialize_firebase(self):
        """Initialize Firebase Admin SDK."""
        try:
            if not firebase_admin._apps:
                if self.settings.firebase_credentials_path:
                    # Use service account file
                    cred = credentials.Certificate(
                        self.settings.firebase_credentials_path
                    )
                elif self.settings.firebase_credentials_json:
                    # Use service account JSON string
                    service_account_info = json.loads(
                        self.settings.firebase_credentials_json
                    )
                    cred = credentials.Certificate(service_account_info)
                else:
                    # Use default credentials (for production with IAM)
                    cred = credentials.ApplicationDefault()

                self._app = firebase_admin.initialize_app(
                    cred, {"projectId": self.settings.firebase_project_id}
                )
                logger.info("Firebase Admin SDK initialized successfully")
            else:
                self._app = firebase_admin.get_app()

        except Exception as e:
            logger.error(f"Failed to initialize Firebase: {e}")
            raise FirebaseError(f"Firebase initialization failed: {e}")

    async def send_notification(
        self,
        device_tokens: List[str],
        title: str,
        body: str,
        data: Optional[Dict[str, str]] = None,
        image_url: Optional[str] = None,
        action_url: Optional[str] = None,
        priority: str = "normal",
    ) -> Dict[str, Any]:
        """
        Send push notification to multiple devices.

        Args:
            device_tokens: List of FCM device tokens
            title: Notification title
            body: Notification body
            data: Additional data payload
            image_url: Optional image URL
            action_url: Optional action URL
            priority: Notification priority (normal, high)

        Returns:
            Dict with success/failure counts and details
        """
        if not device_tokens:
            return {"success_count": 0, "failure_count": 0, "responses": []}

        try:
            # Prepare notification
            notification = messaging.Notification(
                title=title, body=body, image=image_url
            )

            # Prepare data payload
            data_payload = data or {}
            if action_url:
                data_payload["action_url"] = action_url

            # Prepare Android config
            android_config = messaging.AndroidConfig(
                priority=priority,
                notification=messaging.AndroidNotification(
                    title=title,
                    body=body,
                    image=image_url,
                    click_action=action_url,
                    channel_id="nicehouse_notifications",
                ),
            )

            # Prepare iOS config
            apns_config = messaging.APNSConfig(
                payload=messaging.APNSPayload(
                    aps=messaging.Aps(
                        alert=messaging.ApsAlert(title=title, body=body),
                        badge=1,
                        sound="default",
                        category="NICEHOUSE_NOTIFICATION",
                    )
                )
            )

            # Create multicast message
            message = messaging.MulticastMessage(
                notification=notification,
                data=data_payload,
                tokens=device_tokens,
                android=android_config,
                apns=apns_config,
            )

            # Send message
            response = messaging.send_multicast(message)

            logger.info(
                f"FCM multicast sent: {response.success_count} successful, "
                f"{response.failure_count} failed"
            )

            # Process responses
            results = []
            for idx, resp in enumerate(response.responses):
                token = device_tokens[idx]
                if resp.success:
                    results.append(
                        {"token": token, "success": True, "message_id": resp.message_id}
                    )
                else:
                    error_code = resp.exception.code if resp.exception else "unknown"
                    results.append(
                        {
                            "token": token,
                            "success": False,
                            "error": (
                                str(resp.exception)
                                if resp.exception
                                else "Unknown error"
                            ),
                            "error_code": error_code,
                        }
                    )

                    # Log specific errors
                    if resp.exception:
                        logger.warning(
                            f"FCM error for token {token[:20]}...: {resp.exception}"
                        )

            return {
                "success_count": response.success_count,
                "failure_count": response.failure_count,
                "responses": results,
            }

        except Exception as e:
            logger.error(f"Failed to send FCM notification: {e}")
            raise FirebaseError(f"Failed to send notification: {e}")

    async def send_single_notification(
        self,
        device_token: str,
        title: str,
        body: str,
        data: Optional[Dict[str, str]] = None,
        image_url: Optional[str] = None,
        action_url: Optional[str] = None,
        priority: str = "normal",
    ) -> Dict[str, Any]:
        """
        Send push notification to a single device.

        Args:
            device_token: FCM device token
            title: Notification title
            body: Notification body
            data: Additional data payload
            image_url: Optional image URL
            action_url: Optional action URL
            priority: Notification priority

        Returns:
            Dict with success status and message ID or error
        """
        result = await self.send_notification(
            device_tokens=[device_token],
            title=title,
            body=body,
            data=data,
            image_url=image_url,
            action_url=action_url,
            priority=priority,
        )

        if result["responses"]:
            return result["responses"][0]

        return {"success": False, "error": "No response received"}

    async def send_topic_notification(
        self,
        topic: str,
        title: str,
        body: str,
        data: Optional[Dict[str, str]] = None,
        image_url: Optional[str] = None,
        action_url: Optional[str] = None,
    ) -> str:
        """
        Send notification to a topic.

        Args:
            topic: FCM topic name
            title: Notification title
            body: Notification body
            data: Additional data payload
            image_url: Optional image URL
            action_url: Optional action URL

        Returns:
            Message ID
        """
        try:
            # Prepare data payload
            data_payload = data or {}
            if action_url:
                data_payload["action_url"] = action_url

            # Create message
            message = messaging.Message(
                notification=messaging.Notification(
                    title=title, body=body, image=image_url
                ),
                data=data_payload,
                topic=topic,
                android=messaging.AndroidConfig(
                    notification=messaging.AndroidNotification(
                        title=title,
                        body=body,
                        image=image_url,
                        click_action=action_url,
                        channel_id="nicehouse_notifications",
                    )
                ),
                apns=messaging.APNSConfig(
                    payload=messaging.APNSPayload(
                        aps=messaging.Aps(
                            alert=messaging.ApsAlert(title=title, body=body),
                            badge=1,
                            sound="default",
                        )
                    )
                ),
            )

            # Send message
            message_id = messaging.send(message)
            logger.info(f"FCM topic message sent: {message_id}")

            return message_id

        except Exception as e:
            logger.error(f"Failed to send FCM topic notification: {e}")
            raise FirebaseError(f"Failed to send topic notification: {e}")

    async def subscribe_to_topic(
        self, device_tokens: List[str], topic: str
    ) -> Dict[str, Any]:
        """
        Subscribe device tokens to a topic.

        Args:
            device_tokens: List of FCM device tokens
            topic: Topic name to subscribe to

        Returns:
            Dict with success/failure counts
        """
        try:
            response = messaging.subscribe_to_topic(device_tokens, topic)

            logger.info(
                f"Topic subscription: {response.success_count} successful, "
                f"{response.failure_count} failed for topic '{topic}'"
            )

            return {
                "success_count": response.success_count,
                "failure_count": response.failure_count,
                "errors": (
                    [str(error) for error in response.errors] if response.errors else []
                ),
            }

        except Exception as e:
            logger.error(f"Failed to subscribe to topic {topic}: {e}")
            raise FirebaseError(f"Failed to subscribe to topic: {e}")

    async def unsubscribe_from_topic(
        self, device_tokens: List[str], topic: str
    ) -> Dict[str, Any]:
        """
        Unsubscribe device tokens from a topic.

        Args:
            device_tokens: List of FCM device tokens
            topic: Topic name to unsubscribe from

        Returns:
            Dict with success/failure counts
        """
        try:
            response = messaging.unsubscribe_from_topic(device_tokens, topic)

            logger.info(
                f"Topic unsubscription: {response.success_count} successful, "
                f"{response.failure_count} failed for topic '{topic}'"
            )

            return {
                "success_count": response.success_count,
                "failure_count": response.failure_count,
                "errors": (
                    [str(error) for error in response.errors] if response.errors else []
                ),
            }

        except Exception as e:
            logger.error(f"Failed to unsubscribe from topic {topic}: {e}")
            raise FirebaseError(f"Failed to unsubscribe from topic: {e}")

    async def validate_token(self, device_token: str) -> bool:
        """
        Validate if a device token is valid.

        Args:
            device_token: FCM device token to validate

        Returns:
            True if token is valid, False otherwise
        """
        try:
            # Try to send a test message (dry run)
            message = messaging.Message(data={"test": "validation"}, token=device_token)

            # Send with dry_run=True to validate without actually sending
            messaging.send(message, dry_run=True)
            return True

        except messaging.UnregisteredError:
            logger.warning(f"Invalid FCM token: {device_token[:20]}...")
            return False
        except Exception as e:
            logger.error(f"Error validating FCM token: {e}")
            return False

    async def get_invalid_tokens(self, device_tokens: List[str]) -> List[str]:
        """
        Get list of invalid tokens from a list of device tokens.

        Args:
            device_tokens: List of FCM device tokens to validate

        Returns:
            List of invalid tokens
        """
        invalid_tokens = []

        for token in device_tokens:
            if not await self.validate_token(token):
                invalid_tokens.append(token)

        return invalid_tokens


# Global Firebase service instance
firebase_service = FirebaseService()
