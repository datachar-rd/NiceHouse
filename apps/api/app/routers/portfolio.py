"""Portfolio property tracking API endpoints."""

import logging
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.dependencies import get_current_user
from app.database import get_db
from app.models.user import User
from app.schemas.portfolio import (
    PortfolioPropertyCreate,
    PortfolioPropertyResponse,
    PortfolioPropertyUpdate,
    PortfolioSummary,
)
from app.services.portfolio_service import PortfolioService
from app.utils.exceptions import AuthorizationError, NotFoundError

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/portfolio", tags=["Portfolio"])


@router.get(
    "/",
    response_model=PortfolioSummary,
    summary="Get portfolio summary",
)
async def get_portfolio_summary(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> PortfolioSummary:
    """
    Get aggregated portfolio summary for the current user.

    Returns a comprehensive overview of the user's real estate portfolio including:
    - Total number of properties and rental status
    - Total invested amount and current estimated value
    - Overall appreciation and average ROI
    - Monthly cash flow from rental properties
    - List of all properties with key metrics
    """
    service = PortfolioService(db)
    return await service.get_portfolio_summary(current_user.id)


@router.post(
    "/properties",
    response_model=PortfolioPropertyResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create portfolio property",
)
async def create_portfolio_property(
    data: PortfolioPropertyCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> PortfolioPropertyResponse:
    """
    Create a new portfolio property for tracking.

    Add a property to your investment portfolio with details including:
    - Basic information (name, type, purpose)
    - Location (province, city, sector, coordinates)
    - Purchase details (price, date, closing costs)
    - Property characteristics (area, bedrooms, bathrooms)
    - Rental information (if applicable)
    - Operating expenses (taxes, insurance, HOA)

    The system will automatically calculate investment metrics including:
    - Appreciation percentage and absolute value
    - Annual ROI (CAGR)
    - Cap rate and cash-on-cash return (for rental properties)
    - 5-year and 10-year value projections
    - Comparison with alternative investments (CDT, S&P500, inflation)
    """
    service = PortfolioService(db)
    portfolio_property = await service.create_property(current_user.id, data)

    logger.info(
        f"Portfolio property created: {portfolio_property.id} by user {current_user.id}"
    )

    return portfolio_property


@router.get(
    "/properties/{property_id}",
    response_model=PortfolioPropertyResponse,
    summary="Get portfolio property",
)
async def get_portfolio_property(
    property_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> PortfolioPropertyResponse:
    """
    Get detailed information about a specific portfolio property.

    Returns the full property details along with calculated investment metrics.
    Only accessible by the property owner.
    """
    try:
        service = PortfolioService(db)
        return await service.get_property(property_id, current_user.id)
    except NotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e.message),
        )


@router.put(
    "/properties/{property_id}",
    response_model=PortfolioPropertyResponse,
    summary="Update portfolio property",
)
async def update_portfolio_property(
    property_id: UUID,
    data: PortfolioPropertyUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> PortfolioPropertyResponse:
    """
    Update an existing portfolio property.

    Update any property details including location, financial information,
    rental status, or operating expenses. Investment metrics will be
    automatically recalculated after the update.

    Only the property owner can update the property.
    """
    try:
        service = PortfolioService(db)
        portfolio_property = await service.update_property(
            property_id, current_user.id, data
        )

        logger.info(
            f"Portfolio property updated: {property_id} by user {current_user.id}"
        )

        return portfolio_property
    except NotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e.message),
        )


@router.delete(
    "/properties/{property_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete portfolio property",
)
async def delete_portfolio_property(
    property_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> None:
    """
    Delete a portfolio property.

    Performs a soft delete, marking the property as deleted but preserving
    the data for historical records. Only the property owner can delete
    the property.
    """
    try:
        service = PortfolioService(db)
        await service.delete_property(property_id, current_user.id)

        logger.info(
            f"Portfolio property deleted: {property_id} by user {current_user.id}"
        )
    except NotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e.message),
        )


@router.post(
    "/properties/{property_id}/refresh-metrics",
    response_model=PortfolioPropertyResponse,
    summary="Refresh property metrics",
)
async def refresh_property_metrics(
    property_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> PortfolioPropertyResponse:
    """
    Refresh the investment metrics for a portfolio property.

    Forces a recalculation of all investment metrics including:
    - Appreciation (percentage and absolute)
    - Annual ROI
    - Cap rate and cash-on-cash return
    - Value projections
    - Investment comparisons

    This is useful when you want to update metrics without changing
    property details, for example after market data updates.
    """
    try:
        service = PortfolioService(db)

        # Get the property to trigger metrics refresh
        portfolio_property = await service.get_property(property_id, current_user.id)

        # Force metrics update by calling update with empty data
        portfolio_property = await service.update_property(
            property_id, current_user.id, PortfolioPropertyUpdate()
        )

        logger.info(
            f"Portfolio property metrics refreshed: {property_id} by user {current_user.id}"
        )

        return portfolio_property
    except NotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e.message),
        )
