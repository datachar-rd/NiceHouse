"""
CDN configuration for static assets and media optimization.
Defines CDN settings, cache rules, and optimization parameters.
"""

from enum import Enum
from typing import Dict, List, Optional

from pydantic import BaseModel, Field

from ..config import get_settings

settings = get_settings()


class ImageFormat(str, Enum):
    """Supported image formats for optimization."""

    JPEG = "jpeg"
    PNG = "png"
    WEBP = "webp"
    AVIF = "avif"
    AUTO = "auto"


class CachePolicy(str, Enum):
    """Cache policy types."""

    IMMUTABLE = "immutable"
    LONG_TERM = "long_term"
    MEDIUM_TERM = "medium_term"
    SHORT_TERM = "short_term"
    NO_CACHE = "no_cache"


class CDNConfig(BaseModel):
    """CDN configuration settings."""

    # Base URLs
    cdn_base_url: Optional[str] = Field(
        default=settings.aws.s3_cdn_url,
        description="Base CDN URL for optimized delivery",
    )
    s3_base_url: str = Field(
        default=f"https://{settings.aws.s3_bucket_media}.s3.{settings.aws.region}.amazonaws.com",
        description="S3 base URL",
    )

    # Image optimization settings
    default_quality: int = Field(
        default=85, ge=1, le=100, description="Default image quality"
    )
    webp_quality: int = Field(default=80, ge=1, le=100, description="WebP quality")
    avif_quality: int = Field(default=75, ge=1, le=100, description="AVIF quality")

    # Responsive image sizes
    image_sizes: Dict[str, Dict[str, int]] = Field(
        default_factory=lambda: {
            "thumbnail": {"width": 150, "height": 150},
            "small": {"width": 300, "height": 200},
            "medium": {"width": 600, "height": 400},
            "large": {"width": 1200, "height": 800},
            "xlarge": {"width": 1920, "height": 1280},
        }
    )

    # Cache control rules
    cache_rules: Dict[str, str] = Field(
        default_factory=lambda: {
            "images": "public, max-age=31536000, immutable",  # 1 year
            "videos": "public, max-age=31536000, immutable",  # 1 year
            "documents": "public, max-age=86400",  # 1 day
            "api_responses": "public, max-age=300",  # 5 minutes
            "static_assets": "public, max-age=31536000, immutable",  # 1 year
            "user_content": "public, max-age=604800",  # 1 week
        }
    )

    # Compression settings
    compression_enabled: bool = Field(default=True, description="Enable compression")
    compression_threshold: int = Field(
        default=1024, description="Minimum size for compression (bytes)"
    )
    compression_types: List[str] = Field(
        default_factory=lambda: [
            "text/html",
            "text/css",
            "text/javascript",
            "application/javascript",
            "application/json",
            "text/xml",
            "application/xml",
            "text/plain",
            "image/svg+xml",
        ]
    )

    # Security settings
    enable_hotlink_protection: bool = Field(
        default=True, description="Enable hotlink protection"
    )
    allowed_referrers: List[str] = Field(
        default_factory=lambda: [
            "nicehouse.do",
            "*.nicehouse.do",
            "localhost",
            "127.0.0.1",
        ]
    )

    # Performance settings
    enable_http2_push: bool = Field(
        default=True, description="Enable HTTP/2 server push"
    )
    enable_brotli: bool = Field(default=True, description="Enable Brotli compression")
    max_age_default: int = Field(default=3600, description="Default max-age in seconds")

    # Image transformation limits
    max_width: int = Field(default=2048, description="Maximum image width")
    max_height: int = Field(default=2048, description="Maximum image height")
    max_file_size: int = Field(
        default=10 * 1024 * 1024, description="Maximum file size (10MB)"
    )

    # Preload settings
    enable_preload_hints: bool = Field(default=True, description="Enable preload hints")
    max_preload_resources: int = Field(
        default=5, description="Maximum resources to preload"
    )

    # Analytics
    enable_cdn_analytics: bool = Field(default=True, description="Enable CDN analytics")
    analytics_sample_rate: float = Field(
        default=0.1, ge=0.0, le=1.0, description="Analytics sampling rate"
    )


class ImageOptimizationConfig(BaseModel):
    """Image optimization configuration."""

    # Format preferences by device/browser
    format_preferences: Dict[str, List[str]] = Field(
        default_factory=lambda: {
            "modern": ["avif", "webp", "jpeg"],
            "legacy": ["jpeg", "png"],
            "mobile": ["webp", "jpeg"],
            "desktop": ["avif", "webp", "jpeg"],
        }
    )

    # Quality settings by use case
    quality_profiles: Dict[str, int] = Field(
        default_factory=lambda: {
            "thumbnail": 75,
            "preview": 80,
            "display": 85,
            "high_quality": 90,
            "print": 95,
        }
    )

    # Optimization flags
    auto_orient: bool = Field(default=True, description="Auto-orient based on EXIF")
    strip_metadata: bool = Field(default=True, description="Strip EXIF metadata")
    progressive_jpeg: bool = Field(default=True, description="Use progressive JPEG")
    optimize_png: bool = Field(default=True, description="Optimize PNG files")

    # Watermark settings
    enable_watermark: bool = Field(default=False, description="Enable watermarking")
    watermark_opacity: float = Field(
        default=0.7, ge=0.0, le=1.0, description="Watermark opacity"
    )
    watermark_position: str = Field(
        default="bottom-right", description="Watermark position"
    )


class CDNPerformanceConfig(BaseModel):
    """CDN performance optimization configuration."""

    # Edge caching
    edge_cache_ttl: Dict[str, int] = Field(
        default_factory=lambda: {
            "images": 31536000,  # 1 year
            "videos": 31536000,  # 1 year
            "documents": 86400,  # 1 day
            "api": 300,  # 5 minutes
            "static": 31536000,  # 1 year
        }
    )

    # Origin shield settings
    enable_origin_shield: bool = Field(default=True, description="Enable origin shield")
    origin_shield_region: str = Field(
        default="us-east-1", description="Origin shield region"
    )

    # Compression settings
    gzip_compression_level: int = Field(
        default=6, ge=1, le=9, description="Gzip compression level"
    )
    brotli_compression_level: int = Field(
        default=4, ge=1, le=11, description="Brotli compression level"
    )

    # Request/response optimization
    enable_request_coalescing: bool = Field(
        default=True, description="Enable request coalescing"
    )
    enable_response_buffering: bool = Field(
        default=True, description="Enable response buffering"
    )
    max_request_size: int = Field(
        default=20 * 1024 * 1024, description="Maximum request size (20MB)"
    )

    # Geographic optimization
    geo_blocking_enabled: bool = Field(default=False, description="Enable geo-blocking")
    allowed_countries: List[str] = Field(
        default_factory=lambda: ["DO", "US", "CA"], description="Allowed countries"
    )

    # Rate limiting
    rate_limit_enabled: bool = Field(default=True, description="Enable rate limiting")
    rate_limit_requests: int = Field(
        default=1000, description="Requests per minute per IP"
    )
    rate_limit_burst: int = Field(default=100, description="Burst requests allowed")


# Global configuration instances
cdn_config = CDNConfig()
image_config = ImageOptimizationConfig()
performance_config = CDNPerformanceConfig()


def get_cdn_config() -> CDNConfig:
    """Get CDN configuration instance."""
    return cdn_config


def get_image_config() -> ImageOptimizationConfig:
    """Get image optimization configuration instance."""
    return image_config


def get_performance_config() -> CDNPerformanceConfig:
    """Get CDN performance configuration instance."""
    return performance_config


def get_cache_control_header(content_type: str, file_path: str = "") -> str:
    """Get appropriate cache control header for content type."""

    config = get_cdn_config()

    # Determine content category
    if content_type.startswith("image/"):
        return config.cache_rules["images"]
    elif content_type.startswith("video/"):
        return config.cache_rules["videos"]
    elif content_type in ["application/pdf", "application/msword"]:
        return config.cache_rules["documents"]
    elif "api" in file_path or "json" in file_path:
        return config.cache_rules["api_responses"]
    elif content_type in config.compression_types:
        return config.cache_rules["static_assets"]
    else:
        return f"public, max-age={config.max_age_default}"


def should_compress(content_type: str, content_length: int) -> bool:
    """Determine if content should be compressed."""

    config = get_cdn_config()

    return (
        config.compression_enabled
        and content_length >= config.compression_threshold
        and content_type in config.compression_types
    )


def get_optimal_image_format(user_agent: str, accept_header: str) -> str:
    """Get optimal image format based on browser capabilities."""

    config = get_image_config()

    # Check for AVIF support
    if "image/avif" in accept_header:
        return "avif"

    # Check for WebP support
    if "image/webp" in accept_header:
        return "webp"

    # Check user agent for modern browsers
    modern_browsers = ["Chrome/", "Firefox/", "Safari/", "Edge/"]
    if any(browser in user_agent for browser in modern_browsers):
        if "Chrome/" in user_agent or "Edge/" in user_agent:
            return "webp"  # Chrome and Edge support WebP
        elif "Firefox/" in user_agent:
            return "webp"  # Modern Firefox supports WebP
        elif "Safari/" in user_agent and "Version/14" in user_agent:
            return "webp"  # Safari 14+ supports WebP

    # Fallback to JPEG
    return "jpeg"


def get_responsive_breakpoints() -> Dict[str, int]:
    """Get responsive image breakpoints."""

    config = get_cdn_config()

    return {name: size["width"] for name, size in config.image_sizes.items()}


def build_srcset(base_url: str, sizes: List[str]) -> str:
    """Build srcset attribute for responsive images."""

    config = get_cdn_config()
    srcset_items = []

    for size_name in sizes:
        if size_name in config.image_sizes:
            width = config.image_sizes[size_name]["width"]
            url = f"{base_url}?w={width}&auto=compress,format"
            srcset_items.append(f"{url} {width}w")

    return ", ".join(srcset_items)


def get_preload_as_type(content_type: str) -> str:
    """Get preload 'as' attribute value for content type."""

    if content_type.startswith("image/"):
        return "image"
    elif content_type.startswith("video/"):
        return "video"
    elif content_type.startswith("audio/"):
        return "audio"
    elif content_type in ["text/css", "application/css"]:
        return "style"
    elif content_type in ["text/javascript", "application/javascript"]:
        return "script"
    elif content_type in ["application/font-woff", "application/font-woff2"]:
        return "font"
    else:
        return "fetch"
