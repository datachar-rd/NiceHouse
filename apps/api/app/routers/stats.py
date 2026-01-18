"""Public statistics API router."""

from datetime import datetime

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.property import Property, PropertyStatus
from app.models.user import User

router = APIRouter(prefix="/stats", tags=["stats"])


@router.get("/public")
async def get_public_stats(db: AsyncSession = Depends(get_db)):
    """
    Get public platform statistics.

    Returns:
        - active_properties: Count of properties with status 'disponible'
        - registered_users: Count of verified users
        - timestamp: Current timestamp
    """
    # Count active properties
    active_properties_stmt = select(func.count(Property.id)).where(
        Property.status == PropertyStatus.disponible
    )
    active_properties_result = await db.execute(active_properties_stmt)
    active_properties = active_properties_result.scalar()

    # Count verified users
    registered_users_stmt = select(func.count(User.id)).where(User.is_verified == True)
    registered_users_result = await db.execute(registered_users_stmt)
    registered_users = registered_users_result.scalar()

    return {
        "active_properties": active_properties or 0,
        "registered_users": registered_users or 0,
        "timestamp": datetime.utcnow().isoformat(),
    }
