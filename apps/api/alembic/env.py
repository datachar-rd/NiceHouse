"""Alembic environment configuration for NiceHouse RD PostgreSQL with PostGIS."""

import asyncio
import logging
from logging.config import fileConfig
from typing import Any, Dict, Optional

from sqlalchemy import pool
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import create_async_engine, AsyncEngine
from alembic import context

# Add the app directory to the path
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Import your models and settings
from app.config import get_settings
from app.database import Base

# Import all models to ensure they are registered with SQLAlchemy
# This ensures all tables are created during migrations
from app.models import *  # noqa

# Alembic Config object
config = context.config

# Interpret the config file for Python logging
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

logger = logging.getLogger('alembic.env')

# Get application settings
settings = get_settings()

# Add your model's MetaData object here for 'autogenerate' support
target_metadata = Base.metadata

def get_url() -> str:
    """Get database URL from settings."""
    return settings.DATABASE_URL

def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode.
    
    This configures the context with just a URL and not an Engine,
    though an Engine is acceptable here as well. By skipping the Engine
    creation we don't even need a DBAPI to be available.
    
    Calls to context.execute() here emit the given string to the
    script output.
    """
    url = get_url()
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
        compare_server_default=True,
        include_schemas=True,
        # PostGIS specific configurations
        render_as_batch=False,
        transaction_per_migration=True,
    )

    with context.begin_transaction():
        context.run_migrations()

def do_run_migrations(connection: Connection) -> None:
    """Run migrations with the given connection."""
    context.configure(
        connection=connection,
        target_metadata=target_metadata,
        compare_type=True,
        compare_server_default=True,
        include_schemas=True,
        # PostGIS specific configurations
        render_as_batch=False,
        transaction_per_migration=True,
        # Include object name comparison for PostGIS functions
        include_object=include_object,
        # Custom rendering for PostGIS types
        render_item=render_item,
    )

    with context.begin_transaction():
        # Set timezone for Dominican Republic
        context.execute("SET timezone = 'America/Santo_Domingo'")
        context.run_migrations()

def include_object(object, name: str, type_: str, reflected: bool, compare_to: Any) -> bool:
    """
    Determine whether to include an object in the migration.
    
    This function helps exclude PostGIS system objects and includes
    only our application objects.
    """
    # Skip PostGIS system tables and views
    if type_ == "table" and name in [
        'spatial_ref_sys', 'geometry_columns', 'geography_columns',
        'raster_columns', 'raster_overviews', 'topology'
    ]:
        return False
    
    # Skip PostGIS system functions
    if type_ == "function" and any(prefix in name.lower() for prefix in [
        'st_', '_st_', 'postgis_', 'geography_', 'geometry_'
    ]):
        return False
    
    # Include our custom functions
    if type_ == "function" and any(prefix in name.lower() for prefix in [
        'validate_dominican_', 'is_within_dominican_', 'calculate_property_'
    ]):
        return True
    
    return True

def render_item(type_: str, obj: Any, autogen_context: Dict[str, Any]) -> Optional[str]:
    """
    Render custom items for PostGIS types.
    
    This helps with proper rendering of PostGIS geometry columns
    and custom types in migrations.
    """
    if type_ == "type" and hasattr(obj, 'impl'):
        # Handle GeoAlchemy2 types
        if hasattr(obj.impl, 'geometry_type'):
            return f"geoalchemy2.Geometry('{obj.impl.geometry_type}', {obj.impl.srid})"
    
    # Default rendering
    return False

async def run_async_migrations() -> None:
    """Run migrations in async mode for PostgreSQL with asyncpg."""
    logger.info("Starting async migrations for PostgreSQL with PostGIS")
    
    # Create async engine with specific configuration for migrations
    engine = create_async_engine(
        get_url(),
        poolclass=pool.NullPool,
        future=True,
        echo=settings.debug,
        # Connection arguments optimized for migrations
        connect_args={
            "server_settings": {
                "jit": "off",  # Disable JIT for migrations
                "application_name": f"{settings.app_name}_migration",
                "timezone": "America/Santo_Domingo",
            },
            "command_timeout": 300,  # 5 minutes for complex PostGIS operations
        }
    )

    try:
        async with engine.connect() as connection:
            # Run migrations in a sync context within the async connection
            await connection.run_sync(do_run_migrations)
            logger.info("Migrations completed successfully")
    except Exception as e:
        logger.error(f"Migration failed: {e}")
        raise
    finally:
        await engine.dispose()

def run_migrations_online() -> None:
    """Run migrations in 'online' mode."""
    asyncio.run(run_async_migrations())

# Determine if we're in offline or online mode
if context.is_offline_mode():
    logger.info("Running migrations in offline mode")
    run_migrations_offline()
else:
    logger.info("Running migrations in online mode")
    run_migrations_online()