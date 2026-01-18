"""Background tasks for image processing and other async operations."""

import asyncio
import logging
from datetime import datetime, timedelta
from typing import Any, Dict, Optional
from uuid import UUID

from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from .celery_app import celery_app
from .config import get_settings
from .models.image import Image, ImageStatus
from .services.image_service import image_service
from .services.s3_service import s3_service

logger = logging.getLogger(__name__)
settings = get_settings()

# Additional task routes for existing image processing tasks
celery_app.conf.task_routes.update(
    {
        "app.background_tasks.process_image_variants": {"queue": "image_processing"},
        "app.background_tasks.cleanup_temp_files": {"queue": "maintenance"},
        "app.background_tasks.generate_image_thumbnails": {"queue": "image_processing"},
    }
)


# Database setup for background tasks
async def get_async_db():
    """Get async database session for background tasks."""
    engine = create_async_engine(
        settings.DATABASE_URL,
        pool_size=5,
        max_overflow=10,
        pool_pre_ping=True,
        echo=settings.DEBUG,
    )

    session_factory = async_sessionmaker(bind=engine, expire_on_commit=False)

    async with session_factory() as session:
        try:
            yield session
        finally:
            await session.close()


# Image processing tasks
@celery_app.task(
    bind=True, name="process_image_variants", max_retries=3, default_retry_delay=60
)
def process_image_variants(self, image_id: str, file_data_key: str):
    """
    Process image variants in background.

    Args:
        image_id: Image ID to process
        file_data_key: S3 key for original file data
    """
    try:
        # Run async task
        return asyncio.run(_process_image_variants_async(UUID(image_id), file_data_key))
    except Exception as exc:
        logger.error(f"Failed to process image variants for {image_id}: {exc}")
        raise self.retry(exc=exc)


async def _process_image_variants_async(
    image_id: UUID, file_data_key: str
) -> Dict[str, Any]:
    """Async helper for processing image variants."""
    async for db in get_async_db():
        try:
            # Get image record
            image = await image_service.get_image(db, image_id, include_variants=False)
            if not image:
                logger.error(f"Image {image_id} not found")
                return {"success": False, "error": "Image not found"}

            # Download original file data
            file_data = s3_service.download_file(image.storage_bucket, file_data_key)

            # Process variants
            await image_service._process_variants_sync(db, image, file_data)

            logger.info(f"Successfully processed variants for image {image_id}")
            return {"success": True, "image_id": str(image_id)}

        except Exception as e:
            # Update image status to failed
            if image:
                image.status = ImageStatus.FAILED
                image.processing_error = str(e)
                await db.commit()

            logger.error(f"Failed to process variants for image {image_id}: {e}")
            raise


@celery_app.task(name="generate_image_thumbnails")
def generate_image_thumbnails(image_ids: list[str]):
    """
    Generate thumbnails for multiple images.

    Args:
        image_ids: List of image IDs to process
    """
    try:
        return asyncio.run(_generate_thumbnails_async([UUID(id) for id in image_ids]))
    except Exception as exc:
        logger.error(f"Failed to generate thumbnails: {exc}")
        raise


async def _generate_thumbnails_async(image_ids: list[UUID]) -> Dict[str, Any]:
    """Async helper for generating thumbnails."""
    async for db in get_async_db():
        results = {"success": 0, "failed": 0, "errors": []}

        for image_id in image_ids:
            try:
                success = await image_service.reprocess_image(db, image_id)
                if success:
                    results["success"] += 1
                else:
                    results["failed"] += 1
                    results["errors"].append(f"Image {image_id} not found")

            except Exception as e:
                results["failed"] += 1
                results["errors"].append(f"Image {image_id}: {str(e)}")
                logger.error(f"Failed to generate thumbnail for {image_id}: {e}")

        logger.info(f"Thumbnail generation completed: {results}")
        return results


# Maintenance tasks
@celery_app.task(name="cleanup_temp_files")
def cleanup_temp_files():
    """Clean up temporary files and failed uploads."""
    try:
        return asyncio.run(_cleanup_temp_files_async())
    except Exception as exc:
        logger.error(f"Failed to cleanup temp files: {exc}")
        raise


async def _cleanup_temp_files_async() -> Dict[str, Any]:
    """Async helper for cleaning up temporary files."""
    results = {"deleted_files": 0, "deleted_images": 0, "errors": []}

    try:
        # Clean up temp bucket files older than 24 hours
        temp_files = s3_service.list_files(
            bucket=settings.aws.s3_bucket_temp, limit=1000
        )

        cutoff_time = datetime.utcnow() - timedelta(hours=24)

        for file_info in temp_files:
            if file_info["last_modified"] < cutoff_time:
                try:
                    s3_service.delete_file(
                        settings.aws.s3_bucket_temp, file_info["key"]
                    )
                    results["deleted_files"] += 1
                except Exception as e:
                    results["errors"].append(
                        f"Failed to delete {file_info['key']}: {str(e)}"
                    )

        # Clean up failed image records older than 7 days
        async for db in get_async_db():
            from sqlalchemy import select

            cutoff_time_db = datetime.utcnow() - timedelta(days=7)

            query = select(Image).where(
                Image.status == ImageStatus.FAILED,
                Image.created_at < cutoff_time_db,
                Image.is_deleted == False,
            )

            result = await db.execute(query)
            failed_images = result.scalars().all()

            for image in failed_images:
                try:
                    await image_service.delete_image(db, image.id, hard_delete=True)
                    results["deleted_images"] += 1
                except Exception as e:
                    results["errors"].append(
                        f"Failed to delete image {image.id}: {str(e)}"
                    )

        logger.info(f"Cleanup completed: {results}")
        return results

    except Exception as e:
        results["errors"].append(f"Cleanup failed: {str(e)}")
        logger.error(f"Cleanup task failed: {e}")
        return results


@celery_app.task(name="optimize_image_storage")
def optimize_image_storage():
    """Optimize image storage by removing unused variants."""
    try:
        return asyncio.run(_optimize_image_storage_async())
    except Exception as exc:
        logger.error(f"Failed to optimize image storage: {exc}")
        raise


async def _optimize_image_storage_async() -> Dict[str, Any]:
    """Async helper for optimizing image storage."""
    results = {"optimized_images": 0, "saved_bytes": 0, "errors": []}

    async for db in get_async_db():
        try:
            from sqlalchemy import select

            # Find images with low usage that have many variants
            query = select(Image).where(
                Image.usage_count < 5,  # Low usage
                Image.download_count < 10,  # Low downloads
                Image.status == ImageStatus.READY,
                Image.is_deleted == False,
            )

            result = await db.execute(query)
            low_usage_images = result.scalars().all()

            for image in low_usage_images:
                try:
                    # Keep only essential variants (thumbnail and one web format)
                    variants_to_keep = []
                    variants_to_delete = []

                    for variant in image.variants:
                        if variant.size.value == "thumbnail":
                            variants_to_keep.append(variant)
                        elif (
                            variant.format.value == "webp"
                            and len(
                                [
                                    v
                                    for v in variants_to_keep
                                    if v.format.value == "webp"
                                ]
                            )
                            == 0
                        ):
                            variants_to_keep.append(variant)
                        else:
                            variants_to_delete.append(variant)

                    # Delete unnecessary variants
                    deleted_bytes = 0
                    for variant in variants_to_delete:
                        try:
                            s3_service.delete_file(
                                variant.storage_bucket, variant.storage_key
                            )
                            deleted_bytes += variant.file_size
                            await db.delete(variant)
                        except Exception as e:
                            results["errors"].append(
                                f"Failed to delete variant {variant.id}: {str(e)}"
                            )

                    if deleted_bytes > 0:
                        results["optimized_images"] += 1
                        results["saved_bytes"] += deleted_bytes
                        await db.commit()

                except Exception as e:
                    results["errors"].append(
                        f"Failed to optimize image {image.id}: {str(e)}"
                    )

            logger.info(f"Storage optimization completed: {results}")
            return results

        except Exception as e:
            results["errors"].append(f"Storage optimization failed: {str(e)}")
            logger.error(f"Storage optimization task failed: {e}")
            return results


@celery_app.task(name="update_image_stats")
def update_image_stats():
    """Update image statistics and metrics."""
    try:
        return asyncio.run(_update_image_stats_async())
    except Exception as exc:
        logger.error(f"Failed to update image stats: {exc}")
        raise


async def _update_image_stats_async() -> Dict[str, Any]:
    """Async helper for updating image statistics."""
    stats = {
        "total_images": 0,
        "total_size": 0,
        "by_category": {},
        "by_status": {},
        "processing_queue": 0,
    }

    async for db in get_async_db():
        try:
            from sqlalchemy import func, select

            # Count total images
            total_query = select(func.count(Image.id)).where(Image.is_deleted == False)
            result = await db.execute(total_query)
            stats["total_images"] = result.scalar() or 0

            # Calculate total size
            size_query = select(func.sum(Image.file_size)).where(
                Image.is_deleted == False
            )
            result = await db.execute(size_query)
            stats["total_size"] = result.scalar() or 0

            # Count by category
            category_query = (
                select(Image.category, func.count(Image.id))
                .where(Image.is_deleted == False)
                .group_by(Image.category)
            )

            result = await db.execute(category_query)
            for category, count in result.all():
                stats["by_category"][category.value] = count

            # Count by status
            status_query = (
                select(Image.status, func.count(Image.id))
                .where(Image.is_deleted == False)
                .group_by(Image.status)
            )

            result = await db.execute(status_query)
            for status, count in result.all():
                stats["by_status"][status.value] = count

            # Calculate processing queue
            stats["processing_queue"] = stats["by_status"].get("uploading", 0) + stats[
                "by_status"
            ].get("processing", 0)

            logger.info(f"Image stats updated: {stats}")

            # Redis removed; skip caching image stats

            return stats

        except Exception as e:
            logger.error(f"Failed to update image stats: {e}")
            raise


# Periodic tasks setup
@celery_app.on_after_configure.connect
def setup_periodic_tasks(sender, **kwargs):
    """Set up periodic tasks."""

    # Clean up temp files every hour
    sender.add_periodic_task(
        3600.0, cleanup_temp_files.s(), name="cleanup_temp_files_hourly"
    )  # 1 hour

    # Optimize storage daily at 2 AM
    sender.add_periodic_task(
        86400.0, optimize_image_storage.s(), name="optimize_storage_daily"
    )  # 1 day

    # Update stats every 30 minutes
    sender.add_periodic_task(
        1800.0, update_image_stats.s(), name="update_stats_periodic"
    )  # 30 minutes


# Helper functions for manual task scheduling
async def schedule_image_processing(image_id: UUID, file_data_key: str) -> str:
    """Schedule image processing task."""
    task = process_image_variants.delay(str(image_id), file_data_key)
    return task.id


async def schedule_bulk_thumbnail_generation(image_ids: list[UUID]) -> str:
    """Schedule bulk thumbnail generation."""
    task = generate_image_thumbnails.delay([str(id) for id in image_ids])
    return task.id


async def get_task_status(task_id: str) -> Dict[str, Any]:
    """Get status of a background task."""
    try:
        task = celery_app.AsyncResult(task_id)
        return {
            "task_id": task_id,
            "status": task.status,
            "result": task.result,
            "traceback": task.traceback,
        }
    except Exception as e:
        logger.error(f"Failed to get task status for {task_id}: {e}")
        return {"task_id": task_id, "status": "UNKNOWN", "error": str(e)}


# Health check for background tasks
async def health_check() -> Dict[str, Any]:
    """Check health of background task system."""
    try:
        # Check Celery connection
        inspect = celery_app.control.inspect()
        active_tasks = inspect.active()

        if active_tasks is None:
            return {"status": "unhealthy", "error": "Cannot connect to Celery workers"}

        # Redis removed; skip Redis connectivity/queue checks
        # Get worker stats
        stats = inspect.stats()
        worker_count = len(stats) if stats else 0

        # Queue lengths unavailable without Redis; report -1 as unknown
        queue_lengths = {"image_processing": -1, "maintenance": -1}

        return {
            "status": "healthy",
            "worker_count": worker_count,
            "queue_lengths": queue_lengths,
            "active_tasks": len(active_tasks) if active_tasks else 0,
        }

    except Exception as e:
        logger.error(f"Background task health check failed: {e}")
        return {"status": "unhealthy", "error": str(e)}
