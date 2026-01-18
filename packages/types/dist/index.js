"use strict";
var __defProp = Object.defineProperty;
var __getOwnPropDesc = Object.getOwnPropertyDescriptor;
var __getOwnPropNames = Object.getOwnPropertyNames;
var __hasOwnProp = Object.prototype.hasOwnProperty;
var __export = (target, all) => {
  for (var name in all)
    __defProp(target, name, { get: all[name], enumerable: true });
};
var __copyProps = (to, from, except, desc) => {
  if (from && typeof from === "object" || typeof from === "function") {
    for (let key of __getOwnPropNames(from))
      if (!__hasOwnProp.call(to, key) && key !== except)
        __defProp(to, key, { get: () => from[key], enumerable: !(desc = __getOwnPropDesc(from, key)) || desc.enumerable });
  }
  return to;
};
var __toCommonJS = (mod) => __copyProps(__defProp({}, "__esModule", { value: true }), mod);

// src/index.ts
var index_exports = {};
__export(index_exports, {
  IdentityVerificationSchema: () => IdentityVerificationSchema,
  InquirySchema: () => InquirySchema,
  PropertyDetailsSchema: () => PropertyDetailsSchema,
  PropertyLocationSchema: () => PropertyLocationSchema,
  PropertyMediaSchema: () => PropertyMediaSchema,
  PropertySchema: () => PropertySchema,
  PropertySearchFiltersSchema: () => PropertySearchFiltersSchema,
  PropertyStatus: () => PropertyStatus,
  PropertyType: () => PropertyType,
  PropertyVerificationSchema: () => PropertyVerificationSchema,
  TourSchema: () => TourSchema,
  TransactionType: () => TransactionType,
  UserProfileSchema: () => UserProfileSchema,
  UserRole: () => UserRole,
  UserSchema: () => UserSchema,
  VerificationStatus: () => VerificationStatus
});
module.exports = __toCommonJS(index_exports);
var import_zod = require("zod");
var TransactionType = /* @__PURE__ */ ((TransactionType2) => {
  TransactionType2["SALE"] = "sale";
  TransactionType2["RENT"] = "rent";
  TransactionType2["BOTH"] = "both";
  return TransactionType2;
})(TransactionType || {});
var PropertyType = /* @__PURE__ */ ((PropertyType2) => {
  PropertyType2["HOUSE"] = "casa";
  PropertyType2["APARTMENT"] = "apartamento";
  PropertyType2["COMMERCIAL"] = "local_comercial";
  PropertyType2["LAND"] = "terreno";
  PropertyType2["CONDO"] = "condominio";
  return PropertyType2;
})(PropertyType || {});
var PropertyStatus = /* @__PURE__ */ ((PropertyStatus2) => {
  PropertyStatus2["ACTIVE"] = "active";
  PropertyStatus2["INACTIVE"] = "inactive";
  PropertyStatus2["SOLD"] = "sold";
  PropertyStatus2["RENTED"] = "rented";
  PropertyStatus2["PENDING"] = "pending";
  return PropertyStatus2;
})(PropertyStatus || {});
var UserRole = /* @__PURE__ */ ((UserRole2) => {
  UserRole2["USER"] = "user";
  UserRole2["AGENT"] = "agent";
  UserRole2["ADMIN"] = "admin";
  UserRole2["MODERATOR"] = "moderator";
  return UserRole2;
})(UserRole || {});
var VerificationStatus = /* @__PURE__ */ ((VerificationStatus2) => {
  VerificationStatus2["PENDING"] = "pending";
  VerificationStatus2["VERIFIED"] = "verified";
  VerificationStatus2["REJECTED"] = "rejected";
  return VerificationStatus2;
})(VerificationStatus || {});
var UserSchema = import_zod.z.object({
  id: import_zod.z.string(),
  cognitoId: import_zod.z.string(),
  email: import_zod.z.string().email(),
  phone: import_zod.z.string().optional(),
  role: import_zod.z.nativeEnum(UserRole).default("user" /* USER */),
  verifiedAt: import_zod.z.date().optional(),
  createdAt: import_zod.z.date(),
  updatedAt: import_zod.z.date()
});
var UserProfileSchema = import_zod.z.object({
  userId: import_zod.z.string(),
  firstName: import_zod.z.string().min(2).max(50),
  lastName: import_zod.z.string().min(2).max(50),
  cedula: import_zod.z.string().regex(/^\d{3}-?\d{7}-?\d{1}$/),
  verifiedIdentity: import_zod.z.boolean().default(false),
  profilePictureUrl: import_zod.z.string().url().optional(),
  bio: import_zod.z.string().max(500).optional()
});
var PropertyLocationSchema = import_zod.z.object({
  address: import_zod.z.string().min(10).max(255),
  coordinates: import_zod.z.object({
    latitude: import_zod.z.number().min(-90).max(90),
    longitude: import_zod.z.number().min(-180).max(180)
  }),
  municipality: import_zod.z.string().min(2).max(100),
  sector: import_zod.z.string().min(2).max(100).optional(),
  postalCode: import_zod.z.string().max(10).optional()
});
var PropertyDetailsSchema = import_zod.z.object({
  bedrooms: import_zod.z.number().int().min(0).max(20).optional(),
  bathrooms: import_zod.z.number().min(0).max(10).optional(),
  areaM2: import_zod.z.number().positive().optional(),
  lotAreaM2: import_zod.z.number().positive().optional(),
  parkingSpots: import_zod.z.number().int().min(0).default(0),
  floorNumber: import_zod.z.number().int().optional(),
  totalFloors: import_zod.z.number().int().optional(),
  yearBuilt: import_zod.z.number().int().min(1900).max(2030).optional()
});
var PropertySchema = import_zod.z.object({
  id: import_zod.z.string(),
  ownerId: import_zod.z.string(),
  title: import_zod.z.string().min(10).max(255),
  description: import_zod.z.string().max(2e3).optional(),
  priceUsd: import_zod.z.number().positive(),
  priceDop: import_zod.z.number().positive().optional(),
  transactionType: import_zod.z.nativeEnum(TransactionType),
  propertyType: import_zod.z.nativeEnum(PropertyType),
  status: import_zod.z.nativeEnum(PropertyStatus).default("active" /* ACTIVE */),
  featured: import_zod.z.boolean().default(false),
  location: PropertyLocationSchema,
  details: PropertyDetailsSchema,
  amenities: import_zod.z.array(import_zod.z.string()).default([]),
  mediaUrls: import_zod.z.array(import_zod.z.string().url()).default([]),
  createdAt: import_zod.z.date(),
  updatedAt: import_zod.z.date()
});
var PropertySearchFiltersSchema = import_zod.z.object({
  transactionType: import_zod.z.nativeEnum(TransactionType).optional(),
  propertyType: import_zod.z.nativeEnum(PropertyType).optional(),
  minPrice: import_zod.z.number().positive().optional(),
  maxPrice: import_zod.z.number().positive().optional(),
  bedrooms: import_zod.z.number().int().min(0).optional(),
  bathrooms: import_zod.z.number().min(0).optional(),
  municipality: import_zod.z.string().optional(),
  sector: import_zod.z.string().optional(),
  coordinates: import_zod.z.object({
    latitude: import_zod.z.number().min(-90).max(90),
    longitude: import_zod.z.number().min(-180).max(180),
    radiusKm: import_zod.z.number().positive().max(50).default(5)
  }).optional(),
  minAreaM2: import_zod.z.number().positive().optional(),
  maxAreaM2: import_zod.z.number().positive().optional(),
  parkingSpots: import_zod.z.number().int().min(0).optional(),
  amenities: import_zod.z.array(import_zod.z.string()).optional()
});
var InquirySchema = import_zod.z.object({
  id: import_zod.z.string(),
  propertyId: import_zod.z.string(),
  userId: import_zod.z.string(),
  message: import_zod.z.string().min(10).max(1e3),
  contactPhone: import_zod.z.string().regex(/^(\+1)?(809|829|849)\d{7}$/).optional(),
  status: import_zod.z.enum(["pending", "responded", "closed"]).default("pending"),
  createdAt: import_zod.z.date()
});
var TourSchema = import_zod.z.object({
  id: import_zod.z.string(),
  propertyId: import_zod.z.string(),
  userId: import_zod.z.string(),
  scheduledAt: import_zod.z.date(),
  tourType: import_zod.z.enum(["presencial", "virtual"]).default("presencial"),
  status: import_zod.z.enum(["scheduled", "completed", "cancelled"]).default("scheduled"),
  notes: import_zod.z.string().max(500).optional(),
  createdAt: import_zod.z.date()
});
var PropertyMediaSchema = import_zod.z.object({
  id: import_zod.z.string(),
  propertyId: import_zod.z.string(),
  url: import_zod.z.string().url(),
  mediaType: import_zod.z.enum(["image", "video", "virtual_tour"]).default("image"),
  orderIndex: import_zod.z.number().int().min(0).default(0),
  isCover: import_zod.z.boolean().default(false),
  uploadedAt: import_zod.z.date()
});
var IdentityVerificationSchema = import_zod.z.object({
  id: import_zod.z.string(),
  userId: import_zod.z.string(),
  cedula: import_zod.z.string().regex(/^\d{3}-?\d{7}-?\d{1}$/),
  documentFrontUrl: import_zod.z.string().url(),
  documentBackUrl: import_zod.z.string().url(),
  selfieUrl: import_zod.z.string().url(),
  status: import_zod.z.nativeEnum(VerificationStatus).default("pending" /* PENDING */),
  verifiedBy: import_zod.z.string().optional(),
  verifiedAt: import_zod.z.date().optional(),
  notes: import_zod.z.string().max(1e3).optional(),
  createdAt: import_zod.z.date()
});
var PropertyVerificationSchema = import_zod.z.object({
  id: import_zod.z.string(),
  propertyId: import_zod.z.string(),
  titleDocumentUrl: import_zod.z.string().url(),
  matriculaNumber: import_zod.z.string().max(50),
  status: import_zod.z.nativeEnum(VerificationStatus).default("pending" /* PENDING */),
  verifiedBy: import_zod.z.string().optional(),
  verifiedAt: import_zod.z.date().optional(),
  notes: import_zod.z.string().max(1e3).optional(),
  createdAt: import_zod.z.date()
});
// Annotate the CommonJS export names for ESM import in node:
0 && (module.exports = {
  IdentityVerificationSchema,
  InquirySchema,
  PropertyDetailsSchema,
  PropertyLocationSchema,
  PropertyMediaSchema,
  PropertySchema,
  PropertySearchFiltersSchema,
  PropertyStatus,
  PropertyType,
  PropertyVerificationSchema,
  TourSchema,
  TransactionType,
  UserProfileSchema,
  UserRole,
  UserSchema,
  VerificationStatus
});
//# sourceMappingURL=index.js.map