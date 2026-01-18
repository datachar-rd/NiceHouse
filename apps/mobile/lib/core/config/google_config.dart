/// Google Sign-In configuration
///
/// Contains Client IDs for Google OAuth authentication.
/// These IDs are obtained from Google Cloud Console.
class GoogleConfig {
  /// iOS Client ID from Google Cloud Console
  /// Format: YOUR_IOS_CLIENT_ID.apps.googleusercontent.com
  /// Note: iOS client needs to be added in Firebase Console when configuring iOS app
  static const String iosClientId = '';

  /// Web Client ID from Google Cloud Console (for server-side verification)
  /// Format: YOUR_WEB_CLIENT_ID.apps.googleusercontent.com
  /// From Firebase project rentem-7c970
  static const String webClientId = '411267313395-q8plspuh92lk6vf4ciemlrkchlopdjk3.apps.googleusercontent.com';

  /// OAuth scopes to request
  static const List<String> scopes = [
    'email',
    'profile',
  ];

  /// Backend API endpoint for Google authentication
  static const String authEndpoint = '/api/v1/auth/google';
}
