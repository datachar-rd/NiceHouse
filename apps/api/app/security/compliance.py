"""
Dominican Republic compliance utilities
Implements data protection and privacy regulations compliance
"""

import logging
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)


class DataCategory(Enum):
    """Categories of data under Dominican privacy laws"""

    PERSONAL_IDENTIFICATION = "personal_identification"
    FINANCIAL = "financial"
    BIOMETRIC = "biometric"
    LOCATION = "location"
    COMMUNICATION = "communication"
    BEHAVIORAL = "behavioral"


class ProcessingPurpose(Enum):
    """Legal purposes for data processing"""

    IDENTITY_VERIFICATION = "identity_verification"
    SERVICE_PROVISION = "service_provision"
    FRAUD_PREVENTION = "fraud_prevention"
    LEGAL_COMPLIANCE = "legal_compliance"
    MARKETING = "marketing"
    ANALYTICS = "analytics"


@dataclass
class DataRetentionPolicy:
    """Data retention policy configuration"""

    category: DataCategory
    retention_days: int
    deletion_required: bool
    anonymization_allowed: bool
    legal_basis: str


class DominicanComplianceManager:
    """Manages compliance with Dominican Republic data protection laws"""

    def __init__(self):
        self.retention_policies = self._initialize_retention_policies()
        self.consent_requirements = self._initialize_consent_requirements()

    def _initialize_retention_policies(self) -> Dict[DataCategory, DataRetentionPolicy]:
        """Initialize data retention policies per Dominican regulations"""
        return {
            DataCategory.PERSONAL_IDENTIFICATION: DataRetentionPolicy(
                category=DataCategory.PERSONAL_IDENTIFICATION,
                retention_days=2555,  # 7 years for identity documents
                deletion_required=True,
                anonymization_allowed=False,
                legal_basis="Ley 172-13 sobre Protección de Datos Personales",
            ),
            DataCategory.FINANCIAL: DataRetentionPolicy(
                category=DataCategory.FINANCIAL,
                retention_days=1825,  # 5 years for financial records
                deletion_required=True,
                anonymization_allowed=True,
                legal_basis="Ley 172-13 y regulaciones bancarias",
            ),
            DataCategory.BIOMETRIC: DataRetentionPolicy(
                category=DataCategory.BIOMETRIC,
                retention_days=365,  # 1 year for biometric data
                deletion_required=True,
                anonymization_allowed=False,
                legal_basis="Ley 172-13 - datos sensibles",
            ),
            DataCategory.LOCATION: DataRetentionPolicy(
                category=DataCategory.LOCATION,
                retention_days=730,  # 2 years for location data
                deletion_required=True,
                anonymization_allowed=True,
                legal_basis="Ley 172-13 sobre geolocalización",
            ),
            DataCategory.COMMUNICATION: DataRetentionPolicy(
                category=DataCategory.COMMUNICATION,
                retention_days=1095,  # 3 years for communications
                deletion_required=True,
                anonymization_allowed=True,
                legal_basis="Ley 172-13 y Ley de Telecomunicaciones",
            ),
            DataCategory.BEHAVIORAL: DataRetentionPolicy(
                category=DataCategory.BEHAVIORAL,
                retention_days=365,  # 1 year for behavioral data
                deletion_required=True,
                anonymization_allowed=True,
                legal_basis="Ley 172-13 sobre perfilado",
            ),
        }

    def _initialize_consent_requirements(
        self,
    ) -> Dict[ProcessingPurpose, Dict[str, Any]]:
        """Initialize consent requirements per processing purpose"""
        return {
            ProcessingPurpose.IDENTITY_VERIFICATION: {
                "consent_required": True,
                "explicit_consent": True,
                "withdrawal_allowed": False,  # Required for service
                "legal_basis": "Cumplimiento de obligación legal",
                "data_categories": [
                    DataCategory.PERSONAL_IDENTIFICATION,
                    DataCategory.BIOMETRIC,
                ],
            },
            ProcessingPurpose.SERVICE_PROVISION: {
                "consent_required": True,
                "explicit_consent": False,
                "withdrawal_allowed": True,
                "legal_basis": "Ejecución de contrato",
                "data_categories": [
                    DataCategory.PERSONAL_IDENTIFICATION,
                    DataCategory.LOCATION,
                    DataCategory.COMMUNICATION,
                ],
            },
            ProcessingPurpose.FRAUD_PREVENTION: {
                "consent_required": False,
                "explicit_consent": False,
                "withdrawal_allowed": False,
                "legal_basis": "Interés legítimo",
                "data_categories": [
                    DataCategory.PERSONAL_IDENTIFICATION,
                    DataCategory.BEHAVIORAL,
                    DataCategory.LOCATION,
                ],
            },
            ProcessingPurpose.MARKETING: {
                "consent_required": True,
                "explicit_consent": True,
                "withdrawal_allowed": True,
                "legal_basis": "Consentimiento",
                "data_categories": [
                    DataCategory.PERSONAL_IDENTIFICATION,
                    DataCategory.BEHAVIORAL,
                    DataCategory.COMMUNICATION,
                ],
            },
            ProcessingPurpose.ANALYTICS: {
                "consent_required": True,
                "explicit_consent": False,
                "withdrawal_allowed": True,
                "legal_basis": "Interés legítimo",
                "data_categories": [DataCategory.BEHAVIORAL, DataCategory.LOCATION],
            },
        }

    def check_retention_compliance(
        self, data_category: DataCategory, created_date: datetime
    ) -> Dict[str, Any]:
        """Check if data retention is compliant with Dominican law"""
        policy = self.retention_policies.get(data_category)
        if not policy:
            return {
                "compliant": False,
                "reason": "No retention policy defined for category",
                "action_required": "Define retention policy",
            }

        age_days = (datetime.utcnow() - created_date).days
        expires_at = created_date + timedelta(days=policy.retention_days)

        if age_days > policy.retention_days:
            return {
                "compliant": False,
                "reason": "Data retention period exceeded",
                "action_required": "Delete or anonymize data",
                "expired_days": age_days - policy.retention_days,
                "legal_basis": policy.legal_basis,
            }

        days_until_expiry = policy.retention_days - age_days

        return {
            "compliant": True,
            "expires_at": expires_at.isoformat(),
            "days_until_expiry": days_until_expiry,
            "deletion_required": policy.deletion_required,
            "anonymization_allowed": policy.anonymization_allowed,
            "legal_basis": policy.legal_basis,
        }

    def validate_consent(
        self, purpose: ProcessingPurpose, consent_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Validate consent according to Dominican privacy law"""
        requirements = self.consent_requirements.get(purpose)
        if not requirements:
            return {
                "valid": False,
                "reason": "Unknown processing purpose",
                "requirements": None,
            }

        validation_result = {"valid": True, "requirements": requirements, "issues": []}

        # Check if consent is required
        if requirements["consent_required"]:
            if not consent_data.get("consent_given"):
                validation_result["valid"] = False
                validation_result["issues"].append("Consent required but not provided")

        # Check explicit consent requirement
        if requirements["explicit_consent"]:
            if not consent_data.get("explicit_consent"):
                validation_result["valid"] = False
                validation_result["issues"].append("Explicit consent required")

        # Check consent timestamp
        if consent_data.get("consent_timestamp"):
            consent_date = datetime.fromisoformat(consent_data["consent_timestamp"])
            if (datetime.utcnow() - consent_date).days > 365:
                validation_result["issues"].append(
                    "Consent older than 1 year - renewal recommended"
                )

        # Check data categories
        requested_categories = consent_data.get("data_categories", [])
        allowed_categories = [cat.value for cat in requirements["data_categories"]]

        for category in requested_categories:
            if category not in allowed_categories:
                validation_result["valid"] = False
                validation_result["issues"].append(
                    f"Category {category} not allowed for this purpose"
                )

        return validation_result

    def generate_privacy_notice(
        self, purposes: List[ProcessingPurpose], data_categories: List[DataCategory]
    ) -> Dict[str, Any]:
        """Generate privacy notice content for Dominican compliance"""
        notice = {
            "title": "Aviso de Privacidad - NiceHouse RD",
            "legal_framework": "Ley 172-13 sobre Protección de Datos Personales de República Dominicana",
            "controller": {
                "name": "NiceHouse RD",
                "contact": "privacy@nicehouse.rd",
                "address": "Santo Domingo, República Dominicana",
            },
            "purposes": [],
            "data_categories": [],
            "retention_periods": [],
            "rights": [
                "Derecho de acceso a sus datos personales",
                "Derecho de rectificación de datos inexactos",
                "Derecho de cancelación de datos",
                "Derecho de oposición al tratamiento",
                "Derecho a la portabilidad de datos",
                "Derecho a retirar el consentimiento",
            ],
            "contact_dpo": "dpo@nicehouse.rd",
            "complaint_authority": "Dirección General de Ética e Integridad Gubernamental (DIGEIG)",
        }

        # Add purpose details
        for purpose in purposes:
            requirements = self.consent_requirements.get(purpose)
            if requirements:
                notice["purposes"].append(
                    {
                        "purpose": purpose.value,
                        "legal_basis": requirements["legal_basis"],
                        "consent_required": requirements["consent_required"],
                        "withdrawal_allowed": requirements["withdrawal_allowed"],
                    }
                )

        # Add data category details
        for category in data_categories:
            policy = self.retention_policies.get(category)
            if policy:
                notice["data_categories"].append(
                    {
                        "category": category.value,
                        "retention_days": policy.retention_days,
                        "legal_basis": policy.legal_basis,
                    }
                )

        return notice

    def check_cross_border_transfer(self, destination_country: str) -> Dict[str, Any]:
        """Check if cross-border data transfer is allowed"""
        # Dominican Republic follows similar principles to GDPR
        adequate_countries = [
            "ES",
            "FR",
            "DE",
            "IT",
            "PT",  # EU countries
            "US",  # With Privacy Shield equivalent
            "CA",  # Canada
            "AR",
            "UY",
            "CL",  # Latin American countries with adequate protection
        ]

        if destination_country.upper() in adequate_countries:
            return {
                "allowed": True,
                "reason": "Adequate level of protection",
                "requirements": ["Standard contractual clauses recommended"],
            }

        return {
            "allowed": False,
            "reason": "Inadequate level of protection",
            "requirements": [
                "Explicit consent required",
                "Standard contractual clauses mandatory",
                "Data protection impact assessment required",
                "Notification to DIGEIG required",
            ],
        }


# Global compliance manager
dominican_compliance = DominicanComplianceManager()
