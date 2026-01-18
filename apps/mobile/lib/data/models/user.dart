import 'package:equatable/equatable.dart';
import 'package:json_annotation/json_annotation.dart';

import 'property.dart';

part 'user.g.dart';

@JsonSerializable()
class User extends Equatable {
  final String id;
  final String email;
  final String firstName;
  final String lastName;
  final String? phone;
  final String? cedula;
  final String? avatar;
  final UserType type;
  final UserStatus status;
  final Address? address;
  final Preferences preferences;
  final DateTime createdAt;
  final DateTime updatedAt;
  final DateTime? lastLoginAt;
  final bool emailVerified;
  final bool phoneVerified;
  final bool cedulaVerified;

  const User({
    required this.id,
    required this.email,
    required this.firstName,
    required this.lastName,
    this.phone,
    this.cedula,
    this.avatar,
    required this.type,
    required this.status,
    this.address,
    required this.preferences,
    required this.createdAt,
    required this.updatedAt,
    this.lastLoginAt,
    this.emailVerified = false,
    this.phoneVerified = false,
    this.cedulaVerified = false,
  });

  factory User.fromJson(Map<String, dynamic> json) => _$UserFromJson(json);
  Map<String, dynamic> toJson() => _$UserToJson(this);

  User copyWith({
    String? id,
    String? email,
    String? firstName,
    String? lastName,
    String? phone,
    String? cedula,
    String? avatar,
    UserType? type,
    UserStatus? status,
    Address? address,
    Preferences? preferences,
    DateTime? createdAt,
    DateTime? updatedAt,
    DateTime? lastLoginAt,
    bool? emailVerified,
    bool? phoneVerified,
    bool? cedulaVerified,
  }) {
    return User(
      id: id ?? this.id,
      email: email ?? this.email,
      firstName: firstName ?? this.firstName,
      lastName: lastName ?? this.lastName,
      phone: phone ?? this.phone,
      cedula: cedula ?? this.cedula,
      avatar: avatar ?? this.avatar,
      type: type ?? this.type,
      status: status ?? this.status,
      address: address ?? this.address,
      preferences: preferences ?? this.preferences,
      createdAt: createdAt ?? this.createdAt,
      updatedAt: updatedAt ?? this.updatedAt,
      lastLoginAt: lastLoginAt ?? this.lastLoginAt,
      emailVerified: emailVerified ?? this.emailVerified,
      phoneVerified: phoneVerified ?? this.phoneVerified,
      cedulaVerified: cedulaVerified ?? this.cedulaVerified,
    );
  }

  String get fullName => '$firstName $lastName';
  String get initials =>
      '${firstName.isNotEmpty ? firstName[0] : ''}${lastName.isNotEmpty ? lastName[0] : ''}';

  bool get isActive => status == UserStatus.active;
  bool get isBuyer => type == UserType.buyer;
  bool get isAgent => type == UserType.agent;
  bool get isOwner => type == UserType.owner;

  @override
  List<Object?> get props => [
    id,
    email,
    firstName,
    lastName,
    phone,
    cedula,
    avatar,
    type,
    status,
    address,
    preferences,
    createdAt,
    updatedAt,
    lastLoginAt,
    emailVerified,
    phoneVerified,
    cedulaVerified,
  ];
}

@JsonSerializable()
class Address extends Equatable {
  final String street;
  final String city;
  final String province;
  final String? sector;
  final String? zipCode;
  final String country;

  const Address({
    required this.street,
    required this.city,
    required this.province,
    this.sector,
    this.zipCode,
    this.country = 'Dominican Republic',
  });

  factory Address.fromJson(Map<String, dynamic> json) =>
      _$AddressFromJson(json);
  Map<String, dynamic> toJson() => _$AddressToJson(this);

  String get fullAddress {
    final parts = [
      street,
      sector,
      city,
      province,
      country,
    ].where((part) => part != null && part.isNotEmpty);
    return parts.join(', ');
  }

  @override
  List<Object?> get props => [street, city, province, sector, zipCode, country];
}

@JsonSerializable()
class Preferences extends Equatable {
  final String language;
  final String currency;
  final bool pushNotifications;
  final bool emailNotifications;
  final bool smsNotifications;
  final bool marketingEmails;
  final bool biometricAuth;
  final String theme;
  final List<String> favoriteLocations;
  final PropertyFilters? searchFilters;

  const Preferences({
    this.language = 'es',
    this.currency = 'DOP',
    this.pushNotifications = true,
    this.emailNotifications = true,
    this.smsNotifications = false,
    this.marketingEmails = false,
    this.biometricAuth = false,
    this.theme = 'system',
    this.favoriteLocations = const [],
    this.searchFilters,
  });

  factory Preferences.fromJson(Map<String, dynamic> json) =>
      _$PreferencesFromJson(json);
  Map<String, dynamic> toJson() => _$PreferencesToJson(this);

  Preferences copyWith({
    String? language,
    String? currency,
    bool? pushNotifications,
    bool? emailNotifications,
    bool? smsNotifications,
    bool? marketingEmails,
    bool? biometricAuth,
    String? theme,
    List<String>? favoriteLocations,
    PropertyFilters? searchFilters,
  }) {
    return Preferences(
      language: language ?? this.language,
      currency: currency ?? this.currency,
      pushNotifications: pushNotifications ?? this.pushNotifications,
      emailNotifications: emailNotifications ?? this.emailNotifications,
      smsNotifications: smsNotifications ?? this.smsNotifications,
      marketingEmails: marketingEmails ?? this.marketingEmails,
      biometricAuth: biometricAuth ?? this.biometricAuth,
      theme: theme ?? this.theme,
      favoriteLocations: favoriteLocations ?? this.favoriteLocations,
      searchFilters: searchFilters ?? this.searchFilters,
    );
  }

  @override
  List<Object?> get props => [
    language,
    currency,
    pushNotifications,
    emailNotifications,
    smsNotifications,
    marketingEmails,
    biometricAuth,
    theme,
    favoriteLocations,
    searchFilters,
  ];
}

enum UserType {
  @JsonValue('buyer')
  buyer,
  @JsonValue('agent')
  agent,
  @JsonValue('owner')
  owner,
  @JsonValue('admin')
  admin,
}

enum UserStatus {
  @JsonValue('active')
  active,
  @JsonValue('inactive')
  inactive,
  @JsonValue('suspended')
  suspended,
  @JsonValue('pending')
  pending,
}
