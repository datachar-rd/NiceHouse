import 'package:json_annotation/json_annotation.dart';

part 'verification.g.dart';

enum VerificationType {
  @JsonValue('cedula')
  cedula,
  @JsonValue('passport')
  passport,
  @JsonValue('driver_license')
  driverLicense,
}

enum VerificationStatus {
  @JsonValue('pending')
  pending,
  @JsonValue('processing')
  processing,
  @JsonValue('under_review')
  underReview,
  @JsonValue('approved')
  approved,
  @JsonValue('rejected')
  rejected,
  @JsonValue('expired')
  expired,
}

enum DocumentType {
  @JsonValue('document_front')
  documentFront,
  @JsonValue('document_back')
  documentBack,
  @JsonValue('selfie')
  selfie,
  @JsonValue('additional')
  additional,
}

@JsonSerializable()
class VerificationDetails {
  final String id;
  @JsonKey(name: 'user_id')
  final String userId;
  @JsonKey(name: 'verification_type')
  final VerificationType verificationType;
  @JsonKey(name: 'document_number')
  final String documentNumber;
  @JsonKey(name: 'verification_status')
  final VerificationStatus status;
  @JsonKey(name: 'verification_score')
  final double? verificationScore;
  @JsonKey(name: 'rejection_reason')
  final String? rejectionReason;
  @JsonKey(name: 'verified_at')
  final DateTime? verifiedAt;
  @JsonKey(name: 'expires_at')
  final DateTime? expiresAt;
  @JsonKey(name: 'processing_attempts')
  final int processingAttempts;
  @JsonKey(name: 'face_match_score')
  final double? faceMatchScore;
  @JsonKey(name: 'created_at')
  final DateTime createdAt;
  @JsonKey(name: 'updated_at')
  final DateTime updatedAt;
  final List<VerificationDocument>? documents;
  @JsonKey(name: 'cedula_validation')
  final CedulaValidation? cedulaValidation;

  VerificationDetails({
    required this.id,
    required this.userId,
    required this.verificationType,
    required this.documentNumber,
    required this.status,
    this.verificationScore,
    this.rejectionReason,
    this.verifiedAt,
    this.expiresAt,
    required this.processingAttempts,
    this.faceMatchScore,
    required this.createdAt,
    required this.updatedAt,
    this.documents,
    this.cedulaValidation,
  });

  factory VerificationDetails.fromJson(Map<String, dynamic> json) =>
      _$VerificationDetailsFromJson(json);

  Map<String, dynamic> toJson() => _$VerificationDetailsToJson(this);

  bool get isPendingProcessing =>
      status == VerificationStatus.pending ||
      status == VerificationStatus.processing;

  bool get isCompleted =>
      status == VerificationStatus.approved ||
      status == VerificationStatus.rejected;

  bool get canResubmit =>
      status == VerificationStatus.rejected ||
      status == VerificationStatus.expired ||
      (status == VerificationStatus.processing && processingAttempts >= 3);

  int get progressPercentage {
    switch (status) {
      case VerificationStatus.pending:
        return 10;
      case VerificationStatus.processing:
        return 50;
      case VerificationStatus.underReview:
        return 80;
      case VerificationStatus.approved:
        return 100;
      case VerificationStatus.rejected:
      case VerificationStatus.expired:
        return 0;
    }
  }
}

@JsonSerializable()
class VerificationDocument {
  final String id;
  @JsonKey(name: 'document_type')
  final DocumentType documentType;
  final String filename;
  @JsonKey(name: 'file_size')
  final int fileSize;
  @JsonKey(name: 'mime_type')
  final String mimeType;
  @JsonKey(name: 'image_width')
  final int? imageWidth;
  @JsonKey(name: 'image_height')
  final int? imageHeight;
  @JsonKey(name: 'is_processed')
  final bool isProcessed;
  @JsonKey(name: 'ocr_confidence')
  final double? ocrConfidence;
  @JsonKey(name: 'quality_score')
  final double? qualityScore;
  @JsonKey(name: 'quality_issues')
  final List<String>? qualityIssues;
  @JsonKey(name: 'is_safe')
  final bool isSafe;
  @JsonKey(name: 'created_at')
  final DateTime createdAt;

  VerificationDocument({
    required this.id,
    required this.documentType,
    required this.filename,
    required this.fileSize,
    required this.mimeType,
    this.imageWidth,
    this.imageHeight,
    required this.isProcessed,
    this.ocrConfidence,
    this.qualityScore,
    this.qualityIssues,
    required this.isSafe,
    required this.createdAt,
  });

  factory VerificationDocument.fromJson(Map<String, dynamic> json) =>
      _$VerificationDocumentFromJson(json);

  Map<String, dynamic> toJson() => _$VerificationDocumentToJson(this);

  bool get isImage => mimeType.startsWith('image/');

  String get displaySize {
    double size = fileSize.toDouble();
    const units = ['B', 'KB', 'MB', 'GB'];
    int unitIndex = 0;

    while (size >= 1024 && unitIndex < units.length - 1) {
      size /= 1024;
      unitIndex++;
    }

    return '${size.toStringAsFixed(1)} ${units[unitIndex]}';
  }

  bool get needsProcessing => !isProcessed && isSafe;
}

@JsonSerializable()
class CedulaValidation {
  final String id;
  @JsonKey(name: 'cedula_number')
  final String cedulaNumber;
  @JsonKey(name: 'check_digit_valid')
  final bool checkDigitValid;
  @JsonKey(name: 'format_valid')
  final bool formatValid;
  @JsonKey(name: 'extracted_name')
  final String? extractedName;
  @JsonKey(name: 'extracted_birth_date')
  final DateTime? extractedBirthDate;
  @JsonKey(name: 'extracted_nationality')
  final String? extractedNationality;
  @JsonKey(name: 'overall_validity_score')
  final double? overallValidityScore;
  @JsonKey(name: 'jce_validation_attempted')
  final bool jceValidationAttempted;
  @JsonKey(name: 'created_at')
  final DateTime createdAt;

  CedulaValidation({
    required this.id,
    required this.cedulaNumber,
    required this.checkDigitValid,
    required this.formatValid,
    this.extractedName,
    this.extractedBirthDate,
    this.extractedNationality,
    this.overallValidityScore,
    required this.jceValidationAttempted,
    required this.createdAt,
  });

  factory CedulaValidation.fromJson(Map<String, dynamic> json) =>
      _$CedulaValidationFromJson(json);

  Map<String, dynamic> toJson() => _$CedulaValidationToJson(this);

  bool get isValid => checkDigitValid && formatValid;
}

@JsonSerializable()
class VerificationStartRequest {
  @JsonKey(name: 'verification_type')
  final VerificationType verificationType;
  @JsonKey(name: 'document_number')
  final String? documentNumber;

  VerificationStartRequest({
    required this.verificationType,
    this.documentNumber,
  });

  factory VerificationStartRequest.fromJson(Map<String, dynamic> json) =>
      _$VerificationStartRequestFromJson(json);

  Map<String, dynamic> toJson() => _$VerificationStartRequestToJson(this);
}

@JsonSerializable()
class DocumentUploadResponse {
  final bool success;
  final String message;
  @JsonKey(name: 'document_id')
  final String documentId;
  @JsonKey(name: 'processing_triggered')
  final bool processingTriggered;

  DocumentUploadResponse({
    required this.success,
    required this.message,
    required this.documentId,
    required this.processingTriggered,
  });

  factory DocumentUploadResponse.fromJson(Map<String, dynamic> json) =>
      _$DocumentUploadResponseFromJson(json);

  Map<String, dynamic> toJson() => _$DocumentUploadResponseToJson(this);
}

@JsonSerializable()
class VerificationListResponse {
  final List<VerificationDetails> verifications;
  final int total;
  final int limit;
  final int offset;

  VerificationListResponse({
    required this.verifications,
    required this.total,
    required this.limit,
    required this.offset,
  });

  factory VerificationListResponse.fromJson(Map<String, dynamic> json) =>
      _$VerificationListResponseFromJson(json);

  Map<String, dynamic> toJson() => _$VerificationListResponseToJson(this);
}

// Processing step for UI
@JsonSerializable()
class VerificationStep {
  final String id;
  final String title;
  final String description;
  final VerificationStepStatus status;
  final String? errorMessage;
  final double? progress;

  VerificationStep({
    required this.id,
    required this.title,
    required this.description,
    required this.status,
    this.errorMessage,
    this.progress,
  });

  factory VerificationStep.fromJson(Map<String, dynamic> json) =>
      _$VerificationStepFromJson(json);

  Map<String, dynamic> toJson() => _$VerificationStepToJson(this);
}

enum VerificationStepStatus {
  @JsonValue('pending')
  pending,
  @JsonValue('processing')
  processing,
  @JsonValue('completed')
  completed,
  @JsonValue('failed')
  failed,
}
