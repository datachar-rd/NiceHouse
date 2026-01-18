import 'package:flutter_riverpod/flutter_riverpod.dart';
import '../../data/services/api_service.dart';
import '../../core/utils/app_logger.dart';

/// Safely parse a value to double (handles String, int, double, null)
double _parseDouble(dynamic value) {
  if (value == null) return 0.0;
  if (value is double) return value;
  if (value is int) return value.toDouble();
  if (value is String) return double.tryParse(value) ?? 0.0;
  return 0.0;
}

/// Safely parse a value to int (handles String, int, double, null)
int _parseInt(dynamic value) {
  if (value == null) return 0;
  if (value is int) return value;
  if (value is double) return value.toInt();
  if (value is String) return int.tryParse(value) ?? 0;
  return 0;
}

/// Safely parse a nullable double (returns null if value is null)
double? _parseNullableDouble(dynamic value) {
  if (value == null) return null;
  if (value is double) return value;
  if (value is int) return value.toDouble();
  if (value is String) return double.tryParse(value);
  return null;
}

// Simple model classes for the UI (we can expand these later or move to data/models)
class PortfolioSummary {
  final int totalProperties;
  final int propertiesRented;
  final double totalValue;
  final double totalInvested;
  final double totalEquity;
  final double totalAppreciationPct;
  final double monthlyCashFlow;
  final double averageRoi;
  final List<dynamic> properties;

  // Portfolio value projections from API
  final double? value3yrProjection;
  final double? value5yrProjection;
  final double? value10yrProjection;
  final double? projectionRateUsed;

  // 10-year growth metrics (calculated by API)
  final double? totalGrowth10yr;
  final double? totalGrowth10yrPct;

  PortfolioSummary({
    this.totalProperties = 0,
    this.propertiesRented = 0,
    this.totalValue = 0.0,
    this.totalInvested = 0.0,
    this.totalEquity = 0.0,
    this.totalAppreciationPct = 0.0,
    this.monthlyCashFlow = 0.0,
    this.averageRoi = 0.0,
    this.properties = const [],
    this.value3yrProjection,
    this.value5yrProjection,
    this.value10yrProjection,
    this.projectionRateUsed,
    this.totalGrowth10yr,
    this.totalGrowth10yrPct,
  });

  factory PortfolioSummary.fromJson(Map<String, dynamic> json) {
    return PortfolioSummary(
      totalProperties: _parseInt(json['total_properties']),
      propertiesRented: _parseInt(json['properties_rented']),
      // Use correct API field names
      totalValue: _parseDouble(json['total_current_value']),
      totalInvested: _parseDouble(json['total_invested']),
      totalEquity: _parseDouble(json['total_current_value']),
      totalAppreciationPct: _parseDouble(json['total_appreciation_pct']),
      monthlyCashFlow: _parseDouble(json['total_monthly_cash_flow']),
      averageRoi: _parseDouble(json['avg_annual_roi']),
      properties: json['properties'] ?? [],
      // Parse projection fields
      value3yrProjection: _parseNullableDouble(json['value_3yr_projection']),
      value5yrProjection: _parseNullableDouble(json['value_5yr_projection']),
      value10yrProjection: _parseNullableDouble(json['value_10yr_projection']),
      projectionRateUsed: _parseNullableDouble(json['projection_rate_used']),
      // Parse 10-year growth metrics
      totalGrowth10yr: _parseNullableDouble(json['total_growth_10yr']),
      totalGrowth10yrPct: _parseNullableDouble(json['total_growth_10yr_pct']),
    );
  }
}

class PortfolioState {
  final bool loading;
  final String? error;
  final PortfolioSummary? summary;

  const PortfolioState({
    this.loading = false,
    this.error,
    this.summary,
  });

  PortfolioState copyWith({
    bool? loading,
    String? error,
    PortfolioSummary? summary,
  }) {
    return PortfolioState(
      loading: loading ?? this.loading,
      error: error,
      summary: summary ?? this.summary,
    );
  }
}

class PortfolioNotifier extends StateNotifier<PortfolioState> {
  PortfolioNotifier() : super(const PortfolioState());

  final _api = ApiService.instance;

  Future<void> fetchPortfolio() async {
    state = state.copyWith(loading: true, error: null);
    try {
      final res = await _api.get('/portfolio/');
      final summary = PortfolioSummary.fromJson(res.data);
      state = state.copyWith(loading: false, summary: summary);
    } catch (e) {
      final msg = ApiService.getErrorMessage(e);
      AppLogger.error('Fetch portfolio failed', e);
      state = state.copyWith(loading: false, error: msg);
    }
  }

  Future<bool> createProperty(Map<String, dynamic> data) async {
    state = state.copyWith(loading: true, error: null);
    try {
      await _api.post('/portfolio/properties', data: data);
      // Refresh the portfolio after creating
      await fetchPortfolio();
      return true;
    } catch (e) {
      final msg = ApiService.getErrorMessage(e);
      AppLogger.error('Create portfolio property failed', e);
      state = state.copyWith(loading: false, error: msg);
      return false;
    }
  }

  Future<bool> updateProperty(String id, Map<String, dynamic> data) async {
    state = state.copyWith(loading: true, error: null);
    try {
      await _api.put('/portfolio/properties/$id', data: data);
      await fetchPortfolio();
      return true;
    } catch (e) {
      final msg = ApiService.getErrorMessage(e);
      AppLogger.error('Update portfolio property failed', e);
      state = state.copyWith(loading: false, error: msg);
      return false;
    }
  }

  Future<bool> deleteProperty(String id) async {
    state = state.copyWith(loading: true, error: null);
    try {
      await _api.delete('/portfolio/properties/$id');
      await fetchPortfolio();
      return true;
    } catch (e) {
      final msg = ApiService.getErrorMessage(e);
      AppLogger.error('Delete portfolio property failed', e);
      state = state.copyWith(loading: false, error: msg);
      return false;
    }
  }

  /// Get a single portfolio property with full details and metrics
  Future<Map<String, dynamic>?> getProperty(String id) async {
    try {
      final res = await _api.get('/portfolio/properties/$id');
      return res.data as Map<String, dynamic>;
    } catch (e) {
      final msg = ApiService.getErrorMessage(e);
      AppLogger.error('Get portfolio property failed', e);
      state = state.copyWith(error: msg);
      return null;
    }
  }

  /// Refresh metrics for a portfolio property without changing data
  Future<Map<String, dynamic>?> refreshPropertyMetrics(String id) async {
    try {
      final res = await _api.post('/portfolio/properties/$id/refresh-metrics');
      // Also refresh the portfolio list to update summary metrics
      await fetchPortfolio();
      return res.data as Map<String, dynamic>;
    } catch (e) {
      final msg = ApiService.getErrorMessage(e);
      AppLogger.error('Refresh portfolio property metrics failed', e);
      state = state.copyWith(error: msg);
      return null;
    }
  }
}

final portfolioProvider =
    StateNotifierProvider<PortfolioNotifier, PortfolioState>((ref) {
  return PortfolioNotifier();
});
