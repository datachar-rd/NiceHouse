// src/index.ts
import { z } from "zod";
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
var UserSchema = z.object({
  id: z.string(),
  cognitoId: z.string(),
  email: z.string().email(),
  phone: z.string().optional(),
  role: z.nativeEnum(UserRole).default("user" /* USER */),
  verifiedAt: z.date().optional(),
  createdAt: z.date(),
  updatedAt: z.date()
});
var UserProfileSchema = z.object({
  userId: z.string(),
  firstName: z.string().min(2).max(50),
  lastName: z.string().min(2).max(50),
  cedula: z.string().regex(/^\d{3}-?\d{7}-?\d{1}$/),
  verifiedIdentity: z.boolean().default(false),
  profilePictureUrl: z.string().url().optional(),
  bio: z.string().max(500).optional()
});
var PropertyLocationSchema = z.object({
  address: z.string().min(10).max(255),
  coordinates: z.object({
    latitude: z.number().min(-90).max(90),
    longitude: z.number().min(-180).max(180)
  }),
  municipality: z.string().min(2).max(100),
  sector: z.string().min(2).max(100).optional(),
  postalCode: z.string().max(10).optional()
});
var PropertyDetailsSchema = z.object({
  bedrooms: z.number().int().min(0).max(20).optional(),
  bathrooms: z.number().min(0).max(10).optional(),
  areaM2: z.number().positive().optional(),
  lotAreaM2: z.number().positive().optional(),
  parkingSpots: z.number().int().min(0).default(0),
  floorNumber: z.number().int().optional(),
  totalFloors: z.number().int().optional(),
  yearBuilt: z.number().int().min(1900).max(2030).optional()
});
var PropertySchema = z.object({
  id: z.string(),
  ownerId: z.string(),
  title: z.string().min(10).max(255),
  description: z.string().max(2e3).optional(),
  priceUsd: z.number().positive(),
  priceDop: z.number().positive().optional(),
  transactionType: z.nativeEnum(TransactionType),
  propertyType: z.nativeEnum(PropertyType),
  status: z.nativeEnum(PropertyStatus).default("active" /* ACTIVE */),
  featured: z.boolean().default(false),
  location: PropertyLocationSchema,
  details: PropertyDetailsSchema,
  amenities: z.array(z.string()).default([]),
  mediaUrls: z.array(z.string().url()).default([]),
  createdAt: z.date(),
  updatedAt: z.date()
});
var PropertySearchFiltersSchema = z.object({
  transactionType: z.nativeEnum(TransactionType).optional(),
  propertyType: z.nativeEnum(PropertyType).optional(),
  minPrice: z.number().positive().optional(),
  maxPrice: z.number().positive().optional(),
  bedrooms: z.number().int().min(0).optional(),
  bathrooms: z.number().min(0).optional(),
  municipality: z.string().optional(),
  sector: z.string().optional(),
  coordinates: z.object({
    latitude: z.number().min(-90).max(90),
    longitude: z.number().min(-180).max(180),
    radiusKm: z.number().positive().max(50).default(5)
  }).optional(),
  minAreaM2: z.number().positive().optional(),
  maxAreaM2: z.number().positive().optional(),
  parkingSpots: z.number().int().min(0).optional(),
  amenities: z.array(z.string()).optional()
});
var InquirySchema = z.object({
  id: z.string(),
  propertyId: z.string(),
  userId: z.string(),
  message: z.string().min(10).max(1e3),
  contactPhone: z.string().regex(/^(\+1)?(809|829|849)\d{7}$/).optional(),
  status: z.enum(["pending", "responded", "closed"]).default("pending"),
  createdAt: z.date()
});
var TourSchema = z.object({
  id: z.string(),
  propertyId: z.string(),
  userId: z.string(),
  scheduledAt: z.date(),
  tourType: z.enum(["presencial", "virtual"]).default("presencial"),
  status: z.enum(["scheduled", "completed", "cancelled"]).default("scheduled"),
  notes: z.string().max(500).optional(),
  createdAt: z.date()
});
var PropertyMediaSchema = z.object({
  id: z.string(),
  propertyId: z.string(),
  url: z.string().url(),
  mediaType: z.enum(["image", "video", "virtual_tour"]).default("image"),
  orderIndex: z.number().int().min(0).default(0),
  isCover: z.boolean().default(false),
  uploadedAt: z.date()
});
var IdentityVerificationSchema = z.object({
  id: z.string(),
  userId: z.string(),
  cedula: z.string().regex(/^\d{3}-?\d{7}-?\d{1}$/),
  documentFrontUrl: z.string().url(),
  documentBackUrl: z.string().url(),
  selfieUrl: z.string().url(),
  status: z.nativeEnum(VerificationStatus).default("pending" /* PENDING */),
  verifiedBy: z.string().optional(),
  verifiedAt: z.date().optional(),
  notes: z.string().max(1e3).optional(),
  createdAt: z.date()
});
var PropertyVerificationSchema = z.object({
  id: z.string(),
  propertyId: z.string(),
  titleDocumentUrl: z.string().url(),
  matriculaNumber: z.string().max(50),
  status: z.nativeEnum(VerificationStatus).default("pending" /* PENDING */),
  verifiedBy: z.string().optional(),
  verifiedAt: z.date().optional(),
  notes: z.string().max(1e3).optional(),
  createdAt: z.date()
});
export {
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
};
//# sourceMappingURL=index.mjs.map