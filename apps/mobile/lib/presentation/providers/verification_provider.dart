import 'dart:io';
import 'package:flutter/foundation.dart';
import '../../data/services/verification_service.dart';
import '../../data/models/verification.dart';

class VerificationProvider extends ChangeNotifier {
  final VerificationService _verificationService;

  VerificationProvider(this._verificationService);

  // State
  bool _isLoading = false;
  String? _error;
  String? _currentVerificationId;
  VerificationStatus _status = VerificationStatus.pending;
  Map<String, File> _uploadedDocuments = {};
  VerificationDetails? _verificationDetails;

  // Getters
  bool get isLoading => _isLoading;
  String? get error => _error;
  String? get currentVerificationId => _currentVerificationId;
  VerificationStatus get status => _status;
  Map<String, File> get uploadedDocuments =>
      Map.unmodifiable(_uploadedDocuments);
  VerificationDetails? get verificationDetails => _verificationDetails;

  bool get canSubmitVerification {
    return _uploadedDocuments.containsKey('cedula_front') &&
        _uploadedDocuments.containsKey('selfie') &&
        !_isLoading;
  }

  // Actions
  Future<void> startVerification() async {
    _setLoading(true);
    _clearError();

    try {
      final result = await _verificationService.startVerification(
        verificationType: VerificationType.cedula,
      );

      _currentVerificationId = result.id;
      _status = result.status;
      _verificationDetails = result;

      notifyListeners();
    } catch (e) {
      _setError('Error al iniciar verificación: ${e.toString()}');
    } finally {
      _setLoading(false);
    }
  }

  Future<void> uploadDocument(String documentType, File file) async {
    if (_currentVerificationId == null) {
      _setError('No hay verificación activa');
      return;
    }

    _setLoading(true);
    _clearError();

    try {
      await _verificationService.uploadDocument(
        verificationId: _currentVerificationId!,
        documentType: documentType,
        file: file,
      );

      _uploadedDocuments[documentType] = file;
      notifyListeners();
    } catch (e) {
      _setError('Error al subir documento: ${e.toString()}');
    } finally {
      _setLoading(false);
    }
  }

  Future<void> uploadSelfie(File file) async {
    await uploadDocument('selfie', file);
  }

  Future<void> submitVerification() async {
    if (_currentVerificationId == null) {
      _setError('No hay verificación activa');
      return;
    }

    _setLoading(true);
    _clearError();

    try {
      await _verificationService.submitVerification(_currentVerificationId!);
      _status = VerificationStatus.processing;
      notifyListeners();
    } catch (e) {
      _setError('Error al enviar verificación: ${e.toString()}');
    } finally {
      _setLoading(false);
    }
  }

  Future<void> checkVerificationStatus() async {
    if (_currentVerificationId == null) return;

    try {
      final details = await _verificationService.getVerificationStatus(
        _currentVerificationId!,
      );

      _verificationDetails = details;
      _status = details.status;
      notifyListeners();
    } catch (e) {
      _setError('Error al obtener estado: ${e.toString()}');
    }
  }

  Future<void> retryVerification() async {
    _uploadedDocuments.clear();
    _currentVerificationId = null;
    _verificationDetails = null;
    _status = VerificationStatus.pending;
    _clearError();
    notifyListeners();
  }

  void removeDocument(String documentType) {
    _uploadedDocuments.remove(documentType);
    notifyListeners();
  }

  // Private methods
  void _setLoading(bool loading) {
    _isLoading = loading;
    notifyListeners();
  }

  void _setError(String error) {
    _error = error;
    notifyListeners();
  }

  void _clearError() {
    _error = null;
    notifyListeners();
  }

  @override
  void dispose() {
    super.dispose();
  }
}

// Extension for status display
extension VerificationStatusExtension on VerificationStatus {
  String get displayName {
    switch (this) {
      case VerificationStatus.pending:
        return 'Pendiente';
      case VerificationStatus.processing:
        return 'Procesando';
      case VerificationStatus.underReview:
        return 'En revisión';
      case VerificationStatus.approved:
        return 'Aprobado';
      case VerificationStatus.rejected:
        return 'Rechazado';
      case VerificationStatus.expired:
        return 'Expirado';
    }
  }

  String get description {
    switch (this) {
      case VerificationStatus.pending:
        return 'Esperando documentos';
      case VerificationStatus.processing:
        return 'Validando documentos';
      case VerificationStatus.underReview:
        return 'Revisión manual';
      case VerificationStatus.approved:
        return 'Identidad verificada';
      case VerificationStatus.rejected:
        return 'Documentos no válidos';
      case VerificationStatus.expired:
        return 'Requiere renovación';
    }
  }
}
