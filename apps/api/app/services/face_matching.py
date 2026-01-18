"""Face matching service for identity verification."""

import logging
from typing import Any, Dict, Optional

import boto3
from botocore.exceptions import ClientError

from ..config import settings
from ..utils.exceptions import NiceHouseError

logger = logging.getLogger(__name__)


class FaceMatchingError(NiceHouseError):
    """Face matching processing errors."""

    error_code = "FACE_MATCHING_ERROR"


class RekognitionClient:
    """AWS Rekognition client wrapper."""

    def __init__(self):
        self.client = boto3.client(
            "rekognition",
            aws_access_key_id=settings.aws.access_key_id,
            aws_secret_access_key=(
                settings.aws.secret_access_key.get_secret_value()
                if settings.aws.secret_access_key
                else None
            ),
            region_name=settings.aws.region,
        )

    async def compare_faces(
        self,
        source_image_bytes: bytes,
        target_image_bytes: bytes,
        similarity_threshold: float = 80.0,
    ) -> Dict[str, Any]:
        """Compare two faces using Rekognition."""
        try:
            response = self.client.compare_faces(
                SourceImage={"Bytes": source_image_bytes},
                TargetImage={"Bytes": target_image_bytes},
                SimilarityThreshold=similarity_threshold,
            )
            return response
        except ClientError as e:
            logger.error(f"Rekognition face comparison failed: {e}")
            raise FaceMatchingError(f"Face comparison failed: {str(e)}")

    async def detect_faces(self, image_bytes: bytes) -> Dict[str, Any]:
        """Detect faces in an image."""
        try:
            response = self.client.detect_faces(
                Image={"Bytes": image_bytes}, Attributes=["ALL"]
            )
            return response
        except ClientError as e:
            logger.error(f"Rekognition face detection failed: {e}")
            raise FaceMatchingError(f"Face detection failed: {str(e)}")


# Global Rekognition client
rekognition_client = RekognitionClient()


async def compare_faces(
    document_image_bytes: bytes, selfie_image_bytes: bytes, threshold: float = 0.8
) -> Dict[str, Any]:
    """Compare face in document with selfie."""

    try:
        # Convert threshold to percentage for Rekognition
        rekognition_threshold = threshold * 100

        # Compare faces using Rekognition
        response = await rekognition_client.compare_faces(
            document_image_bytes, selfie_image_bytes, rekognition_threshold
        )

        # Process results
        face_matches = response.get("FaceMatches", [])
        unmatched_faces = response.get("UnmatchedFaces", [])

        if face_matches:
            # Get the best match
            best_match = max(face_matches, key=lambda x: x["Similarity"])
            similarity_score = best_match["Similarity"] / 100  # Convert to 0-1 scale

            return {
                "success": True,
                "is_match": similarity_score >= threshold,
                "similarity_score": similarity_score,
                "threshold_used": threshold,
                "confidence": best_match["Face"]["Confidence"] / 100,
                "face_detected_in_document": True,
                "face_detected_in_selfie": True,
                "processing_details": {
                    "total_matches": len(face_matches),
                    "total_unmatched": len(unmatched_faces),
                    "best_match_details": best_match,
                },
            }
        else:
            return {
                "success": True,
                "is_match": False,
                "similarity_score": 0.0,
                "threshold_used": threshold,
                "confidence": 0.0,
                "face_detected_in_document": len(response.get("SourceImageFace", []))
                > 0,
                "face_detected_in_selfie": len(unmatched_faces) > 0,
                "processing_details": {
                    "total_matches": 0,
                    "total_unmatched": len(unmatched_faces),
                    "no_match_reason": "No matching faces found",
                },
            }

    except Exception as e:
        logger.error(f"Face comparison failed: {e}")
        return {
            "success": False,
            "error": str(e),
            "is_match": False,
            "similarity_score": 0.0,
        }


async def detect_face_quality(image_bytes: bytes) -> Dict[str, Any]:
    """Analyze face quality in an image."""

    try:
        # Detect faces with detailed attributes
        response = await rekognition_client.detect_faces(image_bytes)

        faces = response.get("FaceDetails", [])

        if not faces:
            return {
                "success": True,
                "face_detected": False,
                "quality_score": 0.0,
                "issues": ["No face detected in image"],
                "recommendations": ["Ensure face is clearly visible and well-lit"],
            }

        # Analyze the first (presumably main) face
        face = faces[0]
        quality_issues = []
        recommendations = []
        quality_score = 1.0

        # Check face confidence
        face_confidence = face["Confidence"] / 100
        if face_confidence < 0.9:
            quality_issues.append("Low face detection confidence")
            quality_score -= 0.2
            recommendations.append("Ensure face is clearly visible")

        # Check face pose
        pose = face.get("Pose", {})

        # Check for extreme angles
        if abs(pose.get("Yaw", 0)) > 30:
            quality_issues.append("Face turned too far left/right")
            quality_score -= 0.3
            recommendations.append("Look directly at camera")

        if abs(pose.get("Pitch", 0)) > 20:
            quality_issues.append("Face tilted too far up/down")
            quality_score -= 0.3
            recommendations.append("Hold camera at eye level")

        if abs(pose.get("Roll", 0)) > 15:
            quality_issues.append("Head tilted too much")
            quality_score -= 0.2
            recommendations.append("Keep head straight")

        # Check for sunglasses
        sunglasses = face.get("Sunglasses", {})
        if sunglasses.get("Value", False) and sunglasses.get("Confidence", 0) > 80:
            quality_issues.append("Sunglasses detected")
            quality_score -= 0.5
            recommendations.append("Remove sunglasses")

        # Check lighting quality
        quality = face.get("Quality", {})
        brightness = quality.get("Brightness", 50)
        sharpness = quality.get("Sharpness", 50)

        if brightness < 30:
            quality_issues.append("Poor lighting")
            quality_score -= 0.3
            recommendations.append("Use better lighting")

        if sharpness < 30:
            quality_issues.append("Image not sharp enough")
            quality_score -= 0.3
            recommendations.append("Hold camera steady and focus properly")

        # Check emotions for natural expression
        emotions = face.get("Emotions", [])
        if emotions:
            dominant_emotion = max(emotions, key=lambda x: x["Confidence"])
            if dominant_emotion["Type"] not in ["CALM", "HAPPY", "NEUTRAL"]:
                quality_issues.append("Unnatural facial expression")
                quality_score -= 0.1
                recommendations.append("Use neutral facial expression")

        quality_score = max(0.0, quality_score)

        return {
            "success": True,
            "face_detected": True,
            "quality_score": quality_score,
            "face_confidence": face_confidence,
            "issues": quality_issues,
            "recommendations": recommendations,
            "face_details": {
                "pose": pose,
                "quality": quality,
                "emotions": emotions,
                "age_range": face.get("AgeRange", {}),
                "gender": face.get("Gender", {}),
                "landmarks_count": len(face.get("Landmarks", [])),
            },
        }

    except Exception as e:
        logger.error(f"Face quality analysis failed: {e}")
        return {
            "success": False,
            "error": str(e),
            "face_detected": False,
            "quality_score": 0.0,
            "issues": ["Face quality analysis failed"],
            "recommendations": ["Please try uploading the image again"],
        }


async def validate_selfie_quality(image_bytes: bytes) -> Dict[str, Any]:
    """Validate selfie quality for verification."""

    quality_result = await detect_face_quality(image_bytes)

    if not quality_result["success"]:
        return quality_result

    # Additional selfie-specific validations
    if quality_result["face_detected"]:
        face_details = quality_result.get("face_details", {})

        # Check for multiple faces
        # This would require additional detection call, simplified for now

        # Check age range reasonableness
        age_range = face_details.get("age_range", {})
        low_age = age_range.get("Low", 0)
        high_age = age_range.get("High", 100)

        if high_age < 16:
            quality_result["issues"].append("Age appears too young for verification")
            quality_result["quality_score"] -= 0.3
            quality_result["recommendations"].append("Verification requires adult age")

        # Mark as unacceptable if quality score is too low
        if quality_result["quality_score"] < 0.6:
            quality_result["recommendations"].append(
                "Overall image quality too low for verification"
            )

    return quality_result


async def process_liveness_detection(image_bytes: bytes) -> Dict[str, Any]:
    """Basic liveness detection for selfies."""

    try:
        # Use face detection to check for liveness indicators
        response = await rekognition_client.detect_faces(image_bytes)

        faces = response.get("FaceDetails", [])

        if not faces:
            return {
                "success": True,
                "is_live": False,
                "confidence": 0.0,
                "issues": ["No face detected"],
                "liveness_score": 0.0,
            }

        face = faces[0]
        liveness_score = 1.0
        issues = []

        # Check for indicators of printed photos
        quality = face.get("Quality", {})
        sharpness = quality.get("Sharpness", 0)
        brightness = quality.get("Brightness", 0)

        # Very uniform lighting might indicate printed photo
        if brightness > 90:
            liveness_score -= 0.3
            issues.append("Uniform lighting detected")

        # Very high sharpness might indicate scanned document
        if sharpness > 95:
            liveness_score -= 0.2
            issues.append("Artificial sharpness detected")

        # Check for natural pose variation
        pose = face.get("Pose", {})
        if all(abs(pose.get(axis, 0)) < 2 for axis in ["Yaw", "Pitch", "Roll"]):
            liveness_score -= 0.1
            issues.append("Very static pose")

        liveness_score = max(0.0, liveness_score)
        is_live = liveness_score >= 0.7

        return {
            "success": True,
            "is_live": is_live,
            "liveness_score": liveness_score,
            "confidence": face["Confidence"] / 100,
            "issues": issues,
            "face_details": face,
        }

    except Exception as e:
        logger.error(f"Liveness detection failed: {e}")
        return {
            "success": False,
            "error": str(e),
            "is_live": False,
            "liveness_score": 0.0,
        }
