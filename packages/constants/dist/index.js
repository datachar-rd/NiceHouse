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
  ALLOWED_FILE_TYPES: () => ALLOWED_FILE_TYPES,
  API_ENDPOINTS: () => API_ENDPOINTS,
  APP_CONFIG: () => APP_CONFIG,
  AREA_RANGES_M2: () => AREA_RANGES_M2,
  BEDROOM_OPTIONS: () => BEDROOM_OPTIONS,
  CEDULA_PATTERN: () => CEDULA_PATTERN,
  CEDULA_REGEX: () => CEDULA_REGEX,
  DOMINICAN_BANKS: () => DOMINICAN_BANKS,
  DOMINICAN_MUNICIPALITIES: () => DOMINICAN_MUNICIPALITIES,
  DOMINICAN_REPUBLIC_BOUNDS: () => DOMINICAN_REPUBLIC_BOUNDS,
  ERROR_CODES: () => ERROR_CODES,
  FEATURES: () => FEATURES,
  FILE_LIMITS: () => FILE_LIMITS,
  IMAGE_SIZES: () => IMAGE_SIZES,
  MAJOR_CITIES_COORDINATES: () => MAJOR_CITIES_COORDINATES,
  PAYMENT_METHODS: () => PAYMENT_METHODS,
  PHONE_PATTERN: () => PHONE_PATTERN,
  PHONE_REGEX: () => PHONE_REGEX,
  POPULAR_SECTORS_PUNTA_CANA: () => POPULAR_SECTORS_PUNTA_CANA,
  POPULAR_SECTORS_SANTIAGO: () => POPULAR_SECTORS_SANTIAGO,
  POPULAR_SECTORS_SANTO_DOMINGO: () => POPULAR_SECTORS_SANTO_DOMINGO,
  PRICE_RANGES_USD: () => PRICE_RANGES_USD,
  PROPERTY_AMENITIES: () => PROPERTY_AMENITIES,
  PROPERTY_TYPES: () => PROPERTY_TYPES,
  RNC_PATTERN: () => RNC_PATTERN,
  RNC_REGEX: () => RNC_REGEX,
  TRANSACTION_TYPES: () => TRANSACTION_TYPES
});
module.exports = __toCommonJS(index_exports);
var DOMINICAN_MUNICIPALITIES = [
  // Distrito Nacional y Gran Santo Domingo
  "Distrito Nacional",
  "Santo Domingo Este",
  "Santo Domingo Oeste",
  "Santo Domingo Norte",
  "Boca Chica",
  "San Antonio de Guerra",
  "Pedro Brand",
  "Los Alcarrizos",
  // Santiago y Norte
  "Santiago",
  "Puerto Plata",
  "La Vega",
  "Espaillat",
  "Valverde",
  "Montecristi",
  "Dajab\xF3n",
  "Santiago Rodr\xEDguez",
  // Este y Turístico
  "La Altagracia",
  "La Romana",
  "El Seibo",
  "Hato Mayor",
  "Monte Plata",
  "San Pedro de Macor\xEDs",
  // Sur
  "San Crist\xF3bal",
  "Peravia",
  "Azua",
  "San Juan",
  "Barahona",
  "Bahoruco",
  "Independencia",
  "Pedernales",
  // Central
  "S\xE1nchez Ram\xEDrez",
  "Duarte",
  "Mar\xEDa Trinidad S\xE1nchez",
  "Hermanas Mirabal",
  "Monse\xF1or Nouel",
  "San Jos\xE9 de Ocoa",
  "El\xEDas Pi\xF1a"
];
var POPULAR_SECTORS_SANTO_DOMINGO = [
  // Distrito Nacional - Zonas Premium
  "Piantini",
  "Bella Vista",
  "Serrall\xE9s",
  "Para\xEDso",
  "Julieta",
  "Gazcue",
  "Zona Colonial",
  "Naco",
  "La Esperilla",
  "Los Cacicazgos",
  "Evaristo Morales",
  "La Castellana",
  // Clase Media-Alta
  "Ensanche Luperon",
  "Los Jardines",
  "Ensanche Naco",
  "Ensanche Piantini",
  "El Mill\xF3n",
  "La Julia",
  "Los Prados",
  "Mirador Sur",
  "Arroyo Hondo",
  "Los R\xEDos",
  // Santo Domingo Este
  "Los Tres Ojos",
  "San Isidro",
  "Alma Rosa",
  "Villa Duarte",
  "Ozama",
  "Mendoza",
  "San Luis",
  // Santo Domingo Norte
  "Villa Mella",
  "Sabana Perdida",
  "Los Guaricanos",
  // Santo Domingo Oeste
  "Los Alcarrizos",
  "Pedro Brand",
  "Pantoja",
  "Haina"
];
var POPULAR_SECTORS_SANTIAGO = [
  "Centro Hist\xF3rico",
  "Los Jardines Metropolitanos",
  "Cerros de Gurabo",
  "Bella Vista",
  "Los Jardines",
  "Pontezuela",
  "Gurabo",
  "La Trinitaria",
  "Cienfuegos",
  "Los Salados"
];
var POPULAR_SECTORS_PUNTA_CANA = [
  "B\xE1varo",
  "Punta Cana Resort",
  "Cap Cana",
  "Playa Blanca",
  "Arena Gorda",
  "Cabeza de Toro",
  "El Cortecito",
  "Los Corales"
];
var PHONE_REGEX = /^(\+1)?(809|829|849)\d{7}$/;
var PHONE_PATTERN = "+1 (xxx) xxx-xxxx";
var CEDULA_REGEX = /^\d{3}-?\d{7}-?\d{1}$/;
var CEDULA_PATTERN = "xxx-xxxxxxx-x";
var RNC_REGEX = /^\d{9}$/;
var RNC_PATTERN = "xxxxxxxxx";
var PROPERTY_TYPES = {
  HOUSE: { key: "casa", label: "Casa", icon: "\u{1F3E0}" },
  APARTMENT: { key: "apartamento", label: "Apartamento", icon: "\u{1F3E2}" },
  COMMERCIAL: { key: "local_comercial", label: "Local Comercial", icon: "\u{1F3EA}" },
  LAND: { key: "terreno", label: "Terreno", icon: "\u{1F33E}" },
  CONDO: { key: "condominio", label: "Condominio", icon: "\u{1F3D8}\uFE0F" }
};
var TRANSACTION_TYPES = {
  SALE: { key: "sale", label: "Venta", icon: "\u{1F4B0}" },
  RENT: { key: "rent", label: "Alquiler", icon: "\u{1F4C5}" },
  BOTH: { key: "both", label: "Venta y Alquiler", icon: "\u{1F504}" }
};
var PROPERTY_AMENITIES = [
  // Comodidades Básicas
  { key: "parking", label: "Estacionamiento", category: "basic" },
  { key: "security", label: "Seguridad 24/7", category: "basic" },
  { key: "elevator", label: "Ascensor", category: "basic" },
  { key: "generator", label: "Planta El\xE9ctrica", category: "basic" },
  { key: "water_tank", label: "Cisterna", category: "basic" },
  // Recreación
  { key: "pool", label: "Piscina", category: "recreation" },
  { key: "gym", label: "Gimnasio", category: "recreation" },
  { key: "playground", label: "\xC1rea de Juegos", category: "recreation" },
  { key: "sports_court", label: "Cancha Deportiva", category: "recreation" },
  { key: "bbq_area", label: "\xC1rea de BBQ", category: "recreation" },
  // Interior
  { key: "balcony", label: "Balc\xF3n", category: "interior" },
  { key: "terrace", label: "Terraza", category: "interior" },
  { key: "walk_in_closet", label: "Walk-in Closet", category: "interior" },
  { key: "laundry_room", label: "Cuarto de Lavado", category: "interior" },
  { key: "maid_quarters", label: "Cuarto de Servicio", category: "interior" },
  // Exterior
  { key: "garden", label: "Jard\xEDn", category: "exterior" },
  { key: "garage", label: "Garaje", category: "exterior" },
  { key: "ocean_view", label: "Vista al Mar", category: "exterior" },
  { key: "mountain_view", label: "Vista a la Monta\xF1a", category: "exterior" },
  { key: "city_view", label: "Vista a la Ciudad", category: "exterior" }
];
var PAYMENT_METHODS = {
  azul: {
    name: "Azul",
    logo: "/payment-logos/azul.png",
    types: ["credit", "debit", "ach"],
    isLocal: true
  },
  visa: {
    name: "Visa",
    logo: "/payment-logos/visa.png",
    types: ["credit", "debit"],
    isLocal: false
  },
  mastercard: {
    name: "Mastercard",
    logo: "/payment-logos/mastercard.png",
    types: ["credit", "debit"],
    isLocal: false
  },
  bank_transfer: {
    name: "Transferencia Bancaria",
    logo: "/payment-logos/bank.png",
    types: ["transfer"],
    isLocal: true
  }
};
var DOMINICAN_BANKS = [
  "Banco Popular Dominicano",
  "Banco de Reservas",
  "Banco BHD Le\xF3n",
  "Banco Scotiabank",
  "Banco Santa Cruz",
  "Banco L\xF3pez de Haro",
  "Banesco",
  "Banco Caribe",
  "Banco Promerica",
  "Banco M\xFAltiple Vimenca"
];
var DOMINICAN_REPUBLIC_BOUNDS = {
  north: 19.9262,
  south: 17.4701,
  east: -68.3179,
  west: -72.0074
};
var MAJOR_CITIES_COORDINATES = {
  "Santo Domingo": { lat: 18.4765, lng: -69.9441 },
  "Santiago": { lat: 19.4517, lng: -70.697 },
  "La Vega": { lat: 19.2226, lng: -70.5296 },
  "San Crist\xF3bal": { lat: 18.4167, lng: -70.1 },
  "Puerto Plata": { lat: 19.7892, lng: -70.6869 },
  "Punta Cana": { lat: 18.5601, lng: -68.3725 },
  "La Romana": { lat: 18.4273, lng: -68.9728 },
  "Boca Chica": { lat: 18.45, lng: -69.6 }
};
var FILE_LIMITS = {
  MAX_IMAGE_SIZE: 10 * 1024 * 1024,
  // 10MB
  MAX_VIDEO_SIZE: 100 * 1024 * 1024,
  // 100MB
  MAX_DOCUMENT_SIZE: 5 * 1024 * 1024,
  // 5MB
  MAX_IMAGES_PER_PROPERTY: 20,
  MAX_VIDEOS_PER_PROPERTY: 5
};
var ALLOWED_FILE_TYPES = {
  IMAGES: ["image/jpeg", "image/png", "image/webp", "image/heic"],
  VIDEOS: ["video/mp4", "video/quicktime", "video/mpeg"],
  DOCUMENTS: ["application/pdf", "image/jpeg", "image/png"]
};
var IMAGE_SIZES = {
  THUMBNAIL: { width: 300, height: 225 },
  // 4:3 ratio
  MEDIUM: { width: 800, height: 600 },
  LARGE: { width: 1200, height: 900 },
  HERO: { width: 1920, height: 1080 }
  // 16:9 ratio
};
var PRICE_RANGES_USD = [
  { min: 0, max: 5e4, label: "Menos de $50K" },
  { min: 5e4, max: 1e5, label: "$50K - $100K" },
  { min: 1e5, max: 2e5, label: "$100K - $200K" },
  { min: 2e5, max: 3e5, label: "$200K - $300K" },
  { min: 3e5, max: 5e5, label: "$300K - $500K" },
  { min: 5e5, max: 1e6, label: "$500K - $1M" },
  { min: 1e6, max: null, label: "M\xE1s de $1M" }
];
var AREA_RANGES_M2 = [
  { min: 0, max: 50, label: "Menos de 50m\xB2" },
  { min: 50, max: 100, label: "50m\xB2 - 100m\xB2" },
  { min: 100, max: 200, label: "100m\xB2 - 200m\xB2" },
  { min: 200, max: 300, label: "200m\xB2 - 300m\xB2" },
  { min: 300, max: 500, label: "300m\xB2 - 500m\xB2" },
  { min: 500, max: null, label: "M\xE1s de 500m\xB2" }
];
var BEDROOM_OPTIONS = [
  { value: 0, label: "Estudio" },
  { value: 1, label: "1 habitaci\xF3n" },
  { value: 2, label: "2 habitaciones" },
  { value: 3, label: "3 habitaciones" },
  { value: 4, label: "4 habitaciones" },
  { value: 5, label: "5+ habitaciones" }
];
var API_ENDPOINTS = {
  // Auth
  LOGIN: "/auth/login",
  REGISTER: "/auth/register",
  REFRESH: "/auth/refresh",
  LOGOUT: "/auth/logout",
  // Properties
  PROPERTIES: "/properties",
  PROPERTY_SEARCH: "/properties/search",
  PROPERTY_FAVORITES: "/properties/favorites",
  // Users
  PROFILE: "/users/profile",
  VERIFY_IDENTITY: "/users/verify-identity",
  // Media
  UPLOAD_IMAGE: "/media/upload/image",
  UPLOAD_VIDEO: "/media/upload/video",
  UPLOAD_DOCUMENT: "/media/upload/document",
  // Location
  GEOCODE: "/location/geocode",
  REVERSE_GEOCODE: "/location/reverse-geocode",
  // Tours and Inquiries
  INQUIRIES: "/inquiries",
  TOURS: "/tours"
};
var ERROR_CODES = {
  VALIDATION_ERROR: "VALIDATION_ERROR",
  UNAUTHORIZED: "UNAUTHORIZED",
  FORBIDDEN: "FORBIDDEN",
  NOT_FOUND: "NOT_FOUND",
  CONFLICT: "CONFLICT",
  RATE_LIMITED: "RATE_LIMITED",
  INTERNAL_ERROR: "INTERNAL_ERROR",
  FILE_TOO_LARGE: "FILE_TOO_LARGE",
  INVALID_FILE_TYPE: "INVALID_FILE_TYPE",
  GEOCODING_FAILED: "GEOCODING_FAILED",
  CEDULA_INVALID: "CEDULA_INVALID",
  PHONE_INVALID: "PHONE_INVALID"
};
var APP_CONFIG = {
  NAME: "NiceHouse RD",
  VERSION: "1.0.0",
  DESCRIPTION: "Plataforma inmobiliaria l\xEDder en Rep\xFAblica Dominicana",
  CONTACT_EMAIL: "contacto@nicehouse.do",
  CONTACT_PHONE: "+1 (809) 555-0123",
  SOCIAL_MEDIA: {
    facebook: "https://facebook.com/nicehouserd",
    instagram: "https://instagram.com/nicehouserd",
    twitter: "https://twitter.com/nicehouserd",
    youtube: "https://youtube.com/@nicehouserd"
  },
  LEGAL: {
    privacy_policy: "/legal/privacidad",
    terms_of_service: "/legal/terminos",
    cookies_policy: "/legal/cookies"
  }
};
var FEATURES = {
  VIRTUAL_TOURS: true,
  CHAT_SYSTEM: true,
  PROPERTY_VERIFICATION: true,
  BIOMETRIC_AUTH: true,
  SOCIAL_LOGIN: true,
  PUSH_NOTIFICATIONS: true,
  DARK_MODE: true,
  MULTI_LANGUAGE: false,
  // Future feature
  CRYPTO_PAYMENTS: false
  // Future feature
};
// Annotate the CommonJS export names for ESM import in node:
0 && (module.exports = {
  ALLOWED_FILE_TYPES,
  API_ENDPOINTS,
  APP_CONFIG,
  AREA_RANGES_M2,
  BEDROOM_OPTIONS,
  CEDULA_PATTERN,
  CEDULA_REGEX,
  DOMINICAN_BANKS,
  DOMINICAN_MUNICIPALITIES,
  DOMINICAN_REPUBLIC_BOUNDS,
  ERROR_CODES,
  FEATURES,
  FILE_LIMITS,
  IMAGE_SIZES,
  MAJOR_CITIES_COORDINATES,
  PAYMENT_METHODS,
  PHONE_PATTERN,
  PHONE_REGEX,
  POPULAR_SECTORS_PUNTA_CANA,
  POPULAR_SECTORS_SANTIAGO,
  POPULAR_SECTORS_SANTO_DOMINGO,
  PRICE_RANGES_USD,
  PROPERTY_AMENITIES,
  PROPERTY_TYPES,
  RNC_PATTERN,
  RNC_REGEX,
  TRANSACTION_TYPES
});
//# sourceMappingURL=index.js.map