"""Chat API endpoints for real-time messaging system."""

import logging
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from fastapi.responses import JSONResponse
from sqlalchemy import and_, desc, func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload, selectinload

from ..auth.dependencies import get_current_user
from ..database import get_db
from ..models.chat import (
    ChatReport,
    Conversation,
    ConversationStatus,
    Message,
    MessageAttachment,
    MessageReaction,
    MessageType,
)
from ..models.property import Property
from ..models.user import User
from ..schemas.chat import (
    ChatReportCreate,
    ChatReportResponse,
    ConversationCreate,
    ConversationList,
    ConversationResponse,
    MessageCreate,
    MessageList,
    MessageReactionCreate,
    MessageReactionResponse,
    MessageResponse,
)
from ..services.admin_moderation_service import AdminAction, admin_moderation_service
from ..services.chat_moderation_service import ModerationAction, chat_moderation_service
from ..services.file_upload import upload_chat_file
from ..services.message_encryption_service import (
    EncryptionType,
    message_encryption_service,
)
from ..services.user_blocking_service import BlockReason, user_blocking_service
from ..utils.exceptions import NiceHouseError
from ..websocket_server import (
    broadcast_to_conversation,
    get_conversation_participants_online_status,
)

logger = logging.getLogger(__name__)

router = APIRouter(tags=["Chat"])


class ChatError(NiceHouseError):
    """Chat-specific errors."""

    pass


class ChatPermissionError(ChatError):
    """User lacks permission for chat action."""

    error_code = "CHAT_PERMISSION_DENIED"


class ConversationNotFoundError(ChatError):
    """Conversation not found."""

    error_code = "CONVERSATION_NOT_FOUND"


class MessageNotFoundError(ChatError):
    """Message not found."""

    error_code = "MESSAGE_NOT_FOUND"


@router.post("/conversations", response_model=ConversationResponse)
async def create_conversation(
    conversation_data: ConversationCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Create a new conversation about a property."""

    # Verify property exists
    property_result = await db.execute(
        select(Property).where(
            Property.id == conversation_data.property_id, Property.is_deleted == False
        )
    )
    property_obj = property_result.scalar_one_or_none()

    if not property_obj:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Property not found"
        )

    # Get property owner
    owner_id = property_obj.owner_id

    # Can't start conversation with yourself
    if owner_id == current_user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot start conversation with yourself",
        )

    # Check if conversation already exists
    existing_conv = await db.execute(
        select(Conversation).where(
            Conversation.property_id == conversation_data.property_id,
            Conversation.is_deleted == False,
            or_(
                and_(
                    Conversation.participant_1_id == current_user.id,
                    Conversation.participant_2_id == owner_id,
                ),
                and_(
                    Conversation.participant_1_id == owner_id,
                    Conversation.participant_2_id == current_user.id,
                ),
            ),
        )
    )
    existing_conversation = existing_conv.scalar_one_or_none()

    if existing_conversation:
        # Return existing conversation
        return ConversationResponse.from_orm(existing_conversation)

    # Create new conversation
    conversation = Conversation(
        property_id=conversation_data.property_id,
        participant_1_id=current_user.id,
        participant_2_id=owner_id,
        subject=conversation_data.subject,
    )

    db.add(conversation)
    await db.commit()
    await db.refresh(conversation)

    # Load relationships for response
    await db.refresh(conversation, ["property", "participant_1", "participant_2"])

    logger.info(
        f"Conversation created: {conversation.id} between {current_user.id} and {owner_id}"
    )

    return ConversationResponse.from_orm(conversation)


@router.get("/conversations", response_model=ConversationList)
async def get_user_conversations(
    limit: int = Query(default=20, le=100),
    offset: int = Query(default=0, ge=0),
    status_filter: Optional[ConversationStatus] = Query(default=None),
    has_unread: Optional[bool] = Query(
        default=None, description="Filter by unread messages"
    ),
    property_id: Optional[UUID] = Query(default=None, description="Filter by property"),
    created_after: Optional[datetime] = Query(
        default=None, description="Filter conversations created after date"
    ),
    created_before: Optional[datetime] = Query(
        default=None, description="Filter conversations created before date"
    ),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get user's conversations with pagination."""

    # Build query
    query = select(Conversation).where(
        or_(
            Conversation.participant_1_id == current_user.id,
            Conversation.participant_2_id == current_user.id,
        ),
        Conversation.is_deleted == False,
    )

    if status_filter:
        query = query.where(Conversation.status == status_filter)

    # Add unread messages filter
    if has_unread is not None:
        if has_unread:
            query = query.where(
                or_(
                    and_(
                        Conversation.participant_1_id == current_user.id,
                        Conversation.unread_count_participant_1 > 0,
                    ),
                    and_(
                        Conversation.participant_2_id == current_user.id,
                        Conversation.unread_count_participant_2 > 0,
                    ),
                )
            )
        else:
            query = query.where(
                and_(
                    or_(
                        Conversation.participant_1_id != current_user.id,
                        Conversation.unread_count_participant_1 == 0,
                    ),
                    or_(
                        Conversation.participant_2_id != current_user.id,
                        Conversation.unread_count_participant_2 == 0,
                    ),
                )
            )

    # Add property filter
    if property_id:
        query = query.where(Conversation.property_id == property_id)

    # Add date filters
    if created_after:
        query = query.where(Conversation.created_at >= created_after)

    if created_before:
        query = query.where(Conversation.created_at <= created_before)

    # Add ordering and pagination
    query = query.order_by(
        desc(Conversation.last_message_at), desc(Conversation.created_at)
    )
    query = query.offset(offset).limit(limit)

    # Load with relationships
    query = query.options(
        joinedload(Conversation.property),
        joinedload(Conversation.participant_1),
        joinedload(Conversation.participant_2),
    )

    result = await db.execute(query)
    conversations = result.scalars().all()

    # Get total count
    count_query = select(func.count(Conversation.id)).where(
        or_(
            Conversation.participant_1_id == current_user.id,
            Conversation.participant_2_id == current_user.id,
        ),
        Conversation.is_deleted == False,
    )

    if status_filter:
        count_query = count_query.where(Conversation.status == status_filter)

    # Apply same filters to count query
    if has_unread is not None:
        if has_unread:
            count_query = count_query.where(
                or_(
                    and_(
                        Conversation.participant_1_id == current_user.id,
                        Conversation.unread_count_participant_1 > 0,
                    ),
                    and_(
                        Conversation.participant_2_id == current_user.id,
                        Conversation.unread_count_participant_2 > 0,
                    ),
                )
            )
        else:
            count_query = count_query.where(
                and_(
                    or_(
                        Conversation.participant_1_id != current_user.id,
                        Conversation.unread_count_participant_1 == 0,
                    ),
                    or_(
                        Conversation.participant_2_id != current_user.id,
                        Conversation.unread_count_participant_2 == 0,
                    ),
                )
            )

    if property_id:
        count_query = count_query.where(Conversation.property_id == property_id)

    if created_after:
        count_query = count_query.where(Conversation.created_at >= created_after)

    if created_before:
        count_query = count_query.where(Conversation.created_at <= created_before)

    total_result = await db.execute(count_query)
    total = total_result.scalar()

    return ConversationList(
        conversations=[ConversationResponse.from_orm(conv) for conv in conversations],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("/conversations/{conversation_id}", response_model=ConversationResponse)
async def get_conversation(
    conversation_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get a specific conversation."""

    result = await db.execute(
        select(Conversation)
        .where(
            Conversation.id == conversation_id,
            Conversation.is_deleted == False,
            or_(
                Conversation.participant_1_id == current_user.id,
                Conversation.participant_2_id == current_user.id,
            ),
        )
        .options(
            joinedload(Conversation.property),
            joinedload(Conversation.participant_1),
            joinedload(Conversation.participant_2),
        )
    )
    conversation = result.scalar_one_or_none()

    if not conversation:
        raise ConversationNotFoundError("Conversation not found or access denied")

    return ConversationResponse.from_orm(conversation)


@router.post(
    "/conversations/{conversation_id}/messages", response_model=MessageResponse
)
async def send_message(
    conversation_id: UUID,
    message_data: MessageCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Send a message in a conversation with moderation and security checks."""

    # Verify conversation access
    conv_result = await db.execute(
        select(Conversation).where(
            Conversation.id == conversation_id,
            Conversation.is_deleted == False,
            or_(
                Conversation.participant_1_id == current_user.id,
                Conversation.participant_2_id == current_user.id,
            ),
        )
    )
    conversation = conv_result.scalar_one_or_none()

    if not conversation:
        raise ConversationNotFoundError("Conversation not found or access denied")

    if conversation.status == ConversationStatus.BLOCKED:
        raise ChatPermissionError("Cannot send messages to blocked conversation")

    # Get other participant ID
    other_participant_id = conversation.get_other_participant_id(current_user.id)
    if not other_participant_id:
        raise ChatPermissionError("Invalid conversation participant")

    # Check if user is blocked by the other participant
    block_status = await user_blocking_service.is_user_blocked(
        other_participant_id, current_user.id, conversation_id
    )
    if block_status["is_blocked"]:
        raise ChatPermissionError("You are blocked by this user")

    # Moderate message content
    moderation_result = await chat_moderation_service.moderate_message(
        content=message_data.content,
        user_id=str(current_user.id),
        conversation_id=str(conversation_id),
        message_type=message_data.message_type,
        metadata=message_data.metadata,
        db=db,
    )

    # Handle moderation actions
    if moderation_result.action == ModerationAction.BLOCK:
        raise ChatPermissionError(
            f"Message blocked: {'; '.join(moderation_result.reasons)}"
        )

    # Encrypt message content if it contains sensitive information
    encrypted_content = message_data.content
    encryption_metadata = {}

    # Check if message should be encrypted (contains phone numbers, emails, etc.)
    if await _should_encrypt_message(message_data.content):
        try:
            encryption_result = (
                await message_encryption_service.encrypt_message_symmetric(
                    message_data.content,
                    str(conversation_id),
                    str(current_user.id),
                    str(other_participant_id),
                )
            )
            encrypted_content = encryption_result["encrypted_content"]
            encryption_metadata = {
                "encrypted": True,
                "encryption_type": encryption_result["encryption_type"],
                "iv": encryption_result["iv"],
                "key_id": encryption_result["key_id"],
            }
        except Exception as e:
            logger.warning(f"Failed to encrypt message: {e}")
            # Continue with unencrypted message

    # Create message
    message = Message(
        conversation_id=conversation_id,
        sender_id=current_user.id,
        message_type=message_data.message_type,
        content=encrypted_content,
        metadata={
            **(message_data.metadata or {}),
            **encryption_metadata,
            "moderation": {
                "confidence": moderation_result.confidence,
                "action": moderation_result.action.value,
                "reasons": moderation_result.reasons,
            },
        },
    )

    # Apply moderation flags if needed
    if moderation_result.action == ModerationAction.FLAG:
        message.is_flagged = True
        message.flagged_reason = "; ".join(moderation_result.reasons)
    elif moderation_result.action == ModerationAction.QUARANTINE:
        message.is_flagged = True
        message.flagged_reason = "Quarantined: " + "; ".join(moderation_result.reasons)
        # Don't broadcast quarantined messages

    db.add(message)

    # Update conversation last message timestamp
    conversation.last_message_at = datetime.utcnow()

    # Update unread count for the other participant
    if conversation.participant_1_id == current_user.id:
        conversation.unread_count_participant_2 += 1
    else:
        conversation.unread_count_participant_1 += 1

    await db.commit()
    await db.refresh(message)

    # Load relationships
    await db.refresh(message, ["sender"])

    # Apply post-send moderation actions
    if moderation_result.action == ModerationAction.AUTO_DELETE:
        await chat_moderation_service.apply_moderation_action(
            str(message.id), moderation_result.action, moderation_result.reasons, db=db
        )

    # Broadcast via WebSocket (only if not quarantined)
    if moderation_result.action != ModerationAction.QUARANTINE:
        # Decrypt content for broadcast if it was encrypted
        broadcast_content = message_data.content
        if encryption_metadata.get("encrypted"):
            try:
                broadcast_content = (
                    await message_encryption_service.decrypt_message_symmetric(
                        {
                            "encrypted_content": encrypted_content,
                            "iv": encryption_metadata["iv"],
                        },
                        str(conversation_id),
                        str(current_user.id),
                    )
                )
            except Exception as e:
                logger.warning(f"Failed to decrypt for broadcast: {e}")
                broadcast_content = "[Encrypted Message]"

        message_data_ws = {
            "id": str(message.id),
            "conversation_id": str(conversation_id),
            "sender_id": str(current_user.id),
            "sender_name": current_user.full_name,
            "message_type": message.message_type.value,
            "content": broadcast_content,
            "metadata": message_data.metadata or {},
            "created_at": message.created_at.isoformat(),
            "is_read": False,
            "is_flagged": message.is_flagged,
        }

        await broadcast_to_conversation(
            str(conversation_id), "new_message", message_data_ws
        )

    logger.info(
        f"Message sent: {message.id} in conversation {conversation_id} (moderation: {moderation_result.action.value})"
    )

    return MessageResponse.from_orm(message)


@router.get("/conversations/{conversation_id}/messages", response_model=MessageList)
async def get_conversation_messages(
    conversation_id: UUID,
    limit: int = Query(default=50, le=100),
    offset: int = Query(default=0, ge=0),
    before_message_id: Optional[UUID] = Query(default=None),
    message_type: Optional[MessageType] = Query(
        default=None, description="Filter by message type"
    ),
    sender_id: Optional[UUID] = Query(default=None, description="Filter by sender"),
    is_read: Optional[bool] = Query(default=None, description="Filter by read status"),
    created_after: Optional[datetime] = Query(
        default=None, description="Filter messages after date"
    ),
    created_before: Optional[datetime] = Query(
        default=None, description="Filter messages before date"
    ),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get messages from a conversation with pagination."""

    # Verify conversation access
    conv_result = await db.execute(
        select(Conversation).where(
            Conversation.id == conversation_id,
            Conversation.is_deleted == False,
            or_(
                Conversation.participant_1_id == current_user.id,
                Conversation.participant_2_id == current_user.id,
            ),
        )
    )
    conversation = conv_result.scalar_one_or_none()

    if not conversation:
        raise ConversationNotFoundError("Conversation not found or access denied")

    # Build query
    query = select(Message).where(
        Message.conversation_id == conversation_id, Message.is_deleted == False
    )

    # Add cursor-based pagination if before_message_id is provided
    if before_message_id:
        before_msg_result = await db.execute(
            select(Message.created_at).where(Message.id == before_message_id)
        )
        before_timestamp = before_msg_result.scalar_one_or_none()
        if before_timestamp:
            query = query.where(Message.created_at < before_timestamp)

    # Add message type filter
    if message_type:
        query = query.where(Message.message_type == message_type)

    # Add sender filter
    if sender_id:
        query = query.where(Message.sender_id == sender_id)

    # Add read status filter
    if is_read is not None:
        query = query.where(Message.is_read == is_read)

    # Add date filters
    if created_after:
        query = query.where(Message.created_at >= created_after)

    if created_before:
        query = query.where(Message.created_at <= created_before)

    # Add ordering and pagination
    query = query.order_by(desc(Message.created_at))
    query = query.offset(offset).limit(limit)

    # Load with relationships
    query = query.options(
        joinedload(Message.sender),
        selectinload(Message.attachments) if hasattr(Message, "attachments") else None,
    ).filter(query.whereclause)

    result = await db.execute(query)
    messages = result.scalars().all()

    # Get total count with same filters
    count_query = select(func.count(Message.id)).where(
        Message.conversation_id == conversation_id, Message.is_deleted == False
    )

    # Apply same filters to count query
    if message_type:
        count_query = count_query.where(Message.message_type == message_type)

    if sender_id:
        count_query = count_query.where(Message.sender_id == sender_id)

    if is_read is not None:
        count_query = count_query.where(Message.is_read == is_read)

    if created_after:
        count_query = count_query.where(Message.created_at >= created_after)

    if created_before:
        count_query = count_query.where(Message.created_at <= created_before)
    total_result = await db.execute(count_query)
    total = total_result.scalar()

    # Mark messages as read for current user
    await mark_messages_as_read_helper(conversation_id, current_user.id, db)

    return MessageList(
        messages=[MessageResponse.from_orm(msg) for msg in reversed(messages)],
        total=total,
        limit=limit,
        offset=offset,
        conversation_id=conversation_id,
    )


@router.patch("/conversations/{conversation_id}/read")
async def mark_conversation_read(
    conversation_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Mark all messages in conversation as read."""

    # Verify conversation access
    conv_result = await db.execute(
        select(Conversation).where(
            Conversation.id == conversation_id,
            Conversation.is_deleted == False,
            or_(
                Conversation.participant_1_id == current_user.id,
                Conversation.participant_2_id == current_user.id,
            ),
        )
    )
    conversation = conv_result.scalar_one_or_none()

    if not conversation:
        raise ConversationNotFoundError("Conversation not found or access denied")

    await mark_messages_as_read_helper(conversation_id, current_user.id, db)

    return JSONResponse(
        content={"success": True, "message": "Messages marked as read"},
        status_code=status.HTTP_200_OK,
    )


async def mark_messages_as_read_helper(
    conversation_id: UUID, user_id: UUID, db: AsyncSession
):
    """Helper to mark messages as read."""

    # Mark unread messages as read
    await db.execute(
        update(Message)
        .where(
            Message.conversation_id == conversation_id,
            Message.sender_id != user_id,
            Message.is_read == False,
            Message.is_deleted == False,
        )
        .values(is_read=True, read_at=datetime.utcnow())
    )

    # Reset unread count for this user
    conversation_update = {}
    conv_result = await db.execute(
        select(Conversation).where(Conversation.id == conversation_id)
    )
    conversation = conv_result.scalar_one()

    if conversation.participant_1_id == user_id:
        conversation_update["unread_count_participant_1"] = 0
    else:
        conversation_update["unread_count_participant_2"] = 0

    if conversation_update:
        await db.execute(
            update(Conversation)
            .where(Conversation.id == conversation_id)
            .values(**conversation_update)
        )

    await db.commit()

    # Notify via WebSocket
    await broadcast_to_conversation(
        str(conversation_id),
        "messages_read",
        {"conversation_id": str(conversation_id), "reader_id": str(user_id)},
    )


@router.post("/conversations/{conversation_id}/upload", response_model=MessageResponse)
async def upload_message_file(
    conversation_id: UUID,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Upload a file and send as message."""

    # Verify conversation access
    conv_result = await db.execute(
        select(Conversation).where(
            Conversation.id == conversation_id,
            Conversation.is_deleted == False,
            or_(
                Conversation.participant_1_id == current_user.id,
                Conversation.participant_2_id == current_user.id,
            ),
        )
    )
    conversation = conv_result.scalar_one_or_none()

    if not conversation:
        raise ConversationNotFoundError("Conversation not found or access denied")

    if conversation.status == ConversationStatus.BLOCKED:
        raise ChatPermissionError("Cannot send files to blocked conversation")

    # Upload file
    file_info = await upload_chat_file(file, current_user.id)

    # Determine message type
    message_type = (
        MessageType.IMAGE
        if file_info["mime_type"].startswith("image/")
        else MessageType.FILE
    )

    # Create message with file
    message = Message(
        conversation_id=conversation_id,
        sender_id=current_user.id,
        message_type=message_type,
        content=file_info["filename"],
        metadata={"file_info": file_info, "original_filename": file.filename},
    )

    db.add(message)

    # Update conversation
    conversation.last_message_at = datetime.utcnow()
    if conversation.participant_1_id == current_user.id:
        conversation.unread_count_participant_2 += 1
    else:
        conversation.unread_count_participant_1 += 1

    await db.commit()
    await db.refresh(message)
    await db.refresh(message, ["sender"])

    # Broadcast via WebSocket
    message_data_ws = {
        "id": str(message.id),
        "conversation_id": str(conversation_id),
        "sender_id": str(current_user.id),
        "sender_name": current_user.full_name,
        "message_type": message.message_type.value,
        "content": message.content,
        "metadata": message.metadata,
        "created_at": message.created_at.isoformat(),
        "is_read": False,
    }

    await broadcast_to_conversation(
        str(conversation_id), "new_message", message_data_ws
    )

    logger.info(f"File message sent: {message.id} in conversation {conversation_id}")

    return MessageResponse.from_orm(message)


@router.patch("/conversations/{conversation_id}/archive")
async def archive_conversation(
    conversation_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Archive a conversation for the current user."""

    # Verify conversation access
    conv_result = await db.execute(
        select(Conversation).where(
            Conversation.id == conversation_id,
            Conversation.is_deleted == False,
            or_(
                Conversation.participant_1_id == current_user.id,
                Conversation.participant_2_id == current_user.id,
            ),
        )
    )
    conversation = conv_result.scalar_one_or_none()

    if not conversation:
        raise ConversationNotFoundError("Conversation not found or access denied")

    # Archive for current user
    if conversation.participant_1_id == current_user.id:
        conversation.archived_by_participant_1 = True
    else:
        conversation.archived_by_participant_2 = True

    await db.commit()

    return JSONResponse(
        content={"success": True, "message": "Conversation archived"},
        status_code=status.HTTP_200_OK,
    )


@router.patch("/conversations/{conversation_id}/block")
async def block_conversation(
    conversation_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Block a conversation."""

    # Verify conversation access
    conv_result = await db.execute(
        select(Conversation).where(
            Conversation.id == conversation_id,
            Conversation.is_deleted == False,
            or_(
                Conversation.participant_1_id == current_user.id,
                Conversation.participant_2_id == current_user.id,
            ),
        )
    )
    conversation = conv_result.scalar_one_or_none()

    if not conversation:
        raise ConversationNotFoundError("Conversation not found or access denied")

    # Block conversation
    conversation.status = ConversationStatus.BLOCKED
    conversation.blocked_by = current_user.id
    conversation.blocked_at = datetime.utcnow()

    await db.commit()

    # Notify other participant via WebSocket
    await broadcast_to_conversation(
        str(conversation_id),
        "conversation_blocked",
        {"conversation_id": str(conversation_id), "blocked_by": str(current_user.id)},
    )

    logger.info(f"Conversation {conversation_id} blocked by {current_user.id}")

    return JSONResponse(
        content={"success": True, "message": "Conversation blocked"},
        status_code=status.HTTP_200_OK,
    )


@router.post("/reports", response_model=ChatReportResponse)
async def report_chat_abuse(
    report_data: ChatReportCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Report inappropriate chat behavior."""

    # Verify the reported user exists
    user_result = await db.execute(
        select(User).where(
            User.id == report_data.reported_user_id, User.is_deleted == False
        )
    )
    reported_user = user_result.scalar_one_or_none()

    if not reported_user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Reported user not found"
        )

    # Can't report yourself
    if reported_user.id == current_user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Cannot report yourself"
        )

    # Verify message or conversation exists if specified
    if report_data.message_id:
        msg_result = await db.execute(
            select(Message).where(
                Message.id == report_data.message_id, Message.is_deleted == False
            )
        )
        message = msg_result.scalar_one_or_none()
        if not message:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Message not found"
            )

    if report_data.conversation_id:
        conv_result = await db.execute(
            select(Conversation).where(
                Conversation.id == report_data.conversation_id,
                Conversation.is_deleted == False,
            )
        )
        conversation = conv_result.scalar_one_or_none()
        if not conversation:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found"
            )

    # Create report
    report = ChatReport(
        reporter_id=current_user.id,
        reported_user_id=report_data.reported_user_id,
        message_id=report_data.message_id,
        conversation_id=report_data.conversation_id,
        report_type=report_data.report_type,
        description=report_data.description,
    )

    db.add(report)
    await db.commit()
    await db.refresh(report)

    logger.info(
        f"Chat report created: {report.id} by {current_user.id} against {reported_user.id}"
    )

    return ChatReportResponse.from_orm(report)


@router.post("/messages/{message_id}/react", response_model=MessageReactionResponse)
async def react_to_message(
    message_id: UUID,
    reaction_data: MessageReactionCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Add or update reaction to a message."""

    # Verify message exists and user has access
    msg_result = await db.execute(
        select(Message)
        .join(Conversation)
        .where(
            Message.id == message_id,
            Message.is_deleted == False,
            Conversation.is_deleted == False,
            or_(
                Conversation.participant_1_id == current_user.id,
                Conversation.participant_2_id == current_user.id,
            ),
        )
    )
    message = msg_result.scalar_one_or_none()

    if not message:
        raise MessageNotFoundError("Message not found or access denied")

    # Check for existing reaction
    existing_reaction = await db.execute(
        select(MessageReaction).where(
            MessageReaction.message_id == message_id,
            MessageReaction.user_id == current_user.id,
            MessageReaction.is_deleted == False,
        )
    )
    reaction = existing_reaction.scalar_one_or_none()

    if reaction:
        # Update existing reaction
        reaction.reaction_type = reaction_data.reaction_type
        reaction.updated_at = datetime.utcnow()
    else:
        # Create new reaction
        reaction = MessageReaction(
            message_id=message_id,
            user_id=current_user.id,
            reaction_type=reaction_data.reaction_type,
        )
        db.add(reaction)

    await db.commit()
    await db.refresh(reaction)

    # Broadcast reaction via WebSocket
    await broadcast_to_conversation(
        str(message.conversation_id),
        "message_reaction",
        {
            "message_id": str(message_id),
            "user_id": str(current_user.id),
            "reaction_type": reaction_data.reaction_type,
            "reaction_id": str(reaction.id),
        },
    )

    return MessageReactionResponse.from_orm(reaction)


async def _should_encrypt_message(content: str) -> bool:
    """Check if message content should be encrypted."""
    import re

    # Patterns that indicate sensitive information
    sensitive_patterns = [
        r"\b\d{3}[-.\s]?\d{3}[-.\s]?\d{4}\b",  # Phone numbers
        r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b",  # Email addresses
        r"\b\d{4}[-\s]?\d{4}[-\s]?\d{4}[-\s]?\d{4}\b",  # Credit card numbers
        r"\b\d{3}-\d{2}-\d{4}\b",  # SSN format
        r"\bcédula\s*:?\s*\d{3}-?\d{7}-?\d{1}\b",  # Dominican cedula
        r"\bpassword\s*:?\s*\w+\b",  # Passwords
        r"\bpin\s*:?\s*\d{4,6}\b",  # PIN numbers
    ]

    for pattern in sensitive_patterns:
        if re.search(pattern, content, re.IGNORECASE):
            return True

    return False


@router.post("/conversations/{conversation_id}/block")
async def block_user_in_conversation(
    conversation_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Block the other user in a conversation."""

    # Get conversation and other participant
    conv_result = await db.execute(
        select(Conversation).where(
            Conversation.id == conversation_id,
            Conversation.is_deleted == False,
            or_(
                Conversation.participant_1_id == current_user.id,
                Conversation.participant_2_id == current_user.id,
            ),
        )
    )
    conversation = conv_result.scalar_one_or_none()

    if not conversation:
        raise ConversationNotFoundError("Conversation not found or access denied")

    other_user_id = conversation.get_other_participant_id(current_user.id)
    if not other_user_id:
        raise ChatPermissionError("Invalid conversation participant")

    # Block the user
    result = await user_blocking_service.block_user_in_conversation(
        blocker_id=current_user.id,
        blocked_id=other_user_id,
        conversation_id=conversation_id,
        reason=BlockReason.OTHER,
        notes="Blocked via conversation",
        db=db,
    )

    return JSONResponse(content=result, status_code=status.HTTP_200_OK)


@router.delete("/conversations/{conversation_id}/block")
async def unblock_user_in_conversation(
    conversation_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Unblock the other user in a conversation."""

    # Get conversation and other participant
    conv_result = await db.execute(
        select(Conversation).where(
            Conversation.id == conversation_id,
            Conversation.is_deleted == False,
            Conversation.blocked_by == current_user.id,
        )
    )
    conversation = conv_result.scalar_one_or_none()

    if not conversation:
        raise ConversationNotFoundError("Conversation not found or not blocked by you")

    other_user_id = conversation.get_other_participant_id(current_user.id)
    if not other_user_id:
        raise ChatPermissionError("Invalid conversation participant")

    # Unblock the user
    result = await user_blocking_service.unblock_user_in_conversation(
        blocker_id=current_user.id,
        blocked_id=other_user_id,
        conversation_id=conversation_id,
        db=db,
    )

    return JSONResponse(content=result, status_code=status.HTTP_200_OK)


@router.get("/blocked-users")
async def get_blocked_users(
    limit: int = Query(default=50, le=100),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_user),
):
    """Get list of users blocked by current user."""

    result = await user_blocking_service.get_user_blocked_list(
        user_id=current_user.id, limit=limit, offset=offset
    )

    return result


@router.delete("/messages/{message_id}/react")
async def remove_message_reaction(
    message_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Remove reaction from a message."""

    # Find existing reaction
    reaction_result = await db.execute(
        select(MessageReaction)
        .join(Message)
        .join(Conversation)
        .where(
            MessageReaction.message_id == message_id,
            MessageReaction.user_id == current_user.id,
            MessageReaction.is_deleted == False,
            Message.is_deleted == False,
            Conversation.is_deleted == False,
            or_(
                Conversation.participant_1_id == current_user.id,
                Conversation.participant_2_id == current_user.id,
            ),
        )
    )
    reaction = reaction_result.scalar_one_or_none()

    if not reaction:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Reaction not found"
        )

    # Soft delete reaction
    reaction.soft_delete()
    await db.commit()

    # Get conversation ID for WebSocket broadcast
    msg_result = await db.execute(
        select(Message.conversation_id).where(Message.id == message_id)
    )
    conversation_id = msg_result.scalar_one()

    # Broadcast reaction removal via WebSocket
    await broadcast_to_conversation(
        str(conversation_id),
        "reaction_removed",
        {
            "message_id": str(message_id),
            "user_id": str(current_user.id),
            "reaction_id": str(reaction.id),
        },
    )

    return JSONResponse(
        content={"success": True, "message": "Reaction removed"},
        status_code=status.HTTP_200_OK,
    )


@router.get("/conversations/{conversation_id}/online-status")
async def get_participants_online_status(
    conversation_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get online status of conversation participants."""

    # Verify conversation access
    conv_result = await db.execute(
        select(Conversation).where(
            Conversation.id == conversation_id,
            Conversation.is_deleted == False,
            or_(
                Conversation.participant_1_id == current_user.id,
                Conversation.participant_2_id == current_user.id,
            ),
        )
    )
    conversation = conv_result.scalar_one_or_none()

    if not conversation:
        raise ConversationNotFoundError("Conversation not found or access denied")

    # Get online status from WebSocket module
    online_status = await get_conversation_participants_online_status(
        str(conversation_id)
    )

    return JSONResponse(
        content={"success": True, "participants_online": online_status},
        status_code=status.HTTP_200_OK,
    )


@router.get("/conversations/{conversation_id}/stats")
async def get_conversation_stats(
    conversation_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get conversation statistics."""

    # Verify conversation access
    conv_result = await db.execute(
        select(Conversation).where(
            Conversation.id == conversation_id,
            Conversation.is_deleted == False,
            or_(
                Conversation.participant_1_id == current_user.id,
                Conversation.participant_2_id == current_user.id,
            ),
        )
    )
    conversation = conv_result.scalar_one_or_none()

    if not conversation:
        raise ConversationNotFoundError("Conversation not found or access denied")

    # Get message statistics
    stats_query = await db.execute(
        select(
            func.count(Message.id).label("total_messages"),
            func.count(Message.id)
            .filter(Message.message_type == MessageType.TEXT)
            .label("text_messages"),
            func.count(Message.id)
            .filter(Message.message_type == MessageType.IMAGE)
            .label("image_messages"),
            func.count(Message.id)
            .filter(Message.message_type == MessageType.FILE)
            .label("file_messages"),
            func.count(Message.id)
            .filter(Message.sender_id == current_user.id)
            .label("my_messages"),
            func.count(Message.id)
            .filter(Message.is_read == False)
            .label("unread_messages"),
            func.min(Message.created_at).label("first_message_at"),
            func.max(Message.created_at).label("last_message_at"),
        ).where(Message.conversation_id == conversation_id, Message.is_deleted == False)
    )
    stats = stats_query.first()

    return JSONResponse(
        content={
            "success": True,
            "stats": {
                "total_messages": stats.total_messages or 0,
                "text_messages": stats.text_messages or 0,
                "image_messages": stats.image_messages or 0,
                "file_messages": stats.file_messages or 0,
                "my_messages": stats.my_messages or 0,
                "unread_messages": stats.unread_messages or 0,
                "first_message_at": (
                    stats.first_message_at.isoformat()
                    if stats.first_message_at
                    else None
                ),
                "last_message_at": (
                    stats.last_message_at.isoformat() if stats.last_message_at else None
                ),
            },
        },
        status_code=status.HTTP_200_OK,
    )


@router.get("/search", response_model=MessageList)
async def search_messages(
    query: str = Query(..., min_length=2, description="Search query"),
    conversation_id: Optional[UUID] = Query(
        default=None, description="Limit search to specific conversation"
    ),
    message_type: Optional[MessageType] = Query(
        default=None, description="Filter by message type"
    ),
    sender_id: Optional[UUID] = Query(default=None, description="Filter by sender"),
    property_id: Optional[UUID] = Query(default=None, description="Filter by property"),
    created_after: Optional[datetime] = Query(
        default=None, description="Filter messages after date"
    ),
    created_before: Optional[datetime] = Query(
        default=None, description="Filter messages before date"
    ),
    is_read: Optional[bool] = Query(default=None, description="Filter by read status"),
    limit: int = Query(default=20, le=50),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Search messages across user's conversations."""

    # Build base query for user's conversations
    base_query = (
        select(Message)
        .join(Conversation)
        .where(
            or_(
                Conversation.participant_1_id == current_user.id,
                Conversation.participant_2_id == current_user.id,
            ),
            Message.is_deleted == False,
            Conversation.is_deleted == False,
        )
    )

    # Add search filter
    base_query = base_query.where(Message.content.ilike(f"%{query}%"))

    # Add optional filters
    if conversation_id:
        base_query = base_query.where(Message.conversation_id == conversation_id)

    if message_type:
        base_query = base_query.where(Message.message_type == message_type)

    if sender_id:
        base_query = base_query.where(Message.sender_id == sender_id)

    if property_id:
        base_query = base_query.where(Conversation.property_id == property_id)

    if created_after:
        base_query = base_query.where(Message.created_at >= created_after)

    if created_before:
        base_query = base_query.where(Message.created_at <= created_before)

    if is_read is not None:
        base_query = base_query.where(Message.is_read == is_read)

    # Add ordering and pagination
    query_with_pagination = base_query.order_by(desc(Message.created_at))
    query_with_pagination = query_with_pagination.offset(offset).limit(limit)

    # Load with relationships
    query_with_pagination = query_with_pagination.options(
        joinedload(Message.sender), joinedload(Message.conversation)
    )

    result = await db.execute(query_with_pagination)
    messages = result.scalars().all()

    # Get total count
    count_query = select(func.count(Message.id)).select_from(base_query.subquery())
    total_result = await db.execute(count_query)
    total = total_result.scalar()

    return MessageList(
        messages=[MessageResponse.from_orm(msg) for msg in messages],
        total=total,
        limit=limit,
        offset=offset,
        conversation_id=conversation_id,
    )


@router.patch("/messages/{message_id}")
async def edit_message(
    message_id: UUID,
    content: str = Query(..., min_length=1, max_length=2000),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Edit a message (only by sender within 15 minutes)."""

    # Get message and verify ownership
    msg_result = await db.execute(
        select(Message)
        .join(Conversation)
        .where(
            Message.id == message_id,
            Message.sender_id == current_user.id,
            Message.is_deleted == False,
            Message.message_type
            == MessageType.TEXT,  # Only text messages can be edited
            Conversation.is_deleted == False,
            or_(
                Conversation.participant_1_id == current_user.id,
                Conversation.participant_2_id == current_user.id,
            ),
        )
    )
    message = msg_result.scalar_one_or_none()

    if not message:
        raise MessageNotFoundError("Message not found or not authorized to edit")

    # Check if message can be edited (within 15 minutes and not flagged)
    if not message.can_be_edited:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Message cannot be edited (time limit exceeded, flagged, or wrong type)",
        )

    # Update message
    message.content = content.strip()
    message.is_edited = True
    message.edited_at = datetime.utcnow()

    await db.commit()
    await db.refresh(message)

    # Broadcast edit via WebSocket
    await broadcast_to_conversation(
        str(message.conversation_id),
        "message_edited",
        {
            "message_id": str(message_id),
            "conversation_id": str(message.conversation_id),
            "new_content": message.content,
            "edited_at": message.edited_at.isoformat(),
            "edited_by": str(current_user.id),
        },
    )

    logger.info(f"Message edited: {message_id} by {current_user.id}")

    return MessageResponse.from_orm(message)


@router.get("/conversations/{conversation_id}/search", response_model=MessageList)
async def search_conversation_messages(
    conversation_id: UUID,
    query: str = Query(..., min_length=2, description="Search query"),
    message_type: Optional[MessageType] = Query(
        default=None, description="Filter by message type"
    ),
    limit: int = Query(default=20, le=50),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Search messages within a specific conversation."""

    # Verify conversation access
    conv_result = await db.execute(
        select(Conversation).where(
            Conversation.id == conversation_id,
            Conversation.is_deleted == False,
            or_(
                Conversation.participant_1_id == current_user.id,
                Conversation.participant_2_id == current_user.id,
            ),
        )
    )
    conversation = conv_result.scalar_one_or_none()

    if not conversation:
        raise ConversationNotFoundError("Conversation not found or access denied")

    # Build search query
    search_query = select(Message).where(
        Message.conversation_id == conversation_id,
        Message.is_deleted == False,
        Message.content.ilike(f"%{query}%"),
    )

    # Add optional filters
    if message_type:
        search_query = search_query.where(Message.message_type == message_type)

    # Add ordering and pagination
    search_query = search_query.order_by(desc(Message.created_at))
    search_query = search_query.offset(offset).limit(limit)

    # Load with relationships
    search_query = search_query.options(joinedload(Message.sender))

    result = await db.execute(search_query)
    messages = result.scalars().all()

    # Get total count
    count_query = select(func.count(Message.id)).where(
        Message.conversation_id == conversation_id,
        Message.is_deleted == False,
        Message.content.ilike(f"%{query}%"),
    )

    if message_type:
        count_query = count_query.where(Message.message_type == message_type)

    total_result = await db.execute(count_query)
    total = total_result.scalar()

    return MessageList(
        messages=[MessageResponse.from_orm(msg) for msg in messages],
        total=total,
        limit=limit,
        offset=offset,
        conversation_id=conversation_id,
    )


@router.delete("/messages/{message_id}")
async def delete_message(
    message_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Soft delete a message (only by sender within 15 minutes)."""

    # Get message and verify ownership
    msg_result = await db.execute(
        select(Message)
        .join(Conversation)
        .where(
            Message.id == message_id,
            Message.sender_id == current_user.id,
            Message.is_deleted == False,
            Conversation.is_deleted == False,
            or_(
                Conversation.participant_1_id == current_user.id,
                Conversation.participant_2_id == current_user.id,
            ),
        )
    )
    message = msg_result.scalar_one_or_none()

    if not message:
        raise MessageNotFoundError("Message not found or not authorized to delete")

    # Check if message can be deleted (within 15 minutes)
    now = datetime.utcnow()
    time_since_creation = now - message.created_at.replace(tzinfo=None)
    if time_since_creation.total_seconds() > 900:  # 15 minutes
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Messages can only be deleted within 15 minutes of sending",
        )

    # Soft delete message
    message.soft_delete()
    await db.commit()

    # Broadcast deletion via WebSocket
    await broadcast_to_conversation(
        str(message.conversation_id),
        "message_deleted",
        {
            "message_id": str(message_id),
            "conversation_id": str(message.conversation_id),
            "deleted_by": str(current_user.id),
        },
    )

    logger.info(f"Message deleted: {message_id} by {current_user.id}")

    return JSONResponse(
        content={"success": True, "message": "Message deleted"},
        status_code=status.HTTP_200_OK,
    )


@router.post("/conversations/{conversation_id}/messages/bulk-read")
async def bulk_mark_messages_read(
    conversation_id: UUID,
    message_ids: List[UUID],
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Mark multiple messages as read."""

    # Verify conversation access
    conv_result = await db.execute(
        select(Conversation).where(
            Conversation.id == conversation_id,
            Conversation.is_deleted == False,
            or_(
                Conversation.participant_1_id == current_user.id,
                Conversation.participant_2_id == current_user.id,
            ),
        )
    )
    conversation = conv_result.scalar_one_or_none()

    if not conversation:
        raise ConversationNotFoundError("Conversation not found or access denied")

    # Mark specified messages as read
    await db.execute(
        update(Message)
        .where(
            Message.id.in_(message_ids),
            Message.conversation_id == conversation_id,
            Message.sender_id != current_user.id,
            Message.is_read == False,
            Message.is_deleted == False,
        )
        .values(is_read=True, read_at=datetime.utcnow())
    )

    await db.commit()

    # Broadcast read status via WebSocket
    await broadcast_to_conversation(
        str(conversation_id),
        "messages_bulk_read",
        {
            "conversation_id": str(conversation_id),
            "message_ids": [str(mid) for mid in message_ids],
            "reader_id": str(current_user.id),
        },
    )

    return JSONResponse(
        content={
            "success": True,
            "message": f"Marked {len(message_ids)} messages as read",
        },
        status_code=status.HTTP_200_OK,
    )


@router.get("/analytics/chat-summary")
async def get_user_chat_analytics(
    days: int = Query(default=30, le=365, description="Number of days to analyze"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get user's chat analytics summary."""

    start_date = datetime.utcnow() - timedelta(days=days)

    # Get conversation statistics
    conv_stats = await db.execute(
        select(
            func.count(Conversation.id).label("total_conversations"),
            func.count(Conversation.id)
            .filter(Conversation.status == ConversationStatus.ACTIVE)
            .label("active_conversations"),
            func.count(Conversation.id)
            .filter(Conversation.created_at >= start_date)
            .label("new_conversations"),
        ).where(
            or_(
                Conversation.participant_1_id == current_user.id,
                Conversation.participant_2_id == current_user.id,
            ),
            Conversation.is_deleted == False,
        )
    )
    conv_data = conv_stats.first()

    # Get message statistics
    msg_stats = await db.execute(
        select(
            func.count(Message.id).label("total_messages"),
            func.count(Message.id)
            .filter(Message.sender_id == current_user.id)
            .label("sent_messages"),
            func.count(Message.id)
            .filter(Message.sender_id != current_user.id)
            .label("received_messages"),
            func.count(Message.id)
            .filter(Message.created_at >= start_date)
            .label("recent_messages"),
        )
        .select_from(Message.join(Conversation))
        .where(
            or_(
                Conversation.participant_1_id == current_user.id,
                Conversation.participant_2_id == current_user.id,
            ),
            Message.is_deleted == False,
            Conversation.is_deleted == False,
        )
    )
    msg_data = msg_stats.first()

    return JSONResponse(
        content={
            "success": True,
            "analytics": {
                "period_days": days,
                "conversations": {
                    "total": conv_data.total_conversations or 0,
                    "active": conv_data.active_conversations or 0,
                    "new_in_period": conv_data.new_conversations or 0,
                },
                "messages": {
                    "total": msg_data.total_messages or 0,
                    "sent": msg_data.sent_messages or 0,
                    "received": msg_data.received_messages or 0,
                    "recent": msg_data.recent_messages or 0,
                },
            },
        },
        status_code=status.HTTP_200_OK,
    )
