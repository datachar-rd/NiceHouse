import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../../providers/tour_provider.dart';
import '../../../data/models/tour.dart';
import 'tour_feedback_screen.dart';

class UserToursScreen extends StatefulWidget {
  const UserToursScreen({Key? key}) : super(key: key);

  @override
  State<UserToursScreen> createState() => _UserToursScreenState();
}

class _UserToursScreenState extends State<UserToursScreen>
    with SingleTickerProviderStateMixin {
  late TabController _tabController;

  @override
  void initState() {
    super.initState();
    _tabController = TabController(length: 3, vsync: this);
    WidgetsBinding.instance.addPostFrameCallback((_) {
      Provider.of<TourProvider>(context, listen: false).loadUserTours();
    });
  }

  @override
  void dispose() {
    _tabController.dispose();
    super.dispose();
  }

  Color _getStatusColor(TourStatus status) {
    switch (status) {
      case TourStatus.pending:
        return Colors.orange;
      case TourStatus.confirmed:
        return Colors.green;
      case TourStatus.cancelled:
        return Colors.red;
      case TourStatus.completed:
        return Colors.blue;
      default:
        return Colors.grey;
    }
  }

  String _getStatusText(TourStatus status) {
    switch (status) {
      case TourStatus.pending:
        return 'Pendiente';
      case TourStatus.confirmed:
        return 'Confirmado';
      case TourStatus.cancelled:
        return 'Cancelado';
      case TourStatus.completed:
        return 'Completado';
      default:
        return 'Desconocido';
    }
  }

  Widget _buildTourCard(Tour tour) {
    return Card(
      margin: const EdgeInsets.symmetric(horizontal: 16, vertical: 8),
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            // Header
            Row(
              mainAxisAlignment: MainAxisAlignment.spaceBetween,
              children: [
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        tour.propertyTitle ?? 'Propiedad',
                        style: const TextStyle(
                          fontSize: 16,
                          fontWeight: FontWeight.bold,
                        ),
                      ),
                      const SizedBox(height: 4),
                      Row(
                        children: [
                          const Icon(
                            Icons.location_on,
                            size: 14,
                            color: Colors.grey,
                          ),
                          const SizedBox(width: 4),
                          Expanded(
                            child: Text(
                              tour.propertyAddress ?? '',
                              style: TextStyle(
                                fontSize: 12,
                                color: Colors.grey[600],
                              ),
                            ),
                          ),
                        ],
                      ),
                    ],
                  ),
                ),
                Container(
                  padding: const EdgeInsets.symmetric(
                    horizontal: 8,
                    vertical: 4,
                  ),
                  decoration: BoxDecoration(
                    color: _getStatusColor(tour.status).withOpacity(0.1),
                    borderRadius: BorderRadius.circular(12),
                  ),
                  child: Text(
                    _getStatusText(tour.status),
                    style: TextStyle(
                      fontSize: 12,
                      color: _getStatusColor(tour.status),
                      fontWeight: FontWeight.w600,
                    ),
                  ),
                ),
              ],
            ),

            const SizedBox(height: 12),

            // Tour Details
            Row(
              children: [
                Icon(
                  tour.tourType == TourType.virtual
                      ? Icons.videocam
                      : Icons.location_on,
                  size: 16,
                  color: tour.tourType == TourType.virtual
                      ? Colors.blue
                      : Colors.green,
                ),
                const SizedBox(width: 8),
                Text(
                  tour.tourType == TourType.virtual
                      ? 'Tour Virtual'
                      : 'Tour Presencial',
                  style: const TextStyle(fontSize: 14),
                ),
                const SizedBox(width: 16),
                const Icon(Icons.access_time, size: 16, color: Colors.grey),
                const SizedBox(width: 4),
                Text(
                  '${tour.durationMinutes} min',
                  style: const TextStyle(fontSize: 14),
                ),
              ],
            ),

            const SizedBox(height: 8),

            // Schedule
            Row(
              children: [
                const Icon(Icons.calendar_today, size: 16, color: Colors.grey),
                const SizedBox(width: 8),
                Text(
                  '${tour.scheduledAt.day}/${tour.scheduledAt.month}/${tour.scheduledAt.year} - ${tour.scheduledAt.hour.toString().padLeft(2, '0')}:${tour.scheduledAt.minute.toString().padLeft(2, '0')}',
                  style: const TextStyle(fontSize: 14),
                ),
              ],
            ),

            const SizedBox(height: 12),

            // Owner Info
            Container(
              padding: const EdgeInsets.all(12),
              decoration: BoxDecoration(
                color: Colors.grey[50],
                borderRadius: BorderRadius.circular(8),
              ),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const Text(
                    'Propietario/Agente',
                    style: TextStyle(fontSize: 12, fontWeight: FontWeight.w600),
                  ),
                  const SizedBox(height: 4),
                  Text(
                    tour.ownerName ?? 'Propietario',
                    style: const TextStyle(fontSize: 14),
                  ),
                ],
              ),
            ),

            // Notes
            if (tour.requesterNotes != null &&
                tour.requesterNotes!.isNotEmpty) ...[
              const SizedBox(height: 12),
              const Text(
                'Mis notas:',
                style: TextStyle(fontSize: 12, fontWeight: FontWeight.w600),
              ),
              const SizedBox(height: 4),
              Text(
                tour.requesterNotes!,
                style: TextStyle(fontSize: 12, color: Colors.grey[600]),
              ),
            ],

            if (tour.ownerNotes != null && tour.ownerNotes!.isNotEmpty) ...[
              const SizedBox(height: 8),
              const Text(
                'Notas del propietario:',
                style: TextStyle(fontSize: 12, fontWeight: FontWeight.w600),
              ),
              const SizedBox(height: 4),
              Text(
                tour.ownerNotes!,
                style: TextStyle(fontSize: 12, color: Colors.grey[600]),
              ),
            ],

            // Meeting Link for Virtual Tours
            if (tour.tourType == TourType.virtual &&
                tour.meetingLink != null &&
                tour.status == TourStatus.confirmed) ...[
              const SizedBox(height: 12),
              Container(
                padding: const EdgeInsets.all(12),
                decoration: BoxDecoration(
                  color: Colors.blue[50],
                  borderRadius: BorderRadius.circular(8),
                ),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    const Text(
                      'Enlace de reunión:',
                      style: TextStyle(
                        fontSize: 12,
                        fontWeight: FontWeight.w600,
                      ),
                    ),
                    const SizedBox(height: 4),
                    Text(
                      tour.meetingLink!,
                      style: const TextStyle(fontSize: 12, color: Colors.blue),
                    ),
                  ],
                ),
              ),
            ],

            // Cancellation reason
            if (tour.status == TourStatus.cancelled &&
                tour.cancellationReason != null) ...[
              const SizedBox(height: 12),
              Container(
                padding: const EdgeInsets.all(12),
                decoration: BoxDecoration(
                  color: Colors.red[50],
                  borderRadius: BorderRadius.circular(8),
                ),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    const Text(
                      'Motivo de cancelación:',
                      style: TextStyle(
                        fontSize: 12,
                        fontWeight: FontWeight.w600,
                      ),
                    ),
                    const SizedBox(height: 4),
                    Text(
                      tour.cancellationReason!,
                      style: const TextStyle(fontSize: 12, color: Colors.red),
                    ),
                  ],
                ),
              ),
            ],

            const SizedBox(height: 16),

            // Actions
            _buildActionButtons(tour),
          ],
        ),
      ),
    );
  }

  Widget _buildActionButtons(Tour tour) {
    switch (tour.status) {
      case TourStatus.pending:
        return Row(
          children: [
            Expanded(
              child: OutlinedButton(
                onPressed: () => _cancelTour(tour),
                style: OutlinedButton.styleFrom(foregroundColor: Colors.red),
                child: const Text('Cancelar Solicitud'),
              ),
            ),
          ],
        );

      case TourStatus.confirmed:
        return Row(
          children: [
            if (tour.tourType == TourType.virtual && tour.meetingLink != null)
              Expanded(
                child: ElevatedButton.icon(
                  onPressed: () => _joinVirtualTour(tour),
                  icon: const Icon(Icons.videocam),
                  label: const Text('Unirse al Tour'),
                ),
              ),
            if (tour.tourType == TourType.virtual && tour.meetingLink != null)
              const SizedBox(width: 8),
            Expanded(
              child: OutlinedButton(
                onPressed: () => _cancelTour(tour),
                style: OutlinedButton.styleFrom(foregroundColor: Colors.red),
                child: const Text('Cancelar'),
              ),
            ),
          ],
        );

      case TourStatus.completed:
        return Row(
          children: [
            Expanded(
              child: ElevatedButton.icon(
                onPressed: () => _provideFeedback(tour),
                icon: Icon(
                  tour.feedback != null ? Icons.rate_review : Icons.feedback,
                ),
                label: Text(
                  tour.feedback != null ? 'Ver mi Feedback' : 'Dar Feedback',
                ),
              ),
            ),
          ],
        );

      default:
        return const SizedBox.shrink();
    }
  }

  void _cancelTour(Tour tour) async {
    final reason = await _showCancelDialog();
    if (reason == null) return;

    final tourProvider = Provider.of<TourProvider>(context, listen: false);

    try {
      await tourProvider.cancelTour(tour.id, reason);
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(content: Text('Tour cancelado exitosamente')),
        );
      }
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(
          context,
        ).showSnackBar(SnackBar(content: Text('Error: ${e.toString()}')));
      }
    }
  }

  void _joinVirtualTour(Tour tour) {
    // TODO: Implement virtual tour joining logic
    // This could open a web view or launch an external app
    ScaffoldMessenger.of(context).showSnackBar(
      const SnackBar(content: Text('Abriendo enlace de reunión...')),
    );
  }

  void _provideFeedback(Tour tour) {
    Navigator.of(context)
        .push(
          MaterialPageRoute(
            builder: (context) => TourFeedbackScreen(tour: tour),
          ),
        )
        .then((submitted) {
          if (submitted == true) {
            // Refresh tours to get updated feedback
            Provider.of<TourProvider>(context, listen: false).loadUserTours();
          }
        });
  }

  Future<String?> _showCancelDialog() async {
    final controller = TextEditingController();

    return showDialog<String>(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('Cancelar Tour'),
        content: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            const Text('¿Por qué deseas cancelar este tour?'),
            const SizedBox(height: 16),
            TextField(
              controller: controller,
              decoration: const InputDecoration(
                hintText: 'Motivo de cancelación...',
                border: OutlineInputBorder(),
              ),
              maxLines: 3,
            ),
          ],
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(context).pop(),
            child: const Text('Cancelar'),
          ),
          ElevatedButton(
            onPressed: () {
              if (controller.text.trim().isNotEmpty) {
                Navigator.of(context).pop(controller.text.trim());
              }
            },
            child: const Text('Confirmar'),
          ),
        ],
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Mis Tours'),
        backgroundColor: Colors.white,
        foregroundColor: Colors.black,
        elevation: 1,
        bottom: TabBar(
          controller: _tabController,
          labelColor: Colors.blue,
          unselectedLabelColor: Colors.grey,
          indicatorColor: Colors.blue,
          tabs: const [
            Tab(text: 'Próximos'),
            Tab(text: 'Completados'),
            Tab(text: 'Cancelados'),
          ],
        ),
      ),
      body: Consumer<TourProvider>(
        builder: (context, tourProvider, child) {
          if (tourProvider.isLoading) {
            return const Center(child: CircularProgressIndicator());
          }

          return TabBarView(
            controller: _tabController,
            children: [
              _buildTourList(
                tourProvider.userTours
                    .where(
                      (t) =>
                          t.status == TourStatus.pending ||
                          t.status == TourStatus.confirmed,
                    )
                    .toList(),
              ),
              _buildTourList(
                tourProvider.userTours
                    .where((t) => t.status == TourStatus.completed)
                    .toList(),
              ),
              _buildTourList(
                tourProvider.userTours
                    .where((t) => t.status == TourStatus.cancelled)
                    .toList(),
              ),
            ],
          );
        },
      ),
    );
  }

  Widget _buildTourList(List<Tour> tours) {
    if (tours.isEmpty) {
      return const Center(
        child: Column(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            Icon(Icons.event_busy, size: 64, color: Colors.grey),
            SizedBox(height: 16),
            Text(
              'No hay tours en esta categoría',
              style: TextStyle(color: Colors.grey, fontSize: 16),
            ),
          ],
        ),
      );
    }

    return RefreshIndicator(
      onRefresh: () async {
        await Provider.of<TourProvider>(context, listen: false).loadUserTours();
      },
      child: ListView.builder(
        itemCount: tours.length,
        itemBuilder: (context, index) => _buildTourCard(tours[index]),
      ),
    );
  }
}
