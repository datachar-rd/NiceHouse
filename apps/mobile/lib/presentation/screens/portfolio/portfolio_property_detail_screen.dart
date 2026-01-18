import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:intl/intl.dart';

import '../../../core/constants/route_constants.dart';
import '../../providers/portfolio_provider.dart';

/// Dark fintech-style detail screen for portfolio properties
class PortfolioPropertyDetailScreen extends ConsumerStatefulWidget {
  final String propertyId;

  const PortfolioPropertyDetailScreen({
    super.key,
    required this.propertyId,
  });

  @override
  ConsumerState<PortfolioPropertyDetailScreen> createState() =>
      _PortfolioPropertyDetailScreenState();
}

class _PortfolioPropertyDetailScreenState
    extends ConsumerState<PortfolioPropertyDetailScreen> {
  Map<String, dynamic>? _property;
  bool _loading = true;
  String? _error;
  bool _refreshing = false;

  @override
  void initState() {
    super.initState();
    _loadProperty();
  }

  Future<void> _loadProperty() async {
    setState(() {
      _loading = true;
      _error = null;
    });

    final property =
        await ref.read(portfolioProvider.notifier).getProperty(widget.propertyId);

    if (mounted) {
      setState(() {
        _property = property;
        _loading = false;
        _error = property == null ? 'Error al cargar la propiedad' : null;
      });
    }
  }

  Future<void> _refreshMetrics() async {
    setState(() => _refreshing = true);

    final refreshed = await ref
        .read(portfolioProvider.notifier)
        .refreshPropertyMetrics(widget.propertyId);

    if (mounted) {
      setState(() {
        _refreshing = false;
        if (refreshed != null) {
          _property = refreshed;
        }
      });

      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(
            refreshed != null
                ? 'Métricas actualizadas'
                : 'Error al actualizar métricas',
          ),
          backgroundColor: refreshed != null ? _DetailColors.positive : _DetailColors.negative,
        ),
      );
    }
  }

  Future<void> _deleteProperty() async {
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        backgroundColor: const Color(0xFF1A1A1A),
        title: const Text(
          'Eliminar Propiedad',
          style: TextStyle(color: Colors.white),
        ),
        content: const Text(
          '¿Estás seguro de que deseas eliminar esta propiedad de tu portafolio? Esta acción no se puede deshacer.',
          style: TextStyle(color: Colors.white70),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(context).pop(false),
            child: const Text('Cancelar'),
          ),
          ElevatedButton(
            onPressed: () => Navigator.of(context).pop(true),
            style: ElevatedButton.styleFrom(
              backgroundColor: _DetailColors.negative,
              foregroundColor: Colors.white,
            ),
            child: const Text('Eliminar'),
          ),
        ],
      ),
    );

    if (confirmed == true) {
      final success = await ref
          .read(portfolioProvider.notifier)
          .deleteProperty(widget.propertyId);

      if (mounted) {
        if (success) {
          ScaffoldMessenger.of(context).showSnackBar(
            const SnackBar(
              content: Text('Propiedad eliminada'),
              backgroundColor: _DetailColors.positive,
            ),
          );
          context.pop();
        } else {
          ScaffoldMessenger.of(context).showSnackBar(
            const SnackBar(
              content: Text('Error al eliminar la propiedad'),
              backgroundColor: _DetailColors.negative,
            ),
          );
        }
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: const Color(0xFF0D0D0D),
      body: _loading
          ? const Center(
              child: CircularProgressIndicator(color: _DetailColors.accent),
            )
          : _error != null
              ? _buildErrorState()
              : _buildContent(),
    );
  }

  Widget _buildErrorState() {
    return Center(
      child: Padding(
        padding: const EdgeInsets.all(32),
        child: Column(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            const Icon(
              Icons.error_outline_rounded,
              size: 64,
              color: _DetailColors.negative,
            ),
            const SizedBox(height: 16),
            Text(
              _error!,
              textAlign: TextAlign.center,
              style: const TextStyle(color: Colors.white70),
            ),
            const SizedBox(height: 24),
            ElevatedButton(
              onPressed: _loadProperty,
              style: ElevatedButton.styleFrom(
                backgroundColor: _DetailColors.accent,
                foregroundColor: Colors.black,
              ),
              child: const Text('Reintentar'),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildContent() {
    final property = _property!;
    final metrics = property['metrics'] as Map<String, dynamic>?;
    final currencyFormat =
        NumberFormat.simpleCurrency(name: 'USD', decimalDigits: 0);
    final dateFormat = DateFormat('dd/MM/yyyy');

    final name = property['name'] ?? 'Sin nombre';
    final propertyType = property['property_type'] ?? '';
    final purpose = property['purpose'] ?? '';
    final province = property['province'] ?? '';
    final city = property['city'] ?? '';
    final sector = property['sector'] ?? '';
    final address = property['address'] ?? '';

    final purchasePrice = _parseDouble(property['purchase_price']);
    final purchaseCurrency = property['purchase_currency'] ?? 'USD';
    final currentValue = _parseDouble(property['current_estimated_value']);
    final purchaseDate = property['purchase_date'] != null
        ? DateTime.tryParse(property['purchase_date'].toString())
        : null;

    final areaM2 = _parseNullableDouble(property['area_m2']);
    final bedrooms = property['bedrooms'];
    final bathrooms = _parseNullableDouble(property['bathrooms']);
    final parkingSpots = property['parking_spots'];
    final yearBuilt = property['year_built'];

    final isRented = property['is_rented'] == true;
    final monthlyRent = _parseNullableDouble(property['monthly_rent']);
    final rentCurrency = property['rent_currency'] ?? 'USD';
    final occupancyRate = _parseNullableDouble(property['occupancy_rate']);

    final notes = property['notes'] ?? '';

    // Metrics
    final appreciationPct = _parseNullableDouble(metrics?['appreciation_pct']);
    final appreciationAbsolute =
        _parseNullableDouble(metrics?['appreciation_absolute']);
    final annualRoi = _parseNullableDouble(metrics?['annual_roi']);
    final capRate = _parseNullableDouble(metrics?['cap_rate']);
    final cashOnCash = _parseNullableDouble(metrics?['cash_on_cash_return']);
    final monthlyCashFlow = _parseNullableDouble(metrics?['monthly_cash_flow']);
    final pricePerM2 = _parseNullableDouble(metrics?['price_per_m2']);
    final zoneAvgPriceM2 = _parseNullableDouble(metrics?['zone_avg_price_m2']);
    final paybackYears = _parseNullableDouble(metrics?['payback_years']);
    final value5yr = _parseNullableDouble(metrics?['value_5yr_projection']);
    final value10yr = _parseNullableDouble(metrics?['value_10yr_projection']);

    // Investment comparisons
    final vsCdt5yr = _parseNullableDouble(metrics?['vs_cdt_5yr']);
    final vsSp5005yr = _parseNullableDouble(metrics?['vs_sp500_5yr']);
    final vsInflation5yr = _parseNullableDouble(metrics?['vs_inflation_5yr']);

    // Metrics timestamp
    final metricsUpdatedAt = metrics?['updated_at'] != null
        ? DateTime.tryParse(metrics!['updated_at'].toString())
        : null;

    return CustomScrollView(
      slivers: [
        // App Bar
        SliverAppBar(
          backgroundColor: const Color(0xFF1A1A2E),
          foregroundColor: Colors.white,
          pinned: true,
          expandedHeight: 120,
          flexibleSpace: FlexibleSpaceBar(
            title: Text(
              name,
              style: const TextStyle(
                fontSize: 16,
                color: Colors.white,
              ),
            ),
            background: Container(
              decoration: const BoxDecoration(
                gradient: LinearGradient(
                  begin: Alignment.topLeft,
                  end: Alignment.bottomRight,
                  colors: [Color(0xFF1A1A2E), Color(0xFF0D0D0D)],
                ),
              ),
            ),
          ),
          actions: [
            IconButton(
              onPressed: _refreshing ? null : _refreshMetrics,
              icon: _refreshing
                  ? const SizedBox(
                      width: 20,
                      height: 20,
                      child: CircularProgressIndicator(
                        strokeWidth: 2,
                        color: Colors.white54,
                      ),
                    )
                  : const Icon(Icons.refresh_rounded),
              tooltip: 'Actualizar métricas',
            ),
            IconButton(
              onPressed: () => context.push(
                RouteConstants.editPortfolioPropertyPath(widget.propertyId),
              ),
              icon: const Icon(Icons.edit_rounded),
              tooltip: 'Editar',
            ),
            IconButton(
              onPressed: _deleteProperty,
              icon: const Icon(Icons.delete_outline_rounded),
              tooltip: 'Eliminar',
            ),
          ],
        ),

        // Current Value Section
        SliverToBoxAdapter(
          child: Container(
            margin: const EdgeInsets.all(16),
            padding: const EdgeInsets.all(20),
            decoration: BoxDecoration(
              color: const Color(0xFF1A1A1A),
              borderRadius: BorderRadius.circular(20),
              border: Border.all(color: Colors.white.withOpacity(0.05)),
            ),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Text(
                  'Valor Actual',
                  style: TextStyle(color: Colors.white54, fontSize: 14),
                ),
                const SizedBox(height: 8),
                Text(
                  currencyFormat.format(currentValue > 0 ? currentValue : purchasePrice),
                  style: const TextStyle(
                    color: Colors.white,
                    fontSize: 36,
                    fontWeight: FontWeight.bold,
                  ),
                ),
                const SizedBox(height: 12),
                if (appreciationPct != null)
                  Row(
                    children: [
                      Container(
                        padding: const EdgeInsets.symmetric(
                          horizontal: 10,
                          vertical: 4,
                        ),
                        decoration: BoxDecoration(
                          color: (appreciationPct >= 0
                                  ? _DetailColors.positive
                                  : _DetailColors.negative)
                              .withOpacity(0.15),
                          borderRadius: BorderRadius.circular(20),
                        ),
                        child: Row(
                          mainAxisSize: MainAxisSize.min,
                          children: [
                            Icon(
                              appreciationPct >= 0
                                  ? Icons.trending_up_rounded
                                  : Icons.trending_down_rounded,
                              color: appreciationPct >= 0
                                  ? _DetailColors.positive
                                  : _DetailColors.negative,
                              size: 16,
                            ),
                            const SizedBox(width: 4),
                            Text(
                              '${appreciationPct >= 0 ? '+' : ''}${appreciationPct.toStringAsFixed(1)}%',
                              style: TextStyle(
                                color: appreciationPct >= 0
                                    ? _DetailColors.positive
                                    : _DetailColors.negative,
                                fontWeight: FontWeight.w600,
                                fontSize: 13,
                              ),
                            ),
                          ],
                        ),
                      ),
                      if (appreciationAbsolute != null) ...[
                        const SizedBox(width: 12),
                        Text(
                          '${appreciationAbsolute >= 0 ? '+' : ''}${currencyFormat.format(appreciationAbsolute)}',
                          style: TextStyle(
                            color: appreciationAbsolute >= 0
                                ? _DetailColors.positive
                                : _DetailColors.negative,
                            fontSize: 14,
                          ),
                        ),
                      ],
                    ],
                  ),
              ],
            ),
          ),
        ),

        // Investment Metrics
        if (metrics != null)
          SliverToBoxAdapter(
            child: Padding(
              padding: const EdgeInsets.symmetric(horizontal: 16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const Text(
                    'Métricas de Inversión',
                    style: TextStyle(
                      color: Colors.white,
                      fontSize: 18,
                      fontWeight: FontWeight.bold,
                    ),
                  ),
                  const SizedBox(height: 12),
                  Row(
                    children: [
                      Expanded(
                        child: _MetricCard(
                          icon: Icons.show_chart_rounded,
                          iconColor: _DetailColors.accent,
                          title: 'ROI Anual',
                          value: annualRoi != null
                              ? '${annualRoi.toStringAsFixed(1)}%'
                              : 'N/A',
                        ),
                      ),
                      const SizedBox(width: 12),
                      Expanded(
                        child: _MetricCardWithSubtitle(
                          icon: Icons.square_foot_rounded,
                          iconColor: _DetailColors.info,
                          title: 'Precio/m²',
                          value: pricePerM2 != null
                              ? currencyFormat.format(pricePerM2)
                              : 'N/A',
                          subtitle: zoneAvgPriceM2 != null
                              ? 'Zona: ${currencyFormat.format(zoneAvgPriceM2)}'
                              : null,
                          subtitleColor: pricePerM2 != null && zoneAvgPriceM2 != null
                              ? (pricePerM2 <= zoneAvgPriceM2
                                  ? _DetailColors.positive
                                  : _DetailColors.negative)
                              : null,
                        ),
                      ),
                    ],
                  ),
                  if (isRented) ...[
                    const SizedBox(height: 12),
                    Row(
                      children: [
                        Expanded(
                          child: _MetricCard(
                            icon: Icons.percent_rounded,
                            iconColor: _DetailColors.positive,
                            title: 'Cap Rate',
                            value: capRate != null
                                ? '${capRate.toStringAsFixed(1)}%'
                                : 'N/A',
                          ),
                        ),
                        const SizedBox(width: 12),
                        Expanded(
                          child: _MetricCard(
                            icon: Icons.payments_outlined,
                            iconColor: _DetailColors.positive,
                            title: 'Cash Flow',
                            value: monthlyCashFlow != null
                                ? '${currencyFormat.format(monthlyCashFlow)}/mes'
                                : 'N/A',
                          ),
                        ),
                      ],
                    ),
                    if (paybackYears != null) ...[
                      const SizedBox(height: 12),
                      Row(
                        children: [
                          Expanded(
                            child: _MetricCard(
                              icon: Icons.hourglass_bottom_rounded,
                              iconColor: const Color(0xFFF59E0B),
                              title: 'Recuperación',
                              value: '${paybackYears.toStringAsFixed(1)} años',
                            ),
                          ),
                          const SizedBox(width: 12),
                          const Expanded(child: SizedBox()),
                        ],
                      ),
                    ],
                  ],
                ],
              ),
            ),
          ),

        // Projections
        if (value5yr != null || value10yr != null)
          SliverToBoxAdapter(
            child: Container(
              margin: const EdgeInsets.all(16),
              padding: const EdgeInsets.all(20),
              decoration: BoxDecoration(
                color: const Color(0xFF1A1A1A),
                borderRadius: BorderRadius.circular(20),
                border: Border.all(color: Colors.white.withOpacity(0.05)),
              ),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const Text(
                    'Proyecciones',
                    style: TextStyle(
                      color: Colors.white,
                      fontSize: 16,
                      fontWeight: FontWeight.w600,
                    ),
                  ),
                  const SizedBox(height: 16),
                  if (value5yr != null)
                    _ProjectionRow(
                      label: 'Valor en 5 años',
                      value: currencyFormat.format(value5yr),
                    ),
                  if (value10yr != null) ...[
                    const SizedBox(height: 12),
                    _ProjectionRow(
                      label: 'Valor en 10 años',
                      value: currencyFormat.format(value10yr),
                    ),
                  ],
                ],
              ),
            ),
          ),

        // Investment Comparison Section
        if (vsCdt5yr != null || vsSp5005yr != null || vsInflation5yr != null)
          SliverToBoxAdapter(
            child: Container(
              margin: const EdgeInsets.symmetric(horizontal: 16),
              padding: const EdgeInsets.all(20),
              decoration: BoxDecoration(
                color: const Color(0xFF1A1A1A),
                borderRadius: BorderRadius.circular(20),
                border: Border.all(color: Colors.white.withOpacity(0.05)),
              ),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const Text(
                    'Comparación de Inversiones (5 años)',
                    style: TextStyle(
                      color: Colors.white,
                      fontSize: 16,
                      fontWeight: FontWeight.w600,
                    ),
                  ),
                  const SizedBox(height: 4),
                  const Text(
                    'Rendimiento vs alternativas de inversión',
                    style: TextStyle(
                      color: Colors.white38,
                      fontSize: 12,
                    ),
                  ),
                  const SizedBox(height: 16),
                  if (vsCdt5yr != null)
                    _ComparisonRow(
                      label: 'vs CDT',
                      value: vsCdt5yr,
                      description: 'Certificado de Depósito',
                    ),
                  if (vsSp5005yr != null) ...[
                    const SizedBox(height: 12),
                    _ComparisonRow(
                      label: 'vs S&P 500',
                      value: vsSp5005yr,
                      description: 'Índice bursátil',
                    ),
                  ],
                  if (vsInflation5yr != null) ...[
                    const SizedBox(height: 12),
                    _ComparisonRow(
                      label: 'vs Inflación',
                      value: vsInflation5yr,
                      description: 'Pérdida de poder adquisitivo',
                    ),
                  ],
                ],
              ),
            ),
          ),

        // Property Details Section
        SliverToBoxAdapter(
          child: Container(
            margin: const EdgeInsets.symmetric(horizontal: 16),
            padding: const EdgeInsets.all(20),
            decoration: BoxDecoration(
              color: const Color(0xFF1A1A1A),
              borderRadius: BorderRadius.circular(20),
              border: Border.all(color: Colors.white.withOpacity(0.05)),
            ),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Text(
                  'Información de la Propiedad',
                  style: TextStyle(
                    color: Colors.white,
                    fontSize: 16,
                    fontWeight: FontWeight.w600,
                  ),
                ),
                const SizedBox(height: 16),
                _DetailRow(label: 'Tipo', value: _capitalizeFirst(propertyType)),
                _DetailRow(label: 'Propósito', value: _formatPurpose(purpose)),
                if (province.isNotEmpty)
                  _DetailRow(label: 'Provincia', value: province),
                if (city.isNotEmpty) _DetailRow(label: 'Ciudad', value: city),
                if (sector.isNotEmpty) _DetailRow(label: 'Sector', value: sector),
                if (address.isNotEmpty)
                  _DetailRow(label: 'Dirección', value: address),
              ],
            ),
          ),
        ),

        // Characteristics Section
        SliverToBoxAdapter(
          child: Container(
            margin: const EdgeInsets.all(16),
            padding: const EdgeInsets.all(20),
            decoration: BoxDecoration(
              color: const Color(0xFF1A1A1A),
              borderRadius: BorderRadius.circular(20),
              border: Border.all(color: Colors.white.withOpacity(0.05)),
            ),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Text(
                  'Características',
                  style: TextStyle(
                    color: Colors.white,
                    fontSize: 16,
                    fontWeight: FontWeight.w600,
                  ),
                ),
                const SizedBox(height: 16),
                if (areaM2 != null)
                  _DetailRow(label: 'Área', value: '${areaM2.toStringAsFixed(0)} m²'),
                if (bedrooms != null)
                  _DetailRow(label: 'Habitaciones', value: '$bedrooms'),
                if (bathrooms != null)
                  _DetailRow(label: 'Baños', value: bathrooms.toStringAsFixed(bathrooms % 1 == 0 ? 0 : 1)),
                if (parkingSpots != null)
                  _DetailRow(label: 'Parqueos', value: '$parkingSpots'),
                if (yearBuilt != null)
                  _DetailRow(label: 'Año de Construcción', value: '$yearBuilt'),
              ],
            ),
          ),
        ),

        // Purchase Details Section
        SliverToBoxAdapter(
          child: Container(
            margin: const EdgeInsets.symmetric(horizontal: 16),
            padding: const EdgeInsets.all(20),
            decoration: BoxDecoration(
              color: const Color(0xFF1A1A1A),
              borderRadius: BorderRadius.circular(20),
              border: Border.all(color: Colors.white.withOpacity(0.05)),
            ),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Text(
                  'Detalles de Compra',
                  style: TextStyle(
                    color: Colors.white,
                    fontSize: 16,
                    fontWeight: FontWeight.w600,
                  ),
                ),
                const SizedBox(height: 16),
                _DetailRow(
                  label: 'Precio de Compra',
                  value:
                      '${purchaseCurrency == 'USD' ? '\$' : 'RD\$'}${NumberFormat('#,###').format(purchasePrice)}',
                ),
                if (purchaseDate != null)
                  _DetailRow(
                    label: 'Fecha de Compra',
                    value: dateFormat.format(purchaseDate),
                  ),
              ],
            ),
          ),
        ),

        // Rental Info Section
        if (isRented)
          SliverToBoxAdapter(
            child: Container(
              margin: const EdgeInsets.all(16),
              padding: const EdgeInsets.all(20),
              decoration: BoxDecoration(
                color: const Color(0xFF1A1A1A),
                borderRadius: BorderRadius.circular(20),
                border: Border.all(color: _DetailColors.positive.withOpacity(0.3)),
              ),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    children: [
                      Container(
                        padding: const EdgeInsets.symmetric(
                          horizontal: 8,
                          vertical: 4,
                        ),
                        decoration: BoxDecoration(
                          color: _DetailColors.positive.withOpacity(0.15),
                          borderRadius: BorderRadius.circular(8),
                        ),
                        child: const Text(
                          'ALQUILADA',
                          style: TextStyle(
                            color: _DetailColors.positive,
                            fontSize: 11,
                            fontWeight: FontWeight.bold,
                          ),
                        ),
                      ),
                      const SizedBox(width: 12),
                      const Text(
                        'Información de Alquiler',
                        style: TextStyle(
                          color: Colors.white,
                          fontSize: 16,
                          fontWeight: FontWeight.w600,
                        ),
                      ),
                    ],
                  ),
                  const SizedBox(height: 16),
                  if (monthlyRent != null)
                    _DetailRow(
                      label: 'Renta Mensual',
                      value:
                          '${rentCurrency == 'USD' ? '\$' : 'RD\$'}${NumberFormat('#,###').format(monthlyRent)}',
                    ),
                  if (occupancyRate != null)
                    _DetailRow(
                      label: 'Tasa de Ocupación',
                      value: '${occupancyRate.toStringAsFixed(0)}%',
                    ),
                  if (cashOnCash != null)
                    _DetailRow(
                      label: 'Cash-on-Cash Return',
                      value: '${cashOnCash.toStringAsFixed(1)}%',
                    ),
                ],
              ),
            ),
          ),

        // Notes Section
        if (notes.isNotEmpty)
          SliverToBoxAdapter(
            child: Container(
              margin: const EdgeInsets.symmetric(horizontal: 16),
              padding: const EdgeInsets.all(20),
              decoration: BoxDecoration(
                color: const Color(0xFF1A1A1A),
                borderRadius: BorderRadius.circular(20),
                border: Border.all(color: Colors.white.withOpacity(0.05)),
              ),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const Text(
                    'Notas',
                    style: TextStyle(
                      color: Colors.white,
                      fontSize: 16,
                      fontWeight: FontWeight.w600,
                    ),
                  ),
                  const SizedBox(height: 12),
                  Text(
                    notes,
                    style: const TextStyle(
                      color: Colors.white70,
                      fontSize: 14,
                      height: 1.5,
                    ),
                  ),
                ],
              ),
            ),
          ),

        // Metrics Timestamp
        if (metricsUpdatedAt != null)
          SliverToBoxAdapter(
            child: Padding(
              padding: const EdgeInsets.fromLTRB(16, 16, 16, 0),
              child: Row(
                mainAxisAlignment: MainAxisAlignment.center,
                children: [
                  Icon(
                    Icons.update_rounded,
                    color: Colors.white24,
                    size: 14,
                  ),
                  const SizedBox(width: 6),
                  Text(
                    'Métricas actualizadas: ${dateFormat.format(metricsUpdatedAt)}',
                    style: const TextStyle(
                      color: Colors.white24,
                      fontSize: 12,
                    ),
                  ),
                ],
              ),
            ),
          ),

        // Bottom padding
        const SliverPadding(padding: EdgeInsets.only(bottom: 32)),
      ],
    );
  }

  double _parseDouble(dynamic value) {
    if (value == null) return 0.0;
    if (value is double) return value;
    if (value is int) return value.toDouble();
    if (value is String) return double.tryParse(value) ?? 0.0;
    return 0.0;
  }

  double? _parseNullableDouble(dynamic value) {
    if (value == null) return null;
    if (value is double) return value;
    if (value is int) return value.toDouble();
    if (value is String) return double.tryParse(value);
    return null;
  }

  String _capitalizeFirst(String text) {
    if (text.isEmpty) return text;
    return text[0].toUpperCase() + text.substring(1);
  }

  String _formatPurpose(String purpose) {
    switch (purpose.toLowerCase()) {
      case 'investment':
        return 'Inversión';
      case 'vacation':
        return 'Vacaciones';
      case 'primary_residence':
        return 'Residencia Principal';
      default:
        return _capitalizeFirst(purpose);
    }
  }
}

// ============================================================================
// Color Constants
// ============================================================================

class _DetailColors {
  static const accent = Color(0xFF00D9A5);
  static const positive = Color(0xFF00D9A5);
  static const negative = Color(0xFFFF6B6B);
  static const info = Color(0xFF60A5FA);
}

// ============================================================================
// Helper Widgets
// ============================================================================

class _MetricCard extends StatelessWidget {
  final IconData icon;
  final Color iconColor;
  final String title;
  final String value;

  const _MetricCard({
    required this.icon,
    required this.iconColor,
    required this.title,
    required this.value,
  });

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: const Color(0xFF1A1A1A),
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: Colors.white.withOpacity(0.05)),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Container(
            padding: const EdgeInsets.all(8),
            decoration: BoxDecoration(
              color: iconColor.withOpacity(0.15),
              borderRadius: BorderRadius.circular(10),
            ),
            child: Icon(icon, color: iconColor, size: 20),
          ),
          const SizedBox(height: 12),
          Text(
            title,
            style: const TextStyle(color: Colors.white54, fontSize: 12),
          ),
          const SizedBox(height: 4),
          Text(
            value,
            style: const TextStyle(
              color: Colors.white,
              fontSize: 18,
              fontWeight: FontWeight.bold,
            ),
          ),
        ],
      ),
    );
  }
}

class _DetailRow extends StatelessWidget {
  final String label;
  final String value;

  const _DetailRow({required this.label, required this.value});

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 12),
      child: Row(
        mainAxisAlignment: MainAxisAlignment.spaceBetween,
        children: [
          Text(
            label,
            style: const TextStyle(color: Colors.white54, fontSize: 14),
          ),
          Flexible(
            child: Text(
              value,
              style: const TextStyle(
                color: Colors.white,
                fontSize: 14,
                fontWeight: FontWeight.w500,
              ),
              textAlign: TextAlign.right,
            ),
          ),
        ],
      ),
    );
  }
}

class _ProjectionRow extends StatelessWidget {
  final String label;
  final String value;

  const _ProjectionRow({required this.label, required this.value});

  @override
  Widget build(BuildContext context) {
    return Row(
      mainAxisAlignment: MainAxisAlignment.spaceBetween,
      children: [
        Text(
          label,
          style: const TextStyle(color: Colors.white54, fontSize: 14),
        ),
        Text(
          value,
          style: const TextStyle(
            color: _DetailColors.accent,
            fontSize: 16,
            fontWeight: FontWeight.bold,
          ),
        ),
      ],
    );
  }
}

class _MetricCardWithSubtitle extends StatelessWidget {
  final IconData icon;
  final Color iconColor;
  final String title;
  final String value;
  final String? subtitle;
  final Color? subtitleColor;

  const _MetricCardWithSubtitle({
    required this.icon,
    required this.iconColor,
    required this.title,
    required this.value,
    this.subtitle,
    this.subtitleColor,
  });

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: const Color(0xFF1A1A1A),
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: Colors.white.withOpacity(0.05)),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Container(
            padding: const EdgeInsets.all(8),
            decoration: BoxDecoration(
              color: iconColor.withOpacity(0.15),
              borderRadius: BorderRadius.circular(10),
            ),
            child: Icon(icon, color: iconColor, size: 20),
          ),
          const SizedBox(height: 12),
          Text(
            title,
            style: const TextStyle(color: Colors.white54, fontSize: 12),
          ),
          const SizedBox(height: 4),
          Text(
            value,
            style: const TextStyle(
              color: Colors.white,
              fontSize: 18,
              fontWeight: FontWeight.bold,
            ),
          ),
          if (subtitle != null) ...[
            const SizedBox(height: 4),
            Text(
              subtitle!,
              style: TextStyle(
                color: subtitleColor ?? Colors.white38,
                fontSize: 11,
                fontWeight: FontWeight.w500,
              ),
            ),
          ],
        ],
      ),
    );
  }
}

class _ComparisonRow extends StatelessWidget {
  final String label;
  final double value;
  final String description;

  const _ComparisonRow({
    required this.label,
    required this.value,
    required this.description,
  });

  @override
  Widget build(BuildContext context) {
    final isPositive = value >= 0;

    return Row(
      children: [
        Container(
          padding: const EdgeInsets.all(8),
          decoration: BoxDecoration(
            color: (isPositive ? _DetailColors.positive : _DetailColors.negative)
                .withOpacity(0.15),
            borderRadius: BorderRadius.circular(10),
          ),
          child: Icon(
            isPositive ? Icons.check_circle_rounded : Icons.warning_amber_rounded,
            color: isPositive ? _DetailColors.positive : const Color(0xFFF59E0B),
            size: 20,
          ),
        ),
        const SizedBox(width: 12),
        Expanded(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                label,
                style: const TextStyle(
                  color: Colors.white,
                  fontSize: 14,
                  fontWeight: FontWeight.w600,
                ),
              ),
              Text(
                description,
                style: const TextStyle(
                  color: Colors.white38,
                  fontSize: 11,
                ),
              ),
            ],
          ),
        ),
        Text(
          '${isPositive ? '+' : ''}${value.toStringAsFixed(1)}%',
          style: TextStyle(
            color: isPositive ? _DetailColors.positive : _DetailColors.negative,
            fontSize: 16,
            fontWeight: FontWeight.bold,
          ),
        ),
      ],
    );
  }
}
