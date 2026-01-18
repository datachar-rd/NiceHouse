"""
Tests for document processing service and background tasks.
"""

import asyncio
import io
from datetime import datetime
from unittest.mock import AsyncMock, MagicMock, Mock, patch
from uuid import uuid4

import pytest
from PIL import Image

from app.services.document_processing_service import (
    DocumentProcessor,
    generate_processing_report,
    perform_face_matching,
    process_verification_document,
)
from app.services.document_processing_tasks import (
    get_processing_queue_status,
    process_single_document,
    process_verification_documents_task,
    trigger_document_processing,
)
from app.services.file_upload import (
    assess_image_quality,
    scan_file_for_security,
    upload_verification_document,
    validate_verification_document,
)
from app.services.ocr_service import process_cedula_ocr, validate_extracted_cedula_data
from app.utils.exceptions import NiceHouseError


class TestDocumentProcessor:
    """Test document processor functionality."""

    @pytest.fixture
    def processor(self):
        """Create document processor instance."""
        return DocumentProcessor()

    @pytest.fixture
    def sample_image_bytes(self):
        """Create sample image bytes for testing."""
        # Create a simple test image
        image = Image.new("RGB", (800, 600), color="white")
        buffer = io.BytesIO()
        image.save(buffer, format="JPEG")
        return buffer.getvalue()

    @pytest.fixture
    def mock_textract_response(self):
        """Mock Textract response."""
        return {
            "Blocks": [
                {
                    "Id": "1",
                    "BlockType": "LINE",
                    "Text": "REPUBLICA DOMINICANA",
                    "Confidence": 95.5,
                },
                {
                    "Id": "2",
                    "BlockType": "LINE",
                    "Text": "CEDULA DE IDENTIDAD",
                    "Confidence": 98.2,
                },
                {
                    "Id": "3",
                    "BlockType": "LINE",
                    "Text": "001-1234567-8",
                    "Confidence": 92.1,
                },
                {
                    "Id": "4",
                    "BlockType": "LINE",
                    "Text": "JUAN CARLOS PEREZ MARTINEZ",
                    "Confidence": 89.7,
                },
            ]
        }

    @pytest.mark.asyncio
    async def test_preprocess_document_image(self, processor, sample_image_bytes):
        """Test document image preprocessing."""

        processed_bytes = await processor.preprocess_document_image(sample_image_bytes)

        assert processed_bytes is not None
        assert len(processed_bytes) > 0

        # Verify it's still a valid image
        processed_image = Image.open(io.BytesIO(processed_bytes))
        assert processed_image.format == "JPEG"
        assert processed_image.mode == "RGB"

    @pytest.mark.asyncio
    async def test_preprocess_small_image_upscaling(self, processor):
        """Test that small images are upscaled."""

        # Create small image
        small_image = Image.new("RGB", (400, 300), color="white")
        buffer = io.BytesIO()
        small_image.save(buffer, format="JPEG")
        small_bytes = buffer.getvalue()

        processed_bytes = await processor.preprocess_document_image(small_bytes)
        processed_image = Image.open(io.BytesIO(processed_bytes))

        # Should be upscaled
        assert min(processed_image.size) >= 1200

    @pytest.mark.asyncio
    @patch("app.services.document_processing_service.download_file_from_s3")
    @patch("app.services.document_processing_service.process_cedula_ocr")
    @patch("app.services.document_processing_service.process_document_quality_check")
    async def test_process_verification_document_success(
        self,
        mock_quality_check,
        mock_cedula_ocr,
        mock_download,
        processor,
        sample_image_bytes,
    ):
        """Test successful document processing."""

        # Setup mocks
        mock_download.return_value = sample_image_bytes
        mock_quality_check.return_value = {
            "score": 0.9,
            "issues": [],
            "is_acceptable": True,
            "recommendations": [],
        }
        mock_cedula_ocr.return_value = {
            "success": True,
            "extracted_text": "CEDULA DE IDENTIDAD\n001-1234567-8",
            "cedula_data": {"cedula_number": "00112345678", "name": "JUAN PEREZ"},
            "confidence": 0.92,
        }

        result = await processor.process_verification_document(
            "https://example.com/document.jpg", "document_front", "cedula"
        )

        assert result["success"] is True
        assert result["document_type"] == "document_front"
        assert result["verification_type"] == "cedula"
        assert "quality_check" in result
        assert "ocr_result" in result
        assert result["processing_time_ms"] > 0

    @pytest.mark.asyncio
    @patch("app.services.document_processing_service.download_file_from_s3")
    async def test_process_verification_document_download_failure(
        self, mock_download, processor
    ):
        """Test document processing with download failure."""

        mock_download.side_effect = Exception("S3 download failed")

        result = await processor.process_verification_document(
            "https://example.com/document.jpg", "document_front", "cedula"
        )

        assert result["success"] is False
        assert "error" in result
        assert "S3 download failed" in result["error"]

    def test_extract_all_text(self, processor, mock_textract_response):
        """Test text extraction from Textract response."""

        text = processor.extract_all_text(mock_textract_response)

        expected_lines = [
            "REPUBLICA DOMINICANA",
            "CEDULA DE IDENTIDAD",
            "001-1234567-8",
            "JUAN CARLOS PEREZ MARTINEZ",
        ]

        for line in expected_lines:
            assert line in text

    def test_calculate_document_confidence(self, processor, mock_textract_response):
        """Test confidence calculation."""

        confidence = processor.calculate_document_confidence(mock_textract_response)

        # Should be average of confidence scores / 100
        expected = (95.5 + 98.2 + 92.1 + 89.7) / 4 / 100
        assert abs(confidence - expected) < 0.01

    def test_extract_passport_fields(self, processor):
        """Test passport field extraction."""

        passport_response = {
            "Blocks": [
                {"BlockType": "LINE", "Text": "PASSPORT NO: AB123456"},
                {"BlockType": "LINE", "Text": "SURNAME: MARTINEZ"},
                {"BlockType": "LINE", "Text": "GIVEN NAMES: JUAN CARLOS"},
                {"BlockType": "LINE", "Text": "DATE OF BIRTH: 15/03/1985"},
                {"BlockType": "LINE", "Text": "NATIONALITY: DOMINICAN"},
            ]
        }

        fields = processor.extract_passport_fields(passport_response)

        assert fields["passport_number"] == "AB123456"
        assert fields["surname"] == "MARTINEZ"
        assert fields["given_names"] == "JUAN CARLOS"
        assert fields["birth_date"] == "15/03/1985"
        assert fields["nationality"] == "DOMINICAN"

    @pytest.mark.asyncio
    @patch("app.services.document_processing_service.download_file_from_s3")
    @patch("app.services.document_processing_service.compare_faces")
    async def test_perform_face_matching_success(
        self, mock_compare_faces, mock_download, processor, sample_image_bytes
    ):
        """Test successful face matching."""

        mock_download.return_value = sample_image_bytes
        mock_compare_faces.return_value = {
            "similarity": 0.92,
            "is_match": True,
            "confidence": "high",
            "face_detected_source": True,
            "face_detected_target": True,
            "processing_time_ms": 1500,
        }

        result = await processor.perform_face_matching(
            "https://example.com/selfie.jpg", "https://example.com/document.jpg"
        )

        assert result["success"] is True
        assert result["similarity_score"] == 0.92
        assert result["is_match"] is True
        assert result["confidence"] == "high"
        assert result["face_detected_selfie"] is True
        assert result["face_detected_document"] is True

    @pytest.mark.asyncio
    @patch("app.services.document_processing_service.download_file_from_s3")
    @patch("app.services.document_processing_service.compare_faces")
    async def test_perform_face_matching_no_match(
        self, mock_compare_faces, mock_download, processor, sample_image_bytes
    ):
        """Test face matching with no match."""

        mock_download.return_value = sample_image_bytes
        mock_compare_faces.return_value = {
            "similarity": 0.45,
            "is_match": False,
            "confidence": "low",
            "face_detected_source": True,
            "face_detected_target": True,
            "processing_time_ms": 1200,
        }

        result = await processor.perform_face_matching(
            "https://example.com/selfie.jpg",
            "https://example.com/document.jpg",
            threshold=0.8,
        )

        assert result["success"] is True
        assert result["similarity_score"] == 0.45
        assert result["is_match"] is False
        assert result["threshold_used"] == 0.8

    @pytest.mark.asyncio
    async def test_generate_processing_report_approved(self, processor):
        """Test processing report generation for approved case."""

        processing_results = {
            "quality_check": {
                "score": 0.9,
                "issues": [],
                "is_acceptable": True,
                "recommendations": [],
            },
            "ocr_result": {
                "success": True,
                "confidence": 0.92,
                "extracted_text": "CEDULA DE IDENTIDAD",
            },
            "validation_result": {
                "is_valid": True,
                "validation_score": 0.88,
                "issues": [],
            },
            "face_match_result": {
                "success": True,
                "is_match": True,
                "similarity_score": 0.91,
            },
        }

        from uuid import uuid4

        verification_id = uuid4()

        report = await processor.generate_processing_report(
            verification_id, processing_results
        )

        assert report["verification_id"] == str(verification_id)
        assert report["overall_status"] == "approved"
        assert report["confidence_score"] >= 0.8
        assert len(report["issues"]) == 0
        assert "quality_check" in report["details"]
        assert "ocr" in report["details"]
        assert "validation" in report["details"]
        assert "face_matching" in report["details"]

    @pytest.mark.asyncio
    async def test_generate_processing_report_rejected(self, processor):
        """Test processing report generation for rejected case."""

        processing_results = {
            "quality_check": {
                "score": 0.3,
                "issues": ["Image too blurred", "Low resolution"],
                "is_acceptable": False,
                "recommendations": ["Use better lighting"],
            },
            "ocr_result": {"success": False, "confidence": 0.2, "error": "OCR failed"},
            "validation_result": {
                "is_valid": False,
                "validation_score": 0.1,
                "issues": ["Invalid document format"],
            },
        }

        from uuid import uuid4

        verification_id = uuid4()

        report = await processor.generate_processing_report(
            verification_id, processing_results
        )

        assert report["overall_status"] == "rejected"
        assert report["confidence_score"] < 0.6
        assert len(report["issues"]) > 0
        assert "Image too blurred" in report["issues"]
        assert "Invalid document format" in report["issues"]

    @pytest.mark.asyncio
    async def test_generate_processing_report_under_review(self, processor):
        """Test processing report generation for under review case."""

        processing_results = {
            "quality_check": {
                "score": 0.7,
                "issues": ["Slight blur"],
                "is_acceptable": True,
                "recommendations": [],
            },
            "ocr_result": {
                "success": True,
                "confidence": 0.75,
                "extracted_text": "CEDULA",
            },
            "validation_result": {
                "is_valid": True,
                "validation_score": 0.65,
                "issues": ["Minor format issue"],
            },
            "face_match_result": {
                "success": True,
                "is_match": True,
                "similarity_score": 0.72,
            },
        }

        from uuid import uuid4

        verification_id = uuid4()

        report = await processor.generate_processing_report(
            verification_id, processing_results
        )

        assert report["overall_status"] == "under_review"
        assert 0.6 <= report["confidence_score"] < 0.8
        assert len(report["issues"]) <= 2


class TestConvenienceFunctions:
    """Test convenience functions."""

    @pytest.mark.asyncio
    @patch("app.services.document_processing_service.document_processor")
    async def test_process_verification_document_function(self, mock_processor):
        """Test process_verification_document convenience function."""

        mock_processor.process_verification_document.return_value = {
            "success": True,
            "document_type": "cedula_front",
        }

        result = await process_verification_document(
            "https://example.com/doc.jpg", "cedula_front", "cedula"
        )

        assert result["success"] is True
        mock_processor.process_verification_document.assert_called_once_with(
            "https://example.com/doc.jpg", "cedula_front", "cedula"
        )

    @pytest.mark.asyncio
    @patch("app.services.document_processing_service.document_processor")
    async def test_perform_face_matching_function(self, mock_processor):
        """Test perform_face_matching convenience function."""

        mock_processor.perform_face_matching.return_value = {
            "success": True,
            "is_match": True,
        }

        result = await perform_face_matching(
            "https://example.com/selfie.jpg", "https://example.com/doc.jpg", 0.85
        )

        assert result["success"] is True
        mock_processor.perform_face_matching.assert_called_once_with(
            "https://example.com/selfie.jpg", "https://example.com/doc.jpg", 0.85
        )

    @pytest.mark.asyncio
    @patch("app.services.document_processing_service.document_processor")
    async def test_generate_processing_report_function(self, mock_processor):
        """Test generate_processing_report convenience function."""

        from uuid import uuid4

        verification_id = uuid4()
        processing_results = {"test": "data"}

        mock_processor.generate_processing_report.return_value = {
            "verification_id": str(verification_id),
            "overall_status": "approved",
        }

        result = await generate_processing_report(verification_id, processing_results)

        assert result["verification_id"] == str(verification_id)
        mock_processor.generate_processing_report.assert_called_once_with(
            verification_id, processing_results
        )


class TestDocumentUploadEnhancements:
    """Test enhanced document upload functionality."""

    @pytest.fixture
    def mock_upload_file(self):
        """Mock UploadFile for testing."""
        mock_file = Mock()
        mock_file.filename = "test_cedula.jpg"
        mock_file.file = io.BytesIO(b"fake image content")
        mock_file.read = AsyncMock(return_value=b"fake image content")
        mock_file.seek = AsyncMock()
        return mock_file

    @pytest.mark.asyncio
    async def test_validate_verification_document_valid_document(self):
        """Test validation of valid verification document."""

        file_info = {
            "mime_type": "image/jpeg",
            "width": 1200,
            "height": 800,
            "file_size": 500000,
        }

        # Should not raise exception
        await validate_verification_document(file_info, "document_front")

    @pytest.mark.asyncio
    async def test_validate_verification_document_low_resolution(self):
        """Test validation fails for low resolution document."""

        file_info = {
            "mime_type": "image/jpeg",
            "width": 400,
            "height": 300,
            "file_size": 100000,
        }

        with pytest.raises(Exception) as exc_info:
            await validate_verification_document(file_info, "document_front")

        assert "resolution too low" in str(exc_info.value).lower()

    @pytest.mark.asyncio
    async def test_validate_verification_document_invalid_selfie_type(self):
        """Test validation fails for non-image selfie."""

        file_info = {"mime_type": "application/pdf", "file_size": 100000}

        with pytest.raises(Exception) as exc_info:
            await validate_verification_document(file_info, "selfie")

        assert "must be an image" in str(exc_info.value).lower()

    @pytest.mark.asyncio
    async def test_assess_image_quality_good_image(self):
        """Test image quality assessment for good quality image."""

        # Create a high quality test image
        image = Image.new("RGB", (1200, 800), color=(128, 128, 128))
        buffer = io.BytesIO()
        image.save(buffer, format="JPEG", quality=95)
        image_bytes = buffer.getvalue()

        result = await assess_image_quality(image_bytes)

        assert result["is_acceptable"] is True
        assert result["overall_score"] > 0.6
        assert "dimensions" in result["metrics"]
        assert result["metrics"]["dimensions"]["width"] == 1200
        assert result["metrics"]["dimensions"]["height"] == 800

    @pytest.mark.asyncio
    async def test_assess_image_quality_low_resolution(self):
        """Test image quality assessment for low resolution image."""

        # Create a low resolution test image
        image = Image.new("RGB", (400, 300), color=(128, 128, 128))
        buffer = io.BytesIO()
        image.save(buffer, format="JPEG", quality=95)
        image_bytes = buffer.getvalue()

        result = await assess_image_quality(image_bytes)

        assert "Low resolution" in result["issues"]
        assert result["overall_score"] < 1.0
        assert any(
            "higher resolution" in rec.lower() for rec in result["recommendations"]
        )

    @pytest.mark.asyncio
    async def test_scan_file_for_security_safe_image(self):
        """Test security scanning for safe image file."""

        # Create safe JPEG content
        image = Image.new("RGB", (800, 600), color="white")
        buffer = io.BytesIO()
        image.save(buffer, format="JPEG")
        safe_content = buffer.getvalue()

        result = await scan_file_for_security(safe_content, "test.jpg")

        assert result["is_safe"] is True
        assert len(result["threats_detected"]) == 0
        assert "scan_timestamp" in result

    @pytest.mark.asyncio
    async def test_scan_file_for_security_suspicious_extension(self):
        """Test security scanning detects suspicious file extension."""

        safe_content = b"fake image content"

        result = await scan_file_for_security(safe_content, "test.jpg.exe")

        assert result["is_safe"] is False
        assert any(
            "suspicious file extension" in threat.lower()
            for threat in result["threats_detected"]
        )

    @pytest.mark.asyncio
    async def test_scan_file_for_security_embedded_executable(self):
        """Test security scanning detects embedded executable."""

        # Content with PE executable header
        malicious_content = b"MZ" + b"fake image content"

        result = await scan_file_for_security(malicious_content, "test.jpg")

        assert result["is_safe"] is False
        assert any(
            "executable" in threat.lower() for threat in result["threats_detected"]
        )

    @pytest.mark.asyncio
    @patch("app.services.file_upload.upload_to_s3")
    @patch("app.services.file_upload.validate_file")
    @patch("app.services.file_upload.scan_file_for_security")
    @patch("app.services.file_upload.assess_image_quality")
    async def test_upload_verification_document_enhanced(
        self,
        mock_assess_quality,
        mock_scan_security,
        mock_validate,
        mock_upload_s3,
        mock_upload_file,
    ):
        """Test enhanced verification document upload."""

        # Setup mocks
        mock_validate.return_value = {
            "file_size": 500000,
            "mime_type": "image/jpeg",
            "content": b"fake image content",
            "width": 1200,
            "height": 800,
            "format": "JPEG",
        }

        mock_scan_security.return_value = {
            "is_safe": True,
            "threats_detected": [],
            "scan_timestamp": datetime.utcnow().isoformat(),
        }

        mock_assess_quality.return_value = {
            "overall_score": 0.9,
            "issues": [],
            "is_acceptable": True,
            "recommendations": [],
        }

        mock_upload_s3.return_value = "https://example.com/uploaded-file.jpg"

        user_id = uuid4()
        result = await upload_verification_document(
            mock_upload_file, user_id, "document_front"
        )

        assert result["file_url"] == "https://example.com/uploaded-file.jpg"
        assert result["document_type"] == "document_front"
        assert result["security_scan"]["is_safe"] is True
        assert result["quality_assessment"]["is_acceptable"] is True
        assert "upload_timestamp" in result

        # Verify all security checks were called
        mock_scan_security.assert_called_once()
        mock_assess_quality.assert_called_once()


class TestBackgroundProcessingTasks:
    """Test background document processing tasks."""

    @pytest.fixture
    def mock_verification(self):
        """Mock verification object."""
        verification = Mock()
        verification.id = uuid4()
        verification.verification_type.value = "cedula"
        verification.document_number = "00112345678"
        verification.verification_status = Mock()
        verification.verification_status.value = "processing"
        return verification

    @pytest.fixture
    def mock_document(self):
        """Mock verification document."""
        document = Mock()
        document.id = uuid4()
        document.document_type.value = "document_front"
        document.file_url = "https://example.com/document.jpg"
        document.is_processed = False
        return document

    @pytest.mark.asyncio
    @patch("app.services.document_processing_tasks.get_db_session")
    @patch("app.services.document_processing_tasks.process_verification_document")
    async def test_process_single_document_success(
        self, mock_process_doc, mock_db_session, mock_document, mock_verification
    ):
        """Test successful single document processing."""

        # Setup mocks
        mock_db = AsyncMock()
        mock_db_session.return_value.__aenter__.return_value = mock_db

        mock_process_doc.return_value = {
            "success": True,
            "ocr_result": {"extracted_text": "CEDULA DE IDENTIDAD", "confidence": 0.92},
            "quality_check": {"score": 0.85, "issues": []},
        }

        result = await process_single_document(
            mock_document, mock_verification, mock_db
        )

        assert result["success"] is True
        assert mock_document.is_processed is True
        assert mock_document.ocr_confidence == 0.92
        mock_db.commit.assert_called()

    @pytest.mark.asyncio
    @patch("app.services.document_processing_tasks.get_db_session")
    @patch("app.services.document_processing_tasks.process_verification_document")
    async def test_process_single_document_failure(
        self, mock_process_doc, mock_db_session, mock_document, mock_verification
    ):
        """Test single document processing failure."""

        # Setup mocks
        mock_db = AsyncMock()
        mock_db_session.return_value.__aenter__.return_value = mock_db

        mock_process_doc.side_effect = Exception("OCR processing failed")

        result = await process_single_document(
            mock_document, mock_verification, mock_db
        )

        assert result["success"] is False
        assert "OCR processing failed" in result["error"]
        assert mock_document.is_processed is False
        assert mock_document.processing_error == "OCR processing failed"

    @pytest.mark.asyncio
    @patch("app.services.document_processing_tasks.get_db_session")
    async def test_get_processing_queue_status(self, mock_db_session):
        """Test processing queue status retrieval."""

        # Setup mocks
        mock_db = AsyncMock()
        mock_db_session.return_value.__aenter__.return_value = mock_db

        # Mock query results
        mock_processing_result = Mock()
        mock_processing_result.scalars.return_value.all.return_value = [
            Mock(),
            Mock(),
        ]  # 2 processing

        mock_pending_result = Mock()
        mock_pending_result.scalars.return_value.all.return_value = [
            Mock()
        ]  # 1 pending

        mock_db.execute.side_effect = [mock_processing_result, mock_pending_result]

        result = await get_processing_queue_status()

        assert result["status"] == "healthy"
        assert result["processing_count"] == 2
        assert result["pending_count"] == 1
        assert result["total_queue_size"] == 3
        assert "timestamp" in result

    @pytest.mark.asyncio
    @patch("app.services.document_processing_tasks.process_verification_documents_task")
    async def test_trigger_document_processing(self, mock_process_task):
        """Test triggering document processing."""

        verification_id = uuid4()
        mock_process_task.return_value = {"success": True}

        result = await trigger_document_processing(verification_id)

        assert result is True
        mock_process_task.assert_called_once_with(verification_id)

    @pytest.mark.asyncio
    @patch("app.services.document_processing_tasks.process_verification_documents_task")
    async def test_trigger_document_processing_failure(self, mock_process_task):
        """Test triggering document processing failure."""

        verification_id = uuid4()
        mock_process_task.side_effect = Exception("Task failed")

        result = await trigger_document_processing(verification_id)

        assert result is False


class TestEnhancedOCRProcessing:
    """Test enhanced OCR processing functionality."""

    @pytest.fixture
    def enhanced_textract_response(self):
        """Enhanced mock Textract response with more realistic data."""
        return {
            "Blocks": [
                {
                    "Id": "1",
                    "BlockType": "LINE",
                    "Text": "REPUBLICA DOMINICANA",
                    "Confidence": 98.5,
                },
                {
                    "Id": "2",
                    "BlockType": "LINE",
                    "Text": "CEDULA DE IDENTIDAD Y ELECTORAL",
                    "Confidence": 97.2,
                },
                {
                    "Id": "3",
                    "BlockType": "LINE",
                    "Text": "001-1234567-8",
                    "Confidence": 95.8,
                },
                {
                    "Id": "4",
                    "BlockType": "LINE",
                    "Text": "JUAN CARLOS PEREZ MARTINEZ",
                    "Confidence": 92.3,
                },
                {
                    "Id": "5",
                    "BlockType": "LINE",
                    "Text": "FECHA NACIMIENTO: 15/03/1985",
                    "Confidence": 89.1,
                },
                {"Id": "6", "BlockType": "LINE", "Text": "SEXO: M", "Confidence": 94.7},
                {
                    "Id": "7",
                    "BlockType": "LINE",
                    "Text": "NACIONALIDAD: DOMINICANA",
                    "Confidence": 91.2,
                },
            ]
        }

    @pytest.mark.asyncio
    @patch("app.services.ocr_service.textract_client")
    async def test_process_cedula_ocr_enhanced_success(
        self, mock_textract, enhanced_textract_response, sample_image_bytes
    ):
        """Test enhanced cédula OCR processing with realistic data."""

        mock_textract.analyze_document.return_value = enhanced_textract_response

        result = await process_cedula_ocr(sample_image_bytes)

        assert result["success"] is True
        assert result["confidence"] > 0.9
        assert "001-1234567-8" in result["extracted_text"]
        assert "JUAN CARLOS PEREZ MARTINEZ" in result["extracted_text"]

        # Check enhanced cedula data parsing
        cedula_data = result["cedula_data"]
        assert cedula_data["cedula_number"] == "00112345678"
        assert "JUAN CARLOS" in cedula_data["name"]
        assert cedula_data["birth_date"] is not None
        assert cedula_data["sex"] == "M"
        assert cedula_data["nationality"] == "Dominicana"

        # Check validation issues
        assert "validation_issues" in result
        assert "extraction_stats" in result
        assert result["extraction_stats"]["lines_extracted"] == 7

    @pytest.mark.asyncio
    async def test_process_cedula_ocr_empty_input(self):
        """Test OCR processing with empty input."""

        result = await process_cedula_ocr(b"")

        assert result["success"] is False
        assert "empty document" in result["error"].lower()

    @pytest.mark.asyncio
    async def test_process_cedula_ocr_oversized_input(self):
        """Test OCR processing with oversized input."""

        # Create oversized content (>10MB)
        oversized_content = b"x" * (11 * 1024 * 1024)

        result = await process_cedula_ocr(oversized_content)

        assert result["success"] is False
        assert "too large" in result["error"].lower()

    def test_validate_extracted_cedula_data_valid(self):
        """Test validation of valid extracted cédula data."""

        cedula_data = {
            "cedula_number": "00112345678",
            "name": "JUAN CARLOS",
            "birth_date": "1985-03-15T00:00:00",
            "parsing_confidence": 0.85,
        }

        issues = validate_extracted_cedula_data(cedula_data)

        # Should have minimal issues for valid data
        assert (
            len(issues) <= 1
        )  # Might have check digit issue depending on implementation

    def test_validate_extracted_cedula_data_invalid(self):
        """Test validation of invalid extracted cédula data."""

        cedula_data = {
            "cedula_number": "123",  # Too short
            "name": "X",  # Too short
            "birth_date": "2020-01-01T00:00:00",  # Too young
            "parsing_confidence": 0.2,  # Low confidence
        }

        issues = validate_extracted_cedula_data(cedula_data)

        assert len(issues) >= 3
        assert any("invalid cédula number format" in issue.lower() for issue in issues)
        assert any(
            "name" in issue.lower() and "short" in issue.lower() for issue in issues
        )
        assert any("under 16" in issue.lower() for issue in issues)
        assert any("low parsing confidence" in issue.lower() for issue in issues)


if __name__ == "__main__":
    pytest.main([__file__])
