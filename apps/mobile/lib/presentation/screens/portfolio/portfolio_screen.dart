import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:intl/intl.dart';
import 'package:fl_chart/fl_chart.dart';

import '../../../core/constants/route_constants.dart';
import '../../providers/portfolio_provider.dart';

/// Fintech-style dark portfolio dashboard with value projections
class PortfolioScreen extends ConsumerStatefulWidget {
  const PortfolioScreen({super.key});

  @override
  ConsumerState<PortfolioScreen> createState() => _PortfolioScreenState();
}

class _PortfolioScreenState extends ConsumerState<PortfolioScreen>
    with SingleTickerProviderStateMixin {
  late AnimationController _animationController;
  late Animation<double> _fadeAnimation;
  late Animation<double> _slideAnimation;

  // Selected time period for projection (0=3yr, 1=5yr, 2=10yr)
  int _selectedPeriod = 1; // Default to 5 years

  @override
  void initState() {
    super.initState();
    _animationController = AnimationController(
      vsync: this,
      duration: const Duration(milliseconds: 1200),
    );
    _fadeAnimation = Tween<double>(begin: 0.0, end: 1.0).animate(
      CurvedAnimation(parent: _animationController, curve: Curves.easeOut),
    );
    _slideAnimation = Tween<double>(begin: 30.0, end: 0.0).animate(
      CurvedAnimation(parent: _animationController, curve: Curves.easeOutCubic),
    );

    Future.microtask(() {
      ref.read(portfolioProvider.notifier).fetchPortfolio();
      _animationController.forward();
    });
  }

  @override
  void dispose() {
    _animationController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final state = ref.watch(portfolioProvider);
    final summary = state.summary;
    final currencyFormat =
        NumberFormat.simpleCurrency(name: 'USD', decimalDigits: 0);

    return Scaffold(
      backgroundColor: const Color(0xFF0D0D0D),
      floatingActionButton: FloatingActionButton.extended(
        onPressed: () => context.push(RouteConstants.addPortfolioProperty),
        backgroundColor: _PortfolioColors.accent,
        foregroundColor: Colors.black,
        icon: const Icon(Icons.add),
        label: const Text('Agregar', style: TextStyle(fontWeight: FontWeight.bold)),
      ),
      body: state.loading && summary == null
          ? const Center(
              child: CircularProgressIndicator(color: _PortfolioColors.accent),
            )
          : state.error != null && summary == null
              ? _buildErrorState(state.error!)
              : summary == null
                  ? _buildEmptyState()
                  : AnimatedBuilder(
                      animation: _animationController,
                      builder: (context, child) {
                        return Opacity(
                          opacity: _fadeAnimation.value,
                          child: Transform.translate(
                            offset: Offset(0, _slideAnimation.value),
                            child: child,
                          ),
                        );
                      },
                      child: _buildContent(summary, currencyFormat),
                    ),
    );
  }

  Widget _buildContent(PortfolioSummary summary, NumberFormat currencyFormat) {
    // Use projections from API instead of calculating client-side
    final projections = [
      _ProjectionPoint(year: 0, value: summary.totalValue, label: 'Hoy'),
      _ProjectionPoint(
        year: 3,
        value: summary.value3yrProjection ?? summary.totalValue,
        label: '3 años',
      ),
      _ProjectionPoint(
        year: 5,
        value: summary.value5yrProjection ?? summary.totalValue,
        label: '5 años',
      ),
      _ProjectionPoint(
        year: 10,
        value: summary.value10yrProjection ?? summary.totalValue,
        label: '10 años',
      ),
    ];

    return CustomScrollView(
      slivers: [
        // Dark Header with gradient
        SliverToBoxAdapter(
          child: Container(
            decoration: const BoxDecoration(
              gradient: LinearGradient(
                begin: Alignment.topLeft,
                end: Alignment.bottomRight,
                colors: [
                  Color(0xFF1A1A2E),
                  Color(0xFF0D0D0D),
                ],
              ),
            ),
            child: SafeArea(
              bottom: false,
              child: Padding(
                padding: const EdgeInsets.all(24),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    // Header row
                    Row(
                      mainAxisAlignment: MainAxisAlignment.spaceBetween,
                      children: [
                        const Text(
                          'Mi Portafolio',
                          style: TextStyle(
                            color: Colors.white,
                            fontSize: 24,
                            fontWeight: FontWeight.bold,
                          ),
                        ),
                        IconButton(
                          onPressed: () =>
                              ref.read(portfolioProvider.notifier).fetchPortfolio(),
                          icon: const Icon(
                            Icons.refresh_rounded,
                            color: Colors.white54,
                          ),
                        ),
                      ],
                    ),
                    const SizedBox(height: 8),
                    Text(
                      '${summary.totalProperties} ${summary.totalProperties == 1 ? 'propiedad' : 'propiedades'}',
                      style: const TextStyle(
                        color: Colors.white54,
                        fontSize: 14,
                      ),
                    ),
                    const SizedBox(height: 32),

                    // Hero value
                    _AnimatedValue(
                      value: summary.totalValue,
                      format: currencyFormat,
                      style: const TextStyle(
                        color: Colors.white,
                        fontSize: 48,
                        fontWeight: FontWeight.bold,
                        letterSpacing: -1,
                      ),
                    ),
                    const SizedBox(height: 8),
                    Row(
                      children: [
                        Container(
                          padding: const EdgeInsets.symmetric(
                            horizontal: 10,
                            vertical: 4,
                          ),
                          decoration: BoxDecoration(
                            color: _PortfolioColors.positive.withOpacity(0.15),
                            borderRadius: BorderRadius.circular(20),
                          ),
                          child: Row(
                            mainAxisSize: MainAxisSize.min,
                            children: [
                              const Icon(
                                Icons.trending_up_rounded,
                                color: _PortfolioColors.positive,
                                size: 16,
                              ),
                              const SizedBox(width: 4),
                              Text(
                                '+${summary.averageRoi.toStringAsFixed(1)}% ROI anual',
                                style: const TextStyle(
                                  color: _PortfolioColors.positive,
                                  fontWeight: FontWeight.w600,
                                  fontSize: 13,
                                ),
                              ),
                            ],
                          ),
                        ),
                      ],
                    ),
                  ],
                ),
              ),
            ),
          ),
        ),

        // Projection Chart Section
        SliverToBoxAdapter(
          child: Container(
            margin: const EdgeInsets.all(16),
            padding: const EdgeInsets.all(20),
            decoration: BoxDecoration(
              color: const Color(0xFF1A1A1A),
              borderRadius: BorderRadius.circular(20),
              border: Border.all(
                color: Colors.white.withOpacity(0.05),
              ),
            ),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  mainAxisAlignment: MainAxisAlignment.spaceBetween,
                  children: [
                    const Text(
                      'Proyección de Valor',
                      style: TextStyle(
                        color: Colors.white,
                        fontSize: 16,
                        fontWeight: FontWeight.w600,
                      ),
                    ),
                    _PeriodSelector(
                      selectedIndex: _selectedPeriod,
                      onChanged: (index) {
                        setState(() => _selectedPeriod = index);
                      },
                    ),
                  ],
                ),
                const SizedBox(height: 8),
                Text(
                  'Basado en ${(summary.projectionRateUsed ?? 8.0).toStringAsFixed(1)}% apreciación anual',
                  style: const TextStyle(
                    color: Colors.white38,
                    fontSize: 12,
                  ),
                ),
                const SizedBox(height: 24),
                SizedBox(
                  height: 200,
                  child: _ProjectionChart(
                    projections: projections,
                    selectedPeriod: _selectedPeriod,
                    currencyFormat: currencyFormat,
                  ),
                ),
                const SizedBox(height: 16),
                _ProjectionLegend(
                  currencyFormat: currencyFormat,
                  growth10yr: summary.totalGrowth10yr ?? 0,
                  growthPercent: summary.totalGrowth10yrPct ?? 0,
                ),
              ],
            ),
          ),
        ),

        // Key Metrics - Row 1
        SliverToBoxAdapter(
          child: Padding(
            padding: const EdgeInsets.symmetric(horizontal: 16),
            child: Row(
              children: [
                Expanded(
                  child: _MetricCard(
                    icon: Icons.savings_outlined,
                    iconColor: const Color(0xFF8B5CF6),
                    title: 'Total Invertido',
                    value: currencyFormat.format(summary.totalInvested),
                    subtitle: '${summary.totalProperties} propiedad${summary.totalProperties == 1 ? '' : 'es'}',
                  ),
                ),
                const SizedBox(width: 12),
                Expanded(
                  child: _MetricCard(
                    icon: Icons.trending_up_rounded,
                    iconColor: _PortfolioColors.accent,
                    title: 'Patrimonio',
                    value: currencyFormat.format(summary.totalEquity),
                    subtitle: '+${summary.totalAppreciationPct.toStringAsFixed(1)}%',
                  ),
                ),
              ],
            ),
          ),
        ),

        // Key Metrics - Row 2
        SliverToBoxAdapter(
          child: Padding(
            padding: const EdgeInsets.fromLTRB(16, 12, 16, 0),
            child: Row(
              children: [
                Expanded(
                  child: _MetricCard(
                    icon: Icons.payments_outlined,
                    iconColor: _PortfolioColors.positive,
                    title: 'Cash Flow',
                    value: currencyFormat.format(summary.monthlyCashFlow),
                    subtitle: '${summary.propertiesRented} alquilada${summary.propertiesRented == 1 ? '' : 's'}',
                  ),
                ),
                const SizedBox(width: 12),
                Expanded(
                  child: _MetricCard(
                    icon: Icons.percent_rounded,
                    iconColor: const Color(0xFFF59E0B),
                    title: 'ROI Promedio',
                    value: '${summary.averageRoi.toStringAsFixed(1)}%',
                    subtitle: 'anual',
                  ),
                ),
              ],
            ),
          ),
        ),

        // Properties Header
        const SliverToBoxAdapter(
          child: Padding(
            padding: EdgeInsets.fromLTRB(16, 24, 16, 12),
            child: Text(
              'Mis Propiedades',
              style: TextStyle(
                color: Colors.white,
                fontSize: 18,
                fontWeight: FontWeight.bold,
              ),
            ),
          ),
        ),

        // Properties List
        SliverList(
          delegate: SliverChildBuilderDelegate(
            (context, index) {
              final prop = summary.properties[index];
              return _PropertyCard(
                property: prop,
                currencyFormat: currencyFormat,
              );
            },
            childCount: summary.properties.length,
          ),
        ),

        // Bottom padding
        const SliverPadding(padding: EdgeInsets.only(bottom: 100)),
      ],
    );
  }

  Widget _buildErrorState(String error) {
    return Center(
      child: Padding(
        padding: const EdgeInsets.all(32),
        child: Column(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            const Icon(
              Icons.error_outline_rounded,
              size: 64,
              color: _PortfolioColors.negative,
            ),
            const SizedBox(height: 16),
            Text(
              error,
              textAlign: TextAlign.center,
              style: const TextStyle(color: Colors.white70),
            ),
            const SizedBox(height: 24),
            ElevatedButton(
              onPressed: () =>
                  ref.read(portfolioProvider.notifier).fetchPortfolio(),
              style: ElevatedButton.styleFrom(
                backgroundColor: _PortfolioColors.accent,
                foregroundColor: Colors.black,
              ),
              child: const Text('Reintentar'),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildEmptyState() {
    return Center(
      child: Padding(
        padding: const EdgeInsets.all(32),
        child: Column(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            Icon(
              Icons.apartment_rounded,
              size: 80,
              color: Colors.white.withOpacity(0.2),
            ),
            const SizedBox(height: 24),
            const Text(
              'Sin propiedades',
              style: TextStyle(
                color: Colors.white,
                fontSize: 20,
                fontWeight: FontWeight.bold,
              ),
            ),
            const SizedBox(height: 8),
            const Text(
              'Agrega tu primera propiedad para comenzar a rastrear tu portafolio de inversión.',
              textAlign: TextAlign.center,
              style: TextStyle(color: Colors.white54),
            ),
            const SizedBox(height: 32),
            ElevatedButton.icon(
              onPressed: () => context.push(RouteConstants.addPortfolioProperty),
              style: ElevatedButton.styleFrom(
                backgroundColor: _PortfolioColors.accent,
                foregroundColor: Colors.black,
                padding: const EdgeInsets.symmetric(horizontal: 24, vertical: 14),
              ),
              icon: const Icon(Icons.add),
              label: const Text(
                'Agregar Propiedad',
                style: TextStyle(fontWeight: FontWeight.bold),
              ),
            ),
          ],
        ),
      ),
    );
  }
}

// ============================================================================
// Color Constants
// ============================================================================

class _PortfolioColors {
  static const accent = Color(0xFF00D9A5); // Mint green (Robinhood-like)
  static const positive = Color(0xFF00D9A5);
  static const negative = Color(0xFFFF6B6B);
  static const cardBg = Color(0xFF1A1A1A);
  static const chartLine = Color(0xFF00D9A5);
  static const chartGradientStart = Color(0xFF00D9A5);
  static const chartGradientEnd = Color(0x0000D9A5);
}

// ============================================================================
// Projection Data Model
// ============================================================================

class _ProjectionPoint {
  final int year;
  final double value;
  final String label;

  _ProjectionPoint({
    required this.year,
    required this.value,
    required this.label,
  });
}

// ============================================================================
// Animated Value Widget
// ============================================================================

class _AnimatedValue extends StatefulWidget {
  final double value;
  final NumberFormat format;
  final TextStyle style;

  const _AnimatedValue({
    required this.value,
    required this.format,
    required this.style,
  });

  @override
  State<_AnimatedValue> createState() => _AnimatedValueState();
}

class _AnimatedValueState extends State<_AnimatedValue>
    with SingleTickerProviderStateMixin {
  late AnimationController _controller;
  late Animation<double> _animation;
  double _previousValue = 0;

  @override
  void initState() {
    super.initState();
    _controller = AnimationController(
      duration: const Duration(milliseconds: 1500),
      vsync: this,
    );
    _animation = Tween<double>(begin: 0, end: widget.value).animate(
      CurvedAnimation(parent: _controller, curve: Curves.easeOutCubic),
    );
    _controller.forward();
  }

  @override
  void didUpdateWidget(_AnimatedValue oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (oldWidget.value != widget.value) {
      _previousValue = _animation.value;
      _animation = Tween<double>(
        begin: _previousValue,
        end: widget.value,
      ).animate(
        CurvedAnimation(parent: _controller, curve: Curves.easeOutCubic),
      );
      _controller.forward(from: 0);
    }
  }

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return AnimatedBuilder(
      animation: _animation,
      builder: (context, child) {
        return Text(
          widget.format.format(_animation.value),
          style: widget.style,
        );
      },
    );
  }
}

// ============================================================================
// Period Selector
// ============================================================================

class _PeriodSelector extends StatelessWidget {
  final int selectedIndex;
  final ValueChanged<int> onChanged;

  const _PeriodSelector({
    required this.selectedIndex,
    required this.onChanged,
  });

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(4),
      decoration: BoxDecoration(
        color: Colors.white.withOpacity(0.05),
        borderRadius: BorderRadius.circular(8),
      ),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          _PeriodButton(
            label: '3A',
            isSelected: selectedIndex == 0,
            onTap: () => onChanged(0),
          ),
          _PeriodButton(
            label: '5A',
            isSelected: selectedIndex == 1,
            onTap: () => onChanged(1),
          ),
          _PeriodButton(
            label: '10A',
            isSelected: selectedIndex == 2,
            onTap: () => onChanged(2),
          ),
        ],
      ),
    );
  }
}

class _PeriodButton extends StatelessWidget {
  final String label;
  final bool isSelected;
  final VoidCallback onTap;

  const _PeriodButton({
    required this.label,
    required this.isSelected,
    required this.onTap,
  });

  @override
  Widget build(BuildContext context) {
    return GestureDetector(
      onTap: onTap,
      child: Container(
        padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
        decoration: BoxDecoration(
          color: isSelected ? _PortfolioColors.accent : Colors.transparent,
          borderRadius: BorderRadius.circular(6),
        ),
        child: Text(
          label,
          style: TextStyle(
            color: isSelected ? Colors.black : Colors.white54,
            fontSize: 12,
            fontWeight: FontWeight.w600,
          ),
        ),
      ),
    );
  }
}

// ============================================================================
// Projection Chart
// ============================================================================

class _ProjectionChart extends StatelessWidget {
  final List<_ProjectionPoint> projections;
  final int selectedPeriod;
  final NumberFormat currencyFormat;

  const _ProjectionChart({
    required this.projections,
    required this.selectedPeriod,
    required this.currencyFormat,
  });

  @override
  Widget build(BuildContext context) {
    // Filter projections based on selected period
    final maxYear = [3, 5, 10][selectedPeriod];
    final filteredProjections =
        projections.where((p) => p.year <= maxYear).toList();

    final minY = projections.first.value * 0.9;
    final maxY = filteredProjections.last.value * 1.1;
    
    // Prevent zero interval (happens when portfolio value is 0)
    final yRange = maxY - minY;
    final horizontalInterval = yRange > 0 ? yRange / 4 : 1.0;

    return LineChart(
      LineChartData(
        gridData: FlGridData(
          show: true,
          drawVerticalLine: false,
          horizontalInterval: horizontalInterval,
          getDrawingHorizontalLine: (value) {
            return FlLine(
              color: Colors.white.withOpacity(0.05),
              strokeWidth: 1,
            );
          },
        ),
        titlesData: FlTitlesData(
          show: true,
          rightTitles: const AxisTitles(
            sideTitles: SideTitles(showTitles: false),
          ),
          topTitles: const AxisTitles(
            sideTitles: SideTitles(showTitles: false),
          ),
          bottomTitles: AxisTitles(
            sideTitles: SideTitles(
              showTitles: true,
              reservedSize: 30,
              interval: 1,
              getTitlesWidget: (value, meta) {
                final index = value.toInt();
                if (index < 0 || index >= filteredProjections.length) {
                  return const SizedBox.shrink();
                }
                return Padding(
                  padding: const EdgeInsets.only(top: 8),
                  child: Text(
                    filteredProjections[index].label,
                    style: const TextStyle(
                      color: Colors.white38,
                      fontSize: 11,
                    ),
                  ),
                );
              },
            ),
          ),
          leftTitles: const AxisTitles(
            sideTitles: SideTitles(showTitles: false),
          ),
        ),
        borderData: FlBorderData(show: false),
        minX: 0,
        maxX: (filteredProjections.length - 1).toDouble(),
        minY: minY,
        maxY: maxY,
        lineTouchData: LineTouchData(
          enabled: true,
          touchTooltipData: LineTouchTooltipData(
            getTooltipColor: (spot) => const Color(0xFF2A2A2A),
            tooltipRoundedRadius: 8,
            getTooltipItems: (touchedSpots) {
              return touchedSpots.map((spot) {
                final index = spot.x.toInt();
                if (index >= filteredProjections.length) return null;
                final projection = filteredProjections[index];
                return LineTooltipItem(
                  '${projection.label}\n${currencyFormat.format(projection.value)}',
                  const TextStyle(
                    color: Colors.white,
                    fontWeight: FontWeight.w600,
                    fontSize: 12,
                  ),
                );
              }).toList();
            },
          ),
        ),
        lineBarsData: [
          LineChartBarData(
            spots: filteredProjections.asMap().entries.map((entry) {
              return FlSpot(entry.key.toDouble(), entry.value.value);
            }).toList(),
            isCurved: true,
            color: _PortfolioColors.chartLine,
            barWidth: 3,
            isStrokeCapRound: true,
            dotData: FlDotData(
              show: true,
              getDotPainter: (spot, percent, barData, index) {
                return FlDotCirclePainter(
                  radius: 5,
                  color: _PortfolioColors.chartLine,
                  strokeWidth: 2,
                  strokeColor: const Color(0xFF1A1A1A),
                );
              },
            ),
            belowBarData: BarAreaData(
              show: true,
              gradient: LinearGradient(
                begin: Alignment.topCenter,
                end: Alignment.bottomCenter,
                colors: [
                  _PortfolioColors.chartGradientStart.withOpacity(0.3),
                  _PortfolioColors.chartGradientEnd,
                ],
              ),
            ),
          ),
        ],
      ),
      duration: const Duration(milliseconds: 500),
      curve: Curves.easeInOutCubic,
    );
  }
}

// ============================================================================
// Projection Legend
// ============================================================================

class _ProjectionLegend extends StatelessWidget {
  final NumberFormat currencyFormat;
  final double growth10yr;
  final double growthPercent;

  const _ProjectionLegend({
    required this.currencyFormat,
    required this.growth10yr,
    required this.growthPercent,
  });

  @override
  Widget build(BuildContext context) {
    // Use API-provided values instead of local calculation

    return Container(
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        color: Colors.white.withOpacity(0.03),
        borderRadius: BorderRadius.circular(12),
      ),
      child: Row(
        children: [
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Text(
                  'Crecimiento proyectado (10A)',
                  style: TextStyle(
                    color: Colors.white38,
                    fontSize: 11,
                  ),
                ),
                const SizedBox(height: 4),
                Text(
                  '+${currencyFormat.format(growth10yr)}',
                  style: const TextStyle(
                    color: _PortfolioColors.positive,
                    fontSize: 16,
                    fontWeight: FontWeight.bold,
                  ),
                ),
              ],
            ),
          ),
          Container(
            width: 1,
            height: 40,
            color: Colors.white.withOpacity(0.1),
          ),
          Expanded(
            child: Padding(
              padding: const EdgeInsets.only(left: 16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const Text(
                    'Retorno total',
                    style: TextStyle(
                      color: Colors.white38,
                      fontSize: 11,
                    ),
                  ),
                  const SizedBox(height: 4),
                  Text(
                    '+${growthPercent.toStringAsFixed(0)}%',
                    style: const TextStyle(
                      color: _PortfolioColors.positive,
                      fontSize: 16,
                      fontWeight: FontWeight.bold,
                    ),
                  ),
                ],
              ),
            ),
          ),
        ],
      ),
    );
  }
}

// ============================================================================
// Metric Card
// ============================================================================

class _MetricCard extends StatelessWidget {
  final IconData icon;
  final Color iconColor;
  final String title;
  final String value;
  final String subtitle;

  const _MetricCard({
    required this.icon,
    required this.iconColor,
    required this.title,
    required this.value,
    required this.subtitle,
  });

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: _PortfolioColors.cardBg,
        borderRadius: BorderRadius.circular(16),
        border: Border.all(
          color: Colors.white.withOpacity(0.05),
        ),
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
            style: const TextStyle(
              color: Colors.white54,
              fontSize: 12,
            ),
          ),
          const SizedBox(height: 4),
          Text(
            value,
            style: const TextStyle(
              color: Colors.white,
              fontSize: 20,
              fontWeight: FontWeight.bold,
            ),
          ),
          Text(
            subtitle,
            style: const TextStyle(
              color: Colors.white38,
              fontSize: 11,
            ),
          ),
        ],
      ),
    );
  }
}

// ============================================================================
// Property Card
// ============================================================================

class _PropertyCard extends StatelessWidget {
  final dynamic property;
  final NumberFormat currencyFormat;

  const _PropertyCard({
    required this.property,
    required this.currencyFormat,
  });

  /// Safely parse a value to double (handles String, int, double, null)
  double _parseDouble(dynamic value) {
    if (value == null) return 0.0;
    if (value is double) return value;
    if (value is int) return value.toDouble();
    if (value is String) return double.tryParse(value) ?? 0.0;
    return 0.0;
  }

  /// Get status badge info based on purpose and rental status
  ({String label, Color color}) _getStatusBadge() {
    final isRented = property['is_rented'] == true;
    final purpose = property['purpose']?.toString().toLowerCase() ?? 'investment';

    if (isRented) {
      return (label: 'Alquilada', color: _PortfolioColors.positive);
    }
    if (purpose == 'primary_residence' || purpose == 'residence') {
      return (label: 'Residencia', color: const Color(0xFF3B82F6));
    }
    if (purpose == 'vacation') {
      return (label: 'Vacacional', color: const Color(0xFFF59E0B));
    }
    return (label: 'Inversión', color: Colors.white38);
  }

  @override
  Widget build(BuildContext context) {
    final title = property['title'] ?? property['name'] ?? 'Sin nombre';
    final value = _parseDouble(property['current_value'] ?? property['current_estimated_value']);
    final appreciation = _parseDouble(property['appreciation'] ?? property['appreciation_pct']);
    final appreciationAbsolute = _parseDouble(property['appreciation_absolute']);
    final isPositive = appreciation >= 0;
    final propertyId = property['id']?.toString() ?? '';

    // Location info
    final city = property['city']?.toString() ?? '';
    final province = property['province']?.toString() ?? '';
    final location = [city, province].where((s) => s.isNotEmpty).join(', ');

    // Cash flow (for rented properties)
    final isRented = property['is_rented'] == true;
    final monthlyCashFlow = _parseDouble(property['monthly_cash_flow']);

    // Status badge
    final badge = _getStatusBadge();

    return GestureDetector(
      onTap: () {
        if (propertyId.isNotEmpty) {
          context.push(RouteConstants.portfolioPropertyDetailPath(propertyId));
        }
      },
      child: Container(
        margin: const EdgeInsets.symmetric(horizontal: 16, vertical: 6),
        padding: const EdgeInsets.all(16),
        decoration: BoxDecoration(
          color: _PortfolioColors.cardBg,
          borderRadius: BorderRadius.circular(16),
          border: Border.all(
            color: Colors.white.withOpacity(0.05),
          ),
        ),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            // Top row: Title + Status Badge
            Row(
              children: [
                Expanded(
                  child: Text(
                    title,
                    style: const TextStyle(
                      color: Colors.white,
                      fontWeight: FontWeight.w600,
                      fontSize: 16,
                    ),
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                  ),
                ),
                const SizedBox(width: 8),
                Container(
                  padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
                  decoration: BoxDecoration(
                    color: badge.color.withOpacity(0.15),
                    borderRadius: BorderRadius.circular(6),
                  ),
                  child: Text(
                    badge.label,
                    style: TextStyle(
                      color: badge.color,
                      fontSize: 11,
                      fontWeight: FontWeight.w600,
                    ),
                  ),
                ),
              ],
            ),

            // Location row
            if (location.isNotEmpty) ...[
              const SizedBox(height: 4),
              Row(
                children: [
                  Icon(
                    Icons.location_on_outlined,
                    color: Colors.white38,
                    size: 14,
                  ),
                  const SizedBox(width: 4),
                  Expanded(
                    child: Text(
                      location,
                      style: const TextStyle(
                        color: Colors.white38,
                        fontSize: 12,
                      ),
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                    ),
                  ),
                ],
              ),
            ],

            const SizedBox(height: 12),

            // Bottom row: Value + Cash Flow + Appreciation
            Row(
              children: [
                // Current value
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        currencyFormat.format(value),
                        style: const TextStyle(
                          color: _PortfolioColors.accent,
                          fontWeight: FontWeight.bold,
                          fontSize: 18,
                        ),
                      ),
                      // Show cash flow if rented
                      if (isRented && monthlyCashFlow != 0) ...[
                        const SizedBox(height: 2),
                        Row(
                          children: [
                            Icon(
                              monthlyCashFlow >= 0
                                  ? Icons.arrow_upward_rounded
                                  : Icons.arrow_downward_rounded,
                              color: monthlyCashFlow >= 0
                                  ? _PortfolioColors.positive
                                  : _PortfolioColors.negative,
                              size: 12,
                            ),
                            const SizedBox(width: 2),
                            Text(
                              '${currencyFormat.format(monthlyCashFlow.abs())}/mes',
                              style: TextStyle(
                                color: monthlyCashFlow >= 0
                                    ? _PortfolioColors.positive
                                    : _PortfolioColors.negative,
                                fontSize: 11,
                                fontWeight: FontWeight.w500,
                              ),
                            ),
                          ],
                        ),
                      ],
                    ],
                  ),
                ),

                // Appreciation badge with absolute value
                Column(
                  crossAxisAlignment: CrossAxisAlignment.end,
                  children: [
                    Container(
                      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
                      decoration: BoxDecoration(
                        color: (isPositive
                                ? _PortfolioColors.positive
                                : _PortfolioColors.negative)
                            .withOpacity(0.15),
                        borderRadius: BorderRadius.circular(20),
                      ),
                      child: Row(
                        mainAxisSize: MainAxisSize.min,
                        children: [
                          Icon(
                            isPositive
                                ? Icons.arrow_upward_rounded
                                : Icons.arrow_downward_rounded,
                            color: isPositive
                                ? _PortfolioColors.positive
                                : _PortfolioColors.negative,
                            size: 14,
                          ),
                          const SizedBox(width: 4),
                          Text(
                            '${isPositive ? '+' : ''}${appreciation.toStringAsFixed(1)}%',
                            style: TextStyle(
                              color: isPositive
                                  ? _PortfolioColors.positive
                                  : _PortfolioColors.negative,
                              fontWeight: FontWeight.bold,
                              fontSize: 12,
                            ),
                          ),
                        ],
                      ),
                    ),
                    // Absolute appreciation value
                    if (appreciationAbsolute != 0) ...[
                      const SizedBox(height: 4),
                      Text(
                        '${isPositive ? '+' : ''}${currencyFormat.format(appreciationAbsolute)}',
                        style: TextStyle(
                          color: isPositive
                              ? _PortfolioColors.positive.withOpacity(0.7)
                              : _PortfolioColors.negative.withOpacity(0.7),
                          fontSize: 11,
                          fontWeight: FontWeight.w500,
                        ),
                      ),
                    ],
                  ],
                ),
              ],
            ),
          ],
        ),
      ),
    );
  }
}
