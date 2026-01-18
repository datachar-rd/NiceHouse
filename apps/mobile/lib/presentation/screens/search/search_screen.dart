import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../app/theme.dart';
import '../../../core/constants/app_constants.dart';

class SearchScreen extends ConsumerStatefulWidget {
  const SearchScreen({super.key});

  @override
  ConsumerState<SearchScreen> createState() => _SearchScreenState();
}

class _SearchScreenState extends ConsumerState<SearchScreen> {
  final TextEditingController _searchController = TextEditingController();
  
  // Filter state
  String _transactionType = 'venta'; // 'venta' or 'alquiler'
  String? _selectedProvince;
  String? _selectedPropertyType;
  int? _selectedPriceRangeIndex;

  @override
  void dispose() {
    _searchController.dispose();
    super.dispose();
  }

  List<Map<String, dynamic>> get _currentPriceRanges {
    return _transactionType == 'venta' 
        ? AppConstants.salePriceRanges 
        : AppConstants.rentPriceRanges;
  }

  void _performSearch() {
    final params = <String, String>{};

    if (_searchController.text.isNotEmpty) {
      params['q'] = _searchController.text;
    }
    if (_selectedProvince != null) {
      params['location'] = _selectedProvince!;
    }
    if (_selectedPropertyType != null) {
      params['type'] = _selectedPropertyType!;
    }
    params['transaction'] = _transactionType;
    
    if (_selectedPriceRangeIndex != null) {
      final range = _currentPriceRanges[_selectedPriceRangeIndex!];
      if (range['min'] != null && range['min'] > 0) {
        params['min_price'] = range['min'].toString();
      }
      if (range['max'] != null) {
        params['max_price'] = range['max'].toString();
      }
    }

    // Navigate to filtered properties screen
    final queryString = params.entries
        .map((e) => '${e.key}=${Uri.encodeComponent(e.value)}')
        .join('&');
    
    context.push('/properties${queryString.isNotEmpty ? '?$queryString' : ''}');
  }

  void _clearFilters() {
    setState(() {
      _searchController.clear();
      _selectedProvince = null;
      _selectedPropertyType = null;
      _selectedPriceRangeIndex = null;
    });
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: AppTheme.backgroundColor,
      appBar: AppBar(
        title: const Text('Buscar Propiedades'),
        backgroundColor: Colors.white,
        elevation: 0,
        scrolledUnderElevation: 1,
        actions: [
          TextButton(
            onPressed: _clearFilters,
            child: const Text('Limpiar'),
          ),
        ],
      ),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            // Transaction Type Toggle
            _buildTransactionToggle(),
            
            const SizedBox(height: 20),

            // Search Text Field
            _buildSearchField(),

            const SizedBox(height: 16),

            // Location Dropdown
            _buildDropdown(
              label: 'Ubicación',
              icon: Icons.location_on_outlined,
              value: _selectedProvince,
              hint: 'Todas las ubicaciones',
              items: AppConstants.dominicanProvinces,
              onChanged: (value) => setState(() => _selectedProvince = value),
            ),

            const SizedBox(height: 16),

            // Property Type Dropdown
            _buildDropdown(
              label: 'Tipo de Propiedad',
              icon: Icons.home_outlined,
              value: _selectedPropertyType,
              hint: 'Todos los tipos',
              items: AppConstants.propertyTypes.map((t) => t['value']!).toList(),
              itemLabels: Map.fromEntries(
                AppConstants.propertyTypes.map((t) => MapEntry(t['value']!, t['label']!)),
              ),
              onChanged: (value) => setState(() => _selectedPropertyType = value),
            ),

            const SizedBox(height: 16),

            // Price Range Dropdown
            _buildPriceRangeDropdown(),

            const SizedBox(height: 24),

            // Search Button
            SizedBox(
              height: 54,
              child: ElevatedButton.icon(
                onPressed: _performSearch,
                icon: const Icon(Icons.search_rounded),
                label: const Text(
                  'Buscar Propiedades',
                  style: TextStyle(fontSize: 16, fontWeight: FontWeight.w600),
                ),
                style: ElevatedButton.styleFrom(
                  backgroundColor: AppTheme.primaryColor,
                  foregroundColor: Colors.white,
                  shape: RoundedRectangleBorder(
                    borderRadius: BorderRadius.circular(16),
                  ),
                ),
              ),
            ),

            const SizedBox(height: 32),

            // Quick Search Chips
            _buildQuickSearchSection(),
          ],
        ),
      ),
    );
  }

  Widget _buildTransactionToggle() {
    return Container(
      padding: const EdgeInsets.all(4),
      decoration: BoxDecoration(
        color: Colors.grey.shade100,
        borderRadius: BorderRadius.circular(12),
      ),
      child: Row(
        children: [
          Expanded(
            child: _buildToggleButton(
              label: 'Comprar',
              isSelected: _transactionType == 'venta',
              onTap: () => setState(() {
                _transactionType = 'venta';
                _selectedPriceRangeIndex = null;
              }),
            ),
          ),
          Expanded(
            child: _buildToggleButton(
              label: 'Alquilar',
              isSelected: _transactionType == 'alquiler',
              onTap: () => setState(() {
                _transactionType = 'alquiler';
                _selectedPriceRangeIndex = null;
              }),
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildToggleButton({
    required String label,
    required bool isSelected,
    required VoidCallback onTap,
  }) {
    return GestureDetector(
      onTap: onTap,
      child: AnimatedContainer(
        duration: const Duration(milliseconds: 200),
        padding: const EdgeInsets.symmetric(vertical: 12),
        decoration: BoxDecoration(
          color: isSelected ? AppTheme.primaryColor : Colors.transparent,
          borderRadius: BorderRadius.circular(10),
        ),
        child: Center(
          child: Text(
            label,
            style: TextStyle(
              color: isSelected ? Colors.white : AppTheme.textPrimary,
              fontWeight: FontWeight.w600,
              fontSize: 15,
            ),
          ),
        ),
      ),
    );
  }

  Widget _buildSearchField() {
    return TextField(
      controller: _searchController,
      style: const TextStyle(color: Colors.black, fontSize: 16),
      decoration: InputDecoration(
        hintText: '¿Qué estás buscando?',
        hintStyle: TextStyle(color: Colors.grey.shade500),
        prefixIcon: const Icon(Icons.search_rounded, color: AppTheme.primaryColor),
        filled: true,
        fillColor: Colors.white,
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
      ),
      onSubmitted: (_) => _performSearch(),
    );
  }

  Widget _buildDropdown({
    required String label,
    required IconData icon,
    required String? value,
    required String hint,
    required List<String> items,
    Map<String, String>? itemLabels,
    required ValueChanged<String?> onChanged,
  }) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          label,
          style: const TextStyle(
            fontSize: 14,
            fontWeight: FontWeight.w600,
            color: AppTheme.textPrimary,
          ),
        ),
        const SizedBox(height: 8),
        Container(
          decoration: BoxDecoration(
            color: Colors.white,
            borderRadius: BorderRadius.circular(12),
            border: Border.all(color: Colors.grey.shade300),
          ),
          child: DropdownButtonHideUnderline(
            child: DropdownButton<String>(
              value: value,
              isExpanded: true,
              style: const TextStyle(color: Colors.black, fontSize: 16),
              hint: Row(
                children: [
                  Icon(icon, color: AppTheme.textSecondary, size: 20),
                  const SizedBox(width: 12),
                  Text(hint, style: TextStyle(color: Colors.grey.shade500, fontSize: 16)),
                ],
              ),
              padding: const EdgeInsets.symmetric(horizontal: 16),
              borderRadius: BorderRadius.circular(12),
              items: [
                DropdownMenuItem<String>(
                  value: null,
                  child: Row(
                    children: [
                      Icon(icon, color: AppTheme.textSecondary, size: 20),
                      const SizedBox(width: 12),
                      Text(hint, style: TextStyle(color: Colors.grey.shade600)),
                    ],
                  ),
                ),
                ...items.map((item) => DropdownMenuItem<String>(
                  value: item,
                  child: Row(
                    children: [
                      Icon(icon, color: AppTheme.primaryColor, size: 20),
                      const SizedBox(width: 12),
                      Text(itemLabels?[item] ?? item, style: const TextStyle(color: Colors.black)),
                    ],
                  ),
                )),
              ],
              onChanged: onChanged,
            ),
          ),
        ),
      ],
    );
  }

  Widget _buildPriceRangeDropdown() {
    final ranges = _currentPriceRanges;
    
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const Text(
          'Rango de Precio',
          style: TextStyle(
            fontSize: 14,
            fontWeight: FontWeight.w600,
            color: AppTheme.textPrimary,
          ),
        ),
        const SizedBox(height: 8),
        Container(
          decoration: BoxDecoration(
            color: Colors.white,
            borderRadius: BorderRadius.circular(12),
            border: Border.all(color: Colors.grey.shade300),
          ),
          child: DropdownButtonHideUnderline(
            child: DropdownButton<int>(
              value: _selectedPriceRangeIndex,
              isExpanded: true,
              style: const TextStyle(color: Colors.black, fontSize: 16),
              hint: Row(
                children: [
                  Icon(Icons.attach_money_rounded, color: AppTheme.textSecondary, size: 20),
                  const SizedBox(width: 12),
                  Text('Cualquier precio', style: TextStyle(color: Colors.grey.shade500, fontSize: 16)),
                ],
              ),
              padding: const EdgeInsets.symmetric(horizontal: 16),
              borderRadius: BorderRadius.circular(12),
              items: [
                DropdownMenuItem<int>(
                  value: null,
                  child: Row(
                    children: [
                      const Icon(Icons.attach_money_rounded, color: AppTheme.textSecondary, size: 20),
                      const SizedBox(width: 12),
                      Text('Cualquier precio', style: TextStyle(color: Colors.grey.shade600)),
                    ],
                  ),
                ),
                ...ranges.asMap().entries.map((entry) => DropdownMenuItem<int>(
                  value: entry.key,
                  child: Row(
                    children: [
                      const Icon(Icons.attach_money_rounded, color: AppTheme.primaryColor, size: 20),
                      const SizedBox(width: 12),
                      Text(entry.value['label'] as String, style: const TextStyle(color: Colors.black)),
                    ],
                  ),
                )),
              ],
              onChanged: (value) => setState(() => _selectedPriceRangeIndex = value),
            ),
          ),
        ),
      ],
    );
  }

  Widget _buildQuickSearchSection() {
    final quickSearches = [
      {'label': 'Apartamentos en Santo Domingo', 'type': 'apartamento', 'location': 'Santo Domingo'},
      {'label': 'Casas en Santiago', 'type': 'casa', 'location': 'Santiago'},
      {'label': 'Villas en Punta Cana', 'type': 'villa', 'location': 'La Altagracia'},
      {'label': 'Penthouses en Distrito Nacional', 'type': 'penthouse', 'location': 'Distrito Nacional'},
    ];

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const Text(
          'Búsquedas Populares',
          style: TextStyle(
            fontSize: 16,
            fontWeight: FontWeight.w600,
            color: AppTheme.textPrimary,
          ),
        ),
        const SizedBox(height: 12),
        Wrap(
          spacing: 8,
          runSpacing: 8,
          children: quickSearches.map((search) => ActionChip(
            avatar: const Icon(Icons.trending_up_rounded, size: 18),
            label: Text(search['label']!),
            onPressed: () {
              setState(() {
                _selectedPropertyType = search['type'];
                _selectedProvince = search['location'];
              });
              _performSearch();
            },
            backgroundColor: Colors.white,
            side: BorderSide(color: Colors.grey.shade300),
          )).toList(),
        ),
      ],
    );
  }
}
