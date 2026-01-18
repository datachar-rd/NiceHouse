import 'dart:convert';
import 'package:http/http.dart' as http;
import '../models/tour.dart';
import '../../core/config/app_config.dart';
import '../../core/utils/app_logger.dart';

class VirtualTourService {
  static const String _baseUrl = '${AppConfig.apiBaseUrl}/virtual-tours';
  final AppLogger _logger = AppLogger();

  /// Test connection quality for virtual tours
  Future<Map<String, dynamic>> testConnectionQuality() async {
    try {
      final response = await http.get(
        Uri.parse('$_baseUrl/connection/test'),
        headers: {
          'Content-Type': 'application/json',
          // Add auth headers here
        },
      );

      if (response.statusCode == 200) {
        return json.decode(response.body);
      } else {
        throw Exception(
          'Failed to test connection quality: ${response.statusCode}',
        );
      }
    } catch (e) {
      _logger.error('Error testing connection quality', e);
      // Return mock data for development
      return {
        'quality_score': 75,
        'quality_rating': 'good',
        'recommendations': [
          'Standard video recommended',
          'Most features available',
        ],
        'network_info': {
          'estimated_bandwidth': '3750kbps',
          'latency': '25ms',
          'packet_loss': '2.5%',
          'jitter': '5.0ms',
        },
        'device_compatibility': {
          'camera': true,
          'microphone': true,
          'speakers': true,
          'browser_supported': true,
        },
        'tested_at': DateTime.now().toIso8601String(),
      };
    }
  }

  /// Check virtual tour readiness
  Future<Map<String, dynamic>> checkVirtualTourReadiness(String tourId) async {
    try {
      final response = await http.get(
        Uri.parse('${AppConfig.apiBaseUrl}/tours/$tourId/virtual/readiness'),
        headers: {
          'Content-Type': 'application/json',
          // Add auth headers here
        },
      );

      if (response.statusCode == 200) {
        return json.decode(response.body);
      } else {
        throw Exception(
          'Failed to check virtual tour readiness: ${response.statusCode}',
        );
      }
    } catch (e) {
      _logger.error('Error checking virtual tour readiness', e);
      rethrow;
    }
  }

  /// Handle virtual tour issues
  Future<Map<String, dynamic>> handleVirtualTourIssues(
    String tourId,
    String issueType,
  ) async {
    try {
      final response = await http.post(
        Uri.parse(
          '${AppConfig.apiBaseUrl}/tours/$tourId/virtual/issues?issue_type=$issueType',
        ),
        headers: {
          'Content-Type': 'application/json',
          // Add auth headers here
        },
      );

      if (response.statusCode == 200) {
        return json.decode(response.body);
      } else {
        throw Exception(
          'Failed to handle virtual tour issues: ${response.statusCode}',
        );
      }
    } catch (e) {
      _logger.error('Error handling virtual tour issues', e);
      rethrow;
    }
  }

  /// Create virtual meeting
  Future<VirtualMeetingData> createVirtualMeeting({
    required String tourId,
    required DateTime scheduledAt,
    int durationMinutes = 60,
    String provider = 'jitsi',
    bool recordingEnabled = true,
    Map<String, dynamic>? qualitySettings,
  }) async {
    try {
      final response = await http.post(
        Uri.parse('$_baseUrl/meetings'),
        headers: {
          'Content-Type': 'application/json',
          // Add auth headers here
        },
        body: json.encode({
          'tour_id': tourId,
          'scheduled_at': scheduledAt.toIso8601String(),
          'duration_minutes': durationMinutes,
          'provider': provider,
          'recording_enabled': recordingEnabled,
          'quality_settings': qualitySettings,
        }),
      );

      if (response.statusCode == 200) {
        final data = json.decode(response.body);
        return VirtualMeetingData.fromJson(data);
      } else {
        throw Exception(
          'Failed to create virtual meeting: ${response.statusCode}',
        );
      }
    } catch (e) {
      _logger.error('Error creating virtual meeting', e);
      rethrow;
    }
  }

  /// Start recording
  Future<Map<String, dynamic>> startRecording(
    VirtualMeetingData meetingData,
  ) async {
    try {
      final response = await http.post(
        Uri.parse('$_baseUrl/meetings/recording/start'),
        headers: {
          'Content-Type': 'application/json',
          // Add auth headers here
        },
        body: json.encode({'meeting_data': meetingData.toJson()}),
      );

      if (response.statusCode == 200) {
        return json.decode(response.body);
      } else {
        throw Exception('Failed to start recording: ${response.statusCode}');
      }
    } catch (e) {
      _logger.error('Error starting recording', e);
      rethrow;
    }
  }

  /// Stop recording
  Future<Map<String, dynamic>> stopRecording(
    VirtualMeetingData meetingData,
  ) async {
    try {
      final response = await http.post(
        Uri.parse('$_baseUrl/meetings/recording/stop'),
        headers: {
          'Content-Type': 'application/json',
          // Add auth headers here
        },
        body: json.encode({'meeting_data': meetingData.toJson()}),
      );

      if (response.statusCode == 200) {
        return json.decode(response.body);
      } else {
        throw Exception('Failed to stop recording: ${response.statusCode}');
      }
    } catch (e) {
      _logger.error('Error stopping recording', e);
      rethrow;
    }
  }

  /// Share recording
  Future<Map<String, dynamic>> shareRecording({
    required VirtualMeetingData meetingData,
    required List<String> recipients,
    int expiryDays = 30,
  }) async {
    try {
      final response = await http.post(
        Uri.parse('$_baseUrl/meetings/recording/share'),
        headers: {
          'Content-Type': 'application/json',
          // Add auth headers here
        },
        body: json.encode({
          'meeting_data': meetingData.toJson(),
          'recipients': recipients,
          'expiry_days': expiryDays,
        }),
      );

      if (response.statusCode == 200) {
        return json.decode(response.body);
      } else {
        throw Exception('Failed to share recording: ${response.statusCode}');
      }
    } catch (e) {
      _logger.error('Error sharing recording', e);
      rethrow;
    }
  }

  /// Get supported providers
  Future<List<Map<String, dynamic>>> getSupportedProviders() async {
    try {
      final response = await http.get(
        Uri.parse('$_baseUrl/providers'),
        headers: {
          'Content-Type': 'application/json',
          // Add auth headers here
        },
      );

      if (response.statusCode == 200) {
        final List<dynamic> data = json.decode(response.body);
        return data.cast<Map<String, dynamic>>();
      } else {
        throw Exception(
          'Failed to get supported providers: ${response.statusCode}',
        );
      }
    } catch (e) {
      _logger.error('Error getting supported providers', e);
      // Return mock data for development
      return [
        {
          'id': 'jitsi',
          'name': 'Jitsi Meet',
          'description': 'Free, open-source video conferencing',
          'features': [
            'No app required',
            'Browser-based',
            'Free',
            'Screen sharing',
            'Chat',
          ],
          'available': true,
          'recording_support': 'limited',
          'max_participants': 10,
          'quality_features': {
            'hd_video': true,
            'noise_suppression': true,
            'bandwidth_adaptation': true,
            'connection_quality_indicator': true,
          },
        },
      ];
    }
  }

  /// Get meeting analytics
  Future<Map<String, dynamic>> getMeetingAnalytics(
    VirtualMeetingData meetingData,
  ) async {
    try {
      final response = await http.get(
        Uri.parse('$_baseUrl/meetings/analytics'),
        headers: {
          'Content-Type': 'application/json',
          // Add auth headers here
        },
      );

      if (response.statusCode == 200) {
        return json.decode(response.body);
      } else {
        throw Exception(
          'Failed to get meeting analytics: ${response.statusCode}',
        );
      }
    } catch (e) {
      _logger.error('Error getting meeting analytics', e);
      // Return mock data for development
      return {
        'meeting_id': meetingData.meetingId,
        'provider': meetingData.provider,
        'duration_actual': 65,
        'participants': {
          'total_joined': 3,
          'peak_concurrent': 2,
          'average_duration': 58,
        },
        'quality_metrics': {
          'average_video_quality': 'HD',
          'connection_issues': 1,
          'audio_quality_score': 85,
          'video_quality_score': 88,
        },
        'features_used': {
          'screen_sharing': true,
          'chat_messages': 5,
          'recording': meetingData.recordingEnabled,
          'file_sharing': false,
        },
        'technical_issues': [],
        'satisfaction_indicators': {
          'meeting_completed': true,
          'early_exits': 0,
          'reconnections': 1,
        },
        'generated_at': DateTime.now().toIso8601String(),
      };
    }
  }

  /// Launch virtual tour meeting
  Future<bool> launchVirtualTour(VirtualMeetingData meetingData) async {
    try {
      // This would typically use url_launcher to open the meeting link
      // For now, we'll just log the action
      _logger.info('Launching virtual tour: ${meetingData.meetingLink}');

      // In a real implementation:
      // await launchUrl(Uri.parse(meetingData.meetingLink));

      return true;
    } catch (e) {
      _logger.error('Error launching virtual tour', e);
      return false;
    }
  }

  /// Copy meeting info to clipboard
  Future<bool> copyMeetingInfo(
    VirtualMeetingData meetingData,
    DateTime scheduledAt,
    int durationMinutes,
  ) async {
    try {
      final info =
          '''
Tour Virtual - NiceHouse RD

Enlace: ${meetingData.meetingLink}
${meetingData.meetingPassword != null ? 'Contraseña: ${meetingData.meetingPassword}' : ''}
${meetingData.meetingId.isNotEmpty ? 'ID de reunión: ${meetingData.meetingId}' : ''}

Fecha: ${scheduledAt.toString()}
Duración: $durationMinutes minutos

Instrucciones:
${meetingData.instructions?['es'] ?? 'Haz clic en el enlace para unirte al tour virtual'}
      '''
              .trim();

      // This would typically use Clipboard.setData
      // For now, we'll just log the action
      _logger.info('Copying meeting info to clipboard');

      // In a real implementation:
      // await Clipboard.setData(ClipboardData(text: info));

      return true;
    } catch (e) {
      _logger.error('Error copying meeting info', e);
      return false;
    }
  }

  /// Validate meeting data
  bool validateMeetingData(VirtualMeetingData meetingData) {
    return meetingData.provider.isNotEmpty &&
        meetingData.meetingId.isNotEmpty &&
        meetingData.meetingLink.isNotEmpty;
  }

  /// Get quality recommendations based on score
  List<String> getQualityRecommendations(int qualityScore) {
    if (qualityScore >= 80) {
      return ['HD video recommended', 'All features available'];
    } else if (qualityScore >= 60) {
      return ['Standard video recommended', 'Most features available'];
    } else if (qualityScore >= 40) {
      return [
        'Consider audio-only mode',
        'Disable video for better performance',
      ];
    } else {
      return [
        'Audio-only recommended',
        'Consider phone dial-in',
        'Check internet connection',
      ];
    }
  }

  /// Get quality color based on score
  String getQualityColor(int qualityScore) {
    if (qualityScore >= 80) return 'green';
    if (qualityScore >= 60) return 'yellow';
    if (qualityScore >= 40) return 'orange';
    return 'red';
  }
}
