import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../core/utils/app_logger.dart';
import '../../data/services/api_service.dart';

// Analytics data models
class PropertyPerformanceMetrics {
  final int totalViews;
  final int uniqueViews;
  final int tourRequests;
  final int contactRequests;
  final int favoritesAdded;
  final int shares;
  final double conversionRate;
  final int avgViewDuration;

  const PropertyPerformanceMetrics({
    required this.totalViews,
    required this.uniqueViews,
    required this.tourRequests,
    required this.contactRequests,
    required this.favoritesAdded,
    required this.shares,
    required this.conversionRate,
    required this.avgViewDuration,
  });

  factory PropertyPerformanceMetrics.fromJson(Map<String, dynamic> json) {
    return PropertyPerformanceMetrics(
      totalViews: json['total_views'] ?? 0,
      uniqueViews: json['unique_views'] ?? 0,
      tourRequests: json['tour_requests'] ?? 0,
      contactRequests: json['contact_requests'] ?? 0,
      favoritesAdded: json['favorites_added'] ?? 0,
      shares: json['shares'] ?? 0,
      conversionRate: (json['conversion_rate'] ?? 0.0).toDouble(),
      avgViewDuration: json['avg_view_duration'] ?? 0,
    );
  }
}

class DailyTrend {
  final String date;
  final int views;
  final int uniqueViews;
  final int tourRequests;
  final double conversionRate;

  const DailyTrend({
    required this.date,
    required this.views,
    required this.uniqueViews,
    required this.tourRequests,
    required this.conversionRate,
  });

  factory DailyTrend.fromJson(Map<String, dynamic> json) {
    return DailyTrend(
      date: json['date'] ?? '',
      views: json['views'] ?? 0,
      uniqueViews: json['unique_views'] ?? 0,
      tourRequests: json['tour_requests'] ?? 0,
      conversionRate: (json['conversion_rate'] ?? 0.0).toDouble(),
    );
  }
}

class PropertyPerformanceData {
  final String propertyId;
  final PropertyPerformanceMetrics metrics;
  final List<DailyTrend> dailyTrends;

  const PropertyPerformanceData({
    required this.propertyId,
    required this.metrics,
    required this.dailyTrends,
  });

  factory PropertyPerformanceData.fromJson(Map<String, dynamic> json) {
    return PropertyPerformanceData(
      propertyId: json['property_id'] ?? '',
      metrics: PropertyPerformanceMetrics.fromJson(json['metrics'] ?? {}),
      dailyTrends: (json['daily_trends'] as List<dynamic>? ?? [])
          .map((trend) => DailyTrend.fromJson(trend))
          .toList(),
    );
  }
}

class DashboardSummary {
  final int totalProperties;
  final int totalViews;
  final int totalTourRequests;
  final int totalMessages;
  final double avgConversionRate;
  final List<Map<String, dynamic>> topPerformingProperties;
  final Map<String, int> viewsByDevice;
  final List<DailyTrend> recentTrends;

  const DashboardSummary({
    required this.totalProperties,
    required this.totalViews,
    required this.totalTourRequests,
    required this.totalMessages,
    required this.avgConversionRate,
    required this.topPerformingProperties,
    required this.viewsByDevice,
    required this.recentTrends,
  });

  factory DashboardSummary.fromJson(Map<String, dynamic> json) {
    return DashboardSummary(
      totalProperties: json['total_properties'] ?? 0,
      totalViews: json['total_views'] ?? 0,
      totalTourRequests: json['total_tour_requests'] ?? 0,
      totalMessages: json['total_messages'] ?? 0,
      avgConversionRate: (json['avg_conversion_rate'] ?? 0.0).toDouble(),
      topPerformingProperties:
          (json['top_performing_properties'] as List<dynamic>? ?? [])
              .map((prop) => prop as Map<String, dynamic>)
              .toList(),
      viewsByDevice: Map<String, int>.from(json['views_by_device'] ?? {}),
      recentTrends: (json['recent_trends'] as List<dynamic>? ?? [])
          .map((trend) => DailyTrend.fromJson(trend))
          .toList(),
    );
  }
}

// Analytics state classes
class AnalyticsState {
  final bool loading;
  final String? error;
  final DashboardSummary? dashboardSummary;
  final Map<String, PropertyPerformanceData> propertyPerformance;

  const AnalyticsState({
    this.loading = false,
    this.error,
    this.dashboardSummary,
    this.propertyPerformance = const {},
  });

  AnalyticsState copyWith({
    bool? loading,
    String? error,
    DashboardSummary? dashboardSummary,
    Map<String, PropertyPerformanceData>? propertyPerformance,
  }) {
    return AnalyticsState(
      loading: loading ?? this.loading,
      error: error,
      dashboardSummary: dashboardSummary ?? this.dashboardSummary,
      propertyPerformance: propertyPerformance ?? this.propertyPerformance,
    );
  }
}

class AnalyticsNotifier extends StateNotifier<AnalyticsState> {
  AnalyticsNotifier() : super(const AnalyticsState());

  final _api = ApiService.instance;

  Future<void> loadDashboardSummary() async {
    state = state.copyWith(loading: true, error: null);
    try {
      final response = await _api.get('/analytics/dashboard/summary');
      final summary = DashboardSummary.fromJson(response.data);
      state = state.copyWith(loading: false, dashboardSummary: summary);
    } catch (e) {
      final msg = ApiService.getErrorMessage(e);
      AppLogger.error('Load dashboard summary failed', e);
      state = state.copyWith(loading: false, error: msg);
    }
  }

  Future<void> loadPropertyPerformance(
    String propertyId, {
    DateTime? startDate,
    DateTime? endDate,
  }) async {
    state = state.copyWith(loading: true, error: null);
    try {
      final queryParams = <String, dynamic>{};
      if (startDate != null) {
        queryParams['start_date'] = startDate.toIso8601String();
      }
      if (endDate != null) {
        queryParams['end_date'] = endDate.toIso8601String();
      }

      final response = await _api.get(
        '/analytics/properties/$propertyId/performance',
        queryParameters: queryParams,
      );

      final performanceData = PropertyPerformanceData.fromJson(response.data);
      final updatedPerformance = Map<String, PropertyPerformanceData>.from(
        state.propertyPerformance,
      );
      updatedPerformance[propertyId] = performanceData;

      state = state.copyWith(
        loading: false,
        propertyPerformance: updatedPerformance,
      );
    } catch (e) {
      final msg = ApiService.getErrorMessage(e);
      AppLogger.error('Load property performance failed', e);
      state = state.copyWith(loading: false, error: msg);
    }
  }

  void clearError() {
    state = state.copyWith(error: null);
  }

  void reset() {
    state = const AnalyticsState();
  }
}

final analyticsProvider =
    StateNotifierProvider<AnalyticsNotifier, AnalyticsState>((ref) {
      return AnalyticsNotifier();
    });

// Individual property performance provider
final propertyPerformanceProvider =
    FutureProvider.family<PropertyPerformanceData?, String>((
      ref,
      propertyId,
    ) async {
      final api = ApiService.instance;
      try {
        final response = await api.get(
          '/analytics/properties/$propertyId/performance',
        );
        return PropertyPerformanceData.fromJson(response.data);
      } catch (e) {
        AppLogger.error(
          'Failed to load property performance for $propertyId',
          e,
        );
        return null;
      }
    });

// Dashboard summary provider
final dashboardSummaryProvider = FutureProvider<DashboardSummary?>((ref) async {
  final api = ApiService.instance;
  try {
    final response = await api.get('/analytics/dashboard/summary');
    return DashboardSummary.fromJson(response.data);
  } catch (e) {
    AppLogger.error('Failed to load dashboard summary', e);
    return null;
  }
});
