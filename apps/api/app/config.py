"""Application configuration using Pydantic v2 settings."""

import json
import os
from contextlib import suppress
from functools import lru_cache
from logging import getLogger
from typing import Any, Dict, List, Optional, Union

from pydantic import ConfigDict, Field, SecretStr, field_validator, validator
from pydantic_settings import BaseSettings, SettingsConfigDict

logger = getLogger(__name__)


class DatabaseSettings(BaseSettings):
    """Database configuration."""

    model_config = SettingsConfigDict(env_prefix="DB_")

    host: str = Field(default="localhost", description="Database host")
    port: int = Field(default=5432, description="Database port")
    name: str = Field(default="nicehouse", description="Database name")
    user: str = Field(default="postgres", description="Database user")
    password: SecretStr = Field(default="postgres", description="Database password")

    # Connection pool settings
    pool_size: int = Field(default=10, description="Connection pool size")
    max_overflow: int = Field(default=20, description="Max overflow connections")
    pool_timeout: int = Field(default=30, description="Pool timeout in seconds")
    pool_recycle: int = Field(default=3600, description="Pool recycle time in seconds")

    @property
    def url(self) -> str:
        """Get database URL."""
        return f"postgresql+asyncpg://{self.user}:{self.password.get_secret_value()}@{self.host}:{self.port}/{self.name}"


class RedisSettings(BaseSettings):
    """Deprecated: Redis configuration removed. Kept for backward compat only."""

    model_config = SettingsConfigDict(env_prefix="REDIS_", extra="ignore")
    enabled: bool = Field(default=False, description="Deprecated flag; Redis disabled")


class AWSSettings(BaseSettings):
    """AWS configuration."""

    model_config = SettingsConfigDict(env_prefix="AWS_")

    access_key_id: Optional[str] = Field(default=None, description="AWS Access Key ID")
    secret_access_key: Optional[SecretStr] = Field(
        default=None, description="AWS Secret Access Key"
    )
    region: str = Field(default="us-east-1", description="AWS Region")

    # S3 Settings
    s3_bucket_media: str = Field(
        default="nicehouse-media", description="S3 media bucket name"
    )
    s3_bucket_docs: str = Field(
        default="nicehouse-docs", description="S3 documents bucket name"
    )
    s3_bucket_temp: str = Field(
        default="nicehouse-temp", description="S3 temp bucket name"
    )
    s3_endpoint_url: Optional[str] = Field(
        default=None, description="S3 endpoint URL (for MinIO)"
    )
    s3_cdn_url: Optional[str] = Field(
        default=None, description="CDN URL for optimized delivery"
    )
    s3_presigned_url_expiration: int = Field(
        default=3600, description="Presigned URL expiration in seconds (uploads)"
    )
    s3_presigned_get_expiration: int = Field(
        default=86400, description="Presigned GET URL expiration in seconds (24 hours)"
    )

    # Cognito Settings
    cognito_user_pool_id: Optional[str] = Field(
        default=None, description="Cognito User Pool ID"
    )
    cognito_app_client_id: Optional[str] = Field(
        default=None, description="Cognito App Client ID"
    )
    cognito_region: str = Field(default="us-east-1", description="Cognito Region")

    # Amazon Location Service Settings
    location_map_name: str = Field(
        default="nicehouse-map", description="Location Service map name"
    )
    location_place_index: str = Field(
        default="nicehouse-places", description="Location Service place index name"
    )
    location_route_calculator: str = Field(
        default="nicehouse-routes", description="Location Service route calculator name"
    )
    location_region: str = Field(
        default="us-east-1", description="Location Service region"
    )


class SecuritySettings(BaseSettings):
    """Security configuration."""

    model_config = SettingsConfigDict(env_prefix="SECURITY_")

    secret_key: SecretStr = Field(
        default="your-secret-key-change-in-production",
        description="Secret key for JWT tokens",
    )
    algorithm: str = Field(default="HS256", description="JWT algorithm")
    access_token_expire_minutes: int = Field(
        default=30, description="Access token expiration"
    )
    refresh_token_expire_days: int = Field(
        default=7, description="Refresh token expiration"
    )

    # Rate limiting
    rate_limit_requests: int = Field(default=100, description="Requests per minute")
    rate_limit_window: int = Field(
        default=60, description="Rate limit window in seconds"
    )

    # Google OAuth
    google_web_client_id: str = Field(
        default="411267313395-q8plspuh92lk6vf4ciemlrkchlopdjk3.apps.googleusercontent.com",
        description="Google OAuth Web Client ID for token verification (Firebase project rentem-7c970)",
    )


class ImageSettings(BaseSettings):
    """Image processing configuration."""

    model_config = SettingsConfigDict(env_prefix="IMAGE_")

    # Upload limits
    max_file_size: int = Field(
        default=10 * 1024 * 1024, description="Max file size in bytes (10MB)"
    )
    max_files_per_upload: int = Field(default=20, description="Max files per upload")
    allowed_mime_types: List[str] = Field(
        default=["image/jpeg", "image/png", "image/webp", "image/heic"],
        description="Allowed image MIME types",
    )

    # Image sizes for auto-generation
    thumbnail_size: tuple[int, int] = Field(
        default=(150, 150), description="Thumbnail size (width, height)"
    )
    small_size: tuple[int, int] = Field(
        default=(300, 200), description="Small size (width, height)"
    )
    medium_size: tuple[int, int] = Field(
        default=(600, 400), description="Medium size (width, height)"
    )
    large_size: tuple[int, int] = Field(
        default=(1200, 800), description="Large size (width, height)"
    )

    # Quality settings
    jpeg_quality: int = Field(default=85, description="JPEG compression quality")
    webp_quality: int = Field(default=80, description="WebP compression quality")
    avif_quality: int = Field(default=75, description="AVIF compression quality")

    # Processing options
    enable_watermark: bool = Field(default=True, description="Enable watermarking")
    watermark_opacity: float = Field(
        default=0.7, description="Watermark opacity (0.0-1.0)"
    )
    extract_exif: bool = Field(default=True, description="Extract EXIF metadata")
    auto_orient: bool = Field(default=True, description="Auto-orient based on EXIF")

    # Background processing
    enable_async_processing: bool = Field(
        default=True, description="Enable async image processing"
    )
    processing_timeout: int = Field(
        default=300, description="Processing timeout in seconds"
    )


class Settings(BaseSettings):
    """Main application settings."""

    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", case_sensitive=False, extra="ignore"
    )

    # Basic app settings
    app_name: str = Field(default="NiceHouse RD API", description="Application name")
    version: str = Field(default="1.0.0", description="Application version")
    debug: bool = Field(default=False, description="Debug mode")
    environment: str = Field(default="development", description="Environment")

    # Server settings
    host: str = Field(default="0.0.0.0", description="Host to bind")
    port: int = Field(default=8000, description="Port to bind")
    reload: bool = Field(default=True, description="Auto-reload on changes")

    # Database URL (for direct access)
    DATABASE_URL: str = Field(
        default="postgresql+asyncpg://postgres:postgres@localhost:5432/nicehouse"
    )

    # Redis removed; keep placeholders for compatibility
    REDIS_URL: Optional[str] = Field(default=None, description="Deprecated")
    REDIS_STREAMS_URL: Optional[str] = Field(default=None, description="Deprecated")
    WEBSOCKET_REDIS_URL: Optional[str] = Field(default=None, description="Deprecated")

    # ElasticSearch removed - using database for analytics
    ELASTICSEARCH_ENABLED: bool = Field(
        default=False, description="ElasticSearch disabled"
    )

    # Celery settings (no external broker for dev by default)
    CELERY_BROKER_URL: str = Field(
        default="memory://", description="Celery broker URL (dev)"
    )
    CELERY_RESULT_BACKEND: str = Field(
        default="cache+memory://", description="Celery result backend (dev)"
    )

    # CORS settings
    CORS_ORIGINS: str = Field(
        default="http://localhost:3000,http://127.0.0.1:3000,http://localhost:5173,http://127.0.0.1:5173,http://localhost:8080,https://rentem.click,https://api.rentem.click",
        description="Comma-separated CORS origins",
    )
    cors_credentials: bool = Field(default=True, description="Allow credentials")
    cors_methods: List[str] = Field(default=["*"], description="Allowed methods")
    cors_headers: List[str] = Field(default=["*"], description="Allowed headers")

    # API settings
    api_v1_prefix: str = Field(default="/api/v1", description="API v1 prefix")

    # NextAuth.js settings
    NEXTAUTH_SECRET: str = Field(
        default="change-me-in-production",
        description="Secret key for NextAuth.js JWT signing",
    )
    docs_url: Optional[str] = Field(default="/docs", description="Docs URL")
    redoc_url: Optional[str] = Field(default="/redoc", description="ReDoc URL")
    openapi_url: Optional[str] = Field(
        default="/openapi.json", description="OpenAPI URL"
    )

    # Logging
    log_level: str = Field(default="INFO", description="Log level")
    log_format: str = Field(default="json", description="Log format (json/text)")

    # Feature flags
    enable_metrics: bool = Field(default=True, description="Enable metrics")
    enable_tracing: bool = Field(default=False, description="Enable tracing")
    DEBUG: bool = Field(
        default=False, description="Debug mode (uppercase for compatibility)"
    )

    # Component settings
    database: DatabaseSettings = Field(default_factory=DatabaseSettings)
    redis: RedisSettings = Field(default_factory=RedisSettings)
    aws: AWSSettings = Field(default_factory=AWSSettings)
    security: SecuritySettings = Field(default_factory=SecuritySettings)
    images: ImageSettings = Field(default_factory=ImageSettings)

    @field_validator("environment")
    @classmethod
    def validate_environment(cls, v: str) -> str:
        """Validate environment."""
        allowed = {"development", "staging", "production"}
        if v not in allowed:
            raise ValueError(f"Environment must be one of: {allowed}")
        return v

    @field_validator("log_level")
    @classmethod
    def validate_log_level(cls, v: str) -> str:
        """Validate log level."""
        allowed = {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}
        v_upper = v.upper()
        if v_upper not in allowed:
            raise ValueError(f"Log level must be one of: {allowed}")
        return v_upper

    @property
    def is_development(self) -> bool:
        """Check if running in development."""
        return self.environment == "development"

    @property
    def is_production(self) -> bool:
        """Check if running in production."""
        return self.environment == "production"


def _preload_db_from_secrets_manager() -> None:
    """Optionally preload DB env vars from AWS Secrets Manager.

    If environment variables indicate a secret (AWS_SECRETS_DB_ARN or AWS_SECRETS_DB_NAME),
    fetch it and export DB_* envs before building Settings(). Safe no-op if unavailable.
    """
    secret_id = os.getenv("AWS_SECRETS_DB_ARN") or os.getenv("AWS_SECRETS_DB_NAME")
    if not secret_id:
        return
    # Avoid in local/dev without AWS creds
    if os.getenv("ENVIRONMENT", "development") == "development":
        return
    try:
        import boto3  # type: ignore

        region = os.getenv("AWS_DEFAULT_REGION", "us-east-1")
        client = boto3.client("secretsmanager", region_name=region)
        resp = client.get_secret_value(SecretId=secret_id)
        secret_str = resp.get("SecretString") or (
            resp.get("SecretBinary") and resp["SecretBinary"].decode("utf-8")
        )
        if not secret_str:
            logger.warning("Secrets Manager returned empty secret for %s", secret_id)
            return
        with suppress(Exception):
            data = json.loads(secret_str)
            # Accept common keys
            host = data.get("host") or data.get("endpoint") or data.get("address")
            if host:
                os.environ.setdefault("DB_HOST", host)
            if "port" in data:
                os.environ.setdefault("DB_PORT", str(data["port"]))
            if "dbname" in data:
                os.environ.setdefault("DB_NAME", str(data["dbname"]))
            if "username" in data:
                os.environ.setdefault("DB_USER", str(data["username"]))
            if "password" in data:
                os.environ.setdefault("DB_PASSWORD", str(data["password"]))
            # Compose DATABASE_URL if not provided
            if not os.getenv("DATABASE_URL") and all(
                os.getenv(k)
                for k in ["DB_USER", "DB_PASSWORD", "DB_HOST", "DB_PORT", "DB_NAME"]
            ):
                os.environ["DATABASE_URL"] = (
                    f"postgresql+asyncpg://{os.environ['DB_USER']}:{os.environ['DB_PASSWORD']}@"
                    f"{os.environ['DB_HOST']}:{os.environ['DB_PORT']}/{os.environ['DB_NAME']}"
                )
            logger.info("Loaded DB configuration from Secrets Manager: %s", secret_id)
    except Exception as e:  # pragma: no cover - best-effort
        logger.warning("Could not load DB secrets from Secrets Manager: %s", e)


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance."""
    _preload_db_from_secrets_manager()
    return Settings()


# Global settings instance
settings = get_settings()
