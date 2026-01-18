import '../../core/constants/app_constants.dart';

class FormValidators {
  // Email validation
  static String? email(String? value) {
    if (value == null || value.trim().isEmpty) {
      return 'El correo electrónico es requerido';
    }

    final emailRegex = RegExp(
      r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$',
    );
    if (!emailRegex.hasMatch(value.trim())) {
      return 'Ingresa un correo electrónico válido';
    }

    return null;
  }

  // Password validation
  static String? password(String? value) {
    if (value == null || value.isEmpty) {
      return 'La contraseña es requerida';
    }

    if (value.length < 6) {
      return 'La contraseña debe tener al menos 6 caracteres';
    }

    return null;
  }

  // Strong password validation
  static String? strongPassword(String? value) {
    if (value == null || value.isEmpty) {
      return 'La contraseña es requerida';
    }

    if (value.length < 8) {
      return 'La contraseña debe tener al menos 8 caracteres';
    }

    // Check for uppercase letter
    if (!RegExp(r'[A-Z]').hasMatch(value)) {
      return 'La contraseña debe tener al menos una mayúscula';
    }

    // Check for lowercase letter
    if (!RegExp(r'[a-z]').hasMatch(value)) {
      return 'La contraseña debe tener al menos una minúscula';
    }

    // Check for number
    if (!RegExp(r'[0-9]').hasMatch(value)) {
      return 'La contraseña debe tener al menos un número';
    }

    return null;
  }

  // Confirm password validation
  static String? confirmPassword(String? value, String? originalPassword) {
    if (value == null || value.isEmpty) {
      return 'Confirma tu contraseña';
    }

    if (value != originalPassword) {
      return 'Las contraseñas no coinciden';
    }

    return null;
  }

  // Required field validation
  static String? required(String? value, [String? fieldName]) {
    if (value == null || value.trim().isEmpty) {
      return '${fieldName ?? 'Este campo'} es requerido';
    }
    return null;
  }

  // Name validation
  static String? name(String? value) {
    if (value == null || value.trim().isEmpty) {
      return 'El nombre es requerido';
    }

    if (value.trim().length < 2) {
      return 'El nombre debe tener al menos 2 caracteres';
    }

    // Only allow letters, spaces, and common name characters
    if (!RegExp(r"^[a-zA-ZñÑáéíóúÁÉÍÓÚüÜ\s'.-]+$").hasMatch(value.trim())) {
      return 'El nombre contiene caracteres inválidos';
    }

    return null;
  }

  // Phone validation (Dominican format)
  static String? phone(String? value) {
    if (value == null || value.trim().isEmpty) {
      return 'El teléfono es requerido';
    }

    // Remove all non-digit characters for validation
    final digitsOnly = value.replaceAll(RegExp(r'\D'), '');

    // Dominican phone format: +1-XXX-XXX-XXXX or 1XXXXXXXXXX
    if (digitsOnly.length == 11 && digitsOnly.startsWith('1')) {
      return null; // Valid Dominican number with country code
    } else if (digitsOnly.length == 10) {
      return null; // Valid Dominican number without country code
    }

    return 'Ingresa un número de teléfono válido';
  }

  // Cédula validation (Dominican ID format)
  static String? cedula(String? value) {
    if (value == null || value.trim().isEmpty) {
      return null; // Cédula is optional in some cases
    }

    // Remove hyphens and spaces
    final cleanValue = value.replaceAll(RegExp(r'[\s-]'), '');

    // Dominican cédula format: XXX-XXXXXXX-X (11 digits total)
    if (!RegExp(
      AppConstants.cedulaPattern.replaceAll(r'\-\?', ''),
    ).hasMatch(cleanValue)) {
      return 'Ingresa una cédula válida (XXX-XXXXXXX-X)';
    }

    if (cleanValue.length != 11) {
      return 'La cédula debe tener 11 dígitos';
    }

    return null;
  }

  // Price validation
  static String? price(String? value) {
    if (value == null || value.trim().isEmpty) {
      return 'El precio es requerido';
    }

    final doubleValue = double.tryParse(
      value.replaceAll(RegExp(r'[^\d.]'), ''),
    );
    if (doubleValue == null || doubleValue <= 0) {
      return 'Ingresa un precio válido';
    }

    return null;
  }

  // Number validation
  static String? number(String? value, {int? min, int? max}) {
    if (value == null || value.trim().isEmpty) {
      return 'Este campo es requerido';
    }

    final intValue = int.tryParse(value);
    if (intValue == null) {
      return 'Ingresa un número válido';
    }

    if (min != null && intValue < min) {
      return 'El número debe ser mayor o igual a $min';
    }

    if (max != null && intValue > max) {
      return 'El número debe ser menor o igual a $max';
    }

    return null;
  }

  // URL validation
  static String? url(String? value) {
    if (value == null || value.trim().isEmpty) {
      return null; // URL is optional in most cases
    }

    try {
      final uri = Uri.parse(value.trim());
      if (!uri.hasScheme || !uri.hasAuthority) {
        return 'Ingresa una URL válida';
      }
      return null;
    } catch (e) {
      return 'Ingresa una URL válida';
    }
  }

  // Length validation
  static String? length(
    String? value, {
    int? min,
    int? max,
    String? fieldName,
  }) {
    if (value == null) {
      value = '';
    }

    final field = fieldName ?? 'Este campo';

    if (min != null && value.length < min) {
      return '$field debe tener al menos $min caracteres';
    }

    if (max != null && value.length > max) {
      return '$field no puede tener más de $max caracteres';
    }

    return null;
  }

  // Custom validation combiner
  static String? combine(List<String? Function()> validators) {
    for (final validator in validators) {
      final result = validator();
      if (result != null) {
        return result;
      }
    }
    return null;
  }
}
