"""Health check endpoints."""

import logging
import time
from datetime import datetime, timezone

import psutil
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from ..config import settings
from ..database import DatabaseHealthCheck, get_db
from ..schemas.common import DatabaseStatus, HealthCheck, S3Status
from ..services.s3_service import s3_service

logger = logging.getLogger(__name__)

router = APIRouter(tags=["Health"])

# Application start time for uptime calculation
_start_time = time.time()


@router.get("/health", response_model=HealthCheck, summary="Application health check")
async def health_check(db: AsyncSession = Depends(get_db)):
    """
    Comprehensive health check endpoint.

    Returns detailed status of all system components including:
    - Database connectivity and pool status
    - S3/MinIO connectivity
    - System resources (memory, CPU)
    - Application uptime
    """
    try:
        # Calculate uptime
        uptime_seconds = time.time() - _start_time

        # Check database
        db_start = time.time()
        db_healthy = await DatabaseHealthCheck.check()
        db_response_time = (time.time() - db_start) * 1000

        db_status = DatabaseStatus(
            connected=db_healthy, response_time_ms=db_response_time
        )

        # Get database pool stats if connected
        if db_healthy:
            try:
                pool_stats = await DatabaseHealthCheck.get_stats()
                db_status.pool_size = pool_stats.get("pool_size")
                db_status.checked_out = pool_stats.get("checked_out")
            except Exception as e:
                logger.warning(f"Failed to get database pool stats: {e}")

        # Redis removed

        # Check S3
        s3_status = None
        try:
            s3_start = time.time()
            s3_healthy = await s3_service.check_connection()
            s3_response_time = (time.time() - s3_start) * 1000

            s3_status = S3Status(
                connected=s3_healthy,
                bucket_accessible=s3_healthy,
                response_time_ms=s3_response_time,
            )
        except Exception as e:
            logger.warning(f"S3 health check failed: {e}")
            s3_status = S3Status(connected=False, bucket_accessible=False)

        # Get system metrics
        memory_usage_mb = None
        cpu_usage_percent = None

        try:
            process = psutil.Process()
            memory_info = process.memory_info()
            memory_usage_mb = memory_info.rss / 1024 / 1024  # Convert to MB
            cpu_usage_percent = process.cpu_percent()
        except Exception as e:
            logger.warning(f"Failed to get system metrics: {e}")

        # Determine overall status
        overall_status = "healthy"
        if not db_healthy:
            overall_status = "unhealthy"
        elif not s3_status.connected:
            overall_status = "degraded"
        # Redis removed

        return HealthCheck(
            status=overall_status,
            timestamp=datetime.now(timezone.utc),
            version=settings.version,
            environment=settings.environment,
            uptime_seconds=uptime_seconds,
            database=db_status,
            s3=s3_status,
            memory_usage_mb=memory_usage_mb,
            cpu_usage_percent=cpu_usage_percent,
        )

    except Exception as e:
        logger.error(f"Health check failed: {e}")

        # Return minimal unhealthy status
        return HealthCheck(
            status="unhealthy",
            timestamp=datetime.now(timezone.utc),
            version=settings.version,
            environment=settings.environment,
            uptime_seconds=time.time() - _start_time,
            database=DatabaseStatus(connected=False),
            s3=S3Status(connected=False, bucket_accessible=False),
        )


@router.get("/health/live", summary="Liveness probe")
async def liveness_probe():
    """
    Simple liveness probe for Kubernetes.

    Returns 200 if the application is running.
    """
    return {"status": "alive", "timestamp": datetime.now(timezone.utc)}


@router.get("/health/ready", summary="Readiness probe")
async def readiness_probe(db: AsyncSession = Depends(get_db)):
    """
    Readiness probe for Kubernetes.

    Returns 200 if the application is ready to serve traffic.
    Checks critical dependencies like database connectivity.
    """
    try:
        # Check database connection
        db_healthy = await DatabaseHealthCheck.check()

        if not db_healthy:
            from fastapi import HTTPException, status

            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Database not available",
            )

        return {
            "status": "ready",
            "timestamp": datetime.now(timezone.utc),
            "database": "connected",
        }

    except Exception as e:
        logger.error(f"Readiness probe failed: {e}")
        from fastapi import HTTPException, status

        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Application not ready",
        )


@router.get("/health/metrics", summary="Basic metrics")
async def get_metrics():
    """
    Basic application metrics.

    Returns key performance indicators and resource usage.
    """
    try:
        metrics = {
            "timestamp": datetime.now(timezone.utc),
            "uptime_seconds": time.time() - _start_time,
            "version": settings.version,
            "environment": settings.environment,
        }

        # Add system metrics if available
        try:
            process = psutil.Process()
            memory_info = process.memory_info()

            metrics.update(
                {
                    "memory": {
                        "rss_mb": memory_info.rss / 1024 / 1024,
                        "vms_mb": memory_info.vms / 1024 / 1024,
                        "percent": process.memory_percent(),
                    },
                    "cpu": {
                        "percent": process.cpu_percent(),
                        "times": process.cpu_times()._asdict(),
                    },
                    "threads": process.num_threads(),
                    "file_descriptors": (
                        process.num_fds() if hasattr(process, "num_fds") else None
                    ),
                }
            )
        except Exception as e:
            logger.warning(f"Failed to collect system metrics: {e}")
            metrics["system_metrics_error"] = str(e)

        return metrics

    except Exception as e:
        logger.error(f"Metrics collection failed: {e}")
        return {
            "error": "Failed to collect metrics",
            "timestamp": datetime.now(timezone.utc),
        }
