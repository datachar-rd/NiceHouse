"""
Audit logging system for security and compliance
Implements comprehensive audit trail for verification processes
"""

import json
import logging
import uuid
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional

from sqlalchemy import Boolean, Column, DateTime, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Session

from ..database import get_db
from ..models.base import BaseModel

logger = logging.getLogger(__name__)


class AuditEventType(Enum):
    """Types of audit events"""

    USER_LOGIN = "user_login"
    USER_LOGOUT = "user_logout"
    USER_REGISTRATION = "user_registration"
    VERIFICATION_STARTED = "verification_started"
    VERIFICATION_DOCUMENT_UPLOADED = "verification_document_uploaded"
    VERIFICATION_SELFIE_UPLOADED = "verification_selfie_uploaded"
    VERIFICATION_APPROVED = "verification_approved"
    VERIFICATION_REJECTED = "verification_rejected"
    VERIFICATION_EXPIRED = "verification_expired"
    DATA_ACCESS = "data_access"
    DATA_MODIFICATION = "data_modification"
    DATA_DELETION = "data_deletion"
    SECURITY_SCAN = "security_scan"
    SECURITY_VIOLATION = "security_violation"
    ADMIN_ACTION = "admin_action"
    CONSENT_GIVEN = "consent_given"
    CONSENT_WITHDRAWN = "consent_withdrawn"
    DATA_EXPORT = "data_export"
    CHAT_MESSAGE_SENT = "chat_message_sent"
    TOUR_SCHEDULED = "tour_scheduled"
    NOTIFICATION_SENT = "notification_sent"


class AuditSeverity(Enum):
    """Severity levels for audit events"""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class AuditLog(BaseModel):
    """Audit log database model"""

    __tablename__ = "audit_logs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    event_type = Column(String(50), nullable=False, index=True)
    severity = Column(String(20), nullable=False, default="medium")
    user_id = Column(UUID(as_uuid=True), nullable=True, index=True)
    session_id = Column(String(100), nullable=True, index=True)
    ip_address = Column(String(45), nullable=True, index=True)
    user_agent = Column(Text, nullable=True)
    endpoint = Column(String(200), nullable=True, index=True)
    method = Column(String(10), nullable=True)
    status_code = Column(Integer, nullable=True)
    resource_type = Column(String(50), nullable=True, index=True)
    resource_id = Column(String(100), nullable=True, index=True)
    action = Column(String(50), nullable=True)
    details = Column(JSONB, nullable=True)
    success = Column(Boolean, nullable=True)
    error_message = Column(Text, nullable=True)
    timestamp = Column(DateTime, nullable=False, default=datetime.utcnow, index=True)

    # Compliance fields
    legal_basis = Column(String(100), nullable=True)
    data_categories = Column(JSONB, nullable=True)
    retention_date = Column(DateTime, nullable=True)


class AuditLogger:
    """Comprehensive audit logging system"""

    def __init__(self):
        self.logger = logging.getLogger("audit")
        # Configure audit logger to write to separate file
        if not self.logger.handlers:
            handler = logging.FileHandler("audit.log")
            formatter = logging.Formatter(
                "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
            )
            handler.setFormatter(formatter)
            self.logger.addHandler(handler)
            self.logger.setLevel(logging.INFO)

    async def log_event(
        self,
        event_type: AuditEventType,
        user_id: Optional[str] = None,
        session_id: Optional[str] = None,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
        endpoint: Optional[str] = None,
        method: Optional[str] = None,
        status_code: Optional[int] = None,
        resource_type: Optional[str] = None,
        resource_id: Optional[str] = None,
        action: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
        success: Optional[bool] = None,
        error_message: Optional[str] = None,
        severity: AuditSeverity = AuditSeverity.MEDIUM,
        legal_basis: Optional[str] = None,
        data_categories: Optional[List[str]] = None,
    ) -> str:
        """Log an audit event"""

        audit_id = str(uuid.uuid4())

        # Create audit log entry
        audit_entry = {
            "id": audit_id,
            "event_type": event_type.value,
            "severity": severity.value,
            "user_id": user_id,
            "session_id": session_id,
            "ip_address": ip_address,
            "user_agent": user_agent,
            "endpoint": endpoint,
            "method": method,
            "status_code": status_code,
            "resource_type": resource_type,
            "resource_id": resource_id,
            "action": action,
            "details": details or {},
            "success": success,
            "error_message": error_message,
            "timestamp": datetime.utcnow().isoformat(),
            "legal_basis": legal_basis,
            "data_categories": data_categories,
        }

        # Log to file
        self.logger.info(json.dumps(audit_entry, default=str))

        # Store in database
        try:
            db = next(get_db())

            # Calculate retention date based on event type
            retention_date = self._calculate_retention_date(event_type)

            audit_log = AuditLog(
                id=audit_id,
                event_type=event_type.value,
                severity=severity.value,
                user_id=user_id,
                session_id=session_id,
                ip_address=ip_address,
                user_agent=user_agent,
                endpoint=endpoint,
                method=method,
                status_code=status_code,
                resource_type=resource_type,
                resource_id=resource_id,
                action=action,
                details=details,
                success=success,
                error_message=error_message,
                legal_basis=legal_basis,
                data_categories=data_categories,
                retention_date=retention_date,
            )

            db.add(audit_log)
            db.commit()

        except Exception as e:
            logger.error(f"Failed to store audit log in database: {e}")

        return audit_id

    def _calculate_retention_date(self, event_type: AuditEventType) -> datetime:
        """Calculate retention date based on event type and Dominican law"""
        base_date = datetime.utcnow()

        # Retention periods per Dominican compliance requirements
        retention_days = {
            AuditEventType.VERIFICATION_STARTED: 2555,  # 7 years
            AuditEventType.VERIFICATION_APPROVED: 2555,  # 7 years
            AuditEventType.VERIFICATION_REJECTED: 2555,  # 7 years
            AuditEventType.VERIFICATION_DOCUMENT_UPLOADED: 2555,  # 7 years
            AuditEventType.VERIFICATION_SELFIE_UPLOADED: 365,  # 1 year (biometric)
            AuditEventType.USER_LOGIN: 1095,  # 3 years
            AuditEventType.USER_LOGOUT: 1095,  # 3 years
            AuditEventType.SECURITY_VIOLATION: 2555,  # 7 years
            AuditEventType.ADMIN_ACTION: 2555,  # 7 years
            AuditEventType.DATA_ACCESS: 1095,  # 3 years
            AuditEventType.DATA_MODIFICATION: 2555,  # 7 years
            AuditEventType.DATA_DELETION: 2555,  # 7 years
            AuditEventType.CONSENT_GIVEN: 2555,  # 7 years
            AuditEventType.CONSENT_WITHDRAWN: 2555,  # 7 years
        }

        days = retention_days.get(event_type, 1095)  # Default 3 years
        return base_date.replace(year=base_date.year + (days // 365))

    async def log_verification_event(
        self,
        event_type: AuditEventType,
        verification_id: str,
        user_id: str,
        details: Dict[str, Any],
        ip_address: Optional[str] = None,
        success: bool = True,
        error_message: Optional[str] = None,
    ) -> str:
        """Log verification-specific audit event"""

        return await self.log_event(
            event_type=event_type,
            user_id=user_id,
            ip_address=ip_address,
            resource_type="verification",
            resource_id=verification_id,
            action=event_type.value,
            details=details,
            success=success,
            error_message=error_message,
            severity=AuditSeverity.HIGH,
            legal_basis="Ley 172-13 - Verificación de identidad",
            data_categories=["personal_identification", "biometric"],
        )

    async def log_security_event(
        self,
        event_type: str,
        user_id: Optional[str],
        ip_address: str,
        endpoint: str,
        details: Dict[str, Any],
        severity: AuditSeverity = AuditSeverity.HIGH,
    ) -> str:
        """Log security-related audit event"""

        return await self.log_event(
            event_type=AuditEventType.SECURITY_VIOLATION,
            user_id=user_id,
            ip_address=ip_address,
            endpoint=endpoint,
            resource_type="security",
            action=event_type,
            details=details,
            success=False,
            severity=severity,
            legal_basis="Seguridad del sistema",
        )

    async def log_data_access(
        self,
        user_id: str,
        resource_type: str,
        resource_id: str,
        action: str,
        ip_address: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
    ) -> str:
        """Log data access event"""

        return await self.log_event(
            event_type=AuditEventType.DATA_ACCESS,
            user_id=user_id,
            ip_address=ip_address,
            resource_type=resource_type,
            resource_id=resource_id,
            action=action,
            details=details,
            success=True,
            severity=AuditSeverity.MEDIUM,
            legal_basis="Acceso legítimo a datos",
        )

    async def log_admin_action(
        self,
        admin_user_id: str,
        action: str,
        target_resource_type: str,
        target_resource_id: str,
        details: Dict[str, Any],
        ip_address: Optional[str] = None,
    ) -> str:
        """Log administrative action"""

        return await self.log_event(
            event_type=AuditEventType.ADMIN_ACTION,
            user_id=admin_user_id,
            ip_address=ip_address,
            resource_type=target_resource_type,
            resource_id=target_resource_id,
            action=action,
            details=details,
            success=True,
            severity=AuditSeverity.HIGH,
            legal_basis="Administración del sistema",
        )

    async def get_audit_trail(
        self,
        user_id: Optional[str] = None,
        resource_type: Optional[str] = None,
        resource_id: Optional[str] = None,
        event_type: Optional[str] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        limit: int = 100,
    ) -> List[Dict[str, Any]]:
        """Retrieve audit trail with filters"""

        try:
            db = next(get_db())
            query = db.query(AuditLog)

            if user_id:
                query = query.filter(AuditLog.user_id == user_id)
            if resource_type:
                query = query.filter(AuditLog.resource_type == resource_type)
            if resource_id:
                query = query.filter(AuditLog.resource_id == resource_id)
            if event_type:
                query = query.filter(AuditLog.event_type == event_type)
            if start_date:
                query = query.filter(AuditLog.timestamp >= start_date)
            if end_date:
                query = query.filter(AuditLog.timestamp <= end_date)

            results = query.order_by(AuditLog.timestamp.desc()).limit(limit).all()

            return [
                {
                    "id": str(result.id),
                    "event_type": result.event_type,
                    "severity": result.severity,
                    "user_id": str(result.user_id) if result.user_id else None,
                    "ip_address": result.ip_address,
                    "endpoint": result.endpoint,
                    "resource_type": result.resource_type,
                    "resource_id": result.resource_id,
                    "action": result.action,
                    "details": result.details,
                    "success": result.success,
                    "timestamp": result.timestamp.isoformat(),
                    "legal_basis": result.legal_basis,
                }
                for result in results
            ]

        except Exception as e:
            logger.error(f"Failed to retrieve audit trail: {e}")
            return []


# Global audit logger instance
audit_logger = AuditLogger()
