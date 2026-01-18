// GENERATED CODE - DO NOT MODIFY BY HAND

part of 'verification.dart';

// **************************************************************************
// JsonSerializableGenerator
// **************************************************************************

VerificationDetails _$VerificationDetailsFromJson(Map<String, dynamic> json) =>
    VerificationDetails(
      id: json['id'] as String,
      userId: json['user_id'] as String,
      verificationType:
          $enumDecode(_$VerificationTypeEnumMap, json['verification_type']),
      documentNumber: json['document_number'] as String,
      status:
          $enumDecode(_$VerificationStatusEnumMap, json['verification_status']),
      verificationScore: (json['verification_score'] as num?)?.toDouble(),
      rejectionReason: json['rejection_reason'] as String?,
      verifiedAt: json['verified_at'] == null
          ? null
          : DateTime.parse(json['verified_at'] as String),
      expiresAt: json['expires_at'] == null
          ? null
          : DateTime.parse(json['expires_at'] as String),
      processingAttempts: (json['processing_attempts'] as num).toInt(),
      faceMatchScore: (json['face_match_score'] as num?)?.toDouble(),
      createdAt: DateTime.parse(json['created_at'] as String),
      updatedAt: DateTime.parse(json['updated_at'] as String),
      documents: (json['documents'] as List<dynamic>?)
          ?.map((e) => VerificationDocument.fromJson(e as Map<String, dynamic>))
          .toList(),
      cedulaValidation: json['cedula_validation'] == null
          ? null
          : CedulaValidation.fromJson(
              json['cedula_validation'] as Map<String, dynamic>),
    );

Map<String, dynamic> _$VerificationDetailsToJson(
        VerificationDetails instance) =>
    <String, dynamic>{
      'id': instance.id,
      'user_id': instance.userId,
      'verification_type':
          _$VerificationTypeEnumMap[instance.verificationType]!,
      'document_number': instance.documentNumber,
      'verification_status': _$VerificationStatusEnumMap[instance.status]!,
      'verification_score': instance.verificationScore,
      'rejection_reason': instance.rejectionReason,
      'verified_at': instance.verifiedAt?.toIso8601String(),
      'expires_at': instance.expiresAt?.toIso8601String(),
      'processing_attempts': instance.processingAttempts,
      'face_match_score': instance.faceMatchScore,
      'created_at': instance.createdAt.toIso8601String(),
      'updated_at': instance.updatedAt.toIso8601String(),
      'documents': instance.documents,
      'cedula_validation': instance.cedulaValidation,
    };

const _$VerificationTypeEnumMap = {
  VerificationType.cedula: 'cedula',
  VerificationType.passport: 'passport',
  VerificationType.driverLicense: 'driver_license',
};

const _$VerificationStatusEnumMap = {
  VerificationStatus.pending: 'pending',
  VerificationStatus.processing: 'processing',
  VerificationStatus.underReview: 'under_review',
  VerificationStatus.approved: 'approved',
  VerificationStatus.rejected: 'rejected',
  VerificationStatus.expired: 'expired',
};

VerificationDocument _$VerificationDocumentFromJson(
        Map<String, dynamic> json) =>
    VerificationDocument(
      id: json['id'] as String,
      documentType: $enumDecode(_$DocumentTypeEnumMap, json['document_type']),
      filename: json['filename'] as String,
      fileSize: (json['file_size'] as num).toInt(),
      mimeType: json['mime_type'] as String,
      imageWidth: (json['image_width'] as num?)?.toInt(),
      imageHeight: (json['image_height'] as num?)?.toInt(),
      isProcessed: json['is_processed'] as bool,
      ocrConfidence: (json['ocr_confidence'] as num?)?.toDouble(),
      qualityScore: (json['quality_score'] as num?)?.toDouble(),
      qualityIssues: (json['quality_issues'] as List<dynamic>?)
          ?.map((e) => e as String)
          .toList(),
      isSafe: json['is_safe'] as bool,
      createdAt: DateTime.parse(json['created_at'] as String),
    );

Map<String, dynamic> _$VerificationDocumentToJson(
        VerificationDocument instance) =>
    <String, dynamic>{
      'id': instance.id,
      'document_type': _$DocumentTypeEnumMap[instance.documentType]!,
      'filename': instance.filename,
      'file_size': instance.fileSize,
      'mime_type': instance.mimeType,
      'image_width': instance.imageWidth,
      'image_height': instance.imageHeight,
      'is_processed': instance.isProcessed,
      'ocr_confidence': instance.ocrConfidence,
      'quality_score': instance.qualityScore,
      'quality_issues': instance.qualityIssues,
      'is_safe': instance.isSafe,
      'created_at': instance.createdAt.toIso8601String(),
    };

const _$DocumentTypeEnumMap = {
  DocumentType.documentFront: 'document_front',
  DocumentType.documentBack: 'document_back',
  DocumentType.selfie: 'selfie',
  DocumentType.additional: 'additional',
};

CedulaValidation _$CedulaValidationFromJson(Map<String, dynamic> json) =>
    CedulaValidation(
      id: json['id'] as String,
      cedulaNumber: json['cedula_number'] as String,
      checkDigitValid: json['check_digit_valid'] as bool,
      formatValid: json['format_valid'] as bool,
      extractedName: json['extracted_name'] as String?,
      extractedBirthDate: json['extracted_birth_date'] == null
          ? null
          : DateTime.parse(json['extracted_birth_date'] as String),
      extractedNationality: json['extracted_nationality'] as String?,
      overallValidityScore:
          (json['overall_validity_score'] as num?)?.toDouble(),
      jceValidationAttempted: json['jce_validation_attempted'] as bool,
      createdAt: DateTime.parse(json['created_at'] as String),
    );

Map<String, dynamic> _$CedulaValidationToJson(CedulaValidation instance) =>
    <String, dynamic>{
      'id': instance.id,
      'cedula_number': instance.cedulaNumber,
      'check_digit_valid': instance.checkDigitValid,
      'format_valid': instance.formatValid,
      'extracted_name': instance.extractedName,
      'extracted_birth_date': instance.extractedBirthDate?.toIso8601String(),
      'extracted_nationality': instance.extractedNationality,
      'overall_validity_score': instance.overallValidityScore,
      'jce_validation_attempted': instance.jceValidationAttempted,
      'created_at': instance.createdAt.toIso8601String(),
    };

VerificationStartRequest _$VerificationStartRequestFromJson(
        Map<String, dynamic> json) =>
    VerificationStartRequest(
      verificationType:
          $enumDecode(_$VerificationTypeEnumMap, json['verification_type']),
      documentNumber: json['document_number'] as String?,
    );

Map<String, dynamic> _$VerificationStartRequestToJson(
        VerificationStartRequest instance) =>
    <String, dynamic>{
      'verification_type':
          _$VerificationTypeEnumMap[instance.verificationType]!,
      'document_number': instance.documentNumber,
    };

DocumentUploadResponse _$DocumentUploadResponseFromJson(
        Map<String, dynamic> json) =>
    DocumentUploadResponse(
      success: json['success'] as bool,
      message: json['message'] as String,
      documentId: json['document_id'] as String,
      processingTriggered: json['processing_triggered'] as bool,
    );

Map<String, dynamic> _$DocumentUploadResponseToJson(
        DocumentUploadResponse instance) =>
    <String, dynamic>{
      'success': instance.success,
      'message': instance.message,
      'document_id': instance.documentId,
      'processing_triggered': instance.processingTriggered,
    };

VerificationListResponse _$VerificationListResponseFromJson(
        Map<String, dynamic> json) =>
    VerificationListResponse(
      verifications: (json['verifications'] as List<dynamic>)
          .map((e) => VerificationDetails.fromJson(e as Map<String, dynamic>))
          .toList(),
      total: (json['total'] as num).toInt(),
      limit: (json['limit'] as num).toInt(),
      offset: (json['offset'] as num).toInt(),
    );

Map<String, dynamic> _$VerificationListResponseToJson(
        VerificationListResponse instance) =>
    <String, dynamic>{
      'verifications': instance.verifications,
      'total': instance.total,
      'limit': instance.limit,
      'offset': instance.offset,
    };

VerificationStep _$VerificationStepFromJson(Map<String, dynamic> json) =>
    VerificationStep(
      id: json['id'] as String,
      title: json['title'] as String,
      description: json['description'] as String,
      status: $enumDecode(_$VerificationStepStatusEnumMap, json['status']),
      errorMessage: json['errorMessage'] as String?,
      progress: (json['progress'] as num?)?.toDouble(),
    );

Map<String, dynamic> _$VerificationStepToJson(VerificationStep instance) =>
    <String, dynamic>{
      'id': instance.id,
      'title': instance.title,
      'description': instance.description,
      'status': _$VerificationStepStatusEnumMap[instance.status]!,
      'errorMessage': instance.errorMessage,
      'progress': instance.progress,
    };

const _$VerificationStepStatusEnumMap = {
  VerificationStepStatus.pending: 'pending',
  VerificationStepStatus.processing: 'processing',
  VerificationStepStatus.completed: 'completed',
  VerificationStepStatus.failed: 'failed',
};
