"""Analytics service for tracking events and generating insights."""

import json
import logging
from datetime import datetime, timedelta
from decimal import Decimal
from typing import Any, Dict, List, Optional
from uuid import UUID

from sqlalchemy import and_, desc, func, select, text
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from sqlalchemy.sql.sqltypes import Numeric

from ..database import get_db_session
from ..models.analytics import (
    AnalyticsEvent,
    ConversionFunnel,
    DeviceType,
    EventType,
    MarketAnalytics,
    PropertyAnalytics,
    SearchAnalytics,
    UserAnalytics,
)
from ..models.property import Property
from ..models.user import User
from ..services.elasticsearch_service import elasticsearch_service
from ..utils.exceptions import NiceHouseError

logger = logging.getLogger(__name__)


class AnalyticsError(NiceHouseError):
    """Analytics service errors."""

    pass


class AnalyticsService:
    """Service for analytics data collection and processing."""

    def __init__(self):
        self.elasticsearch = elasticsearch_service

    async def track_event(
        self,
        event_type: EventType,
        event_name: str,
        user_id: Optional[UUID] = None,
        session_id: Optional[str] = None,
        anonymous_id: Optional[str] = None,
        property_id: Optional[UUID] = None,
        tour_id: Optional[UUID] = None,
        conversation_id: Optional[UUID] = None,
        event_data: Optional[Dict[str, Any]] = None,
        page_url: Optional[str] = None,
        referrer_url: Optional[str] = None,
        user_agent: Optional[str] = None,
        ip_address: Optional[str] = None,
        device_type: Optional[DeviceType] = None,
        browser: Optional[str] = None,
        os: Optional[str] = None,
        country: Optional[str] = None,
        city: Optional[str] = None,
        duration: Optional[int] = None,
        db: Optional[AsyncSession] = None,
    ) -> Dict[str, Any]:
        """Track an analytics event."""

        if db is None:
            async with get_db_session() as db:
                return await self._track_event_impl(
                    event_type,
                    event_name,
                    user_id,
                    session_id,
                    anonymous_id,
                    property_id,
                    tour_id,
                    conversation_id,
                    event_data,
                    page_url,
                    referrer_url,
                    user_agent,
                    ip_address,
                    device_type,
                    browser,
                    os,
                    country,
                    city,
                    duration,
                    db,
                )
        else:
            return await self._track_event_impl(
                event_type,
                event_name,
                user_id,
                session_id,
                anonymous_id,
                property_id,
                tour_id,
                conversation_id,
                event_data,
                page_url,
                referrer_url,
                user_agent,
                ip_address,
                device_type,
                browser,
                os,
                country,
                city,
                duration,
                db,
            )

    async def _track_event_impl(
        self,
        event_type: EventType,
        event_name: str,
        user_id: Optional[UUID],
        session_id: Optional[str],
        anonymous_id: Optional[str],
        property_id: Optional[UUID],
        tour_id: Optional[UUID],
        conversation_id: Optional[UUID],
        event_data: Optional[Dict[str, Any]],
        page_url: Optional[str],
        referrer_url: Optional[str],
        user_agent: Optional[str],
        ip_address: Optional[str],
        device_type: Optional[DeviceType],
        browser: Optional[str],
        os: Optional[str],
        country: Optional[str],
        city: Optional[str],
        duration: Optional[int],
        db: AsyncSession,
    ) -> Dict[str, Any]:
        """Internal implementation of track_event."""

        try:
            # Determine event category
            event_category = self._get_event_category(event_type)

            # Create analytics event
            event = AnalyticsEvent(
                event_type=event_type,
                event_name=event_name,
                event_category=event_category,
                user_id=user_id,
                session_id=session_id,
                anonymous_id=anonymous_id,
                property_id=property_id,
                tour_id=tour_id,
                conversation_id=conversation_id,
                event_data=event_data,
                page_url=page_url,
                referrer_url=referrer_url,
                user_agent=user_agent,
                ip_address=ip_address,
                device_type=device_type,
                browser=browser,
                os=os,
                country=country,
                city=city,
                duration=duration,
            )

            db.add(event)
            await db.commit()

            # Send to Elasticsearch for real-time analytics
            await self._send_to_elasticsearch(event)

            logger.debug(f"Tracked event: {event_type.value} - {event_name}")

            return {
                "success": True,
                "event_id": str(event.id),
                "timestamp": event.timestamp.isoformat(),
            }

        except Exception as e:
            await db.rollback()
            logger.error(f"Failed to track event: {e}")
            raise AnalyticsError(f"Failed to track event: {e}")

    def _get_event_category(self, event_type: EventType) -> str:
        """Get event category from event type."""

        category_mapping = {
            EventType.PAGE_VIEW: "navigation",
            EventType.PROPERTY_VIEW: "property",
            EventType.PROPERTY_SEARCH: "search",
            EventType.PROPERTY_FAVORITE: "engagement",
            EventType.PROPERTY_UNFAVORITE: "engagement",
            EventType.PROPERTY_SHARE: "engagement",
            EventType.PROPERTY_CONTACT: "conversion",
            EventType.TOUR_REQUEST: "conversion",
            EventType.TOUR_COMPLETE: "conversion",
            EventType.CHAT_START: "communication",
            EventType.CHAT_MESSAGE: "communication",
            EventType.USER_REGISTER: "user",
            EventType.USER_LOGIN: "user",
            EventType.USER_LOGOUT: "user",
            EventType.VERIFICATION_START: "verification",
            EventType.VERIFICATION_COMPLETE: "verification",
            EventType.SEARCH_SAVE: "engagement",
            EventType.NOTIFICATION_CLICK: "notification",
            EventType.EMAIL_OPEN: "email",
            EventType.EMAIL_CLICK: "email",
        }

        return category_mapping.get(event_type, "other")

    async def _send_to_elasticsearch(self, event: AnalyticsEvent):
        """Send event to Elasticsearch for real-time analytics."""

        try:
            # Prepare document for Elasticsearch
            doc = {
                "event_id": str(event.id),
                "event_type": event.event_type.value,
                "event_name": event.event_name,
                "event_category": event.event_category,
                "user_id": str(event.user_id) if event.user_id else None,
                "session_id": event.session_id,
                "anonymous_id": event.anonymous_id,
                "property_id": str(event.property_id) if event.property_id else None,
                "tour_id": str(event.tour_id) if event.tour_id else None,
                "conversation_id": (
                    str(event.conversation_id) if event.conversation_id else None
                ),
                "event_data": event.event_data,
                "page_url": event.page_url,
                "referrer_url": event.referrer_url,
                "user_agent": event.user_agent,
                "ip_address": event.ip_address,
                "device_type": event.device_type.value if event.device_type else None,
                "browser": event.browser,
                "os": event.os,
                "country": event.country,
                "city": event.city,
                "timestamp": event.timestamp.isoformat(),
                "duration": event.duration,
            }

            # Index in Elasticsearch
            index_name = f"nicehouse-events-{datetime.utcnow().strftime('%Y-%m')}"
            await self.elasticsearch.index_document(
                index=index_name, doc_id=str(event.id), document=doc
            )

        except Exception as e:
            logger.warning(f"Failed to send event to Elasticsearch: {e}")
            # Don't raise error - Elasticsearch is optional for event tracking

    async def track_property_view(
        self,
        property_id: UUID,
        user_id: Optional[UUID] = None,
        session_id: Optional[str] = None,
        referrer_url: Optional[str] = None,
        device_type: Optional[DeviceType] = None,
        duration: Optional[int] = None,
        db: Optional[AsyncSession] = None,
    ) -> Dict[str, Any]:
        """Track a property view event."""

        return await self.track_event(
            event_type=EventType.PROPERTY_VIEW,
            event_name="property_viewed",
            user_id=user_id,
            session_id=session_id,
            property_id=property_id,
            event_data={"view_type": "detail_page", "referrer": referrer_url},
            referrer_url=referrer_url,
            device_type=device_type,
            duration=duration,
            db=db,
        )

    async def track_search(
        self,
        search_query: Optional[str] = None,
        search_filters: Optional[Dict[str, Any]] = None,
        search_location: Optional[str] = None,
        results_count: int = 0,
        user_id: Optional[UUID] = None,
        session_id: Optional[str] = None,
        search_duration: Optional[int] = None,
        user_location: Optional[Dict[str, float]] = None,
        db: Optional[AsyncSession] = None,
    ) -> Dict[str, Any]:
        """Track a search event."""

        if db is None:
            async with get_db_session() as db:
                return await self._track_search_impl(
                    search_query,
                    search_filters,
                    search_location,
                    results_count,
                    user_id,
                    session_id,
                    search_duration,
                    user_location,
                    db,
                )
        else:
            return await self._track_search_impl(
                search_query,
                search_filters,
                search_location,
                results_count,
                user_id,
                session_id,
                search_duration,
                user_location,
                db,
            )

    async def _track_search_impl(
        self,
        search_query: Optional[str],
        search_filters: Optional[Dict[str, Any]],
        search_location: Optional[str],
        results_count: int,
        user_id: Optional[UUID],
        session_id: Optional[str],
        search_duration: Optional[int],
        user_location: Optional[Dict[str, float]],
        db: AsyncSession,
    ) -> Dict[str, Any]:
        """Internal implementation of track_search."""

        try:
            # Create search analytics record
            search_analytics = SearchAnalytics(
                search_query=search_query,
                search_filters=search_filters,
                search_location=search_location,
                results_count=results_count,
                user_id=user_id,
                session_id=session_id,
                search_duration=search_duration,
                user_location=user_location,
            )

            db.add(search_analytics)

            # Also track as general event
            await self.track_event(
                event_type=EventType.PROPERTY_SEARCH,
                event_name="property_search",
                user_id=user_id,
                session_id=session_id,
                event_data={
                    "query": search_query,
                    "filters": search_filters,
                    "location": search_location,
                    "results_count": results_count,
                    "duration_ms": search_duration,
                },
                db=db,
            )

            await db.commit()

            return {"success": True, "search_id": str(search_analytics.id)}

        except Exception as e:
            await db.rollback()
            logger.error(f"Failed to track search: {e}")
            raise AnalyticsError(f"Failed to track search: {e}")

    async def update_property_analytics(
        self,
        property_id: UUID,
        date: Optional[datetime] = None,
        hour: Optional[int] = None,
        db: Optional[AsyncSession] = None,
    ) -> Dict[str, Any]:
        """Update aggregated property analytics."""

        if db is None:
            async with get_db_session() as db:
                return await self._update_property_analytics_impl(
                    property_id, date, hour, db
                )
        else:
            return await self._update_property_analytics_impl(
                property_id, date, hour, db
            )

    async def _update_property_analytics_impl(
        self,
        property_id: UUID,
        date: Optional[datetime],
        hour: Optional[int],
        db: AsyncSession,
    ) -> Dict[str, Any]:
        """Internal implementation of update_property_analytics."""

        try:
            if date is None:
                date = datetime.utcnow().replace(minute=0, second=0, microsecond=0)

            # Get or create property analytics record
            result = await db.execute(
                select(PropertyAnalytics).where(
                    and_(
                        PropertyAnalytics.property_id == property_id,
                        PropertyAnalytics.date == date,
                        PropertyAnalytics.hour == hour,
                    )
                )
            )
            analytics = result.scalar_one_or_none()

            if not analytics:
                analytics = PropertyAnalytics(
                    property_id=property_id, date=date, hour=hour
                )
                db.add(analytics)

            # Calculate time range for aggregation
            if hour is not None:
                # Hourly analytics
                start_time = date.replace(hour=hour, minute=0, second=0, microsecond=0)
                end_time = start_time + timedelta(hours=1)
            else:
                # Daily analytics
                start_time = date.replace(hour=0, minute=0, second=0, microsecond=0)
                end_time = start_time + timedelta(days=1)

            # Aggregate view metrics
            view_stats = await db.execute(
                select(
                    func.count(AnalyticsEvent.id).label("total_views"),
                    func.count(func.distinct(AnalyticsEvent.user_id)).label(
                        "unique_users"
                    ),
                    func.count(func.distinct(AnalyticsEvent.session_id)).label(
                        "unique_sessions"
                    ),
                    func.sum(
                        func.case((AnalyticsEvent.user_id.is_not(None), 1), else_=0)
                    ).label("authenticated_views"),
                    func.sum(
                        func.case((AnalyticsEvent.user_id.is_(None), 1), else_=0)
                    ).label("anonymous_views"),
                    func.sum(
                        func.case(
                            (AnalyticsEvent.device_type == DeviceType.DESKTOP, 1),
                            else_=0,
                        )
                    ).label("desktop_views"),
                    func.sum(
                        func.case(
                            (AnalyticsEvent.device_type == DeviceType.MOBILE, 1),
                            else_=0,
                        )
                    ).label("mobile_views"),
                    func.sum(
                        func.case(
                            (AnalyticsEvent.device_type == DeviceType.TABLET, 1),
                            else_=0,
                        )
                    ).label("tablet_views"),
                    func.avg(AnalyticsEvent.duration).label("avg_duration"),
                ).where(
                    and_(
                        AnalyticsEvent.property_id == property_id,
                        AnalyticsEvent.event_type == EventType.PROPERTY_VIEW,
                        AnalyticsEvent.timestamp >= start_time,
                        AnalyticsEvent.timestamp < end_time,
                    )
                )
            )

            view_data = view_stats.first()

            # Update analytics record
            analytics.total_views = view_data.total_views or 0
            analytics.unique_views = view_data.unique_sessions or 0
            analytics.authenticated_views = view_data.authenticated_views or 0
            analytics.anonymous_views = view_data.anonymous_views or 0
            analytics.desktop_views = view_data.desktop_views or 0
            analytics.mobile_views = view_data.mobile_views or 0
            analytics.tablet_views = view_data.tablet_views or 0
            analytics.view_duration_avg = (
                int(view_data.avg_duration or 0) // 1000
            )  # Convert to seconds

            # Aggregate engagement metrics
            engagement_stats = await db.execute(
                select(
                    func.sum(
                        func.case(
                            (
                                AnalyticsEvent.event_type
                                == EventType.PROPERTY_FAVORITE,
                                1,
                            ),
                            else_=0,
                        )
                    ).label("favorites_added"),
                    func.sum(
                        func.case(
                            (
                                AnalyticsEvent.event_type
                                == EventType.PROPERTY_UNFAVORITE,
                                1,
                            ),
                            else_=0,
                        )
                    ).label("favorites_removed"),
                    func.sum(
                        func.case(
                            (AnalyticsEvent.event_type == EventType.PROPERTY_SHARE, 1),
                            else_=0,
                        )
                    ).label("shares"),
                    func.sum(
                        func.case(
                            (
                                AnalyticsEvent.event_type == EventType.PROPERTY_CONTACT,
                                1,
                            ),
                            else_=0,
                        )
                    ).label("contact_requests"),
                    func.sum(
                        func.case(
                            (AnalyticsEvent.event_type == EventType.TOUR_REQUEST, 1),
                            else_=0,
                        )
                    ).label("tour_requests"),
                ).where(
                    and_(
                        AnalyticsEvent.property_id == property_id,
                        AnalyticsEvent.timestamp >= start_time,
                        AnalyticsEvent.timestamp < end_time,
                    )
                )
            )

            engagement_data = engagement_stats.first()

            analytics.favorites_added = engagement_data.favorites_added or 0
            analytics.favorites_removed = engagement_data.favorites_removed or 0
            analytics.shares = engagement_data.shares or 0
            analytics.contact_requests = engagement_data.contact_requests or 0
            analytics.tour_requests = engagement_data.tour_requests or 0

            # Calculate conversion rate
            if analytics.total_views > 0:
                total_conversions = analytics.contact_requests + analytics.tour_requests
                analytics.conversion_rate = (
                    total_conversions / analytics.total_views
                ) * 100
            else:
                analytics.conversion_rate = 0

            # Get geographic data
            geo_stats = await db.execute(
                select(
                    AnalyticsEvent.country,
                    AnalyticsEvent.city,
                    func.count(AnalyticsEvent.id).label("count"),
                )
                .where(
                    and_(
                        AnalyticsEvent.property_id == property_id,
                        AnalyticsEvent.event_type == EventType.PROPERTY_VIEW,
                        AnalyticsEvent.timestamp >= start_time,
                        AnalyticsEvent.timestamp < end_time,
                        AnalyticsEvent.country.is_not(None),
                    )
                )
                .group_by(AnalyticsEvent.country, AnalyticsEvent.city)
                .order_by(desc("count"))
                .limit(10)
            )

            countries = {}
            cities = {}

            for row in geo_stats:
                if row.country:
                    countries[row.country] = countries.get(row.country, 0) + row.count
                if row.city:
                    cities[row.city] = cities.get(row.city, 0) + row.count

            analytics.top_countries = countries
            analytics.top_cities = cities
            analytics.updated_at = datetime.utcnow()

            await db.commit()

            logger.debug(f"Updated property analytics for {property_id}")

            return {
                "success": True,
                "property_id": str(property_id),
                "total_views": analytics.total_views,
                "unique_views": analytics.unique_views,
                "conversion_rate": float(analytics.conversion_rate or 0),
            }

        except Exception as e:
            await db.rollback()
            logger.error(f"Failed to update property analytics: {e}")
            raise AnalyticsError(f"Failed to update property analytics: {e}")

    async def get_property_performance(
        self,
        property_id: UUID,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        db: Optional[AsyncSession] = None,
    ) -> Dict[str, Any]:
        """Get property performance metrics."""

        if db is None:
            async with get_db_session() as db:
                return await self._get_property_performance_impl(
                    property_id, start_date, end_date, db
                )
        else:
            return await self._get_property_performance_impl(
                property_id, start_date, end_date, db
            )

    async def _get_property_performance_impl(
        self,
        property_id: UUID,
        start_date: Optional[datetime],
        end_date: Optional[datetime],
        db: AsyncSession,
    ) -> Dict[str, Any]:
        """Internal implementation of get_property_performance."""

        try:
            if end_date is None:
                end_date = datetime.utcnow()
            if start_date is None:
                start_date = end_date - timedelta(days=30)

            # Get aggregated analytics
            result = await db.execute(
                select(
                    func.sum(PropertyAnalytics.total_views).label("total_views"),
                    func.sum(PropertyAnalytics.unique_views).label("unique_views"),
                    func.sum(PropertyAnalytics.tour_requests).label("tour_requests"),
                    func.sum(PropertyAnalytics.contact_requests).label(
                        "contact_requests"
                    ),
                    func.sum(PropertyAnalytics.favorites_added).label(
                        "favorites_added"
                    ),
                    func.sum(PropertyAnalytics.shares).label("shares"),
                    func.avg(PropertyAnalytics.conversion_rate).label(
                        "avg_conversion_rate"
                    ),
                    func.avg(PropertyAnalytics.view_duration_avg).label(
                        "avg_view_duration"
                    ),
                ).where(
                    and_(
                        PropertyAnalytics.property_id == property_id,
                        PropertyAnalytics.date >= start_date,
                        PropertyAnalytics.date <= end_date,
                    )
                )
            )

            metrics = result.first()

            # Get daily trend data
            daily_result = await db.execute(
                select(
                    PropertyAnalytics.date,
                    PropertyAnalytics.total_views,
                    PropertyAnalytics.unique_views,
                    PropertyAnalytics.tour_requests,
                    PropertyAnalytics.conversion_rate,
                )
                .where(
                    and_(
                        PropertyAnalytics.property_id == property_id,
                        PropertyAnalytics.date >= start_date,
                        PropertyAnalytics.date <= end_date,
                        PropertyAnalytics.hour.is_(None),  # Daily records only
                    )
                )
                .order_by(PropertyAnalytics.date)
            )

            daily_trends = []
            for row in daily_result:
                daily_trends.append(
                    {
                        "date": row.date.isoformat(),
                        "views": row.total_views or 0,
                        "unique_views": row.unique_views or 0,
                        "tour_requests": row.tour_requests or 0,
                        "conversion_rate": float(row.conversion_rate or 0),
                    }
                )

            # Get top countries and cities
            latest_analytics = await db.execute(
                select(PropertyAnalytics)
                .where(PropertyAnalytics.property_id == property_id)
                .order_by(desc(PropertyAnalytics.date))
                .limit(1)
            )

            latest = latest_analytics.scalar_one_or_none()

            return {
                "property_id": str(property_id),
                "period": {
                    "start_date": start_date.isoformat(),
                    "end_date": end_date.isoformat(),
                },
                "metrics": {
                    "total_views": metrics.total_views or 0,
                    "unique_views": metrics.unique_views or 0,
                    "tour_requests": metrics.tour_requests or 0,
                    "contact_requests": metrics.contact_requests or 0,
                    "favorites_added": metrics.favorites_added or 0,
                    "shares": metrics.shares or 0,
                    "conversion_rate": float(metrics.avg_conversion_rate or 0),
                    "avg_view_duration": int(metrics.avg_view_duration or 0),
                },
                "daily_trends": daily_trends,
                "geographic_data": {
                    "top_countries": latest.top_countries if latest else {},
                    "top_cities": latest.top_cities if latest else {},
                },
            }

        except Exception as e:
            logger.error(f"Failed to get property performance: {e}")
            raise AnalyticsError(f"Failed to get property performance: {e}")

    async def get_user_behavior_insights(
        self, user_id: UUID, days: int = 30, db: Optional[AsyncSession] = None
    ) -> Dict[str, Any]:
        """Get user behavior insights."""

        if db is None:
            async with get_db_session() as db:
                return await self._get_user_behavior_insights_impl(user_id, days, db)
        else:
            return await self._get_user_behavior_insights_impl(user_id, days, db)

    async def _get_user_behavior_insights_impl(
        self, user_id: UUID, days: int, db: AsyncSession
    ) -> Dict[str, Any]:
        """Internal implementation of get_user_behavior_insights."""

        try:
            end_date = datetime.utcnow()
            start_date = end_date - timedelta(days=days)

            # Get user analytics summary
            result = await db.execute(
                select(
                    func.sum(UserAnalytics.sessions).label("total_sessions"),
                    func.avg(UserAnalytics.session_duration_avg).label(
                        "avg_session_duration"
                    ),
                    func.avg(UserAnalytics.pages_per_session).label(
                        "avg_pages_per_session"
                    ),
                    func.sum(UserAnalytics.properties_viewed).label(
                        "total_properties_viewed"
                    ),
                    func.sum(UserAnalytics.unique_properties_viewed).label(
                        "unique_properties_viewed"
                    ),
                    func.sum(UserAnalytics.searches_performed).label("total_searches"),
                    func.sum(UserAnalytics.tours_requested).label(
                        "total_tours_requested"
                    ),
                    func.sum(UserAnalytics.messages_sent).label("total_messages_sent"),
                ).where(
                    and_(
                        UserAnalytics.user_id == user_id,
                        UserAnalytics.date >= start_date,
                        UserAnalytics.date <= end_date,
                    )
                )
            )

            summary = result.first()

            # Get recent activity
            recent_events = await db.execute(
                select(AnalyticsEvent)
                .where(
                    and_(
                        AnalyticsEvent.user_id == user_id,
                        AnalyticsEvent.timestamp >= start_date,
                    )
                )
                .order_by(desc(AnalyticsEvent.timestamp))
                .limit(50)
            )

            activity_timeline = []
            for event in recent_events.scalars():
                activity_timeline.append(
                    {
                        "event_type": event.event_type.value,
                        "event_name": event.event_name,
                        "timestamp": event.timestamp.isoformat(),
                        "property_id": (
                            str(event.property_id) if event.property_id else None
                        ),
                        "page_url": event.page_url,
                        "device_type": (
                            event.device_type.value if event.device_type else None
                        ),
                    }
                )

            # Get latest user analytics for behavioral patterns
            latest_analytics = await db.execute(
                select(UserAnalytics)
                .where(UserAnalytics.user_id == user_id)
                .order_by(desc(UserAnalytics.date))
                .limit(1)
            )

            latest = latest_analytics.scalar_one_or_none()

            return {
                "user_id": str(user_id),
                "period_days": days,
                "summary": {
                    "total_sessions": summary.total_sessions or 0,
                    "avg_session_duration": int(summary.avg_session_duration or 0),
                    "avg_pages_per_session": float(summary.avg_pages_per_session or 0),
                    "total_properties_viewed": summary.total_properties_viewed or 0,
                    "unique_properties_viewed": summary.unique_properties_viewed or 0,
                    "total_searches": summary.total_searches or 0,
                    "total_tours_requested": summary.total_tours_requested or 0,
                    "total_messages_sent": summary.total_messages_sent or 0,
                },
                "activity_timeline": activity_timeline,
                "behavioral_patterns": {
                    "primary_device": (
                        latest.primary_device.value
                        if latest and latest.primary_device
                        else None
                    ),
                    "device_usage": latest.device_usage if latest else {},
                    "most_active_hour": latest.most_active_hour if latest else None,
                    "most_active_day": latest.most_active_day if latest else None,
                    "preferred_property_types": (
                        latest.preferred_property_types if latest else []
                    ),
                    "avg_price_range": latest.avg_price_range if latest else {},
                },
                "recent_activity": activity_timeline,
            }

        except Exception as e:
            logger.error(f"Failed to get user behavior insights: {e}")
            raise AnalyticsError(f"Failed to get user behavior insights: {e}")

    async def generate_insights(
        self,
        property_id: Optional[UUID] = None,
        user_id: Optional[UUID] = None,
        insight_types: Optional[List[str]] = None,
        db: Optional[AsyncSession] = None,
    ) -> Dict[str, Any]:
        """Generate automated insights and recommendations."""

        if db is None:
            async with get_db_session() as db:
                return await self._generate_insights_impl(
                    property_id, user_id, insight_types, db
                )
        else:
            return await self._generate_insights_impl(
                property_id, user_id, insight_types, db
            )

    async def _generate_insights_impl(
        self,
        property_id: Optional[UUID],
        user_id: Optional[UUID],
        insight_types: Optional[List[str]],
        db: AsyncSession,
    ) -> Dict[str, Any]:
        """Internal implementation of generate_insights."""

        try:
            insights = []

            # Default insight types if none specified
            if insight_types is None:
                insight_types = [
                    "property_optimization",
                    "market_trends",
                    "competitive_analysis",
                    "performance_improvement",
                ]

            # Generate property-specific insights
            if property_id:
                if "property_optimization" in insight_types:
                    property_insights = (
                        await self._generate_property_optimization_insights(
                            property_id, db
                        )
                    )
                    insights.extend(property_insights)

                if "competitive_analysis" in insight_types:
                    competitive_insights = (
                        await self._generate_competitive_analysis_insights(
                            property_id, db
                        )
                    )
                    insights.extend(competitive_insights)

                if "performance_improvement" in insight_types:
                    performance_insights = (
                        await self._generate_performance_improvement_insights(
                            property_id, db
                        )
                    )
                    insights.extend(performance_insights)

            # Generate market trend insights
            if "market_trends" in insight_types:
                market_insights = await self._generate_market_trend_insights(db)
                insights.extend(market_insights)

            # Generate user-specific insights
            if user_id and "user_behavior" in insight_types:
                user_insights = await self._generate_user_behavior_insights(user_id, db)
                insights.extend(user_insights)

            return {
                "property_id": str(property_id) if property_id else None,
                "user_id": str(user_id) if user_id else None,
                "insights": insights,
                "generated_at": datetime.utcnow().isoformat(),
            }

        except Exception as e:
            logger.error(f"Failed to generate insights: {e}")
            raise AnalyticsError(f"Failed to generate insights: {e}")

    async def _generate_property_optimization_insights(
        self, property_id: UUID, db: AsyncSession
    ) -> List[Dict[str, Any]]:
        """Generate property optimization insights."""

        insights = []

        try:
            # Get property performance data
            performance_data = await self.get_property_performance(property_id, db=db)
            metrics = performance_data["metrics"]

            # Low view count insight
            if metrics["total_views"] < 50:  # Threshold for low views
                insights.append(
                    {
                        "type": "property_optimization",
                        "title": "Aumentar Visibilidad de la Propiedad",
                        "description": f"Tu propiedad ha recibido solo {metrics['total_views']} visualizaciones en los últimos 30 días, lo cual está por debajo del promedio del mercado.",
                        "impact": "high",
                        "action_items": [
                            "Agregar más fotos de alta calidad de la propiedad",
                            "Mejorar la descripción con palabras clave relevantes",
                            "Verificar que el precio esté alineado con el mercado",
                            "Considerar destacar la propiedad para mayor visibilidad",
                        ],
                        "data": {
                            "current_views": metrics["total_views"],
                            "market_average": 150,
                            "improvement_potential": "200%",
                        },
                    }
                )

            # Low conversion rate insight
            if metrics["conversion_rate"] < 5.0:  # Threshold for low conversion
                insights.append(
                    {
                        "type": "property_optimization",
                        "title": "Mejorar Tasa de Conversión",
                        "description": f"Tu tasa de conversión actual es {metrics['conversion_rate']:.1f}%, lo cual indica que los visitantes no están tomando acción.",
                        "impact": "high",
                        "action_items": [
                            "Revisar y mejorar las fotos principales de la propiedad",
                            "Actualizar la descripción con información más atractiva",
                            "Agregar un tour virtual si no tienes uno",
                            "Responder rápidamente a consultas de interesados",
                            "Considerar ajustar el precio si está por encima del mercado",
                        ],
                        "data": {
                            "current_conversion_rate": metrics["conversion_rate"],
                            "market_average": 8.5,
                            "potential_increase": f"{8.5 - metrics['conversion_rate']:.1f} puntos porcentuales",
                        },
                    }
                )

            # Short view duration insight
            if metrics["avg_view_duration"] < 120:  # Less than 2 minutes
                insights.append(
                    {
                        "type": "property_optimization",
                        "title": "Aumentar Tiempo de Visualización",
                        "description": f"Los visitantes pasan solo {metrics['avg_view_duration']} segundos viendo tu propiedad, lo cual sugiere falta de interés inicial.",
                        "impact": "medium",
                        "action_items": [
                            "Usar una foto principal más atractiva y representativa",
                            "Agregar más fotos desde diferentes ángulos",
                            "Incluir un plano de la propiedad si es posible",
                            "Destacar las características únicas en la descripción",
                            "Agregar información sobre el vecindario y amenidades cercanas",
                        ],
                        "data": {
                            "current_duration": metrics["avg_view_duration"],
                            "market_average": 180,
                            "engagement_score": "bajo",
                        },
                    }
                )

            # No tour requests insight
            if metrics["tour_requests"] == 0 and metrics["total_views"] > 20:
                insights.append(
                    {
                        "type": "property_optimization",
                        "title": "Generar Solicitudes de Tours",
                        "description": "A pesar de tener visualizaciones, no has recibido solicitudes de tours. Esto puede indicar barreras para el contacto.",
                        "impact": "high",
                        "action_items": [
                            "Hacer más visible el botón de 'Solicitar Tour'",
                            "Ofrecer tours virtuales como alternativa",
                            "Incluir tu información de contacto de manera clara",
                            "Agregar horarios disponibles para tours",
                            "Responder rápidamente a mensajes de chat",
                        ],
                        "data": {
                            "views_without_tours": metrics["total_views"],
                            "conversion_opportunity": "alta",
                        },
                    }
                )

        except Exception as e:
            logger.warning(f"Error generating property optimization insights: {e}")

        return insights

    async def _generate_competitive_analysis_insights(
        self, property_id: UUID, db: AsyncSession
    ) -> List[Dict[str, Any]]:
        """Generate competitive analysis insights."""

        insights = []

        try:
            # Get property details
            from ..models.property import Property

            result = await db.execute(
                select(Property).where(Property.id == property_id)
            )
            property_obj = result.scalar_one_or_none()

            if not property_obj:
                return insights

            # Find similar properties for comparison
            similar_properties = await db.execute(
                select(Property)
                .where(
                    and_(
                        Property.id != property_id,
                        Property.property_type == property_obj.property_type,
                        Property.location.ilike(
                            f"%{property_obj.location.split(',')[0]}%"
                        ),
                        Property.price.between(
                            property_obj.price * 0.8, property_obj.price * 1.2
                        ),
                        Property.is_active == True,
                    )
                )
                .limit(10)
            )

            similar_props = similar_properties.scalars().all()

            if len(similar_props) >= 3:
                # Get performance data for similar properties
                competitor_performance = []
                for prop in similar_props[:5]:  # Analyze top 5 competitors
                    try:
                        perf_data = await self.get_property_performance(prop.id, db=db)
                        competitor_performance.append(
                            {
                                "property_id": prop.id,
                                "price": float(prop.price),
                                "views": perf_data["metrics"]["total_views"],
                                "conversion_rate": perf_data["metrics"][
                                    "conversion_rate"
                                ],
                            }
                        )
                    except:
                        continue

                if competitor_performance:
                    # Calculate averages
                    avg_views = sum(p["views"] for p in competitor_performance) / len(
                        competitor_performance
                    )
                    avg_conversion = sum(
                        p["conversion_rate"] for p in competitor_performance
                    ) / len(competitor_performance)

                    # Get current property performance
                    current_perf = await self.get_property_performance(
                        property_id, db=db
                    )
                    current_views = current_perf["metrics"]["total_views"]
                    current_conversion = current_perf["metrics"]["conversion_rate"]

                    # Generate competitive insights
                    if current_views < avg_views * 0.7:  # 30% below average
                        insights.append(
                            {
                                "type": "competitive_analysis",
                                "title": "Competencia Superando en Visualizaciones",
                                "description": f"Propiedades similares en tu área están recibiendo {avg_views:.0f} visualizaciones en promedio, mientras que la tuya tiene {current_views}.",
                                "impact": "high",
                                "action_items": [
                                    "Analizar las fotos y descripciones de propiedades similares exitosas",
                                    "Considerar ajustar el precio para ser más competitivo",
                                    "Mejorar el SEO de tu listado con palabras clave relevantes",
                                    "Destacar características únicas que te diferencien",
                                ],
                                "data": {
                                    "your_views": current_views,
                                    "competitor_average": avg_views,
                                    "gap_percentage": (
                                        (avg_views - current_views) / avg_views * 100
                                    ),
                                },
                            }
                        )

                    if current_conversion < avg_conversion * 0.8:  # 20% below average
                        insights.append(
                            {
                                "type": "competitive_analysis",
                                "title": "Oportunidad de Mejora en Conversión",
                                "description": f"Tu tasa de conversión ({current_conversion:.1f}%) está por debajo del promedio de propiedades similares ({avg_conversion:.1f}%).",
                                "impact": "medium",
                                "action_items": [
                                    "Estudiar cómo presentan la información las propiedades más exitosas",
                                    "Mejorar la calidad y cantidad de fotos",
                                    "Ofrecer más opciones de contacto (chat, WhatsApp, teléfono)",
                                    "Incluir testimonios o reseñas si las tienes",
                                ],
                                "data": {
                                    "your_conversion": current_conversion,
                                    "competitor_average": avg_conversion,
                                    "improvement_potential": f"{avg_conversion - current_conversion:.1f} puntos",
                                },
                            }
                        )

                    # Price competitiveness
                    competitor_prices = [p["price"] for p in competitor_performance]
                    avg_price = sum(competitor_prices) / len(competitor_prices)
                    current_price = float(property_obj.price)

                    if current_price > avg_price * 1.1:  # 10% above average
                        insights.append(
                            {
                                "type": "competitive_analysis",
                                "title": "Precio Por Encima del Mercado",
                                "description": f"Tu precio (${current_price:,.0f}) está {((current_price - avg_price) / avg_price * 100):.1f}% por encima del promedio de propiedades similares.",
                                "impact": "high",
                                "action_items": [
                                    "Considerar ajustar el precio para ser más competitivo",
                                    "Justificar el precio premium destacando características únicas",
                                    "Ofrecer incentivos adicionales (muebles incluidos, gastos pagados, etc.)",
                                    "Evaluar si las mejoras de la propiedad justifican el precio",
                                ],
                                "data": {
                                    "your_price": current_price,
                                    "market_average": avg_price,
                                    "price_difference": current_price - avg_price,
                                    "percentage_above": (
                                        (current_price - avg_price) / avg_price * 100
                                    ),
                                },
                            }
                        )

        except Exception as e:
            logger.warning(f"Error generating competitive analysis insights: {e}")

        return insights

    async def _generate_market_trend_insights(
        self, db: AsyncSession
    ) -> List[Dict[str, Any]]:
        """Generate market trend insights."""

        insights = []

        try:
            # Get recent market data
            end_date = datetime.utcnow()
            start_date = end_date - timedelta(days=30)
            previous_start = start_date - timedelta(days=30)

            # Analyze search trends
            current_searches = await db.execute(
                select(
                    func.count(SearchAnalytics.id).label("total_searches"),
                    func.count(func.distinct(SearchAnalytics.search_location)).label(
                        "unique_locations"
                    ),
                    func.avg(SearchAnalytics.results_count).label("avg_results"),
                ).where(SearchAnalytics.timestamp >= start_date)
            )

            previous_searches = await db.execute(
                select(func.count(SearchAnalytics.id).label("total_searches")).where(
                    and_(
                        SearchAnalytics.timestamp >= previous_start,
                        SearchAnalytics.timestamp < start_date,
                    )
                )
            )

            current_data = current_searches.first()
            previous_data = previous_searches.first()

            if current_data and previous_data and previous_data.total_searches > 0:
                search_trend = (
                    (current_data.total_searches - previous_data.total_searches)
                    / previous_data.total_searches
                    * 100
                )

                if search_trend > 10:  # 10% increase
                    insights.append(
                        {
                            "type": "market_trends",
                            "title": "Aumento en Búsquedas de Propiedades",
                            "description": f"Las búsquedas de propiedades han aumentado {search_trend:.1f}% en los últimos 30 días, indicando mayor demanda en el mercado.",
                            "impact": "medium",
                            "action_items": [
                                "Aprovechar el aumento de demanda optimizando tus listados",
                                "Considerar publicar nuevas propiedades si las tienes",
                                "Mantener precios competitivos para capturar la demanda",
                                "Responder rápidamente a consultas debido al aumento de actividad",
                            ],
                            "data": {
                                "trend_percentage": search_trend,
                                "current_searches": current_data.total_searches,
                                "previous_searches": previous_data.total_searches,
                            },
                        }
                    )
                elif search_trend < -10:  # 10% decrease
                    insights.append(
                        {
                            "type": "market_trends",
                            "title": "Disminución en Actividad del Mercado",
                            "description": f"Las búsquedas han disminuido {abs(search_trend):.1f}% en el último mes, sugiriendo un mercado más competitivo.",
                            "impact": "medium",
                            "action_items": [
                                "Mejorar la calidad de tus listados para destacar",
                                "Considerar ajustes de precio para ser más atractivo",
                                "Invertir en marketing adicional para tus propiedades",
                                "Ofrecer incentivos especiales para atraer compradores",
                            ],
                            "data": {
                                "trend_percentage": search_trend,
                                "current_searches": current_data.total_searches,
                                "previous_searches": previous_data.total_searches,
                            },
                        }
                    )

            # Analyze popular search locations
            popular_locations = await db.execute(
                select(
                    SearchAnalytics.search_location,
                    func.count(SearchAnalytics.id).label("search_count"),
                )
                .where(
                    and_(
                        SearchAnalytics.timestamp >= start_date,
                        SearchAnalytics.search_location.is_not(None),
                    )
                )
                .group_by(SearchAnalytics.search_location)
                .order_by(desc("search_count"))
                .limit(5)
            )

            top_locations = popular_locations.all()
            if top_locations:
                location_list = [
                    f"{loc.search_location} ({loc.search_count} búsquedas)"
                    for loc in top_locations
                ]

                insights.append(
                    {
                        "type": "market_trends",
                        "title": "Ubicaciones Más Buscadas",
                        "description": f"Las ubicaciones con mayor demanda son: {', '.join(location_list[:3])}.",
                        "impact": "low",
                        "action_items": [
                            "Si tienes propiedades en estas áreas, asegúrate de optimizar sus listados",
                            "Considera invertir en propiedades en ubicaciones de alta demanda",
                            "Destaca las ventajas de ubicación en tus descripciones",
                            "Monitorea tendencias de búsqueda para identificar oportunidades",
                        ],
                        "data": {
                            "top_locations": [
                                {
                                    "location": loc.search_location,
                                    "searches": loc.search_count,
                                }
                                for loc in top_locations
                            ]
                        },
                    }
                )

        except Exception as e:
            logger.warning(f"Error generating market trend insights: {e}")

        return insights

    async def _generate_performance_improvement_insights(
        self, property_id: UUID, db: AsyncSession
    ) -> List[Dict[str, Any]]:
        """Generate performance improvement insights."""

        insights = []

        try:
            # Get property performance trends
            end_date = datetime.utcnow()
            start_date = end_date - timedelta(days=30)
            previous_start = start_date - timedelta(days=30)

            # Current period performance
            current_perf = await self.get_property_performance(
                property_id, start_date, end_date, db
            )

            # Previous period performance
            previous_perf = await self.get_property_performance(
                property_id, previous_start, start_date, db
            )

            current_metrics = current_perf["metrics"]
            previous_metrics = previous_perf["metrics"]

            # Analyze view trends
            if previous_metrics["total_views"] > 0:
                view_change = (
                    (current_metrics["total_views"] - previous_metrics["total_views"])
                    / previous_metrics["total_views"]
                    * 100
                )

                if view_change < -20:  # 20% decrease
                    insights.append(
                        {
                            "type": "performance_improvement",
                            "title": "Disminución Significativa en Visualizaciones",
                            "description": f"Las visualizaciones de tu propiedad han disminuido {abs(view_change):.1f}% comparado con el mes anterior.",
                            "impact": "high",
                            "action_items": [
                                "Revisar si hay cambios en el mercado que afecten tu propiedad",
                                "Actualizar fotos con imágenes más recientes y atractivas",
                                "Revisar y mejorar la descripción de la propiedad",
                                "Considerar destacar la propiedad para recuperar visibilidad",
                                "Verificar que el precio siga siendo competitivo",
                            ],
                            "data": {
                                "current_views": current_metrics["total_views"],
                                "previous_views": previous_metrics["total_views"],
                                "change_percentage": view_change,
                            },
                        }
                    )
                elif view_change > 20:  # 20% increase
                    insights.append(
                        {
                            "type": "performance_improvement",
                            "title": "Excelente Crecimiento en Visualizaciones",
                            "description": f"¡Felicitaciones! Las visualizaciones han aumentado {view_change:.1f}% este mes.",
                            "impact": "medium",
                            "action_items": [
                                "Mantener la estrategia actual que está funcionando",
                                "Considerar aplicar las mismas tácticas a otras propiedades",
                                "Aprovechar el momentum para generar más tours",
                                "Monitorear qué cambios específicos generaron este crecimiento",
                            ],
                            "data": {
                                "current_views": current_metrics["total_views"],
                                "previous_views": previous_metrics["total_views"],
                                "change_percentage": view_change,
                            },
                        }
                    )

            # Analyze conversion trends
            if previous_metrics["conversion_rate"] > 0:
                conversion_change = (
                    current_metrics["conversion_rate"]
                    - previous_metrics["conversion_rate"]
                )

                if conversion_change < -2:  # 2 percentage points decrease
                    insights.append(
                        {
                            "type": "performance_improvement",
                            "title": "Disminución en Tasa de Conversión",
                            "description": f"Tu tasa de conversión ha bajado {abs(conversion_change):.1f} puntos porcentuales.",
                            "impact": "high",
                            "action_items": [
                                "Revisar la calidad de las fotos principales",
                                "Actualizar la descripción con información más persuasiva",
                                "Verificar que la información de contacto esté visible",
                                "Responder más rápidamente a consultas",
                                "Considerar ofrecer tours virtuales como opción adicional",
                            ],
                            "data": {
                                "current_conversion": current_metrics[
                                    "conversion_rate"
                                ],
                                "previous_conversion": previous_metrics[
                                    "conversion_rate"
                                ],
                                "change_points": conversion_change,
                            },
                        }
                    )

            # Analyze geographic performance
            geo_data = current_perf.get("geographic_data", {})
            top_countries = geo_data.get("top_countries", {})

            if top_countries:
                total_views = sum(top_countries.values())
                dominican_views = top_countries.get("DO", 0)
                international_views = total_views - dominican_views

                if (
                    international_views > dominican_views * 0.3
                ):  # 30% or more international
                    insights.append(
                        {
                            "type": "performance_improvement",
                            "title": "Interés Internacional en tu Propiedad",
                            "description": f"El {(international_views/total_views*100):.1f}% de las visualizaciones provienen del extranjero.",
                            "impact": "medium",
                            "action_items": [
                                "Considerar agregar descripción en inglés",
                                "Incluir información sobre proceso de compra para extranjeros",
                                "Destacar ventajas para inversión internacional",
                                "Ofrecer tours virtuales para compradores remotos",
                                "Incluir información sobre financiamiento internacional",
                            ],
                            "data": {
                                "international_percentage": (
                                    international_views / total_views * 100
                                ),
                                "top_countries": top_countries,
                            },
                        }
                    )

        except Exception as e:
            logger.warning(f"Error generating performance improvement insights: {e}")

        return insights

    async def _generate_user_behavior_insights(
        self, user_id: UUID, db: AsyncSession
    ) -> List[Dict[str, Any]]:
        """Generate user behavior insights."""

        insights = []

        try:
            # Get user behavior data
            behavior_data = await self.get_user_behavior_insights(user_id, db=db)
            summary = behavior_data["summary"]
            patterns = behavior_data["behavioral_patterns"]

            # Low engagement insight
            if summary["avg_session_duration"] < 300:  # Less than 5 minutes
                insights.append(
                    {
                        "type": "user_behavior",
                        "title": "Oportunidad de Mayor Engagement",
                        "description": f"Tus sesiones promedio duran {summary['avg_session_duration']//60} minutos, lo cual sugiere búsquedas rápidas.",
                        "impact": "medium",
                        "action_items": [
                            "Explorar más detalles de las propiedades que te interesan",
                            "Usar filtros avanzados para encontrar opciones más específicas",
                            "Guardar propiedades favoritas para revisarlas después",
                            "Contactar directamente a propietarios para más información",
                        ],
                        "data": {
                            "avg_session_duration": summary["avg_session_duration"],
                            "engagement_level": "bajo",
                        },
                    }
                )

            # Search behavior insight
            if summary["total_searches"] > summary["unique_properties_viewed"] * 2:
                insights.append(
                    {
                        "type": "user_behavior",
                        "title": "Optimizar Estrategia de Búsqueda",
                        "description": "Realizas muchas búsquedas pero ves pocas propiedades únicas. Podrías estar siendo demasiado específico en tus filtros.",
                        "impact": "low",
                        "action_items": [
                            "Ampliar los criterios de búsqueda (rango de precio, ubicación)",
                            "Probar búsquedas con menos filtros inicialmente",
                            "Guardar búsquedas frecuentes para recibir alertas",
                            "Explorar propiedades similares a las que te han gustado",
                        ],
                        "data": {
                            "search_to_view_ratio": summary["total_searches"]
                            / max(summary["unique_properties_viewed"], 1)
                        },
                    }
                )

        except Exception as e:
            logger.warning(f"Error generating user behavior insights: {e}")

        return insights

    async def get_market_insights(
        self,
        location: Optional[str] = None,
        location_type: str = "city",
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        db: Optional[AsyncSession] = None,
    ) -> Dict[str, Any]:
        """Get market insights and trends."""

        if db is None:
            async with get_db_session() as db:
                return await self._get_market_insights_impl(
                    location, location_type, start_date, end_date, db
                )
        else:
            return await self._get_market_insights_impl(
                location, location_type, start_date, end_date, db
            )

    async def _get_market_insights_impl(
        self,
        location: Optional[str],
        location_type: str,
        start_date: Optional[datetime],
        end_date: Optional[datetime],
        db: AsyncSession,
    ) -> Dict[str, Any]:
        """Internal implementation of get_market_insights."""

        try:
            if end_date is None:
                end_date = datetime.utcnow()
            if start_date is None:
                start_date = end_date - timedelta(days=30)

            # Get market analytics data
            from ..models.analytics import MarketAnalytics

            query = select(MarketAnalytics).where(
                and_(
                    MarketAnalytics.date >= start_date, MarketAnalytics.date <= end_date
                )
            )

            if location:
                query = query.where(MarketAnalytics.location.ilike(f"%{location}%"))

            result = await db.execute(query.order_by(MarketAnalytics.date.desc()))
            market_data = result.scalars().all()

            insights = []
            for data in market_data:
                insights.append(
                    {
                        "location": data.location,
                        "location_type": data.location_type,
                        "total_properties": data.total_properties,
                        "new_properties": data.new_properties,
                        "avg_price": float(data.avg_price) if data.avg_price else None,
                        "median_price": (
                            float(data.median_price) if data.median_price else None
                        ),
                        "price_per_sqm_avg": (
                            float(data.price_per_sqm_avg)
                            if data.price_per_sqm_avg
                            else None
                        ),
                        "total_views": data.total_views,
                        "views_per_property": (
                            float(data.views_per_property)
                            if data.views_per_property
                            else None
                        ),
                        "time_on_market_avg": data.time_on_market_avg,
                        "price_trend": (
                            float(data.price_trend) if data.price_trend else None
                        ),
                        "activity_trend": (
                            float(data.activity_trend) if data.activity_trend else None
                        ),
                        "property_type_distribution": data.property_type_distribution
                        or {},
                    }
                )

            return {
                "period": {
                    "start_date": start_date.isoformat(),
                    "end_date": end_date.isoformat(),
                },
                "insights": insights,
            }

        except Exception as e:
            # Handle missing table gracefully - return empty data
            if "UndefinedTableError" in str(
                type(e).__name__
            ) or "does not exist" in str(e):
                logger.warning(
                    f"Market analytics table not yet created, returning empty insights"
                )
                return {
                    "period": {
                        "start_date": start_date.isoformat() if start_date else None,
                        "end_date": end_date.isoformat() if end_date else None,
                    },
                    "insights": [],
                }
            logger.error(f"Failed to get market insights: {e}")
            raise AnalyticsError(f"Failed to get market insights: {e}")

    async def compare_property_performance(
        self,
        property_id: UUID,
        comparison_criteria: str = "location_price",
        limit: int = 5,
        db: Optional[AsyncSession] = None,
    ) -> Dict[str, Any]:
        """Compare property performance with similar properties."""

        if db is None:
            async with get_db_session() as db:
                return await self._compare_property_performance_impl(
                    property_id, comparison_criteria, limit, db
                )
        else:
            return await self._compare_property_performance_impl(
                property_id, comparison_criteria, limit, db
            )

    async def _compare_property_performance_impl(
        self, property_id: UUID, comparison_criteria: str, limit: int, db: AsyncSession
    ) -> Dict[str, Any]:
        """Internal implementation of compare_property_performance."""

        try:
            # Get target property
            from ..models.property import Property

            result = await db.execute(
                select(Property).where(Property.id == property_id)
            )
            target_property = result.scalar_one_or_none()

            if not target_property:
                raise AnalyticsError("Property not found")

            # Get target property performance
            target_perf = await self.get_property_performance(property_id, db=db)
            target_metrics = target_perf["metrics"]

            # Find similar properties based on criteria
            if comparison_criteria == "location_price":
                similar_query = (
                    select(Property)
                    .where(
                        and_(
                            Property.id != property_id,
                            Property.property_type == target_property.property_type,
                            Property.location.ilike(
                                f"%{target_property.location.split(',')[0]}%"
                            ),
                            Property.price.between(
                                target_property.price * 0.8, target_property.price * 1.2
                            ),
                            Property.is_active == True,
                        )
                    )
                    .limit(limit)
                )
            else:
                # Default to location-based comparison
                similar_query = (
                    select(Property)
                    .where(
                        and_(
                            Property.id != property_id,
                            Property.location.ilike(
                                f"%{target_property.location.split(',')[0]}%"
                            ),
                            Property.is_active == True,
                        )
                    )
                    .limit(limit)
                )

            result = await db.execute(similar_query)
            similar_properties = result.scalars().all()

            # Get performance data for similar properties
            similar_performance = []
            total_views = 0
            total_tours = 0
            total_conversion = 0

            for prop in similar_properties:
                try:
                    perf_data = await self.get_property_performance(prop.id, db=db)
                    metrics = perf_data["metrics"]

                    # Calculate days on market
                    days_on_market = (datetime.utcnow() - prop.created_at).days

                    # Calculate performance score (0-100)
                    performance_score = min(
                        100,
                        (
                            (metrics["total_views"] / 100 * 30)
                            + (metrics["conversion_rate"] * 5)
                            + (metrics["tour_requests"] / 10 * 20)
                            + (100 - min(days_on_market, 100)) * 0.2
                        ),
                    )

                    similar_performance.append(
                        {
                            "property_id": str(prop.id),
                            "title": prop.title,
                            "price": float(prop.price) if prop.price else None,
                            "views": metrics["total_views"],
                            "tour_requests": metrics["tour_requests"],
                            "conversion_rate": metrics["conversion_rate"],
                            "days_on_market": days_on_market,
                            "performance_score": performance_score,
                        }
                    )

                    total_views += metrics["total_views"]
                    total_tours += metrics["tour_requests"]
                    total_conversion += metrics["conversion_rate"]

                except Exception as e:
                    logger.warning(
                        f"Error getting performance for property {prop.id}: {e}"
                    )
                    continue

            # Calculate market averages
            num_properties = len(similar_performance)
            market_averages = {}

            if num_properties > 0:
                market_averages = {
                    "avg_views": total_views / num_properties,
                    "avg_tour_requests": total_tours / num_properties,
                    "avg_conversion_rate": total_conversion / num_properties,
                    "avg_performance_score": sum(
                        p["performance_score"] for p in similar_performance
                    )
                    / num_properties,
                }

            # Calculate target property performance score
            target_days_on_market = (
                datetime.utcnow() - target_property.created_at
            ).days
            target_performance_score = min(
                100,
                (
                    (target_metrics["total_views"] / 100 * 30)
                    + (target_metrics["conversion_rate"] * 5)
                    + (target_metrics["tour_requests"] / 10 * 20)
                    + (100 - min(target_days_on_market, 100)) * 0.2
                ),
            )

            target_comparison = {
                "property_id": str(property_id),
                "title": target_property.title,
                "price": (
                    float(target_property.price) if target_property.price else None
                ),
                "views": target_metrics["total_views"],
                "tour_requests": target_metrics["tour_requests"],
                "conversion_rate": target_metrics["conversion_rate"],
                "days_on_market": target_days_on_market,
                "performance_score": target_performance_score,
            }

            return {
                "target_property": target_comparison,
                "similar_properties": similar_performance,
                "market_averages": market_averages,
            }

        except Exception as e:
            logger.error(f"Failed to compare property performance: {e}")
            raise AnalyticsError(f"Failed to compare property performance: {e}")

    async def get_search_analytics(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        location: Optional[str] = None,
        db: Optional[AsyncSession] = None,
    ) -> Dict[str, Any]:
        """Get search analytics and trends."""

        if db is None:
            async with get_db_session() as db:
                return await self._get_search_analytics_impl(
                    start_date, end_date, location, db
                )
        else:
            return await self._get_search_analytics_impl(
                start_date, end_date, location, db
            )

    async def _get_search_analytics_impl(
        self,
        start_date: Optional[datetime],
        end_date: Optional[datetime],
        location: Optional[str],
        db: AsyncSession,
    ) -> Dict[str, Any]:
        """Internal implementation of get_search_analytics."""

        try:
            if end_date is None:
                end_date = datetime.utcnow()
            if start_date is None:
                start_date = end_date - timedelta(days=30)

            # Build base query
            query_conditions = [
                SearchAnalytics.timestamp >= start_date,
                SearchAnalytics.timestamp <= end_date,
            ]

            if location:
                query_conditions.append(
                    SearchAnalytics.search_location.ilike(f"%{location}%")
                )

            # Get search metrics
            metrics_result = await db.execute(
                select(
                    func.count(SearchAnalytics.id).label("total_searches"),
                    func.count(func.distinct(SearchAnalytics.user_id)).label(
                        "unique_users"
                    ),
                    func.avg(SearchAnalytics.results_count).label("avg_results_count"),
                    func.avg(SearchAnalytics.search_duration).label(
                        "avg_search_duration"
                    ),
                    func.avg(
                        func.case(
                            (
                                SearchAnalytics.results_clicked > 0,
                                SearchAnalytics.results_clicked.cast(Numeric)
                                / SearchAnalytics.results_count
                                * 100,
                            ),
                            else_=0,
                        )
                    ).label("click_through_rate"),
                ).where(and_(*query_conditions))
            )

            metrics = metrics_result.first()

            # Get top queries
            top_queries_result = await db.execute(
                select(
                    SearchAnalytics.search_query,
                    func.count(SearchAnalytics.id).label("count"),
                )
                .where(
                    and_(
                        *query_conditions,
                        SearchAnalytics.search_query.is_not(None),
                        SearchAnalytics.search_query != "",
                    )
                )
                .group_by(SearchAnalytics.search_query)
                .order_by(desc("count"))
                .limit(10)
            )

            top_queries = [
                {"query": row.search_query, "count": row.count}
                for row in top_queries_result
            ]

            # Get top locations
            top_locations_result = await db.execute(
                select(
                    SearchAnalytics.search_location,
                    func.count(SearchAnalytics.id).label("count"),
                )
                .where(
                    and_(
                        *query_conditions,
                        SearchAnalytics.search_location.is_not(None),
                        SearchAnalytics.search_location != "",
                    )
                )
                .group_by(SearchAnalytics.search_location)
                .order_by(desc("count"))
                .limit(10)
            )

            top_locations = [
                {"location": row.search_location, "count": row.count}
                for row in top_locations_result
            ]

            # Get popular filters (this would need to be extracted from search_filters JSON)
            # For now, return empty dict
            popular_filters = {}

            search_metrics = {
                "total_searches": metrics.total_searches or 0,
                "unique_users": metrics.unique_users or 0,
                "avg_results_count": float(metrics.avg_results_count or 0),
                "avg_search_duration": float(metrics.avg_search_duration or 0),
                "click_through_rate": float(metrics.click_through_rate or 0),
                "top_queries": top_queries,
                "top_locations": top_locations,
                "popular_filters": popular_filters,
            }

            return {
                "period": {
                    "start_date": start_date.isoformat(),
                    "end_date": end_date.isoformat(),
                },
                "metrics": search_metrics,
            }

        except Exception as e:
            logger.error(f"Failed to get search analytics: {e}")
            raise AnalyticsError(f"Failed to get search analytics: {e}")

    async def get_conversion_funnel(
        self,
        funnel_name: str = "property_to_tour",
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        segment_type: Optional[str] = None,
        segment_value: Optional[str] = None,
        db: Optional[AsyncSession] = None,
    ) -> Dict[str, Any]:
        """Get conversion funnel analytics."""

        if db is None:
            async with get_db_session() as db:
                return await self._get_conversion_funnel_impl(
                    funnel_name, start_date, end_date, segment_type, segment_value, db
                )
        else:
            return await self._get_conversion_funnel_impl(
                funnel_name, start_date, end_date, segment_type, segment_value, db
            )

    async def _get_conversion_funnel_impl(
        self,
        funnel_name: str,
        start_date: Optional[datetime],
        end_date: Optional[datetime],
        segment_type: Optional[str],
        segment_value: Optional[str],
        db: AsyncSession,
    ) -> Dict[str, Any]:
        """Internal implementation of get_conversion_funnel."""

        try:
            if end_date is None:
                end_date = datetime.utcnow()
            if start_date is None:
                start_date = end_date - timedelta(days=30)

            # Get conversion funnel data
            from ..models.analytics import ConversionFunnel

            query = select(ConversionFunnel).where(
                and_(
                    ConversionFunnel.funnel_name == funnel_name,
                    ConversionFunnel.date >= start_date,
                    ConversionFunnel.date <= end_date,
                )
            )

            if segment_type and segment_value:
                query = query.where(
                    and_(
                        ConversionFunnel.segment_type == segment_type,
                        ConversionFunnel.segment_value == segment_value,
                    )
                )

            result = await db.execute(
                query.order_by(ConversionFunnel.date.desc()).limit(1)
            )
            funnel_data = result.scalar_one_or_none()

            if not funnel_data:
                # Create default funnel structure
                steps = [
                    {
                        "step_name": "property_view",
                        "count": 0,
                        "conversion_rate": None,
                        "drop_off_rate": None,
                    },
                    {
                        "step_name": "contact",
                        "count": 0,
                        "conversion_rate": 0,
                        "drop_off_rate": 100,
                    },
                    {
                        "step_name": "tour_request",
                        "count": 0,
                        "conversion_rate": 0,
                        "drop_off_rate": 100,
                    },
                    {
                        "step_name": "tour_completed",
                        "count": 0,
                        "conversion_rate": 0,
                        "drop_off_rate": 100,
                    },
                ]

                return {
                    "funnel_name": funnel_name,
                    "period": {
                        "start_date": start_date.isoformat(),
                        "end_date": end_date.isoformat(),
                    },
                    "total_entries": 0,
                    "total_conversions": 0,
                    "overall_conversion_rate": 0,
                    "steps": steps,
                }

            # Process funnel steps
            steps = []
            step_counts = funnel_data.step_counts or {}
            step_conversion_rates = funnel_data.step_conversion_rates or {}

            for step_name in funnel_data.funnel_steps:
                count = step_counts.get(step_name, 0)
                conversion_rate = step_conversion_rates.get(step_name)
                drop_off_rate = (
                    (100 - conversion_rate) if conversion_rate is not None else None
                )

                steps.append(
                    {
                        "step_name": step_name,
                        "count": count,
                        "conversion_rate": conversion_rate,
                        "drop_off_rate": drop_off_rate,
                    }
                )

            return {
                "funnel_name": funnel_name,
                "period": {
                    "start_date": start_date.isoformat(),
                    "end_date": end_date.isoformat(),
                },
                "total_entries": funnel_data.total_entries,
                "total_conversions": funnel_data.total_conversions,
                "overall_conversion_rate": float(
                    funnel_data.overall_conversion_rate or 0
                ),
                "steps": steps,
            }

        except Exception as e:
            logger.error(f"Failed to get conversion funnel: {e}")
            raise AnalyticsError(f"Failed to get conversion funnel: {e}")

    async def create_export_job(
        self,
        export_request: Dict[str, Any],
        user_id: UUID,
        db: Optional[AsyncSession] = None,
    ) -> Dict[str, Any]:
        """Create analytics export job."""

        # For now, return a mock response
        # In a real implementation, this would create a background job
        export_id = (
            f"export_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}_{str(user_id)[:8]}"
        )

        return {
            "export_id": export_id,
            "status": "pending",
            "download_url": None,
            "created_at": datetime.utcnow().isoformat(),
            "expires_at": None,
        }

    async def process_export_job(
        self, export_id: str, db: Optional[AsyncSession] = None
    ):
        """Process analytics export job in background."""

        # Mock implementation
        # In a real implementation, this would generate the export file
        logger.info(f"Processing export job: {export_id}")

    async def get_export_status(
        self, export_id: str, user_id: UUID, db: Optional[AsyncSession] = None
    ) -> Dict[str, Any]:
        """Get export job status."""

        # Mock implementation
        return {
            "export_id": export_id,
            "status": "completed",
            "download_url": f"/analytics/export/{export_id}/download",
            "created_at": datetime.utcnow().isoformat(),
            "expires_at": (datetime.utcnow() + timedelta(hours=24)).isoformat(),
        }

    async def get_export_file(
        self, export_id: str, user_id: UUID, db: Optional[AsyncSession] = None
    ) -> Dict[str, Any]:
        """Get export file for download."""

        # Mock implementation
        import io

        content = io.StringIO("mock,export,data\n1,2,3\n")

        return {
            "content": content,
            "media_type": "text/csv",
            "filename": f"{export_id}.csv",
        }

    async def get_dashboard_summary(
        self, user_id: UUID, is_admin: bool = False, db: Optional[AsyncSession] = None
    ) -> Dict[str, Any]:
        """Get analytics dashboard summary."""

        if db is None:
            async with get_db_session() as db:
                return await self._get_dashboard_summary_impl(user_id, is_admin, db)
        else:
            return await self._get_dashboard_summary_impl(user_id, is_admin, db)

    async def _get_dashboard_summary_impl(
        self, user_id: UUID, is_admin: bool, db: AsyncSession
    ) -> Dict[str, Any]:
        """Internal implementation of get_dashboard_summary."""

        try:
            summary = {}

            if is_admin:
                # Admin dashboard summary
                end_date = datetime.utcnow()
                start_date = end_date - timedelta(days=30)

                # Get platform-wide metrics
                total_events = await db.execute(
                    select(func.count(AnalyticsEvent.id)).where(
                        AnalyticsEvent.timestamp >= start_date
                    )
                )

                total_searches = await db.execute(
                    select(func.count(SearchAnalytics.id)).where(
                        SearchAnalytics.timestamp >= start_date
                    )
                )

                summary = {
                    "total_events": total_events.scalar() or 0,
                    "total_searches": total_searches.scalar() or 0,
                    "period_days": 30,
                    "user_type": "admin",
                }
            else:
                # Property owner dashboard summary
                from ..models.property import Property

                # Get user's properties
                user_properties = await db.execute(
                    select(Property).where(Property.owner_id == user_id)
                )
                properties = user_properties.scalars().all()

                total_views = 0
                total_tours = 0

                for prop in properties:
                    try:
                        perf_data = await self.get_property_performance(prop.id, db=db)
                        total_views += perf_data["metrics"]["total_views"]
                        total_tours += perf_data["metrics"]["tour_requests"]
                    except:
                        continue

                summary = {
                    "total_properties": len(properties),
                    "total_views": total_views,
                    "total_tours": total_tours,
                    "user_type": "owner",
                }

            return summary

        except Exception as e:
            logger.error(f"Failed to get dashboard summary: {e}")
            raise AnalyticsError(f"Failed to get dashboard summary: {e}")

    async def get_market_insights(
        self,
        location: Optional[str] = None,
        location_type: str = "city",
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        db: Optional[AsyncSession] = None,
    ) -> Dict[str, Any]:
        """Get market insights and trends."""

        if db is None:
            async with get_db_session() as db:
                return await self._get_market_insights_impl(
                    location, location_type, start_date, end_date, db
                )
        else:
            return await self._get_market_insights_impl(
                location, location_type, start_date, end_date, db
            )

    async def _get_market_insights_impl(
        self,
        location: Optional[str],
        location_type: str,
        start_date: Optional[datetime],
        end_date: Optional[datetime],
        db: AsyncSession,
    ) -> Dict[str, Any]:
        """Internal implementation of get_market_insights."""

        try:
            if end_date is None:
                end_date = datetime.utcnow()
            if start_date is None:
                start_date = end_date - timedelta(days=30)

            # Build location filter
            location_filter = None
            if location:
                location_filter = MarketAnalytics.location.ilike(f"%{location}%")

            # Get market analytics data
            query = select(MarketAnalytics).where(
                and_(
                    MarketAnalytics.date >= start_date,
                    MarketAnalytics.date <= end_date,
                    MarketAnalytics.location_type == location_type,
                )
            )

            if location_filter is not None:
                query = query.where(location_filter)

            result = await db.execute(query.order_by(MarketAnalytics.location))
            market_data = result.scalars().all()

            insights = []
            for data in market_data:
                insights.append(
                    {
                        "location": data.location,
                        "location_type": data.location_type,
                        "total_properties": data.total_properties or 0,
                        "new_properties": data.new_properties or 0,
                        "avg_price": float(data.avg_price) if data.avg_price else None,
                        "median_price": (
                            float(data.median_price) if data.median_price else None
                        ),
                        "price_per_sqm_avg": (
                            float(data.price_per_sqm_avg)
                            if data.price_per_sqm_avg
                            else None
                        ),
                        "total_views": data.total_views or 0,
                        "views_per_property": (
                            float(data.views_per_property)
                            if data.views_per_property
                            else None
                        ),
                        "time_on_market_avg": data.time_on_market_avg,
                        "price_trend": (
                            float(data.price_trend) if data.price_trend else None
                        ),
                        "activity_trend": (
                            float(data.activity_trend) if data.activity_trend else None
                        ),
                        "property_type_distribution": data.property_type_distribution
                        or {},
                    }
                )

            return {
                "period": {
                    "start_date": start_date.isoformat(),
                    "end_date": end_date.isoformat(),
                },
                "insights": insights,
            }

        except Exception as e:
            # Handle missing table gracefully - return empty data
            if "UndefinedTableError" in str(
                type(e).__name__
            ) or "does not exist" in str(e):
                logger.warning(
                    f"Market analytics table not yet created, returning empty insights"
                )
                return {
                    "period": {
                        "start_date": start_date.isoformat() if start_date else None,
                        "end_date": end_date.isoformat() if end_date else None,
                    },
                    "insights": [],
                }
            logger.error(f"Failed to get market insights: {e}")
            raise AnalyticsError(f"Failed to get market insights: {e}")

    async def compare_property_performance(
        self,
        property_id: UUID,
        comparison_criteria: str = "location_price",
        limit: int = 5,
        db: Optional[AsyncSession] = None,
    ) -> Dict[str, Any]:
        """Compare property performance with similar properties."""

        if db is None:
            async with get_db_session() as db:
                return await self._compare_property_performance_impl(
                    property_id, comparison_criteria, limit, db
                )
        else:
            return await self._compare_property_performance_impl(
                property_id, comparison_criteria, limit, db
            )

    async def _compare_property_performance_impl(
        self, property_id: UUID, comparison_criteria: str, limit: int, db: AsyncSession
    ) -> Dict[str, Any]:
        """Internal implementation of compare_property_performance."""

        try:
            from ..models.property import Property

            # Get target property
            target_result = await db.execute(
                select(Property).where(Property.id == property_id)
            )
            target_property = target_result.scalar_one_or_none()

            if not target_property:
                raise AnalyticsError("Property not found")

            # Get target property analytics
            target_analytics = await self.get_property_performance(property_id, db=db)

            # Find similar properties based on criteria
            similar_query = select(Property).where(Property.id != property_id)

            if comparison_criteria == "location_price":
                # Similar location and price range
                price_range = 0.2  # 20% price range
                min_price = (
                    target_property.price * (1 - price_range)
                    if target_property.price
                    else 0
                )
                max_price = (
                    target_property.price * (1 + price_range)
                    if target_property.price
                    else float("inf")
                )

                similar_query = similar_query.where(
                    and_(
                        Property.city == target_property.city,
                        Property.price >= min_price,
                        Property.price <= max_price,
                    )
                )
            elif comparison_criteria == "property_type":
                # Same property type
                similar_query = similar_query.where(
                    Property.property_type == target_property.property_type
                )

            similar_query = similar_query.limit(limit)
            similar_result = await db.execute(similar_query)
            similar_properties = similar_result.scalars().all()

            # Get analytics for similar properties
            similar_comparisons = []
            for prop in similar_properties:
                prop_analytics = await self.get_property_performance(prop.id, db=db)

                # Calculate performance score (0-100)
                performance_score = self._calculate_performance_score(
                    prop_analytics["metrics"]
                )

                similar_comparisons.append(
                    {
                        "property_id": str(prop.id),
                        "title": prop.title,
                        "price": float(prop.price) if prop.price else None,
                        "views": prop_analytics["metrics"]["total_views"],
                        "tour_requests": prop_analytics["metrics"]["tour_requests"],
                        "conversion_rate": prop_analytics["metrics"]["conversion_rate"],
                        "days_on_market": (datetime.utcnow() - prop.created_at).days,
                        "performance_score": performance_score,
                    }
                )

            # Calculate market averages
            if similar_comparisons:
                market_averages = {
                    "avg_views": sum(p["views"] for p in similar_comparisons)
                    / len(similar_comparisons),
                    "avg_tour_requests": sum(
                        p["tour_requests"] for p in similar_comparisons
                    )
                    / len(similar_comparisons),
                    "avg_conversion_rate": sum(
                        p["conversion_rate"] for p in similar_comparisons
                    )
                    / len(similar_comparisons),
                    "avg_performance_score": sum(
                        p["performance_score"] for p in similar_comparisons
                    )
                    / len(similar_comparisons),
                }
            else:
                market_averages = {
                    "avg_views": 0,
                    "avg_tour_requests": 0,
                    "avg_conversion_rate": 0,
                    "avg_performance_score": 0,
                }

            # Target property comparison data
            target_performance_score = self._calculate_performance_score(
                target_analytics["metrics"]
            )
            target_comparison = {
                "property_id": str(target_property.id),
                "title": target_property.title,
                "price": (
                    float(target_property.price) if target_property.price else None
                ),
                "views": target_analytics["metrics"]["total_views"],
                "tour_requests": target_analytics["metrics"]["tour_requests"],
                "conversion_rate": target_analytics["metrics"]["conversion_rate"],
                "days_on_market": (datetime.utcnow() - target_property.created_at).days,
                "performance_score": target_performance_score,
            }

            return {
                "target_property": target_comparison,
                "similar_properties": similar_comparisons,
                "market_averages": market_averages,
            }

        except Exception as e:
            logger.error(f"Failed to compare property performance: {e}")
            raise AnalyticsError(f"Failed to compare property performance: {e}")

    def _calculate_performance_score(self, metrics: Dict[str, Any]) -> float:
        """Calculate a performance score (0-100) based on metrics."""

        # Weighted scoring based on key metrics
        weights = {
            "views": 0.3,
            "conversion_rate": 0.4,
            "engagement": 0.3,  # favorites + shares
        }

        # Normalize metrics to 0-100 scale
        views_score = min(
            metrics.get("total_views", 0) / 100 * 100, 100
        )  # 100 views = 100 score
        conversion_score = min(
            metrics.get("conversion_rate", 0) * 10, 100
        )  # 10% conversion = 100 score

        engagement_count = metrics.get("favorites_added", 0) + metrics.get("shares", 0)
        engagement_score = min(
            engagement_count / 10 * 100, 100
        )  # 10 engagements = 100 score

        # Calculate weighted score
        total_score = (
            views_score * weights["views"]
            + conversion_score * weights["conversion_rate"]
            + engagement_score * weights["engagement"]
        )

        return round(total_score, 1)

    async def get_search_analytics(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        location: Optional[str] = None,
        db: Optional[AsyncSession] = None,
    ) -> Dict[str, Any]:
        """Get search analytics and trends."""

        if db is None:
            async with get_db_session() as db:
                return await self._get_search_analytics_impl(
                    start_date, end_date, location, db
                )
        else:
            return await self._get_search_analytics_impl(
                start_date, end_date, location, db
            )

    async def _get_search_analytics_impl(
        self,
        start_date: Optional[datetime],
        end_date: Optional[datetime],
        location: Optional[str],
        db: AsyncSession,
    ) -> Dict[str, Any]:
        """Internal implementation of get_search_analytics."""

        try:
            if end_date is None:
                end_date = datetime.utcnow()
            if start_date is None:
                start_date = end_date - timedelta(days=30)

            # Build query filters
            filters = [
                SearchAnalytics.timestamp >= start_date,
                SearchAnalytics.timestamp <= end_date,
            ]

            if location:
                filters.append(SearchAnalytics.search_location.ilike(f"%{location}%"))

            # Get search metrics
            metrics_result = await db.execute(
                select(
                    func.count(SearchAnalytics.id).label("total_searches"),
                    func.count(func.distinct(SearchAnalytics.user_id)).label(
                        "unique_users"
                    ),
                    func.avg(SearchAnalytics.results_count).label("avg_results_count"),
                    func.avg(SearchAnalytics.search_duration).label(
                        "avg_search_duration"
                    ),
                    func.avg(
                        func.case(
                            (
                                SearchAnalytics.results_clicked > 0,
                                SearchAnalytics.results_clicked.cast(Decimal)
                                / SearchAnalytics.results_count
                                * 100,
                            ),
                            else_=0,
                        )
                    ).label("click_through_rate"),
                ).where(and_(*filters))
            )

            metrics = metrics_result.first()

            # Get top queries
            top_queries_result = await db.execute(
                select(
                    SearchAnalytics.search_query,
                    func.count(SearchAnalytics.id).label("count"),
                    func.avg(SearchAnalytics.results_count).label("avg_results"),
                    func.sum(SearchAnalytics.results_clicked).label("total_clicks"),
                )
                .where(and_(*filters, SearchAnalytics.search_query.is_not(None)))
                .group_by(SearchAnalytics.search_query)
                .order_by(desc("count"))
                .limit(10)
            )

            top_queries = []
            for row in top_queries_result:
                top_queries.append(
                    {
                        "query": row.search_query,
                        "count": row.count,
                        "avg_results": float(row.avg_results or 0),
                        "total_clicks": row.total_clicks or 0,
                    }
                )

            # Get top locations
            top_locations_result = await db.execute(
                select(
                    SearchAnalytics.search_location,
                    func.count(SearchAnalytics.id).label("count"),
                )
                .where(and_(*filters, SearchAnalytics.search_location.is_not(None)))
                .group_by(SearchAnalytics.search_location)
                .order_by(desc("count"))
                .limit(10)
            )

            top_locations = []
            for row in top_locations_result:
                top_locations.append(
                    {"location": row.search_location, "count": row.count}
                )

            # Get popular filters (simplified - would need more complex analysis in real implementation)
            popular_filters = {
                "price_range": 0,
                "property_type": 0,
                "bedrooms": 0,
                "bathrooms": 0,
            }

            return {
                "period": {
                    "start_date": start_date.isoformat(),
                    "end_date": end_date.isoformat(),
                },
                "metrics": {
                    "total_searches": metrics.total_searches or 0,
                    "unique_users": metrics.unique_users or 0,
                    "avg_results_count": float(metrics.avg_results_count or 0),
                    "avg_search_duration": float(metrics.avg_search_duration or 0),
                    "click_through_rate": float(metrics.click_through_rate or 0),
                    "top_queries": top_queries,
                    "top_locations": top_locations,
                    "popular_filters": popular_filters,
                },
            }

        except Exception as e:
            logger.error(f"Failed to get search analytics: {e}")
            raise AnalyticsError(f"Failed to get search analytics: {e}")

    async def get_conversion_funnel(
        self,
        funnel_name: str,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        segment_type: Optional[str] = None,
        segment_value: Optional[str] = None,
        db: Optional[AsyncSession] = None,
    ) -> Dict[str, Any]:
        """Get conversion funnel analytics."""

        if db is None:
            async with get_db_session() as db:
                return await self._get_conversion_funnel_impl(
                    funnel_name, start_date, end_date, segment_type, segment_value, db
                )
        else:
            return await self._get_conversion_funnel_impl(
                funnel_name, start_date, end_date, segment_type, segment_value, db
            )

    async def _get_conversion_funnel_impl(
        self,
        funnel_name: str,
        start_date: Optional[datetime],
        end_date: Optional[datetime],
        segment_type: Optional[str],
        segment_value: Optional[str],
        db: AsyncSession,
    ) -> Dict[str, Any]:
        """Internal implementation of get_conversion_funnel."""

        try:
            if end_date is None:
                end_date = datetime.utcnow()
            if start_date is None:
                start_date = end_date - timedelta(days=30)

            # Get funnel data
            query = select(ConversionFunnel).where(
                and_(
                    ConversionFunnel.funnel_name == funnel_name,
                    ConversionFunnel.date >= start_date,
                    ConversionFunnel.date <= end_date,
                )
            )

            if segment_type and segment_value:
                query = query.where(
                    and_(
                        ConversionFunnel.segment_type == segment_type,
                        ConversionFunnel.segment_value == segment_value,
                    )
                )

            result = await db.execute(query.order_by(ConversionFunnel.date))
            funnel_data = result.scalars().all()

            if not funnel_data:
                # Return empty funnel structure
                return {
                    "funnel_name": funnel_name,
                    "period": {
                        "start_date": start_date.isoformat(),
                        "end_date": end_date.isoformat(),
                    },
                    "total_entries": 0,
                    "total_conversions": 0,
                    "overall_conversion_rate": 0.0,
                    "steps": [],
                }

            # Aggregate funnel data
            total_entries = sum(f.total_entries for f in funnel_data)
            total_conversions = sum(f.total_conversions for f in funnel_data)
            overall_conversion_rate = (
                (total_conversions / total_entries * 100) if total_entries > 0 else 0
            )

            # Get step data from the most recent funnel record
            latest_funnel = funnel_data[-1]
            step_counts = latest_funnel.step_counts or {}
            step_conversion_rates = latest_funnel.step_conversion_rates or {}

            # Build steps array
            steps = []
            funnel_steps = latest_funnel.funnel_steps or []

            for i, step_name in enumerate(funnel_steps):
                count = step_counts.get(step_name, 0)
                conversion_rate = step_conversion_rates.get(step_name)

                # Calculate drop-off rate
                drop_off_rate = None
                if i > 0 and i < len(funnel_steps):
                    prev_count = step_counts.get(funnel_steps[i - 1], 0)
                    if prev_count > 0:
                        drop_off_rate = (prev_count - count) / prev_count * 100

                steps.append(
                    {
                        "step_name": step_name,
                        "count": count,
                        "conversion_rate": conversion_rate,
                        "drop_off_rate": drop_off_rate,
                    }
                )

            return {
                "funnel_name": funnel_name,
                "period": {
                    "start_date": start_date.isoformat(),
                    "end_date": end_date.isoformat(),
                },
                "total_entries": total_entries,
                "total_conversions": total_conversions,
                "overall_conversion_rate": round(overall_conversion_rate, 2),
                "steps": steps,
            }

        except Exception as e:
            logger.error(f"Failed to get conversion funnel: {e}")
            raise AnalyticsError(f"Failed to get conversion funnel: {e}")

    async def generate_insights(
        self,
        property_id: Optional[UUID] = None,
        user_id: Optional[UUID] = None,
        insight_types: Optional[List[str]] = None,
        db: Optional[AsyncSession] = None,
    ) -> Dict[str, Any]:
        """Generate automated insights and recommendations."""

        if db is None:
            async with get_db_session() as db:
                return await self._generate_insights_impl(
                    property_id, user_id, insight_types, db
                )
        else:
            return await self._generate_insights_impl(
                property_id, user_id, insight_types, db
            )

    async def _generate_insights_impl(
        self,
        property_id: Optional[UUID],
        user_id: Optional[UUID],
        insight_types: Optional[List[str]],
        db: AsyncSession,
    ) -> Dict[str, Any]:
        """Internal implementation of generate_insights."""

        try:
            insights = []

            # Property-specific insights
            if property_id:
                property_insights = await self._generate_property_insights(
                    property_id, db
                )
                insights.extend(property_insights)

            # User-specific insights
            if user_id:
                user_insights = await self._generate_user_insights(user_id, db)
                insights.extend(user_insights)

            # Filter by insight types if specified
            if insight_types:
                insights = [i for i in insights if i["type"] in insight_types]

            return {
                "property_id": str(property_id) if property_id else None,
                "user_id": str(user_id) if user_id else None,
                "insights": insights,
                "generated_at": datetime.utcnow().isoformat(),
            }

        except Exception as e:
            logger.error(f"Failed to generate insights: {e}")
            raise AnalyticsError(f"Failed to generate insights: {e}")

    async def _generate_property_insights(
        self, property_id: UUID, db: AsyncSession
    ) -> List[Dict[str, Any]]:
        """Generate property-specific insights."""

        insights = []

        try:
            # Get property performance
            performance = await self.get_property_performance(property_id, db=db)
            metrics = performance["metrics"]

            # Low conversion rate insight
            if metrics["conversion_rate"] < 2.0 and metrics["total_views"] > 50:
                insights.append(
                    {
                        "type": "performance",
                        "title": "Low Conversion Rate",
                        "description": f"Your property has a {metrics['conversion_rate']:.1f}% conversion rate, which is below the typical 3-5% range.",
                        "impact": "high",
                        "action_items": [
                            "Review and improve property photos",
                            "Update property description with more details",
                            "Consider adjusting the price",
                            "Add virtual tour or video walkthrough",
                        ],
                        "data": {
                            "current_rate": metrics["conversion_rate"],
                            "benchmark": 3.5,
                        },
                    }
                )

            # High views but low engagement
            if metrics["total_views"] > 100 and metrics["favorites_added"] < 5:
                insights.append(
                    {
                        "type": "engagement",
                        "title": "Low Engagement Despite High Views",
                        "description": "Your property gets good visibility but users aren't engaging much.",
                        "impact": "medium",
                        "action_items": [
                            "Improve property title to be more compelling",
                            "Add more high-quality photos",
                            "Highlight unique features in the description",
                            "Consider professional photography",
                        ],
                        "data": {
                            "views": metrics["total_views"],
                            "favorites": metrics["favorites_added"],
                        },
                    }
                )

            # Seasonal trends (simplified)
            daily_trends = performance.get("daily_trends", [])
            if len(daily_trends) >= 7:
                recent_views = sum(day["views"] for day in daily_trends[-7:])
                previous_views = (
                    sum(day["views"] for day in daily_trends[-14:-7])
                    if len(daily_trends) >= 14
                    else recent_views
                )

                if recent_views > previous_views * 1.2:
                    insights.append(
                        {
                            "type": "trend",
                            "title": "Increasing Interest",
                            "description": "Your property is gaining momentum with 20% more views this week.",
                            "impact": "medium",
                            "action_items": [
                                "Consider scheduling more tours",
                                "Be prepared for increased inquiries",
                                "Review pricing strategy",
                            ],
                            "data": {
                                "recent_views": recent_views,
                                "previous_views": previous_views,
                                "growth": (
                                    (
                                        (recent_views - previous_views)
                                        / previous_views
                                        * 100
                                    )
                                    if previous_views > 0
                                    else 0
                                ),
                            },
                        }
                    )

        except Exception as e:
            logger.warning(f"Error generating property insights: {e}")

        return insights

    async def _generate_user_insights(
        self, user_id: UUID, db: AsyncSession
    ) -> List[Dict[str, Any]]:
        """Generate user-specific insights."""

        insights = []

        try:
            # Get user behavior
            behavior = await self.get_user_behavior_insights(user_id, db=db)
            summary = behavior["summary"]
            patterns = behavior["behavioral_patterns"]

            # Low engagement insight
            if summary["total_sessions"] > 10 and summary["avg_pages_per_session"] < 3:
                insights.append(
                    {
                        "type": "engagement",
                        "title": "Low Page Engagement",
                        "description": "You tend to view fewer pages per session. You might be missing interesting properties.",
                        "impact": "low",
                        "action_items": [
                            "Try using the map view to discover nearby properties",
                            "Set up saved searches for automatic notifications",
                            "Browse different property types",
                        ],
                        "data": {
                            "avg_pages": summary["avg_pages_per_session"],
                            "sessions": summary["total_sessions"],
                        },
                    }
                )

            # Device preference insight
            if patterns.get("primary_device") == "mobile":
                insights.append(
                    {
                        "type": "usage",
                        "title": "Mobile-First User",
                        "description": "You primarily use mobile. Make sure to try our desktop features for better property comparison.",
                        "impact": "low",
                        "action_items": [
                            "Try the desktop version for side-by-side property comparison",
                            "Use the larger screen for virtual tours",
                            "Access detailed analytics on desktop",
                        ],
                        "data": {"device_usage": patterns.get("device_usage", {})},
                    }
                )

        except Exception as e:
            logger.warning(f"Error generating user insights: {e}")

        return insights

    async def create_export_job(
        self,
        export_request: Any,  # AnalyticsExportRequest
        user_id: UUID,
        db: Optional[AsyncSession] = None,
    ) -> Dict[str, Any]:
        """Create an analytics export job."""

        try:
            import uuid

            export_id = str(uuid.uuid4())

            # In a real implementation, this would create a database record
            # and queue a background job

            return {
                "export_id": export_id,
                "status": "pending",
                "download_url": None,
                "created_at": datetime.utcnow().isoformat(),
                "expires_at": None,
            }

        except Exception as e:
            logger.error(f"Failed to create export job: {e}")
            raise AnalyticsError(f"Failed to create export job: {e}")

    async def get_export_status(
        self, export_id: str, user_id: UUID, db: Optional[AsyncSession] = None
    ) -> Dict[str, Any]:
        """Get export job status."""

        try:
            # In a real implementation, this would check the database
            # For now, return a mock response

            return {
                "export_id": export_id,
                "status": "completed",
                "download_url": f"/api/v1/analytics/export/{export_id}/download",
                "created_at": datetime.utcnow().isoformat(),
                "expires_at": (datetime.utcnow() + timedelta(hours=24)).isoformat(),
            }

        except Exception as e:
            logger.error(f"Failed to get export status: {e}")
            raise AnalyticsError(f"Failed to get export status: {e}")

    async def get_export_file(
        self, export_id: str, user_id: UUID, db: Optional[AsyncSession] = None
    ) -> Dict[str, Any]:
        """Get export file for download."""

        try:
            # In a real implementation, this would retrieve the file from storage
            # For now, return a mock CSV

            import io

            csv_content = "property_id,views,tour_requests,conversion_rate\n"
            csv_content += "123e4567-e89b-12d3-a456-426614174000,150,12,8.0\n"
            csv_content += "123e4567-e89b-12d3-a456-426614174001,89,5,5.6\n"

            return {
                "content": io.StringIO(csv_content),
                "media_type": "text/csv",
                "filename": f"analytics_export_{export_id}.csv",
            }

        except Exception as e:
            logger.error(f"Failed to get export file: {e}")
            raise AnalyticsError(f"Failed to get export file: {e}")

    async def process_export_job(
        self, export_id: str, db: Optional[AsyncSession] = None
    ):
        """Process export job in background."""

        try:
            # In a real implementation, this would:
            # 1. Query the requested data
            # 2. Generate the export file
            # 3. Upload to S3 or similar storage
            # 4. Update the job status

            logger.info(f"Processing export job {export_id}")

        except Exception as e:
            logger.error(f"Failed to process export job {export_id}: {e}")

    async def get_dashboard_summary(
        self, user_id: UUID, is_admin: bool = False, db: Optional[AsyncSession] = None
    ) -> Dict[str, Any]:
        """Get dashboard summary data."""

        if db is None:
            async with get_db_session() as db:
                return await self._get_dashboard_summary_impl(user_id, is_admin, db)
        else:
            return await self._get_dashboard_summary_impl(user_id, is_admin, db)

    async def _get_dashboard_summary_impl(
        self, user_id: UUID, is_admin: bool, db: AsyncSession
    ) -> Dict[str, Any]:
        """Internal implementation of get_dashboard_summary."""

        try:
            if is_admin:
                # Admin dashboard - platform-wide metrics

                # Get total properties
                from ..models.property import Property

                total_properties_result = await db.execute(
                    select(func.count(Property.id))
                )
                total_properties = total_properties_result.scalar() or 0

                # Get total users
                total_users_result = await db.execute(select(func.count(User.id)))
                total_users = total_users_result.scalar() or 0

                # Get recent activity
                recent_events_result = await db.execute(
                    select(func.count(AnalyticsEvent.id)).where(
                        AnalyticsEvent.timestamp
                        >= datetime.utcnow() - timedelta(days=7)
                    )
                )
                recent_activity = recent_events_result.scalar() or 0

                return {
                    "user_type": "admin",
                    "summary": {
                        "total_properties": total_properties,
                        "total_users": total_users,
                        "recent_activity": recent_activity,
                        "platform_health": "good",
                    },
                    "quick_stats": {
                        "properties_this_week": 0,  # Would calculate actual numbers
                        "new_users_this_week": 0,
                        "total_views_this_week": recent_activity,
                    },
                }
            else:
                # Property owner dashboard - user-specific metrics

                # Get user's properties
                from ..models.property import Property

                user_properties_result = await db.execute(
                    select(func.count(Property.id)).where(Property.owner_id == user_id)
                )
                user_properties = user_properties_result.scalar() or 0

                # Get total views for user's properties
                total_views_result = await db.execute(
                    select(func.count(AnalyticsEvent.id))
                    .join(Property, AnalyticsEvent.property_id == Property.id)
                    .where(
                        and_(
                            Property.owner_id == user_id,
                            AnalyticsEvent.event_type == EventType.PROPERTY_VIEW,
                            AnalyticsEvent.timestamp
                            >= datetime.utcnow() - timedelta(days=30),
                        )
                    )
                )
                total_views = total_views_result.scalar() or 0

                # Get tour requests
                tour_requests_result = await db.execute(
                    select(func.count(AnalyticsEvent.id))
                    .join(Property, AnalyticsEvent.property_id == Property.id)
                    .where(
                        and_(
                            Property.owner_id == user_id,
                            AnalyticsEvent.event_type == EventType.TOUR_REQUEST,
                            AnalyticsEvent.timestamp
                            >= datetime.utcnow() - timedelta(days=30),
                        )
                    )
                )
                tour_requests = tour_requests_result.scalar() or 0

                return {
                    "user_type": "property_owner",
                    "summary": {
                        "total_properties": user_properties,
                        "total_views_30d": total_views,
                        "tour_requests_30d": tour_requests,
                        "avg_views_per_property": (
                            (total_views / user_properties)
                            if user_properties > 0
                            else 0
                        ),
                    },
                    "quick_stats": {
                        "best_performing_property": None,  # Would get actual data
                        "recent_inquiries": 0,
                        "conversion_rate": (
                            (tour_requests / total_views * 100)
                            if total_views > 0
                            else 0
                        ),
                    },
                }

        except Exception as e:
            logger.error(f"Failed to get dashboard summary: {e}")
            raise AnalyticsError(f"Failed to get dashboard summary: {e}")


# Global analytics service instance
analytics_service = AnalyticsService()
