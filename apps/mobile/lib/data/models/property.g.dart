// GENERATED CODE - DO NOT MODIFY BY HAND

part of 'property.dart';

// **************************************************************************
// JsonSerializableGenerator
// **************************************************************************

Property _$PropertyFromJson(Map<String, dynamic> json) => Property(
      id: json['id'] as String,
      title: json['title'] as String,
      description: json['description'] as String,
      price: (json['price'] as num).toDouble(),
      currency: json['currency'] as String,
      propertyType: $enumDecode(_$PropertyTypeEnumMap, json['propertyType']),
      status: $enumDecode(_$PropertyStatusEnumMap, json['status']),
      bedrooms: (json['bedrooms'] as num?)?.toInt(),
      bathrooms: (json['bathrooms'] as num?)?.toInt(),
      areaM2: (json['areaM2'] as num?)?.toDouble(),
      areaUnit: json['areaUnit'] as String,
      lotArea: (json['lotArea'] as num?)?.toDouble(),
      latitude: (json['latitude'] as num).toDouble(),
      longitude: (json['longitude'] as num).toDouble(),
      municipality: json['municipality'] as String?,
      province: json['province'] as String?,
      address: json['address'] as String?,
      images: (json['images'] as List<dynamic>)
          .map((e) => PropertyImage.fromJson(e as Map<String, dynamic>))
          .toList(),
      amenities:
          (json['amenities'] as List<dynamic>).map((e) => e as String).toList(),
      contact: Contact.fromJson(json['contact'] as Map<String, dynamic>),
      createdAt: DateTime.parse(json['createdAt'] as String),
      updatedAt: DateTime.parse(json['updatedAt'] as String),
      isFeatured: json['isFeatured'] as bool? ?? false,
      isFavorited: json['isFavorited'] as bool? ?? false,
    );

Map<String, dynamic> _$PropertyToJson(Property instance) => <String, dynamic>{
      'id': instance.id,
      'title': instance.title,
      'description': instance.description,
      'price': instance.price,
      'currency': instance.currency,
      'propertyType': _$PropertyTypeEnumMap[instance.propertyType]!,
      'status': _$PropertyStatusEnumMap[instance.status]!,
      'bedrooms': instance.bedrooms,
      'bathrooms': instance.bathrooms,
      'areaM2': instance.areaM2,
      'areaUnit': instance.areaUnit,
      'lotArea': instance.lotArea,
      'latitude': instance.latitude,
      'longitude': instance.longitude,
      'municipality': instance.municipality,
      'province': instance.province,
      'address': instance.address,
      'images': instance.images,
      'amenities': instance.amenities,
      'contact': instance.contact,
      'createdAt': instance.createdAt.toIso8601String(),
      'updatedAt': instance.updatedAt.toIso8601String(),
      'isFeatured': instance.isFeatured,
      'isFavorited': instance.isFavorited,
    };

const _$PropertyTypeEnumMap = {
  PropertyType.casa: 'casa',
  PropertyType.apartamento: 'apartamento',
  PropertyType.villa: 'villa',
  PropertyType.penthouse: 'penthouse',
  PropertyType.duplex: 'duplex',
  PropertyType.estudio: 'estudio',
  PropertyType.localComercial: 'local_comercial',
  PropertyType.oficina: 'oficina',
  PropertyType.terreno: 'terreno',
};

const _$PropertyStatusEnumMap = {
  PropertyStatus.disponible: 'disponible',
  PropertyStatus.vendida: 'vendida',
  PropertyStatus.alquilada: 'alquilada',
  PropertyStatus.reservada: 'reservada',
};

Location _$LocationFromJson(Map<String, dynamic> json) => Location(
      address: json['address'] as String,
      city: json['city'] as String,
      province: json['province'] as String,
      sector: json['sector'] as String?,
      zipCode: json['zipCode'] as String?,
      latitude: (json['latitude'] as num).toDouble(),
      longitude: (json['longitude'] as num).toDouble(),
    );

Map<String, dynamic> _$LocationToJson(Location instance) => <String, dynamic>{
      'address': instance.address,
      'city': instance.city,
      'province': instance.province,
      'sector': instance.sector,
      'zipCode': instance.zipCode,
      'latitude': instance.latitude,
      'longitude': instance.longitude,
    };

Contact _$ContactFromJson(Map<String, dynamic> json) => Contact(
      name: json['name'] as String,
      phone: json['phone'] as String,
      email: json['email'] as String?,
      whatsapp: json['whatsapp'] as String?,
      company: json['company'] as String?,
    );

Map<String, dynamic> _$ContactToJson(Contact instance) => <String, dynamic>{
      'name': instance.name,
      'phone': instance.phone,
      'email': instance.email,
      'whatsapp': instance.whatsapp,
      'company': instance.company,
    };

PropertyImage _$PropertyImageFromJson(Map<String, dynamic> json) =>
    PropertyImage(
      id: json['id'] as String,
      url: json['url'] as String,
      caption: json['caption'] as String?,
      order: (json['order'] as num).toInt(),
      isPrimary: json['isPrimary'] as bool? ?? false,
    );

Map<String, dynamic> _$PropertyImageToJson(PropertyImage instance) =>
    <String, dynamic>{
      'id': instance.id,
      'url': instance.url,
      'caption': instance.caption,
      'order': instance.order,
      'isPrimary': instance.isPrimary,
    };

PropertyFilters _$PropertyFiltersFromJson(Map<String, dynamic> json) =>
    PropertyFilters(
      minPrice: (json['minPrice'] as num?)?.toDouble(),
      maxPrice: (json['maxPrice'] as num?)?.toDouble(),
      currency: json['currency'] as String?,
      type: $enumDecodeNullable(_$PropertyTypeEnumMap, json['type']),
      status: $enumDecodeNullable(_$PropertyStatusEnumMap, json['status']),
      minBedrooms: (json['minBedrooms'] as num?)?.toInt(),
      maxBedrooms: (json['maxBedrooms'] as num?)?.toInt(),
      minBathrooms: (json['minBathrooms'] as num?)?.toInt(),
      maxBathrooms: (json['maxBathrooms'] as num?)?.toInt(),
      minArea: (json['minArea'] as num?)?.toDouble(),
      maxArea: (json['maxArea'] as num?)?.toDouble(),
      city: json['city'] as String?,
      province: json['province'] as String?,
      sector: json['sector'] as String?,
      amenities: (json['amenities'] as List<dynamic>?)
          ?.map((e) => e as String)
          .toList(),
      isFeatured: json['isFeatured'] as bool?,
      latitude: (json['latitude'] as num?)?.toDouble(),
      longitude: (json['longitude'] as num?)?.toDouble(),
      radius: (json['radius'] as num?)?.toDouble(),
    );

Map<String, dynamic> _$PropertyFiltersToJson(PropertyFilters instance) =>
    <String, dynamic>{
      'minPrice': instance.minPrice,
      'maxPrice': instance.maxPrice,
      'currency': instance.currency,
      'type': _$PropertyTypeEnumMap[instance.type],
      'status': _$PropertyStatusEnumMap[instance.status],
      'minBedrooms': instance.minBedrooms,
      'maxBedrooms': instance.maxBedrooms,
      'minBathrooms': instance.minBathrooms,
      'maxBathrooms': instance.maxBathrooms,
      'minArea': instance.minArea,
      'maxArea': instance.maxArea,
      'city': instance.city,
      'province': instance.province,
      'sector': instance.sector,
      'amenities': instance.amenities,
      'isFeatured': instance.isFeatured,
      'latitude': instance.latitude,
      'longitude': instance.longitude,
      'radius': instance.radius,
    };
