import 'dart:io';
import 'package:flutter/material.dart';
import 'package:camera/camera.dart';
import 'package:image_picker/image_picker.dart';
import 'package:provider/provider.dart';
import '../../providers/verification_provider.dart';

class SelfieCaptureWidget extends StatefulWidget {
  final Function(File) onSelfieCapture;
  final VoidCallback onBack;

  const SelfieCaptureWidget({
    Key? key,
    required this.onSelfieCapture,
    required this.onBack,
  }) : super(key: key);

  @override
  State<SelfieCaptureWidget> createState() => _SelfieCaptureWidgetState();
}

class _SelfieCaptureWidgetState extends State<SelfieCaptureWidget> {
  CameraController? _cameraController;
  List<CameraDescription>? _cameras;
  bool _isCameraInitialized = false;
  bool _isCapturing = false;
  File? _capturedImage;
  bool _uploading = false;
  bool _uploaded = false;
  String? _error;
  double? _livenessScore;
  final ImagePicker _picker = ImagePicker();

  @override
  void initState() {
    super.initState();
    _initializeCamera();
  }

  @override
  void dispose() {
    _cameraController?.dispose();
    super.dispose();
  }

  Future<void> _initializeCamera() async {
    try {
      _cameras = await availableCameras();
      if (_cameras!.isNotEmpty) {
        // Find front camera
        final frontCamera = _cameras!.firstWhere(
          (camera) => camera.lensDirection == CameraLensDirection.front,
          orElse: () => _cameras!.first,
        );

        _cameraController = CameraController(
          frontCamera,
          ResolutionPreset.medium,
          enableAudio: false,
        );

        await _cameraController!.initialize();

        if (mounted) {
          setState(() {
            _isCameraInitialized = true;
          });
        }
      }
    } catch (e) {
      setState(() {
        _error = 'Error al inicializar la cámara: $e';
      });
    }
  }

  Future<void> _capturePhoto() async {
    if (_cameraController == null || !_cameraController!.value.isInitialized) {
      return;
    }

    setState(() {
      _isCapturing = true;
    });

    try {
      final XFile image = await _cameraController!.takePicture();
      setState(() {
        _capturedImage = File(image.path);
        _isCapturing = false;
        _error = null;
      });
    } catch (e) {
      setState(() {
        _isCapturing = false;
        _error = 'Error al capturar foto: $e';
      });
    }
  }

  Future<void> _pickFromGallery() async {
    try {
      final XFile? image = await _picker.pickImage(
        source: ImageSource.gallery,
        imageQuality: 80,
        maxWidth: 1080,
        maxHeight: 1080,
      );

      if (image != null) {
        setState(() {
          _capturedImage = File(image.path);
          _error = null;
        });
      }
    } catch (e) {
      setState(() {
        _error = 'Error al seleccionar imagen: $e';
      });
    }
  }

  Future<void> _uploadSelfie() async {
    if (_capturedImage == null) return;

    setState(() {
      _uploading = true;
      _error = null;
    });

    try {
      final provider = context.read<VerificationProvider>();
      final result = await provider.uploadSelfie(_capturedImage!);

      setState(() {
        _uploaded = true;
        _uploading = false;
        _livenessScore = result['liveness_score'];
      });

      widget.onSelfieCapture(_capturedImage!);
    } catch (e) {
      setState(() {
        _uploading = false;
        _error = e.toString();
      });
    }
  }

  void _retakeSelfie() {
    setState(() {
      _capturedImage = null;
      _uploaded = false;
      _error = null;
      _livenessScore = null;
    });
  }

  Widget _buildLivenessGuidance() {
    return Container(
      margin: const EdgeInsets.only(bottom: 24),
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: Colors.green[50],
        border: Border.all(color: Colors.green[200]!),
        borderRadius: BorderRadius.circular(8),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Icon(Icons.face, color: Colors.green[700], size: 20),
              const SizedBox(width: 8),
              Text(
                'Consejos para una buena selfie',
                style: TextStyle(
                  fontWeight: FontWeight.w600,
                  color: Colors.green[900],
                ),
              ),
            ],
          ),
          const SizedBox(height: 8),
          ...const [
                '• Mira directamente a la cámara',
                '• Asegúrate de tener buena iluminación',
                '• Mantén una expresión neutral',
                '• No uses lentes oscuros o sombreros',
                '• Tu rostro debe ocupar la mayor parte de la foto',
              ]
              .map(
                (tip) => Padding(
                  padding: const EdgeInsets.only(bottom: 2),
                  child: Text(
                    tip,
                    style: TextStyle(fontSize: 13, color: Colors.green[800]),
                  ),
                ),
              )
              .toList(),
        ],
      ),
    );
  }

  Widget _buildCameraPreview() {
    if (!_isCameraInitialized || _cameraController == null) {
      return Container(
        height: 300,
        decoration: BoxDecoration(
          color: Colors.grey[200],
          borderRadius: BorderRadius.circular(12),
        ),
        child: const Center(child: CircularProgressIndicator()),
      );
    }

    return Container(
      height: 300,
      decoration: BoxDecoration(
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: Colors.grey[300]!),
      ),
      child: ClipRRect(
        borderRadius: BorderRadius.circular(12),
        child: Stack(
          children: [
            CameraPreview(_cameraController!),

            // Face guide overlay
            Center(
              child: Container(
                width: 200,
                height: 250,
                decoration: BoxDecoration(
                  border: Border.all(
                    color: Colors.white.withOpacity(0.8),
                    width: 2,
                  ),
                  borderRadius: BorderRadius.circular(100),
                ),
              ),
            ),

            // Capture button
            Positioned(
              bottom: 20,
              left: 0,
              right: 0,
              child: Row(
                mainAxisAlignment: MainAxisAlignment.spaceEvenly,
                children: [
                  FloatingActionButton(
                    heroTag: "gallery",
                    onPressed: _pickFromGallery,
                    backgroundColor: Colors.white,
                    child: const Icon(Icons.photo_library, color: Colors.black),
                  ),
                  FloatingActionButton.large(
                    heroTag: "capture",
                    onPressed: _isCapturing ? null : _capturePhoto,
                    backgroundColor: Colors.white,
                    child: _isCapturing
                        ? const CircularProgressIndicator()
                        : const Icon(
                            Icons.camera_alt,
                            color: Colors.black,
                            size: 32,
                          ),
                  ),
                  FloatingActionButton(
                    heroTag: "switch",
                    onPressed: _switchCamera,
                    backgroundColor: Colors.white,
                    child: const Icon(
                      Icons.flip_camera_ios,
                      color: Colors.black,
                    ),
                  ),
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }

  Future<void> _switchCamera() async {
    if (_cameras == null || _cameras!.length < 2) return;

    final currentCamera = _cameraController!.description;
    final newCamera = _cameras!.firstWhere(
      (camera) => camera != currentCamera,
      orElse: () => currentCamera,
    );

    await _cameraController!.dispose();
    _cameraController = CameraController(
      newCamera,
      ResolutionPreset.medium,
      enableAudio: false,
    );

    await _cameraController!.initialize();
    setState(() {});
  }

  Widget _buildCapturedImage() {
    return Column(
      children: [
        Container(
          height: 300,
          decoration: BoxDecoration(
            borderRadius: BorderRadius.circular(12),
            border: Border.all(color: Colors.grey[300]!),
          ),
          child: ClipRRect(
            borderRadius: BorderRadius.circular(12),
            child: Image.file(
              _capturedImage!,
              width: double.infinity,
              fit: BoxFit.cover,
            ),
          ),
        ),
        const SizedBox(height: 16),

        if (_uploaded) ...[
          Container(
            padding: const EdgeInsets.all(12),
            decoration: BoxDecoration(
              color: Colors.green[50],
              border: Border.all(color: Colors.green[200]!),
              borderRadius: BorderRadius.circular(8),
            ),
            child: Row(
              children: [
                const Icon(Icons.check_circle, color: Colors.green),
                const SizedBox(width: 8),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      const Text(
                        'Selfie subida correctamente',
                        style: TextStyle(
                          color: Colors.green,
                          fontWeight: FontWeight.w600,
                        ),
                      ),
                      if (_livenessScore != null)
                        Text(
                          'Puntuación de vida: ${(_livenessScore! * 100).toStringAsFixed(1)}%',
                          style: TextStyle(
                            color: Colors.green[700],
                            fontSize: 12,
                          ),
                        ),
                    ],
                  ),
                ),
              ],
            ),
          ),
        ] else if (_error != null) ...[
          Container(
            padding: const EdgeInsets.all(12),
            decoration: BoxDecoration(
              color: Colors.red[50],
              border: Border.all(color: Colors.red[200]!),
              borderRadius: BorderRadius.circular(8),
            ),
            child: Row(
              children: [
                const Icon(Icons.error, color: Colors.red),
                const SizedBox(width: 8),
                Expanded(
                  child: Text(
                    _error!,
                    style: const TextStyle(color: Colors.red, fontSize: 12),
                  ),
                ),
              ],
            ),
          ),
        ],

        const SizedBox(height: 16),
        Row(
          children: [
            Expanded(
              child: OutlinedButton.icon(
                onPressed: _retakeSelfie,
                icon: const Icon(Icons.refresh),
                label: const Text('Tomar Otra'),
              ),
            ),
            const SizedBox(width: 16),
            if (!_uploaded)
              Expanded(
                child: ElevatedButton(
                  onPressed: _uploading ? null : _uploadSelfie,
                  child: _uploading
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
                      : const Text('Subir Selfie'),
                ),
              ),
          ],
        ),

        if (_error != null && !_uploaded) ...[
          const SizedBox(height: 8),
          SizedBox(
            width: double.infinity,
            child: OutlinedButton(
              onPressed: _uploading ? null : _uploadSelfie,
              child: const Text('Reintentar'),
            ),
          ),
        ],
      ],
    );
  }

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.all(24),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const Text(
            'Selfie de Verificación',
            style: TextStyle(fontSize: 20, fontWeight: FontWeight.bold),
          ),
          const SizedBox(height: 8),
          const Text(
            'Toma una selfie clara para verificar que eres la persona de la cédula.',
            style: TextStyle(fontSize: 14, color: Colors.grey),
          ),
          const SizedBox(height: 16),

          _buildLivenessGuidance(),

          Expanded(
            child: SingleChildScrollView(
              child: Column(
                children: [
                  if (_capturedImage == null) ...[
                    if (_error != null && !_error!.contains('cámara')) ...[
                      Container(
                        padding: const EdgeInsets.all(12),
                        margin: const EdgeInsets.only(bottom: 16),
                        decoration: BoxDecoration(
                          color: Colors.red[50],
                          border: Border.all(color: Colors.red[200]!),
                          borderRadius: BorderRadius.circular(8),
                        ),
                        child: Row(
                          children: [
                            const Icon(Icons.error, color: Colors.red),
                            const SizedBox(width: 8),
                            Expanded(
                              child: Text(
                                _error!,
                                style: const TextStyle(
                                  color: Colors.red,
                                  fontSize: 12,
                                ),
                              ),
                            ),
                          ],
                        ),
                      ),
                    ],
                    _buildCameraPreview(),
                  ] else ...[
                    _buildCapturedImage(),
                  ],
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
                  onPressed: _uploaded
                      ? () {
                          // Navigate to next step
                          Navigator.of(context).pop();
                        }
                      : null,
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
