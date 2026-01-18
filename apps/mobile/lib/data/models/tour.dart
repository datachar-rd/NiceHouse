enum TourType { presencial, virtual }

enum TourStatus { pending, confirmed, cancelled, completed, noShow }

class VirtualMeetingData {
  final String provider;
  final String meetingId;
  final String meetingLink;
  final String? meetingPassword;
  final String? roomName;
  final bool recordingEnabled;
  final Map<String, dynamic>? qualitySettings;
  final Map<String, bool>? features;
  final Map<String, bool>? security;
  final Map<String, String>? instructions;
  final List<Map<String, dynamic>>? fallbackOptions;
  final Map<String, dynamic>? qualityMonitoring;
  final bool? isFallback;
  final String? originalProvider;

  VirtualMeetingData({
    required this.provider,
    required this.meetingId,
    required this.meetingLink,
    this.meetingPassword,
    this.roomName,
    this.recordingEnabled = false,
    this.qualitySettings,
    this.features,
    this.security,
    this.instructions,
    this.fallbackOptions,
    this.qualityMonitoring,
    this.isFallback,
    this.originalProvider,
  });

  factory VirtualMeetingData.fromJson(Map<String, dynamic> json) {
    return VirtualMeetingData(
      provider: json['provider'] ?? '',
      meetingId: json['meeting_id'] ?? '',
      meetingLink: json['meeting_link'] ?? '',
      meetingPassword: json['meeting_password'],
      roomName: json['room_name'],
      recordingEnabled: json['recording_enabled'] ?? false,
      qualitySettings: json['quality_settings'],
      features: json['features']?.cast<String, bool>(),
      security: json['security']?.cast<String, bool>(),
      instructions: json['instructions']?.cast<String, String>(),
      fallbackOptions: json['fallback_options']?.cast<Map<String, dynamic>>(),
      qualityMonitoring: json['quality_monitoring'],
      isFallback: json['is_fallback'],
      originalProvider: json['original_provider'],
    );
  }

  Map<String, dynamic> toJson() {
    return {
      'provider': provider,
      'meeting_id': meetingId,
      'meeting_link': meetingLink,
      'meeting_password': meetingPassword,
      'room_name': roomName,
      'recording_enabled': recordingEnabled,
      'quality_settings': qualitySettings,
      'features': features,
      'security': security,
      'instructions': instructions,
      'fallback_options': fallbackOptions,
      'quality_monitoring': qualityMonitoring,
      'is_fallback': isFallback,
      'original_provider': originalProvider,
    };
  }
}

class Tour {
  final String id;
  final String propertyId;
  final String requesterId;
  final String ownerId;
  final TourType tourType;
  final TourStatus status;
  final DateTime scheduledAt;
  final int durationMinutes;
  final String? requesterNotes;
  final String? ownerNotes;
  final String? requesterPhone;
  final String? requesterEmail;
  final String? meetingLink;
  final String? meetingId;
  final String? meetingPassword;
  final VirtualMeetingData? virtualMeetingData;
  final DateTime? confirmedAt;
  final DateTime? cancelledAt;
  final DateTime? completedAt;
  final String? cancelledBy;
  final String? cancellationReason;
  final bool reminderSent24h;
  final bool reminderSent2h;
  final DateTime createdAt;
  final DateTime updatedAt;

  // Additional fields for UI
  final String? propertyTitle;
  final String? propertyAddress;
  final String? requesterName;
  final String? ownerName;
  final TourFeedback? feedback;

  Tour({
    required this.id,
    required this.propertyId,
    required this.requesterId,
    required this.ownerId,
    required this.tourType,
    required this.status,
    required this.scheduledAt,
    required this.durationMinutes,
    this.requesterNotes,
    this.ownerNotes,
    this.requesterPhone,
    this.requesterEmail,
    this.meetingLink,
    this.meetingId,
    this.meetingPassword,
    this.virtualMeetingData,
    this.confirmedAt,
    this.cancelledAt,
    this.completedAt,
    this.cancelledBy,
    this.cancellationReason,
    this.reminderSent24h = false,
    this.reminderSent2h = false,
    required this.createdAt,
    required this.updatedAt,
    this.propertyTitle,
    this.propertyAddress,
    this.requesterName,
    this.ownerName,
    this.feedback,
  });

  factory Tour.fromJson(Map<String, dynamic> json) {
    return Tour(
      id: json['id'],
      propertyId: json['property_id'],
      requesterId: json['requester_id'],
      ownerId: json['owner_id'],
      tourType: _parseTourType(json['tour_type']),
      status: _parseTourStatus(json['status']),
      scheduledAt: DateTime.parse(json['scheduled_at']),
      durationMinutes: json['duration_minutes'],
      requesterNotes: json['requester_notes'],
      ownerNotes: json['owner_notes'],
      requesterPhone: json['requester_phone'],
      requesterEmail: json['requester_email'],
      meetingLink: json['meeting_link'],
      meetingId: json['meeting_id'],
      meetingPassword: json['meeting_password'],
      virtualMeetingData: json['virtual_meeting_data'] != null
          ? VirtualMeetingData.fromJson(json['virtual_meeting_data'])
          : null,
      confirmedAt: json['confirmed_at'] != null
          ? DateTime.parse(json['confirmed_at'])
          : null,
      cancelledAt: json['cancelled_at'] != null
          ? DateTime.parse(json['cancelled_at'])
          : null,
      completedAt: json['completed_at'] != null
          ? DateTime.parse(json['completed_at'])
          : null,
      cancelledBy: json['cancelled_by'],
      cancellationReason: json['cancellation_reason'],
      reminderSent24h: json['reminder_sent_24h'] ?? false,
      reminderSent2h: json['reminder_sent_2h'] ?? false,
      createdAt: DateTime.parse(json['created_at']),
      updatedAt: DateTime.parse(json['updated_at']),
      propertyTitle: json['property_title'],
      propertyAddress: json['property_address'],
      requesterName: json['requester_name'],
      ownerName: json['owner_name'],
      feedback: json['feedback'] != null
          ? TourFeedback.fromJson(json['feedback'])
          : null,
    );
  }

  Map<String, dynamic> toJson() {
    return {
      'id': id,
      'property_id': propertyId,
      'requester_id': requesterId,
      'owner_id': ownerId,
      'tour_type': tourType.name,
      'status': status.name,
      'scheduled_at': scheduledAt.toIso8601String(),
      'duration_minutes': durationMinutes,
      'requester_notes': requesterNotes,
      'owner_notes': ownerNotes,
      'requester_phone': requesterPhone,
      'requester_email': requesterEmail,
      'meeting_link': meetingLink,
      'meeting_id': meetingId,
      'meeting_password': meetingPassword,
      'virtual_meeting_data': virtualMeetingData?.toJson(),
      'confirmed_at': confirmedAt?.toIso8601String(),
      'cancelled_at': cancelledAt?.toIso8601String(),
      'completed_at': completedAt?.toIso8601String(),
      'cancelled_by': cancelledBy,
      'cancellation_reason': cancellationReason,
      'reminder_sent_24h': reminderSent24h,
      'reminder_sent_2h': reminderSent2h,
      'created_at': createdAt.toIso8601String(),
      'updated_at': updatedAt.toIso8601String(),
      'property_title': propertyTitle,
      'property_address': propertyAddress,
      'requester_name': requesterName,
      'owner_name': ownerName,
      'feedback': feedback?.toJson(),
    };
  }

  static TourType _parseTourType(String type) {
    switch (type.toLowerCase()) {
      case 'virtual':
        return TourType.virtual;
      case 'presencial':
      default:
        return TourType.presencial;
    }
  }

  static TourStatus _parseTourStatus(String status) {
    switch (status.toLowerCase()) {
      case 'pending':
        return TourStatus.pending;
      case 'confirmed':
        return TourStatus.confirmed;
      case 'cancelled':
        return TourStatus.cancelled;
      case 'completed':
        return TourStatus.completed;
      case 'no_show':
        return TourStatus.noShow;
      default:
        return TourStatus.pending;
    }
  }

  bool get isUpcoming {
    return (status == TourStatus.pending || status == TourStatus.confirmed) &&
        scheduledAt.isAfter(DateTime.now());
  }

  bool get canBeCancelled {
    return status == TourStatus.pending || status == TourStatus.confirmed;
  }

  bool get canBeConfirmed {
    return status == TourStatus.pending;
  }

  Tour copyWith({
    String? id,
    String? propertyId,
    String? requesterId,
    String? ownerId,
    TourType? tourType,
    TourStatus? status,
    DateTime? scheduledAt,
    int? durationMinutes,
    String? requesterNotes,
    String? ownerNotes,
    String? requesterPhone,
    String? requesterEmail,
    String? meetingLink,
    String? meetingId,
    String? meetingPassword,
    VirtualMeetingData? virtualMeetingData,
    DateTime? confirmedAt,
    DateTime? cancelledAt,
    DateTime? completedAt,
    String? cancelledBy,
    String? cancellationReason,
    bool? reminderSent24h,
    bool? reminderSent2h,
    DateTime? createdAt,
    DateTime? updatedAt,
    String? propertyTitle,
    String? propertyAddress,
    String? requesterName,
    String? ownerName,
    TourFeedback? feedback,
  }) {
    return Tour(
      id: id ?? this.id,
      propertyId: propertyId ?? this.propertyId,
      requesterId: requesterId ?? this.requesterId,
      ownerId: ownerId ?? this.ownerId,
      tourType: tourType ?? this.tourType,
      status: status ?? this.status,
      scheduledAt: scheduledAt ?? this.scheduledAt,
      durationMinutes: durationMinutes ?? this.durationMinutes,
      requesterNotes: requesterNotes ?? this.requesterNotes,
      ownerNotes: ownerNotes ?? this.ownerNotes,
      requesterPhone: requesterPhone ?? this.requesterPhone,
      requesterEmail: requesterEmail ?? this.requesterEmail,
      meetingLink: meetingLink ?? this.meetingLink,
      meetingId: meetingId ?? this.meetingId,
      meetingPassword: meetingPassword ?? this.meetingPassword,
      virtualMeetingData: virtualMeetingData ?? this.virtualMeetingData,
      confirmedAt: confirmedAt ?? this.confirmedAt,
      cancelledAt: cancelledAt ?? this.cancelledAt,
      completedAt: completedAt ?? this.completedAt,
      cancelledBy: cancelledBy ?? this.cancelledBy,
      cancellationReason: cancellationReason ?? this.cancellationReason,
      reminderSent24h: reminderSent24h ?? this.reminderSent24h,
      reminderSent2h: reminderSent2h ?? this.reminderSent2h,
      createdAt: createdAt ?? this.createdAt,
      updatedAt: updatedAt ?? this.updatedAt,
      propertyTitle: propertyTitle ?? this.propertyTitle,
      propertyAddress: propertyAddress ?? this.propertyAddress,
      requesterName: requesterName ?? this.requesterName,
      ownerName: ownerName ?? this.ownerName,
      feedback: feedback ?? this.feedback,
    );
  }
}

class TourFeedback {
  final String id;
  final String tourId;
  final int? propertyRating;
  final String? propertyFeedback;
  final int? tourRating;
  final String? tourFeedback;
  final String? interestLevel;
  final bool wantsFollowup;
  final String? followupNotes;
  final String? agentNotes;
  final DateTime createdAt;
  final DateTime updatedAt;

  TourFeedback({
    required this.id,
    required this.tourId,
    this.propertyRating,
    this.propertyFeedback,
    this.tourRating,
    this.tourFeedback,
    this.interestLevel,
    this.wantsFollowup = false,
    this.followupNotes,
    this.agentNotes,
    required this.createdAt,
    required this.updatedAt,
  });

  factory TourFeedback.fromJson(Map<String, dynamic> json) {
    return TourFeedback(
      id: json['id'],
      tourId: json['tour_id'],
      propertyRating: json['property_rating'],
      propertyFeedback: json['property_feedback'],
      tourRating: json['tour_rating'],
      tourFeedback: json['tour_feedback'],
      interestLevel: json['interest_level'],
      wantsFollowup: json['wants_followup'] ?? false,
      followupNotes: json['followup_notes'],
      agentNotes: json['agent_notes'],
      createdAt: DateTime.parse(json['created_at']),
      updatedAt: DateTime.parse(json['updated_at']),
    );
  }

  Map<String, dynamic> toJson() {
    return {
      'id': id,
      'tour_id': tourId,
      'property_rating': propertyRating,
      'property_feedback': propertyFeedback,
      'tour_rating': tourRating,
      'tour_feedback': tourFeedback,
      'interest_level': interestLevel,
      'wants_followup': wantsFollowup,
      'followup_notes': followupNotes,
      'agent_notes': agentNotes,
      'created_at': createdAt.toIso8601String(),
      'updated_at': updatedAt.toIso8601String(),
    };
  }

  double? get averageRating {
    if (propertyRating != null && tourRating != null) {
      return (propertyRating! + tourRating!) / 2.0;
    }
    return propertyRating?.toDouble() ?? tourRating?.toDouble();
  }
}
