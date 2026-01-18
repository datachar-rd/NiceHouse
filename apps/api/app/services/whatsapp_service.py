"""WhatsApp Business API service for messaging."""

import hashlib
import hmac
import logging
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

import aiohttp
from pydantic_settings import BaseSettings
from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db_session
from ..models.notification import Notification, NotificationStatus
from ..models.user import User
from ..utils.exceptions import NiceHouseError

logger = logging.getLogger(__name__)


class WhatsAppSettings(BaseSettings):
    """WhatsApp Business API configuration settings."""

    whatsapp_api_url: str = "https://graph.facebook.com/v18.0"
    whatsapp_phone_number_id: Optional[str] = None
    whatsapp_access_token: Optional[str] = None
    whatsapp_verify_token: Optional[str] = None
    whatsapp_app_secret: Optional[str] = None
    whatsapp_business_account_id: Optional[str] = None

    class Config:
        env_file = ".env"
        extra = "ignore"


class WhatsAppError(NiceHouseError):
    """WhatsApp service errors."""

    pass


class WhatsAppService:
    """Service for WhatsApp Business API operations."""

    def __init__(self):
        self.settings = WhatsAppSettings()
        self.base_url = (
            f"{self.settings.whatsapp_api_url}/{self.settings.whatsapp_phone_number_id}"
        )
        self.headers = {
            "Authorization": f"Bearer {self.settings.whatsapp_access_token}",
            "Content-Type": "application/json",
        }

        # Dominican Republic specific templates
        self.dominican_templates = {
            "property_alert": {
                "name": "property_alert_dr",
                "language": "es",
                "category": "MARKETING",
                "components": [
                    {
                        "type": "HEADER",
                        "format": "TEXT",
                        "text": "🏠 Nueva Propiedad Disponible",
                    },
                    {
                        "type": "BODY",
                        "text": "¡Hola {{1}}! Encontramos una nueva propiedad que te puede interesar:\n\n📍 {{2}}\n💰 RD${{3}}\n🛏️ {{4}} habitaciones\n🚿 {{5}} baños\n\n¿Te gustaría programar una visita?",
                    },
                    {
                        "type": "FOOTER",
                        "text": "NiceHouse RD - Tu hogar ideal te espera",
                    },
                    {
                        "type": "BUTTONS",
                        "buttons": [
                            {"type": "URL", "text": "Ver Propiedad", "url": "{{6}}"},
                            {
                                "type": "PHONE_NUMBER",
                                "text": "Llamar Ahora",
                                "phone_number": "+1-809-555-0123",
                            },
                        ],
                    },
                ],
            },
            "tour_reminder": {
                "name": "tour_reminder_dr",
                "language": "es",
                "category": "UTILITY",
                "components": [
                    {
                        "type": "HEADER",
                        "format": "TEXT",
                        "text": "📅 Recordatorio de Visita",
                    },
                    {
                        "type": "BODY",
                        "text": "¡Hola {{1}}! Te recordamos tu visita programada:\n\n🏠 Propiedad: {{2}}\n📍 Dirección: {{3}}\n🕐 Fecha y hora: {{4}}\n👤 Agente: {{5}}\n\n¿Confirmas tu asistencia?",
                    },
                    {"type": "FOOTER", "text": "NiceHouse RD"},
                    {
                        "type": "BUTTONS",
                        "buttons": [
                            {"type": "QUICK_REPLY", "text": "✅ Confirmo"},
                            {"type": "QUICK_REPLY", "text": "❌ Cancelar"},
                            {"type": "QUICK_REPLY", "text": "🔄 Reagendar"},
                        ],
                    },
                ],
            },
            "price_change": {
                "name": "price_change_dr",
                "language": "es",
                "category": "UTILITY",
                "components": [
                    {"type": "HEADER", "format": "TEXT", "text": "💰 Cambio de Precio"},
                    {
                        "type": "BODY",
                        "text": "¡Hola {{1}}! Una propiedad en tu lista de favoritos cambió de precio:\n\n🏠 {{2}}\n📍 {{3}}\n\n💰 Precio anterior: RD${{4}}\n💰 Precio nuevo: RD${{5}}\n📉 Ahorro: RD${{6}}\n\n¡Es una gran oportunidad!",
                    },
                    {"type": "FOOTER", "text": "NiceHouse RD"},
                    {
                        "type": "BUTTONS",
                        "buttons": [
                            {"type": "URL", "text": "Ver Propiedad", "url": "{{7}}"}
                        ],
                    },
                ],
            },
            "verification_approved": {
                "name": "verification_approved_dr",
                "language": "es",
                "category": "ACCOUNT_UPDATE",
                "components": [
                    {
                        "type": "HEADER",
                        "format": "TEXT",
                        "text": "✅ Verificación Aprobada",
                    },
                    {
                        "type": "BODY",
                        "text": "¡Felicidades {{1}}! Tu identidad ha sido verificada exitosamente.\n\nAhora puedes:\n✅ Publicar propiedades\n✅ Contactar directamente a propietarios\n✅ Programar visitas\n✅ Acceder a ofertas exclusivas\n\n¡Bienvenido a NiceHouse RD!",
                    },
                    {"type": "FOOTER", "text": "NiceHouse RD - Verificado y Confiable"},
                ],
            },
            "chat_message": {
                "name": "chat_message_dr",
                "language": "es",
                "category": "UTILITY",
                "components": [
                    {"type": "HEADER", "format": "TEXT", "text": "💬 Nuevo Mensaje"},
                    {
                        "type": "BODY",
                        "text": '¡Hola {{1}}! Tienes un nuevo mensaje sobre la propiedad:\n\n🏠 {{2}}\n👤 De: {{3}}\n💬 "{{4}}"\n\nResponde rápido para no perder esta oportunidad.',
                    },
                    {"type": "FOOTER", "text": "NiceHouse RD"},
                    {
                        "type": "BUTTONS",
                        "buttons": [
                            {"type": "URL", "text": "Responder", "url": "{{5}}"}
                        ],
                    },
                ],
            },
            "welcome_optin": {
                "name": "welcome_optin_dr",
                "language": "es",
                "category": "MARKETING",
                "components": [
                    {
                        "type": "HEADER",
                        "format": "TEXT",
                        "text": "🎉 ¡Bienvenido a NiceHouse RD!",
                    },
                    {
                        "type": "BODY",
                        "text": "¡Hola {{1}}! Gracias por unirte a NiceHouse RD por WhatsApp.\n\nRecibirás notificaciones sobre:\n🏠 Nuevas propiedades que te interesen\n📅 Recordatorios de visitas\n💰 Cambios de precios\n💬 Mensajes importantes\n\nPuedes cambiar tus preferencias en cualquier momento.",
                    },
                    {
                        "type": "FOOTER",
                        "text": "NiceHouse RD - Tu hogar ideal te espera",
                    },
                    {
                        "type": "BUTTONS",
                        "buttons": [
                            {
                                "type": "URL",
                                "text": "Configurar Preferencias",
                                "url": "{{2}}",
                            }
                        ],
                    },
                ],
            },
        }

    async def send_template_message(
        self,
        to: str,
        template_name: str,
        language_code: str = "es",
        parameters: Optional[List[Dict[str, Any]]] = None,
    ) -> Dict[str, Any]:
        """
        Send a WhatsApp template message.

        Args:
            to: Recipient phone number (with country code)
            template_name: Name of the approved template
            language_code: Language code (default: es for Spanish)
            parameters: Template parameters

        Returns:
            Dict with message ID and status
        """
        if not self.settings.whatsapp_access_token:
            raise WhatsAppError("WhatsApp access token not configured")

        try:
            # Clean phone number (remove + and spaces)
            clean_phone = to.replace("+", "").replace(" ", "").replace("-", "")

            # Prepare template components
            components = []
            if parameters:
                components.append({"type": "body", "parameters": parameters})

            payload = {
                "messaging_product": "whatsapp",
                "to": clean_phone,
                "type": "template",
                "template": {
                    "name": template_name,
                    "language": {"code": language_code},
                    "components": components,
                },
            }

            async with aiohttp.ClientSession() as session:
                async with session.post(
                    f"{self.base_url}/messages", headers=self.headers, json=payload
                ) as response:
                    response_data = await response.json()

                    if response.status == 200:
                        message_id = response_data.get("messages", [{}])[0].get("id")
                        logger.info(f"WhatsApp template message sent: {message_id}")

                        return {
                            "success": True,
                            "message_id": message_id,
                            "status": "sent",
                        }
                    else:
                        error_msg = response_data.get("error", {}).get(
                            "message", "Unknown error"
                        )
                        logger.error(f"WhatsApp API error: {error_msg}")

                        return {
                            "success": False,
                            "error": error_msg,
                            "error_code": response_data.get("error", {}).get("code"),
                        }

        except Exception as e:
            logger.error(f"Failed to send WhatsApp template message: {e}")
            raise WhatsAppError(f"Failed to send template message: {e}")

    async def send_text_message(
        self, to: str, text: str, preview_url: bool = False
    ) -> Dict[str, Any]:
        """
        Send a WhatsApp text message.

        Args:
            to: Recipient phone number
            text: Message text
            preview_url: Whether to show URL preview

        Returns:
            Dict with message ID and status
        """
        if not self.settings.whatsapp_access_token:
            raise WhatsAppError("WhatsApp access token not configured")

        try:
            clean_phone = to.replace("+", "").replace(" ", "").replace("-", "")

            payload = {
                "messaging_product": "whatsapp",
                "to": clean_phone,
                "type": "text",
                "text": {"body": text, "preview_url": preview_url},
            }

            async with aiohttp.ClientSession() as session:
                async with session.post(
                    f"{self.base_url}/messages", headers=self.headers, json=payload
                ) as response:
                    response_data = await response.json()

                    if response.status == 200:
                        message_id = response_data.get("messages", [{}])[0].get("id")
                        logger.info(f"WhatsApp text message sent: {message_id}")

                        return {
                            "success": True,
                            "message_id": message_id,
                            "status": "sent",
                        }
                    else:
                        error_msg = response_data.get("error", {}).get(
                            "message", "Unknown error"
                        )
                        logger.error(f"WhatsApp API error: {error_msg}")

                        return {
                            "success": False,
                            "error": error_msg,
                            "error_code": response_data.get("error", {}).get("code"),
                        }

        except Exception as e:
            logger.error(f"Failed to send WhatsApp text message: {e}")
            raise WhatsAppError(f"Failed to send text message: {e}")

    async def send_media_message(
        self, to: str, media_type: str, media_url: str, caption: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Send a WhatsApp media message.

        Args:
            to: Recipient phone number
            media_type: Type of media (image, document, video, audio)
            media_url: URL of the media file
            caption: Optional caption for the media

        Returns:
            Dict with message ID and status
        """
        if not self.settings.whatsapp_access_token:
            raise WhatsAppError("WhatsApp access token not configured")

        try:
            clean_phone = to.replace("+", "").replace(" ", "").replace("-", "")

            media_payload = {"link": media_url}
            if caption and media_type in ["image", "video", "document"]:
                media_payload["caption"] = caption

            payload = {
                "messaging_product": "whatsapp",
                "to": clean_phone,
                "type": media_type,
                media_type: media_payload,
            }

            async with aiohttp.ClientSession() as session:
                async with session.post(
                    f"{self.base_url}/messages", headers=self.headers, json=payload
                ) as response:
                    response_data = await response.json()

                    if response.status == 200:
                        message_id = response_data.get("messages", [{}])[0].get("id")
                        logger.info(f"WhatsApp media message sent: {message_id}")

                        return {
                            "success": True,
                            "message_id": message_id,
                            "status": "sent",
                        }
                    else:
                        error_msg = response_data.get("error", {}).get(
                            "message", "Unknown error"
                        )
                        logger.error(f"WhatsApp API error: {error_msg}")

                        return {
                            "success": False,
                            "error": error_msg,
                            "error_code": response_data.get("error", {}).get("code"),
                        }

        except Exception as e:
            logger.error(f"Failed to send WhatsApp media message: {e}")
            raise WhatsAppError(f"Failed to send media message: {e}")

    async def get_message_status(self, message_id: str) -> Dict[str, Any]:
        """
        Get the status of a WhatsApp message.

        Args:
            message_id: WhatsApp message ID

        Returns:
            Dict with message status information
        """
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    f"{self.settings.whatsapp_api_url}/{message_id}",
                    headers=self.headers,
                ) as response:
                    response_data = await response.json()

                    if response.status == 200:
                        return {
                            "success": True,
                            "status": response_data.get("status"),
                            "timestamp": response_data.get("timestamp"),
                        }
                    else:
                        return {
                            "success": False,
                            "error": response_data.get("error", {}).get(
                                "message", "Unknown error"
                            ),
                        }

        except Exception as e:
            logger.error(f"Failed to get WhatsApp message status: {e}")
            return {"success": False, "error": str(e)}

    async def verify_webhook(self, verify_token: str, challenge: str) -> Optional[str]:
        """
        Verify WhatsApp webhook.

        Args:
            verify_token: Token to verify
            challenge: Challenge string from WhatsApp

        Returns:
            Challenge string if verification successful, None otherwise
        """
        if verify_token == self.settings.whatsapp_verify_token:
            return challenge
        return None

    async def process_webhook_message(
        self, webhook_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Process incoming WhatsApp webhook message.

        Args:
            webhook_data: Webhook payload from WhatsApp

        Returns:
            Dict with processed message information
        """
        try:
            entry = webhook_data.get("entry", [{}])[0]
            changes = entry.get("changes", [{}])[0]
            value = changes.get("value", {})

            # Process messages
            messages = value.get("messages", [])
            if messages:
                message = messages[0]
                return {
                    "type": "message",
                    "from": message.get("from"),
                    "id": message.get("id"),
                    "timestamp": message.get("timestamp"),
                    "text": message.get("text", {}).get("body"),
                    "message_type": message.get("type"),
                }

            # Process status updates
            statuses = value.get("statuses", [])
            if statuses:
                status = statuses[0]
                return {
                    "type": "status",
                    "id": status.get("id"),
                    "status": status.get("status"),
                    "timestamp": status.get("timestamp"),
                    "recipient_id": status.get("recipient_id"),
                }

            return {"type": "unknown", "data": webhook_data}

        except Exception as e:
            logger.error(f"Failed to process WhatsApp webhook: {e}")
            return {"type": "error", "error": str(e)}

    async def get_business_profile(self) -> Dict[str, Any]:
        """
        Get WhatsApp Business profile information.

        Returns:
            Dict with business profile data
        """
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    f"{self.base_url}",
                    headers=self.headers,
                    params={"fields": "name,status,quality_rating,verified_name"},
                ) as response:
                    response_data = await response.json()

                    if response.status == 200:
                        return {"success": True, "profile": response_data}
                    else:
                        return {
                            "success": False,
                            "error": response_data.get("error", {}).get(
                                "message", "Unknown error"
                            ),
                        }

        except Exception as e:
            logger.error(f"Failed to get WhatsApp business profile: {e}")
            return {"success": False, "error": str(e)}

    async def send_dominican_template(
        self,
        to: str,
        template_key: str,
        parameters: List[str],
        notification_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Send a Dominican Republic specific template message.

        Args:
            to: Recipient phone number
            template_key: Key for the Dominican template
            parameters: List of parameters for the template
            notification_id: Optional notification ID for tracking

        Returns:
            Dict with message ID and status
        """
        if template_key not in self.dominican_templates:
            raise WhatsAppError(f"Template '{template_key}' not found")

        template_info = self.dominican_templates[template_key]

        # Format parameters for WhatsApp API
        formatted_params = []
        for i, param in enumerate(parameters, 1):
            formatted_params.append({"type": "text", "text": str(param)})

        components = []
        if formatted_params:
            components.append({"type": "body", "parameters": formatted_params})

        result = await self.send_template_message(
            to=to,
            template_name=template_info["name"],
            language_code=template_info["language"],
            parameters=formatted_params,
        )

        # Track delivery if notification_id provided
        if notification_id and result.get("success"):
            await self._track_message_delivery(
                notification_id=notification_id,
                whatsapp_message_id=result.get("message_id"),
                phone_number=to,
            )

        return result

    async def handle_opt_in(
        self, user_id: str, phone_number: str, source: str = "web"
    ) -> Dict[str, Any]:
        """
        Handle WhatsApp opt-in for a user.

        Args:
            user_id: User ID
            phone_number: User's WhatsApp number
            source: Source of opt-in (web, mobile, etc.)

        Returns:
            Dict with opt-in result
        """
        try:
            async with get_db_session() as db:
                # Update user's WhatsApp number and preferences
                user_result = await db.execute(select(User).where(User.id == user_id))
                user = user_result.scalar_one_or_none()

                if not user:
                    return {"success": False, "error": "User not found"}

                # Format phone number
                formatted_phone = self.format_dominican_phone(phone_number)

                # Update user
                user.whatsapp_number = formatted_phone
                user.whatsapp_opt_in = True
                user.whatsapp_opt_in_date = datetime.utcnow()
                user.whatsapp_opt_in_source = source

                # Update notification preferences
                if user.notification_preferences:
                    user.notification_preferences.whatsapp_enabled = True

                await db.commit()

                # Send welcome message
                welcome_result = await self.send_dominican_template(
                    to=formatted_phone,
                    template_key="welcome_optin",
                    parameters=[
                        user.first_name or "Usuario",
                        f"https://nicehouse.do/preferences?user_id={user_id}",
                    ],
                )

                logger.info(f"WhatsApp opt-in successful for user {user_id}")

                return {
                    "success": True,
                    "phone_number": formatted_phone,
                    "welcome_sent": welcome_result.get("success", False),
                }

        except Exception as e:
            logger.error(f"Failed to handle WhatsApp opt-in: {e}")
            return {"success": False, "error": str(e)}

    async def handle_opt_out(
        self, user_id: str, reason: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Handle WhatsApp opt-out for a user.

        Args:
            user_id: User ID
            reason: Optional reason for opt-out

        Returns:
            Dict with opt-out result
        """
        try:
            async with get_db_session() as db:
                user_result = await db.execute(select(User).where(User.id == user_id))
                user = user_result.scalar_one_or_none()

                if not user:
                    return {"success": False, "error": "User not found"}

                # Update user preferences
                user.whatsapp_opt_in = False
                user.whatsapp_opt_out_date = datetime.utcnow()
                user.whatsapp_opt_out_reason = reason

                # Update notification preferences
                if user.notification_preferences:
                    user.notification_preferences.whatsapp_enabled = False

                await db.commit()

                logger.info(f"WhatsApp opt-out successful for user {user_id}")

                return {
                    "success": True,
                    "message": "Successfully opted out of WhatsApp notifications",
                }

        except Exception as e:
            logger.error(f"Failed to handle WhatsApp opt-out: {e}")
            return {"success": False, "error": str(e)}

    async def get_delivery_status(self, notification_id: str) -> Dict[str, Any]:
        """
        Get delivery status for a WhatsApp notification.

        Args:
            notification_id: Notification ID

        Returns:
            Dict with delivery status
        """
        try:
            async with get_db_session() as db:
                notification_result = await db.execute(
                    select(Notification).where(Notification.id == notification_id)
                )
                notification = notification_result.scalar_one_or_none()

                if not notification:
                    return {"success": False, "error": "Notification not found"}

                # Get WhatsApp message status if external_id exists
                status_info = {
                    "notification_id": notification_id,
                    "status": notification.status.value,
                    "sent_at": (
                        notification.sent_at.isoformat()
                        if notification.sent_at
                        else None
                    ),
                    "delivered_at": (
                        notification.delivered_at.isoformat()
                        if notification.delivered_at
                        else None
                    ),
                    "failed_at": (
                        notification.failed_at.isoformat()
                        if notification.failed_at
                        else None
                    ),
                }

                if notification.external_id:
                    whatsapp_status = await self.get_message_status(
                        notification.external_id
                    )
                    status_info["whatsapp_status"] = whatsapp_status

                return {"success": True, "status": status_info}

        except Exception as e:
            logger.error(f"Failed to get delivery status: {e}")
            return {"success": False, "error": str(e)}

    async def _track_message_delivery(
        self, notification_id: str, whatsapp_message_id: str, phone_number: str
    ) -> None:
        """
        Track WhatsApp message delivery.

        Args:
            notification_id: Notification ID
            whatsapp_message_id: WhatsApp message ID
            phone_number: Recipient phone number
        """
        try:
            async with get_db_session() as db:
                notification_result = await db.execute(
                    select(Notification).where(Notification.id == notification_id)
                )
                notification = notification_result.scalar_one_or_none()

                if notification:
                    notification.external_id = whatsapp_message_id
                    notification.extra_metadata = notification.extra_metadata or {}
                    notification.extra_metadata.update(
                        {
                            "whatsapp_phone": phone_number,
                            "tracking_started": datetime.utcnow().isoformat(),
                        }
                    )
                    await db.commit()

        except Exception as e:
            logger.error(f"Failed to track message delivery: {e}")

    async def process_delivery_receipt(
        self, webhook_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Process WhatsApp delivery receipt webhook.

        Args:
            webhook_data: Webhook data from WhatsApp

        Returns:
            Dict with processing result
        """
        try:
            processed = await self.process_webhook_message(webhook_data)

            if processed.get("type") == "status":
                message_id = processed.get("id")
                status = processed.get("status")
                timestamp = processed.get("timestamp")

                if message_id and status:
                    await self._update_notification_status(
                        message_id, status, timestamp
                    )

                    return {
                        "success": True,
                        "message_id": message_id,
                        "status": status,
                        "updated": True,
                    }

            return {"success": True, "updated": False}

        except Exception as e:
            logger.error(f"Failed to process delivery receipt: {e}")
            return {"success": False, "error": str(e)}

    async def _update_notification_status(
        self, whatsapp_message_id: str, status: str, timestamp: Optional[str] = None
    ) -> None:
        """
        Update notification status based on WhatsApp delivery receipt.

        Args:
            whatsapp_message_id: WhatsApp message ID
            status: Delivery status from WhatsApp
            timestamp: Timestamp of status update
        """
        try:
            async with get_db_session() as db:
                notification_result = await db.execute(
                    select(Notification).where(
                        Notification.external_id == whatsapp_message_id
                    )
                )
                notification = notification_result.scalar_one_or_none()

                if not notification:
                    return

                status_time = None
                if timestamp:
                    try:
                        status_time = datetime.fromtimestamp(int(timestamp))
                    except (ValueError, TypeError):
                        status_time = datetime.utcnow()
                else:
                    status_time = datetime.utcnow()

                # Map WhatsApp status to our notification status
                if status == "sent":
                    notification.status = NotificationStatus.SENT
                    if not notification.sent_at:
                        notification.sent_at = status_time
                elif status == "delivered":
                    notification.status = NotificationStatus.DELIVERED
                    notification.delivered_at = status_time
                elif status == "read":
                    # WhatsApp read receipt
                    notification.read_at = status_time
                elif status == "failed":
                    notification.status = NotificationStatus.FAILED
                    notification.failed_at = status_time

                # Update metadata
                notification.extra_metadata = notification.extra_metadata or {}
                notification.extra_metadata.update(
                    {
                        "whatsapp_status": status,
                        "last_status_update": status_time.isoformat(),
                    }
                )

                await db.commit()

        except Exception as e:
            logger.error(f"Failed to update notification status: {e}")

    def format_dominican_phone(self, phone: str) -> str:
        """
        Format Dominican Republic phone number for WhatsApp.

        Args:
            phone: Phone number in various formats

        Returns:
            Formatted phone number with country code
        """
        # Remove all non-digit characters
        clean_phone = "".join(filter(str.isdigit, phone))

        # Handle Dominican Republic numbers
        if len(clean_phone) == 10 and clean_phone.startswith(("809", "829", "849")):
            # Already has area code
            return f"1{clean_phone}"
        elif len(clean_phone) == 7:
            # Add default area code (809)
            return f"1809{clean_phone}"
        elif len(clean_phone) == 11 and clean_phone.startswith("1"):
            # Already has country code
            return clean_phone
        else:
            # Return as is, might be international
            return clean_phone

    def verify_webhook_signature(self, payload: str, signature: str) -> bool:
        """
        Verify WhatsApp webhook signature for security.

        Args:
            payload: Raw webhook payload
            signature: Signature from WhatsApp

        Returns:
            True if signature is valid
        """
        if not self.settings.whatsapp_app_secret:
            logger.warning(
                "WhatsApp app secret not configured, skipping signature verification"
            )
            return True

        try:
            # Remove 'sha256=' prefix if present
            if signature.startswith("sha256="):
                signature = signature[7:]

            # Calculate expected signature
            expected_signature = hmac.new(
                self.settings.whatsapp_app_secret.encode(),
                payload.encode(),
                hashlib.sha256,
            ).hexdigest()

            return hmac.compare_digest(signature, expected_signature)

        except Exception as e:
            logger.error(f"Failed to verify webhook signature: {e}")
            return False


# Global WhatsApp service instance
whatsapp_service = WhatsAppService()
