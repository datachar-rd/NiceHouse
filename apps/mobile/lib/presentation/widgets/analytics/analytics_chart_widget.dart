import 'package:flutter/material.dart';

import '../../providers/analytics_provider.dart';

class AnalyticsChartWidget extends StatelessWidget {
  final List<DailyTrend> trends;
  final String title;
  final Color primaryColor;
  final Color secondaryColor;
  final bool showSecondaryData;

  const AnalyticsChartWidget({
    super.key,
    required this.trends,
    required this.title,
    this.primaryColor = Colors.blue,
    this.secondaryColor = Colors.orange,
    this.showSecondaryData = false,
  });

  @override
  Widget build(BuildContext context) {
    if (trends.isEmpty) {
      return Container(
        height: 200,
        padding: const EdgeInsets.all(16),
        decoration: BoxDecoration(
          color: Colors.white,
          borderRadius: BorderRadius.circular(12),
          boxShadow: [
            BoxShadow(
              color: Colors.grey.withOpacity(0.1),
              spreadRadius: 1,
              blurRadius: 4,
              offset: const Offset(0, 2),
            ),
          ],
        ),
        child: const Center(child: Text('No data available')),
      );
    }

    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(12),
        boxShadow: [
          BoxShadow(
            color: Colors.grey.withOpacity(0.1),
            spreadRadius: 1,
            blurRadius: 4,
            offset: const Offset(0, 2),
          ),
        ],
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            title,
            style: Theme.of(
              context,
            ).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.w600),
          ),
          const SizedBox(height: 16),
          if (showSecondaryData) _buildLegend(context),
          const SizedBox(height: 16),
          SizedBox(height: 150, child: _buildChart(context)),
        ],
      ),
    );
  }

  Widget _buildLegend(BuildContext context) {
    return Row(
      mainAxisAlignment: MainAxisAlignment.center,
      children: [
        _buildLegendItem(context, 'Views', primaryColor),
        const SizedBox(width: 24),
        _buildLegendItem(context, 'Tours', secondaryColor),
      ],
    );
  }

  Widget _buildLegendItem(BuildContext context, String label, Color color) {
    return Row(
      mainAxisSize: MainAxisSize.min,
      children: [
        Container(
          width: 12,
          height: 12,
          decoration: BoxDecoration(
            color: color,
            borderRadius: BorderRadius.circular(2),
          ),
        ),
        const SizedBox(width: 4),
        Text(label, style: Theme.of(context).textTheme.bodySmall),
      ],
    );
  }

  Widget _buildChart(BuildContext context) {
    final maxViews = trends.map((t) => t.views).reduce((a, b) => a > b ? a : b);
    final maxTours = showSecondaryData
        ? trends.map((t) => t.tourRequests).reduce((a, b) => a > b ? a : b)
        : 0;

    return Row(
      crossAxisAlignment: CrossAxisAlignment.end,
      mainAxisAlignment: MainAxisAlignment.spaceEvenly,
      children: trends.map((trend) {
        final viewHeight = maxViews > 0 ? (trend.views / maxViews * 120) : 0.0;
        final tourHeight = showSecondaryData && maxTours > 0
            ? (trend.tourRequests / maxTours * 120)
            : 0.0;

        return Column(
          mainAxisAlignment: MainAxisAlignment.end,
          children: [
            if (showSecondaryData)
              Row(
                mainAxisSize: MainAxisSize.min,
                crossAxisAlignment: CrossAxisAlignment.end,
                children: [
                  Container(
                    width: 8,
                    height: viewHeight,
                    decoration: BoxDecoration(
                      color: primaryColor,
                      borderRadius: BorderRadius.circular(4),
                    ),
                  ),
                  const SizedBox(width: 2),
                  Container(
                    width: 8,
                    height: tourHeight,
                    decoration: BoxDecoration(
                      color: secondaryColor,
                      borderRadius: BorderRadius.circular(4),
                    ),
                  ),
                ],
              )
            else
              Container(
                width: 16,
                height: viewHeight,
                decoration: BoxDecoration(
                  color: primaryColor,
                  borderRadius: BorderRadius.circular(4),
                ),
              ),
            const SizedBox(height: 8),
            Text(
              _formatDate(trend.date),
              style: Theme.of(
                context,
              ).textTheme.bodySmall?.copyWith(fontSize: 10),
            ),
          ],
        );
      }).toList(),
    );
  }

  String _formatDate(String dateStr) {
    try {
      final date = DateTime.parse(dateStr);
      return '${date.day}/${date.month}';
    } catch (e) {
      return dateStr;
    }
  }
}
