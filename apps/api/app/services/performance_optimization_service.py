"""
Performance optimization service for database queries, caching, and system performance.
Implements comprehensive performance improvements for the Fase 2 features.
"""

import asyncio
import hashlib
import json
import logging
from datetime import datetime, timedelta
from decimal import Decimal
from typing import Any, Dict, List, Optional, Tuple, Union
from uuid import UUID

from sqlalchemy import Index, delete, func, select, text, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import contains_eager, joinedload, selectinload
from sqlalchemy.sql import Select

from ..config import get_settings
from ..database import get_db_session
from ..models.analytics import AnalyticsEvent, PropertyAnalytics
from ..models.chat import Conversation, Message
from ..models.property import Property, PropertyImage
from ..models.tour import Tour
from ..models.user import User
from ..utils.exceptions import NiceHouseError

logger = logging.getLogger(__name__)
settings = get_settings()


class PerformanceOptimizationService:
    """Service for implementing performance optimizations across the application."""

    def __init__(self):
        self.redis_client: Optional[object] = None
        self.cache_ttl = {
            "property_search": 300,  # 5 minutes
            "property_details": 600,  # 10 minutes
            "user_conversations": 180,  # 3 minutes
            "analytics_data": 900,  # 15 minutes
            "featured_properties": 1800,  # 30 minutes
            "location_data": 3600,  # 1 hour
            "tour_availability": 300,  # 5 minutes
        }
        self.batch_sizes = {
            "property_updates": 100,
            "analytics_events": 500,
            "message_processing": 50,
            "image_processing": 20,
        }

    async def initialize_redis(self):
        """Redis removed: cache disabled."""
        self.redis_client = None

    def _generate_cache_key(self, prefix: str, *args) -> str:
        """Generate cache key from prefix and arguments."""
        key_parts = [str(arg) for arg in args if arg is not None]
        key_string = f"{prefix}:{':'.join(key_parts)}"
        return hashlib.md5(key_string.encode()).hexdigest()[:16]

    async def _get_from_cache(self, key: str) -> Optional[Any]:
        """Get data from cache."""
        if not self.redis_client:
            return None

        try:
            cached_data = await self.redis_client.get(key)
            if cached_data:
                return json.loads(cached_data)
        except Exception as e:
            logger.warning(f"Cache get error for key {key}: {e}")

        return None

    async def _set_cache(self, key: str, data: Any, ttl: int):
        """Set data in cache."""
        if not self.redis_client:
            return

        try:
            await self.redis_client.setex(key, ttl, json.dumps(data, default=str))
        except Exception as e:
            logger.warning(f"Cache set error for key {key}: {e}")

    async def _invalidate_cache_pattern(self, pattern: str):
        """Invalidate cache keys matching pattern."""
        if not self.redis_client:
            return

        try:
            keys = await self.redis_client.keys(f"*{pattern}*")
            if keys:
                await self.redis_client.delete(*keys)
        except Exception as e:
            logger.warning(f"Cache invalidation error for pattern {pattern}: {e}")

    # Database Query Optimizations

    async def get_optimized_property_search(
        self,
        db: AsyncSession,
        filters: Dict[str, Any],
        limit: int = 20,
        offset: int = 0,
    ) -> Tuple[List[Dict], int]:
        """Optimized property search with caching and efficient queries."""

        # Generate cache key
        cache_key = self._generate_cache_key(
            "property_search", json.dumps(filters, sort_keys=True), limit, offset
        )

        # Try cache first
        cached_result = await self._get_from_cache(cache_key)
        if cached_result:
            return cached_result["properties"], cached_result["total"]

        try:
            # Build optimized query with proper indexes
            base_query = (
                select(Property)
                .options(
                    selectinload(Property.images).selectinload(PropertyImage.property),
                    joinedload(Property.owner).load_only(
                        User.id, User.email, User.is_verified
                    ),
                )
                .where(Property.is_deleted == False, Property.status == "active")
            )

            # Apply filters efficiently
            if filters.get("property_type"):
                base_query = base_query.where(
                    Property.property_type == filters["property_type"]
                )

            if filters.get("min_price"):
                base_query = base_query.where(
                    Property.price_sale >= filters["min_price"]
                )

            if filters.get("max_price"):
                base_query = base_query.where(
                    Property.price_sale <= filters["max_price"]
                )

            if filters.get("bedrooms"):
                base_query = base_query.where(Property.bedrooms >= filters["bedrooms"])

            if filters.get("province"):
                base_query = base_query.where(
                    Property.address_province == filters["province"]
                )

            if filters.get("city"):
                base_query = base_query.where(Property.address_city == filters["city"])

            # Geographic search optimization
            if (
                filters.get("near_lat")
                and filters.get("near_lng")
                and filters.get("radius_km")
            ):
                from geoalchemy2.functions import ST_DWithin, ST_GeogFromText

                center_point = (
                    f"SRID=4326;POINT({filters['near_lng']} {filters['near_lat']})"
                )
                base_query = base_query.where(
                    Property.location.isnot(None),
                    ST_DWithin(
                        Property.location,
                        ST_GeogFromText(center_point),
                        filters["radius_km"] * 1000,
                    ),
                )

            # Get total count efficiently
            count_query = select(func.count(Property.id)).select_from(
                base_query.subquery()
            )
            total_result = await db.execute(count_query)
            total = total_result.scalar()

            # Apply sorting and pagination
            sort_column = getattr(
                Property, filters.get("sort_by", "created_at"), Property.created_at
            )
            if filters.get("sort_order", "desc") == "asc":
                base_query = base_query.order_by(sort_column.asc())
            else:
                base_query = base_query.order_by(sort_column.desc())

            base_query = base_query.offset(offset).limit(limit)

            # Execute query
            result = await db.execute(base_query)
            properties = result.unique().scalars().all()

            # Convert to dict for caching
            properties_data = []
            for prop in properties:
                prop_dict = {
                    "id": str(prop.id),
                    "title": prop.title,
                    "price_sale": float(prop.price_sale) if prop.price_sale else None,
                    "price_rent_monthly": (
                        float(prop.price_rent_monthly)
                        if prop.price_rent_monthly
                        else None
                    ),
                    "bedrooms": prop.bedrooms,
                    "bathrooms": float(prop.bathrooms) if prop.bathrooms else None,
                    "area_total": float(prop.area_total) if prop.area_total else None,
                    "address_city": prop.address_city,
                    "address_province": prop.address_province,
                    "property_type": prop.property_type.value,
                    "listing_type": prop.transaction_type.value,
                    "featured": prop.featured,
                    "views_count": prop.views_count,
                    "favorites_count": prop.favorites_count,
                    "created_at": prop.created_at.isoformat(),
                    "images": [
                        {
                            "id": str(img.id),
                            "image_url": img.large_url
                            or img.medium_url
                            or img.original_url,
                            "is_primary": img.is_primary,
                            "sort_order": img.sort_order,
                        }
                        for img in prop.images
                        if not img.is_deleted
                    ],
                    "owner": (
                        {
                            "id": str(prop.owner.id),
                            "email": prop.owner.email,
                            "is_verified": getattr(prop.owner, "is_verified", False),
                        }
                        if prop.owner
                        else None
                    ),
                }
                properties_data.append(prop_dict)

            # Cache the result
            cache_data = {"properties": properties_data, "total": total}
            await self._set_cache(
                cache_key, cache_data, self.cache_ttl["property_search"]
            )

            return properties_data, total

        except Exception as e:
            logger.error(f"Optimized property search error: {e}")
            raise NiceHouseError(f"Property search failed: {e}")

    async def get_optimized_property_details(
        self, db: AsyncSession, property_id: UUID
    ) -> Optional[Dict]:
        """Get property details with optimized caching."""

        cache_key = self._generate_cache_key("property_details", str(property_id))

        # Try cache first
        cached_result = await self._get_from_cache(cache_key)
        if cached_result:
            return cached_result

        try:
            # Optimized query with all necessary joins
            query = (
                select(Property)
                .options(
                    selectinload(Property.images),
                    joinedload(Property.owner).load_only(
                        User.id,
                        User.email,
                        User.first_name,
                        User.last_name,
                        User.is_verified,
                    ),
                )
                .where(Property.id == property_id, Property.is_deleted == False)
            )

            result = await db.execute(query)
            property_obj = result.unique().scalar_one_or_none()

            if not property_obj:
                return None

            # Convert to dict for caching
            property_data = {
                "id": str(property_obj.id),
                "title": property_obj.title,
                "description": property_obj.description,
                "price_sale": (
                    float(property_obj.price_sale) if property_obj.price_sale else None
                ),
                "price_rent_monthly": (
                    float(property_obj.price_rent_monthly)
                    if property_obj.price_rent_monthly
                    else None
                ),
                "bedrooms": property_obj.bedrooms,
                "bathrooms": (
                    float(property_obj.bathrooms) if property_obj.bathrooms else None
                ),
                "parking_spots": property_obj.parking_spots,
                "area_total": (
                    float(property_obj.area_total) if property_obj.area_total else None
                ),
                "area_built": (
                    float(property_obj.area_built) if property_obj.area_built else None
                ),
                "address_street": property_obj.address_street,
                "address_sector": property_obj.address_sector,
                "address_city": property_obj.address_city,
                "address_province": property_obj.address_province,
                "property_type": property_obj.property_type.value,
                "listing_type": property_obj.transaction_type.value,
                "status": property_obj.status.value,
                "featured": property_obj.featured,
                "views_count": property_obj.views_count,
                "favorites_count": property_obj.favorites_count,
                "features": property_obj.features,
                "amenities": property_obj.amenities,
                "year_built": property_obj.year_built,
                "condition": property_obj.condition,
                "furnished": property_obj.furnished,
                "pets_allowed": property_obj.pets_allowed,
                "hoa_fee": (
                    float(property_obj.hoa_fee) if property_obj.hoa_fee else None
                ),
                "maintenance_fee": (
                    float(property_obj.maintenance_fee)
                    if property_obj.maintenance_fee
                    else None
                ),
                "created_at": property_obj.created_at.isoformat(),
                "updated_at": property_obj.updated_at.isoformat(),
                "images": [
                    {
                        "id": str(img.id),
                        "image_url": img.image_url,
                        "filename": img.filename,
                        "is_primary": img.is_primary,
                        "display_order": img.display_order,
                        "title": img.title,
                        "alt_text": img.alt_text,
                        "width": img.width,
                        "height": img.height,
                    }
                    for img in sorted(
                        property_obj.images, key=lambda x: x.display_order
                    )
                    if not img.is_deleted
                ],
                "owner": (
                    {
                        "id": str(property_obj.owner.id),
                        "email": property_obj.owner.email,
                        "first_name": property_obj.owner.first_name,
                        "last_name": property_obj.owner.last_name,
                        "is_verified": getattr(
                            property_obj.owner, "is_verified", False
                        ),
                    }
                    if property_obj.owner
                    else None
                ),
            }

            # Cache the result
            await self._set_cache(
                cache_key, property_data, self.cache_ttl["property_details"]
            )

            return property_data

        except Exception as e:
            logger.error(f"Optimized property details error: {e}")
            raise NiceHouseError(f"Failed to get property details: {e}")

    async def get_optimized_user_conversations(
        self, db: AsyncSession, user_id: UUID, limit: int = 20, offset: int = 0
    ) -> List[Dict]:
        """Get user conversations with optimized queries and caching."""

        cache_key = self._generate_cache_key(
            "user_conversations", str(user_id), limit, offset
        )

        # Try cache first
        cached_result = await self._get_from_cache(cache_key)
        if cached_result:
            return cached_result

        try:
            # Optimized query with proper joins
            query = (
                select(Conversation)
                .options(
                    joinedload(Conversation.property).selectinload(Property.images),
                    joinedload(Conversation.participant_1).load_only(
                        User.id, User.email, User.first_name, User.last_name
                    ),
                    joinedload(Conversation.participant_2).load_only(
                        User.id, User.email, User.first_name, User.last_name
                    ),
                )
                .where(
                    (Conversation.participant_1_id == user_id)
                    | (Conversation.participant_2_id == user_id),
                    Conversation.is_deleted == False,
                    Conversation.status == "active",
                )
                .order_by(Conversation.last_message_at.desc().nullslast())
                .offset(offset)
                .limit(limit)
            )

            result = await db.execute(query)
            conversations = result.unique().scalars().all()

            # Convert to dict for caching
            conversations_data = []
            for conv in conversations:
                other_participant = (
                    conv.participant_2
                    if conv.participant_1_id == user_id
                    else conv.participant_1
                )

                conv_dict = {
                    "id": str(conv.id),
                    "property": (
                        {
                            "id": str(conv.property.id),
                            "title": conv.property.title,
                            "address_city": conv.property.address_city,
                            "price_sale": (
                                float(conv.property.price_sale)
                                if conv.property.price_sale
                                else None
                            ),
                            "primary_image": next(
                                (
                                    img.image_url
                                    for img in conv.property.images
                                    if img.is_primary and not img.is_deleted
                                ),
                                None,
                            ),
                        }
                        if conv.property
                        else None
                    ),
                    "other_participant": (
                        {
                            "id": str(other_participant.id),
                            "email": other_participant.email,
                            "first_name": other_participant.first_name,
                            "last_name": other_participant.last_name,
                        }
                        if other_participant
                        else None
                    ),
                    "last_message_at": (
                        conv.last_message_at.isoformat()
                        if conv.last_message_at
                        else None
                    ),
                    "unread_count": conv.get_unread_count_for_user(user_id),
                    "status": conv.status.value,
                    "created_at": conv.created_at.isoformat(),
                }
                conversations_data.append(conv_dict)

            # Cache the result
            await self._set_cache(
                cache_key, conversations_data, self.cache_ttl["user_conversations"]
            )

            return conversations_data

        except Exception as e:
            logger.error(f"Optimized user conversations error: {e}")
            raise NiceHouseError(f"Failed to get user conversations: {e}")

    # Batch Processing Optimizations

    async def batch_update_property_analytics(
        self, db: AsyncSession, property_updates: List[Dict[str, Any]]
    ) -> Dict[str, int]:
        """Batch update property analytics for better performance."""

        if not property_updates:
            return {"updated": 0, "errors": 0}

        updated_count = 0
        error_count = 0

        try:
            # Process in batches
            batch_size = self.batch_sizes["property_updates"]

            for i in range(0, len(property_updates), batch_size):
                batch = property_updates[i : i + batch_size]

                try:
                    # Build batch update query
                    cases = []
                    property_ids = []

                    for update in batch:
                        property_id = update["property_id"]
                        property_ids.append(property_id)

                        # Build CASE statements for each field
                        if "views_count" in update:
                            cases.append(
                                f"WHEN id = '{property_id}' THEN views_count + {update['views_count']}"
                            )

                    if cases and property_ids:
                        # Execute batch update
                        update_query = text(
                            f"""
                            UPDATE properties 
                            SET views_count = CASE 
                                {' '.join(cases)}
                                ELSE views_count 
                            END,
                            updated_at = NOW()
                            WHERE id = ANY(:property_ids)
                        """
                        )

                        await db.execute(update_query, {"property_ids": property_ids})
                        updated_count += len(batch)

                except Exception as e:
                    logger.error(f"Batch update error: {e}")
                    error_count += len(batch)

            await db.commit()

            # Invalidate related caches
            await self._invalidate_cache_pattern("property_search")
            await self._invalidate_cache_pattern("property_details")

            return {"updated": updated_count, "errors": error_count}

        except Exception as e:
            await db.rollback()
            logger.error(f"Batch property analytics update error: {e}")
            return {"updated": 0, "errors": len(property_updates)}

    async def batch_process_analytics_events(
        self, db: AsyncSession, events: List[Dict[str, Any]]
    ) -> Dict[str, int]:
        """Batch process analytics events for better performance."""

        if not events:
            return {"processed": 0, "errors": 0}

        processed_count = 0
        error_count = 0

        try:
            # Process in batches
            batch_size = self.batch_sizes["analytics_events"]

            for i in range(0, len(events), batch_size):
                batch = events[i : i + batch_size]

                try:
                    # Prepare batch insert
                    analytics_events = []

                    for event_data in batch:
                        event = AnalyticsEvent(
                            event_type=event_data["event_type"],
                            event_name=event_data["event_name"],
                            user_id=event_data.get("user_id"),
                            session_id=event_data.get("session_id"),
                            property_id=event_data.get("property_id"),
                            event_data=event_data.get("event_data"),
                            device_type=event_data.get("device_type"),
                            ip_address=event_data.get("ip_address"),
                            user_agent=event_data.get("user_agent"),
                        )
                        analytics_events.append(event)

                    # Batch insert
                    db.add_all(analytics_events)
                    await db.flush()

                    processed_count += len(batch)

                except Exception as e:
                    logger.error(f"Analytics batch processing error: {e}")
                    error_count += len(batch)

            await db.commit()

            return {"processed": processed_count, "errors": error_count}

        except Exception as e:
            await db.rollback()
            logger.error(f"Batch analytics processing error: {e}")
            return {"processed": 0, "errors": len(events)}

    # Cache Management

    async def warm_up_caches(self, db: AsyncSession):
        """Warm up frequently accessed caches."""

        try:
            logger.info("Starting cache warm-up process")

            # Warm up featured properties
            featured_query = (
                select(Property)
                .options(selectinload(Property.images))
                .where(
                    Property.is_deleted == False,
                    Property.status == "active",
                    Property.featured == True,
                )
                .order_by(Property.created_at.desc())
                .limit(10)
            )

            result = await db.execute(featured_query)
            featured_properties = result.scalars().all()

            # Cache featured properties
            featured_data = [
                {
                    "id": str(prop.id),
                    "title": prop.title,
                    "price_sale": float(prop.price_sale) if prop.price_sale else None,
                    "address_city": prop.address_city,
                    "primary_image": next(
                        (
                            img.image_url
                            for img in prop.images
                            if img.is_primary and not img.is_deleted
                        ),
                        None,
                    ),
                }
                for prop in featured_properties
            ]

            await self._set_cache(
                "featured_properties",
                featured_data,
                self.cache_ttl["featured_properties"],
            )

            # Warm up popular search filters
            popular_filters = [
                {"property_type": "apartment", "city": "Santo Domingo"},
                {"property_type": "house", "city": "Santiago"},
                {"min_price": 100000, "max_price": 300000},
                {"bedrooms": 2},
                {"bedrooms": 3},
            ]

            for filters in popular_filters:
                await self.get_optimized_property_search(
                    db, filters, limit=20, offset=0
                )

            logger.info("Cache warm-up completed successfully")

        except Exception as e:
            logger.error(f"Cache warm-up error: {e}")

    async def invalidate_property_caches(self, property_id: UUID):
        """Invalidate caches related to a specific property."""

        await self._invalidate_cache_pattern(f"property_details:{property_id}")
        await self._invalidate_cache_pattern("property_search")
        await self._invalidate_cache_pattern("featured_properties")

    async def invalidate_user_caches(self, user_id: UUID):
        """Invalidate caches related to a specific user."""

        await self._invalidate_cache_pattern(f"user_conversations:{user_id}")

    # Database Index Recommendations

    async def create_performance_indexes(self, db: AsyncSession):
        """Create additional database indexes for better performance."""

        try:
            # Property search indexes
            indexes = [
                # Property search optimization
                "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_properties_search_composite ON properties (status, property_type, address_province, address_city, price_sale) WHERE is_deleted = false",
                "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_properties_location_search ON properties USING GIST (location) WHERE is_deleted = false AND location IS NOT NULL",
                "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_properties_featured_active ON properties (featured, status, created_at) WHERE is_deleted = false",
                # Chat optimization
                "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_conversations_participants_active ON conversations (participant_1_id, participant_2_id, status, last_message_at) WHERE is_deleted = false",
                "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_messages_conversation_created ON messages (conversation_id, created_at, is_read) WHERE is_deleted = false",
                # Analytics optimization
                "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_analytics_events_property_timestamp ON analytics_events (property_id, timestamp, event_type)",
                "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_analytics_events_user_timestamp ON analytics_events (user_id, timestamp, event_type)",
                # Tour optimization
                "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_tours_property_status_date ON tours (property_id, status, scheduled_at) WHERE is_deleted = false",
                "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_tours_user_status ON tours (requester_id, status, scheduled_at) WHERE is_deleted = false",
            ]

            for index_sql in indexes:
                try:
                    await db.execute(text(index_sql))
                    logger.info(
                        f"Created index: {index_sql.split('idx_')[1].split(' ')[0]}"
                    )
                except Exception as e:
                    logger.warning(f"Index creation failed (may already exist): {e}")

            await db.commit()
            logger.info("Performance indexes creation completed")

        except Exception as e:
            logger.error(f"Performance indexes creation error: {e}")
            await db.rollback()

    # Cleanup and Maintenance

    async def cleanup_expired_data(self, db: AsyncSession):
        """Clean up expired data to maintain performance."""

        try:
            cleanup_results = {}

            # Clean up old analytics events (older than 90 days)
            cutoff_date = datetime.utcnow() - timedelta(days=90)

            delete_old_events = delete(AnalyticsEvent).where(
                AnalyticsEvent.timestamp < cutoff_date
            )

            result = await db.execute(delete_old_events)
            cleanup_results["old_analytics_events"] = result.rowcount

            # Clean up soft-deleted records (older than 30 days)
            soft_delete_cutoff = datetime.utcnow() - timedelta(days=30)

            # Clean up soft-deleted properties
            delete_old_properties = delete(Property).where(
                Property.is_deleted == True, Property.deleted_at < soft_delete_cutoff
            )

            result = await db.execute(delete_old_properties)
            cleanup_results["old_deleted_properties"] = result.rowcount

            # Clean up orphaned property images
            delete_orphaned_images = text(
                """
                DELETE FROM property_images 
                WHERE property_id NOT IN (SELECT id FROM properties)
            """
            )

            result = await db.execute(delete_orphaned_images)
            cleanup_results["orphaned_images"] = result.rowcount

            await db.commit()

            logger.info(f"Data cleanup completed: {cleanup_results}")
            return cleanup_results

        except Exception as e:
            await db.rollback()
            logger.error(f"Data cleanup error: {e}")
            return {}

    async def get_performance_metrics(self, db: AsyncSession) -> Dict[str, Any]:
        """Get performance metrics for monitoring."""

        try:
            metrics = {}

            # Database metrics
            db_stats = await db.execute(
                text(
                    """
                SELECT 
                    schemaname,
                    tablename,
                    n_tup_ins as inserts,
                    n_tup_upd as updates,
                    n_tup_del as deletes,
                    n_live_tup as live_tuples,
                    n_dead_tup as dead_tuples
                FROM pg_stat_user_tables 
                WHERE schemaname = 'public'
                ORDER BY n_live_tup DESC
                LIMIT 10
            """
                )
            )

            metrics["database_stats"] = [
                {
                    "table": row.tablename,
                    "inserts": row.inserts,
                    "updates": row.updates,
                    "deletes": row.deletes,
                    "live_tuples": row.live_tuples,
                    "dead_tuples": row.dead_tuples,
                }
                for row in db_stats
            ]

            # Cache metrics
            if self.redis_client:
                cache_info = await self.redis_client.info("memory")
                metrics["cache_stats"] = {
                    "used_memory": cache_info.get("used_memory_human"),
                    "used_memory_peak": cache_info.get("used_memory_peak_human"),
                    "keyspace_hits": cache_info.get("keyspace_hits", 0),
                    "keyspace_misses": cache_info.get("keyspace_misses", 0),
                }

                # Calculate hit rate
                hits = cache_info.get("keyspace_hits", 0)
                misses = cache_info.get("keyspace_misses", 0)
                total = hits + misses
                hit_rate = (hits / total * 100) if total > 0 else 0
                metrics["cache_stats"]["hit_rate"] = f"{hit_rate:.2f}%"

            # Query performance metrics
            slow_queries = await db.execute(
                text(
                    """
                SELECT 
                    query,
                    calls,
                    total_time,
                    mean_time,
                    rows
                FROM pg_stat_statements 
                WHERE mean_time > 100
                ORDER BY mean_time DESC
                LIMIT 5
            """
                )
            )

            metrics["slow_queries"] = [
                {
                    "query": (
                        row.query[:100] + "..." if len(row.query) > 100 else row.query
                    ),
                    "calls": row.calls,
                    "total_time": f"{row.total_time:.2f}ms",
                    "mean_time": f"{row.mean_time:.2f}ms",
                    "rows": row.rows,
                }
                for row in slow_queries
            ]

            return metrics

        except Exception as e:
            logger.error(f"Performance metrics error: {e}")
            return {"error": str(e)}


# Global service instance
performance_service = PerformanceOptimizationService()
