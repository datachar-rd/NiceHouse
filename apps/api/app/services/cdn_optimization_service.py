"""
CDN optimization service for static assets and media delivery.
Implements CDN configuration and optimization strategies.
"""

import asyncio
import hashlib
import logging
import mimetypes
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urlparse
from uuid import UUID

import aiohttp
import boto3
from botocore.exceptions import ClientError

from ..config import get_settings
from ..utils.exceptions import NiceHouseError

logger = logging.getLogger(__name__)
settings = get_settings()


class CDNOptimizationService:
    """Service for CDN optimization and static asset management."""

    def __init__(self):
        self.s3_client = None
        self.cloudfront_client = None
        self.cdn_base_url = settings.aws.s3_cdn_url
        self.cache_control_rules = {
            "images": "public, max-age=31536000, immutable",  # 1 year
            "videos": "public, max-age=31536000, immutable",  # 1 year
            "documents": "public, max-age=86400",  # 1 day
            "api_responses": "public, max-age=300",  # 5 minutes
            "static_assets": "public, max-age=31536000, immutable",  # 1 year
        }
        self.compression_types = {
            "text/html",
            "text/css",
            "text/javascript",
            "application/javascript",
            "application/json",
            "text/xml",
            "application/xml",
            "text/plain",
        }

    async def initialize_aws_clients(self):
        """Initialize AWS clients for S3 and CloudFront."""
        try:
            session = boto3.Session(
                aws_access_key_id=settings.aws.access_key_id,
                aws_secret_access_key=(
                    settings.aws.secret_access_key.get_secret_value()
                    if settings.aws.secret_access_key
                    else None
                ),
                region_name=settings.aws.region,
            )

            self.s3_client = session.client("s3")
            self.cloudfront_client = session.client("cloudfront")

            logger.info("AWS clients initialized for CDN optimization")

        except Exception as e:
            logger.error(f"Failed to initialize AWS clients: {e}")

    def get_optimized_url(
        self, original_url: str, transformations: Optional[Dict[str, Any]] = None
    ) -> str:
        """Get optimized CDN URL with transformations."""

        if not original_url:
            return original_url

        # If already a CDN URL, return as-is
        if self.cdn_base_url and original_url.startswith(self.cdn_base_url):
            return original_url

        # Convert S3 URL to CDN URL
        if self.cdn_base_url and "s3.amazonaws.com" in original_url:
            # Extract the path from S3 URL
            parsed = urlparse(original_url)
            path = parsed.path.lstrip("/")

            # Build CDN URL
            cdn_url = f"{self.cdn_base_url.rstrip('/')}/{path}"

            # Add transformations if provided
            if transformations:
                cdn_url = self._add_image_transformations(cdn_url, transformations)

            return cdn_url

        return original_url

    def _add_image_transformations(
        self, url: str, transformations: Dict[str, Any]
    ) -> str:
        """Add image transformation parameters to URL."""

        params = []

        # Resize transformations
        if "width" in transformations:
            params.append(f"w={transformations['width']}")

        if "height" in transformations:
            params.append(f"h={transformations['height']}")

        # Quality optimization
        if "quality" in transformations:
            params.append(f"q={transformations['quality']}")

        # Format optimization
        if "format" in transformations:
            params.append(f"f={transformations['format']}")

        # Auto optimization
        if transformations.get("auto_optimize", True):
            params.append("auto=compress,format")

        # Add parameters to URL
        if params:
            separator = "&" if "?" in url else "?"
            url += f"{separator}{'&'.join(params)}"

        return url

    def get_responsive_image_urls(
        self, original_url: str, sizes: Optional[List[Dict[str, Any]]] = None
    ) -> Dict[str, str]:
        """Get responsive image URLs for different screen sizes."""

        if not sizes:
            sizes = [
                {"name": "thumbnail", "width": 150, "height": 150, "quality": 80},
                {"name": "small", "width": 300, "height": 200, "quality": 85},
                {"name": "medium", "width": 600, "height": 400, "quality": 85},
                {"name": "large", "width": 1200, "height": 800, "quality": 90},
                {"name": "original", "quality": 95},
            ]

        responsive_urls = {}

        for size in sizes:
            transformations = {
                "quality": size.get("quality", 85),
                "auto_optimize": True,
            }

            if "width" in size:
                transformations["width"] = size["width"]

            if "height" in size:
                transformations["height"] = size["height"]

            responsive_urls[size["name"]] = self.get_optimized_url(
                original_url, transformations
            )

        return responsive_urls

    async def optimize_property_images(
        self, property_images: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """Optimize property images for CDN delivery."""

        optimized_images = []

        for image in property_images:
            try:
                # Get responsive URLs
                responsive_urls = self.get_responsive_image_urls(image["image_url"])

                # Add WebP variants for modern browsers
                webp_urls = {}
                for size_name, url in responsive_urls.items():
                    webp_urls[f"{size_name}_webp"] = self.get_optimized_url(
                        image["image_url"],
                        {
                            "width": self._get_width_for_size(size_name),
                            "height": self._get_height_for_size(size_name),
                            "format": "webp",
                            "quality": 80,
                        },
                    )

                optimized_image = {
                    **image,
                    "responsive_urls": responsive_urls,
                    "webp_urls": webp_urls,
                    "optimized_url": responsive_urls.get("medium", image["image_url"]),
                    "thumbnail_url": responsive_urls.get(
                        "thumbnail", image["image_url"]
                    ),
                }

                optimized_images.append(optimized_image)

            except Exception as e:
                logger.warning(
                    f"Failed to optimize image {image.get('id', 'unknown')}: {e}"
                )
                optimized_images.append(image)

        return optimized_images

    def _get_width_for_size(self, size_name: str) -> Optional[int]:
        """Get width for size name."""
        size_map = {"thumbnail": 150, "small": 300, "medium": 600, "large": 1200}
        return size_map.get(size_name)

    def _get_height_for_size(self, size_name: str) -> Optional[int]:
        """Get height for size name."""
        size_map = {"thumbnail": 150, "small": 200, "medium": 400, "large": 800}
        return size_map.get(size_name)

    async def preload_critical_assets(self, property_data: Dict[str, Any]) -> List[str]:
        """Generate preload hints for critical assets."""

        preload_urls = []

        try:
            # Preload primary property image
            if property_data.get("images"):
                primary_image = next(
                    (img for img in property_data["images"] if img.get("is_primary")),
                    property_data["images"][0] if property_data["images"] else None,
                )

                if primary_image:
                    # Preload medium size for above-the-fold content
                    medium_url = self.get_optimized_url(
                        primary_image["image_url"],
                        {"width": 600, "height": 400, "quality": 85},
                    )
                    preload_urls.append(medium_url)

                    # Preload WebP variant for modern browsers
                    webp_url = self.get_optimized_url(
                        primary_image["image_url"],
                        {"width": 600, "height": 400, "format": "webp", "quality": 80},
                    )
                    preload_urls.append(webp_url)

            # Preload owner avatar if available
            if property_data.get("owner", {}).get("avatar_url"):
                avatar_url = self.get_optimized_url(
                    property_data["owner"]["avatar_url"],
                    {"width": 64, "height": 64, "quality": 85},
                )
                preload_urls.append(avatar_url)

        except Exception as e:
            logger.warning(f"Failed to generate preload hints: {e}")

        return preload_urls

    def get_cache_control_header(self, content_type: str, file_path: str = "") -> str:
        """Get appropriate cache control header for content type."""

        # Determine content category
        if content_type.startswith("image/"):
            return self.cache_control_rules["images"]
        elif content_type.startswith("video/"):
            return self.cache_control_rules["videos"]
        elif content_type in ["application/pdf", "application/msword"]:
            return self.cache_control_rules["documents"]
        elif content_type in self.compression_types:
            if "api" in file_path or "json" in file_path:
                return self.cache_control_rules["api_responses"]
            else:
                return self.cache_control_rules["static_assets"]
        else:
            return "public, max-age=3600"  # Default 1 hour

    async def invalidate_cdn_cache(self, paths: List[str]) -> Dict[str, Any]:
        """Invalidate CDN cache for specific paths."""

        if not self.cloudfront_client:
            logger.warning("CloudFront client not initialized")
            return {"success": False, "error": "CloudFront client not available"}

        try:
            # Get CloudFront distribution ID (this would be configured)
            distribution_id = getattr(settings.aws, "cloudfront_distribution_id", None)

            if not distribution_id:
                logger.warning("CloudFront distribution ID not configured")
                return {"success": False, "error": "Distribution ID not configured"}

            # Create invalidation
            response = self.cloudfront_client.create_invalidation(
                DistributionId=distribution_id,
                InvalidationBatch={
                    "Paths": {"Quantity": len(paths), "Items": paths},
                    "CallerReference": f"invalidation-{datetime.utcnow().timestamp()}",
                },
            )

            invalidation_id = response["Invalidation"]["Id"]

            logger.info(f"CDN cache invalidation created: {invalidation_id}")

            return {"success": True, "invalidation_id": invalidation_id, "paths": paths}

        except ClientError as e:
            logger.error(f"CloudFront invalidation error: {e}")
            return {"success": False, "error": str(e)}
        except Exception as e:
            logger.error(f"CDN cache invalidation error: {e}")
            return {"success": False, "error": str(e)}

    async def optimize_s3_object_metadata(
        self, bucket: str, key: str, content_type: str
    ) -> Dict[str, Any]:
        """Optimize S3 object metadata for CDN delivery."""

        if not self.s3_client:
            return {"success": False, "error": "S3 client not available"}

        try:
            # Get current object metadata
            response = self.s3_client.head_object(Bucket=bucket, Key=key)

            # Prepare optimized metadata
            metadata = {
                "CacheControl": self.get_cache_control_header(content_type, key),
                "ContentType": content_type,
            }

            # Add compression for supported types
            if content_type in self.compression_types:
                metadata["ContentEncoding"] = "gzip"

            # Copy object with new metadata
            copy_source = {"Bucket": bucket, "Key": key}

            self.s3_client.copy_object(
                CopySource=copy_source,
                Bucket=bucket,
                Key=key,
                Metadata=metadata,
                MetadataDirective="REPLACE",
            )

            logger.info(f"Optimized S3 object metadata: {key}")

            return {"success": True, "key": key, "metadata": metadata}

        except ClientError as e:
            logger.error(f"S3 metadata optimization error: {e}")
            return {"success": False, "error": str(e)}
        except Exception as e:
            logger.error(f"S3 metadata optimization error: {e}")
            return {"success": False, "error": str(e)}

    async def generate_srcset_attribute(
        self, image_url: str, alt_text: str = ""
    ) -> Dict[str, str]:
        """Generate srcset and sizes attributes for responsive images."""

        try:
            # Generate responsive URLs
            responsive_urls = self.get_responsive_image_urls(image_url)

            # Build srcset for different pixel densities and sizes
            srcset_items = []

            # Add different sizes
            if "small" in responsive_urls:
                srcset_items.append(f"{responsive_urls['small']} 300w")

            if "medium" in responsive_urls:
                srcset_items.append(f"{responsive_urls['medium']} 600w")

            if "large" in responsive_urls:
                srcset_items.append(f"{responsive_urls['large']} 1200w")

            # Build WebP srcset
            webp_urls = {}
            for size_name, url in responsive_urls.items():
                if size_name != "original":
                    webp_urls[size_name] = self.get_optimized_url(
                        image_url,
                        {
                            "width": self._get_width_for_size(size_name),
                            "height": self._get_height_for_size(size_name),
                            "format": "webp",
                            "quality": 80,
                        },
                    )

            webp_srcset_items = []
            if "small" in webp_urls:
                webp_srcset_items.append(f"{webp_urls['small']} 300w")
            if "medium" in webp_urls:
                webp_srcset_items.append(f"{webp_urls['medium']} 600w")
            if "large" in webp_urls:
                webp_srcset_items.append(f"{webp_urls['large']} 1200w")

            return {
                "srcset": ", ".join(srcset_items),
                "webp_srcset": ", ".join(webp_srcset_items),
                "sizes": "(max-width: 300px) 300px, (max-width: 600px) 600px, 1200px",
                "src": responsive_urls.get("medium", image_url),
                "alt": alt_text,
                "loading": "lazy",
                "decoding": "async",
            }

        except Exception as e:
            logger.error(f"Failed to generate srcset: {e}")
            return {"src": image_url, "alt": alt_text, "loading": "lazy"}

    async def optimize_api_response_caching(
        self, endpoint: str, response_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Optimize API response for CDN caching."""

        try:
            # Add cache headers based on endpoint
            cache_headers = {}

            if "properties" in endpoint:
                if "search" in endpoint:
                    cache_headers["Cache-Control"] = "public, max-age=300"  # 5 minutes
                else:
                    cache_headers["Cache-Control"] = "public, max-age=600"  # 10 minutes
            elif "analytics" in endpoint:
                cache_headers["Cache-Control"] = "public, max-age=900"  # 15 minutes
            elif "tours" in endpoint:
                cache_headers["Cache-Control"] = "public, max-age=180"  # 3 minutes
            else:
                cache_headers["Cache-Control"] = "public, max-age=300"  # 5 minutes

            # Add ETag for conditional requests
            content_hash = hashlib.md5(str(response_data).encode("utf-8")).hexdigest()[
                :16
            ]
            cache_headers["ETag"] = f'"{content_hash}"'

            # Add Last-Modified if available
            if "updated_at" in response_data:
                cache_headers["Last-Modified"] = response_data["updated_at"]

            # Optimize images in response
            if "images" in response_data:
                response_data["images"] = await self.optimize_property_images(
                    response_data["images"]
                )

            # Add preload hints for critical resources
            if "properties" in endpoint and isinstance(response_data.get("data"), list):
                preload_hints = []
                for property_data in response_data["data"][:3]:  # First 3 properties
                    hints = await self.preload_critical_assets(property_data)
                    preload_hints.extend(hints)

                if preload_hints:
                    cache_headers["Link"] = ", ".join(
                        [f"<{url}>; rel=preload; as=image" for url in preload_hints[:5]]
                    )

            return {"data": response_data, "headers": cache_headers}

        except Exception as e:
            logger.error(f"API response optimization error: {e}")
            return {"data": response_data, "headers": {}}

    async def get_cdn_performance_metrics(self) -> Dict[str, Any]:
        """Get CDN performance metrics."""

        try:
            metrics = {
                "cdn_enabled": bool(self.cdn_base_url),
                "cache_rules_count": len(self.cache_control_rules),
                "compression_types_count": len(self.compression_types),
            }

            # If CloudFront is available, get distribution metrics
            if self.cloudfront_client:
                try:
                    distribution_id = getattr(
                        settings.aws, "cloudfront_distribution_id", None
                    )
                    if distribution_id:
                        # Get distribution config
                        response = self.cloudfront_client.get_distribution(
                            Id=distribution_id
                        )
                        distribution = response["Distribution"]

                        metrics["distribution_status"] = distribution["Status"]
                        metrics["distribution_domain"] = distribution["DomainName"]
                        metrics["last_modified"] = distribution[
                            "LastModifiedTime"
                        ].isoformat()

                except Exception as e:
                    logger.warning(f"Failed to get CloudFront metrics: {e}")

            return metrics

        except Exception as e:
            logger.error(f"CDN performance metrics error: {e}")
            return {"error": str(e)}


# Global service instance
cdn_service = CDNOptimizationService()
