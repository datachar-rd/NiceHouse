"""Pydantic schemas package."""

from .common import *
from .property import *
from .tour import *
from .user import *

__all__ = [
    # Common schemas
    "HealthCheck",
    "ErrorResponse",
    "SuccessResponse",
    "PaginationParams",
    "PaginatedResponse",
    # User schemas
    "UserBase",
    "UserCreate",
    "UserUpdate",
    "UserResponse",
    "UserProfileBase",
    "UserProfileUpdate",
    "UserProfileResponse",
    # Property schemas
    "PropertyBase",
    "PropertyCreate",
    "PropertyUpdate",
    "PropertyResponse",
    "PropertyListResponse",
    "PropertyImageBase",
    "PropertyImageResponse",
    "PropertySearchFilters",
    # Tour schemas
    "TourRequest",
    "TourUpdate",
    "TourConfirmation",
    "TourCancellation",
    "TourResponse",
    "TourWithDetails",
    "TourAvailabilityCreate",
    "TourAvailabilityUpdate",
    "TourAvailabilityResponse",
    "TourFeedbackCreate",
    "TourFeedbackUpdate",
    "TourFeedbackResponse",
    "TourFilters",
    "AvailabilityQuery",
    "AvailabilityResponse",
    "TourStats",
]
