"""
Infrastructure initialization script.
Sets up ElasticSearch indices and other infrastructure components (no Redis).
"""

import asyncio
import logging
from typing import Any, Dict

from app.config import get_settings
from app.services.elasticsearch_service import get_elasticsearch_service

logger = logging.getLogger(__name__)
settings = get_settings()


async def initialize_elasticsearch():
    """Initialize ElasticSearch indices and mappings."""
    try:
        elasticsearch_service = await get_elasticsearch_service()

        if not elasticsearch_service.enabled:
            logger.info("ElasticSearch is disabled, skipping initialization")
            return True  # Return True since this is expected behavior

        logger.info("Initializing ElasticSearch indices...")

        # Create analytics indices
        await elasticsearch_service.create_analytics_index()
        await elasticsearch_service.create_property_analytics_index()

        logger.info("ElasticSearch initialization completed successfully")
        return True

    except Exception as e:
        logger.error(f"Failed to initialize ElasticSearch: {e}")
        return False


# Redis Streams removed


async def health_check_services():
    """Perform health check on all infrastructure services."""
    health_status = {
        "elasticsearch": True,  # Default to True when disabled
        "overall": True,
    }

    try:
        # Check ElasticSearch
        elasticsearch_service = await get_elasticsearch_service()

        if elasticsearch_service.enabled and elasticsearch_service.client:
            result = await elasticsearch_service.client.cluster.health()
            health_status["elasticsearch"] = result["status"] in ["green", "yellow"]
        else:
            logger.info("ElasticSearch is disabled, skipping health check")
            health_status["elasticsearch"] = True  # Healthy when disabled

        # Overall health
        health_status["overall"] = health_status["elasticsearch"]

        logger.info(f"Infrastructure health check: {health_status}")
        return health_status

    except Exception as e:
        logger.error(f"Health check failed: {e}")
        health_status["elasticsearch"] = False
        health_status["overall"] = False
        return health_status


async def initialize_infrastructure():
    """Initialize all infrastructure components."""
    logger.info("Starting infrastructure initialization...")

    results = {"elasticsearch": False, "health_check": False}

    try:
        # Initialize ElasticSearch
        results["elasticsearch"] = await initialize_elasticsearch()

        # Perform health check
        health_status = await health_check_services()
        results["health_check"] = health_status["overall"]

        # Log results
        if all(results.values()):
            logger.info("Infrastructure initialization completed successfully")
        else:
            logger.warning(
                f"Infrastructure initialization completed with issues: {results}"
            )

        return results

    except Exception as e:
        logger.error(f"Infrastructure initialization failed: {e}")
        return results


async def cleanup_infrastructure():
    """Cleanup infrastructure resources."""
    try:
        logger.info("Cleaning up infrastructure resources...")

        # Close ElasticSearch client
        elasticsearch_service = await get_elasticsearch_service()
        await elasticsearch_service.close()

        logger.info("Infrastructure cleanup completed")

    except Exception as e:
        logger.error(f"Infrastructure cleanup failed: {e}")


if __name__ == "__main__":
    # Run initialization
    asyncio.run(initialize_infrastructure())
