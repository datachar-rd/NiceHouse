/// Google user information from Google Sign-In
class GoogleUserModel {
  final String id;
  final String email;
  final String displayName;
  final String? photoUrl;
  final String idToken;

  GoogleUserModel({
    required this.id,
    required this.email,
    required this.displayName,
    this.photoUrl,
    required this.idToken,
  });

  Map<String, dynamic> toJson() {
    return {
      'id': id,
      'email': email,
      'displayName': displayName,
      'photoUrl': photoUrl,
      'idToken': idToken,
    };
  }

  @override
  String toString() {
    return 'GoogleUserModel(id: $id, email: $email, displayName: $displayName)';
  }
}
