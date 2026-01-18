# Security Implementation Guide
## NiceHouse RD - Security Hardening and Compliance

### Overview

This guide documents the security hardening measures implemented in NiceHouse RD to ensure compliance with Dominican Republic regulations and international security best practices.

### Security Architecture

#### Defense in Depth Strategy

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
│                Load Balancer + TLS                          │
│  • TLS 1.3 termination • DDoS protection                   │
│  • Health checks • SSL/TLS certificates                     │
└─────────────────────┬───────────────────────────────────────┘
                      │
┌─────────────────────▼───────────────────────────────────────┐
│              Application Security Layer                     │
│  • Security scanner middleware • Authentication             │
│  • Authorization • Input validation                         │
└─────────────────────┬───────────────────────────────────────┘
                      │
┌─────────────────────▼───────────────────────────────────────┐
│                 Data Security Layer                         │
│  • Encryption at rest • Field-level encryption             │
│  • Access controls • Audit logging                          │
└─────────────────────────────────────────────────────────────┘
```

### Implementation Details

#### 1. Security Scanner Middleware

**Location**: `apps/api/app/security/scanner.py`

**Features**:
- Real-time threat detection for all API endpoints
- SQL injection pattern matching
- XSS attack prevention
- Path traversal detection
- Command injection protection
- Rate limiting per IP and endpoint
- Suspicious user agent detection

**Configuration**:
```python
# Enable security scanning
SECURITY_SCANNER_ENABLED = True

# Rate limits (requests per time window)
RATE_LIMITS = {
    "/api/auth/login": {"requests": 5, "window": 300},
    "/api/verification/start": {"requests": 3, "window": 3600},
    "/api/chat/send": {"requests": 100, "window": 60},
    "default": {"requests": 1000, "window": 3600}
}

# Blocked IPs (can be updated dynamically)
BLOCKED_IPS = set()
```

**Usage**:
```python
from app.security.middleware import SecurityScannerMiddleware

app.add_middleware(SecurityScannerMiddleware, enabled=True)
```

#### 2. Data Encryption System

**Location**: `apps/api/app/security/encryption.py`

**Features**:
- AES-256 encryption for sensitive data
- Field-level encryption for PII
- Secure key management
- Data masking for display purposes
- Dominican-specific data handling (cedula, phone numbers)

**PII Fields Automatically Encrypted**:
- `cedula_number`
- `passport_number`
- `phone_number`
- `whatsapp_number`
- `full_name`
- `address`
- `document_data`
- `extracted_data`

**Usage**:
```python
from app.security.encryption import pii_encryptor

# Encrypt user data before storage
encrypted_data = pii_encryptor.encrypt_user_pii(user_data)

# Decrypt for processing
decrypted_data = pii_encryptor.decrypt_user_pii(encrypted_data)

# Mask for display
masked_cedula = pii_encryptor.mask_cedula("00112345678")
# Result: "001-****5678"
```

#### 3. Audit Logging System

**Location**: `apps/api/app/security/audit_logger.py`

**Features**:
- Comprehensive audit trail for all security events
- Verification process logging
- Data access tracking
- Administrative action logging
- Compliance with Dominican retention requirements
- Structured logging with JSON format

**Audit Event Types**:
- User authentication events
- Verification process steps
- Data access and modifications
- Security violations
- Administrative actions
- Consent management

**Usage**:
```python
from app.security.audit_logger import audit_logger, AuditEventType

# Log verification event
await audit_logger.log_verification_event(
    event_type=AuditEventType.VERIFICATION_APPROVED,
    verification_id=verification_id,
    user_id=user_id,
    details={"reviewer": admin_id, "score": 95},
    ip_address=request_ip
)

# Log security violation
await audit_logger.log_security_event(
    event_type="sql_injection_attempt",
    user_id=user_id,
    ip_address=client_ip,
    endpoint="/api/properties/search",
    details=scan_results
)
```

#### 4. Dominican Compliance Manager

**Location**: `apps/api/app/security/compliance.py`

**Features**:
- Data retention policy enforcement
- Consent validation
- Privacy notice generation
- Cross-border transfer validation
- Dominican law compliance checking

**Data Retention Periods**:
- Personal identification: 7 years
- Financial records: 5 years
- Biometric data: 1 year
- Location data: 2 years
- Communications: 3 years
- Behavioral data: 1 year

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

### Security Headers Implementation

All API responses include security headers:

```http
X-Content-Type-Options: nosniff
X-Frame-Options: DENY
X-XSS-Protection: 1; mode=block
Strict-Transport-Security: max-age=31536000; includeSubDomains
Referrer-Policy: strict-origin-when-cross-origin
Content-Security-Policy: default-src 'self'
```

### Database Security

#### Encryption at Rest
- All databases encrypted with AES-256
- Automatic key rotation every 90 days
- Separate encryption keys per environment

#### Access Controls
- Database connections use SSL/TLS
- Principle of least privilege for database users
- Regular access reviews and credential rotation
- Database activity monitoring and alerting

#### Query Security
- Parameterized queries only (no dynamic SQL)
- Input validation and sanitization
- SQL injection prevention at application layer
- Database query monitoring and anomaly detection

### API Security

#### Authentication
- JWT tokens with short expiration (15 minutes)
- Refresh token rotation
- Multi-factor authentication for admin accounts
- Account lockout after failed attempts

#### Authorization
- Role-based access control (RBAC)
- Resource-level permissions
- API endpoint protection
- Admin action approval workflows

#### Input Validation
- Schema validation for all inputs
- File upload restrictions and scanning
- Content-type validation
- Size limits and rate limiting

### Monitoring and Alerting

#### Security Monitoring
- Real-time threat detection
- Automated incident response
- Security event correlation
- Behavioral anomaly detection

#### Compliance Monitoring
- Data retention policy enforcement
- Consent expiration tracking
- Access pattern analysis
- Regulatory reporting automation

#### Key Metrics
- Failed authentication attempts
- Security scan violations
- Data access patterns
- Compliance violations

### Incident Response

#### Automated Response
- IP blocking for critical threats
- Account suspension for suspicious activity
- Alert escalation based on severity
- Evidence collection and preservation

#### Manual Response
- Security team notification
- Incident investigation procedures
- Stakeholder communication
- Regulatory notification process

### Testing and Validation

#### Security Testing
- Automated vulnerability scanning
- Penetration testing (quarterly)
- Code security reviews
- Dependency vulnerability monitoring

#### Compliance Testing
- Data retention policy validation
- Consent management testing
- Audit trail verification
- Privacy impact assessments

### Deployment Security

#### Environment Security
- Infrastructure as Code (IaC)
- Secrets management with AWS Secrets Manager
- Network segmentation and VPC isolation
- Regular security updates and patching

#### CI/CD Security
- Security scanning in build pipeline
- Dependency vulnerability checks
- Container image scanning
- Deployment approval workflows

### Maintenance and Updates

#### Regular Tasks
- Security patch management
- Certificate renewal
- Access review and cleanup
- Audit log analysis

#### Compliance Tasks
- Privacy policy updates
- Consent renewal campaigns
- Data retention cleanup
- Regulatory compliance reporting

### Configuration Management

#### Environment Variables
```bash
# Security configuration
SECURITY_SCANNER_ENABLED=true
ENCRYPTION_KEY=<base64-encoded-key>
AUDIT_LOG_LEVEL=INFO
COMPLIANCE_MODE=dominican

# Rate limiting
RATE_LIMIT_ENABLED=true
RATE_LIMIT_REDIS_URL=redis://localhost:6379

# Monitoring
SECURITY_ALERTS_WEBHOOK=<webhook-url>
COMPLIANCE_ALERTS_EMAIL=compliance@nicehouse.rd
```

#### Feature Flags
```python
SECURITY_FEATURES = {
    "scanner_middleware": True,
    "encryption_enabled": True,
    "audit_logging": True,
    "compliance_checks": True,
    "rate_limiting": True,
    "ip_blocking": True
}
```

### Documentation and Training

#### Security Documentation
- Security policies and procedures
- Incident response playbooks
- Compliance checklists
- Security architecture diagrams

#### Staff Training
- Security awareness training
- Dominican privacy law training
- Incident response procedures
- Secure coding practices

---

*This implementation guide is maintained alongside the security codebase and updated with each security enhancement or regulatory change.*