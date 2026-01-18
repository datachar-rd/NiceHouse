// GENERATED CODE - DO NOT MODIFY BY HAND

part of 'user.dart';

// **************************************************************************
// JsonSerializableGenerator
// **************************************************************************

User _$UserFromJson(Map<String, dynamic> json) => User(
      id: json['id'] as String,
      email: json['email'] as String,
      firstName: json['firstName'] as String,
      lastName: json['lastName'] as String,
      phone: json['phone'] as String?,
      cedula: json['cedula'] as String?,
      avatar: json['avatar'] as String?,
      type: $enumDecode(_$UserTypeEnumMap, json['type']),
      status: $enumDecode(_$UserStatusEnumMap, json['status']),
      address: json['address'] == null
          ? null
          : Address.fromJson(json['address'] as Map<String, dynamic>),
      preferences:
          Preferences.fromJson(json['preferences'] as Map<String, dynamic>),
      createdAt: DateTime.parse(json['createdAt'] as String),
      updatedAt: DateTime.parse(json['updatedAt'] as String),
      lastLoginAt: json['lastLoginAt'] == null
          ? null
          : DateTime.parse(json['lastLoginAt'] as String),
      emailVerified: json['emailVerified'] as bool? ?? false,
      phoneVerified: json['phoneVerified'] as bool? ?? false,
      cedulaVerified: json['cedulaVerified'] as bool? ?? false,
    );

Map<String, dynamic> _$UserToJson(User instance) => <String, dynamic>{
      'id': instance.id,
      'email': instance.email,
      'firstName': instance.firstName,
      'lastName': instance.lastName,
      'phone': instance.phone,
      'cedula': instance.cedula,
      'avatar': instance.avatar,
      'type': _$UserTypeEnumMap[instance.type]!,
      'status': _$UserStatusEnumMap[instance.status]!,
      'address': instance.address,
      'preferences': instance.preferences,
      'createdAt': instance.createdAt.toIso8601String(),
      'updatedAt': instance.updatedAt.toIso8601String(),
      'lastLoginAt': instance.lastLoginAt?.toIso8601String(),
      'emailVerified': instance.emailVerified,
      'phoneVerified': instance.phoneVerified,
      'cedulaVerified': instance.cedulaVerified,
    };

const _$UserTypeEnumMap = {
  UserType.buyer: 'buyer',
  UserType.agent: 'agent',
  UserType.owner: 'owner',
  UserType.admin: 'admin',
};

const _$UserStatusEnumMap = {
  UserStatus.active: 'active',
  UserStatus.inactive: 'inactive',
  UserStatus.suspended: 'suspended',
  UserStatus.pending: 'pending',
};

Address _$AddressFromJson(Map<String, dynamic> json) => Address(
      street: json['street'] as String,
      city: json['city'] as String,
      province: json['province'] as String,
      sector: json['sector'] as String?,
      zipCode: json['zipCode'] as String?,
      country: json['country'] as String? ?? 'Dominican Republic',
    );

Map<String, dynamic> _$AddressToJson(Address instance) => <String, dynamic>{
      'street': instance.street,
      'city': instance.city,
      'province': instance.province,
      'sector': instance.sector,
      'zipCode': instance.zipCode,
      'country': instance.country,
    };

Preferences _$PreferencesFromJson(Map<String, dynamic> json) => Preferences(
      language: json['language'] as String? ?? 'es',
      currency: json['currency'] as String? ?? 'DOP',
      pushNotifications: json['pushNotifications'] as bool? ?? true,
      emailNotifications: json['emailNotifications'] as bool? ?? true,
      smsNotifications: json['smsNotifications'] as bool? ?? false,
      marketingEmails: json['marketingEmails'] as bool? ?? false,
      biometricAuth: json['biometricAuth'] as bool? ?? false,
      theme: json['theme'] as String? ?? 'system',
      favoriteLocations: (json['favoriteLocations'] as List<dynamic>?)
              ?.map((e) => e as String)
              .toList() ??
          const [],
      searchFilters: json['searchFilters'] == null
          ? null
          : PropertyFilters.fromJson(
              json['searchFilters'] as Map<String, dynamic>),
    );

Map<String, dynamic> _$PreferencesToJson(Preferences instance) =>
    <String, dynamic>{
      'language': instance.language,
      'currency': instance.currency,
      'pushNotifications': instance.pushNotifications,
      'emailNotifications': instance.emailNotifications,
      'smsNotifications': instance.smsNotifications,
      'marketingEmails': instance.marketingEmails,
      'biometricAuth': instance.biometricAuth,
      'theme': instance.theme,
      'favoriteLocations': instance.favoriteLocations,
      'searchFilters': instance.searchFilters,
    };
