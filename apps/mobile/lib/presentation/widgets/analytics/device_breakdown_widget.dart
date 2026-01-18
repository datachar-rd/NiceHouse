import 'package:flutter/material.dart';

class DeviceBreakdownWidget extends StatelessWidget {
  final Map<String, int> viewsByDevice;
  final String title;

  const DeviceBreakdownWidget({
    super.key,
    required this.viewsByDevice,
    this.title = 'Views by Device',
  });

  @override
  Widget build(BuildContext context) {
    if (viewsByDevice.isEmpty) {
      return const SizedBox.shrink();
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
          ...viewsByDevice.entries.map((entry) {
            final total = viewsByDevice.values.fold(0, (a, b) => a + b);
            final percentage = total > 0 ? (entry.value / total * 100) : 0.0;

            return _buildDeviceItem(
              context,
              entry.key,
              entry.value,
              percentage,
            );
          }).toList(),
        ],
      ),
    );
  }

  Widget _buildDeviceItem(
    BuildContext context,
    String device,
    int views,
    double percentage,
  ) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 8),
      child: Row(
        children: [
          Icon(
            _getDeviceIcon(device),
            color: _getDeviceColor(device),
            size: 24,
          ),
          const SizedBox(width: 12),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  mainAxisAlignment: MainAxisAlignment.spaceBetween,
                  children: [
                    Text(
                      _getDeviceLabel(device),
                      style: Theme.of(context).textTheme.bodyMedium?.copyWith(
                        fontWeight: FontWeight.w500,
                      ),
                    ),
                    Text(
                      '${percentage.toStringAsFixed(1)}%',
                      style: Theme.of(context).textTheme.bodyMedium?.copyWith(
                        fontWeight: FontWeight.w600,
                        color: _getDeviceColor(device),
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 4),
                Row(
                  mainAxisAlignment: MainAxisAlignment.spaceBetween,
                  children: [
                    Expanded(
                      child: LinearProgressIndicator(
                        value: percentage / 100,
                        backgroundColor: Colors.grey.shade200,
                        valueColor: AlwaysStoppedAnimation<Color>(
                          _getDeviceColor(device),
                        ),
                      ),
                    ),
                    const SizedBox(width: 8),
                    Text(
                      _formatNumber(views),
                      style: Theme.of(context).textTheme.bodySmall?.copyWith(
                        color: Colors.grey.shade600,
                      ),
                    ),
                  ],
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  IconData _getDeviceIcon(String device) {
    switch (device.toLowerCase()) {
      case 'mobile':
        return Icons.phone_android;
      case 'tablet':
        return Icons.tablet;
      case 'desktop':
        return Icons.computer;
      default:
        return Icons.devices;
    }
  }

  Color _getDeviceColor(String device) {
    switch (device.toLowerCase()) {
      case 'mobile':
        return Colors.blue;
      case 'tablet':
        return Colors.green;
      case 'desktop':
        return Colors.orange;
      default:
        return Colors.grey;
    }
  }

  String _getDeviceLabel(String device) {
    switch (device.toLowerCase()) {
      case 'mobile':
        return 'Mobile';
      case 'tablet':
        return 'Tablet';
      case 'desktop':
        return 'Desktop';
      default:
        return device;
    }
  }

  String _formatNumber(int number) {
    if (number >= 1000000) {
      return '${(number / 1000000).toStringAsFixed(1)}M';
    } else if (number >= 1000) {
      return '${(number / 1000).toStringAsFixed(1)}K';
    }
    return number.toString();
  }
}

class DeviceBreakdownPieWidget extends StatelessWidget {
  final Map<String, int> viewsByDevice;
  final double size;

  const DeviceBreakdownPieWidget({
    super.key,
    required this.viewsByDevice,
    this.size = 120,
  });

  @override
  Widget build(BuildContext context) {
    if (viewsByDevice.isEmpty) {
      return SizedBox(
        width: size,
        height: size,
        child: const Center(child: Text('No data')),
      );
    }

    final total = viewsByDevice.values.fold(0, (a, b) => a + b);

    return Container(
      width: size,
      height: size,
      child: CustomPaint(
        painter: _PieChartPainter(viewsByDevice, total),
        child: Center(
          child: Column(
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              Text(
                _formatNumber(total),
                style: Theme.of(
                  context,
                ).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.bold),
              ),
              Text(
                'Total Views',
                style: Theme.of(
                  context,
                ).textTheme.bodySmall?.copyWith(color: Colors.grey.shade600),
              ),
            ],
          ),
        ),
      ),
    );
  }

  String _formatNumber(int number) {
    if (number >= 1000000) {
      return '${(number / 1000000).toStringAsFixed(1)}M';
    } else if (number >= 1000) {
      return '${(number / 1000).toStringAsFixed(1)}K';
    }
    return number.toString();
  }
}

class _PieChartPainter extends CustomPainter {
  final Map<String, int> data;
  final int total;

  _PieChartPainter(this.data, this.total);

  @override
  void paint(Canvas canvas, Size size) {
    final center = Offset(size.width / 2, size.height / 2);
    final radius = size.width / 2 - 10;

    double startAngle = -90 * (3.14159 / 180); // Start from top

    for (final entry in data.entries) {
      final percentage = entry.value / total;
      final sweepAngle = percentage * 2 * 3.14159;

      final paint = Paint()
        ..color = _getDeviceColor(entry.key)
        ..style = PaintingStyle.fill;

      canvas.drawArc(
        Rect.fromCircle(center: center, radius: radius),
        startAngle,
        sweepAngle,
        true,
        paint,
      );

      startAngle += sweepAngle;
    }

    // Draw inner circle for donut effect
    final innerPaint = Paint()
      ..color = Colors.white
      ..style = PaintingStyle.fill;

    canvas.drawCircle(center, radius * 0.6, innerPaint);
  }

  Color _getDeviceColor(String device) {
    switch (device.toLowerCase()) {
      case 'mobile':
        return Colors.blue;
      case 'tablet':
        return Colors.green;
      case 'desktop':
        return Colors.orange;
      default:
        return Colors.grey;
    }
  }

  @override
  bool shouldRepaint(covariant CustomPainter oldDelegate) => true;
}
