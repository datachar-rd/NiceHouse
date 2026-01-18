"""Portfolio service for portfolio properties and investment metrics."""

import logging
from datetime import datetime, timezone
from decimal import Decimal
from typing import List, Optional, Tuple
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.portfolio_property import UserPortfolioProperty, ValuationSource
from app.schemas.portfolio import (
    PortfolioMetrics,
    PortfolioPropertyCreate,
    PortfolioPropertyListItem,
    PortfolioPropertyResponse,
    PortfolioPropertyUpdate,
    PortfolioSummary,
)
from app.utils.exceptions import AuthorizationError, NotFoundError, ServiceError

logger = logging.getLogger(__name__)

# Dominican Republic financial constants
CDT_ANNUAL_RATE = Decimal("0.12")  # 12% annual CDT rate in DR
SP500_HISTORICAL_RETURN = Decimal("0.10")  # 10% historical S&P500
INFLATION_RATE_DR = Decimal("0.05")  # 5% average inflation in DR
ZONE_APPRECIATION_RATE = Decimal("0.08")  # 8% average property appreciation


class PortfolioService:
    """Service for portfolio property operations and investment analysis."""

    def __init__(self, db: AsyncSession) -> None:
        """Initialize the portfolio service with database session.

        Args:
            db: Async database session for database operations.
        """
        self.db = db

    async def create_property(
        self,
        user_id: UUID,
        data: PortfolioPropertyCreate,
    ) -> PortfolioPropertyResponse:
        """Create a new portfolio property for a user.

        Args:
            user_id: The ID of the user creating the property.
            data: Property creation data.

        Returns:
            The created portfolio property with calculated metrics.

        Raises:
            ServiceError: If the property creation fails.
        """
        try:
            property_dict = data.model_dump()

            # Create the property model
            portfolio_property = UserPortfolioProperty(
                user_id=user_id,
                **property_dict,
            )

            # Auto-estimate current value if not provided
            if portfolio_property.current_estimated_value is None:
                portfolio_property.current_estimated_value = (
                    self._estimate_current_value(portfolio_property)
                )
                portfolio_property.valuation_source = ValuationSource.MARKET_ESTIMATE
                portfolio_property.last_valuation_date = datetime.now(timezone.utc)

            self.db.add(portfolio_property)
            await self.db.flush()

            # Calculate and cache metrics
            await self._update_property_metrics(portfolio_property)

            await self.db.commit()
            await self.db.refresh(portfolio_property)

            logger.info(
                f"Created portfolio property {portfolio_property.id} for user {user_id}"
            )

            return self._to_response(portfolio_property)

        except Exception as e:
            logger.error(f"Error creating portfolio property: {e}")
            await self.db.rollback()
            raise ServiceError(f"Failed to create portfolio property: {str(e)}")

    async def get_property(
        self,
        property_id: UUID,
        user_id: UUID,
    ) -> PortfolioPropertyResponse:
        """Get a portfolio property by ID.

        Args:
            property_id: The ID of the property to retrieve.
            user_id: The ID of the user requesting the property (for authorization).

        Returns:
            The portfolio property with calculated metrics.

        Raises:
            NotFoundError: If the property is not found.
            AuthorizationError: If the user does not own the property.
        """
        portfolio_property = await self._get_property_or_raise(property_id, user_id)
        return self._to_response(portfolio_property)

    async def get_user_properties(
        self,
        user_id: UUID,
        limit: int = 50,
        offset: int = 0,
    ) -> Tuple[List[PortfolioPropertyResponse], int]:
        """Get all portfolio properties for a user.

        Args:
            user_id: The ID of the user.
            limit: Maximum number of properties to return.
            offset: Number of properties to skip.

        Returns:
            Tuple of (list of portfolio properties, total count).

        Raises:
            ServiceError: If the query fails.
        """
        try:
            # Build base query
            base_query = select(UserPortfolioProperty).where(
                UserPortfolioProperty.user_id == user_id,
                UserPortfolioProperty.is_deleted == False,  # noqa: E712
            )

            # Get total count
            count_query = select(func.count()).select_from(base_query.subquery())
            count_result = await self.db.execute(count_query)
            total = count_result.scalar() or 0

            # Get properties with pagination
            query = (
                base_query.order_by(UserPortfolioProperty.created_at.desc())
                .offset(offset)
                .limit(limit)
            )

            result = await self.db.execute(query)
            properties = result.scalars().all()

            # Convert to response objects
            responses = [self._to_response(prop) for prop in properties]

            return responses, total

        except Exception as e:
            logger.error(f"Error getting user properties for {user_id}: {e}")
            raise ServiceError(f"Failed to get user properties: {str(e)}")

    async def update_property(
        self,
        property_id: UUID,
        user_id: UUID,
        data: PortfolioPropertyUpdate,
    ) -> PortfolioPropertyResponse:
        """Update a portfolio property.

        Args:
            property_id: The ID of the property to update.
            user_id: The ID of the user requesting the update.
            data: The update data.

        Returns:
            The updated portfolio property with recalculated metrics.

        Raises:
            NotFoundError: If the property is not found.
            AuthorizationError: If the user does not own the property.
            ServiceError: If the update fails.
        """
        try:
            portfolio_property = await self._get_property_or_raise(property_id, user_id)

            # Apply updates
            update_data = data.model_dump(exclude_unset=True)
            for field, value in update_data.items():
                if hasattr(portfolio_property, field):
                    setattr(portfolio_property, field, value)

            # Update valuation date if current_estimated_value was updated
            if "current_estimated_value" in update_data:
                portfolio_property.valuation_source = ValuationSource.MANUAL
                portfolio_property.last_valuation_date = datetime.now(timezone.utc)

            # Recalculate metrics
            await self._update_property_metrics(portfolio_property)

            await self.db.commit()
            await self.db.refresh(portfolio_property)

            logger.info(f"Updated portfolio property {property_id}")

            return self._to_response(portfolio_property)

        except (NotFoundError, AuthorizationError):
            raise
        except Exception as e:
            logger.error(f"Error updating portfolio property {property_id}: {e}")
            await self.db.rollback()
            raise ServiceError(f"Failed to update portfolio property: {str(e)}")

    async def delete_property(
        self,
        property_id: UUID,
        user_id: UUID,
    ) -> bool:
        """Soft delete a portfolio property.

        Args:
            property_id: The ID of the property to delete.
            user_id: The ID of the user requesting the deletion.

        Returns:
            True if the property was deleted successfully.

        Raises:
            NotFoundError: If the property is not found.
            AuthorizationError: If the user does not own the property.
            ServiceError: If the deletion fails.
        """
        try:
            portfolio_property = await self._get_property_or_raise(property_id, user_id)

            # Soft delete
            portfolio_property.is_deleted = True
            portfolio_property.deleted_at = datetime.now(timezone.utc)

            await self.db.commit()

            logger.info(f"Soft deleted portfolio property {property_id}")

            return True

        except (NotFoundError, AuthorizationError):
            raise
        except Exception as e:
            logger.error(f"Error deleting portfolio property {property_id}: {e}")
            await self.db.rollback()
            raise ServiceError(f"Failed to delete portfolio property: {str(e)}")

    async def get_portfolio_summary(
        self,
        user_id: UUID,
        currency: str = "DOP",
    ) -> PortfolioSummary:
        """Get aggregated portfolio summary for a user.

        Args:
            user_id: The ID of the user.
            currency: The currency for summary calculations.

        Returns:
            Aggregated portfolio summary with all properties.

        Raises:
            ServiceError: If the summary calculation fails.
        """
        try:
            # Get all active properties for the user
            query = select(UserPortfolioProperty).where(
                UserPortfolioProperty.user_id == user_id,
                UserPortfolioProperty.is_deleted == False,  # noqa: E712
            )

            result = await self.db.execute(query)
            properties = result.scalars().all()

            if not properties:
                return PortfolioSummary(
                    total_properties=0,
                    properties_rented=0,
                    total_invested=0.0,
                    total_current_value=0.0,
                    total_appreciation=0.0,
                    total_appreciation_pct=0.0,
                    avg_annual_roi=0.0,
                    total_monthly_cash_flow=None,
                    summary_currency=currency,
                    properties=[],
                    value_3yr_projection=None,
                    value_5yr_projection=None,
                    value_10yr_projection=None,
                    projection_rate_used=None,
                )

            # Calculate aggregates
            total_invested = Decimal("0")
            total_current_value = Decimal("0")
            properties_rented = 0
            total_monthly_cash_flow = Decimal("0")
            has_rental_income = False
            weighted_years_sum = Decimal("0")  # For Portfolio CAGR calculation
            total_3yr_projection = Decimal("0")
            total_5yr_projection = Decimal("0")
            total_10yr_projection = Decimal("0")

            property_list_items: List[PortfolioPropertyListItem] = []

            for prop in properties:
                # Ensure metrics are calculated (update if missing or incomplete)
                if (
                    not prop.metrics_cache
                    or "value_10yr_projection" not in prop.metrics_cache
                ):
                    await self._update_property_metrics(prop)
                # Get the (potentially updated) metrics cache
                metrics_cache = prop.metrics_cache or {}

                # Sum up totals
                total_investment = prop.purchase_price + prop.closing_costs
                total_invested += total_investment

                current_value = (
                    prop.current_estimated_value or self._estimate_current_value(prop)
                )
                total_current_value += current_value

                if prop.is_rented:
                    properties_rented += 1

                # Calculate cash flow for rented properties
                if prop.is_rented and prop.monthly_rent:
                    has_rental_income = True
                    occupancy = (prop.occupancy_rate or Decimal("100")) / 100
                    monthly_income = prop.monthly_rent * occupancy
                    monthly_expenses = (
                        prop.monthly_expenses
                        + prop.hoa_monthly
                        + (prop.property_tax_annual + prop.insurance_annual) / 12
                    )
                    total_monthly_cash_flow += monthly_income - monthly_expenses

                # Calculate years owned and accumulate for Portfolio CAGR
                now = datetime.now(timezone.utc)
                years_owned = (now - prop.purchase_date).days / 365.25
                if years_owned > 0:
                    weighted_years_sum += total_investment * Decimal(str(years_owned))

                # Accumulate projections from individual properties
                if "value_3yr_projection" in metrics_cache:
                    total_3yr_projection += Decimal(
                        str(metrics_cache["value_3yr_projection"])
                    )
                if "value_5yr_projection" in metrics_cache:
                    total_5yr_projection += Decimal(
                        str(metrics_cache["value_5yr_projection"])
                    )
                if "value_10yr_projection" in metrics_cache:
                    total_10yr_projection += Decimal(
                        str(metrics_cache["value_10yr_projection"])
                    )

                # Build list item
                property_list_items.append(
                    PortfolioPropertyListItem(
                        id=prop.id,
                        name=prop.name,
                        property_type=prop.property_type,
                        purpose=prop.purpose,
                        province=prop.province,
                        city=prop.city,
                        purchase_price=prop.purchase_price,
                        purchase_currency=prop.purchase_currency,
                        current_estimated_value=prop.current_estimated_value,
                        appreciation_pct=metrics_cache.get("appreciation_pct"),
                        appreciation_absolute=metrics_cache.get(
                            "appreciation_absolute"
                        ),
                        is_rented=prop.is_rented,
                        monthly_cash_flow=metrics_cache.get("monthly_cash_flow"),
                        created_at=prop.created_at,
                        updated_at=prop.updated_at,
                    )
                )

            # Calculate totals
            total_appreciation = total_current_value - total_invested
            total_appreciation_pct = (
                float((total_appreciation / total_invested) * 100)
                if total_invested > 0
                else 0.0
            )

            # Calculate Portfolio-level CAGR instead of averaging individual ROIs
            if total_invested > 0:
                weighted_avg_years = float(weighted_years_sum / total_invested)
                if weighted_avg_years > 0:
                    ratio = float(total_current_value / total_invested)
                    portfolio_cagr = (ratio ** (1 / weighted_avg_years)) - 1
                    avg_annual_roi = portfolio_cagr * 100
                else:
                    avg_annual_roi = 0.0
            else:
                avg_annual_roi = 0.0

            # Calculate 10-year growth metrics
            total_growth_10yr = None
            total_growth_10yr_pct = None
            if total_10yr_projection and total_current_value > 0:
                total_growth_10yr = float(total_10yr_projection - total_current_value)
                total_growth_10yr_pct = float(
                    ((total_10yr_projection / total_current_value) - 1) * 100
                )

            await self.db.commit()

            return PortfolioSummary(
                total_properties=len(properties),
                properties_rented=properties_rented,
                total_invested=float(total_invested),
                total_current_value=float(total_current_value),
                total_appreciation=float(total_appreciation),
                total_appreciation_pct=total_appreciation_pct,
                avg_annual_roi=avg_annual_roi,
                total_monthly_cash_flow=(
                    float(total_monthly_cash_flow) if has_rental_income else None
                ),
                summary_currency=currency,
                properties=property_list_items,
                value_3yr_projection=(
                    float(total_3yr_projection) if total_3yr_projection else None
                ),
                value_5yr_projection=(
                    float(total_5yr_projection) if total_5yr_projection else None
                ),
                value_10yr_projection=(
                    float(total_10yr_projection) if total_10yr_projection else None
                ),
                projection_rate_used=float(ZONE_APPRECIATION_RATE * 100),
                total_growth_10yr=total_growth_10yr,
                total_growth_10yr_pct=total_growth_10yr_pct,
            )

        except Exception as e:
            logger.error(f"Error getting portfolio summary for {user_id}: {e}")
            raise ServiceError(f"Failed to get portfolio summary: {str(e)}")

    async def _get_property_or_raise(
        self,
        property_id: UUID,
        user_id: UUID,
    ) -> UserPortfolioProperty:
        """Get a property by ID or raise appropriate error.

        Args:
            property_id: The property ID.
            user_id: The user ID for authorization.

        Returns:
            The portfolio property if found and authorized.

        Raises:
            NotFoundError: If the property is not found.
            AuthorizationError: If the user does not own the property.
        """
        query = select(UserPortfolioProperty).where(
            UserPortfolioProperty.id == property_id,
            UserPortfolioProperty.is_deleted == False,  # noqa: E712
        )

        result = await self.db.execute(query)
        portfolio_property = result.scalar_one_or_none()

        if not portfolio_property:
            raise NotFoundError(
                f"Portfolio property {property_id} not found",
                resource_type="portfolio_property",
                resource_id=str(property_id),
            )

        if portfolio_property.user_id != user_id:
            raise AuthorizationError(
                "You do not have permission to access this property"
            )

        return portfolio_property

    async def _update_property_metrics(
        self,
        portfolio_property: UserPortfolioProperty,
    ) -> None:
        """Calculate and cache financial metrics for a property.

        This method calculates various financial metrics and stores them
        in the property's metrics_cache JSONB field.

        Args:
            portfolio_property: The property to update metrics for.
        """
        now = datetime.now(timezone.utc)
        purchase_date = portfolio_property.purchase_date

        # Calculate years owned (minimum 1 day to avoid division by zero)
        if purchase_date.tzinfo is None:
            purchase_date = purchase_date.replace(tzinfo=timezone.utc)

        days_owned = max((now - purchase_date).days, 1)
        years_owned = Decimal(str(days_owned)) / Decimal("365.25")

        # Get current value (estimate if not provided)
        current_value = (
            portfolio_property.current_estimated_value
            or self._estimate_current_value(portfolio_property)
        )

        purchase_price = portfolio_property.purchase_price
        total_investment = purchase_price + portfolio_property.closing_costs

        # Core appreciation metrics
        appreciation_absolute = current_value - purchase_price
        appreciation_pct = (
            float((appreciation_absolute / purchase_price) * 100)
            if purchase_price > 0
            else 0.0
        )

        # Annual ROI (Compound Annual Growth Rate)
        # CAGR = (Final Value / Initial Value)^(1/years) - 1
        if years_owned > 0 and total_investment > 0:
            ratio = float(current_value / total_investment)
            cagr = (ratio ** (1 / float(years_owned))) - 1
            annual_roi = cagr * 100
        else:
            annual_roi = 0.0

        # Rental metrics (only for rented properties)
        cap_rate: Optional[float] = None
        cash_on_cash_return: Optional[float] = None
        monthly_cash_flow: Optional[float] = None
        payback_years: Optional[float] = None

        if portfolio_property.is_rented and portfolio_property.monthly_rent:
            occupancy = (portfolio_property.occupancy_rate or Decimal("100")) / 100
            gross_annual_income = portfolio_property.monthly_rent * 12 * occupancy

            # Annual operating expenses
            monthly_ops = (
                portfolio_property.monthly_expenses + portfolio_property.hoa_monthly
            )
            annual_expenses = (
                monthly_ops * 12
                + portfolio_property.property_tax_annual
                + portfolio_property.insurance_annual
            )

            net_operating_income = gross_annual_income - annual_expenses

            # Cap Rate = NOI / Property Value
            if current_value > 0:
                cap_rate = float((net_operating_income / current_value) * 100)

            # Cash-on-Cash Return = Annual Cash Flow / Total Investment
            if total_investment > 0:
                coc_ratio = net_operating_income / total_investment
                cash_on_cash_return = float(coc_ratio * 100)

            # Monthly Cash Flow
            monthly_cash_flow = float(net_operating_income / 12)

            # Payback Period = Total Investment / Annual Net Income
            if net_operating_income > 0:
                payback_years = float(total_investment / net_operating_income)

        # Price per m2
        price_per_m2: Optional[float] = None
        if portfolio_property.area_m2 and portfolio_property.area_m2 > 0:
            price_per_m2 = float(current_value / portfolio_property.area_m2)

        # Value projections using zone appreciation rate
        appreciation_rate = float(ZONE_APPRECIATION_RATE)
        value_3yr_projection = float(current_value) * ((1 + appreciation_rate) ** 3)
        value_5yr_projection = float(current_value) * ((1 + appreciation_rate) ** 5)
        value_10yr_projection = float(current_value) * ((1 + appreciation_rate) ** 10)

        # Comparison vs alternative investments (using 5-year projections)
        investment_value = float(total_investment)

        # CDT comparison (compound interest)
        cdt_5yr_value = investment_value * ((1 + float(CDT_ANNUAL_RATE)) ** 5)
        vs_cdt_5yr = ((value_5yr_projection - cdt_5yr_value) / cdt_5yr_value) * 100

        # S&P500 comparison
        sp500_rate = float(SP500_HISTORICAL_RETURN)
        sp500_5yr_value = investment_value * ((1 + sp500_rate) ** 5)
        vs_sp500_5yr = (
            (value_5yr_projection - sp500_5yr_value) / sp500_5yr_value
        ) * 100

        # Inflation comparison
        inflation_5yr_value = investment_value * ((1 + float(INFLATION_RATE_DR)) ** 5)
        vs_inflation_5yr = (
            (value_5yr_projection - inflation_5yr_value) / inflation_5yr_value
        ) * 100

        # Build metrics cache
        metrics_cache = {
            "appreciation_pct": round(appreciation_pct, 2),
            "appreciation_absolute": round(float(appreciation_absolute), 2),
            "annual_roi": round(annual_roi, 2),
            "cap_rate": round(cap_rate, 2) if cap_rate is not None else None,
            "cash_on_cash_return": (
                round(cash_on_cash_return, 2)
                if cash_on_cash_return is not None
                else None
            ),
            "monthly_cash_flow": (
                round(monthly_cash_flow, 2) if monthly_cash_flow is not None else None
            ),
            "payback_years": (
                round(payback_years, 2) if payback_years is not None else None
            ),
            "price_per_m2": (
                round(price_per_m2, 2) if price_per_m2 is not None else None
            ),
            "zone_avg_price_m2": None,  # Would require zone data lookup
            "value_3yr_projection": round(value_3yr_projection, 2),
            "value_5yr_projection": round(value_5yr_projection, 2),
            "value_10yr_projection": round(value_10yr_projection, 2),
            "vs_cdt_5yr": round(vs_cdt_5yr, 2),
            "vs_sp500_5yr": round(vs_sp500_5yr, 2),
            "vs_inflation_5yr": round(vs_inflation_5yr, 2),
            "updated_at": now.isoformat(),
        }

        portfolio_property.metrics_cache = metrics_cache

    def _estimate_current_value(
        self,
        portfolio_property: UserPortfolioProperty,
    ) -> Decimal:
        """Estimate current property value based on purchase price and time.

        Uses the zone appreciation rate to estimate the current value
        if no manual valuation is provided.

        Args:
            portfolio_property: The property to estimate value for.

        Returns:
            Estimated current value.
        """
        now = datetime.now(timezone.utc)
        purchase_date = portfolio_property.purchase_date

        if purchase_date.tzinfo is None:
            purchase_date = purchase_date.replace(tzinfo=timezone.utc)

        days_owned = max((now - purchase_date).days, 0)
        years_owned = Decimal(str(days_owned)) / Decimal("365.25")

        # Compound appreciation: FV = PV * (1 + r)^n
        appreciation_factor = (1 + ZONE_APPRECIATION_RATE) ** years_owned
        estimated_value = portfolio_property.purchase_price * appreciation_factor

        return estimated_value.quantize(Decimal("0.01"))

    def _to_response(
        self,
        portfolio_property: UserPortfolioProperty,
    ) -> PortfolioPropertyResponse:
        """Convert a portfolio property model to response schema.

        Args:
            portfolio_property: The property model to convert.

        Returns:
            The response schema with metrics.
        """
        metrics_cache = portfolio_property.metrics_cache or {}

        # Build metrics object from cache
        metrics = None
        if metrics_cache:
            metrics = PortfolioMetrics(
                appreciation_pct=metrics_cache.get("appreciation_pct", 0.0),
                appreciation_absolute=metrics_cache.get("appreciation_absolute", 0.0),
                annual_roi=metrics_cache.get("annual_roi", 0.0),
                cap_rate=metrics_cache.get("cap_rate"),
                cash_on_cash_return=metrics_cache.get("cash_on_cash_return"),
                monthly_cash_flow=metrics_cache.get("monthly_cash_flow"),
                payback_years=metrics_cache.get("payback_years"),
                price_per_m2=metrics_cache.get("price_per_m2"),
                zone_avg_price_m2=metrics_cache.get("zone_avg_price_m2"),
                value_3yr_projection=metrics_cache.get("value_3yr_projection"),
                value_5yr_projection=metrics_cache.get("value_5yr_projection"),
                value_10yr_projection=metrics_cache.get("value_10yr_projection"),
                vs_cdt_5yr=metrics_cache.get("vs_cdt_5yr"),
                vs_sp500_5yr=metrics_cache.get("vs_sp500_5yr"),
                vs_inflation_5yr=metrics_cache.get("vs_inflation_5yr"),
                updated_at=(
                    datetime.fromisoformat(metrics_cache["updated_at"])
                    if "updated_at" in metrics_cache
                    else datetime.now(timezone.utc)
                ),
            )

        return PortfolioPropertyResponse(
            id=portfolio_property.id,
            user_id=portfolio_property.user_id,
            name=portfolio_property.name,
            property_type=portfolio_property.property_type,
            purpose=portfolio_property.purpose,
            province=portfolio_property.province,
            city=portfolio_property.city,
            sector=portfolio_property.sector,
            address=portfolio_property.address,
            latitude=portfolio_property.latitude,
            longitude=portfolio_property.longitude,
            purchase_price=portfolio_property.purchase_price,
            purchase_currency=portfolio_property.purchase_currency,
            purchase_date=portfolio_property.purchase_date,
            closing_costs=portfolio_property.closing_costs,
            area_m2=portfolio_property.area_m2,
            bedrooms=portfolio_property.bedrooms,
            bathrooms=portfolio_property.bathrooms,
            parking_spots=portfolio_property.parking_spots,
            year_built=portfolio_property.year_built,
            is_rented=portfolio_property.is_rented,
            monthly_rent=portfolio_property.monthly_rent,
            rent_currency=portfolio_property.rent_currency,
            occupancy_rate=portfolio_property.occupancy_rate,
            monthly_expenses=portfolio_property.monthly_expenses,
            property_tax_annual=portfolio_property.property_tax_annual,
            insurance_annual=portfolio_property.insurance_annual,
            hoa_monthly=portfolio_property.hoa_monthly,
            current_estimated_value=portfolio_property.current_estimated_value,
            last_valuation_date=portfolio_property.last_valuation_date,
            valuation_source=portfolio_property.valuation_source,
            notes=portfolio_property.notes,
            metrics=metrics,
            is_active=not portfolio_property.is_deleted,
            created_at=portfolio_property.created_at,
            updated_at=portfolio_property.updated_at,
        )


# Convenience function for dependency injection
def get_portfolio_service(db: AsyncSession) -> PortfolioService:
    """Create a portfolio service instance with the given database session.

    Args:
        db: Async database session.

    Returns:
        PortfolioService instance.
    """
    return PortfolioService(db)
