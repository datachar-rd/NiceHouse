"""
Performance optimization endpoints for monitoring and management.
Provides endpoints for performance metrics, cache management, and optimization controls.
"""

import logging
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional
from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query
from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession

from ..auth.dependencies import get_admin_user, get_current_user
from ..database import get_db
from ..models.user import User
from ..schemas.common import SuccessResponse
from ..services.cdn_optimization_service import cdn_service
from ..services.performance_optimization_service import performance_service
from ..services.websocket_optimization_service import websocket_optimization_service
from ..utils.exceptions import NiceHouseError

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/performance", tags=["Performance"])


@router.get("/metrics", response_model=Dict[str, Any])
async def get_performance_metrics(
    db: AsyncSession = Depends(get_db), current_user: User = Depends(get_admin_user)
):
    """Get comprehensive performance metrics."""

    try:
        # Initialize services if needed
        if not performance_service.redis_client:
            await performance_service.initialize_redis()

        if not cdn_service.s3_client:
            await cdn_service.initialize_aws_clients()

        # Collect metrics from all services
        db_metrics = await performance_service.get_performance_metrics(db)
        cdn_metrics = await cdn_service.get_cdn_performance_metrics()
        websocket_metrics = websocket_optimization_service.get_performance_stats()

        return {
            "timestamp": datetime.utcnow().isoformat(),
            "database": db_metrics,
            "cdn": cdn_metrics,
            "websocket": websocket_metrics,
            "system": {
                "services_initialized": {
                    "performance_service": bool(performance_service.redis_client),
                    "cdn_service": bool(cdn_service.s3_client),
                    "websocket_service": True,
                }
            },
        }

    except Exception as e:
        logger.error(f"Performance metrics error: {e}")
        raise HTTPException(
            status_code=500, detail=f"Failed to get performance metrics: {e}"
        )


@router.post("/cache/warm-up", response_model=SuccessResponse)
async def warm_up_caches(
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_admin_user),
):
    """Warm up application caches."""

    try:
        # Initialize performance service if needed
        if not performance_service.redis_client:
            await performance_service.initialize_redis()

        # Run cache warm-up in background
        background_tasks.add_task(performance_service.warm_up_caches, db)

        return SuccessResponse(
            message="Cache warm-up initiated", data={"status": "started"}
        )

    except Exception as e:
        logger.error(f"Cache warm-up error: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to warm up caches: {e}")


@router.delete("/cache/invalidate", response_model=SuccessResponse)
async def invalidate_cache(
    pattern: str = Query(..., description="Cache pattern to invalidate"),
    current_user: User = Depends(get_admin_user),
):
    """Invalidate cache entries matching pattern."""

    try:
        if not performance_service.redis_client:
            await performance_service.initialize_redis()

        await performance_service._invalidate_cache_pattern(pattern)

        return SuccessResponse(
            message=f"Cache invalidated for pattern: {pattern}",
            data={"pattern": pattern},
        )

    except Exception as e:
        logger.error(f"Cache invalidation error: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to invalidate cache: {e}")


@router.post("/database/optimize", response_model=SuccessResponse)
async def optimize_database(
    background_tasks: BackgroundTasks,
    create_indexes: bool = Query(True, description="Create performance indexes"),
    cleanup_data: bool = Query(False, description="Clean up expired data"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_admin_user),
):
    """Optimize database performance."""

    try:
        optimization_tasks = []

        if create_indexes:
            optimization_tasks.append(
                ("create_indexes", performance_service.create_performance_indexes, db)
            )

        if cleanup_data:
            optimization_tasks.append(
                ("cleanup_data", performance_service.cleanup_expired_data, db)
            )

        # Run optimization tasks in background
        for task_name, task_func, *args in optimization_tasks:
            background_tasks.add_task(task_func, *args)

        return SuccessResponse(
            message="Database optimization initiated",
            data={
                "tasks": [task[0] for task in optimization_tasks],
                "status": "started",
            },
        )

    except Exception as e:
        logger.error(f"Database optimization error: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to optimize database: {e}")


@router.get("/search/optimized")
async def optimized_property_search(
    property_type: Optional[str] = None,
    min_price: Optional[float] = None,
    max_price: Optional[float] = None,
    bedrooms: Optional[int] = None,
    province: Optional[str] = None,
    city: Optional[str] = None,
    near_lat: Optional[float] = None,
    near_lng: Optional[float] = None,
    radius_km: Optional[float] = None,
    sort_by: str = Query("created_at", description="Sort field"),
    sort_order: str = Query("desc", description="Sort order (asc/desc)"),
    limit: int = Query(20, ge=1, le=100, description="Number of results"),
    offset: int = Query(0, ge=0, description="Offset for pagination"),
    db: AsyncSession = Depends(get_db),
):
    """Optimized property search with caching."""

    try:
        # Initialize performance service if needed
        if not performance_service.redis_client:
            await performance_service.initialize_redis()

        # Build filters
        filters = {
            k: v
            for k, v in {
                "property_type": property_type,
                "min_price": min_price,
                "max_price": max_price,
                "bedrooms": bedrooms,
                "province": province,
                "city": city,
                "near_lat": near_lat,
                "near_lng": near_lng,
                "radius_km": radius_km,
                "sort_by": sort_by,
                "sort_order": sort_order,
            }.items()
            if v is not None
        }

        # Execute optimized search
        properties, total = await performance_service.get_optimized_property_search(
            db, filters, limit, offset
        )

        # Optimize images for CDN delivery
        for property_data in properties:
            if property_data.get("images"):
                property_data["images"] = await cdn_service.optimize_property_images(
                    property_data["images"]
                )

        return {
            "data": properties,
            "pagination": {
                "total": total,
                "limit": limit,
                "offset": offset,
                "pages": (total + limit - 1) // limit,
            },
            "performance": {"cached": True, "optimized": True},
        }

    except Exception as e:
        logger.error(f"Optimized search error: {e}")
        raise HTTPException(status_code=500, detail=f"Search failed: {e}")


@router.get("/properties/{property_id}/optimized")
async def get_optimized_property_details(
    property_id: UUID, db: AsyncSession = Depends(get_db)
):
    """Get property details with optimization."""

    try:
        # Initialize services if needed
        if not performance_service.redis_client:
            await performance_service.initialize_redis()

        if not cdn_service.s3_client:
            await cdn_service.initialize_aws_clients()

        # Get optimized property details
        property_data = await performance_service.get_optimized_property_details(
            db, property_id
        )

        if not property_data:
            raise HTTPException(status_code=404, detail="Property not found")

        # Optimize images for CDN delivery
        if property_data.get("images"):
            property_data["images"] = await cdn_service.optimize_property_images(
                property_data["images"]
            )

        # Generate preload hints
        preload_hints = await cdn_service.preload_critical_assets(property_data)

        # Optimize API response for caching
        optimized_response = await cdn_service.optimize_api_response_caching(
            f"properties/{property_id}", property_data
        )

        response_data = {
            **optimized_response["data"],
            "performance": {
                "cached": True,
                "optimized": True,
                "preload_hints": preload_hints,
            },
        }

        # Return with cache headers
        return JSONResponse(
            content=response_data, headers=optimized_response.get("headers", {})
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Optimized property details error: {e}")
        raise HTTPException(
            status_code=500, detail=f"Failed to get property details: {e}"
        )


@router.get("/users/{user_id}/conversations/optimized")
async def get_optimized_user_conversations(
    user_id: UUID,
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get user conversations with optimization."""

    try:
        # Check authorization
        if current_user.id != user_id and not current_user.is_admin:
            raise HTTPException(status_code=403, detail="Access denied")

        # Initialize performance service if needed
        if not performance_service.redis_client:
            await performance_service.initialize_redis()

        # Get optimized conversations
        conversations = await performance_service.get_optimized_user_conversations(
            db, user_id, limit, offset
        )

        return {
            "data": conversations,
            "pagination": {
                "limit": limit,
                "offset": offset,
                "count": len(conversations),
            },
            "performance": {"cached": True, "optimized": True},
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Optimized conversations error: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get conversations: {e}")


@router.post("/batch/analytics", response_model=SuccessResponse)
async def batch_process_analytics(
    events: List[Dict[str, Any]],
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_admin_user),
):
    """Batch process analytics events."""

    try:
        # Validate events
        if len(events) > 1000:
            raise HTTPException(status_code=400, detail="Too many events (max 1000)")

        # Process in background
        background_tasks.add_task(
            performance_service.batch_process_analytics_events, db, events
        )

        return SuccessResponse(
            message=f"Batch processing {len(events)} analytics events",
            data={"event_count": len(events), "status": "started"},
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Batch analytics processing error: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to process analytics: {e}")


@router.post("/cdn/invalidate", response_model=SuccessResponse)
async def invalidate_cdn_cache(
    paths: List[str], current_user: User = Depends(get_admin_user)
):
    """Invalidate CDN cache for specific paths."""

    try:
        if not cdn_service.cloudfront_client:
            await cdn_service.initialize_aws_clients()

        result = await cdn_service.invalidate_cdn_cache(paths)

        if result["success"]:
            return SuccessResponse(
                message="CDN cache invalidation initiated", data=result
            )
        else:
            raise HTTPException(
                status_code=500, detail=result.get("error", "Unknown error")
            )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"CDN invalidation error: {e}")
        raise HTTPException(
            status_code=500, detail=f"Failed to invalidate CDN cache: {e}"
        )


@router.get("/websocket/stats")
async def get_websocket_stats(current_user: User = Depends(get_admin_user)):
    """Get WebSocket performance statistics."""

    try:
        stats = websocket_optimization_service.get_performance_stats()

        return {"timestamp": datetime.utcnow().isoformat(), "websocket_stats": stats}

    except Exception as e:
        logger.error(f"WebSocket stats error: {e}")
        raise HTTPException(
            status_code=500, detail=f"Failed to get WebSocket stats: {e}"
        )


@router.post("/websocket/optimize", response_model=SuccessResponse)
async def optimize_websocket_connections(
    cleanup_inactive: bool = Query(True, description="Clean up inactive connections"),
    current_user: User = Depends(get_admin_user),
):
    """Optimize WebSocket connections."""

    try:
        optimization_results = {}

        if cleanup_inactive:
            # Clean up inactive connections
            inactive_count = len(
                websocket_optimization_service.connection_pool.cleanup_inactive_connections()
            )
            optimization_results["inactive_connections_cleaned"] = inactive_count

        # Clean up message queues
        websocket_optimization_service.message_queue.cleanup_empty_queues()
        optimization_results["message_queues_cleaned"] = True

        return SuccessResponse(
            message="WebSocket optimization completed", data=optimization_results
        )

    except Exception as e:
        logger.error(f"WebSocket optimization error: {e}")
        raise HTTPException(
            status_code=500, detail=f"Failed to optimize WebSocket: {e}"
        )


@router.get("/health")
async def performance_health_check():
    """Health check for performance optimization services."""

    try:
        health_status = {
            "timestamp": datetime.utcnow().isoformat(),
            "services": {
                "performance_service": {
                    "status": (
                        "healthy" if performance_service.redis_client else "degraded"
                    ),
                    "redis_connected": bool(performance_service.redis_client),
                },
                "cdn_service": {
                    "status": "healthy" if cdn_service.s3_client else "degraded",
                    "aws_connected": bool(cdn_service.s3_client),
                },
                "websocket_service": {
                    "status": "healthy",
                    "active_connections": websocket_optimization_service.connection_pool.connection_count,
                },
            },
        }

        # Overall health
        all_healthy = all(
            service["status"] == "healthy"
            for service in health_status["services"].values()
        )

        health_status["overall_status"] = "healthy" if all_healthy else "degraded"

        return health_status

    except Exception as e:
        logger.error(f"Health check error: {e}")
        return {
            "timestamp": datetime.utcnow().isoformat(),
            "overall_status": "unhealthy",
            "error": str(e),
        }
