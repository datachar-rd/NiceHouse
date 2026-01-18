"""File upload service for chat and verification documents."""

import io
import logging
import mimetypes
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional
from uuid import UUID

import aiofiles
import boto3
from botocore.exceptions import ClientError
from fastapi import HTTPException, UploadFile, status
from PIL import Image

from ..config import settings
from ..utils.exceptions import NiceHouseError

logger = logging.getLogger(__name__)


class FileUploadError(NiceHouseError):
    """File upload related errors."""

    error_code = "FILE_UPLOAD_ERROR"


class FileSizeError(FileUploadError):
    """File size exceeds limit."""

    error_code = "FILE_SIZE_EXCEEDED"


class FileTypeError(FileUploadError):
    """Invalid file type."""

    error_code = "INVALID_FILE_TYPE"


# Initialize S3 client
s3_client = None


def get_s3_client():
    """Get S3 client instance."""
    global s3_client
    if s3_client is None:
        s3_client = boto3.client(
            "s3",
            aws_access_key_id=settings.aws.access_key_id,
            aws_secret_access_key=(
                settings.aws.secret_access_key.get_secret_value()
                if settings.aws.secret_access_key
                else None
            ),
            region_name=settings.aws.region,
            endpoint_url=settings.aws.s3_endpoint_url,
        )
    return s3_client


async def validate_file(
    file: UploadFile, allowed_types: List[str], max_size: int
) -> Dict[str, Any]:
    """Validate uploaded file."""

    # Check file size
    file_size = 0
    content = await file.read()
    file_size = len(content)
    await file.seek(0)  # Reset file pointer

    if file_size > max_size:
        raise FileSizeError(f"File size {file_size} exceeds maximum {max_size} bytes")

    # Detect MIME type
    detected_type = mimetypes.guess_type(file.filename)[0]
    if not detected_type:
        # Try to detect from content
        if content.startswith(b"\xff\xd8\xff"):
            detected_type = "image/jpeg"
        elif content.startswith(b"\x89PNG"):
            detected_type = "image/png"
        elif content.startswith(b"WEBP", 8):
            detected_type = "image/webp"
        else:
            detected_type = "application/octet-stream"

    # Validate file type
    if detected_type not in allowed_types:
        raise FileTypeError(
            f"File type {detected_type} not allowed. Allowed types: {allowed_types}"
        )

    # Get image dimensions if it's an image
    image_info = {}
    if detected_type.startswith("image/"):
        try:
            image = Image.open(file.file)
            image_info = {
                "width": image.width,
                "height": image.height,
                "format": image.format,
            }
            await file.seek(0)  # Reset file pointer
        except Exception as e:
            logger.warning(f"Could not get image dimensions: {e}")

    return {
        "file_size": file_size,
        "mime_type": detected_type,
        "content": content,
        **image_info,
    }


async def upload_to_s3(
    content: bytes,
    key: str,
    bucket: str,
    mime_type: str,
    metadata: Optional[Dict[str, str]] = None,
) -> str:
    """Upload file to S3 and return URL."""

    try:
        s3 = get_s3_client()

        extra_args = {"ContentType": mime_type, "ServerSideEncryption": "AES256"}

        if metadata:
            extra_args["Metadata"] = metadata

        # Upload file
        s3.put_object(Bucket=bucket, Key=key, Body=content, **extra_args)

        # Return URL
        if settings.aws.s3_cdn_url:
            return f"{settings.aws.s3_cdn_url}/{key}"
        else:
            return f"https://{bucket}.s3.{settings.aws.region}.amazonaws.com/{key}"

    except ClientError as e:
        logger.error(f"S3 upload failed: {e}")
        raise FileUploadError(f"Failed to upload file: {str(e)}")


async def generate_thumbnail(
    image_content: bytes, max_size: tuple = (300, 300)
) -> Optional[bytes]:
    """Generate thumbnail for image."""
    try:
        import io

        image = Image.open(io.BytesIO(image_content))

        # Convert to RGB if necessary
        if image.mode in ("RGBA", "LA", "P"):
            image = image.convert("RGB")

        # Generate thumbnail
        image.thumbnail(max_size, Image.Resampling.LANCZOS)

        # Save as JPEG
        output = io.BytesIO()
        image.save(output, format="JPEG", quality=85, optimize=True)
        return output.getvalue()

    except Exception as e:
        logger.warning(f"Thumbnail generation failed: {e}")
        return None


async def upload_chat_file(file: UploadFile, user_id: UUID) -> Dict[str, Any]:
    """Upload file for chat message."""

    # Validate file
    allowed_types = [
        "image/jpeg",
        "image/png",
        "image/webp",
        "image/gif",
        "application/pdf",
        "text/plain",
        "application/msword",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ]
    max_size = 10 * 1024 * 1024  # 10MB

    file_info = await validate_file(file, allowed_types, max_size)

    # Generate unique filename
    file_extension = Path(file.filename).suffix.lower()
    unique_filename = f"{uuid.uuid4()}{file_extension}"

    # Upload path
    upload_key = (
        f"chat/{datetime.utcnow().strftime('%Y/%m/%d')}/{user_id}/{unique_filename}"
    )

    # Upload to S3
    file_url = await upload_to_s3(
        file_info["content"],
        upload_key,
        settings.aws.s3_bucket_media,
        file_info["mime_type"],
        metadata={
            "user_id": str(user_id),
            "original_filename": file.filename,
            "upload_type": "chat_file",
        },
    )

    result = {
        "filename": unique_filename,
        "original_filename": file.filename,
        "file_url": file_url,
        "file_size": file_info["file_size"],
        "mime_type": file_info["mime_type"],
    }

    # Add image-specific data
    if file_info["mime_type"].startswith("image/"):
        result.update(
            {
                "image_width": file_info.get("width"),
                "image_height": file_info.get("height"),
            }
        )

        # Generate and upload thumbnail
        thumbnail_content = await generate_thumbnail(file_info["content"])
        if thumbnail_content:
            thumbnail_key = f"chat/thumbnails/{datetime.utcnow().strftime('%Y/%m/%d')}/{user_id}/{unique_filename}"
            thumbnail_url = await upload_to_s3(
                thumbnail_content,
                thumbnail_key,
                settings.aws.s3_bucket_media,
                "image/jpeg",
                metadata={
                    "user_id": str(user_id),
                    "original_file": upload_key,
                    "upload_type": "chat_thumbnail",
                },
            )
            result["thumbnail_url"] = thumbnail_url

    logger.info(f"Chat file uploaded: {unique_filename} for user {user_id}")

    return result


async def upload_verification_document(
    file: UploadFile, user_id: UUID, document_type: str
) -> Dict[str, Any]:
    """Upload document for identity verification with enhanced security and validation."""

    # Validate file for verification documents
    allowed_types = ["image/jpeg", "image/png", "image/webp", "application/pdf"]
    max_size = 10 * 1024 * 1024  # 10MB

    file_info = await validate_file(file, allowed_types, max_size)

    # Enhanced security scanning
    security_scan = await scan_file_for_security(file_info["content"], file.filename)
    if not security_scan["is_safe"]:
        raise FileUploadError(
            f"Security scan failed: {', '.join(security_scan['threats_detected'])}"
        )

    # Additional validation for verification documents
    await validate_verification_document(file_info, document_type)

    # Generate unique filename with timestamp
    file_extension = Path(file.filename).suffix.lower()
    timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
    unique_filename = f"{timestamp}_{uuid.uuid4()}{file_extension}"

    # Upload path for verification documents (more secure bucket)
    upload_key = f"verification/{datetime.utcnow().strftime('%Y/%m/%d')}/{user_id}/{document_type}/{unique_filename}"

    # Upload to secure documents bucket with enhanced metadata
    file_url = await upload_to_s3(
        file_info["content"],
        upload_key,
        settings.aws.s3_bucket_docs,
        file_info["mime_type"],
        metadata={
            "user_id": str(user_id),
            "document_type": document_type,
            "original_filename": file.filename,
            "upload_type": "verification_document",
            "upload_timestamp": datetime.utcnow().isoformat(),
            "file_hash": calculate_file_hash(file_info["content"]),
            "security_scan_passed": "true",
        },
    )

    result = {
        "filename": unique_filename,
        "original_filename": file.filename,
        "file_url": file_url,
        "file_size": file_info["file_size"],
        "mime_type": file_info["mime_type"],
        "document_type": document_type,
        "security_scan": security_scan,
        "upload_timestamp": datetime.utcnow().isoformat(),
    }

    # Add image-specific data
    if file_info["mime_type"].startswith("image/"):
        result.update(
            {
                "image_width": file_info.get("width"),
                "image_height": file_info.get("height"),
                "image_format": file_info.get("format"),
            }
        )

        # Perform basic image quality assessment
        quality_assessment = await assess_image_quality(file_info["content"])
        result["quality_assessment"] = quality_assessment

    logger.info(f"Verification document uploaded: {unique_filename} for user {user_id}")

    return result


async def delete_file_from_s3(file_url: str) -> bool:
    """Delete file from S3."""
    try:
        s3 = get_s3_client()

        # Extract key from URL
        # Handle both CDN and direct S3 URLs
        if settings.aws.s3_cdn_url and file_url.startswith(settings.aws.s3_cdn_url):
            key = file_url.replace(f"{settings.aws.s3_cdn_url}/", "")
            bucket = settings.aws.s3_bucket_media  # Assume media bucket for CDN
        else:
            # Parse S3 URL
            parts = file_url.replace("https://", "").split("/", 1)
            if len(parts) < 2:
                return False

            bucket_with_domain = parts[0]
            key = parts[1]

            # Extract bucket name
            if ".s3." in bucket_with_domain:
                bucket = bucket_with_domain.split(".s3.")[0]
            else:
                return False

        # Delete file
        s3.delete_object(Bucket=bucket, Key=key)

        logger.info(f"File deleted from S3: {key}")
        return True

    except Exception as e:
        logger.error(f"Failed to delete file from S3: {e}")
        return False


async def validate_verification_document(
    file_info: Dict[str, Any], document_type: str
) -> None:
    """Validate verification document specific requirements."""

    # Document type specific validation
    if document_type in ["document_front", "document_back"]:
        # Must be image for document photos
        if not file_info["mime_type"].startswith("image/"):
            raise FileTypeError("Document photos must be images")

        # Minimum resolution requirements
        if file_info.get("width", 0) < 800 or file_info.get("height", 0) < 600:
            raise FileUploadError("Document image resolution too low (minimum 800x600)")

    elif document_type == "selfie":
        # Must be image
        if not file_info["mime_type"].startswith("image/"):
            raise FileTypeError("Selfie must be an image")

        # Minimum resolution for face detection
        if file_info.get("width", 0) < 400 or file_info.get("height", 0) < 400:
            raise FileUploadError("Selfie resolution too low (minimum 400x400)")


async def assess_image_quality(image_content: bytes) -> Dict[str, Any]:
    """Assess image quality for verification documents."""

    quality_result = {
        "overall_score": 1.0,
        "issues": [],
        "recommendations": [],
        "is_acceptable": True,
        "metrics": {},
    }

    try:
        import numpy as np
        from PIL import Image, ImageStat

        image = Image.open(io.BytesIO(image_content))

        # Check image dimensions
        width, height = image.size
        min_dimension = min(width, height)
        quality_result["metrics"]["dimensions"] = {"width": width, "height": height}

        if min_dimension < 800:
            quality_result["issues"].append("Low resolution")
            quality_result["overall_score"] -= 0.2
            quality_result["recommendations"].append(
                "Use higher resolution camera (minimum 800px)"
            )

        # Convert to grayscale for analysis
        if image.mode != "L":
            image_gray = image.convert("L")
        else:
            image_gray = image

        # Calculate sharpness (Laplacian variance)
        img_array = np.array(image_gray)
        laplacian_var = (
            cv2.Laplacian(img_array, cv2.CV_64F).var()
            if "cv2" in globals()
            else np.var(img_array)
        )
        quality_result["metrics"]["sharpness"] = laplacian_var

        if laplacian_var < 100:  # Threshold for blur detection
            quality_result["issues"].append("Image appears blurred")
            quality_result["overall_score"] -= 0.3
            quality_result["recommendations"].append(
                "Ensure good lighting and steady hands"
            )

        # Check brightness and contrast
        stat = ImageStat.Stat(image_gray)
        mean_brightness = stat.mean[0]
        brightness_std = stat.stddev[0]

        quality_result["metrics"]["brightness"] = {
            "mean": mean_brightness,
            "std": brightness_std,
        }

        if mean_brightness < 50:
            quality_result["issues"].append("Image too dark")
            quality_result["overall_score"] -= 0.2
            quality_result["recommendations"].append("Use better lighting")
        elif mean_brightness > 200:
            quality_result["issues"].append("Image too bright/overexposed")
            quality_result["overall_score"] -= 0.2
            quality_result["recommendations"].append(
                "Reduce lighting or avoid direct flash"
            )

        # Check contrast
        if brightness_std < 20:
            quality_result["issues"].append("Low contrast")
            quality_result["overall_score"] -= 0.1
            quality_result["recommendations"].append("Improve lighting conditions")

        # Check for potential motion blur (edge detection)
        try:
            import cv2

            edges = cv2.Canny(img_array, 50, 150)
            edge_density = np.sum(edges > 0) / edges.size
            quality_result["metrics"]["edge_density"] = edge_density

            if edge_density < 0.05:
                quality_result["issues"].append("Possible motion blur")
                quality_result["overall_score"] -= 0.15
                quality_result["recommendations"].append(
                    "Hold camera steady when taking photo"
                )
        except ImportError:
            # OpenCV not available, skip edge detection
            pass

        # Overall quality assessment
        quality_result["overall_score"] = max(0.0, quality_result["overall_score"])
        quality_result["is_acceptable"] = quality_result["overall_score"] >= 0.6

        if not quality_result["is_acceptable"]:
            quality_result["recommendations"].append(
                "Consider retaking the photo with better conditions"
            )

    except Exception as e:
        logger.error(f"Image quality assessment failed: {e}")
        quality_result = {
            "overall_score": 0.5,
            "issues": ["Quality assessment failed"],
            "recommendations": ["Please ensure image is valid and try again"],
            "is_acceptable": True,  # Don't block upload on assessment failure
            "metrics": {},
            "error": str(e),
        }

    return quality_result


def calculate_file_hash(content: bytes) -> str:
    """Calculate SHA-256 hash of file content."""
    import hashlib

    return hashlib.sha256(content).hexdigest()


async def scan_file_for_security(file_content: bytes, filename: str) -> Dict[str, Any]:
    """Enhanced security scanning for verification documents."""

    scan_result = {
        "is_safe": True,
        "threats_detected": [],
        "scan_timestamp": datetime.utcnow().isoformat(),
        "scan_details": {},
    }

    # File size validation
    if len(file_content) > 10 * 1024 * 1024:  # 10MB
        scan_result["is_safe"] = False
        scan_result["threats_detected"].append("File size exceeds security limit")

    scan_result["scan_details"]["file_size"] = len(file_content)

    # Check for embedded executables and suspicious content
    if filename.lower().endswith((".jpg", ".jpeg", ".png", ".gif", ".webp")):
        # Look for executable signatures
        dangerous_signatures = [
            (b"MZ", "PE executable header"),
            (b"\x7fELF", "ELF executable header"),
            (b"\xfe\xed\xfa", "Mach-O executable header"),
            (b"PK\x03\x04", "ZIP archive (potential polyglot)"),
            (b"\x50\x4b\x03\x04", "ZIP archive header"),
            (b"<script", "Embedded script tag"),
            (b"javascript:", "JavaScript protocol"),
            (b"data:text/html", "HTML data URI"),
        ]

        threats_found = []
        for signature, description in dangerous_signatures:
            if signature in file_content:
                threats_found.append(description)

        if threats_found:
            scan_result["is_safe"] = False
            scan_result["threats_detected"].extend(threats_found)

    # Check filename for suspicious patterns
    suspicious_patterns = [
        # Executable extensions
        ".exe",
        ".bat",
        ".cmd",
        ".com",
        ".pif",
        ".scr",
        ".vbs",
        ".js",
        ".jar",
        ".msi",
        ".dll",
        ".sys",
        ".drv",
        ".bin",
        ".app",
        ".deb",
        ".rpm",
        # Script extensions
        ".php",
        ".asp",
        ".jsp",
        ".py",
        ".rb",
        ".pl",
        ".sh",
        # Double extensions
        ".jpg.exe",
        ".png.scr",
        ".pdf.bat",
    ]

    filename_lower = filename.lower()
    suspicious_found = [
        ext for ext in suspicious_patterns if filename_lower.endswith(ext)
    ]

    if suspicious_found:
        scan_result["is_safe"] = False
        scan_result["threats_detected"].append(
            f"Suspicious file extension: {suspicious_found[0]}"
        )

    # Check for unusual file structure
    if filename.lower().endswith((".jpg", ".jpeg")):
        # JPEG should start with FFD8 and end with FFD9
        if not file_content.startswith(b"\xff\xd8"):
            scan_result["threats_detected"].append("Invalid JPEG header")
        if not file_content.endswith(b"\xff\xd9"):
            scan_result["threats_detected"].append("Invalid JPEG footer")

    elif filename.lower().endswith(".png"):
        # PNG should start with PNG signature
        if not file_content.startswith(b"\x89PNG\r\n\x1a\n"):
            scan_result["threats_detected"].append("Invalid PNG header")

    # Check for excessively long filenames (potential buffer overflow)
    if len(filename) > 255:
        scan_result["is_safe"] = False
        scan_result["threats_detected"].append("Filename too long")

    # Check for null bytes in filename
    if "\x00" in filename:
        scan_result["is_safe"] = False
        scan_result["threats_detected"].append("Null bytes in filename")

    # Update safety status
    if scan_result["threats_detected"]:
        scan_result["is_safe"] = False

    scan_result["scan_details"]["threats_checked"] = len(dangerous_signatures) + len(
        suspicious_patterns
    )

    return scan_result
