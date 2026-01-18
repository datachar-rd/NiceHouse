import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:intl/intl.dart';

import '../../../app/theme.dart';
import '../../../core/constants/app_constants.dart';
import '../../providers/portfolio_provider.dart';

class EditPortfolioPropertyScreen extends ConsumerStatefulWidget {
  final String propertyId;

  const EditPortfolioPropertyScreen({
    super.key,
    required this.propertyId,
  });

  @override
  ConsumerState<EditPortfolioPropertyScreen> createState() =>
      _EditPortfolioPropertyScreenState();
}

class _EditPortfolioPropertyScreenState
    extends ConsumerState<EditPortfolioPropertyScreen> {
  final _formKey = GlobalKey<FormState>();
  bool _isSubmitting = false;
  bool _loading = true;
  String? _loadError;

  // Section expansion states
  bool _basicInfoExpanded = true;
  bool _locationExpanded = false;
  bool _purchaseExpanded = false;
  bool _characteristicsExpanded = false;
  bool _rentalExpanded = false;
  bool _expensesExpanded = false;
  bool _valuationExpanded = false;

  // Form controllers
  final _nameController = TextEditingController();
  String _propertyType = 'apartamento';
  String _purpose = 'investment';

  // Location
  String? _province;
  final _cityController = TextEditingController();
  final _sectorController = TextEditingController();
  final _addressController = TextEditingController();

  // Purchase details
  final _purchasePriceController = TextEditingController();
  String _purchaseCurrency = 'USD';
  DateTime? _purchaseDate;
  final _closingCostsController = TextEditingController();

  // Characteristics
  final _areaController = TextEditingController();
  final _bedroomsController = TextEditingController();
  final _bathroomsController = TextEditingController();
  final _parkingController = TextEditingController();
  final _yearBuiltController = TextEditingController();

  // Rental info
  bool _isRented = false;
  final _monthlyRentController = TextEditingController();
  String _rentCurrency = 'USD';
  final _occupancyRateController = TextEditingController();

  // Operating expenses
  final _monthlyExpensesController = TextEditingController();
  final _propertyTaxController = TextEditingController();
  final _insuranceController = TextEditingController();
  final _hoaController = TextEditingController();

  // Valuation
  final _currentValueController = TextEditingController();
  final _notesController = TextEditingController();

  @override
  void initState() {
    super.initState();
    _loadProperty();
  }

  Future<void> _loadProperty() async {
    setState(() {
      _loading = true;
      _loadError = null;
    });

    final property = await ref
        .read(portfolioProvider.notifier)
        .getProperty(widget.propertyId);

    if (!mounted) return;

    if (property == null) {
      setState(() {
        _loading = false;
        _loadError = 'Error al cargar la propiedad';
      });
      return;
    }

    // Populate form with existing data
    _nameController.text = property['name'] ?? '';
    _propertyType = property['property_type'] ?? 'apartamento';
    _purpose = property['purpose'] ?? 'investment';

    _province = property['province'];
    _cityController.text = property['city'] ?? '';
    _sectorController.text = property['sector'] ?? '';
    _addressController.text = property['address'] ?? '';

    final purchasePrice = property['purchase_price'];
    if (purchasePrice != null) {
      _purchasePriceController.text = _formatNumber(purchasePrice);
    }
    _purchaseCurrency = property['purchase_currency'] ?? 'USD';
    if (property['purchase_date'] != null) {
      _purchaseDate = DateTime.tryParse(property['purchase_date'].toString());
    }
    final closingCosts = property['closing_costs'];
    if (closingCosts != null && closingCosts != 0) {
      _closingCostsController.text = _formatNumber(closingCosts);
    }

    final area = property['area_m2'];
    if (area != null) {
      _areaController.text = _formatNumber(area);
    }
    if (property['bedrooms'] != null) {
      _bedroomsController.text = property['bedrooms'].toString();
    }
    final bathrooms = property['bathrooms'];
    if (bathrooms != null) {
      _bathroomsController.text = _formatNumber(bathrooms);
    }
    if (property['parking_spots'] != null) {
      _parkingController.text = property['parking_spots'].toString();
    }
    if (property['year_built'] != null) {
      _yearBuiltController.text = property['year_built'].toString();
    }

    _isRented = property['is_rented'] == true;
    final monthlyRent = property['monthly_rent'];
    if (monthlyRent != null) {
      _monthlyRentController.text = _formatNumber(monthlyRent);
    }
    _rentCurrency = property['rent_currency'] ?? 'USD';
    final occupancy = property['occupancy_rate'];
    if (occupancy != null) {
      _occupancyRateController.text = _formatNumber(occupancy);
    }

    final monthlyExpenses = property['monthly_expenses'];
    if (monthlyExpenses != null && monthlyExpenses != 0) {
      _monthlyExpensesController.text = _formatNumber(monthlyExpenses);
    }
    final propertyTax = property['property_tax_annual'];
    if (propertyTax != null && propertyTax != 0) {
      _propertyTaxController.text = _formatNumber(propertyTax);
    }
    final insurance = property['insurance_annual'];
    if (insurance != null && insurance != 0) {
      _insuranceController.text = _formatNumber(insurance);
    }
    final hoa = property['hoa_monthly'];
    if (hoa != null && hoa != 0) {
      _hoaController.text = _formatNumber(hoa);
    }

    final currentValue = property['current_estimated_value'];
    if (currentValue != null) {
      _currentValueController.text = _formatNumber(currentValue);
    }
    _notesController.text = property['notes'] ?? '';

    setState(() => _loading = false);
  }

  String _formatNumber(dynamic value) {
    if (value == null) return '';
    if (value is int) return value.toString();
    if (value is double) {
      if (value == value.truncateToDouble()) {
        return value.toInt().toString();
      }
      return value.toString();
    }
    return value.toString();
  }

  @override
  void dispose() {
    _nameController.dispose();
    _cityController.dispose();
    _sectorController.dispose();
    _addressController.dispose();
    _purchasePriceController.dispose();
    _closingCostsController.dispose();
    _areaController.dispose();
    _bedroomsController.dispose();
    _bathroomsController.dispose();
    _parkingController.dispose();
    _yearBuiltController.dispose();
    _monthlyRentController.dispose();
    _occupancyRateController.dispose();
    _monthlyExpensesController.dispose();
    _propertyTaxController.dispose();
    _insuranceController.dispose();
    _hoaController.dispose();
    _currentValueController.dispose();
    _notesController.dispose();
    super.dispose();
  }

  Future<void> _submit() async {
    if (!_formKey.currentState!.validate()) return;

    setState(() => _isSubmitting = true);

    final data = {
      'name': _nameController.text.trim(),
      'property_type': _propertyType,
      'purpose': _purpose,
      if (_province != null) 'province': _province,
      if (_cityController.text.isNotEmpty) 'city': _cityController.text.trim(),
      if (_sectorController.text.isNotEmpty)
        'sector': _sectorController.text.trim(),
      if (_addressController.text.isNotEmpty)
        'address': _addressController.text.trim(),
      if (_purchasePriceController.text.isNotEmpty)
        'purchase_price': double.tryParse(_purchasePriceController.text),
      'purchase_currency': _purchaseCurrency,
      if (_purchaseDate != null)
        'purchase_date': DateFormat('yyyy-MM-dd').format(_purchaseDate!),
      if (_closingCostsController.text.isNotEmpty)
        'closing_costs': double.tryParse(_closingCostsController.text),
      if (_areaController.text.isNotEmpty)
        'area_m2': double.tryParse(_areaController.text),
      if (_bedroomsController.text.isNotEmpty)
        'bedrooms': int.tryParse(_bedroomsController.text),
      if (_bathroomsController.text.isNotEmpty)
        'bathrooms': double.tryParse(_bathroomsController.text),
      if (_parkingController.text.isNotEmpty)
        'parking_spots': int.tryParse(_parkingController.text),
      if (_yearBuiltController.text.isNotEmpty)
        'year_built': int.tryParse(_yearBuiltController.text),
      'is_rented': _isRented,
      if (_isRented && _monthlyRentController.text.isNotEmpty)
        'monthly_rent': double.tryParse(_monthlyRentController.text),
      if (_isRented) 'rent_currency': _rentCurrency,
      if (_isRented && _occupancyRateController.text.isNotEmpty)
        'occupancy_rate': double.tryParse(_occupancyRateController.text),
      if (_monthlyExpensesController.text.isNotEmpty)
        'monthly_expenses': double.tryParse(_monthlyExpensesController.text),
      if (_propertyTaxController.text.isNotEmpty)
        'property_tax_annual': double.tryParse(_propertyTaxController.text),
      if (_insuranceController.text.isNotEmpty)
        'insurance_annual': double.tryParse(_insuranceController.text),
      if (_hoaController.text.isNotEmpty)
        'hoa_monthly': double.tryParse(_hoaController.text),
      if (_currentValueController.text.isNotEmpty)
        'current_estimated_value':
            double.tryParse(_currentValueController.text),
      if (_notesController.text.isNotEmpty) 'notes': _notesController.text,
    };

    final success = await ref
        .read(portfolioProvider.notifier)
        .updateProperty(widget.propertyId, data);

    setState(() => _isSubmitting = false);

    if (success && mounted) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('Propiedad actualizada exitosamente'),
          backgroundColor: Colors.green,
        ),
      );
      context.pop();
    } else if (mounted) {
      final error = ref.read(portfolioProvider).error;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(error ?? 'Error al actualizar la propiedad'),
          backgroundColor: Colors.red,
        ),
      );
    }
  }

  @override
  Widget build(BuildContext context) {
    if (_loading) {
      return Scaffold(
        appBar: AppBar(
          title: const Text('Editar Propiedad'),
          backgroundColor: AppTheme.primaryColor,
          foregroundColor: Colors.white,
        ),
        body: const Center(
          child: CircularProgressIndicator(),
        ),
      );
    }

    if (_loadError != null) {
      return Scaffold(
        appBar: AppBar(
          title: const Text('Editar Propiedad'),
          backgroundColor: AppTheme.primaryColor,
          foregroundColor: Colors.white,
        ),
        body: Center(
          child: Column(
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              const Icon(Icons.error_outline, size: 64, color: Colors.red),
              const SizedBox(height: 16),
              Text(_loadError!),
              const SizedBox(height: 24),
              ElevatedButton(
                onPressed: _loadProperty,
                child: const Text('Reintentar'),
              ),
            ],
          ),
        ),
      );
    }

    return Scaffold(
      appBar: AppBar(
        title: const Text('Editar Propiedad'),
        backgroundColor: AppTheme.primaryColor,
        foregroundColor: Colors.white,
        leading: IconButton(
          icon: const Icon(Icons.close),
          onPressed: () => context.pop(),
        ),
      ),
      body: Form(
        key: _formKey,
        child: ListView(
          padding: const EdgeInsets.all(16),
          children: [
            // Basic Info Section
            _buildSection(
              title: 'Información Básica',
              icon: Icons.info_outline,
              isExpanded: _basicInfoExpanded,
              onToggle: () =>
                  setState(() => _basicInfoExpanded = !_basicInfoExpanded),
              children: [
                _buildTextField(
                  controller: _nameController,
                  label: 'Nombre de la Propiedad',
                  hint: 'Ej: Apartamento en Piantini',
                  required: true,
                ),
                const SizedBox(height: 16),
                _buildDropdown(
                  label: 'Tipo de Propiedad',
                  value: _propertyType,
                  items: AppConstants.propertyTypes,
                  onChanged: (v) => setState(() => _propertyType = v!),
                ),
                const SizedBox(height: 16),
                _buildDropdown(
                  label: 'Propósito',
                  value: _purpose,
                  items: const [
                    {'value': 'investment', 'label': 'Inversión'},
                    {'value': 'vacation', 'label': 'Vacaciones'},
                    {'value': 'primary_residence', 'label': 'Residencia Principal'},
                  ],
                  onChanged: (v) => setState(() => _purpose = v!),
                ),
              ],
            ),

            // Location Section
            _buildSection(
              title: 'Ubicación',
              icon: Icons.location_on_outlined,
              isExpanded: _locationExpanded,
              onToggle: () =>
                  setState(() => _locationExpanded = !_locationExpanded),
              children: [
                _buildDropdown(
                  label: 'Provincia',
                  value: _province,
                  items: AppConstants.dominicanProvinces
                      .map((p) => {'value': p, 'label': p})
                      .toList(),
                  onChanged: (v) => setState(() => _province = v),
                  required: false,
                ),
                const SizedBox(height: 16),
                _buildTextField(
                  controller: _cityController,
                  label: 'Ciudad',
                  hint: 'Ej: Santo Domingo',
                ),
                const SizedBox(height: 16),
                _buildTextField(
                  controller: _sectorController,
                  label: 'Sector',
                  hint: 'Ej: Piantini',
                ),
                const SizedBox(height: 16),
                _buildTextField(
                  controller: _addressController,
                  label: 'Dirección',
                  hint: 'Ej: Calle Principal #123',
                ),
              ],
            ),

            // Purchase Details Section
            _buildSection(
              title: 'Detalles de Compra',
              icon: Icons.attach_money,
              isExpanded: _purchaseExpanded,
              onToggle: () =>
                  setState(() => _purchaseExpanded = !_purchaseExpanded),
              children: [
                Row(
                  children: [
                    Expanded(
                      flex: 2,
                      child: _buildTextField(
                        controller: _purchasePriceController,
                        label: 'Precio de Compra',
                        hint: '0.00',
                        keyboardType: TextInputType.number,
                      ),
                    ),
                    const SizedBox(width: 12),
                    Expanded(
                      child: _buildDropdown(
                        label: 'Moneda',
                        value: _purchaseCurrency,
                        items: const [
                          {'value': 'USD', 'label': 'USD'},
                          {'value': 'DOP', 'label': 'DOP'},
                        ],
                        onChanged: (v) =>
                            setState(() => _purchaseCurrency = v!),
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 16),
                _buildDatePicker(
                  label: 'Fecha de Compra',
                  value: _purchaseDate,
                  onChanged: (d) => setState(() => _purchaseDate = d),
                ),
                const SizedBox(height: 16),
                _buildTextField(
                  controller: _closingCostsController,
                  label: 'Costos de Cierre',
                  hint: '0.00',
                  keyboardType: TextInputType.number,
                ),
              ],
            ),

            // Characteristics Section
            _buildSection(
              title: 'Características',
              icon: Icons.home_outlined,
              isExpanded: _characteristicsExpanded,
              onToggle: () => setState(
                  () => _characteristicsExpanded = !_characteristicsExpanded),
              children: [
                _buildTextField(
                  controller: _areaController,
                  label: 'Área (m²)',
                  hint: '0',
                  keyboardType: TextInputType.number,
                ),
                const SizedBox(height: 16),
                Row(
                  children: [
                    Expanded(
                      child: _buildTextField(
                        controller: _bedroomsController,
                        label: 'Habitaciones',
                        hint: '0',
                        keyboardType: TextInputType.number,
                      ),
                    ),
                    const SizedBox(width: 12),
                    Expanded(
                      child: _buildTextField(
                        controller: _bathroomsController,
                        label: 'Baños',
                        hint: '0',
                        keyboardType: TextInputType.number,
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 16),
                Row(
                  children: [
                    Expanded(
                      child: _buildTextField(
                        controller: _parkingController,
                        label: 'Parqueos',
                        hint: '0',
                        keyboardType: TextInputType.number,
                      ),
                    ),
                    const SizedBox(width: 12),
                    Expanded(
                      child: _buildTextField(
                        controller: _yearBuiltController,
                        label: 'Año de Construcción',
                        hint: '2020',
                        keyboardType: TextInputType.number,
                      ),
                    ),
                  ],
                ),
              ],
            ),

            // Rental Info Section
            _buildSection(
              title: 'Información de Alquiler',
              icon: Icons.key_outlined,
              isExpanded: _rentalExpanded,
              onToggle: () =>
                  setState(() => _rentalExpanded = !_rentalExpanded),
              children: [
                SwitchListTile(
                  title: const Text('¿Está Alquilada?'),
                  value: _isRented,
                  onChanged: (v) => setState(() => _isRented = v),
                  activeColor: AppTheme.primaryColor,
                  contentPadding: EdgeInsets.zero,
                ),
                if (_isRented) ...[
                  const SizedBox(height: 16),
                  Row(
                    children: [
                      Expanded(
                        flex: 2,
                        child: _buildTextField(
                          controller: _monthlyRentController,
                          label: 'Renta Mensual',
                          hint: '0.00',
                          keyboardType: TextInputType.number,
                        ),
                      ),
                      const SizedBox(width: 12),
                      Expanded(
                        child: _buildDropdown(
                          label: 'Moneda',
                          value: _rentCurrency,
                          items: const [
                            {'value': 'USD', 'label': 'USD'},
                            {'value': 'DOP', 'label': 'DOP'},
                          ],
                          onChanged: (v) => setState(() => _rentCurrency = v!),
                        ),
                      ),
                    ],
                  ),
                  const SizedBox(height: 16),
                  _buildTextField(
                    controller: _occupancyRateController,
                    label: 'Tasa de Ocupación (%)',
                    hint: '100',
                    keyboardType: TextInputType.number,
                  ),
                ],
              ],
            ),

            // Operating Expenses Section
            _buildSection(
              title: 'Gastos Operativos',
              icon: Icons.receipt_long_outlined,
              isExpanded: _expensesExpanded,
              onToggle: () =>
                  setState(() => _expensesExpanded = !_expensesExpanded),
              children: [
                _buildTextField(
                  controller: _monthlyExpensesController,
                  label: 'Gastos Mensuales',
                  hint: '0.00',
                  keyboardType: TextInputType.number,
                ),
                const SizedBox(height: 16),
                _buildTextField(
                  controller: _hoaController,
                  label: 'Mantenimiento/HOA Mensual',
                  hint: '0.00',
                  keyboardType: TextInputType.number,
                ),
                const SizedBox(height: 16),
                _buildTextField(
                  controller: _propertyTaxController,
                  label: 'Impuesto Anual',
                  hint: '0.00',
                  keyboardType: TextInputType.number,
                ),
                const SizedBox(height: 16),
                _buildTextField(
                  controller: _insuranceController,
                  label: 'Seguro Anual',
                  hint: '0.00',
                  keyboardType: TextInputType.number,
                ),
              ],
            ),

            // Valuation Section
            _buildSection(
              title: 'Valoración',
              icon: Icons.trending_up,
              isExpanded: _valuationExpanded,
              onToggle: () =>
                  setState(() => _valuationExpanded = !_valuationExpanded),
              children: [
                _buildTextField(
                  controller: _currentValueController,
                  label: 'Valor Estimado Actual',
                  hint: '0.00',
                  keyboardType: TextInputType.number,
                ),
                const SizedBox(height: 16),
                _buildTextField(
                  controller: _notesController,
                  label: 'Notas',
                  hint: 'Notas adicionales sobre la propiedad...',
                  maxLines: 3,
                ),
              ],
            ),

            const SizedBox(height: 24),

            // Submit Button
            SizedBox(
              width: double.infinity,
              height: 54,
              child: ElevatedButton(
                onPressed: _isSubmitting ? null : _submit,
                style: ElevatedButton.styleFrom(
                  backgroundColor: AppTheme.primaryColor,
                  foregroundColor: Colors.white,
                  shape: RoundedRectangleBorder(
                    borderRadius: BorderRadius.circular(12),
                  ),
                ),
                child: _isSubmitting
                    ? const SizedBox(
                        width: 24,
                        height: 24,
                        child: CircularProgressIndicator(
                          strokeWidth: 2,
                          color: Colors.white,
                        ),
                      )
                    : const Text(
                        'Guardar Cambios',
                        style: TextStyle(
                          fontSize: 16,
                          fontWeight: FontWeight.bold,
                        ),
                      ),
              ),
            ),

            const SizedBox(height: 32),
          ],
        ),
      ),
    );
  }

  Widget _buildSection({
    required String title,
    required IconData icon,
    required bool isExpanded,
    required VoidCallback onToggle,
    required List<Widget> children,
  }) {
    return Container(
      margin: const EdgeInsets.only(bottom: 16),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(12),
        boxShadow: [
          BoxShadow(
            color: Colors.black.withOpacity(0.05),
            blurRadius: 10,
            offset: const Offset(0, 2),
          ),
        ],
      ),
      child: Column(
        children: [
          InkWell(
            onTap: onToggle,
            borderRadius: BorderRadius.circular(12),
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: Row(
                children: [
                  Container(
                    padding: const EdgeInsets.all(8),
                    decoration: BoxDecoration(
                      color: AppTheme.primaryColor.withOpacity(0.1),
                      borderRadius: BorderRadius.circular(8),
                    ),
                    child: Icon(
                      icon,
                      color: AppTheme.primaryColor,
                      size: 20,
                    ),
                  ),
                  const SizedBox(width: 12),
                  Expanded(
                    child: Text(
                      title,
                      style: const TextStyle(
                        fontSize: 16,
                        fontWeight: FontWeight.w600,
                      ),
                    ),
                  ),
                  Icon(
                    isExpanded
                        ? Icons.keyboard_arrow_up
                        : Icons.keyboard_arrow_down,
                    color: Colors.grey,
                  ),
                ],
              ),
            ),
          ),
          AnimatedCrossFade(
            firstChild: const SizedBox.shrink(),
            secondChild: Padding(
              padding: const EdgeInsets.fromLTRB(16, 0, 16, 16),
              child: Column(children: children),
            ),
            crossFadeState: isExpanded
                ? CrossFadeState.showSecond
                : CrossFadeState.showFirst,
            duration: const Duration(milliseconds: 200),
          ),
        ],
      ),
    );
  }

  Widget _buildTextField({
    required TextEditingController controller,
    required String label,
    String? hint,
    bool required = false,
    TextInputType keyboardType = TextInputType.text,
    int maxLines = 1,
  }) {
    return TextFormField(
      controller: controller,
      keyboardType: keyboardType,
      maxLines: maxLines,
      style: const TextStyle(color: Colors.black, fontSize: 16),
      decoration: InputDecoration(
        labelText: label,
        hintText: hint,
        hintStyle: TextStyle(color: Colors.grey[400]),
        labelStyle: const TextStyle(color: Colors.grey),
        border: OutlineInputBorder(
          borderRadius: BorderRadius.circular(10),
          borderSide: BorderSide(color: Colors.grey[300]!),
        ),
        enabledBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(10),
          borderSide: BorderSide(color: Colors.grey[300]!),
        ),
        focusedBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(10),
          borderSide: const BorderSide(color: AppTheme.primaryColor, width: 2),
        ),
        filled: true,
        fillColor: Colors.grey[50],
        contentPadding: const EdgeInsets.symmetric(
          horizontal: 16,
          vertical: 14,
        ),
      ),
      validator: required
          ? (value) {
              if (value == null || value.trim().isEmpty) {
                return 'Este campo es requerido';
              }
              return null;
            }
          : null,
    );
  }

  Widget _buildDropdown({
    required String label,
    required String? value,
    required List<Map<String, dynamic>> items,
    required ValueChanged<String?> onChanged,
    bool required = false,
  }) {
    return DropdownButtonFormField<String>(
      value: value,
      decoration: InputDecoration(
        labelText: label,
        labelStyle: const TextStyle(color: Colors.grey),
        border: OutlineInputBorder(
          borderRadius: BorderRadius.circular(10),
          borderSide: BorderSide(color: Colors.grey[300]!),
        ),
        enabledBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(10),
          borderSide: BorderSide(color: Colors.grey[300]!),
        ),
        focusedBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(10),
          borderSide: const BorderSide(color: AppTheme.primaryColor, width: 2),
        ),
        filled: true,
        fillColor: Colors.grey[50],
        contentPadding: const EdgeInsets.symmetric(
          horizontal: 16,
          vertical: 14,
        ),
      ),
      style: const TextStyle(color: Colors.black, fontSize: 16),
      dropdownColor: Colors.white,
      items: items
          .map((item) => DropdownMenuItem(
                value: item['value'] as String,
                child: Text(
                  item['label'] as String,
                  style: const TextStyle(color: Colors.black),
                ),
              ))
          .toList(),
      onChanged: onChanged,
      validator: required
          ? (value) {
              if (value == null || value.isEmpty) {
                return 'Este campo es requerido';
              }
              return null;
            }
          : null,
    );
  }

  Widget _buildDatePicker({
    required String label,
    required DateTime? value,
    required ValueChanged<DateTime?> onChanged,
  }) {
    return InkWell(
      onTap: () async {
        final picked = await showDatePicker(
          context: context,
          initialDate: value ?? DateTime.now(),
          firstDate: DateTime(1900),
          lastDate: DateTime.now(),
          builder: (context, child) {
            return Theme(
              data: Theme.of(context).copyWith(
                colorScheme: const ColorScheme.light(
                  primary: AppTheme.primaryColor,
                ),
              ),
              child: child!,
            );
          },
        );
        if (picked != null) {
          onChanged(picked);
        }
      },
      child: InputDecorator(
        decoration: InputDecoration(
          labelText: label,
          labelStyle: const TextStyle(color: Colors.grey),
          border: OutlineInputBorder(
            borderRadius: BorderRadius.circular(10),
            borderSide: BorderSide(color: Colors.grey[300]!),
          ),
          enabledBorder: OutlineInputBorder(
            borderRadius: BorderRadius.circular(10),
            borderSide: BorderSide(color: Colors.grey[300]!),
          ),
          filled: true,
          fillColor: Colors.grey[50],
          contentPadding: const EdgeInsets.symmetric(
            horizontal: 16,
            vertical: 14,
          ),
          suffixIcon: const Icon(Icons.calendar_today, color: Colors.grey),
        ),
        child: Text(
          value != null
              ? DateFormat('dd/MM/yyyy').format(value)
              : 'Seleccionar fecha',
          style: TextStyle(
            color: value != null ? Colors.black : Colors.grey[400],
            fontSize: 16,
          ),
        ),
      ),
    );
  }
}
