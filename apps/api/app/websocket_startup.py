"""
WebSocket server startup and initialization.
"""

import asyncio
import logging
from typing import Optional

from app.config import get_settings
from app.websocket_config import get_websocket_config
from app.websocket_health import get_health_monitor, initialize_health_monitor
from app.websocket_middleware import middleware_manager

logger = logging.getLogger(__name__)
settings = get_settings()
ws_config = get_websocket_config()


async def initialize_websocket_infrastructure():
    """Initialize WebSocket infrastructure components."""
    logger.info("Initializing WebSocket infrastructure...")

    try:
        # Initialize Redis client for WebSocket operations
        from app.websocket_server import get_redis_client

        redis_client = await get_redis_client()

        if redis_client:
            # Test Redis connection
            await redis_client.ping()
            logger.info("Redis connection established for WebSocket")

            # Initialize health monitoring
            health_monitor = initialize_health_monitor(
                redis_client=redis_client, metrics_interval=ws_config.metrics_interval
            )
            logger.info("WebSocket health monitoring initialized")

            # Initialize middleware manager with Redis
            middleware_manager.rate_limiter.redis_client = redis_client
            logger.info("WebSocket middleware initialized with Redis support")

        else:
            logger.warning("Redis not available, using local fallbacks")

            # Initialize health monitoring without Redis
            health_monitor = initialize_health_monitor(
                redis_client=None, metrics_interval=ws_config.metrics_interval
            )
            logger.info("WebSocket health monitoring initialized (local mode)")

        # Verify WebSocket configuration
        logger.info(f"WebSocket server configured:")
        logger.info(f"  - Host: {ws_config.host}:{ws_config.port}")
        logger.info(f"  - Max connections: {ws_config.max_total_connections}")
        logger.info(f"  - Max per user: {ws_config.max_connections_per_user}")
        logger.info(
            f"  - Features: typing={ws_config.enable_typing_indicators}, "
            f"presence={ws_config.enable_presence_tracking}, "
            f"encryption={ws_config.enable_message_encryption}"
        )

        return True

    except Exception as e:
        logger.error(f"Failed to initialize WebSocket infrastructure: {e}")
        return False


async def cleanup_websocket_infrastructure():
    """Cleanup WebSocket infrastructure on shutdown."""
    logger.info("Cleaning up WebSocket infrastructure...")

    try:
        # Stop health monitoring
        health_monitor = get_health_monitor()
        if health_monitor:
            await health_monitor.stop()
            logger.info("Health monitoring stopped")

        # Stop middleware manager
        await middleware_manager.stop()
        logger.info("Middleware manager stopped")

        # Close Redis connections
        from app.websocket_server import close_redis_client

        await close_redis_client()
        logger.info("Redis connections closed")

        logger.info("WebSocket infrastructure cleanup completed")

    except Exception as e:
        logger.error(f"Error during WebSocket cleanup: {e}")


def setup_websocket_logging():
    """Setup logging for WebSocket components."""
    if not ws_config.enable_logging:
        return

    # Configure WebSocket-specific logger
    ws_logger = logging.getLogger("websocket")
    ws_logger.setLevel(getattr(logging, ws_config.log_level))

    # Create handler if not exists
    if not ws_logger.handlers:
        handler = logging.StreamHandler()
        formatter = logging.Formatter(
            "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
        )
        handler.setFormatter(formatter)
        ws_logger.addHandler(handler)

    logger.info(f"WebSocket logging configured at {ws_config.log_level} level")


async def health_check_websocket():
    """Perform WebSocket infrastructure health check."""
    health_status = {
        "websocket_server": False,
        "redis_connection": False,
        "health_monitoring": False,
        "middleware": False,
    }

    try:
        # Check WebSocket server
        from app.websocket_server import sio

        if sio:
            health_status["websocket_server"] = True

        # Check Redis connection
        from app.websocket_server import get_redis_client

        redis_client = await get_redis_client()
        if redis_client:
            await redis_client.ping()
            health_status["redis_connection"] = True

        # Check health monitoring
        health_monitor = get_health_monitor()
        if health_monitor:
            health_status["health_monitoring"] = True

        # Check middleware
        if middleware_manager:
            health_status["middleware"] = True

    except Exception as e:
        logger.error(f"WebSocket health check failed: {e}")

    return health_status


async def get_websocket_stats():
    """Get WebSocket infrastructure statistics."""
    stats = {
        "server_info": {
            "host": ws_config.host,
            "port": ws_config.port,
            "max_connections": ws_config.max_total_connections,
            "features_enabled": {
                "typing_indicators": ws_config.enable_typing_indicators,
                "online_status": ws_config.enable_online_status,
                "message_history": ws_config.enable_message_history,
                "file_sharing": ws_config.enable_file_sharing,
                "clustering": ws_config.enable_clustering,
            },
        },
        "current_connections": 0,
        "active_users": 0,
        "active_conversations": 0,
        "health_status": "unknown",
    }

    try:
        # Get connection stats
        from app.websocket_server import active_connections, conversation_participants

        stats["current_connections"] = sum(
            len(sessions) for sessions in active_connections.values()
        )
        stats["active_users"] = len(active_connections)
        stats["active_conversations"] = len(conversation_participants)

        # Get health status
        health_monitor = get_health_monitor()
        if health_monitor:
            health_data = await health_monitor.get_health_status()
            stats["health_status"] = (
                "healthy" if health_data["is_healthy"] else "unhealthy"
            )
            stats["health_issues"] = health_data.get("issues", [])

    except Exception as e:
        logger.error(f"Error getting WebSocket stats: {e}")
        stats["error"] = str(e)

    return stats


# Startup event handlers for FastAPI
async def websocket_startup_handler():
    """FastAPI startup event handler for WebSocket."""
    setup_websocket_logging()
    success = await initialize_websocket_infrastructure()

    if success:
        logger.info("WebSocket infrastructure started successfully")
    else:
        logger.error("WebSocket infrastructure startup failed")
        # Don't raise exception to allow API to start without WebSocket

    return success


async def websocket_shutdown_handler():
    """FastAPI shutdown event handler for WebSocket."""
    await cleanup_websocket_infrastructure()
    logger.info("WebSocket infrastructure shutdown completed")
