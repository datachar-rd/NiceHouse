"""Analytics models for tracking user interactions and property performance."""

import enum
from datetime import datetime
from typing import Any, Dict, Optional
from uuid import UUID, uuid4

from sqlalchemy import (
    JSON,
    Boolean,
    Column,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
)
from sqlalchemy.dialects.postgresql import UUID as PostgresUUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from .base import Base


class EventType(enum.Enum):
    """Types of analytics events."""

    PAGE_VIEW = "page_view"
    PROPERTY_VIEW = "property_view"
    PROPERTY_SEARCH = "property_search"
    PROPERTY_FAVORITE = "property_favorite"
    PROPERTY_UNFAVORITE = "property_unfavorite"
    PROPERTY_SHARE = "property_share"
    PROPERTY_CONTACT = "property_contact"
    TOUR_REQUEST = "tour_request"
    TOUR_COMPLETE = "tour_complete"
    CHAT_START = "chat_start"
    CHAT_MESSAGE = "chat_message"
    USER_REGISTER = "user_register"
    USER_LOGIN = "user_login"
    USER_LOGOUT = "user_logout"
    VERIFICATION_START = "verification_start"
    VERIFICATION_COMPLETE = "verification_complete"
    SEARCH_SAVE = "search_save"
    NOTIFICATION_CLICK = "notification_click"
    EMAIL_OPEN = "email_open"
    EMAIL_CLICK = "email_click"


class DeviceType(enum.Enum):
    """Device types for analytics."""

    DESKTOP = "desktop"
    MOBILE = "mobile"
    TABLET = "tablet"


class AnalyticsEvent(Base):
    """Individual analytics events."""

    __tablename__ = "analytics_events"

    id = Column(PostgresUUID(as_uuid=True), primary_key=True, default=uuid4)

    # Event details
    event_type = Column(Enum(EventType), nullable=False)
    event_name = Column(String(100), nullable=False)
    event_category = Column(String(50))

    # User and session
    user_id = Column(PostgresUUID(as_uuid=True), ForeignKey("users.id"))
    session_id = Column(String(100))
    anonymous_id = Column(String(100))  # For non-logged-in users

    # Related entities
    property_id = Column(PostgresUUID(as_uuid=True), ForeignKey("properties.id"))
    tour_id = Column(PostgresUUID(as_uuid=True), ForeignKey("tours.id"))
    conversation_id = Column(PostgresUUID(as_uuid=True))

    # Event data
    event_data = Column(JSON)  # Additional event-specific data

    # Context
    page_url = Column(String(500))
    referrer_url = Column(String(500))
    user_agent = Column(String(500))
    ip_address = Column(String(45))  # IPv6 compatible

    # Device and location
    device_type = Column(Enum(DeviceType))
    browser = Column(String(50))
    os = Column(String(50))
    country = Column(String(2))  # ISO country code
    city = Column(String(100))

    # Timing
    timestamp = Column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    duration = Column(Integer)  # Duration in milliseconds for timed events

    # Relationships
    user = relationship("User")
    property = relationship("Property")
    tour = relationship("Tour")

    # Indexes
    __table_args__ = (
        Index("idx_analytics_events_timestamp", "timestamp"),
        Index("idx_analytics_events_user_id", "user_id"),
        Index("idx_analytics_events_property_id", "property_id"),
        Index("idx_analytics_events_event_type", "event_type"),
        Index("idx_analytics_events_session_id", "session_id"),
        Index("idx_analytics_events_event_category", "event_category"),
        # Composite indexes for common queries
        Index("idx_analytics_events_user_timestamp", "user_id", "timestamp"),
        Index("idx_analytics_events_property_timestamp", "property_id", "timestamp"),
        Index("idx_analytics_events_type_timestamp", "event_type", "timestamp"),
    )

    def __repr__(self):
        return f"<AnalyticsEvent {self.event_type.value} - {self.timestamp}>"


class PropertyAnalytics(Base):
    """Aggregated analytics for properties."""

    __tablename__ = "property_analytics"

    id = Column(PostgresUUID(as_uuid=True), primary_key=True, default=uuid4)
    property_id = Column(
        PostgresUUID(as_uuid=True), ForeignKey("properties.id"), nullable=False
    )

    # Time period
    date = Column(DateTime(timezone=True), nullable=False)
    hour = Column(Integer)  # 0-23 for hourly analytics, null for daily

    # View metrics
    total_views = Column(Integer, default=0)
    unique_views = Column(Integer, default=0)
    authenticated_views = Column(Integer, default=0)
    anonymous_views = Column(Integer, default=0)

    # Engagement metrics
    favorites_added = Column(Integer, default=0)
    favorites_removed = Column(Integer, default=0)
    shares = Column(Integer, default=0)
    contact_requests = Column(Integer, default=0)

    # Tour metrics
    tour_requests = Column(Integer, default=0)
    tours_completed = Column(Integer, default=0)
    virtual_tours = Column(Integer, default=0)

    # Search metrics
    search_appearances = Column(Integer, default=0)
    search_clicks = Column(Integer, default=0)
    search_position_avg = Column(Numeric(5, 2))

    # Device breakdown
    desktop_views = Column(Integer, default=0)
    mobile_views = Column(Integer, default=0)
    tablet_views = Column(Integer, default=0)

    # Geographic data
    top_countries = Column(JSON)  # {"DO": 150, "US": 25, ...}
    top_cities = Column(JSON)  # {"Santo Domingo": 100, "Santiago": 50, ...}

    # Calculated metrics
    view_duration_avg = Column(Integer)  # Average view duration in seconds
    bounce_rate = Column(Numeric(5, 2))  # Percentage
    conversion_rate = Column(Numeric(5, 2))  # Tour requests / views

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationships
    property = relationship("Property")

    # Indexes
    __table_args__ = (
        Index("idx_property_analytics_property_id", "property_id"),
        Index("idx_property_analytics_date", "date"),
        Index("idx_property_analytics_property_date", "property_id", "date"),
        Index("idx_property_analytics_hour", "hour"),
        # Unique constraint for property + date + hour
        Index(
            "idx_property_analytics_unique", "property_id", "date", "hour", unique=True
        ),
    )

    def __repr__(self):
        return f"<PropertyAnalytics {self.property_id} - {self.date}>"


class UserAnalytics(Base):
    """Aggregated analytics for user behavior."""

    __tablename__ = "user_analytics"

    id = Column(PostgresUUID(as_uuid=True), primary_key=True, default=uuid4)
    user_id = Column(PostgresUUID(as_uuid=True), ForeignKey("users.id"), nullable=False)

    # Time period
    date = Column(DateTime(timezone=True), nullable=False)

    # Session metrics
    sessions = Column(Integer, default=0)
    session_duration_avg = Column(Integer, default=0)  # Average in seconds
    pages_per_session = Column(Numeric(5, 2), default=0)

    # Activity metrics
    properties_viewed = Column(Integer, default=0)
    unique_properties_viewed = Column(Integer, default=0)
    searches_performed = Column(Integer, default=0)
    favorites_added = Column(Integer, default=0)

    # Engagement metrics
    tours_requested = Column(Integer, default=0)
    tours_completed = Column(Integer, default=0)
    messages_sent = Column(Integer, default=0)
    conversations_started = Column(Integer, default=0)

    # Device preferences
    primary_device = Column(Enum(DeviceType))
    device_usage = Column(JSON)  # {"desktop": 60, "mobile": 40}

    # Behavioral patterns
    most_active_hour = Column(Integer)  # 0-23
    most_active_day = Column(Integer)  # 0-6 (Monday=0)
    preferred_property_types = Column(JSON)  # ["apartment", "house"]
    avg_price_range = Column(JSON)  # {"min": 100000, "max": 300000}

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationships
    user = relationship("User")

    # Indexes
    __table_args__ = (
        Index("idx_user_analytics_user_id", "user_id"),
        Index("idx_user_analytics_date", "date"),
        Index("idx_user_analytics_user_date", "user_id", "date", unique=True),
    )

    def __repr__(self):
        return f"<UserAnalytics {self.user_id} - {self.date}>"


class SearchAnalytics(Base):
    """Analytics for search queries and results."""

    __tablename__ = "search_analytics"

    id = Column(PostgresUUID(as_uuid=True), primary_key=True, default=uuid4)

    # Search details
    search_query = Column(String(500))
    search_filters = Column(JSON)  # Applied filters
    search_location = Column(String(200))

    # Results
    results_count = Column(Integer, default=0)
    results_clicked = Column(Integer, default=0)
    first_click_position = Column(Integer)  # Position of first clicked result

    # User context
    user_id = Column(PostgresUUID(as_uuid=True), ForeignKey("users.id"))
    session_id = Column(String(100))

    # Performance
    search_duration = Column(Integer)  # Time to return results in ms

    # Geographic context
    user_location = Column(JSON)  # {"lat": 18.4861, "lng": -69.9312}

    timestamp = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    user = relationship("User")

    # Indexes
    __table_args__ = (
        Index("idx_search_analytics_timestamp", "timestamp"),
        Index("idx_search_analytics_user_id", "user_id"),
        Index("idx_search_analytics_location", "search_location"),
        Index("idx_search_analytics_query", "search_query"),
    )

    def __repr__(self):
        return f"<SearchAnalytics '{self.search_query}' - {self.timestamp}>"


class MarketAnalytics(Base):
    """Market-level analytics and trends."""

    __tablename__ = "market_analytics"

    id = Column(PostgresUUID(as_uuid=True), primary_key=True, default=uuid4)

    # Geographic scope
    location = Column(String(200), nullable=False)  # "Santo Domingo", "Santiago", etc.
    location_type = Column(String(50), nullable=False)  # "city", "province", "sector"

    # Time period
    date = Column(DateTime(timezone=True), nullable=False)
    period_type = Column(String(20), nullable=False)  # "daily", "weekly", "monthly"

    # Property metrics
    total_properties = Column(Integer, default=0)
    new_properties = Column(Integer, default=0)
    sold_properties = Column(Integer, default=0)
    price_changes = Column(Integer, default=0)

    # Price analytics
    avg_price = Column(Numeric(12, 2))
    median_price = Column(Numeric(12, 2))
    min_price = Column(Numeric(12, 2))
    max_price = Column(Numeric(12, 2))
    price_per_sqm_avg = Column(Numeric(8, 2))

    # Market activity
    total_views = Column(Integer, default=0)
    total_searches = Column(Integer, default=0)
    total_tours = Column(Integer, default=0)

    # Demand indicators
    views_per_property = Column(Numeric(8, 2))
    tours_per_property = Column(Numeric(8, 2))
    time_on_market_avg = Column(Integer)  # Days

    # Property type breakdown
    property_type_distribution = Column(JSON)  # {"apartment": 60, "house": 30, ...}

    # Trends (compared to previous period)
    price_trend = Column(Numeric(5, 2))  # Percentage change
    activity_trend = Column(Numeric(5, 2))  # Percentage change in views
    inventory_trend = Column(Numeric(5, 2))  # Percentage change in properties

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Indexes
    __table_args__ = (
        Index("idx_market_analytics_location", "location"),
        Index("idx_market_analytics_date", "date"),
        Index("idx_market_analytics_location_date", "location", "date"),
        Index("idx_market_analytics_period_type", "period_type"),
        # Unique constraint for location + date + period_type
        Index(
            "idx_market_analytics_unique",
            "location",
            "date",
            "period_type",
            unique=True,
        ),
    )

    def __repr__(self):
        return f"<MarketAnalytics {self.location} - {self.date}>"


class ConversionFunnel(Base):
    """Conversion funnel analytics."""

    __tablename__ = "conversion_funnels"

    id = Column(PostgresUUID(as_uuid=True), primary_key=True, default=uuid4)

    # Funnel definition
    funnel_name = Column(String(100), nullable=False)
    funnel_steps = Column(
        JSON, nullable=False
    )  # ["property_view", "contact", "tour", "conversion"]

    # Time period
    date = Column(DateTime(timezone=True), nullable=False)

    # Step metrics
    step_counts = Column(
        JSON, nullable=False
    )  # {"property_view": 1000, "contact": 100, ...}
    step_conversion_rates = Column(JSON)  # {"contact": 10.0, "tour": 50.0, ...}

    # Segmentation
    segment_type = Column(String(50))  # "device", "location", "user_type", etc.
    segment_value = Column(String(100))  # "mobile", "Santo Domingo", "verified", etc.

    # Overall metrics
    total_entries = Column(Integer, default=0)
    total_conversions = Column(Integer, default=0)
    overall_conversion_rate = Column(Numeric(5, 2))

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Indexes
    __table_args__ = (
        Index("idx_conversion_funnels_name", "funnel_name"),
        Index("idx_conversion_funnels_date", "date"),
        Index("idx_conversion_funnels_segment", "segment_type", "segment_value"),
        # Unique constraint for funnel + date + segment
        Index(
            "idx_conversion_funnels_unique",
            "funnel_name",
            "date",
            "segment_type",
            "segment_value",
            unique=True,
        ),
    )

    def __repr__(self):
        return f"<ConversionFunnel {self.funnel_name} - {self.date}>"
