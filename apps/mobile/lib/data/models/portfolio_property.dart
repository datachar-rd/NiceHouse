/// Represents a property in the user's investment portfolio
class PortfolioProperty {
  final String id;
  final String name;
  final String propertyType;
  final String purpose;

  // Location
  final String? province;
  final String? city;
  final String? sector;
  final String? address;
  final double? latitude;
  final double? longitude;

  // Purchase details
  final double? purchasePrice;
  final String purchaseCurrency;
  final DateTime? purchaseDate;
  final double? closingCosts;

  // Characteristics
  final double? areaM2;
  final int? bedrooms;
  final double? bathrooms;
  final int? parkingSpots;
  final int? yearBuilt;

  // Rental info
  final bool isRented;
  final double? monthlyRent;
  final String? rentCurrency;
  final double? occupancyRate;

  // Operating expenses
  final double? monthlyExpenses;
  final double? propertyTaxAnnual;
  final double? insuranceAnnual;
  final double? hoaMonthly;

  // Valuation
  final double? currentEstimatedValue;
  final String? notes;

  // Timestamps
  final DateTime? createdAt;
  final DateTime? updatedAt;

  const PortfolioProperty({
    required this.id,
    required this.name,
    required this.propertyType,
    required this.purpose,
    this.province,
    this.city,
    this.sector,
    this.address,
    this.latitude,
    this.longitude,
    this.purchasePrice,
    this.purchaseCurrency = 'USD',
    this.purchaseDate,
    this.closingCosts,
    this.areaM2,
    this.bedrooms,
    this.bathrooms,
    this.parkingSpots,
    this.yearBuilt,
    this.isRented = false,
    this.monthlyRent,
    this.rentCurrency,
    this.occupancyRate,
    this.monthlyExpenses,
    this.propertyTaxAnnual,
    this.insuranceAnnual,
    this.hoaMonthly,
    this.currentEstimatedValue,
    this.notes,
    this.createdAt,
    this.updatedAt,
  });

  factory PortfolioProperty.fromJson(Map<String, dynamic> json) {
    return PortfolioProperty(
      id: json['id'] as String,
      name: json['name'] as String,
      propertyType: json['property_type'] as String,
      purpose: json['purpose'] as String,
      province: json['province'] as String?,
      city: json['city'] as String?,
      sector: json['sector'] as String?,
      address: json['address'] as String?,
      latitude: (json['latitude'] as num?)?.toDouble(),
      longitude: (json['longitude'] as num?)?.toDouble(),
      purchasePrice: (json['purchase_price'] as num?)?.toDouble(),
      purchaseCurrency: json['purchase_currency'] as String? ?? 'USD',
      purchaseDate: json['purchase_date'] != null
          ? DateTime.parse(json['purchase_date'] as String)
          : null,
      closingCosts: (json['closing_costs'] as num?)?.toDouble(),
      areaM2: (json['area_m2'] as num?)?.toDouble(),
      bedrooms: json['bedrooms'] as int?,
      bathrooms: (json['bathrooms'] as num?)?.toDouble(),
      parkingSpots: json['parking_spots'] as int?,
      yearBuilt: json['year_built'] as int?,
      isRented: json['is_rented'] as bool? ?? false,
      monthlyRent: (json['monthly_rent'] as num?)?.toDouble(),
      rentCurrency: json['rent_currency'] as String?,
      occupancyRate: (json['occupancy_rate'] as num?)?.toDouble(),
      monthlyExpenses: (json['monthly_expenses'] as num?)?.toDouble(),
      propertyTaxAnnual: (json['property_tax_annual'] as num?)?.toDouble(),
      insuranceAnnual: (json['insurance_annual'] as num?)?.toDouble(),
      hoaMonthly: (json['hoa_monthly'] as num?)?.toDouble(),
      currentEstimatedValue:
          (json['current_estimated_value'] as num?)?.toDouble(),
      notes: json['notes'] as String?,
      createdAt: json['created_at'] != null
          ? DateTime.parse(json['created_at'] as String)
          : null,
      updatedAt: json['updated_at'] != null
          ? DateTime.parse(json['updated_at'] as String)
          : null,
    );
  }

  Map<String, dynamic> toJson() {
    return {
      'id': id,
      'name': name,
      'property_type': propertyType,
      'purpose': purpose,
      if (province != null) 'province': province,
      if (city != null) 'city': city,
      if (sector != null) 'sector': sector,
      if (address != null) 'address': address,
      if (latitude != null) 'latitude': latitude,
      if (longitude != null) 'longitude': longitude,
      if (purchasePrice != null) 'purchase_price': purchasePrice,
      'purchase_currency': purchaseCurrency,
      if (purchaseDate != null)
        'purchase_date': purchaseDate!.toIso8601String(),
      if (closingCosts != null) 'closing_costs': closingCosts,
      if (areaM2 != null) 'area_m2': areaM2,
      if (bedrooms != null) 'bedrooms': bedrooms,
      if (bathrooms != null) 'bathrooms': bathrooms,
      if (parkingSpots != null) 'parking_spots': parkingSpots,
      if (yearBuilt != null) 'year_built': yearBuilt,
      'is_rented': isRented,
      if (monthlyRent != null) 'monthly_rent': monthlyRent,
      if (rentCurrency != null) 'rent_currency': rentCurrency,
      if (occupancyRate != null) 'occupancy_rate': occupancyRate,
      if (monthlyExpenses != null) 'monthly_expenses': monthlyExpenses,
      if (propertyTaxAnnual != null) 'property_tax_annual': propertyTaxAnnual,
      if (insuranceAnnual != null) 'insurance_annual': insuranceAnnual,
      if (hoaMonthly != null) 'hoa_monthly': hoaMonthly,
      if (currentEstimatedValue != null)
        'current_estimated_value': currentEstimatedValue,
      if (notes != null) 'notes': notes,
    };
  }
}

/// Purpose options for portfolio properties
class PortfolioPurpose {
  static const String investment = 'investment';
  static const String vacation = 'vacation';
  static const String primaryResidence = 'primary_residence';

  static const List<Map<String, String>> options = [
    {'value': investment, 'label': 'Inversión'},
    {'value': vacation, 'label': 'Vacaciones'},
    {'value': primaryResidence, 'label': 'Residencia Principal'},
  ];
}

/// Currency options
class PortfolioCurrency {
  static const String usd = 'USD';
  static const String dop = 'DOP';

  static const List<Map<String, String>> options = [
    {'value': usd, 'label': 'USD (\$)'},
    {'value': dop, 'label': 'DOP (RD\$)'},
  ];
}
