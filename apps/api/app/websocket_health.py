"""
WebSocket server health monitoring and metrics collection.
"""

import asyncio
import json
import logging
import time
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta
from typing import Any, Dict, Optional

logger = logging.getLogger(__name__)


@dataclass
class WebSocketMetrics:
    """WebSocket server metrics."""

    # Connection metrics
    total_connections: int = 0
    active_connections: int = 0
    connections_per_second: float = 0.0
    disconnections_per_second: float = 0.0

    # Message metrics
    messages_sent: int = 0
    messages_received: int = 0
    messages_per_second: float = 0.0
    message_errors: int = 0

    # Performance metrics
    average_response_time: float = 0.0
    memory_usage_mb: float = 0.0
    cpu_usage_percent: float = 0.0

    # Error metrics
    authentication_failures: int = 0
    rate_limit_violations: int = 0
    security_violations: int = 0
    connection_errors: int = 0

    # Redis metrics
    redis_operations: int = 0
    redis_errors: int = 0
    redis_latency_ms: float = 0.0

    # Timestamp
    timestamp: str = ""

    def to_dict(self) -> Dict[str, Any]:
        """Convert metrics to dictionary."""
        return asdict(self)


class WebSocketHealthMonitor:
    """Health monitoring for WebSocket server."""

    def __init__(self, redis_client=None, metrics_interval: int = 60):
        self.redis_client = redis_client
        self.metrics_interval = metrics_interval
        self.metrics = WebSocketMetrics()
        self.previous_metrics = WebSocketMetrics()

        # Counters for rate calculations
        self.connection_counter = 0
        self.disconnection_counter = 0
        self.message_counter = 0
        self.error_counters = {
            "auth_failures": 0,
            "rate_limit_violations": 0,
            "security_violations": 0,
            "connection_errors": 0,
            "redis_errors": 0,
        }

        # Performance tracking
        self.response_times = []
        self.last_metrics_time = time.time()

        # Health status
        self.is_healthy = True
        self.health_issues = []

        # Start monitoring task
        self._monitoring_task = None
        self._start_monitoring()

    def _start_monitoring(self):
        """Start background monitoring task."""

        async def monitoring_loop():
            while True:
                try:
                    await asyncio.sleep(self.metrics_interval)
                    await self.collect_metrics()
                    await self.check_health()
                    await self.store_metrics()
                except Exception as e:
                    logger.error(f"Health monitoring error: {e}")

        self._monitoring_task = asyncio.create_task(monitoring_loop())

    async def collect_metrics(self):
        """Collect current metrics."""
        now = time.time()
        time_delta = now - self.last_metrics_time

        # Store previous metrics
        self.previous_metrics = WebSocketMetrics(**asdict(self.metrics))

        # Update connection metrics
        from app.websocket_server import active_connections, user_sessions

        self.metrics.active_connections = sum(
            len(sessions) for sessions in active_connections.values()
        )
        self.metrics.total_connections = len(user_sessions)

        # Calculate rates
        if time_delta > 0:
            self.metrics.connections_per_second = self.connection_counter / time_delta
            self.metrics.disconnections_per_second = (
                self.disconnection_counter / time_delta
            )
            self.metrics.messages_per_second = self.message_counter / time_delta

        # Calculate average response time
        if self.response_times:
            self.metrics.average_response_time = sum(self.response_times) / len(
                self.response_times
            )
            self.response_times.clear()

        # Update error metrics
        self.metrics.authentication_failures = self.error_counters["auth_failures"]
        self.metrics.rate_limit_violations = self.error_counters[
            "rate_limit_violations"
        ]
        self.metrics.security_violations = self.error_counters["security_violations"]
        self.metrics.connection_errors = self.error_counters["connection_errors"]
        self.metrics.redis_errors = self.error_counters["redis_errors"]

        # Get system metrics
        try:
            import psutil

            process = psutil.Process()
            self.metrics.memory_usage_mb = process.memory_info().rss / 1024 / 1024
            self.metrics.cpu_usage_percent = process.cpu_percent()
        except ImportError:
            logger.warning("psutil not available for system metrics")

        # Test Redis latency
        if self.redis_client:
            try:
                start_time = time.time()
                await self.redis_client.ping()
                self.metrics.redis_latency_ms = (time.time() - start_time) * 1000
            except Exception as e:
                self.error_counters["redis_errors"] += 1
                logger.error(f"Redis health check failed: {e}")

        # Update timestamp
        self.metrics.timestamp = datetime.utcnow().isoformat()

        # Reset counters
        self.connection_counter = 0
        self.disconnection_counter = 0
        self.message_counter = 0
        self.last_metrics_time = now

    async def check_health(self):
        """Check overall health status."""
        self.health_issues.clear()
        self.is_healthy = True

        # Check connection limits
        if self.metrics.active_connections > 8000:  # 80% of max
            self.health_issues.append("High connection count")
            self.is_healthy = False

        # Check error rates
        if self.metrics.rate_limit_violations > 100:
            self.health_issues.append("High rate limit violations")
            self.is_healthy = False

        if self.metrics.authentication_failures > 50:
            self.health_issues.append("High authentication failures")
            self.is_healthy = False

        if self.metrics.security_violations > 10:
            self.health_issues.append("Security violations detected")
            self.is_healthy = False

        # Check performance
        if self.metrics.average_response_time > 1000:  # 1 second
            self.health_issues.append("High response time")
            self.is_healthy = False

        if self.metrics.memory_usage_mb > 1000:  # 1GB
            self.health_issues.append("High memory usage")
            self.is_healthy = False

        if self.metrics.cpu_usage_percent > 80:
            self.health_issues.append("High CPU usage")
            self.is_healthy = False

        # Check Redis
        if self.metrics.redis_latency_ms > 100:  # 100ms
            self.health_issues.append("High Redis latency")
            self.is_healthy = False

        if self.metrics.redis_errors > 5:
            self.health_issues.append("Redis connection issues")
            self.is_healthy = False

    async def store_metrics(self):
        """Store metrics in Redis."""
        if not self.redis_client:
            return

        try:
            # Store current metrics
            await self.redis_client.hset(
                "websocket_metrics", "current", json.dumps(self.metrics.to_dict())
            )

            # Store historical metrics (keep last 24 hours)
            timestamp_key = f"metrics:{int(time.time())}"
            await self.redis_client.setex(
                timestamp_key, 86400, json.dumps(self.metrics.to_dict())
            )  # 24 hours

            # Store health status
            health_data = {
                "is_healthy": self.is_healthy,
                "issues": self.health_issues,
                "timestamp": self.metrics.timestamp,
            }
            await self.redis_client.hset(
                "websocket_health", "status", json.dumps(health_data)
            )

        except Exception as e:
            logger.error(f"Failed to store metrics: {e}")

    def record_connection(self):
        """Record a new connection."""
        self.connection_counter += 1

    def record_disconnection(self):
        """Record a disconnection."""
        self.disconnection_counter += 1

    def record_message(self):
        """Record a message."""
        self.message_counter += 1
        self.metrics.messages_sent += 1

    def record_response_time(self, response_time: float):
        """Record response time."""
        self.response_times.append(response_time)

    def record_error(self, error_type: str):
        """Record an error."""
        if error_type in self.error_counters:
            self.error_counters[error_type] += 1

    async def get_health_status(self) -> Dict[str, Any]:
        """Get current health status."""
        return {
            "is_healthy": self.is_healthy,
            "issues": self.health_issues,
            "metrics": self.metrics.to_dict(),
            "timestamp": datetime.utcnow().isoformat(),
        }

    async def get_metrics_history(self, hours: int = 24) -> Dict[str, Any]:
        """Get metrics history."""
        if not self.redis_client:
            return {}

        try:
            end_time = int(time.time())
            start_time = end_time - (hours * 3600)

            history = {}
            for timestamp in range(start_time, end_time, 300):  # Every 5 minutes
                key = f"metrics:{timestamp}"
                data = await self.redis_client.get(key)
                if data:
                    history[str(timestamp)] = json.loads(data)

            return history

        except Exception as e:
            logger.error(f"Failed to get metrics history: {e}")
            return {}

    async def stop(self):
        """Stop the health monitor."""
        if self._monitoring_task:
            self._monitoring_task.cancel()
            try:
                await self._monitoring_task
            except asyncio.CancelledError:
                pass


# Global health monitor instance
health_monitor: Optional[WebSocketHealthMonitor] = None


def get_health_monitor() -> Optional[WebSocketHealthMonitor]:
    """Get health monitor instance."""
    return health_monitor


def initialize_health_monitor(redis_client=None, metrics_interval: int = 60):
    """Initialize health monitor."""
    global health_monitor
    health_monitor = WebSocketHealthMonitor(redis_client, metrics_interval)
    return health_monitor
