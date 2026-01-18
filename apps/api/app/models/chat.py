"""Chat and messaging related models."""

import enum
from datetime import datetime
from typing import List, Optional

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Column,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import BaseModelWithSoftDelete


class MessageType(enum.Enum):
    """Message types."""

    TEXT = "text"
    IMAGE = "image"
    FILE = "file"
    SYSTEM = "system"


class ConversationStatus(enum.Enum):
    """Conversation status."""

    ACTIVE = "active"
    ARCHIVED = "archived"
    BLOCKED = "blocked"


class Conversation(BaseModelWithSoftDelete):
    """Conversation between two users about a property."""

    __tablename__ = "conversations"

    # Property context
    property_id: Mapped[UUID] = mapped_column(
        ForeignKey("properties.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="Property the conversation is about",
    )

    # Participants
    participant_1_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="First conversation participant",
    )
    participant_2_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="Second conversation participant",
    )

    # Status and metadata
    status: Mapped[ConversationStatus] = mapped_column(
        Enum(ConversationStatus),
        nullable=False,
        default=ConversationStatus.ACTIVE,
        index=True,
        comment="Conversation status",
    )

    # Activity tracking
    last_message_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        index=True,
        comment="Timestamp of last message",
    )

    # Unread message counts
    unread_count_participant_1: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, comment="Unread messages for participant 1"
    )
    unread_count_participant_2: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, comment="Unread messages for participant 2"
    )

    # Conversation metadata
    subject: Mapped[Optional[str]] = mapped_column(
        String(200), nullable=True, comment="Conversation subject or title"
    )

    # Blocking and moderation
    blocked_by: Mapped[Optional[UUID]] = mapped_column(
        ForeignKey("users.id"),
        nullable=True,
        comment="User who blocked the conversation",
    )
    blocked_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True, comment="When conversation was blocked"
    )

    # Archive functionality
    archived_by_participant_1: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, comment="Archived by participant 1"
    )
    archived_by_participant_2: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, comment="Archived by participant 2"
    )

    # Relationships
    property: Mapped["Property"] = relationship("Property", foreign_keys=[property_id])
    participant_1: Mapped["User"] = relationship(
        "User", foreign_keys=[participant_1_id]
    )
    participant_2: Mapped["User"] = relationship(
        "User", foreign_keys=[participant_2_id]
    )
    blocked_by_user: Mapped[Optional["User"]] = relationship(
        "User", foreign_keys=[blocked_by]
    )
    messages: Mapped[List["Message"]] = relationship(
        "Message",
        back_populates="conversation",
        cascade="all, delete-orphan",
        order_by="Message.created_at",
    )

    # Constraints and indexes
    __table_args__ = (
        # Ensure participants are different
        CheckConstraint(
            "participant_1_id != participant_2_id", name="different_participants"
        ),
        # Unread count validation
        CheckConstraint("unread_count_participant_1 >= 0", name="valid_unread_count_1"),
        CheckConstraint("unread_count_participant_2 >= 0", name="valid_unread_count_2"),
        # Block validation
        CheckConstraint(
            "(status = 'blocked' AND blocked_by IS NOT NULL AND blocked_at IS NOT NULL) OR status != 'blocked'",
            name="blocked_has_details",
        ),
        # Unique conversation per property and participant pair
        UniqueConstraint(
            "property_id",
            "participant_1_id",
            "participant_2_id",
            name="unique_conversation_per_property",
        ),
        # Indexes for performance
        Index("idx_conversations_participants", "participant_1_id", "participant_2_id"),
        Index("idx_conversations_property_active", "property_id", "status"),
        Index("idx_conversations_last_activity", "last_message_at", "status"),
        Index(
            "idx_conversations_unread", "participant_1_id", "unread_count_participant_1"
        ),
        Index(
            "idx_conversations_unread_2",
            "participant_2_id",
            "unread_count_participant_2",
        ),
    )

    def get_other_participant_id(self, user_id: UUID) -> Optional[UUID]:
        """Get the other participant's ID in the conversation."""
        if self.participant_1_id == user_id:
            return self.participant_2_id
        elif self.participant_2_id == user_id:
            return self.participant_1_id
        return None

    def get_unread_count_for_user(self, user_id: UUID) -> int:
        """Get unread message count for a specific user."""
        if self.participant_1_id == user_id:
            return self.unread_count_participant_1
        elif self.participant_2_id == user_id:
            return self.unread_count_participant_2
        return 0

    def is_participant(self, user_id: UUID) -> bool:
        """Check if user is a participant in this conversation."""
        return user_id in (self.participant_1_id, self.participant_2_id)

    def is_archived_by_user(self, user_id: UUID) -> bool:
        """Check if conversation is archived by specific user."""
        if self.participant_1_id == user_id:
            return self.archived_by_participant_1
        elif self.participant_2_id == user_id:
            return self.archived_by_participant_2
        return False


class Message(BaseModelWithSoftDelete):
    """Individual messages in conversations."""

    __tablename__ = "messages"

    # Conversation relationship
    conversation_id: Mapped[UUID] = mapped_column(
        ForeignKey("conversations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="Conversation this message belongs to",
    )

    # Sender
    sender_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="User who sent the message",
    )

    # Message content
    message_type: Mapped[MessageType] = mapped_column(
        Enum(MessageType),
        nullable=False,
        default=MessageType.TEXT,
        index=True,
        comment="Type of message content",
    )
    content: Mapped[str] = mapped_column(
        Text, nullable=False, comment="Message content or file reference"
    )

    # Message metadata
    message_metadata: Mapped[Optional[dict]] = mapped_column(
        JSONB, nullable=True, comment="Additional message metadata (file info, etc.)"
    )

    # Read status
    is_read: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        index=True,
        comment="Whether message has been read by recipient",
    )
    read_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True, comment="When message was read"
    )

    # Message status
    is_edited: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        comment="Whether message has been edited",
    )
    edited_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True, comment="When message was last edited"
    )

    # Moderation
    is_flagged: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        index=True,
        comment="Message flagged for moderation",
    )
    flagged_reason: Mapped[Optional[str]] = mapped_column(
        String(100), nullable=True, comment="Reason for flagging"
    )
    moderated_by: Mapped[Optional[UUID]] = mapped_column(
        ForeignKey("users.id"), nullable=True, comment="Admin who moderated the message"
    )
    moderated_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True, comment="When message was moderated"
    )

    # Threading support (for future)
    reply_to_message_id: Mapped[Optional[UUID]] = mapped_column(
        ForeignKey("messages.id"), nullable=True, comment="Message this is a reply to"
    )

    # Relationships
    conversation: Mapped["Conversation"] = relationship(
        "Conversation", back_populates="messages"
    )
    sender: Mapped["User"] = relationship("User", foreign_keys=[sender_id])
    moderator: Mapped[Optional["User"]] = relationship(
        "User", foreign_keys=[moderated_by]
    )
    reply_to: Mapped[Optional["Message"]] = relationship(
        "Message", remote_side="Message.id", foreign_keys=[reply_to_message_id]
    )

    # Constraints and indexes
    __table_args__ = (
        # Content validation
        CheckConstraint("LENGTH(content) > 0", name="non_empty_content"),
        CheckConstraint("LENGTH(content) <= 2000", name="max_content_length"),
        # Read status validation
        CheckConstraint(
            "(is_read = true AND read_at IS NOT NULL) OR is_read = false",
            name="read_has_timestamp",
        ),
        # Edit validation
        CheckConstraint(
            "(is_edited = true AND edited_at IS NOT NULL) OR is_edited = false",
            name="edited_has_timestamp",
        ),
        # Moderation validation
        CheckConstraint(
            "(is_flagged = true AND flagged_reason IS NOT NULL) OR is_flagged = false",
            name="flagged_has_reason",
        ),
        CheckConstraint(
            "(moderated_by IS NOT NULL AND moderated_at IS NOT NULL) OR (moderated_by IS NULL AND moderated_at IS NULL)",
            name="moderation_consistency",
        ),
        # Message type validation for files
        CheckConstraint(
            "(message_type IN ('image', 'file') AND message_metadata IS NOT NULL) OR message_type = 'text'",
            name="file_messages_have_metadata",
        ),
        # Indexes for performance
        Index("idx_messages_conversation_created", "conversation_id", "created_at"),
        Index("idx_messages_sender_created", "sender_id", "created_at"),
        Index("idx_messages_unread", "conversation_id", "is_read", "created_at"),
        Index("idx_messages_flagged", "is_flagged", "moderated_by"),
        Index("idx_messages_type_created", "message_type", "created_at"),
    )

    @property
    def is_file_message(self) -> bool:
        """Check if message contains a file."""
        return self.message_type in (MessageType.IMAGE, MessageType.FILE)

    @property
    def file_info(self) -> Optional[dict]:
        """Get file information from metadata."""
        if self.is_file_message and self.message_metadata:
            return self.message_metadata.get("file_info", {})
        return None

    @property
    def can_be_edited(self) -> bool:
        """Check if message can be edited (within 15 minutes and not flagged)."""
        if self.is_flagged or self.message_type != MessageType.TEXT:
            return False

        now = datetime.utcnow()
        time_since_creation = now - self.created_at.replace(tzinfo=None)
        return time_since_creation.total_seconds() < 900  # 15 minutes


class MessageReaction(BaseModelWithSoftDelete):
    """Reactions to messages (like, dislike, etc.)."""

    __tablename__ = "message_reactions"

    # Message relationship
    message_id: Mapped[UUID] = mapped_column(
        ForeignKey("messages.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="Message being reacted to",
    )

    # User who reacted
    user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="User who reacted",
    )

    # Reaction type
    reaction_type: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        comment="Type of reaction (like, dislike, love, etc.)",
    )

    # Relationships
    message: Mapped["Message"] = relationship("Message")
    user: Mapped["User"] = relationship("User")

    # Constraints and indexes
    __table_args__ = (
        # One reaction per user per message
        UniqueConstraint("message_id", "user_id", name="unique_reaction_per_user"),
        # Reaction type validation
        CheckConstraint(
            "reaction_type IN ('like', 'dislike', 'love', 'laugh', 'sad', 'angry')",
            name="valid_reaction_type",
        ),
        # Indexes
        Index("idx_message_reactions_message", "message_id", "reaction_type"),
        Index("idx_message_reactions_user", "user_id", "created_at"),
    )


class ConversationParticipant(BaseModelWithSoftDelete):
    """Extended participant information for conversations."""

    __tablename__ = "conversation_participants"

    # Conversation and user
    conversation_id: Mapped[UUID] = mapped_column(
        ForeignKey("conversations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="Conversation ID",
    )
    user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="Participant user ID",
    )

    # Participant role
    role: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="participant",
        comment="Participant role (owner, inquirer, agent, admin)",
    )

    # Notification preferences for this conversation
    notifications_enabled: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        comment="Notifications enabled for this conversation",
    )

    # Last activity tracking
    last_read_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True, comment="When user last read messages"
    )
    last_active_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        index=True,
        comment="When user was last active in conversation",
    )

    # Conversation-specific settings
    is_muted: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        comment="Conversation muted by this participant",
    )
    custom_name: Mapped[Optional[str]] = mapped_column(
        String(100), nullable=True, comment="Custom name for the conversation"
    )

    # Relationships
    conversation: Mapped["Conversation"] = relationship("Conversation")
    user: Mapped["User"] = relationship("User")

    # Constraints and indexes
    __table_args__ = (
        # One record per user per conversation
        UniqueConstraint("conversation_id", "user_id", name="unique_participant"),
        # Role validation
        CheckConstraint(
            "role IN ('owner', 'inquirer', 'agent', 'admin', 'participant')",
            name="valid_participant_role",
        ),
        # Indexes
        Index("idx_conversation_participants_user", "user_id", "last_active_at"),
        Index("idx_conversation_participants_conv", "conversation_id", "role"),
        Index(
            "idx_conversation_participants_activity",
            "last_active_at",
            "notifications_enabled",
        ),
    )


class MessageAttachment(BaseModelWithSoftDelete):
    """File attachments for messages."""

    __tablename__ = "message_attachments"

    # Message relationship
    message_id: Mapped[UUID] = mapped_column(
        ForeignKey("messages.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="Message this attachment belongs to",
    )

    # File information
    filename: Mapped[str] = mapped_column(
        String(255), nullable=False, comment="Original filename"
    )
    file_url: Mapped[str] = mapped_column(
        String(500), nullable=False, comment="URL to the stored file"
    )
    file_size: Mapped[int] = mapped_column(
        Integer, nullable=False, comment="File size in bytes"
    )
    mime_type: Mapped[str] = mapped_column(
        String(100), nullable=False, comment="MIME type of the file"
    )

    # Image-specific metadata
    image_width: Mapped[Optional[int]] = mapped_column(
        Integer, nullable=True, comment="Image width in pixels"
    )
    image_height: Mapped[Optional[int]] = mapped_column(
        Integer, nullable=True, comment="Image height in pixels"
    )

    # File processing status
    is_processed: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        comment="Whether file has been processed (thumbnails, etc.)",
    )
    processing_error: Mapped[Optional[str]] = mapped_column(
        Text, nullable=True, comment="Error message if processing failed"
    )

    # Thumbnails and variants
    thumbnail_url: Mapped[Optional[str]] = mapped_column(
        String(500), nullable=True, comment="Thumbnail URL for images"
    )
    preview_url: Mapped[Optional[str]] = mapped_column(
        String(500), nullable=True, comment="Preview URL for files"
    )

    # Security scanning
    is_safe: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, comment="File passed security scanning"
    )
    scan_result: Mapped[Optional[dict]] = mapped_column(
        JSONB, nullable=True, comment="Security scan results"
    )

    # Relationships
    message: Mapped["Message"] = relationship("Message")

    # Constraints and indexes
    __table_args__ = (
        # File size validation (max 10MB)
        CheckConstraint(
            "file_size > 0 AND file_size <= 10485760", name="valid_file_size"
        ),
        # Image dimensions validation
        CheckConstraint(
            "(image_width IS NULL AND image_height IS NULL) OR (image_width > 0 AND image_height > 0)",
            name="valid_image_dimensions",
        ),
        # MIME type validation for images
        CheckConstraint(
            "(mime_type LIKE 'image/%' AND image_width IS NOT NULL) OR mime_type NOT LIKE 'image/%'",
            name="image_has_dimensions",
        ),
        # Indexes
        Index("idx_message_attachments_message", "message_id", "mime_type"),
        Index("idx_message_attachments_processing", "is_processed", "created_at"),
        Index("idx_message_attachments_security", "is_safe", "created_at"),
    )

    @property
    def is_image(self) -> bool:
        """Check if attachment is an image."""
        return self.mime_type.startswith("image/")

    @property
    def display_size(self) -> str:
        """Get human-readable file size."""
        size = self.file_size
        for unit in ["B", "KB", "MB", "GB"]:
            if size < 1024:
                return f"{size:.1f} {unit}"
            size /= 1024
        return f"{size:.1f} TB"


class ChatReport(BaseModelWithSoftDelete):
    """Reports for inappropriate chat behavior."""

    __tablename__ = "chat_reports"

    # Reporter and reported entities
    reporter_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="User who made the report",
    )
    reported_user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="User being reported",
    )
    message_id: Mapped[Optional[UUID]] = mapped_column(
        ForeignKey("messages.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
        comment="Specific message being reported (optional)",
    )
    conversation_id: Mapped[Optional[UUID]] = mapped_column(
        ForeignKey("conversations.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
        comment="Conversation being reported (optional)",
    )

    # Report details
    report_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        index=True,
        comment="Type of report (spam, harassment, inappropriate, etc.)",
    )
    description: Mapped[str] = mapped_column(
        Text, nullable=False, comment="Description of the issue"
    )

    # Report status
    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="pending",
        index=True,
        comment="Report status (pending, reviewed, resolved, dismissed)",
    )

    # Admin response
    reviewed_by: Mapped[Optional[UUID]] = mapped_column(
        ForeignKey("users.id"), nullable=True, comment="Admin who reviewed the report"
    )
    reviewed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True, comment="When report was reviewed"
    )
    admin_notes: Mapped[Optional[str]] = mapped_column(
        Text, nullable=True, comment="Admin notes about the report"
    )
    action_taken: Mapped[Optional[str]] = mapped_column(
        String(100), nullable=True, comment="Action taken by admin"
    )

    # Relationships
    reporter: Mapped["User"] = relationship("User", foreign_keys=[reporter_id])
    reported_user: Mapped["User"] = relationship(
        "User", foreign_keys=[reported_user_id]
    )
    message: Mapped[Optional["Message"]] = relationship(
        "Message", foreign_keys=[message_id]
    )
    conversation: Mapped[Optional["Conversation"]] = relationship(
        "Conversation", foreign_keys=[conversation_id]
    )
    reviewer: Mapped[Optional["User"]] = relationship(
        "User", foreign_keys=[reviewed_by]
    )

    # Constraints and indexes
    __table_args__ = (
        # Ensure reporter and reported user are different
        CheckConstraint(
            "reporter_id != reported_user_id", name="different_reporter_reported"
        ),
        # Must report either message or conversation
        CheckConstraint(
            "message_id IS NOT NULL OR conversation_id IS NOT NULL",
            name="has_report_target",
        ),
        # Report type validation
        CheckConstraint(
            "report_type IN ('spam', 'harassment', 'inappropriate', 'scam', 'fake_listing', 'other')",
            name="valid_report_type",
        ),
        # Status validation
        CheckConstraint(
            "status IN ('pending', 'reviewing', 'resolved', 'dismissed')",
            name="valid_report_status",
        ),
        # Review validation
        CheckConstraint(
            "(status IN ('resolved', 'dismissed') AND reviewed_by IS NOT NULL AND reviewed_at IS NOT NULL) OR status IN ('pending', 'reviewing')",
            name="resolved_has_reviewer",
        ),
        # Indexes
        Index("idx_chat_reports_status", "status", "created_at"),
        Index("idx_chat_reports_reporter", "reporter_id", "created_at"),
        Index("idx_chat_reports_reported", "reported_user_id", "status"),
        Index("idx_chat_reports_type", "report_type", "status"),
    )
