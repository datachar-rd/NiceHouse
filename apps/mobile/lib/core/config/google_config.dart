/// Google Sign-In configuration
///
/// Contains Client IDs for Google OAuth authentication.
/// These IDs are obtained from Google Cloud Console.
class GoogleConfig {
  /// iOS Client ID from Google Cloud Console
  /// Format: YOUR_IOS_CLIENT_ID.apps.googleusercontent.com
  static const String iosClientId = 'YOUR_GOOGLE_IOS_CLIENT_ID.apps.googleusercontent.com';

  /// Web Client ID from Google Cloud Console (for server-side verification)
  /// Format: YOUR_WEB_CLIENT_ID.apps.googleusercontent.com
  static const String webClientId = 'YOUR_GOOGLE_WEB_CLIENT_ID.apps.googleusercontent.com';

  /// OAuth scopes to request
  static const List<String> scopes = [
    'email',
    'profile',
  ];

  /// Backend API endpoint for Google authentication
  static const String authEndpoint = '/api/v1/auth/google';
}
