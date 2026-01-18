"""Image processing utilities."""

import hashlib
import io
import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Any, BinaryIO, Dict, Optional, Tuple

import exifread
import magic
from PIL import ExifTags, Image, ImageDraw, ImageFont, ImageOps
from PIL.Image import Resampling

from ..config import settings
from ..models.image import ImageFormat, ImageSize

logger = logging.getLogger(__name__)


class ImageValidationError(Exception):
    """Image validation error."""

    pass


class ImageProcessingError(Exception):
    """Image processing error."""

    pass


class ImageUtils:
    """Image processing and validation utilities."""

    # Supported formats mapping
    FORMAT_MAPPING = {
        ImageFormat.JPEG: "JPEG",
        ImageFormat.PNG: "PNG",
        ImageFormat.WEBP: "WebP",
        ImageFormat.AVIF: "AVIF",
    }

    # Size configurations
    SIZE_CONFIGS = {
        ImageSize.THUMBNAIL: settings.images.thumbnail_size,
        ImageSize.SMALL: settings.images.small_size,
        ImageSize.MEDIUM: settings.images.medium_size,
        ImageSize.LARGE: settings.images.large_size,
    }

    # Quality settings by format
    QUALITY_SETTINGS = {
        ImageFormat.JPEG: settings.images.jpeg_quality,
        ImageFormat.WEBP: settings.images.webp_quality,
        ImageFormat.AVIF: settings.images.avif_quality,
        ImageFormat.PNG: None,  # PNG is lossless
    }

    @staticmethod
    def validate_file_type(file_data: bytes, filename: str) -> str:
        """
        Validate file type using magic numbers.

        Args:
            file_data: File content as bytes
            filename: Original filename

        Returns:
            MIME type string

        Raises:
            ImageValidationError: If file type is invalid
        """
        try:
            # Use python-magic to detect actual MIME type
            mime_type = magic.from_buffer(file_data, mime=True)

            # Validate against allowed types
            if mime_type not in settings.images.allowed_mime_types:
                raise ImageValidationError(
                    f"File type {mime_type} not allowed. Allowed types: {settings.images.allowed_mime_types}"
                )

            # Additional validation for specific types
            if mime_type.startswith("image/"):
                try:
                    # Try to open with PIL to ensure it's a valid image
                    with Image.open(io.BytesIO(file_data)) as img:
                        # Basic validation
                        if img.width <= 0 or img.height <= 0:
                            raise ImageValidationError("Invalid image dimensions")

                        # Size validation
                        if len(file_data) > settings.images.max_file_size:
                            size_mb = len(file_data) / (1024 * 1024)
                            max_mb = settings.images.max_file_size / (1024 * 1024)
                            raise ImageValidationError(
                                f"File too large: {size_mb:.1f}MB (max: {max_mb:.1f}MB)"
                            )

                except Exception as e:
                    raise ImageValidationError(f"Invalid image file: {e}")

            return mime_type

        except Exception as e:
            logger.error(f"File validation failed: {e}")
            raise ImageValidationError(f"File validation failed: {e}")

    @staticmethod
    def extract_image_metadata(file_data: bytes) -> Dict[str, Any]:
        """
        Extract comprehensive image metadata.

        Args:
            file_data: Image content as bytes

        Returns:
            Dictionary with image metadata
        """
        metadata = {
            "extracted_at": datetime.utcnow().isoformat(),
            "file_size": len(file_data),
            "exif": {},
            "dimensions": {},
            "format": {},
            "quality_metrics": {},
        }

        try:
            with Image.open(io.BytesIO(file_data)) as img:
                # Basic image info
                metadata["dimensions"] = {
                    "width": img.width,
                    "height": img.height,
                    "aspect_ratio": (
                        round(img.width / img.height, 3) if img.height > 0 else 1.0
                    ),
                    "orientation": (
                        "landscape"
                        if img.width > img.height
                        else "portrait" if img.height > img.width else "square"
                    ),
                }

                metadata["format"] = {
                    "mode": img.mode,
                    "format": img.format,
                    "has_transparency": img.mode in ("RGBA", "LA")
                    or "transparency" in img.info,
                }

                # Extract EXIF data if available
                if (
                    settings.images.extract_exif
                    and hasattr(img, "_getexif")
                    and img._getexif()
                ):
                    exif_dict = {}
                    exif = img._getexif()

                    for tag, value in exif.items():
                        tag_name = ExifTags.TAGS.get(tag, tag)

                        # Convert bytes to string for JSON serialization
                        if isinstance(value, bytes):
                            try:
                                value = value.decode("utf-8", errors="ignore")
                            except:
                                value = str(value)

                        # Handle datetime objects
                        if isinstance(value, datetime):
                            value = value.isoformat()

                        exif_dict[str(tag_name)] = str(value)[:200]  # Limit length

                    metadata["exif"] = exif_dict

                # Calculate quality metrics
                metadata["quality_metrics"] = ImageUtils._calculate_quality_metrics(img)

        except Exception as e:
            logger.warning(f"Failed to extract complete metadata: {e}")
            # Return basic metadata even if extraction fails
            pass

        return metadata

    @staticmethod
    def _calculate_quality_metrics(img: Image.Image) -> Dict[str, float]:
        """Calculate image quality metrics."""
        metrics = {}

        try:
            # Convert to grayscale for analysis
            gray = img.convert("L")
            pixels = list(gray.getdata())

            # Calculate brightness (0-100)
            brightness = sum(pixels) / len(pixels) / 255 * 100
            metrics["brightness"] = round(brightness, 2)

            # Simple blur detection using variance of Laplacian
            # This is a basic implementation - could be enhanced
            import numpy as np

            # Convert to numpy array for calculation
            img_array = np.array(gray)

            # Calculate Laplacian variance (higher = sharper)
            laplacian_var = np.var(np.gradient(img_array))

            # Convert to 0-100 scale (higher = less blurry)
            blur_score = min(100, laplacian_var * 100)
            metrics["blur_score"] = round(blur_score, 2)

        except Exception as e:
            logger.warning(f"Failed to calculate quality metrics: {e}")
            metrics["brightness"] = 50.0  # Default middle value
            metrics["blur_score"] = 50.0  # Default middle value

        return metrics

    @staticmethod
    def generate_file_hash(file_data: bytes) -> str:
        """Generate SHA-256 hash of file content."""
        return hashlib.sha256(file_data).hexdigest()

    @staticmethod
    def auto_orient_image(img: Image.Image) -> Image.Image:
        """Auto-orient image based on EXIF orientation."""
        if not settings.images.auto_orient:
            return img

        try:
            return ImageOps.exif_transpose(img)
        except Exception as e:
            logger.warning(f"Failed to auto-orient image: {e}")
            return img

    @staticmethod
    def resize_image(
        img: Image.Image,
        size: Tuple[int, int],
        maintain_aspect: bool = True,
        fill_color: Tuple[int, int, int, int] = (255, 255, 255, 0),
    ) -> Image.Image:
        """
        Resize image with various options.

        Args:
            img: PIL Image object
            size: Target size (width, height)
            maintain_aspect: Whether to maintain aspect ratio
            fill_color: Background color for letterboxing (RGBA)

        Returns:
            Resized PIL Image
        """
        try:
            target_width, target_height = size

            if maintain_aspect:
                # Calculate aspect-preserving size
                img_ratio = img.width / img.height
                target_ratio = target_width / target_height

                if img_ratio > target_ratio:
                    # Image is wider - fit to width
                    new_width = target_width
                    new_height = int(target_width / img_ratio)
                else:
                    # Image is taller - fit to height
                    new_height = target_height
                    new_width = int(target_height * img_ratio)

                # Resize the image
                resized = img.resize((new_width, new_height), Resampling.LANCZOS)

                # Create canvas with target size
                if new_width != target_width or new_height != target_height:
                    canvas = Image.new(
                        "RGBA", (target_width, target_height), fill_color
                    )

                    # Center the resized image
                    offset_x = (target_width - new_width) // 2
                    offset_y = (target_height - new_height) // 2

                    canvas.paste(resized, (offset_x, offset_y))
                    return canvas
                else:
                    return resized
            else:
                # Stretch to fit exact size
                return img.resize((target_width, target_height), Resampling.LANCZOS)

        except Exception as e:
            logger.error(f"Failed to resize image: {e}")
            raise ImageProcessingError(f"Failed to resize image: {e}")

    @staticmethod
    def add_watermark(
        img: Image.Image, watermark_text: str = "NiceHouse RD", opacity: float = None
    ) -> Image.Image:
        """
        Add watermark to image.

        Args:
            img: PIL Image object
            watermark_text: Text to use as watermark
            opacity: Watermark opacity (0.0-1.0)

        Returns:
            Image with watermark
        """
        if not settings.images.enable_watermark:
            return img

        if opacity is None:
            opacity = settings.images.watermark_opacity

        try:
            # Create a copy to work with
            watermarked = img.copy()

            # Calculate font size based on image size
            font_size = max(12, min(watermarked.width, watermarked.height) // 30)

            # Create drawing context
            draw = ImageDraw.Draw(watermarked)

            # Try to load a font (fallback to default if not found)
            try:
                font = ImageFont.truetype("arial.ttf", font_size)
            except:
                font = ImageFont.load_default()

            # Get text size
            bbox = draw.textbbox((0, 0), watermark_text, font=font)
            text_width = bbox[2] - bbox[0]
            text_height = bbox[3] - bbox[1]

            # Position watermark in bottom right
            margin = font_size // 2
            x = watermarked.width - text_width - margin
            y = watermarked.height - text_height - margin

            # Create semi-transparent overlay
            overlay = Image.new("RGBA", watermarked.size, (255, 255, 255, 0))
            overlay_draw = ImageDraw.Draw(overlay)

            # Draw text with opacity
            text_color = (255, 255, 255, int(255 * opacity))
            overlay_draw.text((x, y), watermark_text, font=font, fill=text_color)

            # Composite the overlay
            if watermarked.mode != "RGBA":
                watermarked = watermarked.convert("RGBA")

            watermarked = Image.alpha_composite(watermarked, overlay)

            return watermarked

        except Exception as e:
            logger.warning(f"Failed to add watermark: {e}")
            return img

    @staticmethod
    def convert_to_format(
        img: Image.Image, format: ImageFormat, quality: Optional[int] = None
    ) -> Tuple[bytes, str]:
        """
        Convert image to specific format.

        Args:
            img: PIL Image object
            format: Target format
            quality: Compression quality (1-100)

        Returns:
            Tuple of (image_bytes, mime_type)
        """
        try:
            pil_format = ImageUtils.FORMAT_MAPPING[format]

            if quality is None:
                quality = ImageUtils.QUALITY_SETTINGS[format]

            # Prepare image for format
            output_img = img.copy()

            # Handle transparency for JPEG
            if format == ImageFormat.JPEG and output_img.mode in ("RGBA", "LA"):
                # Create white background
                background = Image.new("RGB", output_img.size, (255, 255, 255))
                if output_img.mode == "RGBA":
                    background.paste(output_img, mask=output_img.split()[-1])
                else:
                    background.paste(output_img)
                output_img = background

            # Convert to RGB for formats that don't support other modes
            if format in (ImageFormat.JPEG, ImageFormat.WEBP, ImageFormat.AVIF):
                if output_img.mode not in ("RGB", "L"):
                    output_img = output_img.convert("RGB")

            # Save to bytes
            buffer = io.BytesIO()

            save_kwargs = {"format": pil_format}

            # Add quality for lossy formats
            if quality is not None:
                if format == ImageFormat.JPEG:
                    save_kwargs.update(
                        {"quality": quality, "optimize": True, "progressive": True}
                    )
                elif format == ImageFormat.WEBP:
                    save_kwargs.update(
                        {
                            "quality": quality,
                            "method": 6,  # Better compression
                            "lossless": quality >= 100,
                        }
                    )
                elif format == ImageFormat.AVIF:
                    save_kwargs.update(
                        {
                            "quality": quality,
                            "speed": 6,  # Balance between speed and compression
                        }
                    )

            output_img.save(buffer, **save_kwargs)

            # Get MIME type
            mime_types = {
                ImageFormat.JPEG: "image/jpeg",
                ImageFormat.PNG: "image/png",
                ImageFormat.WEBP: "image/webp",
                ImageFormat.AVIF: "image/avif",
            }

            return buffer.getvalue(), mime_types[format]

        except Exception as e:
            logger.error(f"Failed to convert image to {format.value}: {e}")
            raise ImageProcessingError(
                f"Failed to convert image to {format.value}: {e}"
            )

    @staticmethod
    def create_variants(
        file_data: bytes,
        sizes: list[ImageSize] = None,
        formats: list[ImageFormat] = None,
    ) -> Dict[str, Dict[str, Any]]:
        """
        Create multiple variants of an image.

        Args:
            file_data: Original image data
            sizes: List of sizes to generate (default: all)
            formats: List of formats to generate (default: JPEG, WebP)

        Returns:
            Dictionary mapping variant keys to variant data
        """
        if sizes is None:
            sizes = [
                ImageSize.THUMBNAIL,
                ImageSize.SMALL,
                ImageSize.MEDIUM,
                ImageSize.LARGE,
            ]

        if formats is None:
            formats = [ImageFormat.JPEG, ImageFormat.WEBP]

        variants = {}

        try:
            with Image.open(io.BytesIO(file_data)) as original:
                # Auto-orient the original
                original = ImageUtils.auto_orient_image(original)

                # Add watermark if enabled
                original = ImageUtils.add_watermark(original)

                for size in sizes:
                    if size == ImageSize.ORIGINAL:
                        # Handle original size
                        for format in formats:
                            try:
                                converted_data, mime_type = (
                                    ImageUtils.convert_to_format(original, format)
                                )

                                key = f"{size.value}_{format.value}"
                                variants[key] = {
                                    "size": size,
                                    "format": format,
                                    "data": converted_data,
                                    "mime_type": mime_type,
                                    "width": original.width,
                                    "height": original.height,
                                    "file_size": len(converted_data),
                                }
                            except Exception as e:
                                logger.error(
                                    f"Failed to create {size.value}_{format.value} variant: {e}"
                                )
                    else:
                        # Handle resized variants
                        target_size = ImageUtils.SIZE_CONFIGS[size]
                        resized = ImageUtils.resize_image(original, target_size)

                        for format in formats:
                            try:
                                converted_data, mime_type = (
                                    ImageUtils.convert_to_format(resized, format)
                                )

                                key = f"{size.value}_{format.value}"
                                variants[key] = {
                                    "size": size,
                                    "format": format,
                                    "data": converted_data,
                                    "mime_type": mime_type,
                                    "width": resized.width,
                                    "height": resized.height,
                                    "file_size": len(converted_data),
                                }
                            except Exception as e:
                                logger.error(
                                    f"Failed to create {size.value}_{format.value} variant: {e}"
                                )

        except Exception as e:
            logger.error(f"Failed to create variants: {e}")
            raise ImageProcessingError(f"Failed to create variants: {e}")

        return variants

    @staticmethod
    def generate_storage_key(
        entity_type: str,
        entity_id: str,
        filename: str,
        size: Optional[ImageSize] = None,
        format: Optional[ImageFormat] = None,
    ) -> str:
        """
        Generate S3 storage key for image.

        Args:
            entity_type: Type of entity (property, user, etc.)
            entity_id: Entity ID
            filename: Original filename
            size: Image size variant
            format: Image format

        Returns:
            S3 storage key
        """
        # Clean filename
        name, ext = Path(filename).stem, Path(filename).suffix
        clean_name = "".join(c for c in name if c.isalnum() or c in "-_")[:50]

        # Build path components
        path_parts = [entity_type, str(entity_id)]

        if size:
            path_parts.append(size.value)

        # Generate filename with format
        if size and format:
            file_ext = {
                ImageFormat.JPEG: ".jpg",
                ImageFormat.PNG: ".png",
                ImageFormat.WEBP: ".webp",
                ImageFormat.AVIF: ".avif",
            }.get(format, ext)

            final_filename = f"{clean_name}_{size.value}{file_ext}"
        else:
            final_filename = f"{clean_name}{ext}"

        path_parts.append(final_filename)

        return "/".join(path_parts)

    @staticmethod
    def get_image_info(file_data: bytes) -> Dict[str, Any]:
        """
        Get basic image information quickly.

        Args:
            file_data: Image content as bytes

        Returns:
            Dictionary with basic image info
        """
        try:
            with Image.open(io.BytesIO(file_data)) as img:
                return {
                    "width": img.width,
                    "height": img.height,
                    "mode": img.mode,
                    "format": img.format,
                    "size": len(file_data),
                    "aspect_ratio": (
                        round(img.width / img.height, 3) if img.height > 0 else 1.0
                    ),
                }
        except Exception as e:
            logger.error(f"Failed to get image info: {e}")
            raise ImageProcessingError(f"Failed to get image info: {e}")


# Global utility instance
image_utils = ImageUtils()
