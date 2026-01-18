# NiceHouse RD Security System

## Overview

This directory contains the comprehensive security implementation for NiceHouse RD, designed to comply with Dominican Republic data protection laws and international security best practices.

## Components

### 1. Security Scanner (`scanner.py`)
- **Purpose**: Real-time threat detection for all API endpoints
- **Features**:
  - SQL injection detection
  - XSS attack prevention
  - Path traversal protection
  - Command injection detection
  - Rate limiting per IP and endpoint
  - Suspicious user agent detection
  - IP blocking capabilities

**Usage**:
```python
from app.security.scanner import security_scanner

# Scan a request
scan_results = await security_scanner.scan_request(request)

# Block an IP
security_scanner.block_ip("192.168.1.100", "Security violation")
```

### 2. Data Encryption (`encryption.py`)
- **Purpose**: Encrypt sensitive data including PII
- **Features**:
  - AES-256 encryption for all sensitive data
  - Field-level encryption for PII
  - Dominican-specific data handling (cedula, phone numbers)
  - Data masking for display purposes
  - Secure key management

**Usage**:
```python
from app.security.encryption import pii_encryptor

# Encrypt user PII
encrypted_data = pii_encryptor.encrypt_user_pii(user_data)

# Decrypt for processing
decrypted_data = pii_encryptor.decrypt_user_pii(encrypted_data)

# Mask for display
masked_cedula = pii_encryptor.mask_cedula("00112345678")
```

### 3. Audit Logging (`audit_logger.py`)
- **Purpose**: Comprehensive audit trail for compliance
- **Features**:
  - All security events logged
  - Verification process tracking
  - Data access logging
  - Administrative action logging
  - Dominican law retention compliance
  - Structured JSON logging

**Usage**:
```python
from app.security.audit_logger import audit_logger, AuditEventType

# Log verification event
await audit_logger.log_verification_event(
    event_type=AuditEventType.VERIFICATION_APPROVED,
    verification_id=verification_id,
    user_id=user_id,
    details={"reviewer": admin_id, "score": 95}
)
```

### 4. Dominican Compliance (`compliance.py`)
- **Purpose**: Ensure compliance with Dominican Republic laws
- **Features**:
  - Data retention policy enforcement
  - Consent validation
  - Privacy notice generation
  - Cross-border transfer validation
  - Ley 172-13 compliance

**Usage**:
```python
from app.security.compliance import dominican_compliance

# Check retention compliance
compliance_check = dominican_compliance.check_retention_compliance(
    DataCategory.PERSONAL_IDENTIFICATION,
    created_date
)

# Validate consent
consent_validation = dominican_compliance.validate_consent(
    ProcessingPurpose.IDENTITY_VERIFICATION,
    consent_data
)
```

### 5. Security Middleware (`middleware.py`)
- **Purpose**: Automatic security scanning for all requests
- **Features**:
  - Automatic threat detection
  - Request blocking for critical threats
  - Security headers injection
  - Audit logging integration

**Usage**:
```python
from app.security.middleware import SecurityScannerMiddleware

# Add to FastAPI app
app.add_middleware(SecurityScannerMiddleware, enabled=True)
```

## Security Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    Internet/Public Access                   │
└─────────────────────┬───────────────────────────────────────┘
                      │
┌─────────────────────▼───────────────────────────────────────┐
│              Web Application Firewall (WAF)                 │
│  • Rate limiting • SQL injection protection                 │
│  • XSS filtering • Geographic blocking                      │
└─────────────────────┬───────────────────────────────────────┘
                      │
┌─────────────────────▼───────────────────────────────────────┐
│              Security Scanner Middleware                    │
│  • Real-time threat detection • Pattern matching           │
│  • IP blocking • Rate limiting                              │
└─────────────────────┬───────────────────────────────────────┘
                      │
┌─────────────────────▼───────────────────────────────────────┐
│                 Data Security Layer                         │
│  • Encryption at rest • Field-level encryption             │
│  • Access controls • Audit logging                          │
└─────────────────────────────────────────────────────────────┘
```

## Configuration

Security settings are managed in `app/config/security_config.py`:

```python
from app.config.security_config import security_settings

# Check if feature is enabled
if security_settings.security_scanner_enabled:
    # Enable security scanning
    pass

# Get rate limits
rate_limits = security_settings.rate_limits
```

## Database Models

### AuditLog
Stores all audit events for compliance:
- Event type and severity
- User and session information
- Resource access details
- Legal basis and data categories
- Retention dates

### SecurityEvents
Real-time security monitoring:
- Threat detection results
- IP blocking events
- Response actions taken

### ComplianceRecords
Dominican law compliance tracking:
- Data categories and purposes
- Consent management
- Retention policies
- Cross-border transfers

## Testing

Comprehensive test suite covers all security components:

```bash
# Run security tests
pytest apps/api/tests/test_security_scanner.py
pytest apps/api/tests/test_encryption.py
pytest apps/api/tests/test_audit_logging.py
pytest apps/api/tests/test_compliance.py

# Validate security implementation
python apps/api/scripts/validate_security_implementation.py
```

## Compliance

### Dominican Republic Laws
- **Ley 172-13**: Personal Data Protection Law
- **Ley 53-07**: High Technology Crimes Law
- **Ley 126-02**: Electronic Commerce Law

### Data Retention Periods
- Personal identification: 7 years
- Financial records: 5 years
- Biometric data: 1 year
- Location data: 2 years
- Communications: 3 years
- Behavioral data: 1 year

### Data Subject Rights
- Right of access (Derecho de Acceso)
- Right of rectification (Derecho de Rectificación)
- Right of cancellation (Derecho de Cancelación)
- Right of opposition (Derecho de Oposición)
- Right to data portability (Derecho a la Portabilidad)

## Monitoring and Alerting

### Security Metrics
- Failed authentication attempts
- Security scan violations
- Data access patterns
- Compliance violations

### Automated Alerts
- Critical security threats
- Compliance violations
- Data retention expiration
- Suspicious activity patterns

## Deployment

### Environment Variables
```bash
# Security configuration
SECURITY_SCANNER_ENABLED=true
ENCRYPTION_KEY=<base64-encoded-key>
AUDIT_LOG_LEVEL=INFO
COMPLIANCE_MODE=dominican

# Monitoring
SECURITY_ALERTS_WEBHOOK=<webhook-url>
COMPLIANCE_ALERTS_EMAIL=compliance@nicehouse.rd
```

### Production Checklist
- [ ] Encryption keys properly configured
- [ ] Security scanner enabled
- [ ] Audit logging configured
- [ ] Compliance checks enabled
- [ ] Rate limiting configured
- [ ] Security headers enabled
- [ ] Monitoring and alerting setup
- [ ] Database migrations applied
- [ ] Security tests passing

## Maintenance

### Regular Tasks
- Security patch management
- Certificate renewal
- Access review and cleanup
- Audit log analysis
- Compliance reporting

### Compliance Tasks
- Privacy policy updates
- Consent renewal campaigns
- Data retention cleanup
- Regulatory compliance reporting

## Support

For security-related issues:
- **Security Team**: security@nicehouse.rd
- **DPO**: dpo@nicehouse.rd
- **Compliance**: compliance@nicehouse.rd

For regulatory compliance:
- **DIGEIG**: Dirección General de Ética e Integridad Gubernamental
- **Phone**: 809-200-1349
- **Website**: https://digeig.gob.do