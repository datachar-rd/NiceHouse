import 'package:json_annotation/json_annotation.dart';

part 'auth_response_model.g.dart';

/// Authentication response from backend (production format)
@JsonSerializable()
class AuthResponse {
  final String id;
  final String email;
  final String role;
  final String token;

  AuthResponse({
    required this.id,
    required this.email,
    required this.role,
    required this.token,
  });

  factory AuthResponse.fromJson(Map<String, dynamic> json) =>
      _$AuthResponseFromJson(json);

  Map<String, dynamic> toJson() => _$AuthResponseToJson(this);
}

