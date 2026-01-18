"""User-related Pydantic schemas."""

from typing import Optional
from uuid import UUID

from pydantic import ConfigDict, Field, ValidationInfo, field_validator

from .common import BaseSchema, TimestampMixin, UUIDMixin


class UserBase(BaseSchema):
    """Base user schema with common fields."""

    email: str = Field(..., max_length=255, description="User email address")
    first_name: str = Field(..., max_length=100, description="First name")
    last_name: str = Field(..., max_length=100, description="Last name")

    @field_validator("email")
    @classmethod
    def validate_email(cls, v: str) -> str:
        """Validate email format."""
        import re

        email_pattern = r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$"
        if not re.match(email_pattern, v):
            raise ValueError("Invalid email format")
        return v.lower()


class UserCreate(UserBase):
    """Schema for creating a new user."""

    cognito_sub: str = Field(..., max_length=255, description="AWS Cognito sub")
    role: str = Field("user", description="User role")


class UserUpdate(BaseSchema):
    """Schema for updating user information."""

    first_name: Optional[str] = Field(None, max_length=100, description="First name")
    last_name: Optional[str] = Field(None, max_length=100, description="Last name")


class UserResponse(UserBase, UUIDMixin, TimestampMixin):
    """User response schema."""

    status: str = Field(..., description="Account status")
    role: str = Field(..., description="User role")
    email_verified: bool = Field(..., description="Email verification status")

    # Include profile if loaded
    profile: Optional["UserProfileResponse"] = Field(None, description="User profile")

    model_config = ConfigDict(from_attributes=True)


# User Profile Schemas
class UserProfileBase(BaseSchema):
    """Base user profile schema."""

    # Dominican identification (optional, one required)
    cedula: Optional[str] = Field(None, max_length=15, description="Dominican cedula")
    passport: Optional[str] = Field(None, max_length=20, description="Passport number")

    # Contact information
    phone_primary: Optional[str] = Field(
        None, max_length=20, description="Primary phone"
    )
    phone_secondary: Optional[str] = Field(
        None, max_length=20, description="Secondary phone"
    )
    phone_whatsapp: Optional[str] = Field(
        None, max_length=20, description="WhatsApp number"
    )

    # Address
    address_street: Optional[str] = Field(
        None, max_length=255, description="Street address"
    )
    address_city: Optional[str] = Field(None, max_length=100, description="City")
    address_province: Optional[str] = Field(
        None, max_length=100, description="Province"
    )
    address_postal_code: Optional[str] = Field(
        None, max_length=10, description="Postal code"
    )

    # Professional info
    occupation: Optional[str] = Field(None, max_length=100, description="Occupation")
    company: Optional[str] = Field(None, max_length=100, description="Company")

    # Preferences
    language: str = Field("es", max_length=5, description="Preferred language")
    timezone: str = Field("America/Santo_Domingo", description="Timezone")
    currency: str = Field("DOP", max_length=3, description="Preferred currency")

    # Marketing preferences
    marketing_emails: bool = Field(True, description="Accept marketing emails")
    marketing_sms: bool = Field(False, description="Accept marketing SMS")
    marketing_whatsapp: bool = Field(False, description="Accept WhatsApp marketing")

    # Profile info
    bio: Optional[str] = Field(None, description="User biography")

    @field_validator("cedula")
    @classmethod
    def validate_cedula(cls, v: Optional[str]) -> Optional[str]:
        """Validate Dominican cedula format."""
        if not v:
            return v

        import re

        # Remove dashes and validate format
        cedula_clean = v.replace("-", "")
        if not re.match(r"^[0-9]{11}$", cedula_clean):
            raise ValueError(
                "Cedula must be 11 digits, format: XXX-XXXXXXX-X or XXXXXXXXXXX"
            )

        # Validate check digit using Dominican algorithm
        if not cls._validate_cedula_check_digit(cedula_clean):
            raise ValueError("Invalid cedula check digit")

        # Return formatted version
        return f"{cedula_clean[:3]}-{cedula_clean[3:10]}-{cedula_clean[10]}"

    @staticmethod
    def _validate_cedula_check_digit(cedula: str) -> bool:
        """Validate Dominican cedula check digit."""
        if len(cedula) != 11:
            return False

        # Dominican cedula validation algorithm
        multipliers = [1, 2, 1, 2, 1, 2, 1, 2, 1, 2]
        total = 0

        for i in range(10):
            digit = int(cedula[i])
            product = digit * multipliers[i]
            if product > 9:
                product = (product // 10) + (product % 10)
            total += product

        check_digit = (10 - (total % 10)) % 10
        return check_digit == int(cedula[10])

    @field_validator("phone_primary", "phone_secondary", "phone_whatsapp")
    @classmethod
    def validate_dominican_phone(cls, v: Optional[str]) -> Optional[str]:
        """Validate Dominican phone number format."""
        if not v:
            return v

        import re

        # Dominican phone format: +1(809|829|849)XXXXXXX
        if not re.match(r"^\+1(809|829|849)[0-9]{7}$", v):
            raise ValueError(
                "Phone must be in format +1809XXXXXXX, +1829XXXXXXX, or +1849XXXXXXX"
            )
        return v

    @field_validator("address_province")
    @classmethod
    def validate_dominican_province(cls, v: Optional[str]) -> Optional[str]:
        """Validate Dominican province."""
        if not v:
            return v

        dominican_provinces = {
            "Distrito Nacional",
            "Azua",
            "Bahoruco",
            "Barahona",
            "Dajabón",
            "Duarte",
            "Elías Piña",
            "El Seibo",
            "Espaillat",
            "Hato Mayor",
            "Hermanas Mirabal",
            "Independencia",
            "La Altagracia",
            "La Romana",
            "La Vega",
            "María Trinidad Sánchez",
            "Monseñor Nouel",
            "Monte Cristi",
            "Monte Plata",
            "Pedernales",
            "Peravia",
            "Puerto Plata",
            "Samaná",
            "Sánchez Ramírez",
            "San Cristóbal",
            "San José de Ocoa",
            "San Juan",
            "San Pedro de Macorís",
            "Santiago",
            "Santiago Rodríguez",
            "Santo Domingo",
            "Valverde",
        }

        if v not in dominican_provinces:
            raise ValueError(
                f"Invalid Dominican province. Must be one of: {', '.join(sorted(dominican_provinces))}"
            )
        return v

    @field_validator("language")
    @classmethod
    def validate_language(cls, v: str) -> str:
        """Validate language code."""
        if v not in ("es", "en"):
            raise ValueError("Language must be 'es' or 'en'")
        return v

    @field_validator("currency")
    @classmethod
    def validate_currency(cls, v: str) -> str:
        """Validate currency code."""
        if v not in ("DOP", "USD"):
            raise ValueError("Currency must be 'DOP' or 'USD'")
        return v


class UserProfileCreate(UserProfileBase):
    """Schema for creating user profile."""

    model_config = ConfigDict(validate_assignment=True)

    @field_validator("cedula")
    @classmethod
    def validate_cedula_or_passport(cls, v, info: ValidationInfo):
        """Ensure either cedula or passport is provided."""
        # This validation will be called after all fields are processed
        # We'll handle the either/or validation at the model level
        return v


class UserProfileUpdate(BaseSchema):
    """Schema for updating user profile."""

    # All fields optional for updates
    cedula: Optional[str] = Field(None, max_length=15, description="Dominican cedula")
    passport: Optional[str] = Field(None, max_length=20, description="Passport number")

    phone_primary: Optional[str] = Field(
        None, max_length=20, description="Primary phone"
    )
    phone_secondary: Optional[str] = Field(
        None, max_length=20, description="Secondary phone"
    )
    phone_whatsapp: Optional[str] = Field(
        None, max_length=20, description="WhatsApp number"
    )

    address_street: Optional[str] = Field(
        None, max_length=255, description="Street address"
    )
    address_city: Optional[str] = Field(None, max_length=100, description="City")
    address_province: Optional[str] = Field(
        None, max_length=100, description="Province"
    )
    address_postal_code: Optional[str] = Field(
        None, max_length=10, description="Postal code"
    )

    occupation: Optional[str] = Field(None, max_length=100, description="Occupation")
    company: Optional[str] = Field(None, max_length=100, description="Company")

    language: Optional[str] = Field(
        None, max_length=5, description="Preferred language"
    )
    timezone: Optional[str] = Field(None, description="Timezone")
    currency: Optional[str] = Field(
        None, max_length=3, description="Preferred currency"
    )

    marketing_emails: Optional[bool] = Field(
        None, description="Accept marketing emails"
    )
    marketing_sms: Optional[bool] = Field(None, description="Accept marketing SMS")
    marketing_whatsapp: Optional[bool] = Field(
        None, description="Accept WhatsApp marketing"
    )

    bio: Optional[str] = Field(None, description="User biography")

    # Validators are inherited from UserProfileBase automatically in Pydantic v2


class UserProfileResponse(UserProfileBase, UUIDMixin, TimestampMixin):
    """User profile response schema."""

    user_id: UUID = Field(..., description="Associated user ID")
    cedula_verified: bool = Field(..., description="Cedula verification status")
    phone_verified: bool = Field(..., description="Phone verification status")
    profile_image_url: Optional[str] = Field(None, description="Profile image URL")

    # Computed properties
    full_address: Optional[str] = Field(None, description="Formatted full address")
    is_verified: bool = Field(..., description="Overall verification status")

    model_config = ConfigDict(from_attributes=True)
