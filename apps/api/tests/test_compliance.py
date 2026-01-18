"""
Tests for Dominican Republic compliance functionality
"""

from datetime import datetime, timedelta

import pytest

from app.security.compliance import (
    DataCategory,
    DominicanComplianceManager,
    ProcessingPurpose,
    dominican_compliance,
)


class TestDominicanComplianceManager:
    """Test Dominican compliance management functionality"""

    @pytest.fixture
    def compliance_manager(self):
        return DominicanComplianceManager()

    def test_retention_policy_initialization(self, compliance_manager):
        """Test that retention policies are properly initialized"""
        policies = compliance_manager.retention_policies

        # Check that all data categories have policies
        assert DataCategory.PERSONAL_IDENTIFICATION in policies
        assert DataCategory.FINANCIAL in policies
        assert DataCategory.BIOMETRIC in policies
        assert DataCategory.LOCATION in policies
        assert DataCategory.COMMUNICATION in policies
        assert DataCategory.BEHAVIORAL in policies

        # Check specific retention periods
        assert (
            policies[DataCategory.PERSONAL_IDENTIFICATION].retention_days == 2555
        )  # 7 years
        assert policies[DataCategory.BIOMETRIC].retention_days == 365  # 1 year
        assert policies[DataCategory.FINANCIAL].retention_days == 1825  # 5 years

    def test_consent_requirements_initialization(self, compliance_manager):
        """Test that consent requirements are properly initialized"""
        requirements = compliance_manager.consent_requirements

        # Check that all processing purposes have requirements
        assert ProcessingPurpose.IDENTITY_VERIFICATION in requirements
        assert ProcessingPurpose.SERVICE_PROVISION in requirements
        assert ProcessingPurpose.FRAUD_PREVENTION in requirements
        assert ProcessingPurpose.MARKETING in requirements
        assert ProcessingPurpose.ANALYTICS in requirements

        # Check specific requirements
        identity_req = requirements[ProcessingPurpose.IDENTITY_VERIFICATION]
        assert identity_req["consent_required"] == True
        assert identity_req["explicit_consent"] == True
        assert identity_req["withdrawal_allowed"] == False  # Required for service

        marketing_req = requirements[ProcessingPurpose.MARKETING]
        assert marketing_req["consent_required"] == True
        assert marketing_req["explicit_consent"] == True
        assert marketing_req["withdrawal_allowed"] == True

    def test_retention_compliance_check_valid(self, compliance_manager):
        """Test retention compliance check for valid data"""
        # Data created 1 year ago (within 7-year limit for personal identification)
        created_date = datetime.utcnow() - timedelta(days=365)

        result = compliance_manager.check_retention_compliance(
            DataCategory.PERSONAL_IDENTIFICATION, created_date
        )

        assert result["compliant"] == True
        assert "expires_at" in result
        assert result["days_until_expiry"] > 0
        assert result["deletion_required"] == True
        assert (
            result["legal_basis"] == "Ley 172-13 sobre Protección de Datos Personales"
        )

    def test_retention_compliance_check_expired(self, compliance_manager):
        """Test retention compliance check for expired data"""
        # Data created 8 years ago (exceeds 7-year limit)
        created_date = datetime.utcnow() - timedelta(days=2920)  # 8 years

        result = compliance_manager.check_retention_compliance(
            DataCategory.PERSONAL_IDENTIFICATION, created_date
        )

        assert result["compliant"] == False
        assert result["reason"] == "Data retention period exceeded"
        assert result["action_required"] == "Delete or anonymize data"
        assert result["expired_days"] > 0

    def test_retention_compliance_biometric_data(self, compliance_manager):
        """Test retention compliance for biometric data (shorter retention)"""
        # Biometric data created 2 years ago (exceeds 1-year limit)
        created_date = datetime.utcnow() - timedelta(days=730)

        result = compliance_manager.check_retention_compliance(
            DataCategory.BIOMETRIC, created_date
        )

        assert result["compliant"] == False
        assert result["action_required"] == "Delete or anonymize data"
        assert result["expired_days"] > 300  # Significantly expired

    def test_consent_validation_valid(self, compliance_manager):
        """Test consent validation for valid consent"""
        consent_data = {
            "consent_given": True,
            "explicit_consent": True,
            "consent_timestamp": datetime.utcnow().isoformat(),
            "data_categories": ["personal_identification", "biometric"],
        }

        result = compliance_manager.validate_consent(
            ProcessingPurpose.IDENTITY_VERIFICATION, consent_data
        )

        assert result["valid"] == True
        assert len(result["issues"]) == 0
        assert result["requirements"]["consent_required"] == True

    def test_consent_validation_missing_consent(self, compliance_manager):
        """Test consent validation when consent is missing"""
        consent_data = {"consent_given": False, "explicit_consent": False}

        result = compliance_manager.validate_consent(
            ProcessingPurpose.MARKETING, consent_data
        )

        assert result["valid"] == False
        assert "Consent required but not provided" in result["issues"]

    def test_consent_validation_missing_explicit_consent(self, compliance_manager):
        """Test consent validation when explicit consent is missing"""
        consent_data = {"consent_given": True, "explicit_consent": False}

        result = compliance_manager.validate_consent(
            ProcessingPurpose.IDENTITY_VERIFICATION, consent_data
        )

        assert result["valid"] == False
        assert "Explicit consent required" in result["issues"]

    def test_consent_validation_old_consent(self, compliance_manager):
        """Test consent validation for old consent"""
        old_timestamp = (datetime.utcnow() - timedelta(days=400)).isoformat()
        consent_data = {
            "consent_given": True,
            "explicit_consent": True,
            "consent_timestamp": old_timestamp,
            "data_categories": ["personal_identification"],
        }

        result = compliance_manager.validate_consent(
            ProcessingPurpose.IDENTITY_VERIFICATION, consent_data
        )

        # Should still be valid but with warning
        assert result["valid"] == True
        assert any("older than 1 year" in issue for issue in result["issues"])

    def test_consent_validation_invalid_categories(self, compliance_manager):
        """Test consent validation with invalid data categories"""
        consent_data = {
            "consent_given": True,
            "explicit_consent": True,
            "data_categories": ["personal_identification", "invalid_category"],
        }

        result = compliance_manager.validate_consent(
            ProcessingPurpose.IDENTITY_VERIFICATION, consent_data
        )

        assert result["valid"] == False
        assert any("invalid_category" in issue for issue in result["issues"])

    def test_privacy_notice_generation(self, compliance_manager):
        """Test privacy notice generation"""
        purposes = [
            ProcessingPurpose.IDENTITY_VERIFICATION,
            ProcessingPurpose.SERVICE_PROVISION,
        ]
        categories = [DataCategory.PERSONAL_IDENTIFICATION, DataCategory.LOCATION]

        notice = compliance_manager.generate_privacy_notice(purposes, categories)

        assert notice["title"] == "Aviso de Privacidad - NiceHouse RD"
        assert "Ley 172-13" in notice["legal_framework"]
        assert notice["controller"]["name"] == "NiceHouse RD"
        assert "privacy@nicehouse.rd" in notice["controller"]["contact"]

        # Check purposes are included
        assert len(notice["purposes"]) == 2
        purpose_values = [p["purpose"] for p in notice["purposes"]]
        assert "identity_verification" in purpose_values
        assert "service_provision" in purpose_values

        # Check data categories are included
        assert len(notice["data_categories"]) == 2
        category_values = [c["category"] for c in notice["data_categories"]]
        assert "personal_identification" in category_values
        assert "location" in category_values

        # Check rights are included
        assert "Derecho de acceso" in notice["rights"]
        assert "Derecho de rectificación" in notice["rights"]
        assert "Derecho de cancelación" in notice["rights"]

        # Check contact information
        assert notice["contact_dpo"] == "dpo@nicehouse.rd"
        assert "DIGEIG" in notice["complaint_authority"]

    def test_cross_border_transfer_adequate_country(self, compliance_manager):
        """Test cross-border transfer to adequate protection country"""
        result = compliance_manager.check_cross_border_transfer("ES")  # Spain

        assert result["allowed"] == True
        assert result["reason"] == "Adequate level of protection"
        assert "Standard contractual clauses recommended" in result["requirements"]

    def test_cross_border_transfer_inadequate_country(self, compliance_manager):
        """Test cross-border transfer to inadequate protection country"""
        result = compliance_manager.check_cross_border_transfer("CN")  # China

        assert result["allowed"] == False
        assert result["reason"] == "Inadequate level of protection"
        assert "Explicit consent required" in result["requirements"]
        assert "Standard contractual clauses mandatory" in result["requirements"]
        assert "Data protection impact assessment required" in result["requirements"]
        assert "Notification to DIGEIG required" in result["requirements"]

    def test_cross_border_transfer_us(self, compliance_manager):
        """Test cross-border transfer to US (special case)"""
        result = compliance_manager.check_cross_border_transfer("US")

        assert result["allowed"] == True
        assert result["reason"] == "Adequate level of protection"

    def test_cross_border_transfer_latin_america(self, compliance_manager):
        """Test cross-border transfer to Latin American countries"""
        # Test Argentina (adequate protection)
        result = compliance_manager.check_cross_border_transfer("AR")
        assert result["allowed"] == True

        # Test Uruguay (adequate protection)
        result = compliance_manager.check_cross_border_transfer("UY")
        assert result["allowed"] == True

        # Test Chile (adequate protection)
        result = compliance_manager.check_cross_border_transfer("CL")
        assert result["allowed"] == True


class TestComplianceIntegration:
    """Integration tests for compliance system"""

    def test_global_compliance_manager(self):
        """Test global compliance manager instance"""
        # Test that global instance works
        result = dominican_compliance.check_retention_compliance(
            DataCategory.PERSONAL_IDENTIFICATION,
            datetime.utcnow() - timedelta(days=365),
        )

        assert "compliant" in result
        assert isinstance(result["compliant"], bool)

    def test_real_world_verification_scenario(self):
        """Test compliance for real-world verification scenario"""
        # Simulate identity verification process
        purposes = [ProcessingPurpose.IDENTITY_VERIFICATION]
        categories = [DataCategory.PERSONAL_IDENTIFICATION, DataCategory.BIOMETRIC]

        # Generate privacy notice
        notice = dominican_compliance.generate_privacy_notice(purposes, categories)
        assert "identity_verification" in [p["purpose"] for p in notice["purposes"]]

        # Check consent requirements
        consent_data = {
            "consent_given": True,
            "explicit_consent": True,
            "consent_timestamp": datetime.utcnow().isoformat(),
            "data_categories": ["personal_identification", "biometric"],
        }

        consent_result = dominican_compliance.validate_consent(
            ProcessingPurpose.IDENTITY_VERIFICATION, consent_data
        )
        assert consent_result["valid"] == True

        # Check retention compliance for new data
        retention_result = dominican_compliance.check_retention_compliance(
            DataCategory.PERSONAL_IDENTIFICATION, datetime.utcnow()
        )
        assert retention_result["compliant"] == True
        assert retention_result["days_until_expiry"] > 2500  # ~7 years

    def test_marketing_compliance_scenario(self):
        """Test compliance for marketing scenario"""
        # Marketing requires explicit consent and allows withdrawal
        consent_data = {
            "consent_given": True,
            "explicit_consent": True,
            "consent_timestamp": datetime.utcnow().isoformat(),
            "data_categories": ["personal_identification", "behavioral"],
        }

        result = dominican_compliance.validate_consent(
            ProcessingPurpose.MARKETING, consent_data
        )

        assert result["valid"] == True
        assert result["requirements"]["withdrawal_allowed"] == True

    def test_fraud_prevention_scenario(self):
        """Test compliance for fraud prevention scenario"""
        # Fraud prevention doesn't require consent (legitimate interest)
        consent_data = {
            "consent_given": False,  # Not required
            "data_categories": ["behavioral", "location"],
        }

        result = dominican_compliance.validate_consent(
            ProcessingPurpose.FRAUD_PREVENTION, consent_data
        )

        assert result["valid"] == True  # No consent required
        assert result["requirements"]["consent_required"] == False
        assert result["requirements"]["legal_basis"] == "Interés legítimo"


class TestComplianceEdgeCases:
    """Test edge cases and error conditions"""

    def test_unknown_data_category(self):
        """Test handling of unknown data category"""
        compliance_manager = DominicanComplianceManager()

        # This should not exist in the enum, but test graceful handling
        result = compliance_manager.retention_policies.get("unknown_category")
        assert result is None

    def test_unknown_processing_purpose(self):
        """Test handling of unknown processing purpose"""
        compliance_manager = DominicanComplianceManager()

        result = compliance_manager.consent_requirements.get("unknown_purpose")
        assert result is None

    def test_edge_case_retention_dates(self):
        """Test edge cases for retention date calculations"""
        compliance_manager = DominicanComplianceManager()

        # Data created exactly at retention limit
        created_date = datetime.utcnow() - timedelta(days=2555)  # Exactly 7 years

        result = compliance_manager.check_retention_compliance(
            DataCategory.PERSONAL_IDENTIFICATION, created_date
        )

        # Should be at the edge of compliance
        assert abs(result.get("days_until_expiry", 0)) <= 1

    def test_future_created_date(self):
        """Test handling of future created dates"""
        compliance_manager = DominicanComplianceManager()

        # Data "created" in the future (edge case)
        future_date = datetime.utcnow() + timedelta(days=30)

        result = compliance_manager.check_retention_compliance(
            DataCategory.PERSONAL_IDENTIFICATION, future_date
        )

        # Should still be compliant with very long retention period
        assert result["compliant"] == True
        assert result["days_until_expiry"] > 2555


class TestCompliancePerformance:
    """Performance tests for compliance checks"""

    def test_retention_check_performance(self):
        """Test performance of retention compliance checks"""
        import time

        compliance_manager = DominicanComplianceManager()
        created_date = datetime.utcnow() - timedelta(days=365)

        start_time = time.time()

        # Run 1000 retention checks
        for _ in range(1000):
            compliance_manager.check_retention_compliance(
                DataCategory.PERSONAL_IDENTIFICATION, created_date
            )

        end_time = time.time()
        total_time = end_time - start_time
        avg_time = total_time / 1000

        # Should be very fast (under 1ms per check)
        assert avg_time < 0.001, f"Retention check too slow: {avg_time:.4f}s per check"

    def test_consent_validation_performance(self):
        """Test performance of consent validation"""
        import time

        compliance_manager = DominicanComplianceManager()
        consent_data = {
            "consent_given": True,
            "explicit_consent": True,
            "consent_timestamp": datetime.utcnow().isoformat(),
            "data_categories": ["personal_identification"],
        }

        start_time = time.time()

        # Run 1000 consent validations
        for _ in range(1000):
            compliance_manager.validate_consent(
                ProcessingPurpose.IDENTITY_VERIFICATION, consent_data
            )

        end_time = time.time()
        total_time = end_time - start_time
        avg_time = total_time / 1000

        # Should be very fast (under 1ms per validation)
        assert (
            avg_time < 0.001
        ), f"Consent validation too slow: {avg_time:.4f}s per validation"
