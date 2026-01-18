"""
Tests for audit logging functionality
"""

from datetime import datetime, timedelta
from unittest.mock import AsyncMock, Mock, patch

import pytest

from app.security.audit_logger import (
    AuditEventType,
    AuditLog,
    AuditLogger,
    AuditSeverity,
    audit_logger,
)


class TestAuditLogger:
    """Test audit logging functionality"""

    @pytest.fixture
    def logger(self):
        return AuditLogger()

    @pytest.mark.asyncio
    async def test_basic_event_logging(self, logger):
        """Test basic audit event logging"""
        with patch("app.security.audit_logger.get_db") as mock_get_db:
            mock_db = Mock()
            mock_get_db.return_value.__next__ = Mock(return_value=mock_db)

            audit_id = await logger.log_event(
                event_type=AuditEventType.USER_LOGIN,
                user_id="user-123",
                ip_address="192.168.1.100",
                success=True,
            )

            assert audit_id is not None
            assert len(audit_id) > 0

            # Verify database call was made
            mock_db.add.assert_called_once()
            mock_db.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_verification_event_logging(self, logger):
        """Test verification-specific event logging"""
        with patch("app.security.audit_logger.get_db") as mock_get_db:
            mock_db = Mock()
            mock_get_db.return_value.__next__ = Mock(return_value=mock_db)

            verification_details = {
                "document_type": "cedula",
                "verification_score": 95,
                "processing_time": 2.5,
            }

            audit_id = await logger.log_verification_event(
                event_type=AuditEventType.VERIFICATION_APPROVED,
                verification_id="verification-123",
                user_id="user-456",
                details=verification_details,
                ip_address="192.168.1.101",
            )

            assert audit_id is not None

            # Verify the audit log entry was created with correct data
            call_args = mock_db.add.call_args[0][0]
            assert call_args.event_type == AuditEventType.VERIFICATION_APPROVED.value
            assert call_args.user_id == "user-456"
            assert call_args.resource_type == "verification"
            assert call_args.resource_id == "verification-123"
            assert call_args.severity == AuditSeverity.HIGH.value
            assert call_args.legal_basis == "Ley 172-13 - Verificación de identidad"
            assert "personal_identification" in call_args.data_categories
            assert "biometric" in call_args.data_categories

    @pytest.mark.asyncio
    async def test_security_event_logging(self, logger):
        """Test security event logging"""
        with patch("app.security.audit_logger.get_db") as mock_get_db:
            mock_db = Mock()
            mock_get_db.return_value.__next__ = Mock(return_value=mock_db)

            security_details = {
                "threat_type": "sql_injection",
                "blocked": True,
                "pattern_matched": "'; DROP TABLE users; --",
            }

            audit_id = await logger.log_security_event(
                event_type="sql_injection_attempt",
                user_id="user-789",
                ip_address="192.168.1.102",
                endpoint="/api/properties/search",
                details=security_details,
                severity=AuditSeverity.CRITICAL,
            )

            assert audit_id is not None

            # Verify the audit log entry
            call_args = mock_db.add.call_args[0][0]
            assert call_args.event_type == AuditEventType.SECURITY_VIOLATION.value
            assert call_args.severity == AuditSeverity.CRITICAL.value
            assert call_args.success == False
            assert call_args.endpoint == "/api/properties/search"

    @pytest.mark.asyncio
    async def test_data_access_logging(self, logger):
        """Test data access event logging"""
        with patch("app.security.audit_logger.get_db") as mock_get_db:
            mock_db = Mock()
            mock_get_db.return_value.__next__ = Mock(return_value=mock_db)

            access_details = {
                "fields_accessed": ["name", "email", "phone"],
                "access_reason": "user_profile_view",
            }

            audit_id = await logger.log_data_access(
                user_id="user-123",
                resource_type="user_profile",
                resource_id="profile-456",
                action="read",
                ip_address="192.168.1.103",
                details=access_details,
            )

            assert audit_id is not None

            # Verify the audit log entry
            call_args = mock_db.add.call_args[0][0]
            assert call_args.event_type == AuditEventType.DATA_ACCESS.value
            assert call_args.resource_type == "user_profile"
            assert call_args.resource_id == "profile-456"
            assert call_args.action == "read"
            assert call_args.success == True

    @pytest.mark.asyncio
    async def test_admin_action_logging(self, logger):
        """Test administrative action logging"""
        with patch("app.security.audit_logger.get_db") as mock_get_db:
            mock_db = Mock()
            mock_get_db.return_value.__next__ = Mock(return_value=mock_db)

            admin_details = {
                "action_type": "user_verification_override",
                "reason": "Manual review completed",
                "previous_status": "pending",
                "new_status": "approved",
            }

            audit_id = await logger.log_admin_action(
                admin_user_id="admin-123",
                action="verification_override",
                target_resource_type="verification",
                target_resource_id="verification-789",
                details=admin_details,
                ip_address="192.168.1.104",
            )

            assert audit_id is not None

            # Verify the audit log entry
            call_args = mock_db.add.call_args[0][0]
            assert call_args.event_type == AuditEventType.ADMIN_ACTION.value
            assert call_args.user_id == "admin-123"
            assert call_args.resource_type == "verification"
            assert call_args.resource_id == "verification-789"
            assert call_args.severity == AuditSeverity.HIGH.value

    def test_retention_date_calculation(self, logger):
        """Test retention date calculation for different event types"""
        # Test verification events (7 years)
        retention_date = logger._calculate_retention_date(
            AuditEventType.VERIFICATION_APPROVED
        )
        expected_date = datetime.utcnow().replace(year=datetime.utcnow().year + 7)
        assert abs((retention_date - expected_date).days) <= 1

        # Test biometric events (1 year)
        retention_date = logger._calculate_retention_date(
            AuditEventType.VERIFICATION_SELFIE_UPLOADED
        )
        expected_date = datetime.utcnow().replace(year=datetime.utcnow().year + 1)
        assert abs((retention_date - expected_date).days) <= 1

        # Test login events (3 years)
        retention_date = logger._calculate_retention_date(AuditEventType.USER_LOGIN)
        expected_date = datetime.utcnow().replace(year=datetime.utcnow().year + 3)
        assert abs((retention_date - expected_date).days) <= 1

    @pytest.mark.asyncio
    async def test_audit_trail_retrieval(self, logger):
        """Test audit trail retrieval with filters"""
        with patch("app.security.audit_logger.get_db") as mock_get_db:
            mock_db = Mock()
            mock_query = Mock()
            mock_db.query.return_value = mock_query
            mock_query.filter.return_value = mock_query
            mock_query.order_by.return_value = mock_query
            mock_query.limit.return_value = mock_query

            # Mock audit log results
            mock_audit_log = Mock(spec=AuditLog)
            mock_audit_log.id = "audit-123"
            mock_audit_log.event_type = "user_login"
            mock_audit_log.severity = "medium"
            mock_audit_log.user_id = "user-456"
            mock_audit_log.ip_address = "192.168.1.100"
            mock_audit_log.endpoint = "/api/auth/login"
            mock_audit_log.resource_type = "authentication"
            mock_audit_log.resource_id = "session-789"
            mock_audit_log.action = "login"
            mock_audit_log.details = {"success": True}
            mock_audit_log.success = True
            mock_audit_log.timestamp = datetime.utcnow()
            mock_audit_log.legal_basis = "Service provision"

            mock_query.all.return_value = [mock_audit_log]
            mock_get_db.return_value.__next__ = Mock(return_value=mock_db)

            # Test retrieval with filters
            results = await logger.get_audit_trail(
                user_id="user-456", event_type="user_login", limit=50
            )

            assert len(results) == 1
            assert results[0]["event_type"] == "user_login"
            assert results[0]["user_id"] == "user-456"

            # Verify filters were applied
            assert mock_query.filter.call_count >= 2  # user_id and event_type filters

    @pytest.mark.asyncio
    async def test_database_error_handling(self, logger):
        """Test handling of database errors during logging"""
        with patch("app.security.audit_logger.get_db") as mock_get_db:
            # Simulate database error
            mock_get_db.side_effect = Exception("Database connection failed")

            # Should not raise exception, but return audit ID
            audit_id = await logger.log_event(
                event_type=AuditEventType.USER_LOGIN, user_id="user-123"
            )

            assert audit_id is not None  # Should still return ID even if DB fails

    @pytest.mark.asyncio
    async def test_file_logging(self, logger):
        """Test that events are logged to file"""
        with patch.object(logger.logger, "info") as mock_file_log:
            await logger.log_event(
                event_type=AuditEventType.USER_LOGIN,
                user_id="user-123",
                ip_address="192.168.1.100",
            )

            # Verify file logging was called
            mock_file_log.assert_called_once()

            # Verify log content contains expected fields
            log_call_args = mock_file_log.call_args[0][0]
            assert "user_login" in log_call_args
            assert "user-123" in log_call_args
            assert "192.168.1.100" in log_call_args


class TestAuditLogModel:
    """Test audit log database model"""

    def test_audit_log_model_creation(self):
        """Test creating audit log model instance"""
        audit_log = AuditLog(
            event_type="user_login",
            severity="medium",
            user_id="user-123",
            ip_address="192.168.1.100",
            endpoint="/api/auth/login",
            success=True,
        )

        assert audit_log.event_type == "user_login"
        assert audit_log.severity == "medium"
        assert audit_log.user_id == "user-123"
        assert audit_log.ip_address == "192.168.1.100"
        assert audit_log.success == True


class TestAuditIntegration:
    """Integration tests for audit logging system"""

    @pytest.mark.asyncio
    async def test_global_audit_logger(self):
        """Test global audit logger instance"""
        with patch("app.security.audit_logger.get_db") as mock_get_db:
            mock_db = Mock()
            mock_get_db.return_value.__next__ = Mock(return_value=mock_db)

            # Test using global instance
            audit_id = await audit_logger.log_event(
                event_type=AuditEventType.USER_LOGIN, user_id="user-123"
            )

            assert audit_id is not None
            mock_db.add.assert_called_once()

    @pytest.mark.asyncio
    async def test_concurrent_logging(self):
        """Test concurrent audit logging"""
        import asyncio

        with patch("app.security.audit_logger.get_db") as mock_get_db:
            mock_db = Mock()
            mock_get_db.return_value.__next__ = Mock(return_value=mock_db)

            # Create multiple concurrent logging tasks
            tasks = []
            for i in range(10):
                task = audit_logger.log_event(
                    event_type=AuditEventType.USER_LOGIN,
                    user_id=f"user-{i}",
                    ip_address=f"192.168.1.{i}",
                )
                tasks.append(task)

            # Execute all tasks concurrently
            results = await asyncio.gather(*tasks)

            # All should complete successfully
            assert len(results) == 10
            assert all(result is not None for result in results)

            # Database should have been called for each event
            assert mock_db.add.call_count == 10
            assert mock_db.commit.call_count == 10


class TestAuditPerformance:
    """Performance tests for audit logging"""

    @pytest.mark.asyncio
    async def test_logging_performance(self):
        """Test audit logging performance"""
        import time

        with patch("app.security.audit_logger.get_db") as mock_get_db:
            mock_db = Mock()
            mock_get_db.return_value.__next__ = Mock(return_value=mock_db)

            # Measure logging time for 100 events
            start_time = time.time()

            for i in range(100):
                await audit_logger.log_event(
                    event_type=AuditEventType.USER_LOGIN,
                    user_id=f"user-{i}",
                    ip_address="192.168.1.100",
                )

            end_time = time.time()
            total_time = end_time - start_time
            avg_time = total_time / 100

            # Should be under 10ms per log entry
            assert avg_time < 0.01, f"Logging too slow: {avg_time:.4f}s per entry"

    @pytest.mark.asyncio
    async def test_large_details_logging(self):
        """Test logging with large details object"""
        large_details = {
            "large_data": "x" * 10000,  # 10KB of data
            "nested_object": {"level1": {"level2": {"level3": ["item"] * 1000}}},
        }

        with patch("app.security.audit_logger.get_db") as mock_get_db:
            mock_db = Mock()
            mock_get_db.return_value.__next__ = Mock(return_value=mock_db)

            # Should handle large details without issues
            audit_id = await audit_logger.log_event(
                event_type=AuditEventType.DATA_ACCESS,
                user_id="user-123",
                details=large_details,
            )

            assert audit_id is not None
            mock_db.add.assert_called_once()
