// GENERATED CODE - DO NOT MODIFY BY HAND

part of 'portfolio_property.dart';

// **************************************************************************
// JsonSerializableGenerator
// **************************************************************************

PortfolioProperty _$PortfolioPropertyFromJson(Map<String, dynamic> json) =>
    PortfolioProperty(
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
      purchaseDate: json['purchase_date'] == null
          ? null
          : DateTime.parse(json['purchase_date'] as String),
      closingCosts: (json['closing_costs'] as num?)?.toDouble(),
      areaM2: (json['area_m2'] as num?)?.toDouble(),
      bedrooms: (json['bedrooms'] as num?)?.toInt(),
      bathrooms: (json['bathrooms'] as num?)?.toDouble(),
      parkingSpots: (json['parking_spots'] as num?)?.toInt(),
      yearBuilt: (json['year_built'] as num?)?.toInt(),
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
      createdAt: json['created_at'] == null
          ? null
          : DateTime.parse(json['created_at'] as String),
      updatedAt: json['updated_at'] == null
          ? null
          : DateTime.parse(json['updated_at'] as String),
    );

Map<String, dynamic> _$PortfolioPropertyToJson(PortfolioProperty instance) =>
    <String, dynamic>{
      'id': instance.id,
      'name': instance.name,
      'property_type': instance.propertyType,
      'purpose': instance.purpose,
      'province': instance.province,
      'city': instance.city,
      'sector': instance.sector,
      'address': instance.address,
      'latitude': instance.latitude,
      'longitude': instance.longitude,
      'purchase_price': instance.purchasePrice,
      'purchase_currency': instance.purchaseCurrency,
      'purchase_date': instance.purchaseDate?.toIso8601String(),
      'closing_costs': instance.closingCosts,
      'area_m2': instance.areaM2,
      'bedrooms': instance.bedrooms,
      'bathrooms': instance.bathrooms,
      'parking_spots': instance.parkingSpots,
      'year_built': instance.yearBuilt,
      'is_rented': instance.isRented,
      'monthly_rent': instance.monthlyRent,
      'rent_currency': instance.rentCurrency,
      'occupancy_rate': instance.occupancyRate,
      'monthly_expenses': instance.monthlyExpenses,
      'property_tax_annual': instance.propertyTaxAnnual,
      'insurance_annual': instance.insuranceAnnual,
      'hoa_monthly': instance.hoaMonthly,
      'current_estimated_value': instance.currentEstimatedValue,
      'notes': instance.notes,
      'created_at': instance.createdAt?.toIso8601String(),
      'updated_at': instance.updatedAt?.toIso8601String(),
    };

CreatePortfolioPropertyInput _$CreatePortfolioPropertyInputFromJson(
        Map<String, dynamic> json) =>
    CreatePortfolioPropertyInput(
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
      purchaseDate: json['purchase_date'] as String?,
      closingCosts: (json['closing_costs'] as num?)?.toDouble(),
      areaM2: (json['area_m2'] as num?)?.toDouble(),
      bedrooms: (json['bedrooms'] as num?)?.toInt(),
      bathrooms: (json['bathrooms'] as num?)?.toDouble(),
      parkingSpots: (json['parking_spots'] as num?)?.toInt(),
      yearBuilt: (json['year_built'] as num?)?.toInt(),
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
    );

Map<String, dynamic> _$CreatePortfolioPropertyInputToJson(
        CreatePortfolioPropertyInput instance) =>
    <String, dynamic>{
      'name': instance.name,
      'property_type': instance.propertyType,
      'purpose': instance.purpose,
      'province': instance.province,
      'city': instance.city,
      'sector': instance.sector,
      'address': instance.address,
      'latitude': instance.latitude,
      'longitude': instance.longitude,
      'purchase_price': instance.purchasePrice,
      'purchase_currency': instance.purchaseCurrency,
      'purchase_date': instance.purchaseDate,
      'closing_costs': instance.closingCosts,
      'area_m2': instance.areaM2,
      'bedrooms': instance.bedrooms,
      'bathrooms': instance.bathrooms,
      'parking_spots': instance.parkingSpots,
      'year_built': instance.yearBuilt,
      'is_rented': instance.isRented,
      'monthly_rent': instance.monthlyRent,
      'rent_currency': instance.rentCurrency,
      'occupancy_rate': instance.occupancyRate,
      'monthly_expenses': instance.monthlyExpenses,
      'property_tax_annual': instance.propertyTaxAnnual,
      'insurance_annual': instance.insuranceAnnual,
      'hoa_monthly': instance.hoaMonthly,
      'current_estimated_value': instance.currentEstimatedValue,
      'notes': instance.notes,
    };
