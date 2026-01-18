"""Analytics schemas for API requests and responses."""

from datetime import datetime
from decimal import Decimal
from typing import Any, Dict, List, Optional
from uuid import UUID

from pydantic import BaseModel, Field, validator


class PropertyPerformanceMetrics(BaseModel):
    """Property performance metrics response."""

    total_views: int = Field(..., description="Total number of views")
    unique_views: int = Field(..., description="Number of unique views")
    tour_requests: int = Field(..., description="Number of tour requests")
    contact_requests: int = Field(..., description="Number of contact requests")
    favorites_added: int = Field(..., description="Number of times added to favorites")
    shares: int = Field(..., description="Number of times shared")
    conversion_rate: float = Field(..., description="Conversion rate percentage")
    avg_view_duration: int = Field(..., description="Average view duration in seconds")


class DailyTrend(BaseModel):
    """Daily trend data point."""

    date: str = Field(..., description="Date in ISO format")
    views: int = Field(..., description="Views for this date")
    unique_views: int = Field(..., description="Unique views for this date")
    tour_requests: int = Field(..., description="Tour requests for this date")
    conversion_rate: float = Field(..., description="Conversion rate for this date")


class GeographicData(BaseModel):
    """Geographic distribution data."""

    top_countries: Dict[str, int] = Field(
        ..., description="Top countries by view count"
    )
    top_cities: Dict[str, int] = Field(..., description="Top cities by view count")


class PropertyPerformanceResponse(BaseModel):
    """Property performance analytics response."""

    property_id: str = Field(..., description="Property ID")
    period: Dict[str, str] = Field(..., description="Analysis period")
    metrics: PropertyPerformanceMetrics = Field(..., description="Performance metrics")
    daily_trends: List[DailyTrend] = Field(..., description="Daily trend data")
    geographic_data: GeographicData = Field(..., description="Geographic distribution")


class UserEngagementMetrics(BaseModel):
    """User engagement metrics."""

    total_sessions: int = Field(..., description="Total number of sessions")
    avg_session_duration: int = Field(
        ..., description="Average session duration in seconds"
    )
    avg_pages_per_session: float = Field(..., description="Average pages per session")
    total_properties_viewed: int = Field(..., description="Total properties viewed")
    unique_properties_viewed: int = Field(..., description="Unique properties viewed")
    total_searches: int = Field(..., description="Total searches performed")
    total_tours_requested: int = Field(..., description="Total tours requested")
    total_messages_sent: int = Field(..., description="Total messages sent")


class ActivityTimelineItem(BaseModel):
    """Activity timeline item."""

    event_type: str = Field(..., description="Type of event")
    event_name: str = Field(..., description="Event name")
    timestamp: str = Field(..., description="Event timestamp in ISO format")
    property_id: Optional[str] = Field(None, description="Related property ID")
    page_url: Optional[str] = Field(None, description="Page URL")
    device_type: Optional[str] = Field(None, description="Device type")


class BehavioralPatterns(BaseModel):
    """User behavioral patterns."""

    primary_device: Optional[str] = Field(None, description="Primary device type")
    device_usage: Dict[str, int] = Field(..., description="Device usage distribution")
    most_active_hour: Optional[int] = Field(None, description="Most active hour (0-23)")
    most_active_day: Optional[int] = Field(
        None, description="Most active day (0-6, Monday=0)"
    )
    preferred_property_types: List[str] = Field(
        ..., description="Preferred property types"
    )
    avg_price_range: Dict[str, int] = Field(..., description="Average price range")


class UserEngagementResponse(BaseModel):
    """User engagement analytics response."""

    user_id: str = Field(..., description="User ID")
    period_days: int = Field(..., description="Analysis period in days")
    summary: UserEngagementMetrics = Field(
        ..., description="Engagement metrics summary"
    )
    activity_timeline: List[ActivityTimelineItem] = Field(
        ..., description="Recent activity timeline"
    )
    behavioral_patterns: BehavioralPatterns = Field(
        ..., description="Behavioral patterns"
    )


class MarketInsight(BaseModel):
    """Market insight data."""

    location: str = Field(..., description="Location name")
    location_type: str = Field(
        ..., description="Location type (city, province, sector)"
    )
    total_properties: int = Field(..., description="Total properties in market")
    new_properties: int = Field(..., description="New properties this period")
    avg_price: Optional[float] = Field(None, description="Average price")
    median_price: Optional[float] = Field(None, description="Median price")
    price_per_sqm_avg: Optional[float] = Field(
        None, description="Average price per square meter"
    )
    total_views: int = Field(..., description="Total views in market")
    views_per_property: Optional[float] = Field(
        None, description="Average views per property"
    )
    time_on_market_avg: Optional[int] = Field(
        None, description="Average time on market in days"
    )
    price_trend: Optional[float] = Field(None, description="Price trend percentage")
    activity_trend: Optional[float] = Field(
        None, description="Activity trend percentage"
    )
    property_type_distribution: Dict[str, int] = Field(
        ..., description="Property type distribution"
    )


class MarketInsightsResponse(BaseModel):
    """Market insights response."""

    period: Dict[str, str] = Field(..., description="Analysis period")
    insights: List[MarketInsight] = Field(
        ..., description="Market insights by location"
    )


class PropertyComparison(BaseModel):
    """Property comparison data."""

    property_id: str = Field(..., description="Property ID")
    title: str = Field(..., description="Property title")
    price: Optional[float] = Field(None, description="Property price")
    views: int = Field(..., description="Total views")
    tour_requests: int = Field(..., description="Tour requests")
    conversion_rate: float = Field(..., description="Conversion rate")
    days_on_market: Optional[int] = Field(None, description="Days on market")
    performance_score: float = Field(..., description="Performance score (0-100)")


class PropertyComparisonResponse(BaseModel):
    """Property comparison response."""

    target_property: PropertyComparison = Field(..., description="Target property data")
    similar_properties: List[PropertyComparison] = Field(
        ..., description="Similar properties for comparison"
    )
    market_averages: Dict[str, float] = Field(..., description="Market averages")


class AnalyticsExportRequest(BaseModel):
    """Analytics data export request."""

    export_type: str = Field(
        ...,
        description="Type of export (property_performance, user_engagement, market_insights)",
    )
    start_date: datetime = Field(..., description="Start date for export")
    end_date: datetime = Field(..., description="End date for export")
    format: str = Field("csv", description="Export format (csv, excel, json)")
    filters: Optional[Dict[str, Any]] = Field(None, description="Additional filters")

    @validator("export_type")
    def validate_export_type(cls, v):
        allowed_types = [
            "property_performance",
            "user_engagement",
            "market_insights",
            "search_analytics",
        ]
        if v not in allowed_types:
            raise ValueError(f'export_type must be one of: {", ".join(allowed_types)}')
        return v

    @validator("format")
    def validate_format(cls, v):
        allowed_formats = ["csv", "excel", "json"]
        if v not in allowed_formats:
            raise ValueError(f'format must be one of: {", ".join(allowed_formats)}')
        return v

    @validator("end_date")
    def validate_date_range(cls, v, values):
        if "start_date" in values and v <= values["start_date"]:
            raise ValueError("end_date must be after start_date")
        return v


class AnalyticsExportResponse(BaseModel):
    """Analytics export response."""

    export_id: str = Field(..., description="Export job ID")
    status: str = Field(..., description="Export status")
    download_url: Optional[str] = Field(None, description="Download URL when ready")
    created_at: str = Field(..., description="Export creation timestamp")
    expires_at: Optional[str] = Field(None, description="Download URL expiration")


class SearchAnalyticsMetrics(BaseModel):
    """Search analytics metrics."""

    total_searches: int = Field(..., description="Total number of searches")
    unique_users: int = Field(..., description="Unique users who searched")
    avg_results_count: float = Field(
        ..., description="Average number of results per search"
    )
    avg_search_duration: float = Field(
        ..., description="Average search duration in milliseconds"
    )
    click_through_rate: float = Field(..., description="Click-through rate percentage")
    top_queries: List[Dict[str, Any]] = Field(..., description="Top search queries")
    top_locations: List[Dict[str, Any]] = Field(
        ..., description="Top searched locations"
    )
    popular_filters: Dict[str, int] = Field(..., description="Popular filter usage")


class SearchAnalyticsResponse(BaseModel):
    """Search analytics response."""

    period: Dict[str, str] = Field(..., description="Analysis period")
    metrics: SearchAnalyticsMetrics = Field(..., description="Search metrics")


class ConversionFunnelStep(BaseModel):
    """Conversion funnel step data."""

    step_name: str = Field(..., description="Step name")
    count: int = Field(..., description="Number of users at this step")
    conversion_rate: Optional[float] = Field(
        None, description="Conversion rate from previous step"
    )
    drop_off_rate: Optional[float] = Field(
        None, description="Drop-off rate from previous step"
    )


class ConversionFunnelResponse(BaseModel):
    """Conversion funnel analytics response."""

    funnel_name: str = Field(..., description="Funnel name")
    period: Dict[str, str] = Field(..., description="Analysis period")
    total_entries: int = Field(..., description="Total funnel entries")
    total_conversions: int = Field(..., description="Total conversions")
    overall_conversion_rate: float = Field(..., description="Overall conversion rate")
    steps: List[ConversionFunnelStep] = Field(..., description="Funnel steps")


class AnalyticsInsight(BaseModel):
    """Analytics insight or recommendation."""

    type: str = Field(..., description="Insight type")
    title: str = Field(..., description="Insight title")
    description: str = Field(..., description="Insight description")
    impact: str = Field(..., description="Potential impact (high, medium, low)")
    action_items: List[str] = Field(..., description="Recommended action items")
    data: Optional[Dict[str, Any]] = Field(None, description="Supporting data")


class AnalyticsInsightsResponse(BaseModel):
    """Analytics insights response."""

    property_id: Optional[str] = Field(
        None, description="Property ID (if property-specific)"
    )
    user_id: Optional[str] = Field(None, description="User ID (if user-specific)")
    insights: List[AnalyticsInsight] = Field(..., description="Generated insights")
    generated_at: str = Field(..., description="Insights generation timestamp")
