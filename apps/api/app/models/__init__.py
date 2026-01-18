"""Database models package."""

from .base import Base, SoftDeleteMixin, TimestampMixin
from .chat import (
    ChatReport,
    Conversation,
    ConversationParticipant,
    ConversationStatus,
    Message,
    MessageAttachment,
    MessageReaction,
    MessageType,
)
from .image import Image, ImageCategory
from .investment_cache import PropertyInvestmentCache
from .notification import (
    Notification,
    NotificationAnalytics,
    NotificationCategory,
    NotificationDevice,
    NotificationPreference,
    NotificationPriority,
    NotificationQueue,
    NotificationStatus,
    NotificationTemplate,
    NotificationType,
)
from .portfolio_property import PropertyPurpose, UserPortfolioProperty, ValuationSource
from .property import Property, PropertyImage, PropertyStatus, PropertyType
from .saved_search import (
    AlertType,
    ChatNotificationPreference,
    FavoriteProperty,
    PropertyAlert,
    SavedSearch,
    SearchFrequency,
    TourReminder,
)

# Models that depend on core models
from .tour import DayOfWeek, Tour, TourAvailability, TourFeedback, TourStatus, TourType

# Core models must be imported first (in dependency order)
from .user import User, UserProfile
from .verification import (
    CedulaValidation,
    DocumentType,
    IdentityVerification,
    VerificationAudit,
    VerificationDocument,
    VerificationStatus,
    VerificationType,
)
from .zone_analytics_cache import ZoneAnalyticsCache

__all__ = [
    "Base",
    "TimestampMixin",
    "SoftDeleteMixin",
    "User",
    "UserProfile",
    "Property",
    "PropertyImage",
    "PropertyType",
    "PropertyStatus",
    "PropertyInvestmentCache",
    "ZoneAnalyticsCache",
    # Portfolio models
    "UserPortfolioProperty",
    "PropertyPurpose",
    "ValuationSource",
    "Image",
    "ImageCategory",
    "Tour",
    "TourAvailability",
    "TourFeedback",
    "TourType",
    "TourStatus",
    "DayOfWeek",
    # Chat models
    "Conversation",
    "Message",
    "MessageReaction",
    "ConversationParticipant",
    "MessageAttachment",
    "ChatReport",
    "MessageType",
    "ConversationStatus",
    # Verification models
    "IdentityVerification",
    "VerificationDocument",
    "CedulaValidation",
    "VerificationAudit",
    "VerificationType",
    "VerificationStatus",
    "DocumentType",
    # Notification models
    "Notification",
    "NotificationPreference",
    "NotificationDevice",
    "NotificationTemplate",
    "NotificationQueue",
    "NotificationAnalytics",
    "NotificationType",
    "NotificationCategory",
    "NotificationStatus",
    "NotificationPriority",
    # Saved search models
    "SavedSearch",
    "PropertyAlert",
    "FavoriteProperty",
    "TourReminder",
    "ChatNotificationPreference",
    "SearchFrequency",
    "AlertType",
]
