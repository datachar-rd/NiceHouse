"""
Document processing service for identity verification.
Handles OCR, validation, quality checks, and face matching.
"""

import asyncio
import io
import logging
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple
from uuid import UUID

import boto3
import numpy as np
from botocore.exceptions import ClientError
from PIL import Image, ImageEnhance, ImageFilter

from ..config import settings
from ..utils.exceptions import NiceHouseError
from .face_matching import FaceMatchingError, compare_faces
from .ocr_service import (
    OCRError,
    TextractClient,
    process_cedula_ocr,
    process_document_quality_check,
    validate_cedula_data,
)
from .s3_service import S3Service

logger = logging.getLogger(__name__)


class DocumentProcessingError(NiceHouseError):
    """Document processing errors."""

    error_code = "DOCUMENT_PROCESSING_ERROR"


class DocumentProcessor:
    """Main document processing service."""

    def __init__(self):
        self.textract_client = TextractClient()

    async def process_verification_document(
        self, document_url: str, document_type: str, verification_type: str = "cedula"
    ) -> Dict[str, Any]:
        """Process a verification document with OCR and validation."""

        processing_start = datetime.utcnow()

        try:
            # Download document from S3
            s3_service = S3Service()
            document_bytes = s3_service.download_file(
                bucket=settings.AWS_S3_BUCKET, key=document_url.split("/")[-1]
            )

            # Preprocess image for better OCR
            processed_bytes = await self.preprocess_document_image(document_bytes)

            # Quality check
            quality_result = await process_document_quality_check(
                processed_bytes, document_type
            )

            # OCR processing based on document type
            ocr_result = {}
            if verification_type == "cedula":
                ocr_result = await process_cedula_ocr(processed_bytes)
            elif verification_type == "passport":
                ocr_result = await self.process_passport_ocr(processed_bytes)
            else:
                ocr_result = await self.process_generic_document_ocr(processed_bytes)

            # Validation
            validation_result = {}
            if verification_type == "cedula" and ocr_result.get("success"):
                validation_result = await validate_cedula_data(
                    ocr_result.get("cedula_data", {})
                )

            processing_time = (
                datetime.utcnow() - processing_start
            ).total_seconds() * 1000

            return {
                "success": True,
                "document_url": document_url,
                "document_type": document_type,
                "verification_type": verification_type,
                "quality_check": quality_result,
                "ocr_result": ocr_result,
                "validation_result": validation_result,
                "processing_time_ms": processing_time,
                "processed_at": datetime.utcnow().isoformat(),
            }

        except Exception as e:
            logger.error(f"Document processing failed for {document_url}: {e}")
            return {
                "success": False,
                "error": str(e),
                "document_url": document_url,
                "processing_time_ms": (
                    datetime.utcnow() - processing_start
                ).total_seconds()
                * 1000,
            }

    async def preprocess_document_image(self, image_bytes: bytes) -> bytes:
        """Preprocess document image for better OCR accuracy."""

        try:
            # Open image
            image = Image.open(io.BytesIO(image_bytes))

            # Convert to RGB if necessary
            if image.mode != "RGB":
                image = image.convert("RGB")

            # Enhance contrast
            enhancer = ImageEnhance.Contrast(image)
            image = enhancer.enhance(1.2)

            # Enhance sharpness
            enhancer = ImageEnhance.Sharpness(image)
            image = enhancer.enhance(1.1)

            # Apply slight denoising
            image = image.filter(ImageFilter.MedianFilter(size=3))

            # Ensure minimum resolution
            width, height = image.size
            min_dimension = min(width, height)

            if min_dimension < 1200:
                # Upscale if too small
                scale_factor = 1200 / min_dimension
                new_width = int(width * scale_factor)
                new_height = int(height * scale_factor)
                image = image.resize((new_width, new_height), Image.Resampling.LANCZOS)

            # Save processed image
            output = io.BytesIO()
            image.save(output, format="JPEG", quality=95, optimize=True)
            return output.getvalue()

        except Exception as e:
            logger.warning(f"Image preprocessing failed: {e}")
            return image_bytes  # Return original if preprocessing fails

    async def process_passport_ocr(self, document_bytes: bytes) -> Dict[str, Any]:
        """Process passport using OCR."""

        try:
            # Analyze document with Textract
            response = await self.textract_client.analyze_document(document_bytes)

            # Extract passport-specific data
            passport_data = self.extract_passport_fields(response)

            # Calculate confidence
            confidence = self.calculate_document_confidence(response)

            return {
                "success": True,
                "extracted_text": self.extract_all_text(response),
                "passport_data": passport_data,
                "confidence": confidence,
                "textract_response": response,
            }

        except Exception as e:
            logger.error(f"Passport OCR processing failed: {e}")
            return {"success": False, "error": str(e), "confidence": 0.0}

    async def process_generic_document_ocr(
        self, document_bytes: bytes
    ) -> Dict[str, Any]:
        """Process generic document using OCR."""

        try:
            # Analyze document with Textract
            response = await self.textract_client.analyze_document(document_bytes)

            # Extract all text
            extracted_text = self.extract_all_text(response)

            # Extract form data
            form_data = self.extract_form_data(response)

            # Calculate confidence
            confidence = self.calculate_document_confidence(response)

            return {
                "success": True,
                "extracted_text": extracted_text,
                "form_data": form_data,
                "confidence": confidence,
                "textract_response": response,
            }

        except Exception as e:
            logger.error(f"Generic document OCR processing failed: {e}")
            return {"success": False, "error": str(e), "confidence": 0.0}

    def extract_passport_fields(
        self, textract_response: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Extract passport-specific fields from Textract response."""

        fields = {
            "passport_number": None,
            "surname": None,
            "given_names": None,
            "nationality": None,
            "birth_date": None,
            "expiration_date": None,
            "issuing_country": None,
            "sex": None,
            "place_of_birth": None,
        }

        # Extract text and look for patterns
        all_text = self.extract_all_text(textract_response).upper()

        # Passport number patterns
        import re

        passport_patterns = [
            r"PASSPORT\s*NO[:\s]*([A-Z0-9]{6,12})",
            r"PASAPORTE\s*NO[:\s]*([A-Z0-9]{6,12})",
            r"NO[:\s]*([A-Z0-9]{6,12})",
        ]

        for pattern in passport_patterns:
            match = re.search(pattern, all_text)
            if match:
                fields["passport_number"] = match.group(1)
                break

        # Name patterns
        name_patterns = [
            r"SURNAME[:\s]*([A-ZÁÉÍÓÚÑ\s]+)",
            r"APELLIDOS[:\s]*([A-ZÁÉÍÓÚÑ\s]+)",
            r"GIVEN\s*NAMES[:\s]*([A-ZÁÉÍÓÚÑ\s]+)",
            r"NOMBRES[:\s]*([A-ZÁÉÍÓÚÑ\s]+)",
        ]

        for pattern in name_patterns:
            match = re.search(pattern, all_text)
            if match:
                if "SURNAME" in pattern or "APELLIDOS" in pattern:
                    fields["surname"] = match.group(1).strip()
                elif "GIVEN" in pattern or "NOMBRES" in pattern:
                    fields["given_names"] = match.group(1).strip()

        # Date patterns
        date_patterns = [
            r"DATE\s*OF\s*BIRTH[:\s]*(\d{1,2}[-/]\d{1,2}[-/]\d{4})",
            r"FECHA\s*NACIMIENTO[:\s]*(\d{1,2}[-/]\d{1,2}[-/]\d{4})",
            r"DATE\s*OF\s*EXPIRY[:\s]*(\d{1,2}[-/]\d{1,2}[-/]\d{4})",
            r"FECHA\s*VENCIMIENTO[:\s]*(\d{1,2}[-/]\d{1,2}[-/]\d{4})",
        ]

        for pattern in date_patterns:
            match = re.search(pattern, all_text)
            if match:
                if "BIRTH" in pattern or "NACIMIENTO" in pattern:
                    fields["birth_date"] = match.group(1)
                elif "EXPIRY" in pattern or "VENCIMIENTO" in pattern:
                    fields["expiration_date"] = match.group(1)

        # Nationality
        nationality_patterns = [
            r"NATIONALITY[:\s]*([A-ZÁÉÍÓÚÑ\s]+)",
            r"NACIONALIDAD[:\s]*([A-ZÁÉÍÓÚÑ\s]+)",
        ]

        for pattern in nationality_patterns:
            match = re.search(pattern, all_text)
            if match:
                fields["nationality"] = match.group(1).strip()
                break

        return fields

    def extract_all_text(self, textract_response: Dict[str, Any]) -> str:
        """Extract all text from Textract response."""

        text_lines = []

        if "Blocks" in textract_response:
            for block in textract_response["Blocks"]:
                if block["BlockType"] == "LINE":
                    text = block.get("Text", "").strip()
                    if text:
                        text_lines.append(text)

        return "\n".join(text_lines)

    def extract_form_data(self, textract_response: Dict[str, Any]) -> Dict[str, str]:
        """Extract form key-value pairs from Textract response."""

        form_data = {}

        if "Blocks" not in textract_response:
            return form_data

        blocks = textract_response["Blocks"]

        # Find key-value relationships
        for block in blocks:
            if block["BlockType"] == "KEY_VALUE_SET" and "KEY" in block.get(
                "EntityTypes", []
            ):
                key_text = self.extract_text_from_block(block, blocks)

                # Find corresponding value
                value_block = self.find_value_block(block, blocks)
                if value_block:
                    value_text = self.extract_text_from_block(value_block, blocks)
                    if key_text and value_text:
                        form_data[key_text.strip()] = value_text.strip()

        return form_data

    def extract_text_from_block(self, block: Dict, blocks: List[Dict]) -> str:
        """Extract text from a Textract block."""

        text = ""
        if "Relationships" in block:
            for relationship in block["Relationships"]:
                if relationship["Type"] == "CHILD":
                    for child_id in relationship["Ids"]:
                        child_block = next(
                            (b for b in blocks if b["Id"] == child_id), None
                        )
                        if child_block and child_block["BlockType"] == "WORD":
                            text += child_block.get("Text", "") + " "
        return text.strip()

    def find_value_block(self, key_block: Dict, blocks: List[Dict]) -> Optional[Dict]:
        """Find the VALUE block corresponding to a KEY block."""

        if "Relationships" in key_block:
            for relationship in key_block["Relationships"]:
                if relationship["Type"] == "VALUE":
                    for value_id in relationship["Ids"]:
                        value_block = next(
                            (b for b in blocks if b["Id"] == value_id), None
                        )
                        if value_block and "VALUE" in value_block.get(
                            "EntityTypes", []
                        ):
                            return value_block
        return None

    def calculate_document_confidence(self, textract_response: Dict[str, Any]) -> float:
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

    async def perform_face_matching(
        self, selfie_url: str, document_url: str, threshold: float = 0.8
    ) -> Dict[str, Any]:
        """Perform face matching between selfie and document photo."""

        try:
            # Download both images
            s3_service = S3Service()
            selfie_bytes = s3_service.download_file(
                bucket=settings.AWS_S3_BUCKET, key=selfie_url.split("/")[-1]
            )
            document_bytes = s3_service.download_file(
                bucket=settings.AWS_S3_BUCKET, key=document_url.split("/")[-1]
            )

            # Perform face comparison
            result = await compare_faces(
                selfie_bytes, document_bytes, threshold=threshold
            )

            return {
                "success": True,
                "similarity_score": result.get("similarity", 0.0),
                "is_match": result.get("is_match", False),
                "confidence": result.get("confidence", "low"),
                "threshold_used": threshold,
                "face_detected_selfie": result.get("face_detected_source", False),
                "face_detected_document": result.get("face_detected_target", False),
                "processing_time_ms": result.get("processing_time_ms", 0),
            }

        except FaceMatchingError as e:
            logger.error(f"Face matching failed: {e}")
            return {
                "success": False,
                "error": str(e),
                "similarity_score": 0.0,
                "is_match": False,
            }
        except Exception as e:
            logger.error(f"Face matching error: {e}")
            return {
                "success": False,
                "error": f"Face matching failed: {str(e)}",
                "similarity_score": 0.0,
                "is_match": False,
            }

    async def generate_processing_report(
        self, verification_id: UUID, processing_results: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Generate comprehensive processing report."""

        report = {
            "verification_id": str(verification_id),
            "processing_timestamp": datetime.utcnow().isoformat(),
            "overall_status": "pending",
            "confidence_score": 0.0,
            "issues": [],
            "recommendations": [],
            "details": {},
        }

        # Analyze quality check results
        quality_result = processing_results.get("quality_check", {})
        if quality_result:
            report["details"]["quality_check"] = quality_result
            if not quality_result.get("is_acceptable", False):
                report["issues"].extend(quality_result.get("issues", []))
                report["recommendations"].extend(
                    quality_result.get("recommendations", [])
                )

        # Analyze OCR results
        ocr_result = processing_results.get("ocr_result", {})
        if ocr_result and ocr_result.get("success"):
            report["details"]["ocr"] = {
                "confidence": ocr_result.get("confidence", 0.0),
                "text_extracted": bool(ocr_result.get("extracted_text", "").strip()),
            }

            # Add OCR confidence to overall score
            ocr_confidence = ocr_result.get("confidence", 0.0)
            report["confidence_score"] += ocr_confidence * 0.4  # 40% weight
        else:
            report["issues"].append("OCR processing failed or low confidence")

        # Analyze validation results
        validation_result = processing_results.get("validation_result", {})
        if validation_result:
            report["details"]["validation"] = validation_result
            if validation_result.get("is_valid", False):
                validation_score = validation_result.get("validation_score", 0.0)
                report["confidence_score"] += validation_score * 0.3  # 30% weight
            else:
                report["issues"].extend(validation_result.get("issues", []))

        # Analyze face matching results
        face_match_result = processing_results.get("face_match_result", {})
        if face_match_result and face_match_result.get("success"):
            report["details"]["face_matching"] = face_match_result
            if face_match_result.get("is_match", False):
                face_score = face_match_result.get("similarity_score", 0.0)
                report["confidence_score"] += face_score * 0.3  # 30% weight
            else:
                report["issues"].append("Face matching failed - photos do not match")

        # Determine overall status
        if report["confidence_score"] >= 0.8 and len(report["issues"]) == 0:
            report["overall_status"] = "approved"
        elif report["confidence_score"] >= 0.6 and len(report["issues"]) <= 2:
            report["overall_status"] = "under_review"
        else:
            report["overall_status"] = "rejected"

        # Add general recommendations
        if report["confidence_score"] < 0.6:
            report["recommendations"].append("Consider requesting new document photos")

        if len(report["issues"]) > 3:
            report["recommendations"].append("Manual review recommended")

        return report


# Global document processor instance
document_processor = DocumentProcessor()


# Convenience functions
async def process_verification_document(
    document_url: str, document_type: str, verification_type: str = "cedula"
) -> Dict[str, Any]:
    """Process a verification document."""
    return await document_processor.process_verification_document(
        document_url, document_type, verification_type
    )


async def perform_face_matching(
    selfie_url: str, document_url: str, threshold: float = 0.8
) -> Dict[str, Any]:
    """Perform face matching between selfie and document."""
    return await document_processor.perform_face_matching(
        selfie_url, document_url, threshold
    )


async def generate_processing_report(
    verification_id: UUID, processing_results: Dict[str, Any]
) -> Dict[str, Any]:
    """Generate processing report."""
    return await document_processor.generate_processing_report(
        verification_id, processing_results
    )
