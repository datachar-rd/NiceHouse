# Dominican Republic Compliance Documentation
## NiceHouse RD - Data Protection and Privacy Compliance

### Legal Framework

This document outlines NiceHouse RD's compliance with Dominican Republic data protection and privacy regulations, primarily:

- **Ley 172-13 sobre Protección de Datos Personales** (Personal Data Protection Law)
- **Ley 53-07 sobre Crímenes y Delitos de Alta Tecnología** (High Technology Crimes Law)
- **Ley 126-02 sobre Comercio Electrónico** (Electronic Commerce Law)
- **Constitución de la República Dominicana** (Articles 44 and 8)

### Data Controller Information

**Entity**: NiceHouse RD  
**Legal Representative**: [To be filled]  
**Address**: Santo Domingo, República Dominicana  
**Contact**: privacy@nicehouse.rd  
**DPO Contact**: dpo@nicehouse.rd  

### Data Processing Activities

#### 1. Identity Verification Processing

**Purpose**: Verification of user identity using Dominican official documents  
**Legal Basis**: Article 13, Ley 172-13 - Legal obligation compliance  
**Data Categories**:
- Personal identification data (name, cedula number, address)
- Biometric data (facial recognition from selfies)
- Document images (cedula front/back, passport)

**Data Sources**: Direct collection from data subjects  
**Recipients**: Internal verification team, authorized third-party verification services  
**Retention Period**: 7 years from verification completion  
**Cross-border Transfers**: None (data processed within Dominican Republic)

**Security Measures**:
- AES-256 encryption for stored documents
- Access controls with role-based permissions
- Audit logging of all verification activities
- Secure document storage in encrypted S3 buckets

#### 2. Real Estate Platform Services

**Purpose**: Provision of real estate search and communication services  
**Legal Basis**: Article 12, Ley 172-13 - Contract execution  
**Data Categories**:
- Contact information (email, phone, WhatsApp)
- Location data (search preferences, property visits)
- Communication data (chat messages, tour requests)
- Behavioral data (search history, property views)

**Data Sources**: Direct collection from users, location services  
**Recipients**: Property owners, real estate agents, service providers  
**Retention Period**: 3 years from last service interaction  
**Cross-border Transfers**: Limited to CDN and cloud services with adequate protection

**Security Measures**:
- End-to-end encryption for chat messages
- Pseudonymization of behavioral analytics data
- Regular security assessments and penetration testing
- Data minimization practices

#### 3. Marketing and Communications

**Purpose**: Direct marketing and promotional communications  
**Legal Basis**: Article 14, Ley 172-13 - Explicit consent  
**Data Categories**:
- Contact preferences (email, WhatsApp, push notifications)
- Marketing preferences and interests
- Engagement metrics

**Data Sources**: Direct collection with explicit consent  
**Recipients**: Internal marketing team, authorized communication service providers  
**Retention Period**: Until consent withdrawal or 2 years of inactivity  
**Cross-border Transfers**: WhatsApp Business API (Meta), Firebase (Google)

**Security Measures**:
- Consent management system with audit trail
- Opt-out mechanisms in all communications
- Regular consent renewal requests
- Secure API integrations with third-party services

### Data Subject Rights Implementation

#### Right of Access (Derecho de Acceso)
- **Implementation**: User dashboard with personal data overview
- **Response Time**: 15 business days maximum
- **Format**: Digital export in JSON/PDF format
- **Verification**: Identity verification required for sensitive data access

#### Right of Rectification (Derecho de Rectificación)
- **Implementation**: Self-service profile editing, support ticket system
- **Response Time**: 5 business days for simple corrections
- **Verification**: Document verification for identity data changes
- **Audit**: All modifications logged in audit trail

#### Right of Cancellation (Derecho de Cancelación)
- **Implementation**: Account deletion functionality with data purging
- **Response Time**: 30 days maximum for complete deletion
- **Exceptions**: Legal retention requirements for verification records
- **Process**: Multi-step confirmation with legal notice

#### Right of Opposition (Derecho de Oposición)
- **Implementation**: Granular consent management system
- **Scope**: Marketing communications, behavioral analytics
- **Exceptions**: Essential service functionality, legal obligations
- **Effect**: Immediate cessation of opposed processing

#### Right to Data Portability (Derecho a la Portabilidad)
- **Implementation**: Data export functionality in structured formats
- **Scope**: User-provided data and derived insights
- **Format**: JSON, CSV, or XML as requested
- **Security**: Encrypted delivery via secure download link

### Security Measures

#### Technical Safeguards

**Encryption**:
- Data at rest: AES-256 encryption for all databases
- Data in transit: TLS 1.3 for all communications
- Application-level: Field-level encryption for PII
- Key management: AWS KMS with regular key rotation

**Access Controls**:
- Multi-factor authentication for all admin accounts
- Role-based access control (RBAC) with principle of least privilege
- Regular access reviews and deprovisioning
- Session management with automatic timeout

**Network Security**:
- Web Application Firewall (WAF) with Dominican-specific rules
- DDoS protection and rate limiting
- Network segmentation and VPC isolation
- Regular vulnerability scanning and penetration testing

**Monitoring and Logging**:
- Comprehensive audit logging for all data access
- Real-time security monitoring and alerting
- Automated threat detection and response
- Regular security incident response drills

#### Organizational Safeguards

**Staff Training**:
- Annual privacy and security training for all employees
- Specialized training for data processing staff
- Regular updates on Dominican privacy law changes
- Incident response training and simulations

**Data Processing Agreements**:
- Contracts with all third-party processors
- Regular compliance audits of service providers
- Data processing impact assessments (DPIA) for high-risk processing
- Vendor security assessments and certifications

**Governance**:
- Privacy by Design principles in all system development
- Regular privacy impact assessments
- Data Protection Officer (DPO) oversight
- Privacy governance committee with executive representation

### Compliance Monitoring

#### Regular Assessments

**Internal Audits**:
- Quarterly compliance reviews
- Annual comprehensive privacy audit
- Continuous monitoring of data processing activities
- Regular review of consent records and retention policies

**External Validation**:
- Annual third-party security assessment
- Legal compliance review by Dominican privacy law experts
- Certification maintenance (ISO 27001, SOC 2)
- Regulatory compliance reporting to DIGEIG

#### Key Performance Indicators

**Privacy Metrics**:
- Data subject request response times
- Consent renewal rates
- Data breach incident count and response time
- Staff training completion rates

**Security Metrics**:
- Security incident frequency and severity
- Vulnerability remediation time
- Access review completion rates
- Encryption coverage percentage

### Incident Response

#### Data Breach Response Plan

**Detection and Assessment** (0-24 hours):
- Automated monitoring alerts security team
- Initial impact assessment and containment
- Preliminary risk evaluation
- Internal incident team activation

**Investigation and Containment** (24-72 hours):
- Detailed forensic investigation
- Full scope and impact assessment
- Containment and remediation measures
- Evidence preservation for regulatory reporting

**Notification and Communication** (72 hours - 30 days):
- DIGEIG notification within 72 hours if high risk
- Data subject notification within 30 days if required
- Internal stakeholder communication
- Public disclosure if legally required

**Recovery and Lessons Learned** (30+ days):
- System restoration and security improvements
- Post-incident review and documentation
- Process improvements and staff training updates
- Regulatory follow-up and compliance verification

### Contact Information

**Data Protection Officer (DPO)**:
- Email: dpo@nicehouse.rd
- Phone: +1-809-XXX-XXXX
- Address: [Physical address in Santo Domingo]

**Privacy Inquiries**:
- Email: privacy@nicehouse.rd
- Online Form: https://nicehouse.rd/privacy-contact
- Response Time: 5 business days maximum

**Regulatory Authority**:
- **DIGEIG** (Dirección General de Ética e Integridad Gubernamental)
- Address: Av. México esq. Leopoldo Navarro, Edificio de Oficinas Gubernamentales Juan Pablo Duarte, piso 9, Santo Domingo
- Phone: 809-200-1349
- Website: https://digeig.gob.do

### Document Control

**Version**: 1.0  
**Effective Date**: [Current Date]  
**Review Date**: [Annual Review Date]  
**Approved By**: [Legal/Compliance Officer]  
**Next Review**: [Date + 1 year]  

**Change Log**:
- v1.0: Initial compliance documentation creation
- [Future versions will be logged here]

---

*This document is maintained in accordance with Dominican Republic privacy law requirements and is subject to regular review and updates as regulations evolve.*