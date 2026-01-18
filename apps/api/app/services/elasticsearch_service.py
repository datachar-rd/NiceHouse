"""
ElasticSearch service for analytics and advanced search functionality.
Handles indexing, searching, and analytics data processing.
"""

import logging
import os
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

from elasticsearch import AsyncElasticsearch
from elasticsearch.exceptions import NotFoundError, RequestError

from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


class ElasticSearchService:
    """Service for ElasticSearch operations."""

    def __init__(self):
        # Check if ElasticSearch is enabled via environment variable
        elasticsearch_enabled = (
            os.getenv("ELASTICSEARCH_ENABLED", "false").lower() == "true"
        )
        elasticsearch_url = os.getenv("ELASTICSEARCH_URL", "")

        if (
            not elasticsearch_enabled
            or not elasticsearch_url
            or elasticsearch_url.strip() == ""
        ):
            logger.info(
                "ElasticSearch is disabled or URL not provided, using null client"
            )
            self.client = None
            self.enabled = False
            return

        # Only create client if enabled and URL is valid
        try:
            self.client = AsyncElasticsearch(
                [elasticsearch_url],
                verify_certs=False,
                ssl_show_warn=False,
            )
            self.enabled = True
        except Exception as e:
            logger.error(f"Failed to initialize ElasticSearch client: {e}")
            self.client = None
            self.enabled = False

        self.index_prefix = os.getenv("ELASTICSEARCH_INDEX_PREFIX", "nicehouse_dev")

    async def close(self):
        """Close ElasticSearch client."""
        if self.client:
            await self.client.close()

    def _get_index_name(self, index_type: str) -> str:
        """Get full index name with prefix."""
        return f"{self.index_prefix}_{index_type}"

    async def create_analytics_index(self):
        """Create analytics events index with proper mapping."""
        if not self.enabled or not self.client:
            logger.info("ElasticSearch is disabled, skipping analytics index creation")
            return

        index_name = self._get_index_name("analytics_events")

        mapping = {
            "mappings": {
                "properties": {
                    "timestamp": {"type": "date"},
                    "user_id": {"type": "keyword"},
                    "session_id": {"type": "keyword"},
                    "event_type": {"type": "keyword"},
                    "event_name": {"type": "keyword"},
                    "property_id": {"type": "keyword"},
                    "properties": {"type": "object"},
                    "ip_address": {"type": "ip"},
                    "user_agent": {"type": "text"},
                    "location": {"type": "geo_point"},
                    "page_url": {"type": "keyword"},
                    "referrer": {"type": "keyword"},
                    "device_type": {"type": "keyword"},
                    "browser": {"type": "keyword"},
                    "os": {"type": "keyword"},
                }
            },
            "settings": {
                "number_of_shards": 1,
                "number_of_replicas": 0,
                "refresh_interval": "5s",
            },
        }

        try:
            await self.client.indices.create(index=index_name, body=mapping)
            logger.info(f"Created analytics index: {index_name}")
        except RequestError as e:
            if "resource_already_exists_exception" in str(e):
                logger.info(f"Analytics index already exists: {index_name}")
            else:
                logger.error(f"Error creating analytics index: {e}")
                raise

    async def create_property_analytics_index(self):
        """Create property analytics index."""
        if not self.enabled or not self.client:
            logger.info(
                "ElasticSearch is disabled, skipping property analytics index creation"
            )
            return

        index_name = self._get_index_name("property_analytics")

        mapping = {
            "mappings": {
                "properties": {
                    "property_id": {"type": "keyword"},
                    "timestamp": {"type": "date"},
                    "views_total": {"type": "integer"},
                    "views_unique": {"type": "integer"},
                    "favorites_count": {"type": "integer"},
                    "contacts_count": {"type": "integer"},
                    "tours_requested": {"type": "integer"},
                    "search_terms": {"type": "text"},
                    "referrer_domains": {"type": "keyword"},
                    "user_segments": {"type": "keyword"},
                    "conversion_events": {"type": "keyword"},
                }
            },
            "settings": {
                "number_of_shards": 1,
                "number_of_replicas": 0,
            },
        }

        try:
            await self.client.indices.create(index=index_name, body=mapping)
            logger.info(f"Created property analytics index: {index_name}")
        except RequestError as e:
            if "resource_already_exists_exception" in str(e):
                logger.info(f"Property analytics index already exists: {index_name}")
            else:
                logger.error(f"Error creating property analytics index: {e}")
                raise

    async def index_analytics_event(self, event_data: Dict[str, Any]):
        """Index an analytics event."""
        if not self.enabled or not self.client:
            logger.debug("ElasticSearch is disabled, skipping event indexing")
            return None

        index_name = self._get_index_name("analytics_events")

        # Add timestamp if not present
        if "timestamp" not in event_data:
            event_data["timestamp"] = datetime.utcnow().isoformat()

        try:
            result = await self.client.index(index=index_name, body=event_data)
            logger.debug(f"Indexed analytics event: {result['_id']}")
            return result["_id"]
        except Exception as e:
            logger.error(f"Error indexing analytics event: {e}")
            raise

    async def bulk_index_events(self, events: List[Dict[str, Any]]):
        """Bulk index multiple analytics events."""
        if not self.enabled or not self.client:
            logger.debug("ElasticSearch is disabled, skipping bulk event indexing")
            return None

        if not events:
            return

        index_name = self._get_index_name("analytics_events")

        # Prepare bulk operations
        operations = []
        for event in events:
            if "timestamp" not in event:
                event["timestamp"] = datetime.utcnow().isoformat()

            operations.append({"index": {"_index": index_name}})
            operations.append(event)

        try:
            result = await self.client.bulk(body=operations)

            # Check for errors
            if result["errors"]:
                error_count = sum(
                    1 for item in result["items"] if "error" in item.get("index", {})
                )
                logger.warning(f"Bulk index completed with {error_count} errors")
            else:
                logger.info(f"Successfully bulk indexed {len(events)} events")

            return result
        except Exception as e:
            logger.error(f"Error bulk indexing events: {e}")
            raise

    async def search_analytics_events(
        self,
        query: Optional[Dict[str, Any]] = None,
        filters: Optional[Dict[str, Any]] = None,
        date_range: Optional[Dict[str, datetime]] = None,
        size: int = 100,
        from_: int = 0,
    ) -> Dict[str, Any]:
        """Search analytics events with filters."""
        index_name = self._get_index_name("analytics_events")

        # Build search query
        search_body = {
            "size": size,
            "from": from_,
            "sort": [{"timestamp": {"order": "desc"}}],
        }

        # Build query
        must_clauses = []

        if query:
            must_clauses.append(query)

        if filters:
            for field, value in filters.items():
                if isinstance(value, list):
                    must_clauses.append({"terms": {field: value}})
                else:
                    must_clauses.append({"term": {field: value}})

        if date_range:
            range_query = {"range": {"timestamp": {}}}
            if "start" in date_range:
                range_query["range"]["timestamp"]["gte"] = date_range[
                    "start"
                ].isoformat()
            if "end" in date_range:
                range_query["range"]["timestamp"]["lte"] = date_range["end"].isoformat()
            must_clauses.append(range_query)

        if must_clauses:
            search_body["query"] = {"bool": {"must": must_clauses}}
        else:
            search_body["query"] = {"match_all": {}}

        try:
            result = await self.client.search(index=index_name, body=search_body)
            return result
        except Exception as e:
            logger.error(f"Error searching analytics events: {e}")
            raise

    async def get_property_analytics(
        self,
        property_id: str,
        date_range: Optional[Dict[str, datetime]] = None,
    ) -> Dict[str, Any]:
        """Get analytics data for a specific property."""
        index_name = self._get_index_name("analytics_events")

        # Build aggregation query
        aggs = {
            "total_views": {"value_count": {"field": "timestamp"}},
            "unique_users": {"cardinality": {"field": "user_id"}},
            "events_by_type": {"terms": {"field": "event_type", "size": 20}},
            "views_over_time": {
                "date_histogram": {
                    "field": "timestamp",
                    "calendar_interval": "1d",
                    "format": "yyyy-MM-dd",
                }
            },
            "top_referrers": {"terms": {"field": "referrer", "size": 10}},
        }

        # Build query
        query = {"bool": {"must": [{"term": {"property_id": property_id}}]}}

        if date_range:
            range_query = {"range": {"timestamp": {}}}
            if "start" in date_range:
                range_query["range"]["timestamp"]["gte"] = date_range[
                    "start"
                ].isoformat()
            if "end" in date_range:
                range_query["range"]["timestamp"]["lte"] = date_range["end"].isoformat()
            query["bool"]["must"].append(range_query)

        search_body = {
            "size": 0,  # Only aggregations
            "query": query,
            "aggs": aggs,
        }

        try:
            result = await self.client.search(index=index_name, body=search_body)
            return result["aggregations"]
        except Exception as e:
            logger.error(f"Error getting property analytics: {e}")
            raise

    async def get_user_analytics(
        self,
        user_id: str,
        date_range: Optional[Dict[str, datetime]] = None,
    ) -> Dict[str, Any]:
        """Get analytics data for a specific user."""
        index_name = self._get_index_name("analytics_events")

        # Build aggregation query
        aggs = {
            "total_events": {"value_count": {"field": "timestamp"}},
            "unique_properties_viewed": {"cardinality": {"field": "property_id"}},
            "events_by_type": {"terms": {"field": "event_type", "size": 20}},
            "activity_over_time": {
                "date_histogram": {
                    "field": "timestamp",
                    "calendar_interval": "1d",
                    "format": "yyyy-MM-dd",
                }
            },
            "top_properties": {"terms": {"field": "property_id", "size": 10}},
        }

        # Build query
        query = {"bool": {"must": [{"term": {"user_id": user_id}}]}}

        if date_range:
            range_query = {"range": {"timestamp": {}}}
            if "start" in date_range:
                range_query["range"]["timestamp"]["gte"] = date_range[
                    "start"
                ].isoformat()
            if "end" in date_range:
                range_query["range"]["timestamp"]["lte"] = date_range["end"].isoformat()
            query["bool"]["must"].append(range_query)

        search_body = {
            "size": 0,  # Only aggregations
            "query": query,
            "aggs": aggs,
        }

        try:
            result = await self.client.search(index=index_name, body=search_body)
            return result["aggregations"]
        except Exception as e:
            logger.error(f"Error getting user analytics: {e}")
            raise

    async def get_market_insights(
        self,
        date_range: Optional[Dict[str, datetime]] = None,
    ) -> Dict[str, Any]:
        """Get market insights and trends."""
        index_name = self._get_index_name("analytics_events")

        # Build aggregation query for market insights
        aggs = {
            "total_activity": {"value_count": {"field": "timestamp"}},
            "unique_users": {"cardinality": {"field": "user_id"}},
            "unique_properties": {"cardinality": {"field": "property_id"}},
            "top_search_terms": {
                "terms": {"field": "properties.search_term.keyword", "size": 20}
            },
            "popular_locations": {
                "terms": {"field": "properties.location.keyword", "size": 15}
            },
            "activity_trends": {
                "date_histogram": {
                    "field": "timestamp",
                    "calendar_interval": "1d",
                    "format": "yyyy-MM-dd",
                }
            },
            "device_breakdown": {"terms": {"field": "device_type", "size": 10}},
        }

        # Build query
        query = {"match_all": {}}

        if date_range:
            query = {
                "range": {
                    "timestamp": {
                        "gte": date_range.get(
                            "start", datetime.utcnow() - timedelta(days=30)
                        ).isoformat(),
                        "lte": date_range.get("end", datetime.utcnow()).isoformat(),
                    }
                }
            }

        search_body = {
            "size": 0,  # Only aggregations
            "query": query,
            "aggs": aggs,
        }

        try:
            result = await self.client.search(index=index_name, body=search_body)
            return result["aggregations"]
        except Exception as e:
            logger.error(f"Error getting market insights: {e}")
            raise


# Global ElasticSearch service instance
elasticsearch_service = ElasticSearchService()


async def get_elasticsearch_service() -> ElasticSearchService:
    """Get ElasticSearch service instance."""
    return elasticsearch_service
