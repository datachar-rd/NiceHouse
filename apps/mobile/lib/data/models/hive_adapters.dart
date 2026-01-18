import 'dart:convert';

import 'package:hive/hive.dart';

import 'property.dart';
import 'user.dart';

/// Lightweight Hive adapters that serialize the full model as JSON string.
/// This avoids scattering Hive annotations across all nested classes.

class UserAdapter extends TypeAdapter<User> {
  @override
  final int typeId = 1;

  @override
  User read(BinaryReader reader) {
    final jsonStr = reader.readString();
    return User.fromJson(json.decode(jsonStr) as Map<String, dynamic>);
  }

  @override
  void write(BinaryWriter writer, User obj) {
    writer.writeString(json.encode(obj.toJson()));
  }
}

class PropertyAdapter extends TypeAdapter<Property> {
  @override
  final int typeId = 2;

  @override
  Property read(BinaryReader reader) {
    final jsonStr = reader.readString();
    return Property.fromJson(json.decode(jsonStr) as Map<String, dynamic>);
  }

  @override
  void write(BinaryWriter writer, Property obj) {
    writer.writeString(json.encode(obj.toJson()));
  }
}
