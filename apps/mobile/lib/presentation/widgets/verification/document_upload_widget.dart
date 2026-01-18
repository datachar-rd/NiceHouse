import 'dart:io';
import 'package:flutter/material.dart';
import 'package:image_picker/image_picker.dart';
import 'package:provider/provider.dart';
import '../../providers/verification_provider.dart';
import '../../../data/models/verification.dart';

class DocumentUploadWidget extends StatefulWidget {
  final Function(DocumentType, File) onDocumentUploaded;
  final VoidCallback onNext;
  final VoidCallback onBack;

  const DocumentUploadWidget({
    Key? key,
    required this.onDocumentUploaded,
    required this.onNext,
    required this.onBack,
  }) : super(key: key);

  @override
  State<DocumentUploadWidget> createState() => _DocumentUploadWidgetState();
}

class _DocumentUploadWidgetState extends State<DocumentUploadWidget> {
  final ImagePicker _picker = ImagePicker();
  File? _frontImage;
  File? _backImage;
  bool _frontUploaded = false;
  bool _backUploaded = false;
  bool _frontUploading = false;
  bool _backUploading = false;
  String? _frontError;
  String? _backError;

  Future<void> _pickImage(DocumentType documentType) async {
    try {
      final XFile? image = await _picker.pickImage(
        source: ImageSource.camera,
        imageQuality: 80,
        maxWidth: 1920,
        maxHeight: 1080,
      );

      if (image != null) {
        final File file = File(image.path);

        if (documentType == DocumentType.documentFront) {
          setState(() {
            _frontImage = file;
            _frontError = null;
          });
        } else {
          setState(() {
            _backImage = file;
            _backError = null;
          });
        }
      }
    } catch (e) {
      _showError('Error al capturar imagen: $e');
    }
  }

  Future<void> _pickFromGallery(DocumentType documentType) async {
    try {
      final XFile? image = await _picker.pickImage(
        source: ImageSource.gallery,
        imageQuality: 80,
        maxWidth: 1920,
        maxHeight: 1080,
      );

      if (image != null) {
        final File file = File(image.path);

        if (documentType == DocumentType.documentFront) {
          setState(() {
            _frontImage = file;
            _frontError = null;
          });
        } else {
          setState(() {
            _backImage = file;
            _backError = null;
          });
        }
      }
    } catch (e) {
      _showError('Error al seleccionar imagen: $e');
    }
  }

  Future<void> _uploadDocument(DocumentType documentType) async {
    final provider = context.read<VerificationProvider>();
    final File? file = documentType == DocumentType.documentFront
        ? _frontImage
        : _backImage;

    if (file == null) return;

    setState(() {
      if (documentType == DocumentType.documentFront) {
        _frontUploading = true;
        _frontError = null;
      } else {
        _backUploading = true;
        _backError = null;
      }
    });

    try {
      await provider.uploadDocument(documentType, file);

      setState(() {
        if (documentType == DocumentType.documentFront) {
          _frontUploaded = true;
          _frontUploading = false;
        } else {
          _backUploaded = true;
          _backUploading = false;
        }
      });

      widget.onDocumentUploaded(documentType, file);
    } catch (e) {
      setState(() {
        if (documentType == DocumentType.documentFront) {
          _frontUploading = false;
          _frontError = e.toString();
        } else {
          _backUploading = false;
          _backError = e.toString();
        }
      });
    }
  }

  void _showError(String message) {
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(content: Text(message), backgroundColor: Colors.red),
    );
  }

  void _showImageSourceDialog(DocumentType documentType) {
    showModalBottomSheet(
      context: context,
      builder: (BuildContext context) {
        return SafeArea(
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              ListTile(
                leading: const Icon(Icons.camera_alt),
                title: const Text('Tomar foto'),
                onTap: () {
                  Navigator.pop(context);
                  _pickImage(documentType);
                },
              ),
              ListTile(
                leading: const Icon(Icons.photo_library),
                title: const Text('Seleccionar de galería'),
                onTap: () {
                  Navigator.pop(context);
                  _pickFromGallery(documentType);
                },
              ),
              ListTile(
                leading: const Icon(Icons.cancel),
                title: const Text('Cancelar'),
                onTap: () => Navigator.pop(context),
              ),
            ],
          ),
        );
      },
    );
  }

  Widget _buildQualityGuidance() {
    return Container(
      margin: const EdgeInsets.only(bottom: 24),
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: Colors.blue[50],
        border: Border.all(color: Colors.blue[200]!),
        borderRadius: BorderRadius.circular(8),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Icon(Icons.lightbulb_outline, color: Colors.blue[700], size: 20),
              const SizedBox(width: 8),
              Text(
                'Consejos para mejores fotos',
                style: TextStyle(
                  fontWeight: FontWeight.w600,
                  color: Colors.blue[900],
                ),
              ),
            ],
          ),
          const SizedBox(height: 8),
          ...const [
                '• Asegúrate de que toda la cédula sea visible',
                '• Usa buena iluminación, evita sombras',
                '• Mantén la cédula plana, sin dobleces',
                '• Evita reflejos y brillos',
                '• El texto debe ser legible y claro',
              ]
              .map(
                (tip) => Padding(
                  padding: const EdgeInsets.only(bottom: 2),
                  child: Text(
                    tip,
                    style: TextStyle(fontSize: 13, color: Colors.blue[800]),
                  ),
                ),
              )
              .toList(),
        ],
      ),
    );
  }

  Widget _buildDocumentCard({
    required String title,
    required IconData icon,
    required File? image,
    required bool uploaded,
    required bool uploading,
    required String? error,
    required VoidCallback onTap,
    required VoidCallback onUpload,
    required VoidCallback onRetake,
  }) {
    return Card(
      elevation: 2,
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Icon(icon, color: Theme.of(context).primaryColor),
                const SizedBox(width: 8),
                Text(
                  title,
                  style: const TextStyle(
                    fontSize: 16,
                    fontWeight: FontWeight.w600,
                  ),
                ),
              ],
            ),
            const SizedBox(height: 16),

            if (image == null) ...[
              Container(
                width: double.infinity,
                height: 150,
                decoration: BoxDecoration(
                  border: Border.all(
                    color: Colors.grey[300]!,
                    style: BorderStyle.solid,
                    width: 2,
                  ),
                  borderRadius: BorderRadius.circular(8),
                ),
                child: InkWell(
                  onTap: onTap,
                  child: Column(
                    mainAxisAlignment: MainAxisAlignment.center,
                    children: [
                      Icon(Icons.camera_alt, size: 48, color: Colors.grey[400]),
                      const SizedBox(height: 8),
                      Text(
                        'Toca para agregar foto',
                        style: TextStyle(color: Colors.grey[600], fontSize: 14),
                      ),
                    ],
                  ),
                ),
              ),
            ] else ...[
              Stack(
                children: [
                  ClipRRect(
                    borderRadius: BorderRadius.circular(8),
                    child: Image.file(
                      image,
                      width: double.infinity,
                      height: 150,
                      fit: BoxFit.cover,
                    ),
                  ),
                  Positioned(
                    top: 8,
                    right: 8,
                    child: Container(
                      decoration: const BoxDecoration(
                        color: Colors.black54,
                        shape: BoxShape.circle,
                      ),
                      child: IconButton(
                        icon: const Icon(
                          Icons.close,
                          color: Colors.white,
                          size: 20,
                        ),
                        onPressed: onRetake,
                        padding: const EdgeInsets.all(4),
                        constraints: const BoxConstraints(
                          minWidth: 32,
                          minHeight: 32,
                        ),
                      ),
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 12),

              if (uploaded) ...[
                Row(
                  children: [
                    const Icon(
                      Icons.check_circle,
                      color: Colors.green,
                      size: 20,
                    ),
                    const SizedBox(width: 8),
                    const Text(
                      'Subido correctamente',
                      style: TextStyle(
                        color: Colors.green,
                        fontWeight: FontWeight.w500,
                      ),
                    ),
                  ],
                ),
              ] else if (error != null) ...[
                Row(
                  children: [
                    const Icon(Icons.error, color: Colors.red, size: 20),
                    const SizedBox(width: 8),
                    Expanded(
                      child: Text(
                        error,
                        style: const TextStyle(color: Colors.red, fontSize: 12),
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 8),
                SizedBox(
                  width: double.infinity,
                  child: ElevatedButton(
                    onPressed: uploading ? null : onUpload,
                    child: Text(uploading ? 'Reintentando...' : 'Reintentar'),
                  ),
                ),
              ] else ...[
                SizedBox(
                  width: double.infinity,
                  child: ElevatedButton(
                    onPressed: uploading ? null : onUpload,
                    child: uploading
                        ? const Row(
                            mainAxisAlignment: MainAxisAlignment.center,
                            children: [
                              SizedBox(
                                width: 16,
                                height: 16,
                                child: CircularProgressIndicator(
                                  strokeWidth: 2,
                                  valueColor: AlwaysStoppedAnimation<Color>(
                                    Colors.white,
                                  ),
                                ),
                              ),
                              SizedBox(width: 8),
                              Text('Subiendo...'),
                            ],
                          )
                        : const Text('Subir Documento'),
                  ),
                ),
              ],
            ],
          ],
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final canProceed = _frontUploaded && _backUploaded;

    return Padding(
      padding: const EdgeInsets.all(24),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const Text(
            'Subir Cédula Dominicana',
            style: TextStyle(fontSize: 20, fontWeight: FontWeight.bold),
          ),
          const SizedBox(height: 8),
          const Text(
            'Necesitamos fotos claras del frente y reverso de tu cédula para verificar tu identidad.',
            style: TextStyle(fontSize: 14, color: Colors.grey),
          ),
          const SizedBox(height: 16),

          _buildQualityGuidance(),

          Expanded(
            child: SingleChildScrollView(
              child: Column(
                children: [
                  _buildDocumentCard(
                    title: 'Frente de la Cédula',
                    icon: Icons.credit_card,
                    image: _frontImage,
                    uploaded: _frontUploaded,
                    uploading: _frontUploading,
                    error: _frontError,
                    onTap: () =>
                        _showImageSourceDialog(DocumentType.documentFront),
                    onUpload: () => _uploadDocument(DocumentType.documentFront),
                    onRetake: () {
                      setState(() {
                        _frontImage = null;
                        _frontUploaded = false;
                        _frontError = null;
                      });
                    },
                  ),
                  const SizedBox(height: 16),

                  _buildDocumentCard(
                    title: 'Reverso de la Cédula',
                    icon: Icons.credit_card,
                    image: _backImage,
                    uploaded: _backUploaded,
                    uploading: _backUploading,
                    error: _backError,
                    onTap: () =>
                        _showImageSourceDialog(DocumentType.documentBack),
                    onUpload: () => _uploadDocument(DocumentType.documentBack),
                    onRetake: () {
                      setState(() {
                        _backImage = null;
                        _backUploaded = false;
                        _backError = null;
                      });
                    },
                  ),
                ],
              ),
            ),
          ),

          const SizedBox(height: 24),
          Row(
            children: [
              Expanded(
                child: OutlinedButton(
                  onPressed: widget.onBack,
                  child: const Text('Atrás'),
                ),
              ),
              const SizedBox(width: 16),
              Expanded(
                child: ElevatedButton(
                  onPressed: canProceed ? widget.onNext : null,
                  child: const Text('Continuar'),
                ),
              ),
            ],
          ),
        ],
      ),
    );
  }
}
