"""Dominican Republic specific validation utilities."""

import re
from typing import Optional, Set

# Dominican provinces
DOMINICAN_PROVINCES: Set[str] = {
    "Distrito Nacional",
    "Azua",
    "Bahoruco",
    "Barahona",
    "Dajabón",
    "Duarte",
    "Elías Piña",
    "El Seibo",
    "Espaillat",
    "Hato Mayor",
    "Hermanas Mirabal",
    "Independencia",
    "La Altagracia",
    "La Romana",
    "La Vega",
    "María Trinidad Sánchez",
    "Monseñor Nouel",
    "Monte Cristi",
    "Monte Plata",
    "Pedernales",
    "Peravia",
    "Puerto Plata",
    "Samaná",
    "Sánchez Ramírez",
    "San Cristóbal",
    "San José de Ocoa",
    "San Juan",
    "San Pedro de Macorís",
    "Santiago",
    "Santiago Rodríguez",
    "Santo Domingo",
    "Valverde",
}

# Dominican phone prefixes
DOMINICAN_PHONE_PREFIXES: Set[str] = {"809", "829", "849"}


def validate_cedula(cedula: str) -> bool:
    """
    Validate Dominican cedula using the official algorithm.

    Args:
        cedula: Cedula number (with or without dashes)

    Returns:
        True if valid, False otherwise
    """
    if not cedula:
        return False

    # Remove dashes and spaces
    cedula_clean = re.sub(r"[-\s]", "", cedula)

    # Must be exactly 11 digits
    if not re.match(r"^\d{11}$", cedula_clean):
        return False

    # Validate check digit using Dominican algorithm
    multipliers = [1, 2, 1, 2, 1, 2, 1, 2, 1, 2]
    total = 0

    for i in range(10):
        digit = int(cedula_clean[i])
        product = digit * multipliers[i]

        # If product is greater than 9, sum its digits
        if product > 9:
            product = (product // 10) + (product % 10)

        total += product

    # Calculate check digit
    check_digit = (10 - (total % 10)) % 10

    # Compare with actual check digit
    return check_digit == int(cedula_clean[10])


def format_cedula(cedula: str) -> Optional[str]:
    """
    Format cedula with standard Dominican format (XXX-XXXXXXX-X).

    Args:
        cedula: Raw cedula number

    Returns:
        Formatted cedula if valid, None otherwise
    """
    if not validate_cedula(cedula):
        return None

    cedula_clean = re.sub(r"[-\s]", "", cedula)
    return f"{cedula_clean[:3]}-{cedula_clean[3:10]}-{cedula_clean[10]}"


def validate_dominican_phone(phone: str) -> bool:
    """
    Validate Dominican phone number format.

    Args:
        phone: Phone number

    Returns:
        True if valid Dominican phone, False otherwise
    """
    if not phone:
        return False

    # Dominican phone format: +1(809|829|849)XXXXXXX
    pattern = r"^\+1(809|829|849)\d{7}$"
    return bool(re.match(pattern, phone))


def format_phone(phone: str) -> Optional[str]:
    """
    Format Dominican phone number to standard format.

    Args:
        phone: Raw phone number

    Returns:
        Formatted phone (+1XXXXXXXXXX) if valid, None otherwise
    """
    if not phone:
        return None

    # Remove all non-digit characters
    digits_only = re.sub(r"\D", "", phone)

    # Handle different input formats
    if len(digits_only) == 10:
        # Assume missing country code, check if starts with valid prefix
        if digits_only[:3] in DOMINICAN_PHONE_PREFIXES:
            formatted = f"+1{digits_only}"
        else:
            return None
    elif len(digits_only) == 11:
        # Check if starts with 1 (country code)
        if digits_only.startswith("1") and digits_only[1:4] in DOMINICAN_PHONE_PREFIXES:
            formatted = f"+{digits_only}"
        else:
            return None
    elif len(digits_only) == 12:
        # Check if already has country code
        if digits_only.startswith("1") and digits_only[1:4] in DOMINICAN_PHONE_PREFIXES:
            formatted = f"+{digits_only}"
        else:
            return None
    else:
        return None

    # Validate final format
    if validate_dominican_phone(formatted):
        return formatted

    return None


def validate_dominican_province(province: str) -> bool:
    """
    Validate Dominican province name.

    Args:
        province: Province name

    Returns:
        True if valid province, False otherwise
    """
    return province in DOMINICAN_PROVINCES


def get_province_variations(province: str) -> Set[str]:
    """
    Get common variations of a province name.

    Args:
        province: Province name

    Returns:
        Set of province name variations
    """
    variations = {province}

    # Common variations mapping
    province_variations = {
        "Distrito Nacional": {"DN", "D.N.", "Distrito Nacional", "Santo Domingo DN"},
        "Santo Domingo": {"SD", "S.D.", "Santo Domingo", "Provincia Santo Domingo"},
        "Santiago": {"Santiago de los Caballeros", "Santiago de los 30 Caballeros"},
        "Puerto Plata": {"Pto. Plata", "P. Plata"},
        "San Pedro de Macorís": {"San Pedro", "SPM", "S.P.M."},
        "San Cristóbal": {"San Cristobal"},  # With and without accent
        "María Trinidad Sánchez": {"MTS", "Nagua"},
        "Hermanas Mirabal": {"Salcedo"},
        "Monseñor Nouel": {"Bonao"},
    }

    # Find variations
    for official_name, vars_set in province_variations.items():
        if province in vars_set or province == official_name:
            variations.update(vars_set)
            variations.add(official_name)
            break

    return variations


def normalize_province(province: str) -> Optional[str]:
    """
    Normalize province name to official name.

    Args:
        province: Province name (possibly variant)

    Returns:
        Official province name if found, None otherwise
    """
    if not province:
        return None

    province_clean = province.strip()

    # Direct match
    if province_clean in DOMINICAN_PROVINCES:
        return province_clean

    # Check variations
    for official_name in DOMINICAN_PROVINCES:
        variations = get_province_variations(official_name)
        if province_clean in variations:
            return official_name

    return None


def validate_dominican_coordinates(latitude: float, longitude: float) -> bool:
    """
    Validate that coordinates are within Dominican Republic boundaries.

    Args:
        latitude: Latitude coordinate
        longitude: Longitude coordinate

    Returns:
        True if coordinates are in Dominican Republic, False otherwise
    """
    # Dominican Republic approximate boundaries
    # Latitude: 17.5° N to 19.9° N
    # Longitude: -72.0° W to -68.3° W

    if not (17.5 <= latitude <= 19.9):
        return False

    if not (-72.0 <= longitude <= -68.3):
        return False

    return True


def get_dominican_municipalities(province: str) -> Optional[Set[str]]:
    """
    Get municipalities for a given province.

    Args:
        province: Province name

    Returns:
        Set of municipalities if province exists, None otherwise
    """
    # Sample municipalities for major provinces
    # In a real application, this would come from a database
    municipalities = {
        "Distrito Nacional": {"Santo Domingo de Guzmán"},
        "Santo Domingo": {
            "Santo Domingo Este",
            "Santo Domingo Norte",
            "Santo Domingo Oeste",
            "Boca Chica",
            "San Antonio de Guerra",
            "Los Alcarrizos",
            "Pedro Brand",
        },
        "Santiago": {
            "Santiago de los Caballeros",
            "Bisonó",
            "Jánico",
            "Licey al Medio",
            "Puñal",
            "Sabana Iglesia",
            "San José de las Matas",
            "Tamboril",
            "Villa González",
        },
        "La Altagracia": {"Higüey", "San Rafael del Yuma"},
        "Puerto Plata": {
            "Puerto Plata",
            "Altamira",
            "Guananico",
            "Imbert",
            "Los Hidalgos",
            "Luperón",
            "Sosúa",
            "Villa Isabela",
            "Villa Montellano",
        },
    }

    normalized_province = normalize_province(province)
    if normalized_province:
        return municipalities.get(normalized_province)

    return None


def validate_postal_code(postal_code: str, province: Optional[str] = None) -> bool:
    """
    Validate Dominican postal code format.

    Args:
        postal_code: Postal code
        province: Optional province for additional validation

    Returns:
        True if valid format, False otherwise
    """
    if not postal_code:
        return False

    # Dominican postal codes are typically 5 digits
    if not re.match(r"^\d{5}$", postal_code):
        return False

    # Additional province-specific validation could be added here
    # For now, just validate format

    return True
