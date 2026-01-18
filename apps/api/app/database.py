"""Database configuration and session management."""

import logging
from contextlib import asynccontextmanager
from typing import AsyncGenerator, Optional

from sqlalchemy import event, text
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import declarative_base
from sqlalchemy.pool import NullPool

from .config import settings

logger = logging.getLogger(__name__)

# Base class for all models
Base = declarative_base()

# Global engine and session maker
engine: Optional[AsyncEngine] = None
AsyncSessionLocal: Optional[async_sessionmaker[AsyncSession]] = None


def create_engine() -> AsyncEngine:
    """Create database engine with optimizations."""
    return create_async_engine(
        settings.DATABASE_URL,
        pool_size=settings.database.pool_size,
        max_overflow=settings.database.max_overflow,
        pool_timeout=settings.database.pool_timeout,
        pool_recycle=settings.database.pool_recycle,
        pool_pre_ping=True,  # Verify connections before use
        echo=settings.debug,  # Log SQL in debug mode
        future=True,
        # Connection arguments
        connect_args={
            "server_settings": {
                "jit": "off",  # Disable JIT for better performance
                "application_name": settings.app_name,
            },
            "command_timeout": 60,
            "prepared_statement_cache_size": 100,
        },
    )


async def init_database() -> None:
    """Initialize database connection."""
    global engine, AsyncSessionLocal

    logger.info("Initializing database connection...")

    try:
        engine = create_engine()

        # Test connection
        async with engine.begin() as conn:
            await conn.run_sync(lambda _: None)

        AsyncSessionLocal = async_sessionmaker(
            bind=engine,
            class_=AsyncSession,
            expire_on_commit=False,
            autoflush=False,  # Manual control over flushes
        )

        logger.info("Database connection initialized successfully")

    except Exception as e:
        logger.error(f"Failed to initialize database: {e}")
        raise


async def close_database() -> None:
    """Close database connection."""
    global engine

    if engine:
        logger.info("Closing database connection...")
        await engine.dispose()
        logger.info("Database connection closed")


@asynccontextmanager
async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    """
    Get database session with automatic cleanup.

    Usage:
        async with get_db_session() as db:
            # Use db session
            pass
    """
    if AsyncSessionLocal is None:
        raise RuntimeError("Database not initialized. Call init_database() first.")

    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """
    Dependency for FastAPI endpoints.

    Usage:
        @app.get("/")
        async def endpoint(db: AsyncSession = Depends(get_db)):
            # Use db session
            pass
    """
    async with get_db_session() as session:
        yield session


# Event listeners for connection optimization
# @event.listens_for(AsyncEngine, "connect")
# def set_connection_pragmas(dbapi_connection, connection_record):
#     """Set connection-level optimizations."""
#     # This would be for SQLite, PostgreSQL uses server_settings above
#     pass


# @event.listens_for(AsyncEngine, "checkout")
# def receive_checkout(dbapi_connection, connection_record, connection_proxy):
#     """Log connection checkout in debug mode."""
#     if settings.debug:
#         logger.debug("Connection checked out from pool")


# @event.listens_for(AsyncEngine, "checkin")
# def receive_checkin(dbapi_connection, connection_record):
#     """Log connection checkin in debug mode."""
#     if settings.debug:
#         logger.debug("Connection checked in to pool")


class DatabaseHealthCheck:
    """Database health check utility."""

    @staticmethod
    async def check() -> bool:
        """Check database connectivity."""
        try:
            if engine is None:
                return False

            async with engine.begin() as conn:
                result = await conn.execute(text("SELECT 1"))
                return result.scalar() == 1

        except Exception as e:
            logger.error(f"Database health check failed: {e}")
            return False

    @staticmethod
    async def get_stats() -> dict:
        """Get database connection pool statistics."""
        if engine is None:
            return {"status": "not_initialized"}

        pool = engine.pool
        return {
            "status": "connected",
            "pool_size": pool.size(),
            "checked_in": pool.checkedin(),
            "checked_out": pool.checkedout(),
            "overflow": pool.overflow(),
            "total_connections": pool.size() + pool.overflow(),
        }
