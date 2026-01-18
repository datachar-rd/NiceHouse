"""
NiceHouse RD API - FastAPI Backend
Main application entry point with 2025 best practices.
"""

import logging
import logging.config
import time
from contextlib import asynccontextmanager
from typing import Any, Dict

import uvicorn
from fastapi import FastAPI, HTTPException, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from .config import settings
from .database import close_database, init_database
from .routers import (
    auth_router,
    health_router,
    images_router,
    properties_router,
    users_router,
)
from .routers.admin_chat import router as admin_chat_router
from .routers.chat import router as chat_router
from .routers.geo_search import router as geo_search_router
from .routers.maps import router as maps_router
from .routers.stats import router as stats_router
from .routers.tours import router as tours_router
from .routers.verification import router as verification_router
from .security.middleware import SecurityScannerMiddleware
from .utils.exceptions import NiceHouseError

# Configure logging
LOGGING_CONFIG = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "standard": {"format": "%(asctime)s - %(name)s - %(levelname)s - %(message)s"}
    },
    "handlers": {
        "default": {
            "level": settings.log_level,
            "formatter": "standard",
            "class": "logging.StreamHandler",
            "stream": "ext://sys.stdout",
        }
    },
    "root": {"level": settings.log_level, "handlers": ["default"]},
    "loggers": {
        "uvicorn": {"propagate": True},
        "uvicorn.access": {"propagate": True},
        "uvicorn.error": {"propagate": True},
        "sqlalchemy.engine": {"level": "WARNING" if not settings.debug else "INFO"},
        "boto3": {"level": "WARNING"},
        "botocore": {"level": "WARNING"},
    },
}

logging.config.dictConfig(LOGGING_CONFIG)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifespan manager.

    Handles startup and shutdown events with proper resource management.
    """
    # Startup
    logger.info("🚀 Starting NiceHouse RD API...")
    logger.info(f"Environment: {settings.environment}")
    logger.info(f"Debug mode: {settings.debug}")

    try:
        # Initialize database
        await init_database()
        logger.info("✅ Database initialized")

        # Initialize infrastructure services
        from .infrastructure_init import initialize_infrastructure

        infrastructure_results = await initialize_infrastructure()

        if infrastructure_results["elasticsearch"]:
            logger.info("✅ ElasticSearch initialized")
        else:
            logger.warning(
                "⚠️ ElasticSearch initialization failed - using database analytics"
            )

        # Redis and WebSocket Redis removed - using in-memory alternatives

        logger.info("🎉 NiceHouse RD API started successfully")

    except Exception as e:
        logger.error(f"❌ Failed to start application: {e}")
        raise

    yield

    # Shutdown
    logger.info("🛑 Shutting down NiceHouse RD API...")

    try:
        # Close database connections
        await close_database()
        logger.info("✅ Database connections closed")

        # Close infrastructure services
        from .infrastructure_init import cleanup_infrastructure

        await cleanup_infrastructure()
        logger.info("✅ Infrastructure services closed")

        # Close WebSocket Redis
        # WebSocket Redis cleanup removed

        # Auth services now use simple JWT (NextAuth) - no cleanup needed

        logger.info("👋 NiceHouse RD API shutdown complete")

    except Exception as e:
        logger.error(f"❌ Error during shutdown: {e}")


# Create FastAPI app with optimized configuration
app = FastAPI(
    title=settings.app_name,
    version=settings.version,
    description="Real estate marketplace API for Dominican Republic with advanced geospatial search",
    docs_url=settings.docs_url if not settings.is_production else None,
    redoc_url=settings.redoc_url if not settings.is_production else None,
    openapi_url=settings.openapi_url if not settings.is_production else None,
    lifespan=lifespan,
    # OpenAPI configuration
    openapi_tags=[
        {"name": "Health", "description": "Health check and monitoring endpoints"},
        {
            "name": "Authentication",
            "description": "User authentication and authorization",
        },
        {"name": "Users", "description": "User management and profiles"},
        {"name": "stats", "description": "Public platform statistics"},
        {"name": "Properties", "description": "Property listings and management"},
        {"name": "Images", "description": "Image upload and management"},
        {
            "name": "Geospatial Search",
            "description": "Advanced geospatial property search with PostGIS",
        },
        {
            "name": "Maps",
            "description": "Maps, geocoding, and routing with Amazon Location Service",
        },
        {"name": "Tours", "description": "Tour scheduling and appointment management"},
        {
            "name": "Chat",
            "description": "Real-time messaging with moderation and security",
        },
        {
            "name": "Admin Chat Moderation",
            "description": "Administrative tools for chat oversight",
        },
        {
            "name": "Notifications",
            "description": "Basic notification management and preferences",
        },
        {
            "name": "Push Notifications",
            "description": "Enhanced push notification campaigns with personalization and analytics",
        },
        {
            "name": "Contextual Notifications",
            "description": "Smart contextual notifications based on user behavior",
        },
        {
            "name": "WhatsApp",
            "description": "WhatsApp Business API integration with Dominican templates",
        },
        {
            "name": "Analytics",
            "description": "Property performance, user engagement, and market insights analytics",
        },
        {
            "name": "Investment Analytics",
            "description": "Property valuation, ROI calculations, and investment market insights using DWH data",
        },
        {
            "name": "Portfolio",
            "description": "Personal real estate portfolio tracking with investment metrics and ROI analysis",
        },
    ],
)

# Security middleware - now properly handles request body without consuming it
app.add_middleware(
    SecurityScannerMiddleware,
    enabled=True,  # Enable security scanning for all environments
)

if settings.is_production:
    app.add_middleware(
        TrustedHostMiddleware,
        allowed_hosts=["nicehouse.do", "*.nicehouse.do", "api.nicehouse.do"],
    )

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS.split(","),
    allow_credentials=settings.cors_credentials,
    allow_methods=settings.cors_methods,
    allow_headers=settings.cors_headers,
    # Performance optimizations
    max_age=86400,  # 24 hours preflight cache
)


# Request/Response middleware
@app.middleware("http")
async def request_middleware(request: Request, call_next):
    """
    Request processing middleware.

    Adds request ID, timing, and error handling.
    """
    # Generate request ID
    import uuid

    request_id = str(uuid.uuid4())[:8]

    # Add request context
    request.state.request_id = request_id
    request.state.start_time = time.time()

    # Process request
    try:
        response = await call_next(request)

        # Add response headers
        response.headers["X-Request-ID"] = request_id
        response.headers["X-API-Version"] = settings.version

        # Log request
        process_time = time.time() - request.state.start_time
        logger.info(
            f"Request completed",
            extra={
                "request_id": request_id,
                "method": request.method,
                "path": str(request.url.path),
                "status_code": response.status_code,
                "process_time": f"{process_time:.3f}s",
                "user_agent": request.headers.get("user-agent", ""),
                "client_ip": request.client.host if request.client else None,
            },
        )

        return response

    except Exception as e:
        logger.error(
            f"Request failed: {e}",
            extra={
                "request_id": request_id,
                "method": request.method,
                "path": str(request.url.path),
                "error": str(e),
            },
        )
        raise


# Exception handlers
@app.exception_handler(NiceHouseError)
async def nicehouse_error_handler(request: Request, exc: NiceHouseError):
    """Handle custom NiceHouse errors."""
    status_code = status.HTTP_400_BAD_REQUEST

    # Map specific error types to HTTP status codes
    if "NOT_FOUND" in exc.error_code:
        status_code = status.HTTP_404_NOT_FOUND
    elif "AUTHORIZATION" in exc.error_code:
        status_code = status.HTTP_403_FORBIDDEN
    elif "AUTHENTICATION" in exc.error_code:
        status_code = status.HTTP_401_UNAUTHORIZED
    elif "RATE_LIMIT" in exc.error_code:
        status_code = status.HTTP_429_TOO_MANY_REQUESTS
    elif "SERVICE_ERROR" in exc.error_code:
        status_code = status.HTTP_500_INTERNAL_SERVER_ERROR

    return JSONResponse(
        status_code=status_code,
        content={
            "success": False,
            "message": exc.message,
            "error_code": exc.error_code,
            "details": exc.details,
            "request_id": getattr(request.state, "request_id", None),
        },
    )


@app.exception_handler(RequestValidationError)
async def validation_error_handler(request: Request, exc: RequestValidationError):
    """Handle Pydantic validation errors."""
    errors = []
    for error in exc.errors():
        errors.append(
            {
                "field": ".".join(str(loc) for loc in error["loc"]),
                "message": error["msg"],
                "code": error["type"],
            }
        )

    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "success": False,
            "message": "Validation failed",
            "errors": errors,
            "request_id": getattr(request.state, "request_id", None),
        },
    )


@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    """Handle HTTP exceptions."""
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "success": False,
            "message": exc.detail,
            "request_id": getattr(request.state, "request_id", None),
        },
    )


@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    """Handle unexpected errors."""
    request_id = getattr(request.state, "request_id", None)

    logger.error(
        f"Unhandled exception: {exc}", extra={"request_id": request_id}, exc_info=True
    )

    # Don't expose internal errors in production
    if settings.is_production:
        message = "Internal server error"
    else:
        message = f"Internal server error: {str(exc)}"

    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"success": False, "message": message, "request_id": request_id},
    )


# Include routers
app.include_router(health_router)
app.include_router(auth_router, prefix=settings.api_v1_prefix)
app.include_router(users_router, prefix=settings.api_v1_prefix)
app.include_router(properties_router, prefix=settings.api_v1_prefix)
app.include_router(images_router, prefix=settings.api_v1_prefix)
app.include_router(geo_search_router, prefix=settings.api_v1_prefix)
app.include_router(maps_router, prefix=settings.api_v1_prefix)
app.include_router(tours_router, prefix=settings.api_v1_prefix)
app.include_router(chat_router, prefix=settings.api_v1_prefix)
app.include_router(admin_chat_router, prefix=settings.api_v1_prefix)
app.include_router(verification_router, prefix=settings.api_v1_prefix)
app.include_router(stats_router, prefix=settings.api_v1_prefix)

# Import and include WhatsApp router
from .routers.whatsapp import router as whatsapp_router

app.include_router(whatsapp_router, prefix=settings.api_v1_prefix)

from .routers.contextual_notifications import router as contextual_notifications_router

# Import and include notification routers
from .routers.notifications import router as notifications_router
from .routers.push_notifications import router as push_notifications_router

app.include_router(notifications_router, prefix=settings.api_v1_prefix)
app.include_router(push_notifications_router, prefix=settings.api_v1_prefix)
app.include_router(contextual_notifications_router, prefix=settings.api_v1_prefix)

# Import and include analytics router
from .routers.analytics import router as analytics_router

app.include_router(analytics_router, prefix=settings.api_v1_prefix)

# Import and include investment analytics router
from .routers.investment_analytics import router as investment_analytics_router

app.include_router(investment_analytics_router, prefix=settings.api_v1_prefix)

# Import and include portfolio router
from .routers.portfolio import router as portfolio_router

app.include_router(portfolio_router, prefix=settings.api_v1_prefix)

# Import and include performance router
from .routers.performance import router as performance_router

app.include_router(performance_router, prefix=settings.api_v1_prefix)

# Import and include exchange rate router
from .routers.exchange_rate import router as exchange_rate_router

app.include_router(exchange_rate_router, prefix=settings.api_v1_prefix)

# Import and mount WebSocket app
from .websocket import websocket_app

# Mount WebSocket app
app.mount("/ws", websocket_app)


# Root endpoint
@app.get("/", include_in_schema=False)
async def root():
    """API root endpoint."""
    return {
        "name": settings.app_name,
        "version": settings.version,
        "environment": settings.environment,
        "status": "operational",
        "features": [
            "Property listings and management",
            "User authentication with AWS Cognito",
            "Advanced geospatial search with PostGIS",
            "Dominican Republic geographic data",
            "Distance calculations and routing",
            "Points of Interest (POI) integration",
            "Image upload and management",
        ],
        "docs_url": f"{settings.api_v1_prefix}/docs" if settings.docs_url else None,
        "health_check": "/health",
        "geo_search": f"{settings.api_v1_prefix}/geo",
    }


# Development server
if __name__ == "__main__":
    uvicorn.run(
        "app.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.reload and settings.is_development,
        log_config=None,  # We handle logging ourselves
        access_log=False,  # We log requests in middleware
        # Performance optimizations
        loop="uvloop" if not settings.debug else "asyncio",
        http="httptools" if not settings.debug else "h11",
        # Workers for production (not used in development)
        workers=1,
    )
