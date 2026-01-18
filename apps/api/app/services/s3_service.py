"""S3 storage service for file management."""

import logging
from datetime import datetime, timedelta
from typing import Any, BinaryIO, Dict, Optional, Union

import aiofiles
import boto3
from botocore.config import Config
from botocore.exceptions import ClientError, NoCredentialsError

from ..config import settings

logger = logging.getLogger(__name__)


class S3ServiceError(Exception):
    """Base S3 service error."""

    pass


class S3Service:
    """S3 storage service with support for AWS S3 and MinIO."""

    def __init__(self):
        """Initialize S3 service."""
        self._client = None
        self._resource = None

    @property
    def client(self):
        """Get S3 client (lazy initialization)."""
        if self._client is None:
            self._client = self._create_client()
        return self._client

    @property
    def resource(self):
        """Get S3 resource (lazy initialization)."""
        if self._resource is None:
            self._resource = self._create_resource()
        return self._resource

    def _create_client(self):
        """Create S3 client."""
        try:
            config = Config(
                region_name=settings.aws.region,
                retries={"max_attempts": 3, "mode": "standard"},
                max_pool_connections=50,
                signature_version="s3v4",
            )

            client_kwargs = {
                "config": config,
                "aws_access_key_id": settings.aws.access_key_id,
                "aws_secret_access_key": (
                    settings.aws.secret_access_key.get_secret_value()
                    if settings.aws.secret_access_key
                    else None
                ),
            }

            # MinIO support
            if settings.aws.s3_endpoint_url:
                client_kwargs["endpoint_url"] = settings.aws.s3_endpoint_url

            return boto3.client("s3", **client_kwargs)

        except NoCredentialsError:
            logger.error("AWS credentials not found")
            raise S3ServiceError("AWS credentials not configured")
        except Exception as e:
            logger.error(f"Failed to create S3 client: {e}")
            raise S3ServiceError(f"Failed to initialize S3 client: {e}")

    def _create_resource(self):
        """Create S3 resource."""
        try:
            resource_kwargs = {
                "aws_access_key_id": settings.aws.access_key_id,
                "aws_secret_access_key": (
                    settings.aws.secret_access_key.get_secret_value()
                    if settings.aws.secret_access_key
                    else None
                ),
                "region_name": settings.aws.region,
            }

            # MinIO support
            if settings.aws.s3_endpoint_url:
                resource_kwargs["endpoint_url"] = settings.aws.s3_endpoint_url

            return boto3.resource("s3", **resource_kwargs)

        except Exception as e:
            logger.error(f"Failed to create S3 resource: {e}")
            raise S3ServiceError(f"Failed to initialize S3 resource: {e}")

    def generate_presigned_url(
        self,
        bucket: str,
        key: str,
        method: str = "PUT",
        expiration: int = None,
        content_type: Optional[str] = None,
        **kwargs,
    ) -> str:
        """
        Generate presigned URL for direct upload/download.

        Args:
            bucket: S3 bucket name
            key: S3 object key
            method: HTTP method (PUT for upload, GET for download)
            expiration: URL expiration in seconds
            content_type: Content type for uploads
            **kwargs: Additional parameters

        Returns:
            Presigned URL string
        """
        try:
            if expiration is None:
                expiration = settings.aws.s3_presigned_url_expiration

            params = {"Bucket": bucket, "Key": key}

            # Add content type for uploads
            if method == "PUT" and content_type:
                params["ContentType"] = content_type

            # Add any additional parameters
            params.update(kwargs)

            url = self.client.generate_presigned_url(
                ClientMethod=f"{method.lower()}_object",
                Params=params,
                ExpiresIn=expiration,
                HttpMethod=method,
            )

            logger.info(f"Generated presigned URL for {method} {bucket}/{key}")
            return url

        except ClientError as e:
            logger.error(f"Failed to generate presigned URL: {e}")
            raise S3ServiceError(f"Failed to generate presigned URL: {e}")

    def generate_presigned_post(
        self,
        bucket: str,
        key: str,
        expiration: int = None,
        conditions: Optional[list] = None,
        fields: Optional[dict] = None,
    ) -> Dict[str, Any]:
        """
        Generate presigned POST for direct browser upload.

        Args:
            bucket: S3 bucket name
            key: S3 object key
            expiration: URL expiration in seconds
            conditions: Upload conditions
            fields: Form fields

        Returns:
            Dictionary with 'url' and 'fields'
        """
        try:
            if expiration is None:
                expiration = settings.aws.s3_presigned_url_expiration

            if conditions is None:
                conditions = [
                    ["content-length-range", 1, settings.images.max_file_size],
                    ["starts-with", "$Content-Type", "image/"],
                ]

            response = self.client.generate_presigned_post(
                Bucket=bucket,
                Key=key,
                Fields=fields,
                Conditions=conditions,
                ExpiresIn=expiration,
            )

            logger.info(f"Generated presigned POST for {bucket}/{key}")
            return response

        except ClientError as e:
            logger.error(f"Failed to generate presigned POST: {e}")
            raise S3ServiceError(f"Failed to generate presigned POST: {e}")

    def upload_file(
        self,
        file_data: Union[bytes, BinaryIO],
        bucket: str,
        key: str,
        content_type: Optional[str] = None,
        metadata: Optional[Dict[str, str]] = None,
        **kwargs,
    ) -> str:
        """
        Upload file directly to S3.

        Args:
            file_data: File content as bytes or file-like object
            bucket: S3 bucket name
            key: S3 object key
            content_type: Content type
            metadata: Object metadata
            **kwargs: Additional upload parameters

        Returns:
            S3 object URL
        """
        try:
            extra_args = {}

            if content_type:
                extra_args["ContentType"] = content_type

            if metadata:
                extra_args["Metadata"] = metadata

            # Add any additional arguments
            extra_args.update(kwargs)

            # Handle bytes data
            if isinstance(file_data, bytes):
                self.client.put_object(
                    Bucket=bucket, Key=key, Body=file_data, **extra_args
                )
            else:
                # Handle file-like objects
                self.client.upload_fileobj(file_data, bucket, key, ExtraArgs=extra_args)

            url = f"https://{bucket}.s3.{settings.aws.region}.amazonaws.com/{key}"
            if settings.aws.s3_endpoint_url:
                url = f"{settings.aws.s3_endpoint_url}/{bucket}/{key}"

            logger.info(f"Uploaded file to {bucket}/{key}")
            return url

        except ClientError as e:
            logger.error(f"Failed to upload file: {e}")
            raise S3ServiceError(f"Failed to upload file: {e}")

    async def upload_file_async(
        self,
        file_path: str,
        bucket: str,
        key: str,
        content_type: Optional[str] = None,
        metadata: Optional[Dict[str, str]] = None,
        **kwargs,
    ) -> str:
        """
        Upload file asynchronously.

        Args:
            file_path: Local file path
            bucket: S3 bucket name
            key: S3 object key
            content_type: Content type
            metadata: Object metadata
            **kwargs: Additional upload parameters

        Returns:
            S3 object URL
        """
        try:
            async with aiofiles.open(file_path, "rb") as f:
                file_data = await f.read()

            return self.upload_file(
                file_data=file_data,
                bucket=bucket,
                key=key,
                content_type=content_type,
                metadata=metadata,
                **kwargs,
            )

        except Exception as e:
            logger.error(f"Failed to upload file async: {e}")
            raise S3ServiceError(f"Failed to upload file async: {e}")

    def download_file(self, bucket: str, key: str) -> bytes:
        """
        Download file from S3.

        Args:
            bucket: S3 bucket name
            key: S3 object key

        Returns:
            File content as bytes
        """
        try:
            response = self.client.get_object(Bucket=bucket, Key=key)
            content = response["Body"].read()

            logger.info(f"Downloaded file from {bucket}/{key}")
            return content

        except ClientError as e:
            if e.response["Error"]["Code"] == "NoSuchKey":
                raise S3ServiceError(f"File not found: {bucket}/{key}")
            logger.error(f"Failed to download file: {e}")
            raise S3ServiceError(f"Failed to download file: {e}")

    def delete_file(self, bucket: str, key: str) -> bool:
        """
        Delete file from S3.

        Args:
            bucket: S3 bucket name
            key: S3 object key

        Returns:
            True if successful
        """
        try:
            self.client.delete_object(Bucket=bucket, Key=key)
            logger.info(f"Deleted file {bucket}/{key}")
            return True

        except ClientError as e:
            logger.error(f"Failed to delete file: {e}")
            raise S3ServiceError(f"Failed to delete file: {e}")

    def delete_files(self, bucket: str, keys: list[str]) -> Dict[str, bool]:
        """
        Delete multiple files from S3.

        Args:
            bucket: S3 bucket name
            keys: List of S3 object keys

        Returns:
            Dictionary mapping keys to success status
        """
        try:
            if not keys:
                return {}

            # Prepare delete request
            objects = [{"Key": key} for key in keys]

            response = self.client.delete_objects(
                Bucket=bucket, Delete={"Objects": objects}
            )

            # Process results
            results = {}

            # Mark successful deletions
            for deleted in response.get("Deleted", []):
                results[deleted["Key"]] = True

            # Mark failed deletions
            for error in response.get("Errors", []):
                results[error["Key"]] = False
                logger.error(f"Failed to delete {error['Key']}: {error.get('Message')}")

            logger.info(f"Deleted {len(results)} files from {bucket}")
            return results

        except ClientError as e:
            logger.error(f"Failed to delete files: {e}")
            raise S3ServiceError(f"Failed to delete files: {e}")

    def file_exists(self, bucket: str, key: str) -> bool:
        """
        Check if file exists in S3.

        Args:
            bucket: S3 bucket name
            key: S3 object key

        Returns:
            True if file exists
        """
        try:
            self.client.head_object(Bucket=bucket, Key=key)
            return True

        except ClientError as e:
            if e.response["Error"]["Code"] == "404":
                return False
            logger.error(f"Error checking file existence: {e}")
            raise S3ServiceError(f"Error checking file existence: {e}")

    def get_file_info(self, bucket: str, key: str) -> Dict[str, Any]:
        """
        Get file information from S3.

        Args:
            bucket: S3 bucket name
            key: S3 object key

        Returns:
            File information dictionary
        """
        try:
            response = self.client.head_object(Bucket=bucket, Key=key)

            return {
                "size": response.get("ContentLength", 0),
                "content_type": response.get("ContentType"),
                "last_modified": response.get("LastModified"),
                "etag": response.get("ETag", "").strip('"'),
                "metadata": response.get("Metadata", {}),
                "cache_control": response.get("CacheControl"),
                "content_encoding": response.get("ContentEncoding"),
            }

        except ClientError as e:
            if e.response["Error"]["Code"] == "404":
                raise S3ServiceError(f"File not found: {bucket}/{key}")
            logger.error(f"Failed to get file info: {e}")
            raise S3ServiceError(f"Failed to get file info: {e}")

    def list_files(
        self, bucket: str, prefix: Optional[str] = None, limit: Optional[int] = None
    ) -> list[Dict[str, Any]]:
        """
        List files in S3 bucket.

        Args:
            bucket: S3 bucket name
            prefix: Key prefix to filter
            limit: Maximum number of files to return

        Returns:
            List of file information dictionaries
        """
        try:
            kwargs = {"Bucket": bucket}

            if prefix:
                kwargs["Prefix"] = prefix

            if limit:
                kwargs["MaxKeys"] = limit

            response = self.client.list_objects_v2(**kwargs)

            files = []
            for obj in response.get("Contents", []):
                files.append(
                    {
                        "key": obj["Key"],
                        "size": obj["Size"],
                        "last_modified": obj["LastModified"],
                        "etag": obj["ETag"].strip('"'),
                    }
                )

            return files

        except ClientError as e:
            logger.error(f"Failed to list files: {e}")
            raise S3ServiceError(f"Failed to list files: {e}")

    def copy_file(
        self,
        source_bucket: str,
        source_key: str,
        dest_bucket: str,
        dest_key: str,
        **kwargs,
    ) -> str:
        """
        Copy file within S3.

        Args:
            source_bucket: Source bucket name
            source_key: Source object key
            dest_bucket: Destination bucket name
            dest_key: Destination object key
            **kwargs: Additional copy parameters

        Returns:
            Destination URL
        """
        try:
            copy_source = {"Bucket": source_bucket, "Key": source_key}

            self.client.copy_object(
                CopySource=copy_source, Bucket=dest_bucket, Key=dest_key, **kwargs
            )

            url = f"https://{dest_bucket}.s3.{settings.aws.region}.amazonaws.com/{dest_key}"
            if settings.aws.s3_endpoint_url:
                url = f"{settings.aws.s3_endpoint_url}/{dest_bucket}/{dest_key}"

            logger.info(
                f"Copied file from {source_bucket}/{source_key} to {dest_bucket}/{dest_key}"
            )
            return url

        except ClientError as e:
            logger.error(f"Failed to copy file: {e}")
            raise S3ServiceError(f"Failed to copy file: {e}")

    def get_cdn_url(self, bucket: str, key: str, expiration: int = None) -> str:
        """
        Get CDN URL or presigned URL for S3 object.

        Args:
            bucket: S3 bucket name
            key: S3 object key
            expiration: URL expiration in seconds (for presigned URLs)

        Returns:
            CDN URL, direct URL (dev), or presigned URL (production)
        """
        # If CDN is configured, use it (CloudFront handles auth)
        if settings.aws.s3_cdn_url:
            return f"{settings.aws.s3_cdn_url}/{key}"

        # For MinIO in development, return direct URL (no auth needed)
        if settings.aws.s3_endpoint_url:
            return f"{settings.aws.s3_endpoint_url}/{bucket}/{key}"

        # Production without CDN: use presigned GET URL
        return self.generate_presigned_url(
            bucket=bucket,
            key=key,
            method="GET",
            expiration=expiration or settings.aws.s3_presigned_get_expiration,
        )


# Global S3 service instance
s3_service = S3Service()
