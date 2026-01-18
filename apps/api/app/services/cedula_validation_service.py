"""
Dominican Republic cédula validation service.
Implements comprehensive validation including format, check digit, and data consistency checks.
"""

import logging
import re
from dataclasses import dataclass
from datetime import date, datetime
from typing import Any, Dict, Optional, Tuple

from ..utils.exceptions import NiceHouseError

logger = logging.getLogger(__name__)


class CedulaValidationError(NiceHouseError):
    """Cédula validation errors."""

    error_code = "CEDULA_VALIDATION_ERROR"


@dataclass
class CedulaValidationResult:
    """Result of cédula validation."""

    is_valid: bool
    cedula_number: str
    formatted_cedula: str
    check_digit_valid: bool
    format_valid: bool
    expected_check_digit: Optional[str]
    actual_check_digit: Optional[str]
    validation_score: float
    issues: list[str]
    details: Dict[str, Any]


class DominicanCedulaValidator:
    """Dominican Republic cédula validator."""

    # Valid province codes for Dominican Republic
    VALID_PROVINCE_CODES = {
        "001": "Distrito Nacional",
        "002": "Azua",
        "003": "Baoruco",
        "004": "Barahona",
        "005": "Dajabón",
        "006": "Duarte",
        "007": "Elías Piña",
        "008": "El Seibo",
        "009": "Espaillat",
        "010": "Independencia",
        "011": "La Altagracia",
        "012": "La Romana",
        "013": "La Vega",
        "014": "María Trinidad Sánchez",
        "015": "Monte Cristi",
        "016": "Pedernales",
        "017": "Peravia",
        "018": "Puerto Plata",
        "019": "Hermanas Mirabal",
        "020": "Samaná",
        "021": "San Cristóbal",
        "022": "San Juan",
        "023": "San Pedro de Macorís",
        "024": "Sánchez Ramírez",
        "025": "Santiago",
        "026": "Santiago Rodríguez",
        "027": "Valverde",
        "028": "Monseñor Nouel",
        "029": "Monte Plata",
        "030": "Hato Mayor",
        "031": "San José de Ocoa",
        "032": "Santo Domingo",
    }

    def validate_cedula(self, cedula: str) -> CedulaValidationResult:
        """
        Comprehensive validation of Dominican cédula.

        Args:
            cedula: Cédula number to validate

        Returns:
            CedulaValidationResult with validation details
        """

        issues = []
        details = {}
        validation_score = 1.0

        # Clean and format cédula
        original_cedula = cedula
        clean_cedula = self._clean_cedula(cedula)
        formatted_cedula = self._format_cedula(clean_cedula)

        details["original_input"] = original_cedula
        details["cleaned_cedula"] = clean_cedula
        details["formatted_cedula"] = formatted_cedula

        # Basic format validation
        format_valid = self._validate_format(clean_cedula)
        if not format_valid:
            issues.append("Invalid cédula format - must be 11 digits")
            validation_score -= 0.5

        details["format_valid"] = format_valid

        # Check digit validation
        check_digit_valid = False
        expected_check_digit = None
        actual_check_digit = None

        if format_valid:
            check_digit_valid, expected_check_digit, actual_check_digit = (
                self._validate_check_digit(clean_cedula)
            )
            if not check_digit_valid:
                issues.append(
                    f"Invalid check digit - expected {expected_check_digit}, got {actual_check_digit}"
                )
                validation_score -= 0.3

        details["check_digit_validation"] = {
            "valid": check_digit_valid,
            "expected": expected_check_digit,
            "actual": actual_check_digit,
        }

        # Province code validation
        if format_valid:
            province_valid, province_name = self._validate_province_code(clean_cedula)
            if not province_valid:
                issues.append("Invalid province code")
                validation_score -= 0.1
            else:
                details["province"] = {"code": clean_cedula[:3], "name": province_name}

        # Sequential number validation
        if format_valid:
            sequence_valid = self._validate_sequence_number(clean_cedula)
            if not sequence_valid:
                issues.append("Invalid sequence number")
                validation_score -= 0.1

        details["sequence_validation"] = {
            "valid": sequence_valid if format_valid else False,
            "sequence_number": clean_cedula[3:10] if format_valid else None,
        }

        # Overall validation
        is_valid = format_valid and check_digit_valid
        validation_score = max(0.0, validation_score)

        return CedulaValidationResult(
            is_valid=is_valid,
            cedula_number=clean_cedula,
            formatted_cedula=formatted_cedula,
            check_digit_valid=check_digit_valid,
            format_valid=format_valid,
            expected_check_digit=expected_check_digit,
            actual_check_digit=actual_check_digit,
            validation_score=validation_score,
            issues=issues,
            details=details,
        )

    def _clean_cedula(self, cedula: str) -> str:
        """Remove formatting from cédula."""
        if not cedula:
            return ""

        # Remove spaces, dashes, and other non-digit characters
        return re.sub(r"[^0-9]", "", cedula.strip())

    def _format_cedula(self, clean_cedula: str) -> str:
        """Format cédula with standard Dominican format (XXX-XXXXXXX-X)."""
        if len(clean_cedula) != 11:
            return clean_cedula

        return f"{clean_cedula[:3]}-{clean_cedula[3:10]}-{clean_cedula[10]}"

    def _validate_format(self, clean_cedula: str) -> bool:
        """Validate basic cédula format."""
        # Must be exactly 11 digits
        if len(clean_cedula) != 11:
            return False

        # Must be all digits
        if not clean_cedula.isdigit():
            return False

        # Cannot be all zeros or all same digit
        if clean_cedula == "00000000000" or len(set(clean_cedula)) == 1:
            return False

        return True

    def _validate_check_digit(
        self, clean_cedula: str
    ) -> Tuple[bool, Optional[str], Optional[str]]:
        """
        Validate check digit using Dominican Republic algorithm.

        The Dominican cédula uses a modulo 11 algorithm with specific weights.
        """
        if len(clean_cedula) != 11:
            return False, None, None

        # Extract the first 10 digits and the check digit
        digits = clean_cedula[:10]
        actual_check_digit = clean_cedula[10]

        # Calculate expected check digit using modulo 11 algorithm
        weights = [1, 2, 1, 2, 1, 2, 1, 2, 1, 2]
        total = 0

        for i, digit in enumerate(digits):
            product = int(digit) * weights[i]
            # If product is >= 10, sum the digits
            if product >= 10:
                product = (product // 10) + (product % 10)
            total += product

        # Calculate check digit
        remainder = total % 10
        expected_check_digit = str((10 - remainder) % 10)

        is_valid = actual_check_digit == expected_check_digit

        return is_valid, expected_check_digit, actual_check_digit

    def _validate_province_code(self, clean_cedula: str) -> Tuple[bool, Optional[str]]:
        """Validate province code (first 3 digits)."""
        if len(clean_cedula) < 3:
            return False, None

        province_code = clean_cedula[:3]
        province_name = self.VALID_PROVINCE_CODES.get(province_code)

        return province_name is not None, province_name

    def _validate_sequence_number(self, clean_cedula: str) -> bool:
        """Validate sequence number (digits 4-10)."""
        if len(clean_cedula) < 10:
            return False

        sequence = clean_cedula[3:10]

        # Sequence cannot be all zeros
        if sequence == "0000000":
            return False

        # Sequence should be numeric (already validated in format check)
        return sequence.isdigit()

    def extract_cedula_info(self, clean_cedula: str) -> Dict[str, Any]:
        """Extract information from cédula number."""
        if len(clean_cedula) != 11:
            return {}

        info = {}

        # Province information
        province_code = clean_cedula[:3]
        province_name = self.VALID_PROVINCE_CODES.get(province_code)
        if province_name:
            info["province"] = {"code": province_code, "name": province_name}

        # Sequence number
        info["sequence_number"] = clean_cedula[3:10]

        # Check digit
        info["check_digit"] = clean_cedula[10]

        return info

    def validate_against_extracted_data(
        self, cedula_number: str, extracted_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Validate cédula number against OCR extracted data.

        Args:
            cedula_number: Clean cédula number
            extracted_data: Data extracted from document via OCR

        Returns:
            Validation result with consistency checks
        """

        validation_result = {
            "consistent": True,
            "issues": [],
            "confidence_score": 1.0,
            "checks_performed": [],
        }

        # Check if extracted cédula matches provided number
        extracted_cedula = extracted_data.get("cedula_number")
        if extracted_cedula:
            validation_result["checks_performed"].append("cedula_number_match")

            clean_extracted = self._clean_cedula(extracted_cedula)
            if clean_extracted != cedula_number:
                validation_result["consistent"] = False
                validation_result["issues"].append(
                    f"Cédula number mismatch: provided {cedula_number}, extracted {clean_extracted}"
                )
                validation_result["confidence_score"] -= 0.5

        # Validate name consistency (basic check)
        extracted_name = extracted_data.get("name")
        if extracted_name:
            validation_result["checks_performed"].append("name_format")

            # Basic name validation
            if len(extracted_name.strip()) < 3:
                validation_result["issues"].append("Extracted name too short")
                validation_result["confidence_score"] -= 0.1

            # Check for valid characters (letters, spaces, common Dominican characters)
            if not re.match(r"^[A-ZÁÉÍÓÚÑ\s]+$", extracted_name.upper()):
                validation_result["issues"].append(
                    "Extracted name contains invalid characters"
                )
                validation_result["confidence_score"] -= 0.1

        # Validate birth date if available
        extracted_birth_date = extracted_data.get("birth_date")
        if extracted_birth_date:
            validation_result["checks_performed"].append("birth_date")

            try:
                # Try to parse the date
                if isinstance(extracted_birth_date, str):
                    # Try different date formats
                    for fmt in ["%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%m/%d/%Y"]:
                        try:
                            birth_date = datetime.strptime(
                                extracted_birth_date, fmt
                            ).date()
                            break
                        except ValueError:
                            continue
                    else:
                        raise ValueError("Could not parse date")
                else:
                    birth_date = extracted_birth_date

                # Validate age (must be between 16 and 120 years old)
                today = date.today()
                age = (
                    today.year
                    - birth_date.year
                    - ((today.month, today.day) < (birth_date.month, birth_date.day))
                )

                if age < 16:
                    validation_result["issues"].append(
                        "Person too young for cédula (under 16)"
                    )
                    validation_result["confidence_score"] -= 0.2
                elif age > 120:
                    validation_result["issues"].append(
                        "Invalid birth date (over 120 years old)"
                    )
                    validation_result["confidence_score"] -= 0.2

            except (ValueError, TypeError) as e:
                validation_result["issues"].append(f"Invalid birth date format: {e}")
                validation_result["confidence_score"] -= 0.1

        # Validate nationality
        extracted_nationality = extracted_data.get("nationality")
        if extracted_nationality:
            validation_result["checks_performed"].append("nationality")

            # Should be Dominican for cédula
            if "DOMINICAN" not in extracted_nationality.upper():
                validation_result["issues"].append(
                    "Non-Dominican nationality for cédula"
                )
                validation_result["confidence_score"] -= 0.1

        # Ensure confidence score doesn't go below 0
        validation_result["confidence_score"] = max(
            0.0, validation_result["confidence_score"]
        )

        return validation_result


class CedulaDataMatcher:
    """Match and validate cédula data from different sources."""

    def __init__(self):
        self.validator = DominicanCedulaValidator()

    def match_ocr_data_with_input(
        self, input_cedula: str, ocr_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Match OCR extracted data with user input.

        Args:
            input_cedula: Cédula number provided by user
            ocr_data: Data extracted from document via OCR

        Returns:
            Matching result with confidence score
        """

        result = {
            "match_score": 1.0,
            "matches": {},
            "discrepancies": {},
            "confidence": "high",
        }

        # Clean input cédula
        clean_input = self.validator._clean_cedula(input_cedula)

        # Match cédula number
        ocr_cedula = ocr_data.get("cedula_number")
        if ocr_cedula:
            clean_ocr = self.validator._clean_cedula(ocr_cedula)
            if clean_input == clean_ocr:
                result["matches"]["cedula_number"] = True
            else:
                result["discrepancies"]["cedula_number"] = {
                    "input": clean_input,
                    "ocr": clean_ocr,
                    "similarity": self._calculate_string_similarity(
                        clean_input, clean_ocr
                    ),
                }
                result["match_score"] -= 0.4

        # Match name (if available in input - would need to be added to input schema)
        # This is a placeholder for future enhancement

        # Calculate overall confidence
        if result["match_score"] >= 0.9:
            result["confidence"] = "high"
        elif result["match_score"] >= 0.7:
            result["confidence"] = "medium"
        else:
            result["confidence"] = "low"

        return result

    def _calculate_string_similarity(self, str1: str, str2: str) -> float:
        """Calculate similarity between two strings."""
        if not str1 or not str2:
            return 0.0

        # Simple character-based similarity
        if str1 == str2:
            return 1.0

        # Count matching characters
        matches = sum(1 for a, b in zip(str1, str2) if a == b)
        max_len = max(len(str1), len(str2))

        return matches / max_len if max_len > 0 else 0.0


# Global instances
cedula_validator = DominicanCedulaValidator()
cedula_matcher = CedulaDataMatcher()


# Convenience functions
def validate_dominican_cedula(cedula: str) -> CedulaValidationResult:
    """Validate Dominican cédula number."""
    return cedula_validator.validate_cedula(cedula)


def validate_cedula_against_ocr_data(
    cedula_number: str, extracted_data: Dict[str, Any]
) -> Dict[str, Any]:
    """Validate cédula against OCR extracted data."""
    return cedula_validator.validate_against_extracted_data(
        cedula_number, extracted_data
    )


def match_cedula_data(input_cedula: str, ocr_data: Dict[str, Any]) -> Dict[str, Any]:
    """Match cédula data from different sources."""
    return cedula_matcher.match_ocr_data_with_input(input_cedula, ocr_data)


def format_cedula(cedula: str) -> str:
    """Format cédula with standard Dominican format."""
    clean_cedula = cedula_validator._clean_cedula(cedula)
    return cedula_validator._format_cedula(clean_cedula)


def extract_cedula_info(cedula: str) -> Dict[str, Any]:
    """Extract information from cédula number."""
    clean_cedula = cedula_validator._clean_cedula(cedula)
    return cedula_validator.extract_cedula_info(clean_cedula)
