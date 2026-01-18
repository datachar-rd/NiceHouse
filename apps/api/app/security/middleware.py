"""
Security middleware for automatic endpoint scanning
"""

import logging

from fastapi import HTTPException, Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from .audit_logger import audit_logger
from .scanner import security_scanner

logger = logging.getLogger(__name__)


class SecurityScannerMiddleware(BaseHTTPMiddleware):
    """Middleware to automatically scan all incoming requests"""

    def __init__(self, app, enabled: bool = True):
        super().__init__(app)
        self.enabled = enabled
        self.excluded_paths = {
            "/health",
            "/metrics",
            "/docs",
            "/openapi.json",
            "/favicon.ico",
        }

    async def dispatch(self, request: Request, call_next):
        # Skip scanning for excluded paths
        if not self.enabled or request.url.path in self.excluded_paths:
            return await call_next(request)

        try:
            # For POST/PUT/PATCH requests, read the body first and restore it
            # This prevents the body stream from being consumed before FastAPI can parse it
            body_bytes = None
            if request.method in ["POST", "PUT", "PATCH"]:
                body_bytes = await request.body()

                # Create a new receive function that returns the cached body
                async def receive():
                    return {"type": "http.request", "body": body_bytes}

                # Replace the request's receive with our cached version
                request._receive = receive

            # Perform security scan with pre-read body
            scan_results = await security_scanner.scan_request(request, body_bytes)

            # Log scan results
            if scan_results["threats_detected"]:
                logger.warning(
                    f"Security threats detected: {scan_results['client_ip']} "
                    f"-> {scan_results['endpoint']}: {len(scan_results['threats_detected'])} threats"
                )

                # Log to audit trail
                await audit_logger.log_security_event(
                    event_type="security_scan",
                    user_id=None,  # Will be filled by auth middleware if available
                    ip_address=scan_results["client_ip"],
                    endpoint=scan_results["endpoint"],
                    details=scan_results,
                )

            # Block request if critical threats detected
            if scan_results["blocked"]:
                critical_threats = [
                    t["description"]
                    for t in scan_results["threats_detected"]
                    if t.get("severity") == "critical"
                ]

                return JSONResponse(
                    status_code=403,
                    content={
                        "error": "Request blocked due to security violations",
                        "threats": critical_threats,
                        "request_id": scan_results.get("request_id"),
                    },
                )

            # Add scan results to request state for logging
            request.state.security_scan = scan_results

            # Continue with request processing
            response = await call_next(request)

            # Add security headers to response
            response.headers["X-Content-Type-Options"] = "nosniff"
            response.headers["X-Frame-Options"] = "DENY"
            response.headers["X-XSS-Protection"] = "1; mode=block"
            response.headers["Strict-Transport-Security"] = (
                "max-age=31536000; includeSubDomains"
            )
            response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"

            return response

        except Exception as e:
            logger.error(f"Error in security scanner middleware: {e}")
            # Continue with request if scanner fails
            return await call_next(request)
