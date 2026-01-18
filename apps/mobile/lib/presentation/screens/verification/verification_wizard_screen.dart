import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../../providers/verification_provider.dart';
import '../../widgets/verification/document_upload_widget.dart';
import '../../widgets/verification/selfie_capture_widget.dart';
import '../../widgets/verification/verification_status_widget.dart';

class VerificationWizardScreen extends StatefulWidget {
  const VerificationWizardScreen({Key? key}) : super(key: key);

  @override
  State<VerificationWizardScreen> createState() =>
      _VerificationWizardScreenState();
}

class _VerificationWizardScreenState extends State<VerificationWizardScreen> {
  final PageController _pageController = PageController();
  int _currentStep = 0;

  final List<VerificationStep> _steps = [
    VerificationStep(
      title: 'Inicio',
      description: 'Información sobre el proceso',
      icon: Icons.info_outline,
    ),
    VerificationStep(
      title: 'Documentos',
      description: 'Subir cédula dominicana',
      icon: Icons.document_scanner,
    ),
    VerificationStep(
      title: 'Selfie',
      description: 'Tomar foto de verificación',
      icon: Icons.camera_alt,
    ),
    VerificationStep(
      title: 'Revisión',
      description: 'Confirmar información',
      icon: Icons.check_circle_outline,
    ),
    VerificationStep(
      title: 'Procesando',
      description: 'Verificando identidad',
      icon: Icons.hourglass_empty,
    ),
  ];

  @override
  void dispose() {
    _pageController.dispose();
    super.dispose();
  }

  void _nextStep() {
    if (_currentStep < _steps.length - 1) {
      setState(() {
        _currentStep++;
      });
      _pageController.nextPage(
        duration: const Duration(milliseconds: 300),
        curve: Curves.easeInOut,
      );
    }
  }

  void _previousStep() {
    if (_currentStep > 0) {
      setState(() {
        _currentStep--;
      });
      _pageController.previousPage(
        duration: const Duration(milliseconds: 300),
        curve: Curves.easeInOut,
      );
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Verificación de Identidad'),
        backgroundColor: Colors.white,
        foregroundColor: Colors.black,
        elevation: 0,
        leading: _currentStep > 0
            ? IconButton(
                icon: const Icon(Icons.arrow_back),
                onPressed: _previousStep,
              )
            : IconButton(
                icon: const Icon(Icons.close),
                onPressed: () => Navigator.of(context).pop(),
              ),
      ),
      body: Column(
        children: [
          // Progress indicator
          Container(
            padding: const EdgeInsets.all(16),
            child: Column(
              children: [
                Row(
                  children: _steps.asMap().entries.map((entry) {
                    final index = entry.key;
                    final step = entry.value;
                    final isActive = index == _currentStep;
                    final isCompleted = index < _currentStep;

                    return Expanded(
                      child: Container(
                        margin: EdgeInsets.only(
                          right: index < _steps.length - 1 ? 8 : 0,
                        ),
                        child: Column(
                          children: [
                            Container(
                              width: 32,
                              height: 32,
                              decoration: BoxDecoration(
                                shape: BoxShape.circle,
                                color: isCompleted
                                    ? Colors.green
                                    : isActive
                                    ? Theme.of(context).primaryColor
                                    : Colors.grey[300],
                              ),
                              child: Icon(
                                isCompleted ? Icons.check : step.icon,
                                color: isCompleted || isActive
                                    ? Colors.white
                                    : Colors.grey[600],
                                size: 16,
                              ),
                            ),
                            const SizedBox(height: 4),
                            Text(
                              step.title,
                              style: TextStyle(
                                fontSize: 10,
                                fontWeight: isActive
                                    ? FontWeight.bold
                                    : FontWeight.normal,
                                color: isActive
                                    ? Theme.of(context).primaryColor
                                    : Colors.grey[600],
                              ),
                              textAlign: TextAlign.center,
                            ),
                          ],
                        ),
                      ),
                    );
                  }).toList(),
                ),
                const SizedBox(height: 8),
                LinearProgressIndicator(
                  value: (_currentStep + 1) / _steps.length,
                  backgroundColor: Colors.grey[300],
                  valueColor: AlwaysStoppedAnimation<Color>(
                    Theme.of(context).primaryColor,
                  ),
                ),
              ],
            ),
          ),
          // Content
          Expanded(
            child: PageView(
              controller: _pageController,
              physics: const NeverScrollableScrollPhysics(),
              children: [
                _buildStartStep(),
                _buildDocumentsStep(),
                _buildSelfieStep(),
                _buildReviewStep(),
                _buildProcessingStep(),
              ],
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildStartStep() {
    return Padding(
      padding: const EdgeInsets.all(24),
      child: Column(
        mainAxisAlignment: MainAxisAlignment.center,
        children: [
          Icon(
            Icons.verified_user,
            size: 80,
            color: Theme.of(context).primaryColor,
          ),
          const SizedBox(height: 24),
          const Text(
            'Verificación de Identidad',
            style: TextStyle(fontSize: 24, fontWeight: FontWeight.bold),
            textAlign: TextAlign.center,
          ),
          const SizedBox(height: 16),
          const Text(
            'Para garantizar la seguridad de la plataforma, necesitamos verificar tu identidad con tu cédula dominicana y una selfie.',
            style: TextStyle(fontSize: 16, color: Colors.grey),
            textAlign: TextAlign.center,
          ),
          const SizedBox(height: 32),
          _buildRequirementsList(),
          const SizedBox(height: 32),
          SizedBox(
            width: double.infinity,
            child: ElevatedButton(
              onPressed: () {
                context.read<VerificationProvider>().startVerification();
                _nextStep();
              },
              style: ElevatedButton.styleFrom(
                padding: const EdgeInsets.symmetric(vertical: 16),
                shape: RoundedRectangleBorder(
                  borderRadius: BorderRadius.circular(8),
                ),
              ),
              child: const Text(
                'Comenzar Verificación',
                style: TextStyle(fontSize: 16),
              ),
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildRequirementsList() {
    final requirements = [
      {
        'icon': Icons.credit_card,
        'title': 'Cédula dominicana',
        'subtitle': 'Frente y reverso legibles',
      },
      {
        'icon': Icons.camera_alt,
        'title': 'Selfie de verificación',
        'subtitle': 'Foto clara de tu rostro',
      },
      {
        'icon': Icons.security,
        'title': 'Proceso seguro',
        'subtitle': 'Datos protegidos y encriptados',
      },
    ];

    return Column(
      children: requirements.map((req) {
        return Padding(
          padding: const EdgeInsets.symmetric(vertical: 8),
          child: Row(
            children: [
              Container(
                width: 40,
                height: 40,
                decoration: BoxDecoration(
                  color: Colors.green[100],
                  shape: BoxShape.circle,
                ),
                child: Icon(
                  req['icon'] as IconData,
                  color: Colors.green[600],
                  size: 20,
                ),
              ),
              const SizedBox(width: 16),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      req['title'] as String,
                      style: const TextStyle(
                        fontWeight: FontWeight.w600,
                        fontSize: 14,
                      ),
                    ),
                    Text(
                      req['subtitle'] as String,
                      style: TextStyle(color: Colors.grey[600], fontSize: 12),
                    ),
                  ],
                ),
              ),
            ],
          ),
        );
      }).toList(),
    );
  }

  Widget _buildDocumentsStep() {
    return DocumentUploadWidget(
      onDocumentUploaded: (documentType, file) {
        context.read<VerificationProvider>().uploadDocument(documentType, file);
      },
      onNext: _nextStep,
      onBack: _previousStep,
    );
  }

  Widget _buildSelfieStep() {
    return SelfieCaptureWidget(
      onSelfieCapture: (file) {
        context.read<VerificationProvider>().uploadSelfie(file);
        _nextStep();
      },
      onBack: _previousStep,
    );
  }

  Widget _buildReviewStep() {
    return Consumer<VerificationProvider>(
      builder: (context, provider, child) {
        return Padding(
          padding: const EdgeInsets.all(24),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const Text(
                'Revisar Información',
                style: TextStyle(fontSize: 20, fontWeight: FontWeight.bold),
              ),
              const SizedBox(height: 24),
              _buildUploadedDocumentsList(provider),
              const SizedBox(height: 24),
              Container(
                padding: const EdgeInsets.all(16),
                decoration: BoxDecoration(
                  color: Colors.amber[50],
                  border: Border.all(color: Colors.amber[200]!),
                  borderRadius: BorderRadius.circular(8),
                ),
                child: Row(
                  children: [
                    Icon(Icons.info, color: Colors.amber[700]),
                    const SizedBox(width: 12),
                    Expanded(
                      child: Text(
                        'Una vez enviados, tus documentos serán procesados de forma segura. El proceso puede tomar entre 5-15 minutos.',
                        style: TextStyle(
                          color: Colors.amber[800],
                          fontSize: 13,
                        ),
                      ),
                    ),
                  ],
                ),
              ),
              const Spacer(),
              Row(
                children: [
                  Expanded(
                    child: OutlinedButton(
                      onPressed: _previousStep,
                      child: const Text('Atrás'),
                    ),
                  ),
                  const SizedBox(width: 16),
                  Expanded(
                    child: ElevatedButton(
                      onPressed: provider.canSubmitVerification
                          ? () {
                              provider.submitVerification();
                              _nextStep();
                            }
                          : null,
                      child: provider.isLoading
                          ? const SizedBox(
                              width: 20,
                              height: 20,
                              child: CircularProgressIndicator(
                                strokeWidth: 2,
                                valueColor: AlwaysStoppedAnimation<Color>(
                                  Colors.white,
                                ),
                              ),
                            )
                          : const Text('Enviar Verificación'),
                    ),
                  ),
                ],
              ),
            ],
          ),
        );
      },
    );
  }

  Widget _buildUploadedDocumentsList(VerificationProvider provider) {
    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        border: Border.all(color: Colors.grey[300]!),
        borderRadius: BorderRadius.circular(8),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const Text(
            'Documentos Subidos',
            style: TextStyle(fontWeight: FontWeight.w600, fontSize: 16),
          ),
          const SizedBox(height: 12),
          ...provider.uploadedDocuments.entries.map((entry) {
            return Padding(
              padding: const EdgeInsets.symmetric(vertical: 4),
              child: Row(
                children: [
                  Icon(Icons.check_circle, color: Colors.green[600], size: 20),
                  const SizedBox(width: 12),
                  Expanded(
                    child: Text(
                      _getDocumentDisplayName(entry.key),
                      style: const TextStyle(fontSize: 14),
                    ),
                  ),
                ],
              ),
            );
          }).toList(),
        ],
      ),
    );
  }

  String _getDocumentDisplayName(String documentType) {
    switch (documentType) {
      case 'cedula_front':
        return 'Cédula (frente)';
      case 'cedula_back':
        return 'Cédula (reverso)';
      case 'selfie':
        return 'Selfie de verificación';
      default:
        return documentType;
    }
  }

  Widget _buildProcessingStep() {
    return Consumer<VerificationProvider>(
      builder: (context, provider, child) {
        return VerificationStatusWidget(
          verificationId: provider.currentVerificationId,
          onComplete: () {
            Navigator.of(context).pop(true);
          },
        );
      },
    );
  }
}

class VerificationStep {
  final String title;
  final String description;
  final IconData icon;

  VerificationStep({
    required this.title,
    required this.description,
    required this.icon,
  });
}
