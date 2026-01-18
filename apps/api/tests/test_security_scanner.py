"""
Tests for security scanner functionality
"""

from unittest.mock import AsyncMock, Mock

import pytest
from fastapi import Request
from fastapi.testclient import TestClient

from app.main import app
from app.security.middleware import SecurityScannerMiddleware
from app.security.scanner import SecurityScanner, security_scanner


class TestSecurityScanner:
    """Test security scanner functionality"""

    @pytest.fixture
    def scanner(self):
        return SecurityScanner()

    @pytest.fixture
    def mock_request(self):
        request = Mock(spec=Request)
        request.url.path = "/api/test"
        request.method = "GET"
        request.query_params = {}
        request.headers = {"user-agent": "test-agent"}
        request.client.host = "127.0.0.1"
        request.body = AsyncMock(return_value=b"")
        return request

    @pytest.mark.asyncio
    async def test_clean_request_scan(self, scanner, mock_request):
        """Test scanning a clean request with no threats"""
        result = await scanner.scan_request(mock_request)

        assert result["threats_detected"] == []
        assert result["risk_level"] == "low"
        assert result["blocked"] == False
        assert result["client_ip"] == "127.0.0.1"
        assert result["endpoint"] == "/api/test"

    @pytest.mark.asyncio
    async def test_sql_injection_detection(self, scanner, mock_request):
        """Test SQL injection pattern detection"""
        mock_request.query_params = {"search": "'; DROP TABLE users; --"}

        result = await scanner.scan_request(mock_request)

        assert len(result["threats_detected"]) > 0
        sql_threats = [
            t for t in result["threats_detected"] if t["type"] == "sql_injection"
        ]
        assert len(sql_threats) > 0
        assert result["risk_level"] in ["high", "critical"]

    @pytest.mark.asyncio
    async def test_xss_detection(self, scanner, mock_request):
        """Test XSS attack detection"""
        mock_request.query_params = {"comment": "<script>alert('xss')</script>"}

        result = await scanner.scan_request(mock_request)

        xss_threats = [t for t in result["threats_detected"] if t["type"] == "xss"]
        assert len(xss_threats) > 0
        assert result["risk_level"] in ["medium", "high"]

    @pytest.mark.asyncio
    async def test_path_traversal_detection(self, scanner, mock_request):
        """Test path traversal attack detection"""
        mock_request.query_params = {"file": "../../etc/passwd"}

        result = await scanner.scan_request(mock_request)

        traversal_threats = [
            t for t in result["threats_detected"] if t["type"] == "path_traversal"
        ]
        assert len(traversal_threats) > 0
        assert result["risk_level"] in ["medium", "high"]

    @pytest.mark.asyncio
    async def test_command_injection_detection(self, scanner, mock_request):
        """Test command injection detection"""
        mock_request.query_params = {"cmd": "; rm -rf /"}

        result = await scanner.scan_request(mock_request)

        cmd_threats = [
            t for t in result["threats_detected"] if t["type"] == "command_injection"
        ]
        assert len(cmd_threats) > 0
        assert result["risk_level"] == "critical"
        assert result["blocked"] == True

    @pytest.mark.asyncio
    async def test_suspicious_user_agent_detection(self, scanner, mock_request):
        """Test suspicious user agent detection"""
        mock_request.headers = {"user-agent": "sqlmap/1.0"}

        result = await scanner.scan_request(mock_request)

        agent_threats = [
            t
            for t in result["threats_detected"]
            if t["type"] == "suspicious_user_agent"
        ]
        assert len(agent_threats) > 0
        assert "sqlmap" in agent_threats[0]["description"]

    @pytest.mark.asyncio
    async def test_rate_limiting(self, scanner, mock_request):
        """Test rate limiting functionality"""
        # Simulate multiple requests from same IP
        for i in range(6):  # Exceed login rate limit of 5
            mock_request.url.path = "/api/auth/login"
            result = await scanner.scan_request(mock_request)

        # Last request should trigger rate limit
        rate_limit_threats = [
            t for t in result["threats_detected"] if t["type"] == "rate_limit_exceeded"
        ]
        assert len(rate_limit_threats) > 0
        assert result["risk_level"] == "high"

    @pytest.mark.asyncio
    async def test_blocked_ip(self, scanner, mock_request):
        """Test blocked IP functionality"""
        scanner.block_ip("127.0.0.1", "Test block")

        result = await scanner.scan_request(mock_request)

        assert result["blocked"] == True
        assert result["risk_level"] == "critical"
        blocked_threats = [
            t for t in result["threats_detected"] if t["type"] == "blocked_ip"
        ]
        assert len(blocked_threats) > 0

    @pytest.mark.asyncio
    async def test_header_injection_detection(self, scanner, mock_request):
        """Test header injection detection"""
        mock_request.headers = {"custom-header": "value\r\nInjected: header"}

        result = await scanner.scan_request(mock_request)

        header_threats = [
            t for t in result["threats_detected"] if t["type"] == "header_injection"
        ]
        assert len(header_threats) > 0
        assert result["risk_level"] == "high"

    def test_ip_blocking_and_unblocking(self, scanner):
        """Test IP blocking and unblocking"""
        test_ip = "192.168.1.100"

        # Block IP
        scanner.block_ip(test_ip, "Test block")
        assert test_ip in scanner.blocked_ips

        # Unblock IP
        scanner.unblock_ip(test_ip)
        assert test_ip not in scanner.blocked_ips


class TestSecurityMiddleware:
    """Test security middleware integration"""

    @pytest.fixture
    def client(self):
        return TestClient(app)

    def test_security_headers_added(self, client):
        """Test that security headers are added to responses"""
        response = client.get("/health")

        assert "X-Content-Type-Options" in response.headers
        assert response.headers["X-Content-Type-Options"] == "nosniff"
        assert "X-Frame-Options" in response.headers
        assert response.headers["X-Frame-Options"] == "DENY"
        assert "X-XSS-Protection" in response.headers
        assert "Strict-Transport-Security" in response.headers

    def test_sql_injection_blocked(self, client):
        """Test that SQL injection attempts are blocked"""
        response = client.get("/api/properties/search?query='; DROP TABLE users; --")

        # Should be blocked with 403 status
        assert response.status_code == 403
        assert "security violations" in response.json()["error"].lower()

    def test_xss_attempt_blocked(self, client):
        """Test that XSS attempts are blocked"""
        response = client.post(
            "/api/chat/send", json={"message": "<script>alert('xss')</script>"}
        )

        # Should be blocked or sanitized
        assert response.status_code in [403, 422]  # Blocked or validation error

    def test_excluded_paths_not_scanned(self, client):
        """Test that excluded paths are not scanned"""
        # Health endpoint should not be scanned
        response = client.get("/health")
        assert response.status_code == 200

        # Docs endpoint should not be scanned
        response = client.get("/docs")
        assert response.status_code == 200


class TestSecurityIntegration:
    """Integration tests for security system"""

    @pytest.fixture
    def client(self):
        return TestClient(app)

    def test_verification_endpoint_security(self, client):
        """Test security on verification endpoints"""
        # Test with malicious payload
        malicious_data = {
            "document_number": "'; DROP TABLE identity_verifications; --",
            "document_type": "<script>alert('xss')</script>",
        }

        response = client.post("/api/verification/start", json=malicious_data)

        # Should be blocked or sanitized
        assert response.status_code in [
            403,
            422,
            401,
        ]  # Blocked, validation error, or auth required

    def test_chat_endpoint_security(self, client):
        """Test security on chat endpoints"""
        # Test with command injection attempt
        malicious_message = {"message": "; rm -rf /tmp/*", "conversation_id": "test-id"}

        response = client.post("/api/chat/send", json=malicious_message)

        # Should be blocked
        assert response.status_code in [403, 401]  # Blocked or auth required

    def test_rate_limiting_on_auth(self, client):
        """Test rate limiting on authentication endpoints"""
        # Attempt multiple failed logins
        for i in range(6):  # Exceed rate limit
            response = client.post(
                "/api/auth/login",
                json={"email": "test@example.com", "password": "wrong"},
            )

        # Should be rate limited
        assert response.status_code in [403, 429]  # Blocked or rate limited

    def test_file_upload_security(self, client):
        """Test file upload security"""
        # Test with malicious filename
        files = {"file": ("../../etc/passwd", b"malicious content", "text/plain")}

        response = client.post("/api/verification/upload-document", files=files)

        # Should be blocked or sanitized
        assert response.status_code in [403, 422, 401]


@pytest.mark.asyncio
class TestSecurityPerformance:
    """Performance tests for security scanner"""

    async def test_scanner_performance(self):
        """Test that security scanner doesn't significantly impact performance"""
        import time

        scanner = SecurityScanner()
        request = Mock(spec=Request)
        request.url.path = "/api/test"
        request.method = "GET"
        request.query_params = {}
        request.headers = {"user-agent": "test-agent"}
        request.client.host = "127.0.0.1"
        request.body = AsyncMock(return_value=b"")

        # Measure scanning time
        start_time = time.time()
        for _ in range(100):  # 100 requests
            await scanner.scan_request(request)
        end_time = time.time()

        avg_time = (end_time - start_time) / 100

        # Should be under 10ms per request
        assert avg_time < 0.01, f"Scanner too slow: {avg_time:.4f}s per request"

    async def test_concurrent_scanning(self):
        """Test concurrent request scanning"""
        import asyncio

        scanner = SecurityScanner()

        async def scan_request():
            request = Mock(spec=Request)
            request.url.path = "/api/test"
            request.method = "GET"
            request.query_params = {}
            request.headers = {"user-agent": "test-agent"}
            request.client.host = "127.0.0.1"
            request.body = AsyncMock(return_value=b"")
            return await scanner.scan_request(request)

        # Run 50 concurrent scans
        tasks = [scan_request() for _ in range(50)]
        results = await asyncio.gather(*tasks)

        # All should complete successfully
        assert len(results) == 50
        assert all(isinstance(result, dict) for result in results)
