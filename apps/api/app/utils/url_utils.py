"""URL generation utilities for S3 objects."""

import logging
from typing import Optional

logger = logging.getLogger(__name__)


def generate_presigned_download_url(
    bucket: str, key: str, expiration: int = None
) -> str:
    """
    Generate a presigned URL for downloading an S3 object.

    This function is designed to be called from Pydantic validators
    without causing circular imports.

    Args:
        bucket: S3 bucket name
        key: S3 object key
        expiration: URL expiration in seconds (defaults to config value)

    Returns:
        Presigned URL for downloading the object
    """
    # Lazy import to avoid circular dependencies
    from ..config import settings
    from ..services.s3_service import s3_service

    # If CDN is configured, use it directly
    if settings.aws.s3_cdn_url:
        return f"{settings.aws.s3_cdn_url}/{key}"

    # For MinIO in development, return direct URL
    if settings.aws.s3_endpoint_url:
        return f"{settings.aws.s3_endpoint_url}/{bucket}/{key}"

    # Production: generate presigned GET URL
    try:
        return s3_service.generate_presigned_url(
            bucket=bucket,
            key=key,
            method="GET",
            expiration=expiration or settings.aws.s3_presigned_get_expiration,
        )
    except Exception as e:
        logger.error(f"Failed to generate presigned URL for {bucket}/{key}: {e}")
        # Fallback to direct URL (will likely fail with 403, but better than crashing)
        return f"https://{bucket}.s3.amazonaws.com/{key}"
