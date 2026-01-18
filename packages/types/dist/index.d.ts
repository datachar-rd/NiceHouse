import { z } from 'zod';

declare enum TransactionType {
    SALE = "sale",
    RENT = "rent",
    BOTH = "both"
}
declare enum PropertyType {
    HOUSE = "casa",
    APARTMENT = "apartamento",
    COMMERCIAL = "local_comercial",
    LAND = "terreno",
    CONDO = "condominio"
}
declare enum PropertyStatus {
    ACTIVE = "active",
    INACTIVE = "inactive",
    SOLD = "sold",
    RENTED = "rented",
    PENDING = "pending"
}
declare enum UserRole {
    USER = "user",
    AGENT = "agent",
    ADMIN = "admin",
    MODERATOR = "moderator"
}
declare enum VerificationStatus {
    PENDING = "pending",
    VERIFIED = "verified",
    REJECTED = "rejected"
}
declare const UserSchema: z.ZodObject<{
    id: z.ZodString;
    cognitoId: z.ZodString;
    email: z.ZodString;
    phone: z.ZodOptional<z.ZodString>;
    role: z.ZodDefault<z.ZodNativeEnum<typeof UserRole>>;
    verifiedAt: z.ZodOptional<z.ZodDate>;
    createdAt: z.ZodDate;
    updatedAt: z.ZodDate;
}, "strip", z.ZodTypeAny, {
    id: string;
    cognitoId: string;
    email: string;
    role: UserRole;
    createdAt: Date;
    updatedAt: Date;
    phone?: string | undefined;
    verifiedAt?: Date | undefined;
}, {
    id: string;
    cognitoId: string;
    email: string;
    createdAt: Date;
    updatedAt: Date;
    phone?: string | undefined;
    role?: UserRole | undefined;
    verifiedAt?: Date | undefined;
}>;
declare const UserProfileSchema: z.ZodObject<{
    userId: z.ZodString;
    firstName: z.ZodString;
    lastName: z.ZodString;
    cedula: z.ZodString;
    verifiedIdentity: z.ZodDefault<z.ZodBoolean>;
    profilePictureUrl: z.ZodOptional<z.ZodString>;
    bio: z.ZodOptional<z.ZodString>;
}, "strip", z.ZodTypeAny, {
    userId: string;
    firstName: string;
    lastName: string;
    cedula: string;
    verifiedIdentity: boolean;
    profilePictureUrl?: string | undefined;
    bio?: string | undefined;
}, {
    userId: string;
    firstName: string;
    lastName: string;
    cedula: string;
    verifiedIdentity?: boolean | undefined;
    profilePictureUrl?: string | undefined;
    bio?: string | undefined;
}>;
declare const PropertyLocationSchema: z.ZodObject<{
    address: z.ZodString;
    coordinates: z.ZodObject<{
        latitude: z.ZodNumber;
        longitude: z.ZodNumber;
    }, "strip", z.ZodTypeAny, {
        latitude: number;
        longitude: number;
    }, {
        latitude: number;
        longitude: number;
    }>;
    municipality: z.ZodString;
    sector: z.ZodOptional<z.ZodString>;
    postalCode: z.ZodOptional<z.ZodString>;
}, "strip", z.ZodTypeAny, {
    address: string;
    coordinates: {
        latitude: number;
        longitude: number;
    };
    municipality: string;
    sector?: string | undefined;
    postalCode?: string | undefined;
}, {
    address: string;
    coordinates: {
        latitude: number;
        longitude: number;
    };
    municipality: string;
    sector?: string | undefined;
    postalCode?: string | undefined;
}>;
declare const PropertyDetailsSchema: z.ZodObject<{
    bedrooms: z.ZodOptional<z.ZodNumber>;
    bathrooms: z.ZodOptional<z.ZodNumber>;
    areaM2: z.ZodOptional<z.ZodNumber>;
    lotAreaM2: z.ZodOptional<z.ZodNumber>;
    parkingSpots: z.ZodDefault<z.ZodNumber>;
    floorNumber: z.ZodOptional<z.ZodNumber>;
    totalFloors: z.ZodOptional<z.ZodNumber>;
    yearBuilt: z.ZodOptional<z.ZodNumber>;
}, "strip", z.ZodTypeAny, {
    parkingSpots: number;
    bedrooms?: number | undefined;
    bathrooms?: number | undefined;
    areaM2?: number | undefined;
    lotAreaM2?: number | undefined;
    floorNumber?: number | undefined;
    totalFloors?: number | undefined;
    yearBuilt?: number | undefined;
}, {
    bedrooms?: number | undefined;
    bathrooms?: number | undefined;
    areaM2?: number | undefined;
    lotAreaM2?: number | undefined;
    parkingSpots?: number | undefined;
    floorNumber?: number | undefined;
    totalFloors?: number | undefined;
    yearBuilt?: number | undefined;
}>;
declare const PropertySchema: z.ZodObject<{
    id: z.ZodString;
    ownerId: z.ZodString;
    title: z.ZodString;
    description: z.ZodOptional<z.ZodString>;
    priceUsd: z.ZodNumber;
    priceDop: z.ZodOptional<z.ZodNumber>;
    transactionType: z.ZodNativeEnum<typeof TransactionType>;
    propertyType: z.ZodNativeEnum<typeof PropertyType>;
    status: z.ZodDefault<z.ZodNativeEnum<typeof PropertyStatus>>;
    featured: z.ZodDefault<z.ZodBoolean>;
    location: z.ZodObject<{
        address: z.ZodString;
        coordinates: z.ZodObject<{
            latitude: z.ZodNumber;
            longitude: z.ZodNumber;
        }, "strip", z.ZodTypeAny, {
            latitude: number;
            longitude: number;
        }, {
            latitude: number;
            longitude: number;
        }>;
        municipality: z.ZodString;
        sector: z.ZodOptional<z.ZodString>;
        postalCode: z.ZodOptional<z.ZodString>;
    }, "strip", z.ZodTypeAny, {
        address: string;
        coordinates: {
            latitude: number;
            longitude: number;
        };
        municipality: string;
        sector?: string | undefined;
        postalCode?: string | undefined;
    }, {
        address: string;
        coordinates: {
            latitude: number;
            longitude: number;
        };
        municipality: string;
        sector?: string | undefined;
        postalCode?: string | undefined;
    }>;
    details: z.ZodObject<{
        bedrooms: z.ZodOptional<z.ZodNumber>;
        bathrooms: z.ZodOptional<z.ZodNumber>;
        areaM2: z.ZodOptional<z.ZodNumber>;
        lotAreaM2: z.ZodOptional<z.ZodNumber>;
        parkingSpots: z.ZodDefault<z.ZodNumber>;
        floorNumber: z.ZodOptional<z.ZodNumber>;
        totalFloors: z.ZodOptional<z.ZodNumber>;
        yearBuilt: z.ZodOptional<z.ZodNumber>;
    }, "strip", z.ZodTypeAny, {
        parkingSpots: number;
        bedrooms?: number | undefined;
        bathrooms?: number | undefined;
        areaM2?: number | undefined;
        lotAreaM2?: number | undefined;
        floorNumber?: number | undefined;
        totalFloors?: number | undefined;
        yearBuilt?: number | undefined;
    }, {
        bedrooms?: number | undefined;
        bathrooms?: number | undefined;
        areaM2?: number | undefined;
        lotAreaM2?: number | undefined;
        parkingSpots?: number | undefined;
        floorNumber?: number | undefined;
        totalFloors?: number | undefined;
        yearBuilt?: number | undefined;
    }>;
    amenities: z.ZodDefault<z.ZodArray<z.ZodString, "many">>;
    mediaUrls: z.ZodDefault<z.ZodArray<z.ZodString, "many">>;
    createdAt: z.ZodDate;
    updatedAt: z.ZodDate;
}, "strip", z.ZodTypeAny, {
    id: string;
    createdAt: Date;
    updatedAt: Date;
    status: PropertyStatus;
    ownerId: string;
    title: string;
    priceUsd: number;
    transactionType: TransactionType;
    propertyType: PropertyType;
    featured: boolean;
    location: {
        address: string;
        coordinates: {
            latitude: number;
            longitude: number;
        };
        municipality: string;
        sector?: string | undefined;
        postalCode?: string | undefined;
    };
    details: {
        parkingSpots: number;
        bedrooms?: number | undefined;
        bathrooms?: number | undefined;
        areaM2?: number | undefined;
        lotAreaM2?: number | undefined;
        floorNumber?: number | undefined;
        totalFloors?: number | undefined;
        yearBuilt?: number | undefined;
    };
    amenities: string[];
    mediaUrls: string[];
    description?: string | undefined;
    priceDop?: number | undefined;
}, {
    id: string;
    createdAt: Date;
    updatedAt: Date;
    ownerId: string;
    title: string;
    priceUsd: number;
    transactionType: TransactionType;
    propertyType: PropertyType;
    location: {
        address: string;
        coordinates: {
            latitude: number;
            longitude: number;
        };
        municipality: string;
        sector?: string | undefined;
        postalCode?: string | undefined;
    };
    details: {
        bedrooms?: number | undefined;
        bathrooms?: number | undefined;
        areaM2?: number | undefined;
        lotAreaM2?: number | undefined;
        parkingSpots?: number | undefined;
        floorNumber?: number | undefined;
        totalFloors?: number | undefined;
        yearBuilt?: number | undefined;
    };
    status?: PropertyStatus | undefined;
    description?: string | undefined;
    priceDop?: number | undefined;
    featured?: boolean | undefined;
    amenities?: string[] | undefined;
    mediaUrls?: string[] | undefined;
}>;
declare const PropertySearchFiltersSchema: z.ZodObject<{
    transactionType: z.ZodOptional<z.ZodNativeEnum<typeof TransactionType>>;
    propertyType: z.ZodOptional<z.ZodNativeEnum<typeof PropertyType>>;
    minPrice: z.ZodOptional<z.ZodNumber>;
    maxPrice: z.ZodOptional<z.ZodNumber>;
    bedrooms: z.ZodOptional<z.ZodNumber>;
    bathrooms: z.ZodOptional<z.ZodNumber>;
    municipality: z.ZodOptional<z.ZodString>;
    sector: z.ZodOptional<z.ZodString>;
    coordinates: z.ZodOptional<z.ZodObject<{
        latitude: z.ZodNumber;
        longitude: z.ZodNumber;
        radiusKm: z.ZodDefault<z.ZodNumber>;
    }, "strip", z.ZodTypeAny, {
        latitude: number;
        longitude: number;
        radiusKm: number;
    }, {
        latitude: number;
        longitude: number;
        radiusKm?: number | undefined;
    }>>;
    minAreaM2: z.ZodOptional<z.ZodNumber>;
    maxAreaM2: z.ZodOptional<z.ZodNumber>;
    parkingSpots: z.ZodOptional<z.ZodNumber>;
    amenities: z.ZodOptional<z.ZodArray<z.ZodString, "many">>;
}, "strip", z.ZodTypeAny, {
    coordinates?: {
        latitude: number;
        longitude: number;
        radiusKm: number;
    } | undefined;
    municipality?: string | undefined;
    sector?: string | undefined;
    bedrooms?: number | undefined;
    bathrooms?: number | undefined;
    parkingSpots?: number | undefined;
    transactionType?: TransactionType | undefined;
    propertyType?: PropertyType | undefined;
    amenities?: string[] | undefined;
    minPrice?: number | undefined;
    maxPrice?: number | undefined;
    minAreaM2?: number | undefined;
    maxAreaM2?: number | undefined;
}, {
    coordinates?: {
        latitude: number;
        longitude: number;
        radiusKm?: number | undefined;
    } | undefined;
    municipality?: string | undefined;
    sector?: string | undefined;
    bedrooms?: number | undefined;
    bathrooms?: number | undefined;
    parkingSpots?: number | undefined;
    transactionType?: TransactionType | undefined;
    propertyType?: PropertyType | undefined;
    amenities?: string[] | undefined;
    minPrice?: number | undefined;
    maxPrice?: number | undefined;
    minAreaM2?: number | undefined;
    maxAreaM2?: number | undefined;
}>;
declare const InquirySchema: z.ZodObject<{
    id: z.ZodString;
    propertyId: z.ZodString;
    userId: z.ZodString;
    message: z.ZodString;
    contactPhone: z.ZodOptional<z.ZodString>;
    status: z.ZodDefault<z.ZodEnum<["pending", "responded", "closed"]>>;
    createdAt: z.ZodDate;
}, "strip", z.ZodTypeAny, {
    id: string;
    createdAt: Date;
    message: string;
    status: "pending" | "responded" | "closed";
    userId: string;
    propertyId: string;
    contactPhone?: string | undefined;
}, {
    id: string;
    createdAt: Date;
    message: string;
    userId: string;
    propertyId: string;
    status?: "pending" | "responded" | "closed" | undefined;
    contactPhone?: string | undefined;
}>;
declare const TourSchema: z.ZodObject<{
    id: z.ZodString;
    propertyId: z.ZodString;
    userId: z.ZodString;
    scheduledAt: z.ZodDate;
    tourType: z.ZodDefault<z.ZodEnum<["presencial", "virtual"]>>;
    status: z.ZodDefault<z.ZodEnum<["scheduled", "completed", "cancelled"]>>;
    notes: z.ZodOptional<z.ZodString>;
    createdAt: z.ZodDate;
}, "strip", z.ZodTypeAny, {
    id: string;
    createdAt: Date;
    status: "scheduled" | "completed" | "cancelled";
    userId: string;
    propertyId: string;
    scheduledAt: Date;
    tourType: "presencial" | "virtual";
    notes?: string | undefined;
}, {
    id: string;
    createdAt: Date;
    userId: string;
    propertyId: string;
    scheduledAt: Date;
    status?: "scheduled" | "completed" | "cancelled" | undefined;
    tourType?: "presencial" | "virtual" | undefined;
    notes?: string | undefined;
}>;
declare const PropertyMediaSchema: z.ZodObject<{
    id: z.ZodString;
    propertyId: z.ZodString;
    url: z.ZodString;
    mediaType: z.ZodDefault<z.ZodEnum<["image", "video", "virtual_tour"]>>;
    orderIndex: z.ZodDefault<z.ZodNumber>;
    isCover: z.ZodDefault<z.ZodBoolean>;
    uploadedAt: z.ZodDate;
}, "strip", z.ZodTypeAny, {
    id: string;
    propertyId: string;
    url: string;
    mediaType: "image" | "video" | "virtual_tour";
    orderIndex: number;
    isCover: boolean;
    uploadedAt: Date;
}, {
    id: string;
    propertyId: string;
    url: string;
    uploadedAt: Date;
    mediaType?: "image" | "video" | "virtual_tour" | undefined;
    orderIndex?: number | undefined;
    isCover?: boolean | undefined;
}>;
declare const IdentityVerificationSchema: z.ZodObject<{
    id: z.ZodString;
    userId: z.ZodString;
    cedula: z.ZodString;
    documentFrontUrl: z.ZodString;
    documentBackUrl: z.ZodString;
    selfieUrl: z.ZodString;
    status: z.ZodDefault<z.ZodNativeEnum<typeof VerificationStatus>>;
    verifiedBy: z.ZodOptional<z.ZodString>;
    verifiedAt: z.ZodOptional<z.ZodDate>;
    notes: z.ZodOptional<z.ZodString>;
    createdAt: z.ZodDate;
}, "strip", z.ZodTypeAny, {
    id: string;
    createdAt: Date;
    status: VerificationStatus;
    userId: string;
    cedula: string;
    documentFrontUrl: string;
    documentBackUrl: string;
    selfieUrl: string;
    verifiedAt?: Date | undefined;
    notes?: string | undefined;
    verifiedBy?: string | undefined;
}, {
    id: string;
    createdAt: Date;
    userId: string;
    cedula: string;
    documentFrontUrl: string;
    documentBackUrl: string;
    selfieUrl: string;
    verifiedAt?: Date | undefined;
    status?: VerificationStatus | undefined;
    notes?: string | undefined;
    verifiedBy?: string | undefined;
}>;
declare const PropertyVerificationSchema: z.ZodObject<{
    id: z.ZodString;
    propertyId: z.ZodString;
    titleDocumentUrl: z.ZodString;
    matriculaNumber: z.ZodString;
    status: z.ZodDefault<z.ZodNativeEnum<typeof VerificationStatus>>;
    verifiedBy: z.ZodOptional<z.ZodString>;
    verifiedAt: z.ZodOptional<z.ZodDate>;
    notes: z.ZodOptional<z.ZodString>;
    createdAt: z.ZodDate;
}, "strip", z.ZodTypeAny, {
    id: string;
    createdAt: Date;
    status: VerificationStatus;
    propertyId: string;
    titleDocumentUrl: string;
    matriculaNumber: string;
    verifiedAt?: Date | undefined;
    notes?: string | undefined;
    verifiedBy?: string | undefined;
}, {
    id: string;
    createdAt: Date;
    propertyId: string;
    titleDocumentUrl: string;
    matriculaNumber: string;
    verifiedAt?: Date | undefined;
    status?: VerificationStatus | undefined;
    notes?: string | undefined;
    verifiedBy?: string | undefined;
}>;
type User = z.infer<typeof UserSchema>;
type UserProfile = z.infer<typeof UserProfileSchema>;
type Property = z.infer<typeof PropertySchema>;
type PropertyLocation = z.infer<typeof PropertyLocationSchema>;
type PropertyDetails = z.infer<typeof PropertyDetailsSchema>;
type PropertySearchFilters = z.infer<typeof PropertySearchFiltersSchema>;
type Inquiry = z.infer<typeof InquirySchema>;
type Tour = z.infer<typeof TourSchema>;
type PropertyMedia = z.infer<typeof PropertyMediaSchema>;
type IdentityVerification = z.infer<typeof IdentityVerificationSchema>;
type PropertyVerification = z.infer<typeof PropertyVerificationSchema>;
interface PropertyCreateRequest {
    title: string;
    description?: string;
    priceUsd: number;
    transactionType: TransactionType;
    propertyType: PropertyType;
    location: Omit<PropertyLocation, 'id'>;
    details: PropertyDetails;
    amenities?: string[];
}
interface PropertyUpdateRequest extends Partial<PropertyCreateRequest> {
    status?: PropertyStatus;
    featured?: boolean;
}
interface PropertySearchRequest {
    filters?: PropertySearchFilters;
    page?: number;
    limit?: number;
    sortBy?: 'created_at' | 'price_usd' | 'area_m2';
    sortOrder?: 'asc' | 'desc';
}
interface PropertySearchResponse {
    properties: Property[];
    total: number;
    page: number;
    limit: number;
    totalPages: number;
}
interface LoginRequest {
    email: string;
    password: string;
}
interface RegisterRequest {
    email: string;
    password: string;
    firstName: string;
    lastName: string;
    phone?: string;
}
interface AuthResponse {
    accessToken: string;
    refreshToken: string;
    user: User;
    profile?: UserProfile;
}
interface ApiResponse<T = any> {
    success: boolean;
    data?: T;
    error?: string;
    message?: string;
}
interface ApiError {
    message: string;
    code: string;
    details?: Record<string, any>;
}
interface PaginationParams {
    page?: number;
    limit?: number;
}
interface PaginationResponse {
    page: number;
    limit: number;
    total: number;
    totalPages: number;
}
interface FileUploadResponse {
    url: string;
    key: string;
    bucket: string;
    size: number;
    contentType: string;
}
interface DominicanMunicipality {
    name: string;
    code: string;
    province: string;
    popularSectors: string[];
}
interface CedulaValidation {
    isValid: boolean;
    formatted: string;
    checkDigit: number;
}
interface ExchangeRate {
    usdToDop: number;
    lastUpdated: Date;
}
interface Coordinates {
    latitude: number;
    longitude: number;
}
interface MapBounds {
    north: number;
    south: number;
    east: number;
    west: number;
}
interface GeocodeResult {
    address: string;
    coordinates: Coordinates;
    municipality: string;
    sector?: string;
    confidence: number;
}

export { type ApiError, type ApiResponse, type AuthResponse, type CedulaValidation, type Coordinates, type DominicanMunicipality, type ExchangeRate, type FileUploadResponse, type GeocodeResult, type IdentityVerification, IdentityVerificationSchema, type Inquiry, InquirySchema, type LoginRequest, type MapBounds, type PaginationParams, type PaginationResponse, type Property, type PropertyCreateRequest, type PropertyDetails, PropertyDetailsSchema, type PropertyLocation, PropertyLocationSchema, type PropertyMedia, PropertyMediaSchema, PropertySchema, type PropertySearchFilters, PropertySearchFiltersSchema, type PropertySearchRequest, type PropertySearchResponse, PropertyStatus, PropertyType, type PropertyUpdateRequest, type PropertyVerification, PropertyVerificationSchema, type RegisterRequest, type Tour, TourSchema, TransactionType, type User, type UserProfile, UserProfileSchema, UserRole, UserSchema, VerificationStatus };
