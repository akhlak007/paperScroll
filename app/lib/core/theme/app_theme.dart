import 'package:flutter/material.dart';

abstract final class PaperScrollColors {
  static const ink = Color(0xFF101820);
  static const surface = Color(0xFFF7F8F6);
  static const teal = Color(0xFF087F78);
  static const accent = Color(0xFF61E4D2);
  static const muted = Color(0xFF8A969E);
  static const warning = Color(0xFFA65B14);
  static const reelBackground = Color(0xFF08141B);
}

abstract final class AppTheme {
  static ThemeData get dark => _theme(Brightness.dark);
  static ThemeData get light => _theme(Brightness.light);

  static ThemeData _theme(Brightness brightness) {
    final dark = brightness == Brightness.dark;
    final color = dark ? Colors.white : PaperScrollColors.ink;
    return ThemeData(
      brightness: brightness,
      colorScheme: dark
          ? const ColorScheme.dark(
              primary: PaperScrollColors.accent,
              secondary: PaperScrollColors.teal,
              surface: PaperScrollColors.ink,
            )
          : const ColorScheme.light(
              primary: PaperScrollColors.teal,
              secondary: PaperScrollColors.accent,
              surface: PaperScrollColors.surface,
            ),
      scaffoldBackgroundColor: dark
          ? PaperScrollColors.reelBackground
          : PaperScrollColors.surface,
      fontFamily: 'Roboto',
      textTheme: TextTheme(
        headlineMedium: TextStyle(
          fontSize: 28,
          height: 1.08,
          fontWeight: FontWeight.w800,
          color: color,
        ),
        titleLarge: TextStyle(
          fontSize: 20,
          height: 1.2,
          fontWeight: FontWeight.w700,
          color: color,
        ),
        bodyLarge: TextStyle(fontSize: 16, height: 1.4, color: color),
        bodyMedium: TextStyle(fontSize: 15, height: 1.35, color: color),
        labelLarge: TextStyle(
          fontSize: 14,
          fontWeight: FontWeight.w700,
          color: color,
        ),
      ),
      sliderTheme: const SliderThemeData(
        activeTrackColor: PaperScrollColors.accent,
        inactiveTrackColor: Color(0xFF42515A),
        thumbColor: Colors.white,
        trackHeight: 3,
      ),
      useMaterial3: true,
    );
  }
}
