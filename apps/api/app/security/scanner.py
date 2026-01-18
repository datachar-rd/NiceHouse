"""
Security scanner for API endpoints
Implements automated security checks for new endpoints
"""

import hashlib
import json
import logging
import re
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

from fastapi import HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)


class SecurityScanner:
    """Automated security scanner for API endpoints"""

    def __init__(self):
        self.security_rules = self._load_security_rules()
        self.rate_limits = {}
        self.blocked_ips = set()

    def _load_security_rules(self) -> Dict[str, Any]:
        """Load security scanning rules"""
        return {
            "sql_injection_patterns": [
                r"(\bunion\b.*\bselect\b)",
                r"(\bselect\b.*\bfrom\b.*\bwhere\b)",
                r"(\bdrop\b.*\btable\b)",
                r"(\binsert\b.*\binto\b)",
                r"(\bupdate\b.*\bset\b)",
                r"(\bdelete\b.*\bfrom\b)",
                r"(\bexec\b.*\()",
                r"(\bor\b.*\b1\s*=\s*1\b)",
                r"(\band\b.*\b1\s*=\s*1\b)",
            ],
            "xss_patterns": [
                r"<script[^>]*>.*?</script>",
                r"javascript:",
                r"on\w+\s*=",
                r"<iframe[^>]*>",
                r"<object[^>]*>",
                r"<embed[^>]*>",
            ],
            "path_traversal_patterns": [
                r"\.\./",
                r"\.\.\\",
                r"%2e%2e%2f",
                r"%2e%2e\\",
                r"..%2f",
                r"..%5c",
            ],
            "command_injection_patterns": [
                r";\s*(rm|del|format|shutdown)",
                r"\|\s*(nc|netcat|telnet)",
                r"&\s*(wget|curl|powershell)",
                r"`.*`",
                r"\$\(.*\)",
            ],
        }

    async def scan_request(
        self, request: Request, body_bytes: Optional[bytes] = None
    ) -> Dict[str, Any]:
        """
        Scan incoming request for security threats
        Returns scan results with threat level and details

        Args:
            request: The incoming request
            body_bytes: Optional pre-read body bytes (to avoid consuming the stream)
        """
        scan_results = {
            "timestamp": datetime.utcnow().isoformat(),
            "client_ip": self._get_client_ip(request),
            "endpoint": str(request.url.path),
            "method": request.method,
            "threats_detected": [],
            "risk_level": "low",
            "blocked": False,
        }

        # Check if IP is blocked
        if scan_results["client_ip"] in self.blocked_ips:
            scan_results["blocked"] = True
            scan_results["risk_level"] = "critical"
            scan_results["threats_detected"].append(
                {"type": "blocked_ip", "description": "Request from blocked IP address"}
            )
            return scan_results

        # Rate limiting check
        rate_limit_result = await self._check_rate_limit(
            scan_results["client_ip"], scan_results["endpoint"]
        )
        if rate_limit_result["exceeded"]:
            scan_results["threats_detected"].append(
                {
                    "type": "rate_limit_exceeded",
                    "description": f"Rate limit exceeded: {rate_limit_result['current']}/{rate_limit_result['limit']}",
                }
            )
            scan_results["risk_level"] = "high"

        # Scan request parameters
        if request.query_params:
            query_threats = self._scan_parameters(dict(request.query_params))
            scan_results["threats_detected"].extend(query_threats)

        # Scan request body if present (use pre-read body if provided)
        try:
            if request.method in ["POST", "PUT", "PATCH"]:
                body = body_bytes if body_bytes is not None else await request.body()
                if body:
                    body_str = body.decode("utf-8")
                    body_threats = self._scan_content(body_str, "request_body")
                    scan_results["threats_detected"].extend(body_threats)
        except Exception as e:
            logger.warning(f"Error scanning request body: {e}")

        # Scan headers
        header_threats = self._scan_headers(dict(request.headers))
        scan_results["threats_detected"].extend(header_threats)

        # Update risk level based on threats
        if scan_results["threats_detected"]:
            critical_threats = [
                t
                for t in scan_results["threats_detected"]
                if t.get("severity") == "critical"
            ]
            high_threats = [
                t
                for t in scan_results["threats_detected"]
                if t.get("severity") == "high"
            ]

            if critical_threats:
                scan_results["risk_level"] = "critical"
                scan_results["blocked"] = True
            elif high_threats:
                scan_results["risk_level"] = "high"
            elif scan_results["threats_detected"]:
                scan_results["risk_level"] = "medium"

        return scan_results

    def _get_client_ip(self, request: Request) -> str:
        """Extract client IP from request"""
        # Check for forwarded headers first
        forwarded_for = request.headers.get("X-Forwarded-For")
        if forwarded_for:
            return forwarded_for.split(",")[0].strip()

        real_ip = request.headers.get("X-Real-IP")
        if real_ip:
            return real_ip

        return request.client.host if request.client else "unknown"

    async def _check_rate_limit(self, client_ip: str, endpoint: str) -> Dict[str, Any]:
        """Check rate limiting for client IP and endpoint"""
        key = f"{client_ip}:{endpoint}"
        current_time = datetime.utcnow()

        # Default rate limits
        limits = {
            "/api/auth/login": {
                "requests": 5,
                "window": 300,
            },  # 5 requests per 5 minutes
            "/api/verification/start": {"requests": 3, "window": 3600},  # 3 per hour
            "/api/chat/send": {"requests": 100, "window": 60},  # 100 per minute
            "default": {"requests": 1000, "window": 3600},  # 1000 per hour default
        }

        limit_config = limits.get(endpoint, limits["default"])
        window_start = current_time - timedelta(seconds=limit_config["window"])

        if key not in self.rate_limits:
            self.rate_limits[key] = []

        # Clean old requests
        self.rate_limits[key] = [
            req_time for req_time in self.rate_limits[key] if req_time > window_start
        ]

        # Add current request
        self.rate_limits[key].append(current_time)

        current_count = len(self.rate_limits[key])
        exceeded = current_count > limit_config["requests"]

        return {
            "exceeded": exceeded,
            "current": current_count,
            "limit": limit_config["requests"],
            "window": limit_config["window"],
        }

    def _scan_parameters(self, params: Dict[str, str]) -> List[Dict[str, Any]]:
        """Scan URL parameters for threats"""
        threats = []

        for key, value in params.items():
            param_threats = self._scan_content(value, f"parameter_{key}")
            threats.extend(param_threats)

        return threats

    def _scan_content(self, content: str, source: str) -> List[Dict[str, Any]]:
        """Scan content for security threats"""
        threats = []

        # SQL Injection detection
        for pattern in self.security_rules["sql_injection_patterns"]:
            if re.search(pattern, content, re.IGNORECASE):
                threats.append(
                    {
                        "type": "sql_injection",
                        "source": source,
                        "pattern": pattern,
                        "severity": "critical",
                        "description": f"Potential SQL injection detected in {source}",
                    }
                )

        # XSS detection
        for pattern in self.security_rules["xss_patterns"]:
            if re.search(pattern, content, re.IGNORECASE):
                threats.append(
                    {
                        "type": "xss",
                        "source": source,
                        "pattern": pattern,
                        "severity": "high",
                        "description": f"Potential XSS attack detected in {source}",
                    }
                )

        # Path traversal detection
        for pattern in self.security_rules["path_traversal_patterns"]:
            if re.search(pattern, content, re.IGNORECASE):
                threats.append(
                    {
                        "type": "path_traversal",
                        "source": source,
                        "pattern": pattern,
                        "severity": "high",
                        "description": f"Potential path traversal attack detected in {source}",
                    }
                )

        # Command injection detection
        for pattern in self.security_rules["command_injection_patterns"]:
            if re.search(pattern, content, re.IGNORECASE):
                threats.append(
                    {
                        "type": "command_injection",
                        "source": source,
                        "pattern": pattern,
                        "severity": "critical",
                        "description": f"Potential command injection detected in {source}",
                    }
                )

        return threats

    def _scan_headers(self, headers: Dict[str, str]) -> List[Dict[str, Any]]:
        """Scan HTTP headers for threats"""
        threats = []

        # Check for suspicious user agents
        user_agent = headers.get("user-agent", "").lower()
        suspicious_agents = [
            "sqlmap",
            "nikto",
            "nmap",
            "masscan",
            "zap",
            "burp",
            "w3af",
            "skipfish",
            "wpscan",
            "dirb",
            "gobuster",
        ]

        for agent in suspicious_agents:
            if agent in user_agent:
                threats.append(
                    {
                        "type": "suspicious_user_agent",
                        "source": "headers",
                        "severity": "medium",
                        "description": f"Suspicious user agent detected: {agent}",
                    }
                )

        # Check for header injection
        for header_name, header_value in headers.items():
            if "\r" in header_value or "\n" in header_value:
                threats.append(
                    {
                        "type": "header_injection",
                        "source": f"header_{header_name}",
                        "severity": "high",
                        "description": f"Potential header injection in {header_name}",
                    }
                )

        return threats

    def block_ip(self, ip_address: str, reason: str = "Security violation"):
        """Block an IP address"""
        self.blocked_ips.add(ip_address)
        logger.warning(f"Blocked IP {ip_address}: {reason}")

    def unblock_ip(self, ip_address: str):
        """Unblock an IP address"""
        self.blocked_ips.discard(ip_address)
        logger.info(f"Unblocked IP {ip_address}")


# Global scanner instance
security_scanner = SecurityScanner()
