"""Image processing and management service."""

import json
import logging
from datetime import datetime
from typing import Any, Dict, List, Optional, Union
from uuid import UUID, uuid4

from fastapi import UploadFile
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..config import settings
from ..models.image import (
    Image,
    ImageCategory,
    ImageFormat,
    ImageSize,
    ImageStatus,
    ImageVariant,
)
from ..utils.image_utils import ImageProcessingError, ImageValidationError, image_utils
from .s3_service import S3ServiceError, s3_service

logger = logging.getLogger(__name__)


class ImageServiceError(Exception):
    """Base image service error."""

    pass


class ImageService:
    """Image processing and management service."""

    def __init__(self):
        """Initialize image service."""
        pass

    async def upload_image(
        self,
        db: AsyncSession,
        file: UploadFile,
        category: ImageCategory,
        entity_id: Optional[UUID] = None,
        uploaded_by: Optional[UUID] = None,
        title: Optional[str] = None,
        alt_text: Optional[str] = None,
        description: Optional[str] = None,
    ) -> Image:
        """
        Upload and process a single image.

        Args:
            db: Database session
            file: Uploaded file
            category: Image category
            entity_id: Related entity ID (property, user, etc.)
            uploaded_by: User who uploaded the image
            title: Image title
            alt_text: Alt text for accessibility
            description: Image description

        Returns:
            Created Image model instance
        """
        try:
            # Read file data
            file_data = await file.read()

            # Validate file
            mime_type = image_utils.validate_file_type(file_data, file.filename)

            # Extract metadata
            metadata = image_utils.extract_image_metadata(file_data)

            # Get image info
            image_info = image_utils.get_image_info(file_data)

            # Generate file hash for deduplication
            file_hash = image_utils.generate_file_hash(file_data)

            # Create image record
            image = Image(
                filename=file.filename,
                title=title,
                alt_text=alt_text,
                description=description,
                file_size=len(file_data),
                mime_type=mime_type,
                width=image_info["width"],
                height=image_info["height"],
                storage_key="",  # Will be set after S3 upload
                storage_bucket=settings.aws.s3_bucket_media,
                category=category,
                status=ImageStatus.UPLOADING,
                uploaded_by=uploaded_by,
                image_metadata=json.dumps(metadata),
            )

            # Save to database to get ID
            db.add(image)
            await db.flush()

            # Generate storage key
            entity_type = (
                category.value.split("_")[0] if "_" in category.value else "general"
            )
            storage_key = image_utils.generate_storage_key(
                entity_type=entity_type,
                entity_id=str(entity_id) if entity_id else str(image.id),
                filename=file.filename,
            )

            # Upload original to S3
            try:
                s3_url = s3_service.upload_file(
                    file_data=file_data,
                    bucket=settings.aws.s3_bucket_media,
                    key=storage_key,
                    content_type=mime_type,
                    metadata={
                        "image_id": str(image.id),
                        "category": category.value,
                        "uploaded_by": str(uploaded_by) if uploaded_by else "system",
                        "file_hash": file_hash,
                    },
                )

                # Update image record with S3 info
                image.storage_key = storage_key
                # Only store cdn_url if a real CDN is configured (not presigned URLs)
                if settings.aws.s3_cdn_url:
                    image.cdn_url = f"{settings.aws.s3_cdn_url}/{storage_key}"
                # Otherwise leave cdn_url as None - presigned URLs will be generated dynamically
                image.status = ImageStatus.PROCESSING

                await db.commit()

                # Process variants asynchronously if enabled
                if settings.images.enable_async_processing:
                    await self._process_variants_async(db, image, file_data)
                else:
                    await self._process_variants_sync(db, image, file_data)

                return image

            except S3ServiceError as e:
                image.status = ImageStatus.FAILED
                image.processing_error = str(e)
                await db.commit()
                raise ImageServiceError(f"Failed to upload image: {e}")

        except (ImageValidationError, ImageProcessingError) as e:
            raise ImageServiceError(f"Image validation/processing failed: {e}")
        except Exception as e:
            logger.error(f"Unexpected error in upload_image: {e}")
            raise ImageServiceError(f"Failed to upload image: {e}")

    async def _process_variants_sync(
        self, db: AsyncSession, image: Image, file_data: bytes
    ) -> None:
        """Process image variants synchronously."""
        try:
            # Generate variants
            variants_data = image_utils.create_variants(
                file_data=file_data,
                sizes=[
                    ImageSize.THUMBNAIL,
                    ImageSize.SMALL,
                    ImageSize.MEDIUM,
                    ImageSize.LARGE,
                ],
                formats=[ImageFormat.JPEG, ImageFormat.WEBP],
            )

            # Upload each variant
            for variant_key, variant_info in variants_data.items():
                await self._upload_variant(db, image, variant_info)

            # Update image status
            image.status = ImageStatus.READY
            image.has_thumbnail = any(
                v["size"] == ImageSize.THUMBNAIL for v in variants_data.values()
            )
            image.has_webp = any(
                v["format"] == ImageFormat.WEBP for v in variants_data.values()
            )

            await db.commit()

        except Exception as e:
            logger.error(f"Failed to process variants for image {image.id}: {e}")
            image.status = ImageStatus.FAILED
            image.processing_error = str(e)
            await db.commit()

    async def _process_variants_async(
        self, db: AsyncSession, image: Image, file_data: bytes
    ) -> None:
        """Process image variants asynchronously (placeholder for Celery task)."""
        # In a full implementation, this would queue a Celery task
        # For now, we'll process synchronously
        await self._process_variants_sync(db, image, file_data)

    async def _upload_variant(
        self, db: AsyncSession, image: Image, variant_info: Dict[str, Any]
    ) -> ImageVariant:
        """Upload a single image variant."""
        try:
            size = variant_info["size"]
            format = variant_info["format"]

            # Generate storage key for variant
            entity_type = (
                image.category.value.split("_")[0]
                if "_" in image.category.value
                else "general"
            )
            storage_key = image_utils.generate_storage_key(
                entity_type=entity_type,
                entity_id=(
                    str(image.uploaded_by) if image.uploaded_by else str(image.id)
                ),
                filename=image.filename,
                size=size,
                format=format,
            )

            # Upload to S3
            s3_url = s3_service.upload_file(
                file_data=variant_info["data"],
                bucket=settings.aws.s3_bucket_media,
                key=storage_key,
                content_type=variant_info["mime_type"],
                metadata={
                    "image_id": str(image.id),
                    "size": size.value,
                    "format": format.value,
                },
            )

            # Create variant record
            # Only store cdn_url if a real CDN is configured
            cdn_url = (
                f"{settings.aws.s3_cdn_url}/{storage_key}"
                if settings.aws.s3_cdn_url
                else None
            )
            variant = ImageVariant(
                image_id=image.id,
                size=size,
                format=format,
                filename=f"{image.filename}_{size.value}.{format.value}",
                file_size=variant_info["file_size"],
                mime_type=variant_info["mime_type"],
                width=variant_info["width"],
                height=variant_info["height"],
                storage_key=storage_key,
                storage_bucket=settings.aws.s3_bucket_media,
                cdn_url=cdn_url,
                status=ImageStatus.READY,
                quality=image_utils.QUALITY_SETTINGS.get(format),
            )

            db.add(variant)
            return variant

        except Exception as e:
            logger.error(f"Failed to upload variant {size.value}_{format.value}: {e}")
            # Create failed variant record for tracking
            variant = ImageVariant(
                image_id=image.id,
                size=size,
                format=format,
                filename=f"{image.filename}_{size.value}.{format.value}",
                file_size=0,
                mime_type=variant_info["mime_type"],
                width=0,
                height=0,
                storage_key="",
                storage_bucket=settings.aws.s3_bucket_media,
                status=ImageStatus.FAILED,
                processing_error=str(e),
            )
            db.add(variant)
            return variant

    async def get_image(
        self, db: AsyncSession, image_id: UUID, include_variants: bool = True
    ) -> Optional[Image]:
        """Get image by ID with optional variants."""
        try:
            query = select(Image).where(Image.id == image_id, Image.is_deleted == False)
            result = await db.execute(query)
            image = result.scalar_one_or_none()

            if image and include_variants:
                # Load variants
                variants_query = select(ImageVariant).where(
                    ImageVariant.image_id == image_id, ImageVariant.is_deleted == False
                )
                variants_result = await db.execute(variants_query)
                image.variants = variants_result.scalars().all()

            return image

        except Exception as e:
            logger.error(f"Failed to get image {image_id}: {e}")
            raise ImageServiceError(f"Failed to get image: {e}")

    async def list_images(
        self,
        db: AsyncSession,
        category: Optional[ImageCategory] = None,
        uploaded_by: Optional[UUID] = None,
        status: Optional[ImageStatus] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> List[Image]:
        """List images with filters."""
        try:
            query = select(Image).where(Image.is_deleted == False)

            if category:
                query = query.where(Image.category == category)
            if uploaded_by:
                query = query.where(Image.uploaded_by == uploaded_by)
            if status:
                query = query.where(Image.status == status)

            query = query.order_by(Image.created_at.desc()).limit(limit).offset(offset)

            result = await db.execute(query)
            return result.scalars().all()

        except Exception as e:
            logger.error(f"Failed to list images: {e}")
            raise ImageServiceError(f"Failed to list images: {e}")

    async def update_image(
        self,
        db: AsyncSession,
        image_id: UUID,
        title: Optional[str] = None,
        alt_text: Optional[str] = None,
        description: Optional[str] = None,
        tags: Optional[str] = None,
    ) -> Optional[Image]:
        """Update image metadata."""
        try:
            image = await self.get_image(db, image_id, include_variants=False)
            if not image:
                return None

            if title is not None:
                image.title = title
            if alt_text is not None:
                image.alt_text = alt_text
            if description is not None:
                image.description = description
            if tags is not None:
                image.tags = tags

            image.updated_at = datetime.utcnow()
            await db.commit()

            return image

        except Exception as e:
            logger.error(f"Failed to update image {image_id}: {e}")
            raise ImageServiceError(f"Failed to update image: {e}")

    async def delete_image(
        self, db: AsyncSession, image_id: UUID, hard_delete: bool = False
    ) -> bool:
        """Delete image (soft or hard delete)."""
        try:
            image = await self.get_image(db, image_id, include_variants=True)
            if not image:
                return False

            if hard_delete:
                # Delete from S3
                try:
                    s3_service.delete_file(image.storage_bucket, image.storage_key)

                    # Delete variants from S3
                    for variant in image.variants:
                        s3_service.delete_file(
                            variant.storage_bucket, variant.storage_key
                        )

                except S3ServiceError as e:
                    logger.warning(
                        f"Failed to delete S3 files for image {image_id}: {e}"
                    )

                # Delete from database
                await db.delete(image)
            else:
                # Soft delete
                image.is_deleted = True
                image.deleted_at = datetime.utcnow()

                # Soft delete variants
                for variant in image.variants:
                    variant.is_deleted = True
                    variant.deleted_at = datetime.utcnow()

            await db.commit()
            return True

        except Exception as e:
            logger.error(f"Failed to delete image {image_id}: {e}")
            raise ImageServiceError(f"Failed to delete image: {e}")

    async def generate_presigned_upload_url(
        self,
        filename: str,
        content_type: str,
        category: ImageCategory,
        entity_id: Optional[UUID] = None,
    ) -> Dict[str, Any]:
        """Generate presigned URL for direct upload."""
        try:
            # Validate content type
            if content_type not in settings.images.allowed_mime_types:
                raise ImageServiceError(f"Content type {content_type} not allowed")

            # Generate storage key
            entity_type = (
                category.value.split("_")[0] if "_" in category.value else "general"
            )
            storage_key = image_utils.generate_storage_key(
                entity_type=entity_type,
                entity_id=str(entity_id) if entity_id else str(uuid4()),
                filename=filename,
            )

            # Generate presigned POST
            presigned_data = s3_service.generate_presigned_post(
                bucket=settings.aws.s3_bucket_media,
                key=storage_key,
                conditions=[
                    ["content-length-range", 1, settings.images.max_file_size],
                    {"Content-Type": content_type},
                ],
                fields={"Content-Type": content_type},
            )

            return {
                "upload_url": presigned_data["url"],
                "upload_fields": presigned_data["fields"],
                "storage_key": storage_key,
                "expires_in": settings.aws.s3_presigned_url_expiration,
            }

        except Exception as e:
            logger.error(f"Failed to generate presigned upload URL: {e}")
            raise ImageServiceError(f"Failed to generate presigned upload URL: {e}")

    async def process_uploaded_file(
        self,
        db: AsyncSession,
        storage_key: str,
        category: ImageCategory,
        uploaded_by: Optional[UUID] = None,
        title: Optional[str] = None,
        alt_text: Optional[str] = None,
        description: Optional[str] = None,
    ) -> Image:
        """Process file uploaded via presigned URL."""
        try:
            # Download file from S3
            file_data = s3_service.download_file(
                settings.aws.s3_bucket_media, storage_key
            )

            # Get file info from S3
            file_info = s3_service.get_file_info(
                settings.aws.s3_bucket_media, storage_key
            )

            # Extract filename from storage key
            filename = storage_key.split("/")[-1]

            # Validate and process
            mime_type = image_utils.validate_file_type(file_data, filename)
            metadata = image_utils.extract_image_metadata(file_data)
            image_info = image_utils.get_image_info(file_data)

            # Create image record
            # Only store cdn_url if a real CDN is configured
            cdn_url = (
                f"{settings.aws.s3_cdn_url}/{storage_key}"
                if settings.aws.s3_cdn_url
                else None
            )
            image = Image(
                filename=filename,
                title=title,
                alt_text=alt_text,
                description=description,
                file_size=len(file_data),
                mime_type=mime_type,
                width=image_info["width"],
                height=image_info["height"],
                storage_key=storage_key,
                storage_bucket=settings.aws.s3_bucket_media,
                cdn_url=cdn_url,
                category=category,
                status=ImageStatus.PROCESSING,
                uploaded_by=uploaded_by,
                image_metadata=json.dumps(metadata),
            )

            # Save to database
            db.add(image)
            await db.flush()

            # Process variants
            if settings.images.enable_async_processing:
                await self._process_variants_async(db, image, file_data)
            else:
                await self._process_variants_sync(db, image, file_data)

            return image

        except Exception as e:
            logger.error(f"Failed to process uploaded file {storage_key}: {e}")
            raise ImageServiceError(f"Failed to process uploaded file: {e}")

    async def reprocess_image(self, db: AsyncSession, image_id: UUID) -> bool:
        """Reprocess image variants."""
        try:
            image = await self.get_image(db, image_id, include_variants=True)
            if not image:
                return False

            # Download original file
            file_data = s3_service.download_file(
                image.storage_bucket, image.storage_key
            )

            # Delete existing variants from S3
            for variant in image.variants:
                try:
                    s3_service.delete_file(variant.storage_bucket, variant.storage_key)
                except S3ServiceError:
                    pass  # Continue if delete fails

            # Delete variant records
            for variant in image.variants:
                await db.delete(variant)

            # Reset image status
            image.status = ImageStatus.PROCESSING
            image.has_thumbnail = False
            image.has_webp = False
            image.has_avif = False

            await db.commit()

            # Reprocess variants
            if settings.images.enable_async_processing:
                await self._process_variants_async(db, image, file_data)
            else:
                await self._process_variants_sync(db, image, file_data)

            return True

        except Exception as e:
            logger.error(f"Failed to reprocess image {image_id}: {e}")
            raise ImageServiceError(f"Failed to reprocess image: {e}")


# Global service instance
image_service = ImageService()
