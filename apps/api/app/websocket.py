"""
WebSocket server integration with enhanced infrastructure.
This module provides the main WebSocket app for FastAPI integration.
"""

import logging
from typing import Optional

from .config import settings
from .websocket_server import sio, socket_app
from .websocket_startup import websocket_shutdown_handler, websocket_startup_handler

# Redis removed


logger = logging.getLogger(__name__)

# Redis removed; using in-memory only
redis_client: Optional[object] = None


async def init_websocket_redis():
    """Redis removed; just run WebSocket startup handlers."""
    await websocket_startup_handler()


async def close_websocket_redis():
    """Shutdown WebSocket infrastructure."""
    await websocket_shutdown_handler()


# All WebSocket event handlers are now in websocket_server.py
# This file serves as the integration point with FastAPI


# Use the enhanced WebSocket app from websocket_server
websocket_app = socket_app
