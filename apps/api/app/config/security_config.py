"""
Security configuration for NiceHouse RD
"""

import os
from typing import Any, Dict, List

from pydantic_settings import BaseSettings


class SecuritySettings(BaseSettings):
    """Security configuration settings"""

    # Encryption settings
    encryption_key: str = os.getenv("ENCRYPTION_KEY", "")
    encryption_enabled: bool = True

    # Security scanner settings
    security_scanner_enabled: bool = True
    rate_limiting_enabled: bool = True
    ip_blocking_enabled: bool = True

    # Rate limiting configuration
    rate_limits: Dict[str, Dict[str, int]] = {
        "/api/auth/login": {"requests": 5, "window": 300},  # 5 requests per 5 minutes
        "/api/verification/start": {"requests": 3, "window": 3600},  # 3 per hour
        "/api/chat/send": {"requests": 100, "window": 60},  # 100 per minute
        "default": {"requests": 1000, "window": 3600},  # 1000 per hour default
    }

    # Blocked IPs (can be updated dynamically)
    blocked_ips: List[str] = []

    # Security headers
    security_headers: Dict[str, str] = {
        "X-Content-Type-Options": "nosniff",
        "X-Frame-Options": "DENY",
        "X-XSS-Protection": "1; mode=block",
        "Strict-Transport-Security": "max-age=31536000; includeSubDomains",
        "Referrer-Policy": "strict-origin-when-cross-origin",
        "Content-Security-Policy": "default-src 'self'",
    }

    # Audit logging settings
    audit_logging_enabled: bool = True
    audit_log_file: str = "audit.log"
    audit_retention_days: int = 2555  # 7 years for Dominican compliance

    # Compliance settings
    dominican_compliance_enabled: bool = True
    data_retention_enforcement: bool = True
    consent_validation_enabled: bool = True

    class Config:
        extra = "ignore"

    # File upload security
    max_file_size: int = 10 * 1024 * 1024  # 10MB
    allowed_file_types: List[str] = [
        "image/jpeg",
        "image/png",
        "image/gif",
        "image/webp",
        "application/pdf",
        "text/plain",
    ]

    # Password security
    password_min_length: int = 8
    password_require_uppercase: bool = True
    password_require_lowercase: bool = True
    password_require_numbers: bool = True
    password_require_symbols: bool = True
    password_max_age_days: int = 90

    # Session security
    session_timeout_minutes: int = 30
    max_concurrent_sessions: int = 5
    session_encryption_enabled: bool = True

    # MFA settings
    mfa_enabled: bool = False
    mfa_required_for_admin: bool = True
    mfa_backup_codes_count: int = 10

    # API security
    api_key_required: bool = False
    api_rate_limit_per_key: int = 10000  # requests per hour
    api_key_rotation_days: int = 30

    # Monitoring and alerting
    security_alerts_enabled: bool = True
    security_alerts_webhook: str = os.getenv("SECURITY_ALERTS_WEBHOOK", "")
    compliance_alerts_email: str = os.getenv(
        "COMPLIANCE_ALERTS_EMAIL", "compliance@nicehouse.rd"
    )

    # Feature flags for gradual rollout
    feature_flags: Dict[str, bool] = {
        "scanner_middleware": True,
        "encryption_enabled": True,
        "audit_logging": True,
        "compliance_checks": True,
        "rate_limiting": True,
        "ip_blocking": True,
        "security_headers": True,
        "file_upload_scanning": True,
        "password_policy": True,
        "session_security": True,
    }

    class Config:
        env_prefix = "SECURITY_"
        case_sensitive = False


# Global security settings instance
security_settings = SecuritySettings()
