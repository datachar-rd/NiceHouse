"""Pydantic schemas for chat system."""

from datetime import datetime
from typing import Any, Dict, List, Optional
from uuid import UUID

from pydantic import BaseModel, Field, field_validator

from ..models.chat import ConversationStatus, MessageType


# Base schemas
class ConversationBase(BaseModel):
    """Base conversation schema."""

    property_id: UUID = Field(..., description="Property the conversation is about")
    subject: Optional[str] = Field(
        None, max_length=200, description="Conversation subject"
    )


class MessageBase(BaseModel):
    """Base message schema."""

    content: str = Field(
        ..., min_length=1, max_length=2000, description="Message content"
    )
    message_type: MessageType = Field(
        default=MessageType.TEXT, description="Message type"
    )
    metadata: Optional[Dict[str, Any]] = Field(
        None, description="Additional message metadata"
    )


# Create schemas
class ConversationCreate(ConversationBase):
    """Schema for creating a conversation."""

    pass


class MessageCreate(MessageBase):
    """Schema for creating a message."""

    pass


class ChatReportCreate(BaseModel):
    """Schema for creating a chat report."""

    reported_user_id: UUID = Field(..., description="User being reported")
    message_id: Optional[UUID] = Field(
        None, description="Specific message being reported"
    )
    conversation_id: Optional[UUID] = Field(
        None, description="Conversation being reported"
    )
    report_type: str = Field(..., description="Type of report")
    description: str = Field(
        ..., min_length=10, max_length=1000, description="Description of the issue"
    )

    @field_validator("report_type")
    @classmethod
    def validate_report_type(cls, v):
        allowed_types = [
            "spam",
            "harassment",
            "inappropriate",
            "scam",
            "fake_listing",
            "other",
        ]
        if v not in allowed_types:
            raise ValueError(f"Report type must be one of: {allowed_types}")
        return v

    @field_validator("description")
    @classmethod
    def validate_description(cls, v):
        if not v or not v.strip():
            raise ValueError("Description cannot be empty")
        return v.strip()


class MessageReactionCreate(BaseModel):
    """Schema for creating a message reaction."""

    reaction_type: str = Field(..., description="Type of reaction")

    @field_validator("reaction_type")
    @classmethod
    def validate_reaction_type(cls, v):
        allowed_reactions = ["like", "dislike", "love", "laugh", "sad", "angry"]
        if v not in allowed_reactions:
            raise ValueError(f"Reaction type must be one of: {allowed_reactions}")
        return v


# Response schemas
class UserSummary(BaseModel):
    """User summary for chat responses."""

    id: UUID
    first_name: str
    last_name: str
    email: str
    profile_image_url: Optional[str] = None

    @property
    def full_name(self) -> str:
        return f"{self.first_name} {self.last_name}".strip()

    class Config:
        from_attributes = True


class PropertySummary(BaseModel):
    """Property summary for chat responses."""

    id: UUID
    title: str
    property_type: str
    price: Optional[float] = None
    currency: str = "DOP"
    address_street: Optional[str] = None
    address_city: Optional[str] = None

    class Config:
        from_attributes = True


class MessageReactionResponse(BaseModel):
    """Response schema for message reactions."""

    id: UUID
    message_id: UUID
    user_id: UUID
    reaction_type: str
    created_at: datetime

    class Config:
        from_attributes = True


class MessageAttachmentResponse(BaseModel):
    """Response schema for message attachments."""

    id: UUID
    filename: str
    file_url: str
    file_size: int
    mime_type: str
    image_width: Optional[int] = None
    image_height: Optional[int] = None
    thumbnail_url: Optional[str] = None
    is_processed: bool

    @property
    def is_image(self) -> bool:
        return self.mime_type.startswith("image/")

    @property
    def display_size(self) -> str:
        size = self.file_size
        for unit in ["B", "KB", "MB", "GB"]:
            if size < 1024:
                return f"{size:.1f} {unit}"
            size /= 1024
        return f"{size:.1f} TB"

    class Config:
        from_attributes = True


class MessageResponse(BaseModel):
    """Response schema for messages."""

    id: UUID
    conversation_id: UUID
    sender_id: UUID
    sender: UserSummary
    message_type: MessageType
    content: str
    metadata: Optional[Dict[str, Any]] = None
    is_read: bool
    read_at: Optional[datetime] = None
    is_edited: bool
    edited_at: Optional[datetime] = None
    is_flagged: bool
    created_at: datetime
    updated_at: datetime

    # Related data
    attachments: Optional[List[MessageAttachmentResponse]] = None
    reactions: Optional[List[MessageReactionResponse]] = None

    @property
    def can_be_edited(self) -> bool:
        """Check if message can be edited."""
        if self.is_flagged or self.message_type != MessageType.TEXT:
            return False

        now = datetime.utcnow()
        time_since_creation = now - self.created_at.replace(tzinfo=None)
        return time_since_creation.total_seconds() < 900  # 15 minutes

    class Config:
        from_attributes = True


class ConversationResponse(BaseModel):
    """Response schema for conversations."""

    id: UUID
    property_id: UUID
    property: PropertySummary
    participant_1_id: UUID
    participant_1: UserSummary
    participant_2_id: UUID
    participant_2: UserSummary
    status: ConversationStatus
    last_message_at: Optional[datetime] = None
    subject: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    # User-specific data
    unread_count: Optional[int] = None
    is_archived: Optional[bool] = None
    other_participant: Optional[UserSummary] = None

    class Config:
        from_attributes = True

    @classmethod
    def from_orm_with_user_context(cls, conversation, current_user_id: UUID):
        """Create response with user-specific context."""
        obj = cls.from_orm(conversation)

        # Set user-specific fields
        if conversation.participant_1_id == current_user_id:
            obj.unread_count = conversation.unread_count_participant_1
            obj.is_archived = conversation.archived_by_participant_1
            obj.other_participant = obj.participant_2
        else:
            obj.unread_count = conversation.unread_count_participant_2
            obj.is_archived = conversation.archived_by_participant_2
            obj.other_participant = obj.participant_1

        return obj


class ChatReportResponse(BaseModel):
    """Response schema for chat reports."""

    id: UUID
    reporter_id: UUID
    reported_user_id: UUID
    message_id: Optional[UUID] = None
    conversation_id: Optional[UUID] = None
    report_type: str
    description: str
    status: str
    created_at: datetime

    class Config:
        from_attributes = True


# List schemas
class ConversationList(BaseModel):
    """List of conversations with pagination."""

    conversations: List[ConversationResponse]
    total: int
    limit: int
    offset: int


class MessageList(BaseModel):
    """List of messages with pagination."""

    messages: List[MessageResponse]
    total: int
    limit: int
    offset: int
    conversation_id: UUID


# WebSocket event schemas
class WebSocketMessage(BaseModel):
    """WebSocket message event schema."""

    type: str = Field(..., description="Event type")
    data: Dict[str, Any] = Field(..., description="Event data")
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class TypingIndicator(BaseModel):
    """Typing indicator event schema."""

    conversation_id: UUID
    user_id: UUID
    is_typing: bool
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class OnlineStatus(BaseModel):
    """User online status schema."""

    user_id: UUID
    is_online: bool
    last_seen: Optional[datetime] = None


# File upload schemas
class ChatFileUpload(BaseModel):
    """Schema for chat file upload metadata."""

    filename: str
    file_size: int
    mime_type: str
    file_url: str
    thumbnail_url: Optional[str] = None
    image_width: Optional[int] = None
    image_height: Optional[int] = None

    class Config:
        from_attributes = True
