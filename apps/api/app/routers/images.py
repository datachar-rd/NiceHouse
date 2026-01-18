"""Image management API endpoints."""

import logging
from typing import List, Optional
from uuid import UUID

from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    HTTPException,
    Query,
    UploadFile,
    status,
)
from sqlalchemy.ext.asyncio import AsyncSession

from ..auth.dependencies import get_current_user, get_current_user_optional
from ..config import settings
from ..database import get_db
from ..models.image import ImageCategory, ImageStatus
from ..models.user import User
from ..schemas.image import (
    BulkUploadRequest,
    BulkUploadResponse,
    ImageCategorySchema,
    ImageCreate,
    ImageError,
    ImageList,
    ImageResponse,
    ImageStats,
    ImageStatusSchema,
    ImageUpdate,
    PresignedUploadRequest,
    PresignedUploadResponse,
    ProcessUploadedFileRequest,
    PropertyImageCreate,
    PropertyImageReorder,
    PropertyImageResponse,
    PropertyImageUpdate,
)
from ..services.image_service import ImageServiceError, image_service

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/images", tags=["images"])


# Error handlers
def handle_image_service_error(error: ImageServiceError) -> HTTPException:
    """Convert ImageServiceError to HTTPException."""
    if "not found" in str(error).lower():
        return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error))
    elif "not allowed" in str(error).lower() or "validation" in str(error).lower():
        return HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(error))
    else:
        return HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error",
        )


# Upload endpoints
@router.post(
    "/upload",
    response_model=ImageResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Upload image file",
    description="Upload a single image file with direct processing",
)
async def upload_image(
    file: UploadFile = File(..., description="Image file to upload"),
    category: ImageCategorySchema = Form(..., description="Image category"),
    title: Optional[str] = Form(None, description="Image title"),
    alt_text: Optional[str] = Form(None, description="Alt text for accessibility"),
    description: Optional[str] = Form(None, description="Image description"),
    db: AsyncSession = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional),
):
    """Upload and process a single image file."""
    try:
        # Validate file type
        if not file.content_type or not file.content_type.startswith("image/"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, detail="File must be an image"
            )

        # Convert schema enum to model enum
        image_category = ImageCategory(category.value)

        image = await image_service.upload_image(
            db=db,
            file=file,
            category=image_category,
            uploaded_by=current_user.id if current_user else None,
            title=title,
            alt_text=alt_text,
            description=description,
        )

        return ImageResponse.from_orm(image)

    except ImageServiceError as e:
        raise handle_image_service_error(e)
    except Exception as e:
        logger.error(f"Unexpected error in upload_image: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to upload image",
        )


@router.post(
    "/presigned-upload",
    response_model=PresignedUploadResponse,
    summary="Generate presigned upload URL",
    description="Generate a presigned URL for direct browser upload to S3",
)
async def generate_presigned_upload_url(
    request: PresignedUploadRequest,
    current_user: Optional[User] = Depends(get_current_user_optional),
):
    """Generate presigned URL for direct upload."""
    try:
        # Convert schema enum to model enum
        image_category = ImageCategory(request.category.value)

        result = await image_service.generate_presigned_upload_url(
            filename=request.filename,
            content_type=request.content_type,
            category=image_category,
            entity_id=request.entity_id,
        )

        return PresignedUploadResponse(**result)

    except ImageServiceError as e:
        raise handle_image_service_error(e)
    except Exception as e:
        logger.error(f"Unexpected error in generate_presigned_upload_url: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to generate presigned URL",
        )


@router.post(
    "/process-uploaded",
    response_model=ImageResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Process uploaded file",
    description="Process a file that was uploaded via presigned URL",
)
async def process_uploaded_file(
    request: ProcessUploadedFileRequest,
    db: AsyncSession = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional),
):
    """Process file uploaded via presigned URL."""
    try:
        # Convert schema enum to model enum
        image_category = ImageCategory(request.category.value)

        image = await image_service.process_uploaded_file(
            db=db,
            storage_key=request.storage_key,
            category=image_category,
            uploaded_by=current_user.id if current_user else None,
            title=request.title,
            alt_text=request.alt_text,
            description=request.description,
        )

        return ImageResponse.from_orm(image)

    except ImageServiceError as e:
        raise handle_image_service_error(e)
    except Exception as e:
        logger.error(f"Unexpected error in process_uploaded_file: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to process uploaded file",
        )


# Image management endpoints
@router.get(
    "/{image_id}",
    response_model=ImageResponse,
    summary="Get image details",
    description="Get detailed information about a specific image",
)
async def get_image(
    image_id: UUID,
    include_variants: bool = Query(True, description="Include image variants"),
    db: AsyncSession = Depends(get_db),
):
    """Get image by ID."""
    try:
        image = await image_service.get_image(
            db=db, image_id=image_id, include_variants=include_variants
        )

        if not image:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Image not found"
            )

        return ImageResponse.from_orm(image)

    except HTTPException:
        raise
    except ImageServiceError as e:
        raise handle_image_service_error(e)
    except Exception as e:
        logger.error(f"Unexpected error in get_image: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get image",
        )


@router.get(
    "/",
    response_model=ImageList,
    summary="List images",
    description="List images with optional filtering",
)
async def list_images(
    category: Optional[ImageCategorySchema] = Query(
        None, description="Filter by category"
    ),
    status: Optional[ImageStatusSchema] = Query(None, description="Filter by status"),
    uploaded_by: Optional[UUID] = Query(None, description="Filter by uploader"),
    limit: int = Query(50, ge=1, le=100, description="Number of images per page"),
    offset: int = Query(0, ge=0, description="Offset for pagination"),
    db: AsyncSession = Depends(get_db),
):
    """List images with filtering and pagination."""
    try:
        # Convert schema enums to model enums
        image_category = ImageCategory(category.value) if category else None
        image_status = ImageStatus(status.value) if status else None

        images = await image_service.list_images(
            db=db,
            category=image_category,
            uploaded_by=uploaded_by,
            status=image_status,
            limit=limit,
            offset=offset,
        )

        # Get total count (this is a simplified version - in production you'd optimize this)
        total_images = await image_service.list_images(
            db=db,
            category=image_category,
            uploaded_by=uploaded_by,
            status=image_status,
            limit=10000,  # Large number to get all
            offset=0,
        )
        total = len(total_images)

        return ImageList(
            images=[ImageResponse.from_orm(img) for img in images],
            total=total,
            limit=limit,
            offset=offset,
            has_next=offset + limit < total,
        )

    except ImageServiceError as e:
        raise handle_image_service_error(e)
    except Exception as e:
        logger.error(f"Unexpected error in list_images: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to list images",
        )


@router.put(
    "/{image_id}",
    response_model=ImageResponse,
    summary="Update image metadata",
    description="Update image title, alt text, description, and tags",
)
async def update_image(
    image_id: UUID,
    image_update: ImageUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Update image metadata."""
    try:
        image = await image_service.update_image(
            db=db,
            image_id=image_id,
            title=image_update.title,
            alt_text=image_update.alt_text,
            description=image_update.description,
            tags=image_update.tags,
        )

        if not image:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Image not found"
            )

        return ImageResponse.from_orm(image)

    except HTTPException:
        raise
    except ImageServiceError as e:
        raise handle_image_service_error(e)
    except Exception as e:
        logger.error(f"Unexpected error in update_image: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update image",
        )


@router.delete(
    "/{image_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete image",
    description="Delete image (soft delete by default)",
)
async def delete_image(
    image_id: UUID,
    hard_delete: bool = Query(False, description="Permanently delete image and files"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Delete image."""
    try:
        success = await image_service.delete_image(
            db=db, image_id=image_id, hard_delete=hard_delete
        )

        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Image not found"
            )

    except HTTPException:
        raise
    except ImageServiceError as e:
        raise handle_image_service_error(e)
    except Exception as e:
        logger.error(f"Unexpected error in delete_image: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete image",
        )


@router.post(
    "/{image_id}/reprocess",
    response_model=ImageResponse,
    summary="Reprocess image",
    description="Reprocess image variants (regenerate thumbnails, etc.)",
)
async def reprocess_image(
    image_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Reprocess image variants."""
    try:
        success = await image_service.reprocess_image(db=db, image_id=image_id)

        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Image not found"
            )

        # Return updated image
        image = await image_service.get_image(
            db=db, image_id=image_id, include_variants=True
        )
        return ImageResponse.from_orm(image)

    except HTTPException:
        raise
    except ImageServiceError as e:
        raise handle_image_service_error(e)
    except Exception as e:
        logger.error(f"Unexpected error in reprocess_image: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to reprocess image",
        )


# Property-specific endpoints
property_router = APIRouter(
    prefix="/properties/{property_id}/images", tags=["property-images"]
)


@property_router.post(
    "/upload",
    response_model=PropertyImageResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Upload property image",
    description="Upload an image for a specific property",
)
async def upload_property_image(
    property_id: UUID,
    file: UploadFile = File(...),
    title: Optional[str] = Form(None),
    alt_text: Optional[str] = Form(None),
    description: Optional[str] = Form(None),
    category: ImageCategorySchema = Form(ImageCategorySchema.PROPERTY_MAIN),
    is_primary: bool = Form(False),
    display_order: int = Form(0, ge=0),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Upload property image."""
    try:
        # Validate file type
        if not file.content_type or not file.content_type.startswith("image/"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, detail="File must be an image"
            )

        # Convert schema enum to model enum
        image_category = ImageCategory(category.value)

        # Upload image
        image = await image_service.upload_image(
            db=db,
            file=file,
            category=image_category,
            entity_id=property_id,
            uploaded_by=current_user.id,
            title=title,
            alt_text=alt_text,
            description=description,
        )

        # Create property image record (this would be in a separate service in a full implementation)
        # For now, we'll return the basic image response
        response_data = ImageResponse.from_orm(image).dict()
        response_data.update(
            {
                "property_id": property_id,
                "is_primary": is_primary,
                "display_order": display_order,
            }
        )

        return PropertyImageResponse(**response_data)

    except ImageServiceError as e:
        raise handle_image_service_error(e)
    except Exception as e:
        logger.error(f"Unexpected error in upload_property_image: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to upload property image",
        )


@property_router.get(
    "/",
    response_model=List[PropertyImageResponse],
    summary="List property images",
    description="Get all images for a specific property",
)
async def list_property_images(
    property_id: UUID,
    include_variants: bool = Query(False, description="Include image variants"),
    db: AsyncSession = Depends(get_db),
):
    """List property images."""
    try:
        # In a full implementation, this would filter by property_id
        images = await image_service.list_images(
            db=db,
            category=ImageCategory.PROPERTY_MAIN,  # This would be more sophisticated
            limit=100,
            offset=0,
        )

        # Convert to property image responses
        property_images = []
        for i, image in enumerate(images):
            response_data = ImageResponse.from_orm(image).dict()
            response_data.update(
                {
                    "property_id": property_id,
                    "is_primary": i == 0,  # First image is primary (simplified)
                    "display_order": i,
                }
            )
            property_images.append(PropertyImageResponse(**response_data))

        return property_images

    except ImageServiceError as e:
        raise handle_image_service_error(e)
    except Exception as e:
        logger.error(f"Unexpected error in list_property_images: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to list property images",
        )


@property_router.put(
    "/{image_id}",
    response_model=PropertyImageResponse,
    summary="Update property image",
    description="Update property image metadata and properties",
)
async def update_property_image(
    property_id: UUID,
    image_id: UUID,
    image_update: PropertyImageUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Update property image."""
    try:
        # Update basic image metadata
        image = await image_service.update_image(
            db=db,
            image_id=image_id,
            title=image_update.title,
            alt_text=image_update.alt_text,
            description=image_update.description,
        )

        if not image:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Image not found"
            )

        # Update property-specific fields (this would be in a separate service)
        response_data = ImageResponse.from_orm(image).dict()
        response_data.update(
            {
                "property_id": property_id,
                "is_primary": (
                    image_update.is_primary
                    if image_update.is_primary is not None
                    else False
                ),
                "display_order": (
                    image_update.display_order
                    if image_update.display_order is not None
                    else 0
                ),
            }
        )

        return PropertyImageResponse(**response_data)

    except HTTPException:
        raise
    except ImageServiceError as e:
        raise handle_image_service_error(e)
    except Exception as e:
        logger.error(f"Unexpected error in update_property_image: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update property image",
        )


@property_router.delete(
    "/{image_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete property image",
    description="Delete a property image",
)
async def delete_property_image(
    property_id: UUID,
    image_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Delete property image."""
    try:
        success = await image_service.delete_image(db=db, image_id=image_id)

        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Image not found"
            )

    except HTTPException:
        raise
    except ImageServiceError as e:
        raise handle_image_service_error(e)
    except Exception as e:
        logger.error(f"Unexpected error in delete_property_image: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete property image",
        )


@property_router.post(
    "/reorder",
    response_model=List[PropertyImageResponse],
    summary="Reorder property images",
    description="Update the display order of property images",
)
async def reorder_property_images(
    property_id: UUID,
    reorder_request: PropertyImageReorder,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Reorder property images."""
    try:
        # In a full implementation, this would update the property_images table
        # For now, we'll just return the current images
        images = await image_service.list_images(
            db=db, category=ImageCategory.PROPERTY_MAIN, limit=100, offset=0
        )

        # Convert to property image responses
        property_images = []
        for i, image in enumerate(images):
            response_data = ImageResponse.from_orm(image).dict()
            response_data.update(
                {"property_id": property_id, "is_primary": i == 0, "display_order": i}
            )
            property_images.append(PropertyImageResponse(**response_data))

        return property_images

    except ImageServiceError as e:
        raise handle_image_service_error(e)
    except Exception as e:
        logger.error(f"Unexpected error in reorder_property_images: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to reorder property images",
        )


@property_router.post(
    "/{image_id}/set-primary",
    response_model=PropertyImageResponse,
    summary="Set primary property image",
    description="Mark an image as the primary image for a property",
)
async def set_primary_property_image(
    property_id: UUID,
    image_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Set primary property image."""
    try:
        image = await image_service.get_image(db=db, image_id=image_id)

        if not image:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Image not found"
            )

        # In a full implementation, this would update the property_images table
        response_data = ImageResponse.from_orm(image).dict()
        response_data.update(
            {"property_id": property_id, "is_primary": True, "display_order": 0}
        )

        return PropertyImageResponse(**response_data)

    except HTTPException:
        raise
    except ImageServiceError as e:
        raise handle_image_service_error(e)
    except Exception as e:
        logger.error(f"Unexpected error in set_primary_property_image: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to set primary property image",
        )


# Include property router in main router
router.include_router(property_router)


# Statistics endpoint
@router.get(
    "/stats",
    response_model=ImageStats,
    summary="Get image statistics",
    description="Get statistics about images in the system",
)
async def get_image_stats(
    db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)
):
    """Get image statistics."""
    try:
        # In a full implementation, this would be optimized with aggregation queries
        all_images = await image_service.list_images(db=db, limit=10000, offset=0)

        total_images = len(all_images)
        total_size = sum(img.file_size for img in all_images)

        # Count by category
        by_category = {}
        for img in all_images:
            category = img.category.value
            by_category[category] = by_category.get(category, 0) + 1

        # Count by status
        by_status = {}
        for img in all_images:
            status = img.status.value
            by_status[status] = by_status.get(status, 0) + 1

        processing_queue = by_status.get("processing", 0) + by_status.get(
            "uploading", 0
        )
        failed_count = by_status.get("failed", 0)

        return ImageStats(
            total_images=total_images,
            total_size=total_size,
            by_category=by_category,
            by_status=by_status,
            processing_queue=processing_queue,
            failed_count=failed_count,
        )

    except ImageServiceError as e:
        raise handle_image_service_error(e)
    except Exception as e:
        logger.error(f"Unexpected error in get_image_stats: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get image statistics",
        )
