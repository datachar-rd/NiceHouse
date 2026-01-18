import 'package:equatable/equatable.dart';
import 'package:intl/intl.dart';
import 'package:json_annotation/json_annotation.dart';

part 'property.g.dart';

@JsonSerializable()
class Property extends Equatable {
  final String id;
  final String title;
  final String description;
  final double price;
  final String currency;
  final PropertyType propertyType;
  final PropertyStatus status;
  final int? bedrooms;
  final int? bathrooms;
  final double? areaM2;
  final String areaUnit;
  final double? lotArea;
  final double latitude;
  final double longitude;
  final String? municipality;
  final String? province;
  final String? address;
  final List<PropertyImage> images;
  final List<String> amenities;
  final Contact contact;
  final DateTime createdAt;
  final DateTime updatedAt;
  final bool isFeatured;
  final bool isFavorited;

  const Property({
    required this.id,
    required this.title,
    required this.description,
    required this.price,
    required this.currency,
    required this.propertyType,
    required this.status,
    this.bedrooms,
    this.bathrooms,
    this.areaM2,
    required this.areaUnit,
    this.lotArea,
    required this.latitude,
    required this.longitude,
    this.municipality,
    this.province,
    this.address,
    required this.images,
    required this.amenities,
    required this.contact,
    required this.createdAt,
    required this.updatedAt,
    this.isFeatured = false,
    this.isFavorited = false,
  });

  factory Property.fromJson(Map<String, dynamic> json) =>
      _$PropertyFromJson(json);
  Map<String, dynamic> toJson() => _$PropertyToJson(this);

  Property copyWith({
    String? id,
    String? title,
    String? description,
    double? price,
    String? currency,
    PropertyType? propertyType,
    PropertyStatus? status,
    int? bedrooms,
    int? bathrooms,
    double? areaM2,
    String? areaUnit,
    double? lotArea,
    double? latitude,
    double? longitude,
    String? municipality,
    String? province,
    String? address,
    List<PropertyImage>? images,
    List<String>? amenities,
    Contact? contact,
    DateTime? createdAt,
    DateTime? updatedAt,
    bool? isFeatured,
    bool? isFavorited,
  }) {
    return Property(
      id: id ?? this.id,
      title: title ?? this.title,
      description: description ?? this.description,
      price: price ?? this.price,
      currency: currency ?? this.currency,
      propertyType: propertyType ?? this.propertyType,
      status: status ?? this.status,
      bedrooms: bedrooms ?? this.bedrooms,
      bathrooms: bathrooms ?? this.bathrooms,
      areaM2: areaM2 ?? this.areaM2,
      areaUnit: areaUnit ?? this.areaUnit,
      lotArea: lotArea ?? this.lotArea,
      latitude: latitude ?? this.latitude,
      longitude: longitude ?? this.longitude,
      municipality: municipality ?? this.municipality,
      province: province ?? this.province,
      address: address ?? this.address,
      images: images ?? this.images,
      amenities: amenities ?? this.amenities,
      contact: contact ?? this.contact,
      createdAt: createdAt ?? this.createdAt,
      updatedAt: updatedAt ?? this.updatedAt,
      isFeatured: isFeatured ?? this.isFeatured,
      isFavorited: isFavorited ?? this.isFavorited,
    );
  }

  String get formattedPrice {
    final formatter = NumberFormat.currency(
      symbol: currency == 'USD' ? '\$' : 'RD\$',
      decimalDigits: 0,
    );
    return formatter.format(price);
  }

  String get formattedArea => '${(areaM2 ?? 0).toInt()} $areaUnit';

  String get propertyTypeLabel {
    switch (propertyType) {
      case PropertyType.casa:
        return 'Casa';
      case PropertyType.apartamento:
        return 'Apartamento';
      case PropertyType.villa:
        return 'Villa';
      case PropertyType.penthouse:
        return 'Penthouse';
      case PropertyType.duplex:
        return 'Duplex';
      case PropertyType.estudio:
        return 'Estudio';
      case PropertyType.localComercial:
        return 'Local Comercial';
      case PropertyType.oficina:
        return 'Oficina';
      case PropertyType.terreno:
        return 'Terreno';
    }
  }

  String get statusLabel {
    switch (status) {
      case PropertyStatus.disponible:
        return 'Disponible';
      case PropertyStatus.vendida:
        return 'Vendida';
      case PropertyStatus.alquilada:
        return 'Alquilada';
      case PropertyStatus.reservada:
        return 'Reservada';
    }
  }

  String get fullAddress {
    final parts = [
      address,
      municipality,
      province,
    ].where((part) => part != null && part.isNotEmpty);
    return parts.join(', ');
  }

  @override
  List<Object?> get props => [
    id,
    title,
    description,
    price,
    currency,
    propertyType,
    status,
    bedrooms,
    bathrooms,
    areaM2,
    areaUnit,
    lotArea,
    latitude,
    longitude,
    municipality,
    province,
    address,
    images,
    amenities,
    contact,
    createdAt,
    updatedAt,
    isFeatured,
    isFavorited,
  ];
}

@JsonSerializable()
class Location extends Equatable {
  final String address;
  final String city;
  final String province;
  final String? sector;
  final String? zipCode;
  final double latitude;
  final double longitude;

  const Location({
    required this.address,
    required this.city,
    required this.province,
    this.sector,
    this.zipCode,
    required this.latitude,
    required this.longitude,
  });

  factory Location.fromJson(Map<String, dynamic> json) =>
      _$LocationFromJson(json);
  Map<String, dynamic> toJson() => _$LocationToJson(this);

  String get fullAddress {
    final parts = [
      address,
      sector,
      city,
      province,
    ].where((part) => part != null && part.isNotEmpty);
    return parts.join(', ');
  }

  @override
  List<Object?> get props => [
    address,
    city,
    province,
    sector,
    zipCode,
    latitude,
    longitude,
  ];
}

@JsonSerializable()
class Contact extends Equatable {
  final String name;
  final String phone;
  final String? email;
  final String? whatsapp;
  final String? company;

  const Contact({
    required this.name,
    required this.phone,
    this.email,
    this.whatsapp,
    this.company,
  });

  factory Contact.fromJson(Map<String, dynamic> json) =>
      _$ContactFromJson(json);
  Map<String, dynamic> toJson() => _$ContactToJson(this);

  @override
  List<Object?> get props => [name, phone, email, whatsapp, company];
}

@JsonSerializable()
class PropertyImage extends Equatable {
  final String id;
  final String url;
  final String? caption;
  final int order;
  final bool isPrimary;

  const PropertyImage({
    required this.id,
    required this.url,
    this.caption,
    required this.order,
    this.isPrimary = false,
  });

  factory PropertyImage.fromJson(Map<String, dynamic> json) =>
      _$PropertyImageFromJson(json);
  Map<String, dynamic> toJson() => _$PropertyImageToJson(this);

  @override
  List<Object?> get props => [id, url, caption, order, isPrimary];
}

enum PropertyType {
  @JsonValue('casa')
  casa,
  @JsonValue('apartamento')
  apartamento,
  @JsonValue('villa')
  villa,
  @JsonValue('penthouse')
  penthouse,
  @JsonValue('duplex')
  duplex,
  @JsonValue('estudio')
  estudio,
  @JsonValue('local_comercial')
  localComercial,
  @JsonValue('oficina')
  oficina,
  @JsonValue('terreno')
  terreno,
}

enum PropertyStatus {
  @JsonValue('disponible')
  disponible,
  @JsonValue('vendida')
  vendida,
  @JsonValue('alquilada')
  alquilada,
  @JsonValue('reservada')
  reservada,
}

@JsonSerializable()
class PropertyFilters extends Equatable {
  final double? minPrice;
  final double? maxPrice;
  final String? currency;
  final PropertyType? type;
  final PropertyStatus? status;
  final int? minBedrooms;
  final int? maxBedrooms;
  final int? minBathrooms;
  final int? maxBathrooms;
  final double? minArea;
  final double? maxArea;
  final String? city;
  final String? province;
  final String? sector;
  final List<String>? amenities;
  final bool? isFeatured;
  final double? latitude;
  final double? longitude;
  final double? radius; // in kilometers

  const PropertyFilters({
    this.minPrice,
    this.maxPrice,
    this.currency,
    this.type,
    this.status,
    this.minBedrooms,
    this.maxBedrooms,
    this.minBathrooms,
    this.maxBathrooms,
    this.minArea,
    this.maxArea,
    this.city,
    this.province,
    this.sector,
    this.amenities,
    this.isFeatured,
    this.latitude,
    this.longitude,
    this.radius,
  });

  factory PropertyFilters.fromJson(Map<String, dynamic> json) =>
      _$PropertyFiltersFromJson(json);
  Map<String, dynamic> toJson() => _$PropertyFiltersToJson(this);

  PropertyFilters copyWith({
    double? minPrice,
    double? maxPrice,
    String? currency,
    PropertyType? type,
    PropertyStatus? status,
    int? minBedrooms,
    int? maxBedrooms,
    int? minBathrooms,
    int? maxBathrooms,
    double? minArea,
    double? maxArea,
    String? city,
    String? province,
    String? sector,
    List<String>? amenities,
    bool? isFeatured,
    double? latitude,
    double? longitude,
    double? radius,
  }) {
    return PropertyFilters(
      minPrice: minPrice ?? this.minPrice,
      maxPrice: maxPrice ?? this.maxPrice,
      currency: currency ?? this.currency,
      type: type ?? this.type,
      status: status ?? this.status,
      minBedrooms: minBedrooms ?? this.minBedrooms,
      maxBedrooms: maxBedrooms ?? this.maxBedrooms,
      minBathrooms: minBathrooms ?? this.minBathrooms,
      maxBathrooms: maxBathrooms ?? this.maxBathrooms,
      minArea: minArea ?? this.minArea,
      maxArea: maxArea ?? this.maxArea,
      city: city ?? this.city,
      province: province ?? this.province,
      sector: sector ?? this.sector,
      amenities: amenities ?? this.amenities,
      isFeatured: isFeatured ?? this.isFeatured,
      latitude: latitude ?? this.latitude,
      longitude: longitude ?? this.longitude,
      radius: radius ?? this.radius,
    );
  }

  @override
  List<Object?> get props => [
    minPrice,
    maxPrice,
    currency,
    type,
    status,
    minBedrooms,
    maxBedrooms,
    minBathrooms,
    maxBathrooms,
    minArea,
    maxArea,
    city,
    province,
    sector,
    amenities,
    isFeatured,
    latitude,
    longitude,
    radius,
  ];
}
