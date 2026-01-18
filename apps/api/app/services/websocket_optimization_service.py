"""
WebSocket optimization service for connection handling and performance.
Implements advanced WebSocket optimizations for real-time features.
"""

import asyncio
import gc
import json
import logging
import time
import weakref
from collections import defaultdict, deque
from datetime import datetime, timedelta
from typing import Any, Callable, Dict, List, Optional, Set
from uuid import UUID

import socketio

from ..config import get_settings
from ..utils.exceptions import NiceHouseError
from ..websocket_config import WebSocketRooms, get_websocket_config

logger = logging.getLogger(__name__)
settings = get_settings()
ws_config = get_websocket_config()


class ConnectionPool:
    """Optimized connection pool for WebSocket connections."""

    def __init__(self, max_connections: int = 10000):
        self.max_connections = max_connections
        self.connections: Dict[str, Dict[str, Any]] = {}
        self.user_connections: Dict[str, Set[str]] = defaultdict(set)
        self.room_connections: Dict[str, Set[str]] = defaultdict(set)
        self.connection_metadata: Dict[str, Dict[str, Any]] = {}
        self.last_activity: Dict[str, float] = {}

        # Performance tracking
        self.connection_count = 0
        self.peak_connections = 0
        self.total_connections = 0
        self.disconnection_count = 0

    def add_connection(
        self,
        sid: str,
        user_id: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> bool:
        """Add a new connection to the pool."""

        if self.connection_count >= self.max_connections:
            logger.warning(f"Connection pool at capacity: {self.connection_count}")
            return False

        self.connections[sid] = {
            "user_id": user_id,
            "connected_at": time.time(),
            "last_activity": time.time(),
            "rooms": set(),
            "message_count": 0,
            "bytes_sent": 0,
            "bytes_received": 0,
        }

        if user_id:
            self.user_connections[user_id].add(sid)

        if metadata:
            self.connection_metadata[sid] = metadata

        self.last_activity[sid] = time.time()
        self.connection_count += 1
        self.total_connections += 1

        if self.connection_count > self.peak_connections:
            self.peak_connections = self.connection_count

        logger.debug(f"Added connection {sid}, total: {self.connection_count}")
        return True

    def remove_connection(self, sid: str) -> bool:
        """Remove a connection from the pool."""

        if sid not in self.connections:
            return False

        connection = self.connections[sid]
        user_id = connection.get("user_id")

        # Remove from user connections
        if user_id and user_id in self.user_connections:
            self.user_connections[user_id].discard(sid)
            if not self.user_connections[user_id]:
                del self.user_connections[user_id]

        # Remove from rooms
        for room in connection.get("rooms", set()):
            self.room_connections[room].discard(sid)
            if not self.room_connections[room]:
                del self.room_connections[room]

        # Clean up
        del self.connections[sid]
        self.connection_metadata.pop(sid, None)
        self.last_activity.pop(sid, None)

        self.connection_count -= 1
        self.disconnection_count += 1

        logger.debug(f"Removed connection {sid}, total: {self.connection_count}")
        return True

    def join_room(self, sid: str, room: str) -> bool:
        """Add connection to a room."""

        if sid not in self.connections:
            return False

        self.connections[sid]["rooms"].add(room)
        self.room_connections[room].add(sid)
        self.last_activity[sid] = time.time()

        return True

    def leave_room(self, sid: str, room: str) -> bool:
        """Remove connection from a room."""

        if sid not in self.connections:
            return False

        self.connections[sid]["rooms"].discard(room)
        self.room_connections[room].discard(sid)

        if not self.room_connections[room]:
            del self.room_connections[room]

        self.last_activity[sid] = time.time()
        return True

    def get_user_connections(self, user_id: str) -> Set[str]:
        """Get all connections for a user."""
        return self.user_connections.get(user_id, set()).copy()

    def get_room_connections(self, room: str) -> Set[str]:
        """Get all connections in a room."""
        return self.room_connections.get(room, set()).copy()

    def update_activity(self, sid: str, bytes_sent: int = 0, bytes_received: int = 0):
        """Update connection activity."""

        if sid in self.connections:
            self.connections[sid]["last_activity"] = time.time()
            self.connections[sid]["message_count"] += 1
            self.connections[sid]["bytes_sent"] += bytes_sent
            self.connections[sid]["bytes_received"] += bytes_received
            self.last_activity[sid] = time.time()

    def cleanup_inactive_connections(self, timeout: int = 300) -> List[str]:
        """Clean up inactive connections."""

        current_time = time.time()
        inactive_sids = []

        for sid, last_activity in self.last_activity.items():
            if current_time - last_activity > timeout:
                inactive_sids.append(sid)

        for sid in inactive_sids:
            self.remove_connection(sid)

        if inactive_sids:
            logger.info(f"Cleaned up {len(inactive_sids)} inactive connections")

        return inactive_sids

    def get_stats(self) -> Dict[str, Any]:
        """Get connection pool statistics."""

        return {
            "active_connections": self.connection_count,
            "peak_connections": self.peak_connections,
            "total_connections": self.total_connections,
            "disconnections": self.disconnection_count,
            "unique_users": len(self.user_connections),
            "active_rooms": len(self.room_connections),
            "pool_utilization": f"{(self.connection_count / self.max_connections) * 100:.1f}%",
        }


class MessageQueue:
    """Optimized message queue for WebSocket messages."""

    def __init__(self, max_size: int = 10000):
        self.max_size = max_size
        self.queues: Dict[str, deque] = defaultdict(lambda: deque(maxlen=1000))
        self.priority_queues: Dict[str, deque] = defaultdict(lambda: deque(maxlen=100))
        self.processing_flags: Dict[str, bool] = defaultdict(bool)

        # Performance metrics
        self.messages_queued = 0
        self.messages_processed = 0
        self.messages_dropped = 0

    async def enqueue_message(
        self, sid: str, message: Dict[str, Any], priority: bool = False
    ) -> bool:
        """Enqueue a message for delivery."""

        try:
            queue = self.priority_queues[sid] if priority else self.queues[sid]

            if len(queue) >= queue.maxlen:
                # Drop oldest message if queue is full
                dropped = queue.popleft()
                self.messages_dropped += 1
                logger.warning(f"Dropped message for {sid}: queue full")

            queue.append(
                {"message": message, "timestamp": time.time(), "priority": priority}
            )

            self.messages_queued += 1
            return True

        except Exception as e:
            logger.error(f"Failed to enqueue message for {sid}: {e}")
            return False

    async def process_queue(self, sid: str, sio: socketio.AsyncServer) -> int:
        """Process queued messages for a connection."""

        if self.processing_flags[sid]:
            return 0  # Already processing

        self.processing_flags[sid] = True
        processed_count = 0

        try:
            # Process priority messages first
            while self.priority_queues[sid]:
                item = self.priority_queues[sid].popleft()
                try:
                    await sio.emit(
                        item["message"]["event"], item["message"]["data"], room=sid
                    )
                    processed_count += 1
                    self.messages_processed += 1
                except Exception as e:
                    logger.error(f"Failed to send priority message to {sid}: {e}")
                    break

            # Process regular messages
            batch_size = 10  # Process in batches to avoid blocking
            batch_count = 0

            while self.queues[sid] and batch_count < batch_size:
                item = self.queues[sid].popleft()
                try:
                    await sio.emit(
                        item["message"]["event"], item["message"]["data"], room=sid
                    )
                    processed_count += 1
                    self.messages_processed += 1
                    batch_count += 1
                except Exception as e:
                    logger.error(f"Failed to send message to {sid}: {e}")
                    break

        finally:
            self.processing_flags[sid] = False

        return processed_count

    def get_queue_size(self, sid: str) -> Dict[str, int]:
        """Get queue sizes for a connection."""

        return {
            "regular": len(self.queues[sid]),
            "priority": len(self.priority_queues[sid]),
            "total": len(self.queues[sid]) + len(self.priority_queues[sid]),
        }

    def cleanup_empty_queues(self):
        """Clean up empty queues to save memory."""

        empty_sids = [
            sid
            for sid, queue in self.queues.items()
            if not queue and not self.priority_queues[sid]
        ]

        for sid in empty_sids:
            del self.queues[sid]
            del self.priority_queues[sid]
            self.processing_flags.pop(sid, None)

        if empty_sids:
            logger.debug(f"Cleaned up {len(empty_sids)} empty message queues")

    def get_stats(self) -> Dict[str, Any]:
        """Get message queue statistics."""

        total_queued = sum(len(q) for q in self.queues.values())
        total_priority = sum(len(q) for q in self.priority_queues.values())

        return {
            "messages_queued": self.messages_queued,
            "messages_processed": self.messages_processed,
            "messages_dropped": self.messages_dropped,
            "active_queues": len(self.queues),
            "total_queued_messages": total_queued,
            "total_priority_messages": total_priority,
            "processing_rate": (
                self.messages_processed / max(self.messages_queued, 1) * 100
            ),
        }


class WebSocketOptimizationService:
    """Service for WebSocket performance optimization."""

    def __init__(self):
        self.connection_pool = ConnectionPool(
            max_connections=ws_config.max_total_connections
        )
        self.message_queue = MessageQueue()
        self.redis_client: Optional[object] = None

        # Performance monitoring
        self.metrics = {
            "messages_sent": 0,
            "messages_received": 0,
            "bytes_sent": 0,
            "bytes_received": 0,
            "errors": 0,
            "reconnections": 0,
        }

        # Background tasks
        self.cleanup_task: Optional[asyncio.Task] = None
        self.metrics_task: Optional[asyncio.Task] = None
        self.queue_processor_task: Optional[asyncio.Task] = None

        # Message compression
        self.enable_compression = ws_config.enable_compression
        self.compression_threshold = 1024  # Compress messages > 1KB

    async def initialize(self):
        """Initialize the optimization service."""

        # Redis removed; start background tasks without external store
        await self._start_background_tasks()

    async def _start_background_tasks(self):
        """Start background optimization tasks."""

        self.cleanup_task = asyncio.create_task(self._cleanup_loop())
        self.metrics_task = asyncio.create_task(self._metrics_loop())
        self.queue_processor_task = asyncio.create_task(self._queue_processor_loop())

        logger.info("WebSocket background tasks started")

    async def _cleanup_loop(self):
        """Background cleanup loop."""

        while True:
            try:
                await asyncio.sleep(ws_config.cleanup_interval)

                # Clean up inactive connections
                self.connection_pool.cleanup_inactive_connections()

                # Clean up empty message queues
                self.message_queue.cleanup_empty_queues()

                # Force garbage collection periodically
                if self.connection_pool.connection_count > 1000:
                    gc.collect()

            except Exception as e:
                logger.error(f"Cleanup loop error: {e}")

    async def _metrics_loop(self):
        """Background metrics collection loop."""

        while True:
            try:
                await asyncio.sleep(ws_config.metrics_interval)

                # Collect and log metrics
                stats = self.get_performance_stats()
                logger.info(f"WebSocket metrics: {stats}")

                # Store metrics in Redis if available
                if self.redis_client:
                    await self.redis_client.setex(
                        f"{ws_config.redis_channel_prefix}metrics",
                        300,  # 5 minutes TTL
                        json.dumps(stats, default=str),
                    )

            except Exception as e:
                logger.error(f"Metrics loop error: {e}")

    async def _queue_processor_loop(self):
        """Background message queue processor."""

        while True:
            try:
                await asyncio.sleep(0.1)  # Process every 100ms

                # Process queues for active connections
                active_sids = list(self.connection_pool.connections.keys())

                for sid in active_sids:
                    queue_size = self.message_queue.get_queue_size(sid)
                    if queue_size["total"] > 0:
                        # This would need the actual socketio server instance
                        # In practice, this would be called from the main server
                        pass

            except Exception as e:
                logger.error(f"Queue processor loop error: {e}")

    async def handle_connection(
        self,
        sid: str,
        user_id: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> bool:
        """Handle new WebSocket connection with optimization."""

        try:
            # Check connection limits
            if user_id:
                user_connections = self.connection_pool.get_user_connections(user_id)
                if len(user_connections) >= ws_config.max_connections_per_user:
                    logger.warning(f"User {user_id} exceeded connection limit")
                    return False

            # Add to connection pool
            success = self.connection_pool.add_connection(sid, user_id, metadata)

            if success:
                # Join user's personal room
                if user_id:
                    user_room = WebSocketRooms.user_room(user_id)
                    self.connection_pool.join_room(sid, user_room)

                # Update metrics
                self.metrics["messages_received"] += 1

                logger.info(f"WebSocket connection established: {sid}")

            return success

        except Exception as e:
            logger.error(f"Connection handling error: {e}")
            self.metrics["errors"] += 1
            return False

    async def handle_disconnection(self, sid: str):
        """Handle WebSocket disconnection with cleanup."""

        try:
            # Remove from connection pool
            self.connection_pool.remove_connection(sid)

            # Clean up message queues
            self.message_queue.queues.pop(sid, None)
            self.message_queue.priority_queues.pop(sid, None)
            self.message_queue.processing_flags.pop(sid, None)

            logger.info(f"WebSocket connection closed: {sid}")

        except Exception as e:
            logger.error(f"Disconnection handling error: {e}")
            self.metrics["errors"] += 1

    async def optimize_message_delivery(
        self,
        sio: socketio.AsyncServer,
        event: str,
        data: Any,
        room: Optional[str] = None,
        sid: Optional[str] = None,
        priority: bool = False,
    ) -> bool:
        """Optimize message delivery with queuing and compression."""

        try:
            # Prepare message
            message = {"event": event, "data": data, "timestamp": time.time()}

            # Compress large messages
            if self.enable_compression:
                message_size = len(json.dumps(data, default=str))
                if message_size > self.compression_threshold:
                    # In a real implementation, you'd compress the data here
                    message["compressed"] = True

            # Determine target connections
            target_sids = set()

            if sid:
                target_sids.add(sid)
            elif room:
                target_sids = self.connection_pool.get_room_connections(room)

            # Queue messages for delivery
            delivery_count = 0

            for target_sid in target_sids:
                if target_sid in self.connection_pool.connections:
                    success = await self.message_queue.enqueue_message(
                        target_sid, message, priority
                    )
                    if success:
                        delivery_count += 1

            # Process queues immediately for priority messages
            if priority:
                for target_sid in target_sids:
                    await self.message_queue.process_queue(target_sid, sio)

            # Update metrics
            self.metrics["messages_sent"] += delivery_count
            message_size = len(json.dumps(message, default=str))
            self.metrics["bytes_sent"] += message_size * delivery_count

            return delivery_count > 0

        except Exception as e:
            logger.error(f"Message delivery optimization error: {e}")
            self.metrics["errors"] += 1
            return False

    async def broadcast_to_room_optimized(
        self,
        sio: socketio.AsyncServer,
        room: str,
        event: str,
        data: Any,
        exclude_sid: Optional[str] = None,
    ) -> int:
        """Optimized room broadcasting."""

        try:
            # Get room connections
            room_sids = self.connection_pool.get_room_connections(room)

            if exclude_sid:
                room_sids.discard(exclude_sid)

            if not room_sids:
                return 0

            # Batch delivery for better performance
            batch_size = 50
            delivered_count = 0

            for i in range(0, len(room_sids), batch_size):
                batch_sids = list(room_sids)[i : i + batch_size]

                # Create delivery tasks
                tasks = []
                for sid in batch_sids:
                    task = self.optimize_message_delivery(sio, event, data, sid=sid)
                    tasks.append(task)

                # Execute batch
                results = await asyncio.gather(*tasks, return_exceptions=True)
                delivered_count += sum(1 for r in results if r is True)

            return delivered_count

        except Exception as e:
            logger.error(f"Room broadcast optimization error: {e}")
            self.metrics["errors"] += 1
            return 0

    async def handle_user_presence(
        self, user_id: str, status: str, sio: socketio.AsyncServer
    ):
        """Handle user presence updates with optimization."""

        try:
            # Update presence in Redis
            if self.redis_client:
                presence_key = f"{ws_config.redis_channel_prefix}presence:{user_id}"
                presence_data = {
                    "user_id": user_id,
                    "status": status,
                    "timestamp": time.time(),
                    "connections": len(
                        self.connection_pool.get_user_connections(user_id)
                    ),
                }

                await self.redis_client.setex(
                    presence_key, ws_config.presence_ttl, json.dumps(presence_data)
                )

            # Notify contacts about presence change
            contacts_room = WebSocketRooms.contacts_room(user_id)
            await self.broadcast_to_room_optimized(
                sio,
                contacts_room,
                "user_presence_update",
                {"user_id": user_id, "status": status, "timestamp": time.time()},
            )

        except Exception as e:
            logger.error(f"Presence handling error: {e}")
            self.metrics["errors"] += 1

    async def get_online_users(self, user_ids: List[str]) -> Dict[str, Dict[str, Any]]:
        """Get online status for multiple users efficiently."""

        try:
            online_users = {}

            if self.redis_client:
                # Batch get presence data from Redis
                pipe = self.redis_client.pipeline()

                for user_id in user_ids:
                    presence_key = f"{ws_config.redis_channel_prefix}presence:{user_id}"
                    pipe.get(presence_key)

                results = await pipe.execute()

                for user_id, result in zip(user_ids, results):
                    if result:
                        try:
                            presence_data = json.loads(result)
                            online_users[user_id] = presence_data
                        except json.JSONDecodeError:
                            pass
            else:
                # Fallback to connection pool
                for user_id in user_ids:
                    connections = self.connection_pool.get_user_connections(user_id)
                    if connections:
                        online_users[user_id] = {
                            "user_id": user_id,
                            "status": "online",
                            "connections": len(connections),
                            "timestamp": time.time(),
                        }

            return online_users

        except Exception as e:
            logger.error(f"Get online users error: {e}")
            return {}

    def get_performance_stats(self) -> Dict[str, Any]:
        """Get comprehensive performance statistics."""

        try:
            connection_stats = self.connection_pool.get_stats()
            queue_stats = self.message_queue.get_stats()

            # Calculate rates
            uptime = time.time() - getattr(self, "start_time", time.time())
            message_rate = self.metrics["messages_sent"] / max(uptime, 1)
            error_rate = (
                self.metrics["errors"] / max(self.metrics["messages_sent"], 1) * 100
            )

            return {
                "connections": connection_stats,
                "message_queues": queue_stats,
                "performance": {
                    "messages_sent": self.metrics["messages_sent"],
                    "messages_received": self.metrics["messages_received"],
                    "bytes_sent": self.metrics["bytes_sent"],
                    "bytes_received": self.metrics["bytes_received"],
                    "errors": self.metrics["errors"],
                    "reconnections": self.metrics["reconnections"],
                    "message_rate_per_second": f"{message_rate:.2f}",
                    "error_rate_percent": f"{error_rate:.2f}%",
                    "uptime_seconds": int(uptime),
                },
                "memory": {
                    "connection_pool_size": len(self.connection_pool.connections),
                    "message_queues_count": len(self.message_queue.queues),
                    "redis_connected": bool(self.redis_client),
                },
            }

        except Exception as e:
            logger.error(f"Performance stats error: {e}")
            return {"error": str(e)}

    async def shutdown(self):
        """Shutdown the optimization service gracefully."""

        try:
            # Cancel background tasks
            if self.cleanup_task:
                self.cleanup_task.cancel()
            if self.metrics_task:
                self.metrics_task.cancel()
            if self.queue_processor_task:
                self.queue_processor_task.cancel()

            # Wait for tasks to complete
            tasks = [
                t
                for t in [
                    self.cleanup_task,
                    self.metrics_task,
                    self.queue_processor_task,
                ]
                if t
            ]
            if tasks:
                await asyncio.gather(*tasks, return_exceptions=True)

            # Close Redis connection
            if self.redis_client:
                await self.redis_client.close()

            logger.info("WebSocket optimization service shutdown completed")

        except Exception as e:
            logger.error(f"Shutdown error: {e}")


# Global service instance
websocket_optimization_service = WebSocketOptimizationService()
