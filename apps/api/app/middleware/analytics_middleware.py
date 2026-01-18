"""Middleware for automatic analytics event tracking."""

import json
import logging
import time
from typing import Callable, Optional
from urllib.parse import urlparse
from uuid import uuid4

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from user_agents import parse

from ..auth.dependencies import get_user_from_token
from ..models.analytics import DeviceType, EventType
from ..services.analytics_service import analytics_service

logger = logging.getLogger(__name__)


class AnalyticsMiddleware(BaseHTTPMiddleware):
    """Middleware to automatically track analytics events."""

    def __init__(self, app, track_all_requests: bool = False):
        super().__init__(app)
        self.track_all_requests = track_all_requests

        # Paths to track automatically
        self.tracked_paths = {
            "/api/v1/properties/": EventType.PROPERTY_VIEW,
            "/api/v1/properties/search": EventType.PROPERTY_SEARCH,
            "/api/v1/tours": EventType.TOUR_REQUEST,
            "/api/v1/auth/login": EventType.USER_LOGIN,
            "/api/v1/auth/register": EventType.USER_REGISTER,
            "/api/v1/verification": EventType.VERIFICATION_START,
        }

        # Paths to ignore
        self.ignored_paths = {
            "/health",
            "/metrics",
            "/docs",
            "/openapi.json",
            "/favicon.ico",
            "/static/",
            "/api/v1/analytics/",  # Don't track analytics endpoints
        }

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Process request and track analytics."""

        start_time = time.time()

        # Extract request information
        path = request.url.path
        method = request.method
        user_agent = request.headers.get("user-agent", "")
        ip_address = self._get_client_ip(request)
        referrer = request.headers.get("referer")

        # Parse user agent
        device_info = self._parse_user_agent(user_agent)

        # Get session ID from cookies or create one
        session_id = request.cookies.get("session_id")
        if not session_id:
            session_id = str(uuid4())

        # Get user ID if authenticated
        user_id = await self._get_user_id(request)

        # Process request
        response = await call_next(request)

        # Calculate request duration
        duration = int((time.time() - start_time) * 1000)  # milliseconds

        # Track analytics if applicable
        if self._should_track_request(path, method, response.status_code):
            try:
                await self._track_request_event(
                    request=request,
                    response=response,
                    path=path,
                    method=method,
                    user_id=user_id,
                    session_id=session_id,
                    user_agent=user_agent,
                    ip_address=ip_address,
                    referrer=referrer,
                    device_info=device_info,
                    duration=duration,
                )
            except Exception as e:
                logger.warning(f"Failed to track analytics event: {e}")

        # Set session ID cookie if not present
        if not request.cookies.get("session_id"):
            response.set_cookie(
                "session_id",
                session_id,
                max_age=86400 * 30,  # 30 days
                httponly=True,
                secure=True,
                samesite="lax",
            )

        return response

    def _get_client_ip(self, request: Request) -> str:
        """Extract client IP address."""

        # Check for forwarded headers (load balancer, proxy)
        forwarded_for = request.headers.get("x-forwarded-for")
        if forwarded_for:
            return forwarded_for.split(",")[0].strip()

        real_ip = request.headers.get("x-real-ip")
        if real_ip:
            return real_ip

        # Fallback to direct connection
        if hasattr(request, "client") and request.client:
            return request.client.host

        return "unknown"

    def _parse_user_agent(self, user_agent: str) -> dict:
        """Parse user agent string to extract device information."""

        try:
            parsed = parse(user_agent)

            # Determine device type
            if parsed.is_mobile:
                device_type = DeviceType.MOBILE
            elif parsed.is_tablet:
                device_type = DeviceType.TABLET
            else:
                device_type = DeviceType.DESKTOP

            return {
                "device_type": device_type,
                "browser": parsed.browser.family,
                "browser_version": parsed.browser.version_string,
                "os": parsed.os.family,
                "os_version": parsed.os.version_string,
                "is_mobile": parsed.is_mobile,
                "is_tablet": parsed.is_tablet,
                "is_bot": parsed.is_bot,
            }

        except Exception as e:
            logger.warning(f"Failed to parse user agent: {e}")
            return {
                "device_type": DeviceType.DESKTOP,
                "browser": "unknown",
                "os": "unknown",
                "is_mobile": False,
                "is_tablet": False,
                "is_bot": False,
            }

    async def _get_user_id(self, request: Request) -> Optional[str]:
        """Extract user ID from authentication token."""

        try:
            auth_header = request.headers.get("authorization")
            if not auth_header or not auth_header.startswith("Bearer "):
                return None

            token = auth_header.split(" ")[1]
            user = await get_user_from_token(token)
            return str(user.id) if user else None

        except Exception:
            return None

    def _should_track_request(self, path: str, method: str, status_code: int) -> bool:
        """Determine if request should be tracked."""

        # Don't track non-successful requests
        if status_code >= 400:
            return False

        # Don't track ignored paths
        for ignored_path in self.ignored_paths:
            if path.startswith(ignored_path):
                return False

        # Track if explicitly configured or if it's a tracked path
        if self.track_all_requests:
            return True

        # Check if path matches tracked patterns
        for tracked_path in self.tracked_paths:
            if path.startswith(tracked_path):
                return True

        return False

    async def _track_request_event(
        self,
        request: Request,
        response: Response,
        path: str,
        method: str,
        user_id: Optional[str],
        session_id: str,
        user_agent: str,
        ip_address: str,
        referrer: Optional[str],
        device_info: dict,
        duration: int,
    ):
        """Track the analytics event for this request."""

        # Determine event type and name
        event_type, event_name = self._get_event_type_and_name(path, method)

        # Extract additional data from request
        event_data = await self._extract_event_data(request, response, path)

        # Get geographic information (simplified - in production would use IP geolocation)
        country, city = self._get_location_from_ip(ip_address)

        # Track the event
        await analytics_service.track_event(
            event_type=event_type,
            event_name=event_name,
            user_id=user_id,
            session_id=session_id,
            anonymous_id=session_id if not user_id else None,
            property_id=self._extract_property_id(path),
            tour_id=self._extract_tour_id(path),
            event_data=event_data,
            page_url=str(request.url),
            referrer_url=referrer,
            user_agent=user_agent,
            ip_address=ip_address,
            device_type=device_info["device_type"],
            browser=device_info["browser"],
            os=device_info["os"],
            country=country,
            city=city,
            duration=duration,
        )

    def _get_event_type_and_name(self, path: str, method: str) -> tuple:
        """Determine event type and name from path and method."""

        # Check tracked paths
        for tracked_path, event_type in self.tracked_paths.items():
            if path.startswith(tracked_path):
                if event_type == EventType.PROPERTY_VIEW:
                    return event_type, "property_detail_view"
                elif event_type == EventType.PROPERTY_SEARCH:
                    return event_type, "property_search"
                elif event_type == EventType.TOUR_REQUEST:
                    return event_type, "tour_request"
                elif event_type == EventType.USER_LOGIN:
                    return event_type, "user_login"
                elif event_type == EventType.USER_REGISTER:
                    return event_type, "user_register"
                elif event_type == EventType.VERIFICATION_START:
                    return event_type, "verification_start"

        # Default to page view
        return EventType.PAGE_VIEW, f"{method.lower()}_request"

    async def _extract_event_data(
        self, request: Request, response: Response, path: str
    ) -> dict:
        """Extract additional event data from request/response."""

        event_data = {
            "method": request.method,
            "path": path,
            "status_code": response.status_code,
            "query_params": dict(request.query_params),
        }

        # Add request body for POST/PUT requests (be careful with sensitive data)
        if request.method in ["POST", "PUT", "PATCH"]:
            try:
                # Only capture non-sensitive endpoints
                if any(
                    safe_path in path
                    for safe_path in ["/search", "/tours", "/properties"]
                ):
                    body = await request.body()
                    if body:
                        try:
                            event_data["request_body"] = json.loads(body.decode())
                        except (json.JSONDecodeError, UnicodeDecodeError):
                            event_data["request_body_size"] = len(body)
            except Exception:
                pass

        return event_data

    def _extract_property_id(self, path: str) -> Optional[str]:
        """Extract property ID from path if present."""

        # Pattern: /api/v1/properties/{property_id}
        if "/properties/" in path:
            parts = path.split("/properties/")
            if len(parts) > 1:
                property_id = parts[1].split("/")[0].split("?")[0]
                # Validate UUID format (simplified)
                if len(property_id) == 36 and property_id.count("-") == 4:
                    return property_id

        return None

    def _extract_tour_id(self, path: str) -> Optional[str]:
        """Extract tour ID from path if present."""

        # Pattern: /api/v1/tours/{tour_id}
        if "/tours/" in path:
            parts = path.split("/tours/")
            if len(parts) > 1:
                tour_id = parts[1].split("/")[0].split("?")[0]
                # Validate UUID format (simplified)
                if len(tour_id) == 36 and tour_id.count("-") == 4:
                    return tour_id

        return None

    def _get_location_from_ip(self, ip_address: str) -> tuple:
        """Get country and city from IP address."""

        # Simplified implementation - in production would use GeoIP service
        if ip_address in ["127.0.0.1", "localhost", "unknown"]:
            return "DO", "Santo Domingo"  # Default for local development

        # For Dominican IP ranges, return Dominican locations
        # This is a simplified example - real implementation would use GeoIP database
        return "DO", "Santo Domingo"


class PropertyViewTracker:
    """Specialized tracker for property views with additional context."""

    @staticmethod
    async def track_property_view(
        property_id: str,
        user_id: Optional[str],
        session_id: str,
        request: Request,
        view_source: str = "detail_page",
        search_context: Optional[dict] = None,
    ):
        """Track a property view with additional context."""

        try:
            # Parse user agent
            user_agent = request.headers.get("user-agent", "")
            device_info = AnalyticsMiddleware(None)._parse_user_agent(user_agent)

            # Get referrer and determine view source
            referrer = request.headers.get("referer")
            if referrer:
                parsed_referrer = urlparse(referrer)
                if "search" in parsed_referrer.path:
                    view_source = "search_results"
                elif "favorites" in parsed_referrer.path:
                    view_source = "favorites"
                elif "recommendations" in parsed_referrer.path:
                    view_source = "recommendations"

            # Prepare event data
            event_data = {
                "view_source": view_source,
                "referrer_path": urlparse(referrer).path if referrer else None,
                "search_context": search_context,
            }

            # Track the event
            await analytics_service.track_property_view(
                property_id=property_id,
                user_id=user_id,
                session_id=session_id,
                referrer_url=referrer,
                device_type=device_info["device_type"],
                duration=None,  # Will be updated when user leaves page
            )

        except Exception as e:
            logger.warning(f"Failed to track property view: {e}")


class SearchTracker:
    """Specialized tracker for search events."""

    @staticmethod
    async def track_search_event(
        search_query: Optional[str],
        search_filters: dict,
        results_count: int,
        user_id: Optional[str],
        session_id: str,
        search_duration: int,
        user_location: Optional[dict] = None,
    ):
        """Track a search event with detailed context."""

        try:
            # Extract location from filters if not provided
            search_location = None
            if search_filters:
                if "location" in search_filters:
                    search_location = search_filters["location"]
                elif "city" in search_filters:
                    search_location = search_filters["city"]
                elif "province" in search_filters:
                    search_location = search_filters["province"]

            # Track the search
            await analytics_service.track_search(
                search_query=search_query,
                search_filters=search_filters,
                search_location=search_location,
                results_count=results_count,
                user_id=user_id,
                session_id=session_id,
                search_duration=search_duration,
                user_location=user_location,
            )

        except Exception as e:
            logger.warning(f"Failed to track search event: {e}")
