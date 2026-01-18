import 'dart:async';
import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../../providers/verification_provider.dart';
import '../../../data/models/verification.dart';

class VerificationStatusWidget extends StatefulWidget {
  final String? verificationId;
  final VoidCallback? onComplete;

  const VerificationStatusWidget({
    Key? key,
    this.verificationId,
    this.onComplete,
  }) : super(key: key);

  @override
  State<VerificationStatusWidget> createState() =>
      _VerificationStatusWidgetState();
}

class _VerificationStatusWidgetState extends State<VerificationStatusWidget> {
  Timer? _statusTimer;
  bool _isLoading = true;
  String? _error;

  @override
  void initState() {
    super.initState();
    _startStatusPolling();
  }

  @override
  void dispose() {
    _statusTimer?.cancel();
    super.dispose();
  }

  void _startStatusPolling() {
    _fetchStatus();
    _statusTimer = Timer.periodic(const Duration(seconds: 5), (timer) {
      _fetchStatus();
    });
  }

  Future<void> _fetchStatus() async {
    if (widget.verificationId == null) return;

    try {
      final provider = context.read<VerificationProvider>();
      await provider.fetchVerificationStatus(widget.verificationId!);

      setState(() {
        _isLoading = false;
        _error = null;
      });

      // Check if verification is complete
      final verification = provider.currentVerification;
      if (verification?.status == VerificationStatus.approved) {
        _statusTimer?.cancel();
        if (widget.onComplete != null) {
          Future.delayed(const Duration(seconds: 2), widget.onComplete!);
        }
      }
    } catch (e) {
      setState(() {
        _isLoading = false;
        _error = e.toString();
      });
    }
  }

  Widget _getStatusIcon(VerificationStatus status) {
    switch (status) {
      case VerificationStatus.pending:
        return const Icon(
          Icons.hourglass_empty,
          size: 48,
          color: Colors.orange,
        );
      case VerificationStatus.processing:
        return const SizedBox(
          width: 48,
          height: 48,
          child: CircularProgressIndicator(strokeWidth: 4),
        );
      case VerificationStatus.underReview:
        return const Icon(Icons.person, size: 48, color: Colors.blue);
      case VerificationStatus.approved:
        return const Icon(Icons.check_circle, size: 48, color: Colors.green);
      case VerificationStatus.rejected:
        return const Icon(Icons.cancel, size: 48, color: Colors.red);
      case VerificationStatus.expired:
        return const Icon(Icons.access_time, size: 48, color: Colors.grey);
    }
  }

  Color _getStatusColor(VerificationStatus status) {
    switch (status) {
      case VerificationStatus.pending:
        return Colors.orange;
      case VerificationStatus.processing:
        return Colors.blue;
      case VerificationStatus.underReview:
        return Colors.blue;
      case VerificationStatus.approved:
        return Colors.green;
      case VerificationStatus.rejected:
        return Colors.red;
      case VerificationStatus.expired:
        return Colors.grey;
    }
  }

  String _getStatusMessage(VerificationStatus status) {
    switch (status) {
      case VerificationStatus.pending:
        return 'Pendiente - Esperando documentos';
      case VerificationStatus.processing:
        return 'Procesando - Validando documentos';
      case VerificationStatus.underReview:
        return 'En revisión - Validación manual';
      case VerificationStatus.approved:
        return 'Aprobado - Identidad verificada';
      case VerificationStatus.rejected:
        return 'Rechazado - Documentos no válidos';
      case VerificationStatus.expired:
        return 'Expirado - Requiere renovación';
    }
  }

  Widget _buildProcessingSteps(List<ProcessingStep>? steps) {
    if (steps == null || steps.isEmpty) return const SizedBox.shrink();

    return Card(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const Text(
              'Pasos de Procesamiento',
              style: TextStyle(fontSize: 16, fontWeight: FontWeight.w600),
            ),
            const SizedBox(height: 12),
            ...steps.map((step) => _buildProcessingStep(step)).toList(),
          ],
        ),
      ),
    );
  }

  Widget _buildProcessingStep(ProcessingStep step) {
    IconData icon;
    Color color;

    switch (step.status) {
      case VerificationStepStatus.completed:
        icon = Icons.check_circle;
        color = Colors.green;
        break;
      case VerificationStepStatus.processing:
        icon = Icons.hourglass_empty;
        color = Colors.blue;
        break;
      case VerificationStepStatus.failed:
        icon = Icons.error;
        color = Colors.red;
        break;
      default:
        icon = Icons.radio_button_unchecked;
        color = Colors.grey;
    }

    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 4),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Icon(icon, color: color, size: 20),
          const SizedBox(width: 12),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  step.title,
                  style: TextStyle(fontWeight: FontWeight.w500, color: color),
                ),
                Text(
                  step.description,
                  style: const TextStyle(fontSize: 12, color: Colors.grey),
                ),
                if (step.errorMessage != null)
                  Text(
                    step.errorMessage!,
                    style: const TextStyle(fontSize: 12, color: Colors.red),
                  ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildStatusSpecificContent(VerificationDetails verification) {
    switch (verification.status) {
      case VerificationStatus.processing:
        return Card(
          child: Padding(
            padding: const EdgeInsets.all(16),
            child: Column(
              children: [
                const SizedBox(
                  width: 32,
                  height: 32,
                  child: CircularProgressIndicator(),
                ),
                const SizedBox(height: 12),
                const Text(
                  'Procesando documentos...',
                  style: TextStyle(fontWeight: FontWeight.w600),
                ),
                const SizedBox(height: 4),
                Text(
                  'Esto puede tomar entre 5-15 minutos. No es necesario que permanezcas en esta pantalla.',
                  style: TextStyle(fontSize: 12, color: Colors.grey[600]),
                  textAlign: TextAlign.center,
                ),
              ],
            ),
          ),
        );

      case VerificationStatus.underReview:
        return Card(
          child: Padding(
            padding: const EdgeInsets.all(16),
            child: Column(
              children: [
                const Icon(Icons.person, size: 32, color: Colors.orange),
                const SizedBox(height: 12),
                const Text(
                  'Revisión manual en progreso',
                  style: TextStyle(fontWeight: FontWeight.w600),
                ),
                const SizedBox(height: 4),
                Text(
                  'Nuestro equipo está revisando tus documentos. Te notificaremos cuando esté listo.',
                  style: TextStyle(fontSize: 12, color: Colors.grey[600]),
                  textAlign: TextAlign.center,
                ),
              ],
            ),
          ),
        );

      case VerificationStatus.approved:
        return Card(
          color: Colors.green[50],
          child: Padding(
            padding: const EdgeInsets.all(16),
            child: Column(
              children: [
                const Icon(Icons.check_circle, size: 48, color: Colors.green),
                const SizedBox(height: 12),
                const Text(
                  '¡Verificación Completada!',
                  style: TextStyle(
                    fontSize: 18,
                    fontWeight: FontWeight.bold,
                    color: Colors.green,
                  ),
                ),
                const SizedBox(height: 8),
                const Text(
                  'Tu identidad ha sido verificada exitosamente. Ahora puedes acceder a todas las funciones de la plataforma.',
                  style: TextStyle(color: Colors.green),
                  textAlign: TextAlign.center,
                ),
                if (widget.onComplete != null) ...[
                  const SizedBox(height: 16),
                  ElevatedButton(
                    onPressed: widget.onComplete,
                    style: ElevatedButton.styleFrom(
                      backgroundColor: Colors.green,
                    ),
                    child: const Text('Continuar'),
                  ),
                ],
              ],
            ),
          ),
        );

      case VerificationStatus.rejected:
        return Card(
          color: Colors.red[50],
          child: Padding(
            padding: const EdgeInsets.all(16),
            child: Column(
              children: [
                const Icon(Icons.cancel, size: 48, color: Colors.red),
                const SizedBox(height: 12),
                const Text(
                  'Verificación Rechazada',
                  style: TextStyle(
                    fontSize: 18,
                    fontWeight: FontWeight.bold,
                    color: Colors.red,
                  ),
                ),
                const SizedBox(height: 8),
                Text(
                  verification.rejectionReason ??
                      'No pudimos verificar tu identidad con los documentos proporcionados.',
                  style: const TextStyle(color: Colors.red),
                  textAlign: TextAlign.center,
                ),
                const SizedBox(height: 16),
                ElevatedButton(
                  onPressed: () {
                    // Restart verification process
                    context.read<VerificationProvider>().startVerification();
                  },
                  style: ElevatedButton.styleFrom(backgroundColor: Colors.red),
                  child: const Text('Intentar Nuevamente'),
                ),
              ],
            ),
          ),
        );

      default:
        return const SizedBox.shrink();
    }
  }

  @override
  Widget build(BuildContext context) {
    if (_isLoading) {
      return const Center(
        child: Column(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            CircularProgressIndicator(),
            SizedBox(height: 16),
            Text('Cargando estado de verificación...'),
          ],
        ),
      );
    }

    if (_error != null) {
      return Center(
        child: Column(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            const Icon(Icons.error, size: 48, color: Colors.red),
            const SizedBox(height: 16),
            Text(
              _error!,
              style: const TextStyle(color: Colors.red),
              textAlign: TextAlign.center,
            ),
            const SizedBox(height: 16),
            ElevatedButton(
              onPressed: _fetchStatus,
              child: const Text('Reintentar'),
            ),
          ],
        ),
      );
    }

    return Consumer<VerificationProvider>(
      builder: (context, provider, child) {
        final verification = provider.currentVerification;

        if (verification == null) {
          return const Center(
            child: Text('No se pudo cargar el estado de verificación'),
          );
        }

        return Padding(
          padding: const EdgeInsets.all(24),
          child: Column(
            children: [
              // Main Status Card
              Card(
                child: Padding(
                  padding: const EdgeInsets.all(24),
                  child: Column(
                    children: [
                      _getStatusIcon(verification.status),
                      const SizedBox(height: 16),
                      const Text(
                        'Estado de Verificación',
                        style: TextStyle(
                          fontSize: 20,
                          fontWeight: FontWeight.bold,
                        ),
                      ),
                      const SizedBox(height: 8),
                      Container(
                        padding: const EdgeInsets.symmetric(
                          horizontal: 16,
                          vertical: 8,
                        ),
                        decoration: BoxDecoration(
                          color: _getStatusColor(
                            verification.status,
                          ).withOpacity(0.1),
                          border: Border.all(
                            color: _getStatusColor(
                              verification.status,
                            ).withOpacity(0.3),
                          ),
                          borderRadius: BorderRadius.circular(8),
                        ),
                        child: Text(
                          _getStatusMessage(verification.status),
                          style: TextStyle(
                            color: _getStatusColor(verification.status),
                            fontWeight: FontWeight.w600,
                          ),
                          textAlign: TextAlign.center,
                        ),
                      ),
                      const SizedBox(height: 16),

                      // Progress Bar
                      Column(
                        children: [
                          Row(
                            mainAxisAlignment: MainAxisAlignment.spaceBetween,
                            children: [
                              const Text(
                                'Progreso',
                                style: TextStyle(fontSize: 12),
                              ),
                              Text(
                                '${verification.progressPercentage}%',
                                style: const TextStyle(fontSize: 12),
                              ),
                            ],
                          ),
                          const SizedBox(height: 4),
                          LinearProgressIndicator(
                            value: verification.progressPercentage / 100,
                            backgroundColor: Colors.grey[300],
                            valueColor: AlwaysStoppedAnimation<Color>(
                              _getStatusColor(verification.status),
                            ),
                          ),
                        ],
                      ),
                    ],
                  ),
                ),
              ),

              const SizedBox(height: 16),

              // Status-specific content
              Expanded(
                child: SingleChildScrollView(
                  child: Column(
                    children: [
                      _buildStatusSpecificContent(verification),
                      const SizedBox(height: 16),

                      // Processing steps if available
                      // _buildProcessingSteps(verification.processingSteps),

                      // Refresh button
                      OutlinedButton.icon(
                        onPressed: _fetchStatus,
                        icon: const Icon(Icons.refresh),
                        label: const Text('Actualizar Estado'),
                      ),
                    ],
                  ),
                ),
              ),
            ],
          ),
        );
      },
    );
  }
}
