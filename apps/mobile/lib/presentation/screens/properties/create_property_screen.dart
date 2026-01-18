import 'dart:io';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:image_picker/image_picker.dart';

import '../../../app/theme.dart';
import '../../../core/constants/route_constants.dart';
import '../../providers/property_creation_provider.dart';

class CreatePropertyScreen extends ConsumerStatefulWidget {
  const CreatePropertyScreen({super.key});

  @override
  ConsumerState<CreatePropertyScreen> createState() =>
      _CreatePropertyScreenState();
}

class _CreatePropertyScreenState extends ConsumerState<CreatePropertyScreen> {
  final _formKey = GlobalKey<FormState>();
  final _pageController = PageController();
  int _currentStep = 0;

  // Form controllers
  final _titleController = TextEditingController();
  final _descriptionController = TextEditingController();
  final _priceSaleController = TextEditingController();
  final _priceRentController = TextEditingController();
  final _bedroomsController = TextEditingController();
  final _bathroomsController = TextEditingController();
  final _parkingController = TextEditingController();
  final _areaTotalController = TextEditingController();
  final _areaBuiltController = TextEditingController();
  final _yearBuiltController = TextEditingController();
  final _streetController = TextEditingController();
  final _sectorController = TextEditingController();
  final _cityController = TextEditingController();

  // Form values
  String _propertyType = 'casa';
  String _listingType = 'venta';
  String _currency = 'DOP';
  String _province = 'Santo Domingo';
  String? _condition;
  bool _furnished = false;
  bool _petsAllowed = false;

  // Images
  final List<XFile> _selectedImages = [];
  final _imagePicker = ImagePicker();

  final List<String> _stepTitles = [
    'Información Básica',
    'Precios',
    'Detalles',
    'Ubicación',
    'Imágenes',
  ];

  @override
  void dispose() {
    _pageController.dispose();
    _titleController.dispose();
    _descriptionController.dispose();
    _priceSaleController.dispose();
    _priceRentController.dispose();
    _bedroomsController.dispose();
    _bathroomsController.dispose();
    _parkingController.dispose();
    _areaTotalController.dispose();
    _areaBuiltController.dispose();
    _yearBuiltController.dispose();
    _streetController.dispose();
    _sectorController.dispose();
    _cityController.dispose();
    super.dispose();
  }

  void _nextStep() {
    if (_currentStep < _stepTitles.length - 1) {
      // Validate current step before proceeding
      if (!_validateCurrentStep()) return;

      setState(() => _currentStep++);
      _pageController.nextPage(
        duration: const Duration(milliseconds: 300),
        curve: Curves.easeInOut,
      );
    }
  }

  void _previousStep() {
    if (_currentStep > 0) {
      setState(() => _currentStep--);
      _pageController.previousPage(
        duration: const Duration(milliseconds: 300),
        curve: Curves.easeInOut,
      );
    }
  }

  bool _validateCurrentStep() {
    switch (_currentStep) {
      case 0: // Basic Info
        if (_titleController.text.trim().isEmpty) {
          _showError('El título es requerido');
          return false;
        }
        if (_titleController.text.trim().length < 10) {
          _showError('El título debe tener al menos 10 caracteres');
          return false;
        }
        return true;
      case 1: // Pricing
        if (_listingType == 'venta' || _listingType == 'venta_alquiler') {
          if (_priceSaleController.text.trim().isEmpty) {
            _showError('El precio de venta es requerido');
            return false;
          }
        }
        if (_listingType == 'alquiler' || _listingType == 'venta_alquiler') {
          if (_priceRentController.text.trim().isEmpty) {
            _showError('El precio de alquiler es requerido');
            return false;
          }
        }
        return true;
      case 2: // Details
        return true; // All optional
      case 3: // Location
        if (_streetController.text.trim().isEmpty) {
          _showError('La dirección es requerida');
          return false;
        }
        if (_cityController.text.trim().isEmpty) {
          _showError('La ciudad es requerida');
          return false;
        }
        return true;
      case 4: // Images
        return true; // Images are optional
      default:
        return true;
    }
  }

  void _showError(String message) {
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(
        content: Text(message),
        backgroundColor: AppTheme.errorColor,
      ),
    );
  }

  void _showSuccess(String message) {
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(
        content: Text(message),
        backgroundColor: Colors.green,
      ),
    );
  }

  Future<void> _pickImages() async {
    try {
      final images = await _imagePicker.pickMultiImage(
        maxWidth: 1920,
        maxHeight: 1080,
        imageQuality: 85,
      );

      if (images.isNotEmpty) {
        setState(() {
          _selectedImages.addAll(images);
        });
      }
    } catch (e) {
      _showError('Error al seleccionar imágenes');
    }
  }

  Future<void> _takePhoto() async {
    try {
      final image = await _imagePicker.pickImage(
        source: ImageSource.camera,
        maxWidth: 1920,
        maxHeight: 1080,
        imageQuality: 85,
      );

      if (image != null) {
        setState(() {
          _selectedImages.add(image);
        });
      }
    } catch (e) {
      _showError('Error al tomar foto');
    }
  }

  void _removeImage(int index) {
    setState(() {
      _selectedImages.removeAt(index);
    });
  }

  void _reorderImages(int oldIndex, int newIndex) {
    setState(() {
      if (newIndex > oldIndex) newIndex--;
      final item = _selectedImages.removeAt(oldIndex);
      _selectedImages.insert(newIndex, item);
    });
  }

  Future<void> _submitProperty() async {
    if (!_validateCurrentStep()) return;

    final notifier = ref.read(propertyCreationProvider.notifier);

    // Build the property data
    final data = <String, dynamic>{
      'title': _titleController.text.trim(),
      'description': _descriptionController.text.trim().isNotEmpty
          ? _descriptionController.text.trim()
          : null,
      'property_type': _propertyType,
      'listing_type': _listingType,
      'address_street': _streetController.text.trim(),
      'address_sector': _sectorController.text.trim().isNotEmpty
          ? _sectorController.text.trim()
          : null,
      'address_city': _cityController.text.trim(),
      'address_province': _province,
      'currency': _currency,
    };

    // Add pricing based on listing type
    if (_listingType == 'venta' || _listingType == 'venta_alquiler') {
      final salePrice = double.tryParse(_priceSaleController.text.trim());
      if (salePrice != null) {
        if (_currency == 'USD') {
          data['price_usd_sale'] = salePrice;
        } else {
          data['price_sale'] = salePrice;
        }
      }
    }

    if (_listingType == 'alquiler' || _listingType == 'venta_alquiler') {
      final rentPrice = double.tryParse(_priceRentController.text.trim());
      if (rentPrice != null) {
        if (_currency == 'USD') {
          data['price_usd_rent_monthly'] = rentPrice;
        } else {
          data['price_rent_monthly'] = rentPrice;
        }
      }
    }

    // Add optional details
    final bedrooms = int.tryParse(_bedroomsController.text.trim());
    if (bedrooms != null) data['bedrooms'] = bedrooms;

    final bathrooms = double.tryParse(_bathroomsController.text.trim());
    if (bathrooms != null) data['bathrooms'] = bathrooms;

    final parking = int.tryParse(_parkingController.text.trim());
    if (parking != null) data['parking_spots'] = parking;

    final areaTotal = double.tryParse(_areaTotalController.text.trim());
    if (areaTotal != null) data['area_total'] = areaTotal;

    final areaBuilt = double.tryParse(_areaBuiltController.text.trim());
    if (areaBuilt != null) data['area_built'] = areaBuilt;

    final yearBuilt = int.tryParse(_yearBuiltController.text.trim());
    if (yearBuilt != null) data['year_built'] = yearBuilt;

    if (_condition != null) data['condition'] = _condition;
    data['furnished'] = _furnished;
    data['pets_allowed'] = _petsAllowed;

    // Create the property
    final propertyId = await notifier.createProperty(data);

    if (propertyId == null) {
      final state = ref.read(propertyCreationProvider);
      _showError(state.error ?? 'Error al crear la propiedad');
      return;
    }

    // Upload images if any
    if (_selectedImages.isNotEmpty) {
      final imagePaths = _selectedImages.map((x) => x.path).toList();
      final success = await notifier.uploadImages(propertyId, imagePaths);
      if (!success) {
        _showError('Propiedad creada pero hubo un error al subir las imágenes');
      }
    }

    _showSuccess('¡Propiedad publicada exitosamente!');

    // Navigate back or to the property detail
    if (mounted) {
      context.go(RouteConstants.home);
    }
  }

  @override
  Widget build(BuildContext context) {
    final state = ref.watch(propertyCreationProvider);

    return Scaffold(
      backgroundColor: AppTheme.backgroundColor,
      appBar: AppBar(
        title: Text(_stepTitles[_currentStep]),
        backgroundColor: Colors.white,
        elevation: 0,
        scrolledUnderElevation: 1,
        leading: IconButton(
          icon: const Icon(Icons.close),
          onPressed: () => _showExitConfirmation(),
        ),
      ),
      body: Column(
        children: [
          // Progress indicator
          _buildProgressIndicator(),

          // Form content
          Expanded(
            child: Form(
              key: _formKey,
              child: PageView(
                controller: _pageController,
                physics: const NeverScrollableScrollPhysics(),
                children: [
                  _buildBasicInfoStep(),
                  _buildPricingStep(),
                  _buildDetailsStep(),
                  _buildLocationStep(),
                  _buildImagesStep(),
                ],
              ),
            ),
          ),

          // Navigation buttons
          _buildNavigationButtons(state),
        ],
      ),
    );
  }

  Widget _buildProgressIndicator() {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
      color: Colors.white,
      child: Row(
        children: List.generate(_stepTitles.length, (index) {
          final isCompleted = index < _currentStep;
          final isCurrent = index == _currentStep;

          return Expanded(
            child: Row(
              children: [
                Expanded(
                  child: Container(
                    height: 4,
                    decoration: BoxDecoration(
                      color: isCompleted || isCurrent
                          ? AppTheme.primaryColor
                          : Colors.grey.shade300,
                      borderRadius: BorderRadius.circular(2),
                    ),
                  ),
                ),
                if (index < _stepTitles.length - 1) const SizedBox(width: 4),
              ],
            ),
          );
        }),
      ),
    );
  }

  Widget _buildBasicInfoStep() {
    return SingleChildScrollView(
      padding: const EdgeInsets.all(16),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          _buildSectionTitle('Título de la Publicación'),
          const SizedBox(height: 8),
          TextFormField(
            controller: _titleController,
            decoration: _inputDecoration(
              'Ej: Hermosa casa en Santo Domingo',
              Icons.title_rounded,
            ),
            maxLength: 200,
            textCapitalization: TextCapitalization.sentences,
          ),

          const SizedBox(height: 24),

          _buildSectionTitle('Tipo de Propiedad'),
          const SizedBox(height: 8),
          _buildDropdown(
            value: _propertyType,
            items: propertyTypes,
            onChanged: (value) => setState(() => _propertyType = value!),
          ),

          const SizedBox(height: 24),

          _buildSectionTitle('Tipo de Operación'),
          const SizedBox(height: 8),
          _buildListingTypeSelector(),

          const SizedBox(height: 24),

          _buildSectionTitle('Descripción (Opcional)'),
          const SizedBox(height: 8),
          TextFormField(
            controller: _descriptionController,
            decoration: _inputDecoration(
              'Describe tu propiedad...',
              Icons.description_rounded,
            ),
            maxLines: 5,
            maxLength: 2000,
            textCapitalization: TextCapitalization.sentences,
          ),
        ],
      ),
    );
  }

  Widget _buildPricingStep() {
    final showSalePrice =
        _listingType == 'venta' || _listingType == 'venta_alquiler';
    final showRentPrice =
        _listingType == 'alquiler' || _listingType == 'venta_alquiler';

    return SingleChildScrollView(
      padding: const EdgeInsets.all(16),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          _buildSectionTitle('Moneda'),
          const SizedBox(height: 8),
          _buildCurrencySelector(),

          if (showSalePrice) ...[
            const SizedBox(height: 24),
            _buildSectionTitle('Precio de Venta'),
            const SizedBox(height: 8),
            TextFormField(
              controller: _priceSaleController,
              decoration: _inputDecoration(
                _currency == 'USD' ? 'USD' : 'RD\$',
                Icons.attach_money_rounded,
              ),
              keyboardType: TextInputType.number,
              inputFormatters: [
                FilteringTextInputFormatter.allow(RegExp(r'[\d.]')),
              ],
            ),
          ],

          if (showRentPrice) ...[
            const SizedBox(height: 24),
            _buildSectionTitle('Precio de Alquiler (Mensual)'),
            const SizedBox(height: 8),
            TextFormField(
              controller: _priceRentController,
              decoration: _inputDecoration(
                _currency == 'USD' ? 'USD/mes' : 'RD\$/mes',
                Icons.calendar_month_rounded,
              ),
              keyboardType: TextInputType.number,
              inputFormatters: [
                FilteringTextInputFormatter.allow(RegExp(r'[\d.]')),
              ],
            ),
          ],

          const SizedBox(height: 32),

          // Pricing tips
          Container(
            padding: const EdgeInsets.all(16),
            decoration: BoxDecoration(
              color: AppTheme.primaryColor.withOpacity(0.1),
              borderRadius: BorderRadius.circular(12),
            ),
            child: Row(
              children: [
                Icon(
                  Icons.lightbulb_outline_rounded,
                  color: AppTheme.primaryColor,
                ),
                const SizedBox(width: 12),
                Expanded(
                  child: Text(
                    'Consejo: Un precio competitivo atrae más interesados. Investiga propiedades similares en tu zona.',
                    style: TextStyle(
                      color: AppTheme.primaryColor,
                      fontSize: 13,
                    ),
                  ),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildDetailsStep() {
    return SingleChildScrollView(
      padding: const EdgeInsets.all(16),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          _buildSectionTitle('Características'),
          const SizedBox(height: 16),

          Row(
            children: [
              Expanded(
                child: _buildNumberField(
                  controller: _bedroomsController,
                  label: 'Habitaciones',
                  icon: Icons.bed_rounded,
                ),
              ),
              const SizedBox(width: 16),
              Expanded(
                child: _buildNumberField(
                  controller: _bathroomsController,
                  label: 'Baños',
                  icon: Icons.bathtub_rounded,
                  allowDecimal: true,
                ),
              ),
            ],
          ),

          const SizedBox(height: 16),

          Row(
            children: [
              Expanded(
                child: _buildNumberField(
                  controller: _parkingController,
                  label: 'Parqueos',
                  icon: Icons.directions_car_rounded,
                ),
              ),
              const SizedBox(width: 16),
              Expanded(
                child: _buildNumberField(
                  controller: _yearBuiltController,
                  label: 'Año',
                  icon: Icons.calendar_today_rounded,
                ),
              ),
            ],
          ),

          const SizedBox(height: 24),
          _buildSectionTitle('Áreas (m²)'),
          const SizedBox(height: 16),

          Row(
            children: [
              Expanded(
                child: _buildNumberField(
                  controller: _areaTotalController,
                  label: 'Área Total',
                  icon: Icons.square_foot_rounded,
                  allowDecimal: true,
                ),
              ),
              const SizedBox(width: 16),
              Expanded(
                child: _buildNumberField(
                  controller: _areaBuiltController,
                  label: 'Área Construida',
                  icon: Icons.home_rounded,
                  allowDecimal: true,
                ),
              ),
            ],
          ),

          const SizedBox(height: 24),
          _buildSectionTitle('Condición'),
          const SizedBox(height: 8),
          _buildDropdown(
            value: _condition,
            items: propertyConditions,
            onChanged: (value) => setState(() => _condition = value),
            hint: 'Seleccionar condición',
          ),

          const SizedBox(height: 24),
          _buildSectionTitle('Opciones'),
          const SizedBox(height: 8),

          _buildSwitchTile(
            title: 'Amueblado',
            subtitle: 'La propiedad incluye muebles',
            value: _furnished,
            onChanged: (value) => setState(() => _furnished = value),
            icon: Icons.chair_rounded,
          ),

          _buildSwitchTile(
            title: 'Mascotas Permitidas',
            subtitle: 'Se permiten mascotas en la propiedad',
            value: _petsAllowed,
            onChanged: (value) => setState(() => _petsAllowed = value),
            icon: Icons.pets_rounded,
          ),
        ],
      ),
    );
  }

  Widget _buildLocationStep() {
    return SingleChildScrollView(
      padding: const EdgeInsets.all(16),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          _buildSectionTitle('Provincia'),
          const SizedBox(height: 8),
          _buildProvinceDropdown(),

          const SizedBox(height: 24),

          _buildSectionTitle('Ciudad'),
          const SizedBox(height: 8),
          TextFormField(
            controller: _cityController,
            decoration: _inputDecoration(
              'Ej: Santo Domingo Este',
              Icons.location_city_rounded,
            ),
            textCapitalization: TextCapitalization.words,
          ),

          const SizedBox(height: 24),

          _buildSectionTitle('Sector (Opcional)'),
          const SizedBox(height: 8),
          TextFormField(
            controller: _sectorController,
            decoration: _inputDecoration(
              'Ej: Los Prados',
              Icons.map_rounded,
            ),
            textCapitalization: TextCapitalization.words,
          ),

          const SizedBox(height: 24),

          _buildSectionTitle('Dirección'),
          const SizedBox(height: 8),
          TextFormField(
            controller: _streetController,
            decoration: _inputDecoration(
              'Ej: Calle Principal #123',
              Icons.home_rounded,
            ),
            textCapitalization: TextCapitalization.sentences,
          ),

          const SizedBox(height: 32),

          // Location tip
          Container(
            padding: const EdgeInsets.all(16),
            decoration: BoxDecoration(
              color: Colors.orange.withOpacity(0.1),
              borderRadius: BorderRadius.circular(12),
            ),
            child: Row(
              children: [
                const Icon(
                  Icons.info_outline_rounded,
                  color: Colors.orange,
                ),
                const SizedBox(width: 12),
                Expanded(
                  child: Text(
                    'Por seguridad, la dirección exacta solo se mostrará a usuarios verificados.',
                    style: TextStyle(
                      color: Colors.orange.shade800,
                      fontSize: 13,
                    ),
                  ),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildImagesStep() {
    final state = ref.watch(propertyCreationProvider);

    return SingleChildScrollView(
      padding: const EdgeInsets.all(16),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          _buildSectionTitle('Fotos de la Propiedad'),
          const SizedBox(height: 8),
          Text(
            'Agrega fotos de tu propiedad para atraer más interesados. La primera foto será la imagen principal.',
            style: TextStyle(
              color: AppTheme.textSecondary,
              fontSize: 14,
            ),
          ),

          const SizedBox(height: 24),

          // Add image buttons
          Row(
            children: [
              Expanded(
                child: OutlinedButton.icon(
                  onPressed: _pickImages,
                  icon: const Icon(Icons.photo_library_rounded),
                  label: const Text('Galería'),
                  style: OutlinedButton.styleFrom(
                    padding: const EdgeInsets.symmetric(vertical: 16),
                  ),
                ),
              ),
              const SizedBox(width: 16),
              Expanded(
                child: OutlinedButton.icon(
                  onPressed: _takePhoto,
                  icon: const Icon(Icons.camera_alt_rounded),
                  label: const Text('Cámara'),
                  style: OutlinedButton.styleFrom(
                    padding: const EdgeInsets.symmetric(vertical: 16),
                  ),
                ),
              ),
            ],
          ),

          const SizedBox(height: 24),

          // Selected images grid
          if (_selectedImages.isEmpty)
            Container(
              height: 200,
              decoration: BoxDecoration(
                color: Colors.grey.shade100,
                borderRadius: BorderRadius.circular(12),
                border: Border.all(
                  color: Colors.grey.shade300,
                  style: BorderStyle.solid,
                ),
              ),
              child: Center(
                child: Column(
                  mainAxisAlignment: MainAxisAlignment.center,
                  children: [
                    Icon(
                      Icons.add_photo_alternate_rounded,
                      size: 48,
                      color: Colors.grey.shade400,
                    ),
                    const SizedBox(height: 8),
                    Text(
                      'No hay fotos seleccionadas',
                      style: TextStyle(
                        color: Colors.grey.shade600,
                      ),
                    ),
                  ],
                ),
              ),
            )
          else
            ReorderableListView.builder(
              shrinkWrap: true,
              physics: const NeverScrollableScrollPhysics(),
              itemCount: _selectedImages.length,
              onReorder: _reorderImages,
              itemBuilder: (context, index) {
                final image = _selectedImages[index];
                return Container(
                  key: ValueKey(image.path),
                  margin: const EdgeInsets.only(bottom: 12),
                  decoration: BoxDecoration(
                    borderRadius: BorderRadius.circular(12),
                    boxShadow: [
                      BoxShadow(
                        color: Colors.black.withOpacity(0.1),
                        blurRadius: 8,
                        offset: const Offset(0, 2),
                      ),
                    ],
                  ),
                  child: ClipRRect(
                    borderRadius: BorderRadius.circular(12),
                    child: Stack(
                      children: [
                        Image.file(
                          File(image.path),
                          width: double.infinity,
                          height: 180,
                          fit: BoxFit.cover,
                        ),

                        // Primary badge
                        if (index == 0)
                          Positioned(
                            top: 8,
                            left: 8,
                            child: Container(
                              padding: const EdgeInsets.symmetric(
                                horizontal: 12,
                                vertical: 6,
                              ),
                              decoration: BoxDecoration(
                                color: AppTheme.primaryColor,
                                borderRadius: BorderRadius.circular(20),
                              ),
                              child: const Text(
                                'Principal',
                                style: TextStyle(
                                  color: Colors.white,
                                  fontSize: 12,
                                  fontWeight: FontWeight.w600,
                                ),
                              ),
                            ),
                          ),

                        // Index badge
                        Positioned(
                          top: 8,
                          right: 48,
                          child: Container(
                            padding: const EdgeInsets.symmetric(
                              horizontal: 10,
                              vertical: 6,
                            ),
                            decoration: BoxDecoration(
                              color: Colors.black54,
                              borderRadius: BorderRadius.circular(20),
                            ),
                            child: Text(
                              '${index + 1}',
                              style: const TextStyle(
                                color: Colors.white,
                                fontSize: 12,
                                fontWeight: FontWeight.w600,
                              ),
                            ),
                          ),
                        ),

                        // Delete button
                        Positioned(
                          top: 8,
                          right: 8,
                          child: GestureDetector(
                            onTap: () => _removeImage(index),
                            child: Container(
                              padding: const EdgeInsets.all(8),
                              decoration: const BoxDecoration(
                                color: Colors.red,
                                shape: BoxShape.circle,
                              ),
                              child: const Icon(
                                Icons.close,
                                color: Colors.white,
                                size: 16,
                              ),
                            ),
                          ),
                        ),

                        // Drag handle
                        Positioned(
                          bottom: 8,
                          right: 8,
                          child: Container(
                            padding: const EdgeInsets.all(8),
                            decoration: BoxDecoration(
                              color: Colors.black54,
                              borderRadius: BorderRadius.circular(8),
                            ),
                            child: const Icon(
                              Icons.drag_handle_rounded,
                              color: Colors.white,
                              size: 20,
                            ),
                          ),
                        ),
                      ],
                    ),
                  ),
                );
              },
            ),

          if (_selectedImages.isNotEmpty) ...[
            const SizedBox(height: 16),
            Text(
              '${_selectedImages.length} foto(s) seleccionada(s). Arrastra para reordenar.',
              style: TextStyle(
                color: AppTheme.textSecondary,
                fontSize: 13,
              ),
              textAlign: TextAlign.center,
            ),
          ],

          // Upload progress
          if (state.isUploadingImages) ...[
            const SizedBox(height: 24),
            LinearProgressIndicator(
              value: state.uploadProgress,
              backgroundColor: Colors.grey.shade200,
            ),
            const SizedBox(height: 8),
            Text(
              'Subiendo imágenes... ${(state.uploadProgress * 100).toInt()}%',
              style: TextStyle(
                color: AppTheme.textSecondary,
                fontSize: 13,
              ),
              textAlign: TextAlign.center,
            ),
          ],
        ],
      ),
    );
  }

  Widget _buildNavigationButtons(PropertyCreationState state) {
    final isLastStep = _currentStep == _stepTitles.length - 1;
    final isLoading = state.isSubmitting || state.isUploadingImages;

    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: Colors.white,
        boxShadow: [
          BoxShadow(
            color: Colors.black.withOpacity(0.05),
            blurRadius: 10,
            offset: const Offset(0, -2),
          ),
        ],
      ),
      child: SafeArea(
        child: Row(
          children: [
            if (_currentStep > 0)
              Expanded(
                child: OutlinedButton(
                  onPressed: isLoading ? null : _previousStep,
                  style: OutlinedButton.styleFrom(
                    padding: const EdgeInsets.symmetric(vertical: 16),
                  ),
                  child: const Text('Anterior'),
                ),
              ),
            if (_currentStep > 0) const SizedBox(width: 16),
            Expanded(
              flex: _currentStep == 0 ? 1 : 1,
              child: ElevatedButton(
                onPressed: isLoading
                    ? null
                    : (isLastStep ? _submitProperty : _nextStep),
                style: ElevatedButton.styleFrom(
                  backgroundColor: AppTheme.primaryColor,
                  foregroundColor: Colors.white,
                  padding: const EdgeInsets.symmetric(vertical: 16),
                ),
                child: isLoading
                    ? const SizedBox(
                        height: 20,
                        width: 20,
                        child: CircularProgressIndicator(
                          strokeWidth: 2,
                          color: Colors.white,
                        ),
                      )
                    : Text(isLastStep ? 'Publicar' : 'Siguiente'),
              ),
            ),
          ],
        ),
      ),
    );
  }

  void _showExitConfirmation() {
    showDialog(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('¿Descartar cambios?'),
        content: const Text(
          'Si sales ahora, perderás toda la información ingresada.',
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context),
            child: const Text('Cancelar'),
          ),
          TextButton(
            onPressed: () {
              Navigator.pop(context);
              context.pop();
            },
            style: TextButton.styleFrom(
              foregroundColor: AppTheme.errorColor,
            ),
            child: const Text('Descartar'),
          ),
        ],
      ),
    );
  }

  // Helper widgets
  Widget _buildSectionTitle(String title) {
    return Text(
      title,
      style: const TextStyle(
        fontSize: 16,
        fontWeight: FontWeight.w600,
        color: AppTheme.textPrimary,
      ),
    );
  }

  InputDecoration _inputDecoration(String hint, IconData icon) {
    return InputDecoration(
      hintText: hint,
      prefixIcon: Icon(icon, color: AppTheme.textSecondary),
      filled: true,
      fillColor: Colors.grey.shade50,
      border: OutlineInputBorder(
        borderRadius: BorderRadius.circular(12),
        borderSide: BorderSide(color: Colors.grey.shade300),
      ),
      enabledBorder: OutlineInputBorder(
        borderRadius: BorderRadius.circular(12),
        borderSide: BorderSide(color: Colors.grey.shade300),
      ),
      focusedBorder: OutlineInputBorder(
        borderRadius: BorderRadius.circular(12),
        borderSide: const BorderSide(color: AppTheme.primaryColor, width: 2),
      ),
    );
  }

  Widget _buildDropdown({
    required String? value,
    required List<Map<String, String>> items,
    required ValueChanged<String?> onChanged,
    String? hint,
  }) {
    return Container(
      decoration: BoxDecoration(
        color: Colors.grey.shade50,
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: Colors.grey.shade300),
      ),
      padding: const EdgeInsets.symmetric(horizontal: 16),
      child: DropdownButtonHideUnderline(
        child: DropdownButton<String>(
          value: value,
          isExpanded: true,
          hint: hint != null ? Text(hint) : null,
          items: items.map((item) {
            return DropdownMenuItem<String>(
              value: item['value'],
              child: Text(item['label']!),
            );
          }).toList(),
          onChanged: onChanged,
        ),
      ),
    );
  }

  Widget _buildProvinceDropdown() {
    return Container(
      decoration: BoxDecoration(
        color: Colors.grey.shade50,
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: Colors.grey.shade300),
      ),
      padding: const EdgeInsets.symmetric(horizontal: 16),
      child: DropdownButtonHideUnderline(
        child: DropdownButton<String>(
          value: _province,
          isExpanded: true,
          items: dominicanProvinces.map((province) {
            return DropdownMenuItem<String>(
              value: province,
              child: Text(province),
            );
          }).toList(),
          onChanged: (value) => setState(() => _province = value!),
        ),
      ),
    );
  }

  Widget _buildListingTypeSelector() {
    return Row(
      children: listingTypes.map((type) {
        final isSelected = _listingType == type['value'];
        return Expanded(
          child: Padding(
            padding: EdgeInsets.only(
              right: type == listingTypes.last ? 0 : 8,
            ),
            child: GestureDetector(
              onTap: () => setState(() => _listingType = type['value']!),
              child: Container(
                padding: const EdgeInsets.symmetric(vertical: 16),
                decoration: BoxDecoration(
                  color: isSelected
                      ? AppTheme.primaryColor.withOpacity(0.1)
                      : Colors.grey.shade50,
                  borderRadius: BorderRadius.circular(12),
                  border: Border.all(
                    color: isSelected
                        ? AppTheme.primaryColor
                        : Colors.grey.shade300,
                    width: isSelected ? 2 : 1,
                  ),
                ),
                child: Text(
                  type['label']!,
                  textAlign: TextAlign.center,
                  style: TextStyle(
                    color: isSelected
                        ? AppTheme.primaryColor
                        : AppTheme.textPrimary,
                    fontWeight: isSelected ? FontWeight.w600 : FontWeight.normal,
                    fontSize: 13,
                  ),
                ),
              ),
            ),
          ),
        );
      }).toList(),
    );
  }

  Widget _buildCurrencySelector() {
    return Row(
      children: [
        Expanded(
          child: GestureDetector(
            onTap: () => setState(() => _currency = 'DOP'),
            child: Container(
              padding: const EdgeInsets.symmetric(vertical: 16),
              decoration: BoxDecoration(
                color: _currency == 'DOP'
                    ? AppTheme.primaryColor.withOpacity(0.1)
                    : Colors.grey.shade50,
                borderRadius: BorderRadius.circular(12),
                border: Border.all(
                  color: _currency == 'DOP'
                      ? AppTheme.primaryColor
                      : Colors.grey.shade300,
                  width: _currency == 'DOP' ? 2 : 1,
                ),
              ),
              child: Text(
                'RD\$ (Pesos)',
                textAlign: TextAlign.center,
                style: TextStyle(
                  color: _currency == 'DOP'
                      ? AppTheme.primaryColor
                      : AppTheme.textPrimary,
                  fontWeight:
                      _currency == 'DOP' ? FontWeight.w600 : FontWeight.normal,
                ),
              ),
            ),
          ),
        ),
        const SizedBox(width: 16),
        Expanded(
          child: GestureDetector(
            onTap: () => setState(() => _currency = 'USD'),
            child: Container(
              padding: const EdgeInsets.symmetric(vertical: 16),
              decoration: BoxDecoration(
                color: _currency == 'USD'
                    ? AppTheme.primaryColor.withOpacity(0.1)
                    : Colors.grey.shade50,
                borderRadius: BorderRadius.circular(12),
                border: Border.all(
                  color: _currency == 'USD'
                      ? AppTheme.primaryColor
                      : Colors.grey.shade300,
                  width: _currency == 'USD' ? 2 : 1,
                ),
              ),
              child: Text(
                'USD (Dólares)',
                textAlign: TextAlign.center,
                style: TextStyle(
                  color: _currency == 'USD'
                      ? AppTheme.primaryColor
                      : AppTheme.textPrimary,
                  fontWeight:
                      _currency == 'USD' ? FontWeight.w600 : FontWeight.normal,
                ),
              ),
            ),
          ),
        ),
      ],
    );
  }

  Widget _buildNumberField({
    required TextEditingController controller,
    required String label,
    required IconData icon,
    bool allowDecimal = false,
  }) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          label,
          style: TextStyle(
            fontSize: 13,
            color: AppTheme.textSecondary,
          ),
        ),
        const SizedBox(height: 8),
        TextFormField(
          controller: controller,
          decoration: InputDecoration(
            prefixIcon: Icon(icon, color: AppTheme.textSecondary),
            filled: true,
            fillColor: Colors.grey.shade50,
            border: OutlineInputBorder(
              borderRadius: BorderRadius.circular(12),
              borderSide: BorderSide(color: Colors.grey.shade300),
            ),
            enabledBorder: OutlineInputBorder(
              borderRadius: BorderRadius.circular(12),
              borderSide: BorderSide(color: Colors.grey.shade300),
            ),
            focusedBorder: OutlineInputBorder(
              borderRadius: BorderRadius.circular(12),
              borderSide:
                  const BorderSide(color: AppTheme.primaryColor, width: 2),
            ),
            contentPadding: const EdgeInsets.symmetric(
              horizontal: 16,
              vertical: 14,
            ),
          ),
          keyboardType: TextInputType.numberWithOptions(decimal: allowDecimal),
          inputFormatters: [
            if (allowDecimal)
              FilteringTextInputFormatter.allow(RegExp(r'[\d.]'))
            else
              FilteringTextInputFormatter.digitsOnly,
          ],
        ),
      ],
    );
  }

  Widget _buildSwitchTile({
    required String title,
    required String subtitle,
    required bool value,
    required ValueChanged<bool> onChanged,
    required IconData icon,
  }) {
    return Container(
      margin: const EdgeInsets.only(bottom: 12),
      decoration: BoxDecoration(
        color: Colors.grey.shade50,
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: Colors.grey.shade200),
      ),
      child: SwitchListTile(
        value: value,
        onChanged: onChanged,
        title: Row(
          children: [
            Icon(icon, color: AppTheme.textSecondary, size: 20),
            const SizedBox(width: 12),
            Text(
              title,
              style: const TextStyle(
                fontWeight: FontWeight.w500,
                fontSize: 15,
              ),
            ),
          ],
        ),
        subtitle: Padding(
          padding: const EdgeInsets.only(left: 32),
          child: Text(
            subtitle,
            style: TextStyle(
              fontSize: 13,
              color: AppTheme.textSecondary,
            ),
          ),
        ),
        activeColor: AppTheme.primaryColor,
        contentPadding: const EdgeInsets.symmetric(horizontal: 16, vertical: 4),
      ),
    );
  }
}
