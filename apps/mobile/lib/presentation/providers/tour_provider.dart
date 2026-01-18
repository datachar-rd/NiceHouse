import 'package:flutter/foundation.dart';
import '../../data/models/tour.dart';
import '../../data/services/api_service.dart';
import '../../data/services/notification_service.dart';

class TourProvider with ChangeNotifier {
  final ApiService _apiService;

  List<Tour> _userTours = [];
  List<Tour> _ownerTours = [];
  bool _isLoading = false;
  String? _error;

  TourProvider(this._apiService);

  // Getters
  List<Tour> get userTours => _userTours;
  List<Tour> get ownerTours => _ownerTours;
  bool get isLoading => _isLoading;
  String? get error => _error;

  // Filter tours by status for owner
  List<Tour> get pendingTours =>
      _ownerTours.where((t) => t.status == TourStatus.pending).toList();
  List<Tour> get confirmedTours =>
      _ownerTours.where((t) => t.status == TourStatus.confirmed).toList();
  List<Tour> get completedTours =>
      _ownerTours.where((t) => t.status == TourStatus.completed).toList();
  List<Tour> get cancelledTours =>
      _ownerTours.where((t) => t.status == TourStatus.cancelled).toList();

  // Request a tour
  Future<void> requestTour({
    required String propertyId,
    required String tourType,
    required DateTime scheduledAt,
    required int durationMinutes,
    String? requesterNotes,
    String? requesterPhone,
    String? requesterEmail,
  }) async {
    _setLoading(true);
    _error = null;

    try {
      final response = await _apiService.post(
        '/tours/',
        data: {
          'property_id': propertyId,
          'tour_type': tourType,
          'scheduled_at': scheduledAt.toIso8601String(),
          'duration_minutes': durationMinutes,
          'requester_notes': requesterNotes,
          'requester_phone': requesterPhone,
          'requester_email': requesterEmail,
        },
      );

      // Add the new tour to user tours
      final tour = Tour.fromJson(response.data);
      _userTours.insert(0, tour);

      // Schedule tour reminders
      await _scheduleTourReminders(tour);

      notifyListeners();
    } catch (e) {
      _error = e.toString();
      rethrow;
    } finally {
      _setLoading(false);
    }
  }

  // Load user's requested tours
  Future<void> loadUserTours() async {
    _setLoading(true);
    _error = null;

    try {
      final response = await _apiService.get('/tours/');
      final List<dynamic> toursData = response.data['data'];

      _userTours = toursData.map((json) => Tour.fromJson(json)).toList();

      notifyListeners();
    } catch (e) {
      _error = e.toString();
    } finally {
      _setLoading(false);
    }
  }

  // Load tours for properties owned by user
  Future<void> loadOwnerTours() async {
    _setLoading(true);
    _error = null;

    try {
      final response = await _apiService.get(
        '/tours/',
        queryParameters: {'owner_only': true},
      );
      final List<dynamic> toursData = response.data['data'];

      _ownerTours = toursData.map((json) => Tour.fromJson(json)).toList();

      notifyListeners();
    } catch (e) {
      _error = e.toString();
    } finally {
      _setLoading(false);
    }
  }

  // Confirm a tour
  Future<void> confirmTour(
    String tourId,
    Map<String, dynamic> confirmationData,
  ) async {
    _setLoading(true);
    _error = null;

    try {
      final response = await _apiService.post(
        '/tours/$tourId/confirm',
        data: confirmationData,
      );
      final updatedTour = Tour.fromJson(response.data);

      // Update the tour in owner tours list
      final index = _ownerTours.indexWhere((t) => t.id == tourId);
      if (index != -1) {
        _ownerTours[index] = updatedTour;
      }

      // Show confirmation notification
      await NotificationService.showTourConfirmationNotification(updatedTour);

      notifyListeners();
    } catch (e) {
      _error = e.toString();
      rethrow;
    } finally {
      _setLoading(false);
    }
  }

  // Cancel a tour
  Future<void> cancelTour(String tourId, String reason) async {
    _setLoading(true);
    _error = null;

    try {
      final response = await _apiService.post(
        '/tours/$tourId/cancel',
        data: {'cancellation_reason': reason},
      );
      final updatedTour = Tour.fromJson(response.data);

      // Update the tour in both lists
      final ownerIndex = _ownerTours.indexWhere((t) => t.id == tourId);
      if (ownerIndex != -1) {
        _ownerTours[ownerIndex] = updatedTour;
      }

      final userIndex = _userTours.indexWhere((t) => t.id == tourId);
      if (userIndex != -1) {
        _userTours[userIndex] = updatedTour;
      }

      // Cancel scheduled reminders
      await _cancelTourReminders(tourId);

      // Show cancellation notification
      await NotificationService.showTourCancellationNotification(
        updatedTour,
        reason,
      );

      notifyListeners();
    } catch (e) {
      _error = e.toString();
      rethrow;
    } finally {
      _setLoading(false);
    }
  }

  // Complete a tour
  Future<void> completeTour(String tourId) async {
    _setLoading(true);
    _error = null;

    try {
      final response = await _apiService.post('/tours/$tourId/complete');
      final updatedTour = Tour.fromJson(response.data);

      // Update the tour in owner tours list
      final index = _ownerTours.indexWhere((t) => t.id == tourId);
      if (index != -1) {
        _ownerTours[index] = updatedTour;
      }

      notifyListeners();
    } catch (e) {
      _error = e.toString();
      rethrow;
    } finally {
      _setLoading(false);
    }
  }

  // Submit tour feedback
  Future<void> submitFeedback(
    String tourId,
    Map<String, dynamic> feedbackData,
  ) async {
    _setLoading(true);
    _error = null;

    try {
      await _apiService.post('/tours/$tourId/feedback', data: feedbackData);

      // Reload user tours to get updated feedback
      await loadUserTours();
    } catch (e) {
      _error = e.toString();
      rethrow;
    } finally {
      _setLoading(false);
    }
  }

  // Get tour statistics
  Future<Map<String, dynamic>> getTourStats() async {
    try {
      final response = await _apiService.get('/tours/stats');
      return response.data;
    } catch (e) {
      _error = e.toString();
      rethrow;
    }
  }

  // Check availability
  Future<List<Map<String, dynamic>>> checkAvailability({
    required String userId,
    required DateTime dateFrom,
    required DateTime dateTo,
    int durationMinutes = 60,
  }) async {
    try {
      final response = await _apiService.post(
        '/tours/availability/check',
        data: {
          'user_id': userId,
          'date_from': dateFrom.toIso8601String(),
          'date_to': dateTo.toIso8601String(),
          'duration_minutes': durationMinutes,
        },
      );

      return List<Map<String, dynamic>>.from(response.data['available_slots']);
    } catch (e) {
      _error = e.toString();
      rethrow;
    }
  }

  // Private methods
  void _setLoading(bool loading) {
    _isLoading = loading;
    notifyListeners();
  }

  void clearError() {
    _error = null;
    notifyListeners();
  }

  // Schedule tour reminders
  Future<void> _scheduleTourReminders(Tour tour) async {
    try {
      final tourTime = tour.scheduledAt;
      final now = DateTime.now();

      // Schedule 24h reminder
      final reminder24h = tourTime.subtract(const Duration(hours: 24));
      if (reminder24h.isAfter(now)) {
        await NotificationService.scheduleTourReminder(
          tour: tour,
          reminderTime: reminder24h,
          reminderType: '24h',
        );
      }

      // Schedule 2h reminder
      final reminder2h = tourTime.subtract(const Duration(hours: 2));
      if (reminder2h.isAfter(now)) {
        await NotificationService.scheduleTourReminder(
          tour: tour,
          reminderTime: reminder2h,
          reminderType: '2h',
        );
      }
    } catch (e) {
      // Don't fail the tour creation if reminders fail
      _error = 'Tour creado, pero no se pudieron programar los recordatorios';
    }
  }

  // Cancel tour reminders
  Future<void> _cancelTourReminders(String tourId) async {
    try {
      await NotificationService.cancelTourReminder(
        tourId: tourId,
        reminderType: '24h',
      );
      await NotificationService.cancelTourReminder(
        tourId: tourId,
        reminderType: '2h',
      );
    } catch (e) {
      // Don't fail the cancellation if reminder cancellation fails
      // Just log the error
    }
  }
}
