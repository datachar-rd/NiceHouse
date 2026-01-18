"""Custom exception classes."""

from typing import Any, Dict, Optional


class NiceHouseError(Exception):
    """Base exception class for NiceHouse API."""

    def __init__(
        self,
        message: str,
        error_code: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
    ):
        self.message = message
        self.error_code = error_code
        self.details = details or {}
        super().__init__(self.message)


class ValidationError(NiceHouseError):
    """Raised when data validation fails."""

    def __init__(
        self,
        message: str,
        field: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
    ):
        super().__init__(message, "VALIDATION_ERROR", details)
        self.field = field


class NotFoundError(NiceHouseError):
    """Raised when a requested resource is not found."""

    def __init__(
        self,
        message: str,
        resource_type: Optional[str] = None,
        resource_id: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
    ):
        super().__init__(message, "NOT_FOUND", details)
        self.resource_type = resource_type
        self.resource_id = resource_id


class UserNotFoundError(NotFoundError):
    """Raised when a user is not found."""

    def __init__(self, message: str, user_id: Optional[str] = None):
        super().__init__(message, "user", user_id)


class PropertyNotFoundError(NotFoundError):
    """Raised when a property is not found."""

    def __init__(self, message: str, property_id: Optional[str] = None):
        super().__init__(message, "property", property_id)


class UserAlreadyExistsError(NiceHouseError):
    """Raised when trying to create a user that already exists."""

    def __init__(self, message: str, field: Optional[str] = None):
        super().__init__(message, "USER_EXISTS")
        self.field = field


class AuthenticationError(NiceHouseError):
    """Raised when authentication fails."""

    def __init__(self, message: str = "Authentication failed"):
        super().__init__(message, "AUTHENTICATION_ERROR")


class AuthorizationError(NiceHouseError):
    """Raised when authorization fails."""

    def __init__(self, message: str = "Insufficient permissions"):
        super().__init__(message, "AUTHORIZATION_ERROR")


class ServiceError(NiceHouseError):
    """Raised when a service operation fails."""

    def __init__(
        self,
        message: str,
        service: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
    ):
        super().__init__(message, "SERVICE_ERROR", details)
        self.service = service


class ExternalServiceError(NiceHouseError):
    """Raised when an external service call fails."""

    def __init__(
        self,
        message: str,
        service: str,
        status_code: Optional[int] = None,
        details: Optional[Dict[str, Any]] = None,
    ):
        super().__init__(message, "EXTERNAL_SERVICE_ERROR", details)
        self.service = service
        self.status_code = status_code


class RateLimitError(NiceHouseError):
    """Raised when rate limit is exceeded."""

    def __init__(
        self, message: str = "Rate limit exceeded", retry_after: Optional[int] = None
    ):
        super().__init__(message, "RATE_LIMIT_EXCEEDED")
        self.retry_after = retry_after


class DatabaseError(NiceHouseError):
    """Raised when database operation fails."""

    def __init__(self, message: str, operation: Optional[str] = None):
        super().__init__(message, "DATABASE_ERROR")
        self.operation = operation


class ConfigurationError(NiceHouseError):
    """Raised when configuration is invalid."""

    def __init__(self, message: str, setting: Optional[str] = None):
        super().__init__(message, "CONFIGURATION_ERROR")
        self.setting = setting


class FileUploadError(NiceHouseError):
    """Raised when file upload fails."""

    def __init__(
        self, message: str, filename: Optional[str] = None, reason: Optional[str] = None
    ):
        super().__init__(message, "FILE_UPLOAD_ERROR")
        self.filename = filename
        self.reason = reason


class ImageProcessingError(NiceHouseError):
    """Raised when image processing fails."""

    def __init__(
        self,
        message: str,
        image_path: Optional[str] = None,
        operation: Optional[str] = None,
    ):
        super().__init__(message, "IMAGE_PROCESSING_ERROR")
        self.image_path = image_path
        self.operation = operation


class BusinessRuleError(NiceHouseError):
    """Raised when business rule validation fails."""

    def __init__(
        self,
        message: str,
        rule: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
    ):
        super().__init__(message, "BUSINESS_RULE_ERROR", details)
        self.rule = rule


class ConflictError(NiceHouseError):
    """Raised when there's a conflict with the current state of the resource."""

    def __init__(
        self,
        message: str,
        resource_type: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
    ):
        super().__init__(message, "CONFLICT_ERROR", details)
        self.resource_type = resource_type
