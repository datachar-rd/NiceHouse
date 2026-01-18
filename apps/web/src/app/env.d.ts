declare namespace NodeJS {
  interface ProcessEnv {
    // Next.js
    NEXT_PUBLIC_APP_URL: string
    NEXT_PUBLIC_API_URL: string

    // AWS Cognito
    NEXT_PUBLIC_COGNITO_USER_POOL_ID: string
    NEXT_PUBLIC_COGNITO_USER_POOL_CLIENT_ID: string
    NEXT_PUBLIC_COGNITO_IDENTITY_POOL_ID?: string
    NEXT_PUBLIC_COGNITO_DOMAIN: string

    // Mapbox
    NEXT_PUBLIC_MAPBOX_ACCESS_TOKEN: string

    // Analytics
    NEXT_PUBLIC_GOOGLE_ANALYTICS_ID?: string
    GOOGLE_SITE_VERIFICATION?: string
    YANDEX_VERIFICATION?: string

    // Development
    NODE_ENV: 'development' | 'production' | 'test'
  }
}

// Global type extensions
declare global {
  interface Window {
    gtag: any
  }
}
