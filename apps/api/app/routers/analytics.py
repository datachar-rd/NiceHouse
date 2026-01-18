"""Analytics API endpoints for property performance, user engagement, and market insights."""

import logging
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional
from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, status
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from ..auth.dependencies import (
    get_admin_user,
    get_current_active_user,
    get_current_user,
    optional_auth,
)
from ..database import get_db
from ..models.user import User
from ..schemas.analytics import (
    AnalyticsExportRequest,
    AnalyticsExportResponse,
    AnalyticsInsightsResponse,
    ConversionFunnelResponse,
    MarketInsightsResponse,
    PropertyComparisonResponse,
    PropertyPerformanceResponse,
    SearchAnalyticsResponse,
    UserEngagementResponse,
)
from ..services.analytics_service import AnalyticsError, AnalyticsService
from ..utils.exceptions import NiceHouseError

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/analytics",
    tags=["Analytics"],
    responses={
        404: {"description": "Not found"},
        403: {"description": "Forbidden"},
        500: {"description": "Internal server error"},
    },
)

analytics_service = AnalyticsService()


@router.get(
    "/properties/{property_id}/performance",
    response_model=PropertyPerformanceResponse,
    summary="Get property performance metrics",
)
async def get_property_performance(
    property_id: UUID,
    start_date: Optional[datetime] = Query(None, description="Start date for analysis"),
    end_date: Optional[datetime] = Query(None, description="End date for analysis"),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Get comprehensive performance metrics for a specific property.

    Returns view counts, engagement metrics, conversion rates, and trends.
    Property owners can view their own properties, admins can view any property.
    """
    try:
        # Check if user owns the property or is admin
        from sqlalchemy import select

        from ..models.property import Property

        result = await db.execute(select(Property).where(Property.id == property_id))
        property_obj = result.scalar_one_or_none()

        if not property_obj:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Property not found"
            )

        # Check permissions
        if not current_user.is_admin and property_obj.owner_id != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You can only view analytics for your own properties",
            )

        # Get performance data
        performance_data = await analytics_service.get_property_performance(
            property_id=property_id, start_date=start_date, end_date=end_date, db=db
        )

        return PropertyPerformanceResponse(**performance_data)

    except HTTPException:
        raise
    except AnalyticsError as e:
        logger.error(f"Analytics error getting property performance: {e}")
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        logger.error(f"Error getting property performance: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get property performance data",
        )


@router.get(
    "/users/{user_id}/engagement",
    response_model=UserEngagementResponse,
    summary="Get user engagement analytics",
)
async def get_user_engagement(
    user_id: UUID,
    days: int = Query(30, ge=1, le=365, description="Number of days to analyze"),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Get user engagement analytics and behavior insights.

    Users can view their own analytics, admins can view any user's analytics.
    """
    try:
        # Check permissions
        if not current_user.is_admin and user_id != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You can only view your own engagement analytics",
            )

        # Get engagement data
        engagement_data = await analytics_service.get_user_behavior_insights(
            user_id=user_id, days=days, db=db
        )

        return UserEngagementResponse(**engagement_data)

    except HTTPException:
        raise
    except AnalyticsError as e:
        logger.error(f"Analytics error getting user engagement: {e}")
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        logger.error(f"Error getting user engagement: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get user engagement data",
        )


@router.get(
    "/market/insights",
    response_model=MarketInsightsResponse,
    summary="Get market insights and trends",
)
async def get_market_insights(
    location: Optional[str] = Query(None, description="Filter by location"),
    location_type: str = Query(
        "city", description="Location type (city, province, sector)"
    ),
    start_date: Optional[datetime] = Query(None, description="Start date for analysis"),
    end_date: Optional[datetime] = Query(None, description="End date for analysis"),
    current_user: Optional[User] = Depends(optional_auth),
    db: AsyncSession = Depends(get_db),
):
    """
    Get market insights including pricing trends, inventory levels, and activity metrics.

    Public endpoint - no authentication required.
    """
    try:
        # Get market insights
        insights_data = await analytics_service.get_market_insights(
            location=location,
            location_type=location_type,
            start_date=start_date,
            end_date=end_date,
            db=db,
        )

        return MarketInsightsResponse(**insights_data)

    except AnalyticsError as e:
        logger.error(f"Analytics error getting market insights: {e}")
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        logger.error(f"Error getting market insights: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get market insights",
        )


@router.get(
    "/properties/{property_id}/comparison",
    response_model=PropertyComparisonResponse,
    summary="Compare property performance with similar properties",
)
async def compare_property_performance(
    property_id: UUID,
    comparison_criteria: str = Query(
        "location_price", description="Comparison criteria"
    ),
    limit: int = Query(
        5, ge=1, le=20, description="Number of similar properties to compare"
    ),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Compare a property's performance with similar properties in the market.

    Property owners can compare their own properties, admins can compare any property.
    """
    try:
        # Check property ownership
        from sqlalchemy import select

        from ..models.property import Property

        result = await db.execute(select(Property).where(Property.id == property_id))
        property_obj = result.scalar_one_or_none()

        if not property_obj:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Property not found"
            )

        # Check permissions
        if not current_user.is_admin and property_obj.owner_id != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You can only compare your own properties",
            )

        # Get comparison data
        comparison_data = await analytics_service.compare_property_performance(
            property_id=property_id,
            comparison_criteria=comparison_criteria,
            limit=limit,
            db=db,
        )

        return PropertyComparisonResponse(**comparison_data)

    except HTTPException:
        raise
    except AnalyticsError as e:
        logger.error(f"Analytics error comparing property: {e}")
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        logger.error(f"Error comparing property: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to compare property performance",
        )


@router.get(
    "/search/analytics",
    response_model=SearchAnalyticsResponse,
    summary="Get search analytics and trends",
)
async def get_search_analytics(
    start_date: Optional[datetime] = Query(None, description="Start date for analysis"),
    end_date: Optional[datetime] = Query(None, description="End date for analysis"),
    location: Optional[str] = Query(None, description="Filter by search location"),
    current_user: User = Depends(get_admin_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Get search analytics including popular queries, locations, and filters.

    Admin only endpoint.
    """
    try:
        # Get search analytics
        search_data = await analytics_service.get_search_analytics(
            start_date=start_date, end_date=end_date, location=location, db=db
        )

        return SearchAnalyticsResponse(**search_data)

    except AnalyticsError as e:
        logger.error(f"Analytics error getting search analytics: {e}")
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        logger.error(f"Error getting search analytics: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get search analytics",
        )


@router.get(
    "/conversion/funnel",
    response_model=ConversionFunnelResponse,
    summary="Get conversion funnel analytics",
)
async def get_conversion_funnel(
    funnel_name: str = Query("property_to_tour", description="Funnel name"),
    start_date: Optional[datetime] = Query(None, description="Start date for analysis"),
    end_date: Optional[datetime] = Query(None, description="End date for analysis"),
    segment_type: Optional[str] = Query(None, description="Segment type for analysis"),
    segment_value: Optional[str] = Query(
        None, description="Segment value for analysis"
    ),
    current_user: User = Depends(get_admin_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Get conversion funnel analytics showing user journey and drop-off points.

    Admin only endpoint.
    """
    try:
        # Get funnel data
        funnel_data = await analytics_service.get_conversion_funnel(
            funnel_name=funnel_name,
            start_date=start_date,
            end_date=end_date,
            segment_type=segment_type,
            segment_value=segment_value,
            db=db,
        )

        return ConversionFunnelResponse(**funnel_data)

    except AnalyticsError as e:
        logger.error(f"Analytics error getting conversion funnel: {e}")
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        logger.error(f"Error getting conversion funnel: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get conversion funnel data",
        )


@router.get(
    "/insights",
    response_model=AnalyticsInsightsResponse,
    summary="Get automated analytics insights and recommendations",
)
async def get_analytics_insights(
    property_id: Optional[UUID] = Query(
        None, description="Property ID for property-specific insights"
    ),
    user_id: Optional[UUID] = Query(
        None, description="User ID for user-specific insights"
    ),
    insight_types: Optional[str] = Query(
        None, description="Comma-separated insight types to include"
    ),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Get automated insights and recommendations based on analytics data.

    Users can get insights for their own properties/data, admins can get any insights.
    """
    try:
        # Parse insight types
        insight_type_list = None
        if insight_types:
            insight_type_list = [t.strip() for t in insight_types.split(",")]

        # Check permissions for property-specific insights
        if property_id:
            from sqlalchemy import select

            from ..models.property import Property

            result = await db.execute(
                select(Property).where(Property.id == property_id)
            )
            property_obj = result.scalar_one_or_none()

            if not property_obj:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND, detail="Property not found"
                )

            if not current_user.is_admin and property_obj.owner_id != current_user.id:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="You can only get insights for your own properties",
                )

        # Check permissions for user-specific insights
        if user_id and not current_user.is_admin and user_id != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You can only get insights for your own data",
            )

        # Get insights
        insights_data = await analytics_service.generate_insights(
            property_id=property_id,
            user_id=user_id,
            insight_types=insight_type_list,
            db=db,
        )

        return AnalyticsInsightsResponse(**insights_data)

    except HTTPException:
        raise
    except AnalyticsError as e:
        logger.error(f"Analytics error getting insights: {e}")
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        logger.error(f"Error getting insights: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get analytics insights",
        )


@router.post(
    "/export", response_model=AnalyticsExportResponse, summary="Export analytics data"
)
async def export_analytics_data(
    export_request: AnalyticsExportRequest,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Export analytics data in various formats (CSV, Excel, JSON).

    Creates a background job to generate the export file.
    """
    try:
        # Create export job
        export_data = await analytics_service.create_export_job(
            export_request=export_request, user_id=current_user.id, db=db
        )

        # Add background task to process export
        background_tasks.add_task(
            analytics_service.process_export_job,
            export_id=export_data["export_id"],
            db=db,
        )

        return AnalyticsExportResponse(**export_data)

    except AnalyticsError as e:
        logger.error(f"Analytics error creating export: {e}")
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        logger.error(f"Error creating export: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create analytics export",
        )


@router.get(
    "/export/{export_id}/status",
    response_model=AnalyticsExportResponse,
    summary="Get export job status",
)
async def get_export_status(
    export_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Get the status of an analytics export job.

    Users can only check their own export jobs.
    """
    try:
        # Get export status
        export_data = await analytics_service.get_export_status(
            export_id=export_id, user_id=current_user.id, db=db
        )

        return AnalyticsExportResponse(**export_data)

    except AnalyticsError as e:
        logger.error(f"Analytics error getting export status: {e}")
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        logger.error(f"Error getting export status: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get export status",
        )


@router.get("/export/{export_id}/download", summary="Download exported analytics data")
async def download_export(
    export_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Download the exported analytics data file.

    Users can only download their own export files.
    """
    try:
        # Get export file
        file_data = await analytics_service.get_export_file(
            export_id=export_id, user_id=current_user.id, db=db
        )

        # Return file as streaming response
        return StreamingResponse(
            file_data["content"],
            media_type=file_data["media_type"],
            headers={
                "Content-Disposition": f"attachment; filename={file_data['filename']}"
            },
        )

    except AnalyticsError as e:
        logger.error(f"Analytics error downloading export: {e}")
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        logger.error(f"Error downloading export: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to download export file",
        )


@router.get(
    "/dashboard/summary",
    response_model=Dict[str, Any],
    summary="Get analytics dashboard summary",
)
async def get_dashboard_summary(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Get a summary of key analytics metrics for the dashboard.

    Returns different data based on user role (property owner vs admin).
    """
    try:
        # Get dashboard summary
        summary_data = await analytics_service.get_dashboard_summary(
            user_id=current_user.id, is_admin=current_user.is_admin, db=db
        )

        return summary_data

    except AnalyticsError as e:
        logger.error(f"Analytics error getting dashboard summary: {e}")
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        logger.error(f"Error getting dashboard summary: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get dashboard summary",
        )
