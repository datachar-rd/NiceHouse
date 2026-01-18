import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

class AppTheme {
  // Brand Colors - Light Mode (matching web globals.css)
  // Light mode uses darker teal: hsl(171, 77%, 40%)
  static const Color primaryColor = Color(0xFF17B8A6); // Teal 500 (HSL: 171, 77%, 40%)
  static const Color primaryColorLight = Color(0xFF2DD4BF); // Teal 400 for hover states

  // Brand Colors - Dark Mode (matching web globals.css)
  // Dark mode uses neon turquoise: hsl(168, 76%, 59%)
  static const Color primaryColorDark = Color(0xFF45E9CD); // Neon Turquoise (HSL: 168, 76%, 59%)

  // Dominican Republic Official Colors
  static const Color dominicanBlue = Color(0xFF1E40AF);
  static const Color dominicanRed = Color(0xFFDC2626);
  static const Color dominicanWhite = Color(0xFFFFFFFF);

  // Secondary/Accent
  static const Color secondaryColor = dominicanRed;
  static const Color secondaryColorLight = Color(0xFFEF4444);
  static const Color secondaryColorDark = Color(0xFFB91C1C);

  static const Color accentGreen = Color(0xFF10B981);
  static const Color accentOrange = Color(0xFFF59E0B);
  
  // Status colors
  static const Color errorColor = Color(0xFFDC2626);
  static const Color successColor = Color(0xFF10B981);
  static const Color warningColor = Color(0xFFF59E0B);

  // Neutral colors - Light
  static const Color backgroundColor = Color(0xFFF8FAFC);
  static const Color surfaceColor = Color(0xFFFFFFFF);
  
  // Neutral colors - Dark (Midnight)
  static const Color midnightBg = Color(0xFF0F172A);
  static const Color midnightSurface = Color(0xFF1E293B);

  // Text Colors (Light Mode)
  static const Color textPrimary = Color(0xFF0F172A); // Slate 950
  static const Color textSecondary = Color(0xFF64748B); // Slate 500
  static const Color textTertiary = Color(0xFF94A3B8); // Slate 400

  // Text Colors (Dark Mode)
  static const Color textPrimaryDark = Color(0xFFF8FAFC); // Slate 50
  static const Color textSecondaryDark = Color(0xFFCBD5E1); // Slate 300
  static const Color textTertiaryDark = Color(0xFF94A3B8); // Slate 400

  // Chart Colors (from web globals.css)
  static const Color chartColor1 = Color(0xFF17B8A6); // Teal (Primary)
  static const Color chartColor2 = Color(0xFF0EA5E9); // Sky Blue
  static const Color chartColor3 = Color(0xFFF97316); // Orange
  static const Color chartColor4 = Color(0xFFEC4899); // Pink
  static const Color chartColor5 = Color(0xFFFBBF24); // Yellow

  // Gradients (Light Mode)
  static const LinearGradient gradientPrimary = LinearGradient(
    begin: Alignment.topLeft,
    end: Alignment.bottomRight,
    colors: [Color(0xFF17B8A6), Color(0xFF0D9488)], // Teal 500 → Teal 600
  );

  static const LinearGradient gradientCaribbean = LinearGradient(
    begin: Alignment.topLeft,
    end: Alignment.bottomRight,
    colors: [Color(0xFF17B8A6), Color(0xFF0EA5E9)], // Teal → Sky Blue
  );

  static const LinearGradient gradientSunset = LinearGradient(
    begin: Alignment.topLeft,
    end: Alignment.bottomRight,
    colors: [Color(0xFFF59E0B), Color(0xFFDC2626)], // Amber → Red
  );

  // Gradients (Dark Mode)
  static const LinearGradient gradientPrimaryDark = LinearGradient(
    begin: Alignment.topLeft,
    end: Alignment.bottomRight,
    colors: [Color(0xFF45E9CD), Color(0xFF2DD4BF)], // Neon Turquoise → Teal 400
  );

  static const LinearGradient gradientCaribbeanDark = LinearGradient(
    begin: Alignment.topLeft,
    end: Alignment.bottomRight,
    colors: [Color(0xFF45E9CD), Color(0xFF38BDF8)], // Neon Turquoise → Sky 400
  );

  static const String fontFamily = 'Inter';

  static ThemeData lightTheme = ThemeData(
    useMaterial3: true,
    brightness: Brightness.light,
    fontFamily: fontFamily,
    colorScheme: ColorScheme.fromSeed(
      seedColor: primaryColor,
      primary: primaryColor,
      secondary: dominicanRed,
      surface: surfaceColor,
      background: backgroundColor,
      error: errorColor,
    ),
    textTheme: _textTheme(Brightness.light),
    appBarTheme: const AppBarTheme(
      backgroundColor: Colors.transparent,
      elevation: 0,
      centerTitle: false,
      systemOverlayStyle: SystemUiOverlayStyle.dark,
    ),
    cardTheme: CardThemeData(
      elevation: 0,
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(24)),
      color: Colors.white,
    ),
    elevatedButtonTheme: ElevatedButtonThemeData(
      style: ElevatedButton.styleFrom(
        backgroundColor: primaryColor,
        foregroundColor: const Color(0xFF0F172A), // Dark text on Turquoise
        elevation: 0,
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(16)),
        padding: const EdgeInsets.symmetric(horizontal: 24, vertical: 16),
        textStyle: const TextStyle(fontWeight: FontWeight.bold),
      ),
    ),
  );

  static ThemeData darkTheme = ThemeData(
    useMaterial3: true,
    brightness: Brightness.dark,
    fontFamily: fontFamily,
    colorScheme: ColorScheme.fromSeed(
      seedColor: primaryColorDark,
      brightness: Brightness.dark,
      primary: primaryColorDark, // Use neon turquoise for dark mode
      secondary: dominicanRed,
      surface: midnightSurface,
      background: midnightBg,
      error: errorColor,
    ),
    textTheme: _textTheme(Brightness.dark),
    appBarTheme: const AppBarTheme(
      backgroundColor: Colors.transparent,
      elevation: 0,
      centerTitle: false,
      systemOverlayStyle: SystemUiOverlayStyle.light,
    ),
    cardTheme: CardThemeData(
      elevation: 0,
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(24)),
      color: midnightSurface,
    ),
    elevatedButtonTheme: ElevatedButtonThemeData(
      style: ElevatedButton.styleFrom(
        backgroundColor: primaryColorDark,
        foregroundColor: midnightBg, // Dark text on Neon Turquoise
        elevation: 0,
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(16)),
        padding: const EdgeInsets.symmetric(horizontal: 24, vertical: 16),
        textStyle: const TextStyle(fontWeight: FontWeight.bold),
      ),
    ),
  );

  static TextTheme _textTheme(Brightness brightness) {
    final color = brightness == Brightness.light ? textPrimary : textPrimaryDark;
    return TextTheme(
      displayLarge: TextStyle(
        fontSize: 32,
        fontWeight: FontWeight.w900,
        color: color,
        letterSpacing: -1.2,
        fontStyle: FontStyle.italic,
      ),
      displayMedium: TextStyle(
        fontSize: 28,
        fontWeight: FontWeight.w900,
        color: color,
        letterSpacing: -1.0,
        fontStyle: FontStyle.italic,
      ),
      displaySmall: TextStyle(
        fontSize: 24,
        fontWeight: FontWeight.w900,
        color: color,
        letterSpacing: -0.8,
        fontStyle: FontStyle.italic,
      ),
      headlineLarge: TextStyle(
        fontSize: 22,
        fontWeight: FontWeight.w800,
        color: color,
        letterSpacing: -0.5,
      ),
      headlineMedium: TextStyle(
        fontSize: 20,
        fontWeight: FontWeight.w800,
        color: color,
        letterSpacing: -0.4,
      ),
      titleLarge: TextStyle(
        fontSize: 18,
        fontWeight: FontWeight.w700,
        color: color,
      ),
      bodyLarge: TextStyle(
        fontSize: 16,
        color: color.withOpacity(0.8),
      ),
      bodyMedium: TextStyle(
        fontSize: 14,
        color: color.withOpacity(0.6),
      ),
    );
  }
}
