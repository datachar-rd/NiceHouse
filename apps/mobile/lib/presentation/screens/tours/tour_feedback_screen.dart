import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../../providers/tour_provider.dart';
import '../../../data/models/tour.dart';
import '../../widgets/custom_text_field.dart';

class TourFeedbackScreen extends StatefulWidget {
  final Tour tour;

  const TourFeedbackScreen({Key? key, required this.tour}) : super(key: key);

  @override
  State<TourFeedbackScreen> createState() => _TourFeedbackScreenState();
}

class _TourFeedbackScreenState extends State<TourFeedbackScreen> {
  final _formKey = GlobalKey<FormState>();
  final _propertyFeedbackController = TextEditingController();
  final _tourFeedbackController = TextEditingController();
  final _followupNotesController = TextEditingController();

  int _propertyRating = 0;
  int _tourRating = 0;
  String _interestLevel = 'medium';
  bool _wantsFollowup = false;
  bool _isSubmitting = false;

  @override
  void dispose() {
    _propertyFeedbackController.dispose();
    _tourFeedbackController.dispose();
    _followupNotesController.dispose();
    super.dispose();
  }

  Future<void> _submitFeedback() async {
    if (!_formKey.currentState!.validate()) return;
    if (_propertyRating == 0 || _tourRating == 0) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('Por favor califica la propiedad y el tour'),
        ),
      );
      return;
    }

    setState(() => _isSubmitting = true);

    try {
      final tourProvider = Provider.of<TourProvider>(context, listen: false);

      await tourProvider.submitFeedback(widget.tour.id, {
        'property_rating': _propertyRating,
        'property_feedback': _propertyFeedbackController.text.trim(),
        'tour_rating': _tourRating,
        'tour_feedback': _tourFeedbackController.text.trim(),
        'interest_level': _interestLevel,
        'wants_followup': _wantsFollowup,
        'followup_notes': _wantsFollowup
            ? _followupNotesController.text.trim()
            : null,
      });

      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(content: Text('Feedback enviado exitosamente')),
        );
        Navigator.of(context).pop(true); // Return true to indicate success
      }
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(
          context,
        ).showSnackBar(SnackBar(content: Text('Error: ${e.toString()}')));
      }
    } finally {
      if (mounted) {
        setState(() => _isSubmitting = false);
      }
    }
  }

  Widget _buildRatingSection({
    required String title,
    required String subtitle,
    required int rating,
    required Function(int) onRatingChanged,
  }) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          title,
          style: const TextStyle(fontSize: 16, fontWeight: FontWeight.w600),
        ),
        const SizedBox(height: 4),
        Text(subtitle, style: TextStyle(fontSize: 14, color: Colors.grey[600])),
        const SizedBox(height: 12),
        Row(
          children: List.generate(5, (index) {
            final starIndex = index + 1;
            return GestureDetector(
              onTap: () => onRatingChanged(starIndex),
              child: Padding(
                padding: const EdgeInsets.only(right: 8),
                child: Icon(
                  starIndex <= rating ? Icons.star : Icons.star_border,
                  color: starIndex <= rating ? Colors.amber : Colors.grey[400],
                  size: 32,
                ),
              ),
            );
          }),
        ),
        if (rating > 0) ...[
          const SizedBox(height: 8),
          Text(
            _getRatingText(rating),
            style: TextStyle(
              fontSize: 14,
              color: _getRatingColor(rating),
              fontWeight: FontWeight.w500,
            ),
          ),
        ],
      ],
    );
  }

  String _getRatingText(int rating) {
    switch (rating) {
      case 1:
        return 'Muy malo';
      case 2:
        return 'Malo';
      case 3:
        return 'Regular';
      case 4:
        return 'Bueno';
      case 5:
        return 'Excelente';
      default:
        return '';
    }
  }

  Color _getRatingColor(int rating) {
    if (rating <= 2) return Colors.red;
    if (rating == 3) return Colors.orange;
    return Colors.green;
  }

  Widget _buildInterestLevelSection() {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const Text(
          'Nivel de Interés',
          style: TextStyle(fontSize: 16, fontWeight: FontWeight.w600),
        ),
        const SizedBox(height: 8),
        const Text(
          '¿Qué tan interesado estás en esta propiedad?',
          style: TextStyle(fontSize: 14, color: Colors.grey),
        ),
        const SizedBox(height: 12),
        Column(
          children: [
            RadioListTile<String>(
              title: const Row(
                children: [
                  Icon(Icons.favorite, color: Colors.red, size: 20),
                  SizedBox(width: 8),
                  Text('Muy interesado'),
                ],
              ),
              subtitle: const Text('Me encanta, quiero hacer una oferta'),
              value: 'high',
              groupValue: _interestLevel,
              onChanged: (value) => setState(() => _interestLevel = value!),
              contentPadding: EdgeInsets.zero,
            ),
            RadioListTile<String>(
              title: const Row(
                children: [
                  Icon(Icons.thumb_up, color: Colors.orange, size: 20),
                  SizedBox(width: 8),
                  Text('Interesado'),
                ],
              ),
              subtitle: const Text('Me gusta, pero necesito pensarlo más'),
              value: 'medium',
              groupValue: _interestLevel,
              onChanged: (value) => setState(() => _interestLevel = value!),
              contentPadding: EdgeInsets.zero,
            ),
            RadioListTile<String>(
              title: const Row(
                children: [
                  Icon(Icons.thumb_down, color: Colors.grey, size: 20),
                  SizedBox(width: 8),
                  Text('Poco interesado'),
                ],
              ),
              subtitle: const Text('No es lo que busco'),
              value: 'low',
              groupValue: _interestLevel,
              onChanged: (value) => setState(() => _interestLevel = value!),
              contentPadding: EdgeInsets.zero,
            ),
          ],
        ),
      ],
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Feedback del Tour'),
        backgroundColor: Colors.white,
        foregroundColor: Colors.black,
        elevation: 1,
      ),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(16),
        child: Form(
          key: _formKey,
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              // Tour Info
              Container(
                padding: const EdgeInsets.all(16),
                decoration: BoxDecoration(
                  color: Colors.grey[50],
                  borderRadius: BorderRadius.circular(12),
                ),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      widget.tour.propertyTitle ?? 'Propiedad',
                      style: const TextStyle(
                        fontSize: 18,
                        fontWeight: FontWeight.bold,
                      ),
                    ),
                    const SizedBox(height: 4),
                    Row(
                      children: [
                        Icon(
                          widget.tour.tourType == TourType.virtual
                              ? Icons.videocam
                              : Icons.location_on,
                          size: 16,
                          color: Colors.grey,
                        ),
                        const SizedBox(width: 4),
                        Text(
                          'Tour ${widget.tour.tourType == TourType.virtual ? 'Virtual' : 'Presencial'}',
                          style: TextStyle(color: Colors.grey[600]),
                        ),
                        const SizedBox(width: 16),
                        const Icon(
                          Icons.calendar_today,
                          size: 16,
                          color: Colors.grey,
                        ),
                        const SizedBox(width: 4),
                        Text(
                          '${widget.tour.scheduledAt.day}/${widget.tour.scheduledAt.month}/${widget.tour.scheduledAt.year}',
                          style: TextStyle(color: Colors.grey[600]),
                        ),
                      ],
                    ),
                  ],
                ),
              ),

              const SizedBox(height: 24),

              // Property Rating
              _buildRatingSection(
                title: 'Califica la Propiedad',
                subtitle: '¿Qué te pareció la propiedad en general?',
                rating: _propertyRating,
                onRatingChanged: (rating) =>
                    setState(() => _propertyRating = rating),
              ),

              const SizedBox(height: 16),

              // Property Feedback
              const Text(
                'Comentarios sobre la Propiedad',
                style: TextStyle(fontSize: 16, fontWeight: FontWeight.w600),
              ),
              const SizedBox(height: 8),
              TextFormField(
                controller: _propertyFeedbackController,
                maxLines: 3,
                decoration: const InputDecoration(
                  border: OutlineInputBorder(),
                  hintText: '¿Qué te gustó o no te gustó de la propiedad?',
                  contentPadding: EdgeInsets.all(16),
                ),
                validator: (value) {
                  if (value == null || value.trim().isEmpty) {
                    return 'Por favor comparte tu opinión sobre la propiedad';
                  }
                  return null;
                },
              ),

              const SizedBox(height: 24),

              // Tour Rating
              _buildRatingSection(
                title: 'Califica el Tour',
                subtitle: '¿Cómo fue la experiencia del tour?',
                rating: _tourRating,
                onRatingChanged: (rating) =>
                    setState(() => _tourRating = rating),
              ),

              const SizedBox(height: 16),

              // Tour Feedback
              const Text(
                'Comentarios sobre el Tour',
                style: TextStyle(fontSize: 16, fontWeight: FontWeight.w600),
              ),
              const SizedBox(height: 8),
              TextFormField(
                controller: _tourFeedbackController,
                maxLines: 3,
                decoration: const InputDecoration(
                  border: OutlineInputBorder(),
                  hintText:
                      '¿Cómo fue la atención del agente? ¿El tour fue informativo?',
                  contentPadding: EdgeInsets.all(16),
                ),
                validator: (value) {
                  if (value == null || value.trim().isEmpty) {
                    return 'Por favor comparte tu experiencia del tour';
                  }
                  return null;
                },
              ),

              const SizedBox(height: 24),

              // Interest Level
              _buildInterestLevelSection(),

              const SizedBox(height: 24),

              // Follow-up
              Row(
                children: [
                  Checkbox(
                    value: _wantsFollowup,
                    onChanged: (value) =>
                        setState(() => _wantsFollowup = value!),
                  ),
                  const Expanded(
                    child: Text(
                      'Me gustaría recibir seguimiento sobre esta propiedad',
                      style: TextStyle(fontSize: 14),
                    ),
                  ),
                ],
              ),

              if (_wantsFollowup) ...[
                const SizedBox(height: 16),
                const Text(
                  'Notas para el Seguimiento',
                  style: TextStyle(fontSize: 16, fontWeight: FontWeight.w600),
                ),
                const SizedBox(height: 8),
                TextFormField(
                  controller: _followupNotesController,
                  maxLines: 2,
                  decoration: const InputDecoration(
                    border: OutlineInputBorder(),
                    hintText: '¿Qué información adicional necesitas?',
                    contentPadding: EdgeInsets.all(16),
                  ),
                ),
              ],

              const SizedBox(height: 32),

              // Submit Button
              SizedBox(
                width: double.infinity,
                child: ElevatedButton(
                  onPressed: _isSubmitting ? null : _submitFeedback,
                  style: ElevatedButton.styleFrom(
                    padding: const EdgeInsets.symmetric(vertical: 16),
                    shape: RoundedRectangleBorder(
                      borderRadius: BorderRadius.circular(8),
                    ),
                  ),
                  child: _isSubmitting
                      ? const CircularProgressIndicator(color: Colors.white)
                      : const Text(
                          'Enviar Feedback',
                          style: TextStyle(
                            fontSize: 16,
                            fontWeight: FontWeight.w600,
                          ),
                        ),
                ),
              ),

              const SizedBox(height: 16),

              // Skip Button
              SizedBox(
                width: double.infinity,
                child: TextButton(
                  onPressed: _isSubmitting
                      ? null
                      : () => Navigator.of(context).pop(),
                  child: const Text(
                    'Omitir por ahora',
                    style: TextStyle(color: Colors.grey),
                  ),
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}
