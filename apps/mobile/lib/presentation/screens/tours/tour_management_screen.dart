import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../../providers/tour_provider.dart';
import '../../../data/models/tour.dart';
import 'tour_feedback_screen.dart';

class TourManagementScreen extends StatefulWidget {
  const TourManagementScreen({Key? key}) : super(key: key);

  @override
  State<TourManagementScreen> createState() => _TourManagementScreenState();
}

class _TourManagementScreenState extends State<TourManagementScreen>
    with SingleTickerProviderStateMixin {
  late TabController _tabController;

  @override
  void initState() {
    super.initState();
    _tabController = TabController(length: 4, vsync: this);
    WidgetsBinding.instance.addPostFrameCallback((_) {
      Provider.of<TourProvider>(context, listen: false).loadOwnerTours();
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

            // Requester Info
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
                    'Solicitante',
                    style: TextStyle(fontSize: 12, fontWeight: FontWeight.w600),
                  ),
                  const SizedBox(height: 4),
                  Text(
                    tour.requesterName ?? 'Usuario',
                    style: const TextStyle(fontSize: 14),
                  ),
                  if (tour.requesterEmail != null) ...[
                    const SizedBox(height: 2),
                    Row(
                      children: [
                        const Icon(Icons.email, size: 12, color: Colors.grey),
                        const SizedBox(width: 4),
                        Text(
                          tour.requesterEmail!,
                          style: const TextStyle(
                            fontSize: 12,
                            color: Colors.grey,
                          ),
                        ),
                      ],
                    ),
                  ],
                  if (tour.requesterPhone != null) ...[
                    const SizedBox(height: 2),
                    Row(
                      children: [
                        const Icon(Icons.phone, size: 12, color: Colors.grey),
                        const SizedBox(width: 4),
                        Text(
                          tour.requesterPhone!,
                          style: const TextStyle(
                            fontSize: 12,
                            color: Colors.grey,
                          ),
                        ),
                      ],
                    ),
                  ],
                ],
              ),
            ),

            // Notes
            if (tour.requesterNotes != null &&
                tour.requesterNotes!.isNotEmpty) ...[
              const SizedBox(height: 12),
              const Text(
                'Notas del solicitante:',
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
                'Mis notas:',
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
                tour.meetingLink != null) ...[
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

            const SizedBox(height: 16),

            // Actions
            _buildActionButtons(tour),
          ],
        ),
      ),
    );
  }

  Widget _buildActionButtons(Tour tour) {
    final tourProvider = Provider.of<TourProvider>(context, listen: false);

    switch (tour.status) {
      case TourStatus.pending:
        return Row(
          children: [
            Expanded(
              child: ElevatedButton(
                onPressed: () => _confirmTour(tour),
                style: ElevatedButton.styleFrom(
                  backgroundColor: Colors.green,
                  foregroundColor: Colors.white,
                ),
                child: const Text('Confirmar'),
              ),
            ),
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

      case TourStatus.confirmed:
        return Row(
          children: [
            Expanded(
              child: ElevatedButton(
                onPressed: () => _completeTour(tour),
                child: const Text('Marcar Completado'),
              ),
            ),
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
        return SizedBox(
          width: double.infinity,
          child: OutlinedButton.icon(
            onPressed: () => _viewFeedback(tour),
            icon: const Icon(Icons.feedback),
            label: const Text('Ver Feedback'),
          ),
        );

      default:
        return const SizedBox.shrink();
    }
  }

  void _confirmTour(Tour tour) async {
    final tourProvider = Provider.of<TourProvider>(context, listen: false);

    try {
      await tourProvider.confirmTour(tour.id, {});
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(content: Text('Tour confirmado exitosamente')),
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

  void _completeTour(Tour tour) async {
    final tourProvider = Provider.of<TourProvider>(context, listen: false);

    try {
      await tourProvider.completeTour(tour.id);
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(content: Text('Tour marcado como completado')),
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

  void _viewFeedback(Tour tour) {
    if (tour.feedback != null) {
      // Show existing feedback
      _showFeedbackDialog(tour.feedback!);
    } else {
      // Navigate to feedback submission screen
      Navigator.of(context)
          .push(
            MaterialPageRoute(
              builder: (context) => TourFeedbackScreen(tour: tour),
            ),
          )
          .then((submitted) {
            if (submitted == true) {
              // Refresh tours to get updated feedback
              Provider.of<TourProvider>(
                context,
                listen: false,
              ).loadOwnerTours();
            }
          });
    }
  }

  void _showFeedbackDialog(TourFeedback feedback) {
    showDialog(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('Feedback del Tour'),
        content: SingleChildScrollView(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            mainAxisSize: MainAxisSize.min,
            children: [
              if (feedback.propertyRating != null) ...[
                const Text('Calificación de la Propiedad:'),
                const SizedBox(height: 4),
                Row(
                  children: List.generate(5, (index) {
                    return Icon(
                      index < feedback.propertyRating!
                          ? Icons.star
                          : Icons.star_border,
                      color: Colors.amber,
                      size: 20,
                    );
                  }),
                ),
                const SizedBox(height: 12),
              ],
              if (feedback.propertyFeedback != null) ...[
                const Text('Comentarios sobre la Propiedad:'),
                const SizedBox(height: 4),
                Text(feedback.propertyFeedback!),
                const SizedBox(height: 12),
              ],
              if (feedback.tourRating != null) ...[
                const Text('Calificación del Tour:'),
                const SizedBox(height: 4),
                Row(
                  children: List.generate(5, (index) {
                    return Icon(
                      index < feedback.tourRating!
                          ? Icons.star
                          : Icons.star_border,
                      color: Colors.amber,
                      size: 20,
                    );
                  }),
                ),
                const SizedBox(height: 12),
              ],
              if (feedback.tourFeedback != null) ...[
                const Text('Comentarios sobre el Tour:'),
                const SizedBox(height: 4),
                Text(feedback.tourFeedback!),
                const SizedBox(height: 12),
              ],
              if (feedback.interestLevel != null) ...[
                const Text('Nivel de Interés:'),
                const SizedBox(height: 4),
                Text(_getInterestLevelText(feedback.interestLevel!)),
                const SizedBox(height: 12),
              ],
              if (feedback.wantsFollowup) ...[
                const Text('Solicita seguimiento'),
                if (feedback.followupNotes != null) ...[
                  const SizedBox(height: 4),
                  Text('Notas: ${feedback.followupNotes!}'),
                ],
              ],
            ],
          ),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(context).pop(),
            child: const Text('Cerrar'),
          ),
        ],
      ),
    );
  }

  String _getInterestLevelText(String level) {
    switch (level) {
      case 'high':
        return 'Muy interesado';
      case 'medium':
        return 'Interesado';
      case 'low':
        return 'Poco interesado';
      default:
        return level;
    }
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
        title: const Text('Gestión de Tours'),
        backgroundColor: Colors.white,
        foregroundColor: Colors.black,
        elevation: 1,
        bottom: TabBar(
          controller: _tabController,
          labelColor: Colors.blue,
          unselectedLabelColor: Colors.grey,
          indicatorColor: Colors.blue,
          tabs: const [
            Tab(text: 'Pendientes'),
            Tab(text: 'Confirmados'),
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
              _buildTourList(tourProvider.pendingTours),
              _buildTourList(tourProvider.confirmedTours),
              _buildTourList(tourProvider.completedTours),
              _buildTourList(tourProvider.cancelledTours),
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
        await Provider.of<TourProvider>(
          context,
          listen: false,
        ).loadOwnerTours();
      },
      child: ListView.builder(
        itemCount: tours.length,
        itemBuilder: (context, index) => _buildTourCard(tours[index]),
      ),
    );
  }
}
