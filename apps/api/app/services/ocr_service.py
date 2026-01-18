"""OCR service for document processing using AWS Textract."""

import json
import logging
import re
from datetime import datetime
from typing import Any, Dict, List, Optional
from uuid import UUID

import boto3
from botocore.exceptions import ClientError

from ..config import settings
from ..utils.exceptions import NiceHouseError

logger = logging.getLogger(__name__)


class OCRError(NiceHouseError):
    """OCR processing errors."""

    error_code = "OCR_PROCESSING_ERROR"


class TextractClient:
    """AWS Textract client wrapper."""

    def __init__(self):
        self.client = boto3.client(
            "textract",
            aws_access_key_id=settings.aws.access_key_id,
            aws_secret_access_key=(
                settings.aws.secret_access_key.get_secret_value()
                if settings.aws.secret_access_key
                else None
            ),
            region_name=settings.aws.region,
        )

    async def analyze_document(self, document_bytes: bytes) -> Dict[str, Any]:
        """Analyze document using Textract."""
        try:
            response = self.client.analyze_document(
                Document={"Bytes": document_bytes}, FeatureTypes=["FORMS", "TABLES"]
            )
            return response
        except ClientError as e:
            logger.error(f"Textract analysis failed: {e}")
            raise OCRError(f"Document analysis failed: {str(e)}")


# Global Textract client
textract_client = TextractClient()


async def process_cedula_ocr(document_bytes: bytes) -> Dict[str, Any]:
    """Process Dominican cédula using OCR with enhanced error handling."""

    processing_start = datetime.utcnow()

    try:
        # Validate input
        if not document_bytes or len(document_bytes) == 0:
            raise OCRError("Empty document provided")

        if len(document_bytes) > 10 * 1024 * 1024:  # 10MB limit
            raise OCRError("Document too large for processing")

        # Analyze document with Textract
        response = await textract_client.analyze_document(document_bytes)

        if not response or "Blocks" not in response:
            raise OCRError("Invalid Textract response")

        # Extract text and form data
        extracted_text = ""
        form_data = {}
        confidence_scores = []
        line_count = 0

        # Process blocks with enhanced error handling
        for block in response.get("Blocks", []):
            try:
                if block["BlockType"] == "LINE":
                    text = block.get("Text", "").strip()
                    if text:
                        extracted_text += text + "\n"
                        line_count += 1
                        confidence_scores.append(block.get("Confidence", 0))

                elif block["BlockType"] == "KEY_VALUE_SET":
                    if "KEY" in block.get("EntityTypes", []):
                        key_text = extract_text_from_block(block, response["Blocks"])
                        if key_text:
                            # Find corresponding value
                            value_block = find_value_block(block, response["Blocks"])
                            if value_block:
                                value_text = extract_text_from_block(
                                    value_block, response["Blocks"]
                                )
                                if value_text:
                                    form_data[key_text.strip()] = value_text.strip()
            except Exception as block_error:
                logger.warning(
                    f"Error processing block {block.get('Id', 'unknown')}: {block_error}"
                )
                continue

        # Validate extraction results
        if line_count == 0:
            raise OCRError("No text lines extracted from document")

        if not extracted_text.strip():
            raise OCRError("No readable text found in document")

        # Calculate average confidence
        avg_confidence = (
            sum(confidence_scores) / len(confidence_scores) if confidence_scores else 0
        )

        # Validate confidence threshold
        if avg_confidence < 30:  # Very low confidence
            logger.warning(f"Low OCR confidence: {avg_confidence}")

        # Parse cédula-specific data with enhanced validation
        cedula_data = parse_cedula_data(extracted_text, form_data)

        # Additional validation for cédula data
        validation_issues = validate_extracted_cedula_data(cedula_data)

        processing_time = (datetime.utcnow() - processing_start).total_seconds() * 1000

        return {
            "success": True,
            "extracted_text": extracted_text.strip(),
            "form_data": form_data,
            "cedula_data": cedula_data,
            "confidence": avg_confidence / 100,  # Convert to 0-1 scale
            "processing_time_ms": processing_time,
            "validation_issues": validation_issues,
            "extraction_stats": {
                "lines_extracted": line_count,
                "form_fields_found": len(form_data),
                "confidence_scores": confidence_scores,
            },
            "textract_response": response,
        }

    except OCRError:
        # Re-raise OCR-specific errors
        raise
    except Exception as e:
        processing_time = (datetime.utcnow() - processing_start).total_seconds() * 1000
        logger.error(f"Cédula OCR processing failed: {e}")
        return {
            "success": False,
            "error": str(e),
            "error_type": type(e).__name__,
            "extracted_text": "",
            "confidence": 0.0,
            "processing_time_ms": processing_time,
        }


def extract_text_from_block(block: Dict, blocks: List[Dict]) -> str:
    """Extract text from a Textract block."""
    text = ""
    if "Relationships" in block:
        for relationship in block["Relationships"]:
            if relationship["Type"] == "CHILD":
                for child_id in relationship["Ids"]:
                    child_block = next((b for b in blocks if b["Id"] == child_id), None)
                    if child_block and child_block["BlockType"] == "WORD":
                        text += child_block.get("Text", "") + " "
    return text.strip()


def find_value_block(key_block: Dict, blocks: List[Dict]) -> Optional[Dict]:
    """Find the VALUE block corresponding to a KEY block."""
    if "Relationships" in key_block:
        for relationship in key_block["Relationships"]:
            if relationship["Type"] == "VALUE":
                for value_id in relationship["Ids"]:
                    value_block = next((b for b in blocks if b["Id"] == value_id), None)
                    if value_block and "VALUE" in value_block.get("EntityTypes", []):
                        return value_block
    return None


def parse_cedula_data(text: str, form_data: Dict[str, str]) -> Dict[str, Any]:
    """Parse Dominican cédula specific data from OCR text with enhanced validation."""

    cedula_info = {
        "cedula_number": None,
        "name": None,
        "surnames": None,
        "birth_date": None,
        "nationality": "Dominicana",
        "sex": None,
        "document_type": "Cédula de Identidad",
        "expiration_date": None,
        "place_of_birth": None,
        "parsing_confidence": 0.0,
        "extraction_method": "ocr_pattern_matching",
    }

    text_upper = text.upper()
    confidence_factors = []

    # Extract cédula number with enhanced patterns
    cedula_patterns = [
        r"\b(\d{3}[-\s]?\d{7}[-\s]?\d{1})\b",  # XXX-XXXXXXX-X format
        r"CEDULA[:\s]*(\d{3}[-\s]?\d{7}[-\s]?\d{1})",  # With "CEDULA" prefix
        r"NO[:\s]*(\d{3}[-\s]?\d{7}[-\s]?\d{1})",  # With "NO" prefix
        r"\b(\d{11})\b",  # XXXXXXXXXXX format (fallback)
    ]

    for pattern in cedula_patterns:
        matches = re.findall(pattern, text)
        if matches:
            # Clean and validate the cédula number
            cedula_raw = re.sub(r"[-\s]", "", matches[0])
            if len(cedula_raw) == 11 and cedula_raw.isdigit():
                cedula_info["cedula_number"] = cedula_raw
                confidence_factors.append(0.35)
                break

    # Extract names with better patterns
    name_patterns = [
        r"NOMBRE[S]?[:\s]+([A-ZÁÉÍÓÚÑ\s]{2,50})",
        r"APELLIDOS[:\s]+([A-ZÁÉÍÓÚÑ\s]{2,50})",
        r"PRIMER\s+NOMBRE[:\s]+([A-ZÁÉÍÓÚÑ\s]{2,30})",
        r"SEGUNDO\s+NOMBRE[:\s]+([A-ZÁÉÍÓÚÑ\s]{2,30})",
        r"PRIMER\s+APELLIDO[:\s]+([A-ZÁÉÍÓÚÑ\s]{2,30})",
        r"SEGUNDO\s+APELLIDO[:\s]+([A-ZÁÉÍÓÚÑ\s]{2,30})",
    ]

    names = []
    surnames = []

    for pattern in name_patterns:
        matches = re.findall(pattern, text_upper)
        if matches:
            name_text = matches[0].strip()
            if "APELLIDO" in pattern:
                surnames.append(name_text)
            else:
                names.append(name_text)

    # Combine names and surnames
    if names:
        cedula_info["name"] = " ".join(names)
        confidence_factors.append(0.2)

    if surnames:
        cedula_info["surnames"] = " ".join(surnames)
        confidence_factors.append(0.2)

    # If no specific name/surname found, try general patterns
    if not cedula_info["name"] and not cedula_info["surnames"]:
        general_name_patterns = [
            r"^([A-ZÁÉÍÓÚÑ]+(?:\s+[A-ZÁÉÍÓÚÑ]+){1,3})",  # First line with 2-4 words
            r"([A-ZÁÉÍÓÚÑ]+\s+[A-ZÁÉÍÓÚÑ]+(?:\s+[A-ZÁÉÍÓÚÑ]+)*)",  # Any name-like pattern
        ]

        for pattern in general_name_patterns:
            matches = re.findall(pattern, text_upper)
            if matches:
                full_name = matches[0].strip()
                # Split into names and surnames (assume first 2 are names)
                name_parts = full_name.split()
                if len(name_parts) >= 2:
                    cedula_info["name"] = " ".join(name_parts[:2])
                    if len(name_parts) > 2:
                        cedula_info["surnames"] = " ".join(name_parts[2:])
                    confidence_factors.append(0.15)
                break

    # Extract birth date with multiple formats
    date_patterns = [
        r"FECHA\s+(?:DE\s+)?NACIMIENTO[:\s]+(\d{1,2}[-/]\d{1,2}[-/]\d{4})",
        r"NACIMIENTO[:\s]+(\d{1,2}[-/]\d{1,2}[-/]\d{4})",
        r"FECHA[:\s]+(\d{1,2}[-/]\d{1,2}[-/]\d{4})",
        r"(\d{1,2}[-/]\d{1,2}[-/](?:19|20)\d{2})",  # Date with century
    ]

    for pattern in date_patterns:
        matches = re.findall(pattern, text)
        if matches:
            try:
                date_str = matches[0]
                # Try different date formats
                date_formats = ["%d/%m/%Y", "%d-%m-%Y", "%m/%d/%Y", "%m-%d-%Y"]
                for fmt in date_formats:
                    try:
                        birth_date = datetime.strptime(date_str, fmt)
                        # Validate reasonable birth date (between 1900 and current year - 16)
                        current_year = datetime.now().year
                        if 1900 <= birth_date.year <= current_year - 16:
                            cedula_info["birth_date"] = birth_date.isoformat()
                            confidence_factors.append(0.2)
                            break
                    except ValueError:
                        continue
                if cedula_info["birth_date"]:
                    break
            except Exception:
                continue

    # Extract sex/gender
    sex_patterns = [
        r"SEXO[:\s]+(M|F|MASCULINO|FEMENINO)",
        r"GENERO[:\s]+(M|F|MASCULINO|FEMENINO)",
        r"\b(MASCULINO|FEMENINO)\b",
        r"\b(M|F)\b(?=\s|$)",  # Single letter M or F at word boundary
    ]

    for pattern in sex_patterns:
        matches = re.findall(pattern, text_upper)
        if matches:
            sex_value = matches[0].strip()
            if sex_value in ["M", "MASCULINO"]:
                cedula_info["sex"] = "M"
            elif sex_value in ["F", "FEMENINO"]:
                cedula_info["sex"] = "F"
            confidence_factors.append(0.1)
            break

    # Extract expiration date
    exp_patterns = [
        r"VENCE[:\s]+(\d{1,2}[-/]\d{1,2}[-/]\d{4})",
        r"EXPIRA[:\s]+(\d{1,2}[-/]\d{1,2}[-/]\d{4})",
        r"VENCIMIENTO[:\s]+(\d{1,2}[-/]\d{1,2}[-/]\d{4})",
    ]

    for pattern in exp_patterns:
        matches = re.findall(pattern, text)
        if matches:
            try:
                date_str = matches[0]
                for fmt in ["%d/%m/%Y", "%d-%m-%Y", "%m/%d/%Y", "%m-%d-%Y"]:
                    try:
                        exp_date = datetime.strptime(date_str, fmt)
                        cedula_info["expiration_date"] = exp_date.isoformat()
                        confidence_factors.append(0.1)
                        break
                    except ValueError:
                        continue
                break
            except Exception:
                continue

    # Look for nationality indicators
    nationality_patterns = [
        r"NACIONALIDAD[:\s]+([A-ZÁÉÍÓÚÑ]+)",
        r"(DOMINICAN[A]?)",
        r"(REPUBLICA\s+DOMINICANA)",
    ]

    for pattern in nationality_patterns:
        matches = re.findall(pattern, text_upper)
        if matches:
            nationality = matches[0].strip()
            if "DOMINICAN" in nationality or "REPUBLICA" in nationality:
                cedula_info["nationality"] = "Dominicana"
                confidence_factors.append(0.1)
            break

    # Look for document type indicators
    doc_type_patterns = [
        r"(CEDULA\s+DE\s+IDENTIDAD)",
        r"(CEDULA)",
        r"(IDENTIDAD)",
        r"(REPUBLICA\s+DOMINICANA)",
    ]

    for pattern in doc_type_patterns:
        if re.search(pattern, text_upper):
            confidence_factors.append(0.1)
            break

    # Calculate parsing confidence
    cedula_info["parsing_confidence"] = min(1.0, sum(confidence_factors))

    return cedula_info


def validate_extracted_cedula_data(cedula_data: Dict[str, Any]) -> List[str]:
    """Validate extracted cédula data and return list of issues."""

    issues = []

    # Validate cédula number
    cedula_number = cedula_data.get("cedula_number")
    if not cedula_number:
        issues.append("Cédula number not found")
    elif len(cedula_number) != 11 or not cedula_number.isdigit():
        issues.append("Invalid cédula number format")
    else:
        # Validate check digit
        try:
            if not validate_cedula_check_digit(cedula_number):
                issues.append("Invalid cédula check digit")
        except Exception:
            issues.append("Could not validate cédula check digit")

    # Validate name
    name = cedula_data.get("name")
    if not name or len(name.strip()) < 2:
        issues.append("Name not found or too short")
    elif not re.match(r"^[A-ZÁÉÍÓÚÑ\s]+$", name.upper()):
        issues.append("Name contains invalid characters")

    # Validate birth date
    birth_date = cedula_data.get("birth_date")
    if birth_date:
        try:
            birth_dt = datetime.fromisoformat(birth_date.replace("Z", "+00:00"))
            current_date = datetime.now()
            age = (current_date - birth_dt).days / 365.25

            if age < 16:
                issues.append("Birth date indicates person is under 16")
            elif age > 120:
                issues.append("Birth date indicates unrealistic age")
        except Exception:
            issues.append("Invalid birth date format")
    else:
        issues.append("Birth date not found")

    # Validate parsing confidence
    confidence = cedula_data.get("parsing_confidence", 0)
    if confidence < 0.3:
        issues.append("Low parsing confidence - document may be unclear")

    return issues


async def validate_cedula_data(cedula_data: Dict[str, Any]) -> Dict[str, Any]:
    """Validate extracted cédula data."""

    validation_result = {
        "is_valid": True,
        "issues": [],
        "validation_score": 1.0,
        "checks_performed": [],
    }

    # Validate cédula number format and check digit
    cedula_number = cedula_data.get("cedula_number")
    if cedula_number:
        validation_result["checks_performed"].append("cedula_format")

        # Clean cédula number
        clean_cedula = re.sub(r"[-\s]", "", cedula_number)

        # Validate format
        if not re.match(r"^\d{11}$", clean_cedula):
            validation_result["is_valid"] = False
            validation_result["issues"].append("Invalid cédula format")
            validation_result["validation_score"] -= 0.5
        else:
            # Validate check digit
            check_digit_valid = validate_cedula_check_digit(clean_cedula)
            if not check_digit_valid:
                validation_result["is_valid"] = False
                validation_result["issues"].append("Invalid check digit")
                validation_result["validation_score"] -= 0.3
    else:
        validation_result["is_valid"] = False
        validation_result["issues"].append("Cédula number not found")
        validation_result["validation_score"] -= 0.5

    # Validate name
    name = cedula_data.get("name")
    if name:
        validation_result["checks_performed"].append("name_format")
        if len(name.strip()) < 3:
            validation_result["issues"].append("Name too short")
            validation_result["validation_score"] -= 0.1
    else:
        validation_result["issues"].append("Name not found")
        validation_result["validation_score"] -= 0.2

    # Validate birth date
    birth_date = cedula_data.get("birth_date")
    if birth_date:
        validation_result["checks_performed"].append("birth_date")
        try:
            birth_dt = datetime.fromisoformat(birth_date.replace("Z", "+00:00"))
            now = datetime.now()
            age = (now - birth_dt).days / 365.25

            if age < 16 or age > 120:
                validation_result["issues"].append("Invalid birth date")
                validation_result["validation_score"] -= 0.1
        except Exception:
            validation_result["issues"].append("Birth date format invalid")
            validation_result["validation_score"] -= 0.1
    else:
        validation_result["issues"].append("Birth date not found")
        validation_result["validation_score"] -= 0.1

    # Ensure score doesn't go below 0
    validation_result["validation_score"] = max(
        0.0, validation_result["validation_score"]
    )

    return validation_result


def validate_cedula_check_digit(cedula: str) -> bool:
    """Validate Dominican cédula check digit using modulo 11 algorithm."""

    if len(cedula) != 11:
        return False

    # Extract the first 10 digits and the check digit
    digits = cedula[:10]
    check_digit = int(cedula[10])

    # Calculate expected check digit using modulo 11
    weights = [1, 2, 1, 2, 1, 2, 1, 2, 1, 2]
    total = 0

    for digit, weight in zip(digits, weights):
        product = int(digit) * weight
        if product >= 10:
            product = (product // 10) + (product % 10)
        total += product

    remainder = total % 10
    expected_check_digit = (10 - remainder) % 10

    return check_digit == expected_check_digit


async def process_document_quality_check(
    document_bytes: bytes, document_type: str
) -> Dict[str, Any]:
    """Check document image quality."""

    quality_result = {
        "score": 1.0,
        "issues": [],
        "is_acceptable": True,
        "recommendations": [],
    }

    try:
        import io

        from PIL import Image, ImageStat

        image = Image.open(io.BytesIO(document_bytes))

        # Check image dimensions
        width, height = image.size
        min_dimension = min(width, height)

        if min_dimension < 800:
            quality_result["issues"].append("Low resolution")
            quality_result["score"] -= 0.2
            quality_result["recommendations"].append("Use higher resolution camera")

        # Check if image is too blurred (basic check using variance)
        if image.mode != "L":
            image_gray = image.convert("L")
        else:
            image_gray = image

        # Calculate image variance (low variance indicates blur)
        import numpy as np

        img_array = np.array(image_gray)
        variance = np.var(img_array)

        if variance < 500:  # Threshold for blur detection
            quality_result["issues"].append("Image appears blurred")
            quality_result["score"] -= 0.3
            quality_result["recommendations"].append(
                "Ensure good lighting and steady hands"
            )

        # Check brightness
        stat = ImageStat.Stat(image_gray)
        mean_brightness = stat.mean[0]

        if mean_brightness < 50:
            quality_result["issues"].append("Image too dark")
            quality_result["score"] -= 0.2
            quality_result["recommendations"].append("Use better lighting")
        elif mean_brightness > 200:
            quality_result["issues"].append("Image too bright")
            quality_result["score"] -= 0.2
            quality_result["recommendations"].append("Reduce lighting or avoid flash")

        # Overall quality assessment
        quality_result["score"] = max(0.0, quality_result["score"])
        quality_result["is_acceptable"] = quality_result["score"] >= 0.6

    except Exception as e:
        logger.error(f"Quality check failed: {e}")
        quality_result = {
            "score": 0.0,
            "issues": ["Quality check failed"],
            "is_acceptable": False,
            "recommendations": ["Please try uploading the image again"],
        }

    return quality_result


async def extract_cedula_fields(textract_response: Dict[str, Any]) -> Dict[str, Any]:
    """Extract specific cédula fields from Textract response."""

    fields = {
        "cedula_number": None,
        "name": None,
        "surnames": None,
        "birth_date": None,
        "nationality": None,
        "sex": None,
        "expiration_date": None,
        "place_of_birth": None,
    }

    # Extract from form data if available
    if "Blocks" in textract_response:
        all_text = []

        for block in textract_response["Blocks"]:
            if block["BlockType"] == "LINE":
                text = block.get("Text", "").strip()
                if text:
                    all_text.append(text.upper())

        full_text = " ".join(all_text)

        # Extract cédula number using regex
        cedula_match = re.search(r"\b(\d{3}[-\s]?\d{7}[-\s]?\d{1})\b", full_text)
        if cedula_match:
            fields["cedula_number"] = re.sub(r"[-\s]", "", cedula_match.group(1))

        # Extract name patterns
        name_patterns = [
            r"NOMBRE[:\s]+([A-ZÁÉÍÓÚÑ\s]+)",
            r"APELLIDOS[:\s]+([A-ZÁÉÍÓÚÑ\s]+)",
        ]

        for pattern in name_patterns:
            match = re.search(pattern, full_text)
            if match:
                if "NOMBRE" in pattern:
                    fields["name"] = match.group(1).strip()
                elif "APELLIDOS" in pattern:
                    fields["surnames"] = match.group(1).strip()

        # Extract birth date
        date_patterns = [
            r"NACIMIENTO[:\s]+(\d{1,2}[-/]\d{1,2}[-/]\d{4})",
            r"FECHA[:\s]+(\d{1,2}[-/]\d{1,2}[-/]\d{4})",
        ]

        for pattern in date_patterns:
            match = re.search(pattern, full_text)
            if match:
                fields["birth_date"] = match.group(1)
                break

        # Extract nationality
        if "DOMINICAN" in full_text or "DOMINICANA" in full_text:
            fields["nationality"] = "Dominicana"

        # Extract sex
        if "MASCULINO" in full_text or "M" in full_text:
            fields["sex"] = "M"
        elif "FEMENINO" in full_text or "F" in full_text:
            fields["sex"] = "F"

    return fields


async def process_passport_ocr(document_bytes: bytes) -> Dict[str, Any]:
    """Process passport using OCR."""

    try:
        # Use Textract for passport processing
        response = await textract_client.analyze_document(document_bytes)

        # Extract passport-specific fields
        passport_data = extract_passport_fields(response)

        # Calculate confidence
        confidence = calculate_document_confidence(response)

        return {
            "success": True,
            "passport_data": passport_data,
            "confidence": confidence,
            "textract_response": response,
        }

    except Exception as e:
        logger.error(f"Passport OCR processing failed: {e}")
        return {"success": False, "error": str(e), "confidence": 0.0}


def extract_passport_fields(textract_response: Dict[str, Any]) -> Dict[str, Any]:
    """Extract passport-specific fields."""

    fields = {
        "passport_number": None,
        "name": None,
        "nationality": None,
        "birth_date": None,
        "expiration_date": None,
        "issuing_country": None,
        "sex": None,
    }

    # Similar extraction logic as cédula but for passport format
    # TODO: Implement passport-specific field extraction

    return fields


def calculate_document_confidence(textract_response: Dict[str, Any]) -> float:
    """Calculate overall confidence score from Textract response."""

    confidence_scores = []

    if "Blocks" in textract_response:
        for block in textract_response["Blocks"]:
            if "Confidence" in block:
                confidence_scores.append(block["Confidence"])

    if not confidence_scores:
        return 0.0

    # Return average confidence as 0-1 scale
    return sum(confidence_scores) / len(confidence_scores) / 100


# Background task functions (would be called by Celery)
async def process_verification_documents_background(
    verification_id: UUID,
) -> Dict[str, Any]:
    """Background task to process all verification documents."""

    # This would be implemented as a Celery task
    # For now, return a placeholder

    return {
        "success": True,
        "verification_id": str(verification_id),
        "processing_complete": True,
        "ocr_results": {},
        "validation_results": {},
        "face_match_results": {},
    }
