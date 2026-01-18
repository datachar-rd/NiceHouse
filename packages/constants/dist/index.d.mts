declare const DOMINICAN_MUNICIPALITIES: readonly ["Distrito Nacional", "Santo Domingo Este", "Santo Domingo Oeste", "Santo Domingo Norte", "Boca Chica", "San Antonio de Guerra", "Pedro Brand", "Los Alcarrizos", "Santiago", "Puerto Plata", "La Vega", "Espaillat", "Valverde", "Montecristi", "Dajabón", "Santiago Rodríguez", "La Altagracia", "La Romana", "El Seibo", "Hato Mayor", "Monte Plata", "San Pedro de Macorís", "San Cristóbal", "Peravia", "Azua", "San Juan", "Barahona", "Bahoruco", "Independencia", "Pedernales", "Sánchez Ramírez", "Duarte", "María Trinidad Sánchez", "Hermanas Mirabal", "Monseñor Nouel", "San José de Ocoa", "Elías Piña"];
declare const POPULAR_SECTORS_SANTO_DOMINGO: readonly ["Piantini", "Bella Vista", "Serrallés", "Paraíso", "Julieta", "Gazcue", "Zona Colonial", "Naco", "La Esperilla", "Los Cacicazgos", "Evaristo Morales", "La Castellana", "Ensanche Luperon", "Los Jardines", "Ensanche Naco", "Ensanche Piantini", "El Millón", "La Julia", "Los Prados", "Mirador Sur", "Arroyo Hondo", "Los Ríos", "Los Tres Ojos", "San Isidro", "Alma Rosa", "Villa Duarte", "Ozama", "Mendoza", "San Luis", "Villa Mella", "Sabana Perdida", "Los Guaricanos", "Los Alcarrizos", "Pedro Brand", "Pantoja", "Haina"];
declare const POPULAR_SECTORS_SANTIAGO: readonly ["Centro Histórico", "Los Jardines Metropolitanos", "Cerros de Gurabo", "Bella Vista", "Los Jardines", "Pontezuela", "Gurabo", "La Trinitaria", "Cienfuegos", "Los Salados"];
declare const POPULAR_SECTORS_PUNTA_CANA: readonly ["Bávaro", "Punta Cana Resort", "Cap Cana", "Playa Blanca", "Arena Gorda", "Cabeza de Toro", "El Cortecito", "Los Corales"];
declare const PHONE_REGEX: RegExp;
declare const PHONE_PATTERN = "+1 (xxx) xxx-xxxx";
declare const CEDULA_REGEX: RegExp;
declare const CEDULA_PATTERN = "xxx-xxxxxxx-x";
declare const RNC_REGEX: RegExp;
declare const RNC_PATTERN = "xxxxxxxxx";
declare const PROPERTY_TYPES: {
    readonly HOUSE: {
        readonly key: "casa";
        readonly label: "Casa";
        readonly icon: "🏠";
    };
    readonly APARTMENT: {
        readonly key: "apartamento";
        readonly label: "Apartamento";
        readonly icon: "🏢";
    };
    readonly COMMERCIAL: {
        readonly key: "local_comercial";
        readonly label: "Local Comercial";
        readonly icon: "🏪";
    };
    readonly LAND: {
        readonly key: "terreno";
        readonly label: "Terreno";
        readonly icon: "🌾";
    };
    readonly CONDO: {
        readonly key: "condominio";
        readonly label: "Condominio";
        readonly icon: "🏘️";
    };
};
declare const TRANSACTION_TYPES: {
    readonly SALE: {
        readonly key: "sale";
        readonly label: "Venta";
        readonly icon: "💰";
    };
    readonly RENT: {
        readonly key: "rent";
        readonly label: "Alquiler";
        readonly icon: "📅";
    };
    readonly BOTH: {
        readonly key: "both";
        readonly label: "Venta y Alquiler";
        readonly icon: "🔄";
    };
};
declare const PROPERTY_AMENITIES: readonly [{
    readonly key: "parking";
    readonly label: "Estacionamiento";
    readonly category: "basic";
}, {
    readonly key: "security";
    readonly label: "Seguridad 24/7";
    readonly category: "basic";
}, {
    readonly key: "elevator";
    readonly label: "Ascensor";
    readonly category: "basic";
}, {
    readonly key: "generator";
    readonly label: "Planta Eléctrica";
    readonly category: "basic";
}, {
    readonly key: "water_tank";
    readonly label: "Cisterna";
    readonly category: "basic";
}, {
    readonly key: "pool";
    readonly label: "Piscina";
    readonly category: "recreation";
}, {
    readonly key: "gym";
    readonly label: "Gimnasio";
    readonly category: "recreation";
}, {
    readonly key: "playground";
    readonly label: "Área de Juegos";
    readonly category: "recreation";
}, {
    readonly key: "sports_court";
    readonly label: "Cancha Deportiva";
    readonly category: "recreation";
}, {
    readonly key: "bbq_area";
    readonly label: "Área de BBQ";
    readonly category: "recreation";
}, {
    readonly key: "balcony";
    readonly label: "Balcón";
    readonly category: "interior";
}, {
    readonly key: "terrace";
    readonly label: "Terraza";
    readonly category: "interior";
}, {
    readonly key: "walk_in_closet";
    readonly label: "Walk-in Closet";
    readonly category: "interior";
}, {
    readonly key: "laundry_room";
    readonly label: "Cuarto de Lavado";
    readonly category: "interior";
}, {
    readonly key: "maid_quarters";
    readonly label: "Cuarto de Servicio";
    readonly category: "interior";
}, {
    readonly key: "garden";
    readonly label: "Jardín";
    readonly category: "exterior";
}, {
    readonly key: "garage";
    readonly label: "Garaje";
    readonly category: "exterior";
}, {
    readonly key: "ocean_view";
    readonly label: "Vista al Mar";
    readonly category: "exterior";
}, {
    readonly key: "mountain_view";
    readonly label: "Vista a la Montaña";
    readonly category: "exterior";
}, {
    readonly key: "city_view";
    readonly label: "Vista a la Ciudad";
    readonly category: "exterior";
}];
declare const PAYMENT_METHODS: {
    readonly azul: {
        readonly name: "Azul";
        readonly logo: "/payment-logos/azul.png";
        readonly types: readonly ["credit", "debit", "ach"];
        readonly isLocal: true;
    };
    readonly visa: {
        readonly name: "Visa";
        readonly logo: "/payment-logos/visa.png";
        readonly types: readonly ["credit", "debit"];
        readonly isLocal: false;
    };
    readonly mastercard: {
        readonly name: "Mastercard";
        readonly logo: "/payment-logos/mastercard.png";
        readonly types: readonly ["credit", "debit"];
        readonly isLocal: false;
    };
    readonly bank_transfer: {
        readonly name: "Transferencia Bancaria";
        readonly logo: "/payment-logos/bank.png";
        readonly types: readonly ["transfer"];
        readonly isLocal: true;
    };
};
declare const DOMINICAN_BANKS: readonly ["Banco Popular Dominicano", "Banco de Reservas", "Banco BHD León", "Banco Scotiabank", "Banco Santa Cruz", "Banco López de Haro", "Banesco", "Banco Caribe", "Banco Promerica", "Banco Múltiple Vimenca"];
declare const DOMINICAN_REPUBLIC_BOUNDS: {
    readonly north: 19.9262;
    readonly south: 17.4701;
    readonly east: -68.3179;
    readonly west: -72.0074;
};
declare const MAJOR_CITIES_COORDINATES: {
    readonly 'Santo Domingo': {
        readonly lat: 18.4765;
        readonly lng: -69.9441;
    };
    readonly Santiago: {
        readonly lat: 19.4517;
        readonly lng: -70.697;
    };
    readonly 'La Vega': {
        readonly lat: 19.2226;
        readonly lng: -70.5296;
    };
    readonly 'San Crist\u00F3bal': {
        readonly lat: 18.4167;
        readonly lng: -70.1;
    };
    readonly 'Puerto Plata': {
        readonly lat: 19.7892;
        readonly lng: -70.6869;
    };
    readonly 'Punta Cana': {
        readonly lat: 18.5601;
        readonly lng: -68.3725;
    };
    readonly 'La Romana': {
        readonly lat: 18.4273;
        readonly lng: -68.9728;
    };
    readonly 'Boca Chica': {
        readonly lat: 18.45;
        readonly lng: -69.6;
    };
};
declare const FILE_LIMITS: {
    readonly MAX_IMAGE_SIZE: number;
    readonly MAX_VIDEO_SIZE: number;
    readonly MAX_DOCUMENT_SIZE: number;
    readonly MAX_IMAGES_PER_PROPERTY: 20;
    readonly MAX_VIDEOS_PER_PROPERTY: 5;
};
declare const ALLOWED_FILE_TYPES: {
    readonly IMAGES: readonly ["image/jpeg", "image/png", "image/webp", "image/heic"];
    readonly VIDEOS: readonly ["video/mp4", "video/quicktime", "video/mpeg"];
    readonly DOCUMENTS: readonly ["application/pdf", "image/jpeg", "image/png"];
};
declare const IMAGE_SIZES: {
    readonly THUMBNAIL: {
        readonly width: 300;
        readonly height: 225;
    };
    readonly MEDIUM: {
        readonly width: 800;
        readonly height: 600;
    };
    readonly LARGE: {
        readonly width: 1200;
        readonly height: 900;
    };
    readonly HERO: {
        readonly width: 1920;
        readonly height: 1080;
    };
};
declare const PRICE_RANGES_USD: readonly [{
    readonly min: 0;
    readonly max: 50000;
    readonly label: "Menos de $50K";
}, {
    readonly min: 50000;
    readonly max: 100000;
    readonly label: "$50K - $100K";
}, {
    readonly min: 100000;
    readonly max: 200000;
    readonly label: "$100K - $200K";
}, {
    readonly min: 200000;
    readonly max: 300000;
    readonly label: "$200K - $300K";
}, {
    readonly min: 300000;
    readonly max: 500000;
    readonly label: "$300K - $500K";
}, {
    readonly min: 500000;
    readonly max: 1000000;
    readonly label: "$500K - $1M";
}, {
    readonly min: 1000000;
    readonly max: null;
    readonly label: "Más de $1M";
}];
declare const AREA_RANGES_M2: readonly [{
    readonly min: 0;
    readonly max: 50;
    readonly label: "Menos de 50m²";
}, {
    readonly min: 50;
    readonly max: 100;
    readonly label: "50m² - 100m²";
}, {
    readonly min: 100;
    readonly max: 200;
    readonly label: "100m² - 200m²";
}, {
    readonly min: 200;
    readonly max: 300;
    readonly label: "200m² - 300m²";
}, {
    readonly min: 300;
    readonly max: 500;
    readonly label: "300m² - 500m²";
}, {
    readonly min: 500;
    readonly max: null;
    readonly label: "Más de 500m²";
}];
declare const BEDROOM_OPTIONS: readonly [{
    readonly value: 0;
    readonly label: "Estudio";
}, {
    readonly value: 1;
    readonly label: "1 habitación";
}, {
    readonly value: 2;
    readonly label: "2 habitaciones";
}, {
    readonly value: 3;
    readonly label: "3 habitaciones";
}, {
    readonly value: 4;
    readonly label: "4 habitaciones";
}, {
    readonly value: 5;
    readonly label: "5+ habitaciones";
}];
declare const API_ENDPOINTS: {
    readonly LOGIN: "/auth/login";
    readonly REGISTER: "/auth/register";
    readonly REFRESH: "/auth/refresh";
    readonly LOGOUT: "/auth/logout";
    readonly PROPERTIES: "/properties";
    readonly PROPERTY_SEARCH: "/properties/search";
    readonly PROPERTY_FAVORITES: "/properties/favorites";
    readonly PROFILE: "/users/profile";
    readonly VERIFY_IDENTITY: "/users/verify-identity";
    readonly UPLOAD_IMAGE: "/media/upload/image";
    readonly UPLOAD_VIDEO: "/media/upload/video";
    readonly UPLOAD_DOCUMENT: "/media/upload/document";
    readonly GEOCODE: "/location/geocode";
    readonly REVERSE_GEOCODE: "/location/reverse-geocode";
    readonly INQUIRIES: "/inquiries";
    readonly TOURS: "/tours";
};
declare const ERROR_CODES: {
    readonly VALIDATION_ERROR: "VALIDATION_ERROR";
    readonly UNAUTHORIZED: "UNAUTHORIZED";
    readonly FORBIDDEN: "FORBIDDEN";
    readonly NOT_FOUND: "NOT_FOUND";
    readonly CONFLICT: "CONFLICT";
    readonly RATE_LIMITED: "RATE_LIMITED";
    readonly INTERNAL_ERROR: "INTERNAL_ERROR";
    readonly FILE_TOO_LARGE: "FILE_TOO_LARGE";
    readonly INVALID_FILE_TYPE: "INVALID_FILE_TYPE";
    readonly GEOCODING_FAILED: "GEOCODING_FAILED";
    readonly CEDULA_INVALID: "CEDULA_INVALID";
    readonly PHONE_INVALID: "PHONE_INVALID";
};
declare const APP_CONFIG: {
    readonly NAME: "NiceHouse RD";
    readonly VERSION: "1.0.0";
    readonly DESCRIPTION: "Plataforma inmobiliaria líder en República Dominicana";
    readonly CONTACT_EMAIL: "contacto@nicehouse.do";
    readonly CONTACT_PHONE: "+1 (809) 555-0123";
    readonly SOCIAL_MEDIA: {
        readonly facebook: "https://facebook.com/nicehouserd";
        readonly instagram: "https://instagram.com/nicehouserd";
        readonly twitter: "https://twitter.com/nicehouserd";
        readonly youtube: "https://youtube.com/@nicehouserd";
    };
    readonly LEGAL: {
        readonly privacy_policy: "/legal/privacidad";
        readonly terms_of_service: "/legal/terminos";
        readonly cookies_policy: "/legal/cookies";
    };
};
declare const FEATURES: {
    readonly VIRTUAL_TOURS: true;
    readonly CHAT_SYSTEM: true;
    readonly PROPERTY_VERIFICATION: true;
    readonly BIOMETRIC_AUTH: true;
    readonly SOCIAL_LOGIN: true;
    readonly PUSH_NOTIFICATIONS: true;
    readonly DARK_MODE: true;
    readonly MULTI_LANGUAGE: false;
    readonly CRYPTO_PAYMENTS: false;
};

export { ALLOWED_FILE_TYPES, API_ENDPOINTS, APP_CONFIG, AREA_RANGES_M2, BEDROOM_OPTIONS, CEDULA_PATTERN, CEDULA_REGEX, DOMINICAN_BANKS, DOMINICAN_MUNICIPALITIES, DOMINICAN_REPUBLIC_BOUNDS, ERROR_CODES, FEATURES, FILE_LIMITS, IMAGE_SIZES, MAJOR_CITIES_COORDINATES, PAYMENT_METHODS, PHONE_PATTERN, PHONE_REGEX, POPULAR_SECTORS_PUNTA_CANA, POPULAR_SECTORS_SANTIAGO, POPULAR_SECTORS_SANTO_DOMINGO, PRICE_RANGES_USD, PROPERTY_AMENITIES, PROPERTY_TYPES, RNC_PATTERN, RNC_REGEX, TRANSACTION_TYPES };
