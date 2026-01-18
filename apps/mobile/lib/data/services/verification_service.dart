import 'dart:io';
import 'dart:convert';
import 'package:http/http.dart' as http;
import 'package:path/path.dart' as path;
import '../models/verification.dart';
import '../../core/config/app_config.dart';
import 'api_service.dart';

class VerificationService {
  final ApiService _apiService;

  VerificationService(this._apiService);

  /// Start a new verification process
  Future<VerificationDetails> startVerification({
    required VerificationType verificationType,
    String? documentNumber,
  }) async {
    final request = VerificationStartRequest(
      verificationType: verificationType,
      documentNumber: documentNumber,
    );

    final response = await _apiService.post(
      '/verification/start',
      data: request.toJson(),
    );

    return VerificationDetails.fromJson(response.data);
  }

  /// Upload a document for verification
  Future<DocumentUploadResponse> uploadDocument({
    required String verificationId,
    required String documentType,
    required File file,
  }) async {
    final uri = Uri.parse(
      '${AppConfig.apiBaseUrl}/verification/$verificationId/upload-document',
    );

    final request = http.MultipartRequest('POST', uri);

    // Add auth header
    final token = await _apiService.getAuthToken();
    if (token != null) {
      request.headers['Authorization'] = 'Bearer $token';
    }

    // Add document type
    request.fields['document_type'] = documentType;

    // Add file
    final multipartFile = await http.MultipartFile.fromPath(
      'file',
      file.path,
      filename: path.basename(file.path),
    );
    request.files.add(multipartFile);

    final streamedResponse = await request.send();
    final response = await http.Response.fromStream(streamedResponse);

    if (response.statusCode != 200 && response.statusCode != 201) {
      throw Exception('Failed to upload document: ${response.body}');
    }

    final responseData = json.decode(response.body);
    return DocumentUploadResponse.fromJson(responseData);
  }

  /// Submit verification for processing
  Future<void> submitVerification(String verificationId) async {
    await _apiService.post('/verification/$verificationId/submit');
  }

  /// Get verification status
  Future<VerificationDetails> getVerificationStatus(
    String verificationId,
  ) async {
    final response = await _apiService.get('/verification/$verificationId');
    return VerificationDetails.fromJson(response.data);
  }

  /// Get current user's verification status
  Future<VerificationDetails?> getCurrentVerificationStatus({
    VerificationType? verificationType,
  }) async {
    final queryParams = <String, String>{};
    if (verificationType != null) {
      queryParams['verification_type'] = verificationType.name;
    }

    final response = await _apiService.get(
      '/verification/status',
      queryParameters: queryParams,
    );

    if (response.data == null) {
      return null;
    }

    return VerificationDetails.fromJson(response.data);
  }

  /// Get cédula validation details
  Future<CedulaValidation?> getCedulaValidation(String verificationId) async {
    try {
      final response = await _apiService.get(
        '/verification/$verificationId/cedula-validation',
      );

      if (response.data == null) {
        return null;
      }

      return CedulaValidation.fromJson(response.data);
    } catch (e) {
      // Return null if validation not found
      return null;
    }
  }

  /// Resubmit a rejected or expired verification
  Future<VerificationDetails> resubmitVerification(
    String verificationId,
  ) async {
    final response = await _apiService.post(
      '/verification/$verificationId/resubmit',
    );
    return VerificationDetails.fromJson(response.data);
  }

  /// Get verification history for current user
  Future<VerificationListResponse> getVerificationHistory({
    int limit = 20,
    int offset = 0,
  }) async {
    final response = await _apiService.get(
      '/verification/history',
      queryParameters: {'limit': limit.toString(), 'offset': offset.toString()},
    );

    return VerificationListResponse.fromJson(response.data);
  }

  /// Check if user has valid verification
  Future<bool> hasValidVerification() async {
    try {
      final verification = await getCurrentVerificationStatus();
      return verification?.status == VerificationStatus.approved &&
          verification?.expiresAt != null &&
          verification!.expiresAt!.isAfter(DateTime.now());
    } catch (e) {
      return false;
    }
  }

  /// Get verification requirements for document type
  Map<String, dynamic> getVerificationRequirements(VerificationType type) {
    switch (type) {
      case VerificationType.cedula:
        return {
          'documents': [
            {
              'type': 'document_front',
              'title': 'Cédula - Frente',
              'description': 'Foto clara del frente de tu cédula dominicana',
              'required': true,
              'tips': [
                'Asegúrate de que se vean claramente todos los datos',
                'Evita reflejos y sombras',
                'Mantén la cédula plana',
              ],
            },
            {
              'type': 'document_back',
              'title': 'Cédula - Reverso',
              'description': 'Foto clara del reverso de tu cédula dominicana',
              'required': false,
              'tips': [
                'Debe incluir la firma y código de barras',
                'Foto completa del reverso',
              ],
            },
            {
              'type': 'selfie',
              'title': 'Selfie de Verificación',
              'description': 'Foto clara de tu rostro para comparación',
              'required': true,
              'tips': [
                'Mira directamente a la cámara',
                'Usa buena iluminación',
                'No uses lentes oscuros',
                'Mantén expresión neutral',
              ],
            },
          ],
          'processing_time': '5-15 minutos',
          'validity_period': '2 años',
        };

      case VerificationType.passport:
        return {
          'documents': [
            {
              'type': 'document_front',
              'title': 'Pasaporte - Página Principal',
              'description': 'Foto de la página con tus datos personales',
              'required': true,
              'tips': ['Página completa y legible', 'Sin reflejos ni sombras'],
            },
            {
              'type': 'selfie',
              'title': 'Selfie de Verificación',
              'description': 'Foto clara de tu rostro para comparación',
              'required': true,
              'tips': [
                'Mira directamente a la cámara',
                'Usa buena iluminación',
                'No uses lentes oscuros',
              ],
            },
          ],
          'processing_time': '10-20 minutos',
          'validity_period': '2 años',
        };

      case VerificationType.driverLicense:
        return {
          'documents': [
            {
              'type': 'document_front',
              'title': 'Licencia - Frente',
              'description': 'Foto clara del frente de tu licencia',
              'required': true,
              'tips': [
                'Licencia completa y legible',
                'Sin reflejos ni sombras',
              ],
            },
            {
              'type': 'document_back',
              'title': 'Licencia - Reverso',
              'description': 'Foto clara del reverso de tu licencia',
              'required': true,
              'tips': ['Reverso completo', 'Información legible'],
            },
            {
              'type': 'selfie',
              'title': 'Selfie de Verificación',
              'description': 'Foto clara de tu rostro para comparación',
              'required': true,
              'tips': [
                'Mira directamente a la cámara',
                'Usa buena iluminación',
              ],
            },
          ],
          'processing_time': '10-20 minutos',
          'validity_period': '2 años',
        };
    }
  }

  /// Validate document before upload
  Future<Map<String, dynamic>> validateDocument(
    File file,
    String documentType,
  ) async {
    final validation = <String, dynamic>{
      'isValid': true,
      'issues': <String>[],
      'recommendations': <String>[],
    };

    // Check file size (10MB max)
    const maxSize = 10 * 1024 * 1024;
    if (await file.length() > maxSize) {
      validation['isValid'] = false;
      validation['issues'].add('El archivo es muy grande (máximo 10MB)');
      validation['recommendations'].add(
        'Comprime la imagen o toma una nueva foto',
      );
    }

    // Check file extension
    final extension = path.extension(file.path).toLowerCase();
    const allowedExtensions = ['.jpg', '.jpeg', '.png', '.webp', '.pdf'];
    if (!allowedExtensions.contains(extension)) {
      validation['isValid'] = false;
      validation['issues'].add('Tipo de archivo no válido');
      validation['recommendations'].add('Usa JPG, PNG, WEBP o PDF');
    }

    // Document-specific validations
    if (documentType == 'selfie') {
      if (extension == '.pdf') {
        validation['isValid'] = false;
        validation['issues'].add('Las selfies deben ser imágenes, no PDF');
        validation['recommendations'].add('Toma una foto con la cámara');
      }
    }

    return validation;
  }

  /// Get processing steps for UI display
  List<VerificationStep> getProcessingSteps(VerificationDetails verification) {
    final steps = <VerificationStep>[
      VerificationStep(
        id: 'upload',
        title: 'Documentos Recibidos',
        description: 'Documentos subidos correctamente',
        status: VerificationStepStatus.completed,
      ),
    ];

    // OCR Processing
    final hasDocuments = verification.documents?.isNotEmpty ?? false;
    final allDocumentsProcessed =
        verification.documents?.every((doc) => doc.isProcessed) ?? false;

    steps.add(
      VerificationStep(
        id: 'ocr',
        title: 'Procesamiento OCR',
        description: 'Extrayendo información de documentos',
        status: !hasDocuments
            ? VerificationStepStatus.pending
            : allDocumentsProcessed
            ? VerificationStepStatus.completed
            : VerificationStepStatus.processing,
      ),
    );

    // Face Matching
    final hasSelfie =
        verification.documents?.any(
          (doc) => doc.documentType == DocumentType.selfie,
        ) ??
        false;

    steps.add(
      VerificationStep(
        id: 'face_match',
        title: 'Verificación Facial',
        description: 'Comparando selfie con documento',
        status: !hasSelfie
            ? VerificationStepStatus.pending
            : verification.faceMatchScore != null
            ? VerificationStepStatus.completed
            : verification.status == VerificationStatus.processing
            ? VerificationStepStatus.processing
            : VerificationStepStatus.pending,
      ),
    );

    // Manual Review
    steps.add(
      VerificationStep(
        id: 'review',
        title: 'Revisión Manual',
        description: 'Verificación por parte de nuestro equipo',
        status: verification.status == VerificationStatus.approved
            ? VerificationStepStatus.completed
            : verification.status == VerificationStatus.rejected
            ? VerificationStepStatus.failed
            : verification.status == VerificationStatus.underReview
            ? VerificationStepStatus.processing
            : VerificationStepStatus.pending,
      ),
    );

    return steps;
  }
}
