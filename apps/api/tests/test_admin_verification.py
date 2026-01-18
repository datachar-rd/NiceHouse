"""Tests for admin verification endpoints."""

from datetime import datetime, timedelta
from unittest.mock import AsyncMock, patch
from uuid import uuid4

import pytest
from fastapi import status
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.models.verification import (
    IdentityVerification,
    VerificationAudit,
    VerificationStatus,
    VerificationType,
)


class TestAdminVerificationEndpoints:
    """Test admin verification management endpoints."""

    @pytest.fixture
    async def admin_user(self, db_session: AsyncSession) -> User:
        """Create admin user for testing."""
        admin = User(
            id=uuid4(),
            email="admin@nicehouse.com",
            full_name="Admin User",
            is_admin=True,
            is_verified=True,
        )
        db_session.add(admin)
        await db_session.commit()
        return admin

    @pytest.fixture
    async def regular_user(self, db_session: AsyncSession) -> User:
        """Create regular user for testing."""
        user = User(
            id=uuid4(),
            email="user@example.com",
            full_name="Regular User",
            is_admin=False,
            is_verified=False,
        )
        db_session.add(user)
        await db_session.commit()
        return user

    @pytest.fixture
    async def sample_verification(
        self, db_session: AsyncSession, regular_user: User
    ) -> IdentityVerification:
        """Create sample verification for testing."""
        verification = IdentityVerification(
            id=uuid4(),
            user_id=regular_user.id,
            verification_type=VerificationType.CEDULA,
            document_number="12345678901",
            verification_status=VerificationStatus.UNDER_REVIEW,
            face_match_score=0.85,
            processing_attempts=1,
        )
        db_session.add(verification)
        await db_session.commit()
        return verification

    async def test_get_verification_stats_success(
        self,
        client: AsyncClient,
        admin_user: User,
        sample_verification: IdentityVerification,
    ):
        """Test getting verification statistics."""
        with patch("app.auth.dependencies.get_current_user", return_value=admin_user):
            response = await client.get("/api/v1/admin/verification/stats")

        assert response.status_code == status.HTTP_200_OK
        data = response.json()

        assert "total_verifications" in data
        assert "pending_count" in data
        assert "approval_rate" in data
        assert "average_processing_time_hours" in data
        assert "growth_rate" in data

    async def test_get_verification_stats_requires_admin(
        self, client: AsyncClient, regular_user: User
    ):
        """Test that stats endpoint requires admin permissions."""
        with patch("app.auth.dependencies.get_current_user", return_value=regular_user):
            response = await client.get("/api/v1/admin/verification/stats")

        assert response.status_code == status.HTTP_403_FORBIDDEN

    async def test_get_pending_verifications_success(
        self,
        client: AsyncClient,
        admin_user: User,
        sample_verification: IdentityVerification,
    ):
        """Test getting pending verifications."""
        with patch("app.auth.dependencies.get_current_user", return_value=admin_user):
            response = await client.get("/api/v1/admin/verification/pending")

        assert response.status_code == status.HTTP_200_OK
        data = response.json()

        assert "verifications" in data
        assert "total" in data
        assert "limit" in data
        assert "offset" in data

        if data["verifications"]:
            verification = data["verifications"][0]
            assert "id" in verification
            assert "user_name" in verification
            assert "priority" in verification

    async def test_get_pending_verifications_with_filters(
        self,
        client: AsyncClient,
        admin_user: User,
        sample_verification: IdentityVerification,
    ):
        """Test getting pending verifications with filters."""
        with patch("app.auth.dependencies.get_current_user", return_value=admin_user):
            response = await client.get(
                "/api/v1/admin/verification/pending",
                params={
                    "status": "under_review",
                    "verification_type": "cedula",
                    "limit": 10,
                },
            )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["limit"] == 10

    async def test_get_verification_details_success(
        self,
        client: AsyncClient,
        admin_user: User,
        sample_verification: IdentityVerification,
    ):
        """Test getting detailed verification information."""
        with patch("app.auth.dependencies.get_current_user", return_value=admin_user):
            response = await client.get(
                f"/api/v1/admin/verification/{sample_verification.id}/details"
            )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()

        assert "verification" in data
        assert "user" in data
        assert "audit_trail" in data
        assert "risk_assessment" in data

        risk_assessment = data["risk_assessment"]
        assert "risk_score" in risk_assessment
        assert "risk_level" in risk_assessment
        assert "risk_factors" in risk_assessment

    async def test_get_verification_details_not_found(
        self, client: AsyncClient, admin_user: User
    ):
        """Test getting details for non-existent verification."""
        fake_id = uuid4()

        with patch("app.auth.dependencies.get_current_user", return_value=admin_user):
            response = await client.get(f"/api/v1/admin/verification/{fake_id}/details")

        assert response.status_code == status.HTTP_404_NOT_FOUND

    async def test_approve_verification_success(
        self,
        client: AsyncClient,
        admin_user: User,
        sample_verification: IdentityVerification,
    ):
        """Test approving a verification."""
        with patch("app.auth.dependencies.get_current_user", return_value=admin_user):
            response = await client.post(
                f"/api/v1/admin/verification/{sample_verification.id}/approve",
                json={"notes": "All documents verified successfully"},
            )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["success"] is True
        assert "message" in data

    async def test_approve_verification_already_approved(
        self,
        client: AsyncClient,
        admin_user: User,
        db_session: AsyncSession,
        sample_verification: IdentityVerification,
    ):
        """Test approving an already approved verification."""
        # Set verification as already approved
        sample_verification.verification_status = VerificationStatus.APPROVED
        await db_session.commit()

        with patch("app.auth.dependencies.get_current_user", return_value=admin_user):
            response = await client.post(
                f"/api/v1/admin/verification/{sample_verification.id}/approve",
                json={"notes": "Test"},
            )

        assert response.status_code == status.HTTP_400_BAD_REQUEST

    async def test_reject_verification_success(
        self,
        client: AsyncClient,
        admin_user: User,
        sample_verification: IdentityVerification,
    ):
        """Test rejecting a verification."""
        with patch("app.auth.dependencies.get_current_user", return_value=admin_user):
            response = await client.post(
                f"/api/v1/admin/verification/{sample_verification.id}/reject",
                json={
                    "reason": "Documento no legible",
                    "notes": "La calidad de la imagen es insuficiente",
                },
            )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["success"] is True

    async def test_reject_verification_without_reason(
        self,
        client: AsyncClient,
        admin_user: User,
        sample_verification: IdentityVerification,
    ):
        """Test rejecting verification without providing reason."""
        with patch("app.auth.dependencies.get_current_user", return_value=admin_user):
            response = await client.post(
                f"/api/v1/admin/verification/{sample_verification.id}/reject",
                json={"notes": "Some notes"},
            )

        assert response.status_code == status.HTTP_400_BAD_REQUEST

    async def test_request_additional_documents_success(
        self,
        client: AsyncClient,
        admin_user: User,
        sample_verification: IdentityVerification,
    ):
        """Test requesting additional documents."""
        with patch("app.auth.dependencies.get_current_user", return_value=admin_user):
            response = await client.post(
                f"/api/v1/admin/verification/{sample_verification.id}/request-additional",
                json={
                    "reason": "Necesitamos documentos adicionales",
                    "notes": "Por favor proporcione una foto más clara",
                },
            )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["success"] is True

    async def test_get_audit_trail_success(
        self,
        client: AsyncClient,
        admin_user: User,
        sample_verification: IdentityVerification,
        db_session: AsyncSession,
    ):
        """Test getting audit trail."""
        # Create audit entry
        audit = VerificationAudit(
            verification_id=sample_verification.id,
            action="approved",
            actor_id=admin_user.id,
            actor_type="admin",
            previous_status="under_review",
            new_status="approved",
            details={"notes": "Test approval"},
        )
        db_session.add(audit)
        await db_session.commit()

        with patch("app.auth.dependencies.get_current_user", return_value=admin_user):
            response = await client.get("/api/v1/admin/verification/audit")

        assert response.status_code == status.HTTP_200_OK
        data = response.json()

        assert "entries" in data
        assert "total" in data

        if data["entries"]:
            entry = data["entries"][0]
            assert "id" in entry
            assert "action" in entry
            assert "actorName" in entry
            assert "createdAt" in entry

    async def test_get_audit_trail_with_filters(
        self, client: AsyncClient, admin_user: User
    ):
        """Test getting audit trail with filters."""
        with patch("app.auth.dependencies.get_current_user", return_value=admin_user):
            response = await client.get(
                "/api/v1/admin/verification/audit",
                params={
                    "action": "approved",
                    "actor_type": "admin",
                    "date_range": "30d",
                    "limit": 20,
                },
            )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["limit"] == 20

    async def test_export_audit_trail_csv(self, client: AsyncClient, admin_user: User):
        """Test exporting audit trail as CSV."""
        with patch("app.auth.dependencies.get_current_user", return_value=admin_user):
            response = await client.get(
                "/api/v1/admin/verification/audit/export", params={"format": "csv"}
            )

        assert response.status_code == status.HTTP_200_OK
        assert response.headers["content-type"] == "text/csv; charset=utf-8"

    async def test_get_verification_analytics_success(
        self, client: AsyncClient, admin_user: User
    ):
        """Test getting verification analytics."""
        with patch("app.auth.dependencies.get_current_user", return_value=admin_user):
            response = await client.get(
                "/api/v1/admin/verification/analytics", params={"period": "30d"}
            )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()

        assert "overview" in data
        assert "trends" in data
        assert "performance" in data
        assert "compliance" in data

        overview = data["overview"]
        assert "totalVerifications" in overview
        assert "approvalRate" in overview
        assert "averageProcessingTime" in overview
        assert "growthRate" in overview

        trends = data["trends"]
        assert "daily" in trends

        performance = data["performance"]
        assert "averageProcessingTimeByType" in performance
        assert "approvalRateByType" in performance
        assert "rejectionReasons" in performance

        compliance = data["compliance"]
        assert "slaCompliance" in compliance
        assert "overdueVerifications" in compliance
        assert "riskDistribution" in compliance

    async def test_generate_verification_report_pdf(
        self, client: AsyncClient, admin_user: User
    ):
        """Test generating verification report as PDF."""
        with patch("app.auth.dependencies.get_current_user", return_value=admin_user):
            response = await client.get(
                "/api/v1/admin/verification/reports/summary",
                params={"format": "pdf", "period": "30d"},
            )

        assert response.status_code == status.HTTP_200_OK
        assert response.headers["content-type"] == "application/pdf"

    async def test_calculate_risk_score(self):
        """Test risk score calculation."""
        from app.routers.admin_verification import calculate_risk_score

        # Create mock verification with high risk factors
        verification = IdentityVerification(
            face_match_score=0.5,  # Low face match
            processing_attempts=3,  # Multiple attempts
            created_at=datetime.utcnow() - timedelta(days=35),  # Old submission
        )

        risk_score = calculate_risk_score(verification)

        assert 0.0 <= risk_score <= 1.0
        assert risk_score > 0.5  # Should be high risk

    async def test_get_risk_level(self):
        """Test risk level determination."""
        from app.routers.admin_verification import get_risk_level

        assert get_risk_level(0.2) == "low"
        assert get_risk_level(0.5) == "medium"
        assert get_risk_level(0.8) == "high"

    async def test_get_risk_factors(self):
        """Test risk factors identification."""
        from app.routers.admin_verification import get_risk_factors

        verification = IdentityVerification(
            face_match_score=0.5,
            processing_attempts=3,
            created_at=datetime.utcnow() - timedelta(days=35),
        )

        factors = get_risk_factors(verification)

        assert isinstance(factors, list)
        assert len(factors) > 0
        assert any("Low face match confidence" in factor for factor in factors)
        assert any("Multiple processing attempts" in factor for factor in factors)
        assert any("Old verification submission" in factor for factor in factors)

    async def test_admin_endpoints_require_authentication(self, client: AsyncClient):
        """Test that admin endpoints require authentication."""
        endpoints = [
            "/api/v1/admin/verification/stats",
            "/api/v1/admin/verification/pending",
            "/api/v1/admin/verification/audit",
            "/api/v1/admin/verification/analytics",
        ]

        for endpoint in endpoints:
            response = await client.get(endpoint)
            assert response.status_code in [
                status.HTTP_401_UNAUTHORIZED,
                status.HTTP_403_FORBIDDEN,
            ]

    async def test_non_admin_user_access_denied(
        self, client: AsyncClient, regular_user: User
    ):
        """Test that non-admin users are denied access."""
        with patch("app.auth.dependencies.get_current_user", return_value=regular_user):
            response = await client.get("/api/v1/admin/verification/stats")

        assert response.status_code == status.HTTP_403_FORBIDDEN
        data = response.json()
        assert data["error_code"] == "INSUFFICIENT_PERMISSIONS"
