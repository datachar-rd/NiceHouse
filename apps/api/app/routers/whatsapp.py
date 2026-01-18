"""WhatsApp notification endpoints."""

import logging
from typing import Any, Dict, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from ..auth.dependencies import get_current_user
from ..database import get_db
from ..models.user import User
from ..services.whatsapp_service import whatsapp_service
from ..utils.exceptions import NiceHouseError

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/whatsapp", tags=["whatsapp"])


class WhatsAppOptInRequest(BaseModel):
    """Request model for WhatsApp opt-in."""

    phone_number: str = Field(..., description="WhatsApp phone number")
    source: str = Field(default="web", description="Source of opt-in")


class WhatsAppOptOutRequest(BaseModel):
    """Request model for WhatsApp opt-out."""

    reason: Optional[str] = Field(None, description="Reason for opt-out")


class WhatsAppTestMessageRequest(BaseModel):
    """Request model for sending test WhatsApp message."""

    template_key: str = Field(..., description="Template key to use")
    parameters: list[str] = Field(default=[], description="Template parameters")


@router.post("/opt-in")
async def opt_in_whatsapp(
    request: WhatsAppOptInRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> Dict[str, Any]:
    """
    Opt user in to WhatsApp notifications.

    This endpoint allows users to opt in to receive notifications via WhatsApp.
    It validates the phone number format for Dominican Republic and sends a welcome message.
    """
    try:
        result = await whatsapp_service.handle_opt_in(
            user_id=str(current_user.id),
            phone_number=request.phone_number,
            source=request.source,
        )

        if not result["success"]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, detail=result["error"]
            )

        return {
            "success": True,
            "message": "Successfully opted in to WhatsApp notifications",
            "phone_number": result["phone_number"],
            "welcome_sent": result["welcome_sent"],
        }

    except NiceHouseError as e:
        logger.error(f"WhatsApp opt-in error: {e}")
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        logger.error(f"Unexpected error during WhatsApp opt-in: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to opt in to WhatsApp notifications",
        )


@router.post("/opt-out")
async def opt_out_whatsapp(
    request: WhatsAppOptOutRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> Dict[str, Any]:
    """
    Opt user out of WhatsApp notifications.

    This endpoint allows users to opt out of WhatsApp notifications.
    The reason is optional but helps improve the service.
    """
    try:
        result = await whatsapp_service.handle_opt_out(
            user_id=str(current_user.id), reason=request.reason
        )

        if not result["success"]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, detail=result["error"]
            )

        return {
            "success": True,
            "message": "Successfully opted out of WhatsApp notifications",
        }

    except NiceHouseError as e:
        logger.error(f"WhatsApp opt-out error: {e}")
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        logger.error(f"Unexpected error during WhatsApp opt-out: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to opt out of WhatsApp notifications",
        )


@router.get("/status")
async def get_whatsapp_status(
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    """
    Get user's WhatsApp notification status.

    Returns the current opt-in status and phone number for WhatsApp notifications.
    """
    return {
        "opted_in": current_user.whatsapp_opt_in,
        "phone_number": current_user.whatsapp_number,
        "opt_in_date": (
            current_user.whatsapp_opt_in_date.isoformat()
            if current_user.whatsapp_opt_in_date
            else None
        ),
        "opt_in_source": current_user.whatsapp_opt_in_source,
        "opt_out_date": (
            current_user.whatsapp_opt_out_date.isoformat()
            if current_user.whatsapp_opt_out_date
            else None
        ),
        "opt_out_reason": current_user.whatsapp_opt_out_reason,
    }


@router.post("/test-message")
async def send_test_message(
    request: WhatsAppTestMessageRequest, current_user: User = Depends(get_current_user)
) -> Dict[str, Any]:
    """
    Send a test WhatsApp message to the current user.

    This endpoint is for testing WhatsApp templates and delivery.
    User must be opted in to WhatsApp notifications.
    """
    if not current_user.whatsapp_opt_in or not current_user.whatsapp_number:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User is not opted in to WhatsApp notifications",
        )

    try:
        result = await whatsapp_service.send_dominican_template(
            to=current_user.whatsapp_number,
            template_key=request.template_key,
            parameters=request.parameters,
        )

        if not result["success"]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=result.get("error", "Failed to send test message"),
            )

        return {
            "success": True,
            "message": "Test message sent successfully",
            "message_id": result.get("message_id"),
        }

    except NiceHouseError as e:
        logger.error(f"WhatsApp test message error: {e}")
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        logger.error(f"Unexpected error sending test message: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to send test message",
        )


@router.get("/delivery-status/{notification_id}")
async def get_delivery_status(
    notification_id: UUID, current_user: User = Depends(get_current_user)
) -> Dict[str, Any]:
    """
    Get delivery status for a WhatsApp notification.

    Returns detailed delivery information including WhatsApp-specific status.
    """
    try:
        result = await whatsapp_service.get_delivery_status(str(notification_id))

        if not result["success"]:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail=result["error"]
            )

        return result["status"]

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting delivery status: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get delivery status",
        )


@router.get("/templates")
async def get_available_templates() -> Dict[str, Any]:
    """
    Get list of available WhatsApp templates for Dominican market.

    Returns template information including required parameters.
    """
    templates = {}

    for key, template_info in whatsapp_service.dominican_templates.items():
        # Extract parameter count from template body
        body_text = ""
        for component in template_info.get("components", []):
            if component.get("type") == "BODY":
                body_text = component.get("text", "")
                break

        # Count parameters ({{1}}, {{2}}, etc.)
        import re

        param_matches = re.findall(r"\{\{(\d+)\}\}", body_text)
        param_count = len(set(param_matches)) if param_matches else 0

        templates[key] = {
            "name": template_info["name"],
            "language": template_info["language"],
            "category": template_info["category"],
            "parameter_count": param_count,
            "description": f"Dominican Republic template for {key.replace('_', ' ')}",
        }

    return {"templates": templates, "total": len(templates)}


@router.post("/webhook")
async def whatsapp_webhook(request: Request) -> PlainTextResponse:
    """
    Handle WhatsApp webhook for delivery receipts and message status updates.

    This endpoint receives webhooks from WhatsApp Business API to track
    message delivery status and user interactions.
    """
    try:
        # Get raw body for signature verification
        body = await request.body()

        # Get signature from headers
        signature = request.headers.get("X-Hub-Signature-256", "")

        # Verify webhook signature
        if not whatsapp_service.verify_webhook_signature(body.decode(), signature):
            logger.warning("Invalid WhatsApp webhook signature")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid signature"
            )

        # Parse JSON body
        import json

        webhook_data = json.loads(body.decode())

        # Process the webhook
        result = await whatsapp_service.process_delivery_receipt(webhook_data)

        if result["success"]:
            logger.info(f"WhatsApp webhook processed: {result}")
        else:
            logger.error(f"WhatsApp webhook processing failed: {result}")

        return PlainTextResponse("OK", status_code=200)

    except json.JSONDecodeError:
        logger.error("Invalid JSON in WhatsApp webhook")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid JSON"
        )
    except Exception as e:
        logger.error(f"WhatsApp webhook error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Webhook processing failed",
        )


@router.get("/webhook")
async def verify_whatsapp_webhook(
    hub_mode: str = None, hub_challenge: str = None, hub_verify_token: str = None
) -> PlainTextResponse:
    """
    Verify WhatsApp webhook endpoint.

    This endpoint is called by WhatsApp to verify the webhook URL.
    """
    try:
        if hub_mode == "subscribe":
            challenge = await whatsapp_service.verify_webhook(
                hub_verify_token, hub_challenge
            )
            if challenge:
                return PlainTextResponse(challenge, status_code=200)

        logger.warning(
            f"WhatsApp webhook verification failed: mode={hub_mode}, token={hub_verify_token}"
        )
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Verification failed"
        )

    except Exception as e:
        logger.error(f"WhatsApp webhook verification error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Verification failed",
        )
