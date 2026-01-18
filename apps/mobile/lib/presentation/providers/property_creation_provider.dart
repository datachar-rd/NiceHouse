import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:dio/dio.dart';

import '../../data/services/api_service.dart';
import '../../core/utils/app_logger.dart';

/// State for property creation
class PropertyCreationState {
  final bool isLoading;
  final bool isSubmitting;
  final bool isUploadingImages;
  final String? error;
  final String? createdPropertyId;
  final int currentStep;
  final double uploadProgress;

  const PropertyCreationState({
    this.isLoading = false,
    this.isSubmitting = false,
    this.isUploadingImages = false,
    this.error,
    this.createdPropertyId,
    this.currentStep = 0,
    this.uploadProgress = 0.0,
  });

  PropertyCreationState copyWith({
    bool? isLoading,
    bool? isSubmitting,
    bool? isUploadingImages,
    String? error,
    String? createdPropertyId,
    int? currentStep,
    double? uploadProgress,
    bool clearError = false,
    bool clearPropertyId = false,
  }) {
    return PropertyCreationState(
      isLoading: isLoading ?? this.isLoading,
      isSubmitting: isSubmitting ?? this.isSubmitting,
      isUploadingImages: isUploadingImages ?? this.isUploadingImages,
      error: clearError ? null : (error ?? this.error),
      createdPropertyId:
          clearPropertyId ? null : (createdPropertyId ?? this.createdPropertyId),
      currentStep: currentStep ?? this.currentStep,
      uploadProgress: uploadProgress ?? this.uploadProgress,
    );
  }
}

/// Notifier for property creation operations
class PropertyCreationNotifier extends StateNotifier<PropertyCreationState> {
  PropertyCreationNotifier() : super(const PropertyCreationState());

  final _api = ApiService.instance;

  /// Check if user can publish properties
  Future<Map<String, dynamic>> checkCanPublish() async {
    state = state.copyWith(isLoading: true, clearError: true);
    try {
      final response = await _api.get('/users/me/can-publish');
      state = state.copyWith(isLoading: false);
      return response.data as Map<String, dynamic>;
    } catch (e) {
      final msg = ApiService.getErrorMessage(e);
      AppLogger.error('Check can publish failed', e);
      state = state.copyWith(isLoading: false, error: msg);
      return {'can_publish': false, 'reason': msg};
    }
  }

  /// Create a new property listing
  Future<String?> createProperty(Map<String, dynamic> data) async {
    state = state.copyWith(isSubmitting: true, clearError: true);
    try {
      final response = await _api.post('/properties/', data: data);
      final propertyId = response.data['id'] as String;
      state = state.copyWith(
        isSubmitting: false,
        createdPropertyId: propertyId,
      );
      return propertyId;
    } catch (e) {
      final msg = ApiService.getErrorMessage(e);
      AppLogger.error('Create property failed', e);
      state = state.copyWith(isSubmitting: false, error: msg);
      return null;
    }
  }

  /// Upload images for a property
  Future<bool> uploadImages(String propertyId, List<String> imagePaths) async {
    if (imagePaths.isEmpty) return true;

    state = state.copyWith(
      isUploadingImages: true,
      uploadProgress: 0.0,
      clearError: true,
    );

    try {
      final totalImages = imagePaths.length;
      var uploadedCount = 0;

      for (final imagePath in imagePaths) {
        final formData = FormData.fromMap({
          'image': await MultipartFile.fromFile(imagePath),
          'is_primary': uploadedCount == 0 ? 'true' : 'false',
          'display_order': uploadedCount.toString(),
        });

        await _api.post(
          '/properties/$propertyId/images',
          data: formData,
          options: Options(
            headers: {'Content-Type': 'multipart/form-data'},
          ),
        );

        uploadedCount++;
        state = state.copyWith(
          uploadProgress: uploadedCount / totalImages,
        );
      }

      state = state.copyWith(isUploadingImages: false, uploadProgress: 1.0);
      return true;
    } catch (e) {
      final msg = ApiService.getErrorMessage(e);
      AppLogger.error('Upload images failed', e);
      state = state.copyWith(isUploadingImages: false, error: msg);
      return false;
    }
  }

  /// Get user's listings
  Future<List<dynamic>> getMyListings() async {
    state = state.copyWith(isLoading: true, clearError: true);
    try {
      final response = await _api.get('/properties/my/listings');
      state = state.copyWith(isLoading: false);
      return (response.data['items'] as List?) ?? [];
    } catch (e) {
      final msg = ApiService.getErrorMessage(e);
      AppLogger.error('Get my listings failed', e);
      state = state.copyWith(isLoading: false, error: msg);
      return [];
    }
  }

  /// Set current step in the form
  void setCurrentStep(int step) {
    state = state.copyWith(currentStep: step);
  }

  /// Clear any errors
  void clearError() {
    state = state.copyWith(clearError: true);
  }

  /// Reset the state for a new property creation
  void reset() {
    state = const PropertyCreationState();
  }
}

/// Provider for property creation
final propertyCreationProvider =
    StateNotifierProvider<PropertyCreationNotifier, PropertyCreationState>((ref) {
  return PropertyCreationNotifier();
});

/// Dominican Republic provinces
const List<String> dominicanProvinces = [
  'Azua',
  'Bahoruco',
  'Barahona',
  'Dajabón',
  'Distrito Nacional',
  'Duarte',
  'El Seibo',
  'Elías Piña',
  'Espaillat',
  'Hato Mayor',
  'Hermanas Mirabal',
  'Independencia',
  'La Altagracia',
  'La Romana',
  'La Vega',
  'María Trinidad Sánchez',
  'Monseñor Nouel',
  'Monte Cristi',
  'Monte Plata',
  'Pedernales',
  'Peravia',
  'Puerto Plata',
  'Samaná',
  'San Cristóbal',
  'San José de Ocoa',
  'San Juan',
  'San Pedro de Macorís',
  'Sánchez Ramírez',
  'Santiago',
  'Santiago Rodríguez',
  'Santo Domingo',
  'Valverde',
];

/// Property types for selection
const List<Map<String, String>> propertyTypes = [
  {'value': 'casa', 'label': 'Casa'},
  {'value': 'apartamento', 'label': 'Apartamento'},
  {'value': 'villa', 'label': 'Villa'},
  {'value': 'penthouse', 'label': 'Penthouse'},
  {'value': 'duplex', 'label': 'Duplex'},
  {'value': 'estudio', 'label': 'Estudio'},
  {'value': 'townhouse', 'label': 'Townhouse'},
  {'value': 'solar', 'label': 'Solar/Terreno'},
  {'value': 'local_comercial', 'label': 'Local Comercial'},
  {'value': 'oficina', 'label': 'Oficina'},
  {'value': 'bodega', 'label': 'Bodega'},
];

/// Listing types for selection
const List<Map<String, String>> listingTypes = [
  {'value': 'venta', 'label': 'Venta'},
  {'value': 'alquiler', 'label': 'Alquiler'},
  {'value': 'venta_alquiler', 'label': 'Venta y Alquiler'},
];

/// Property conditions
const List<Map<String, String>> propertyConditions = [
  {'value': 'nueva', 'label': 'Nueva'},
  {'value': 'excelente', 'label': 'Excelente'},
  {'value': 'muy_buena', 'label': 'Muy Buena'},
  {'value': 'buena', 'label': 'Buena'},
  {'value': 'regular', 'label': 'Regular'},
  {'value': 'necesita_renovacion', 'label': 'Necesita Renovación'},
];
