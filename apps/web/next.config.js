/** @type {import('next').NextConfig} */
const nextConfig = {
  output: 'standalone',
  reactStrictMode: true,
  eslint: {
    ignoreDuringBuilds: true,
  },
  typescript: {
    ignoreBuildErrors: true,
  },
  transpilePackages: ['@nicehouse/ui', '@nicehouse/types', '@nicehouse/constants'],
  typedRoutes: true,
  // Allow accessing dev server from LAN IP without losing assets
  // Note: Future Next versions may require this; adding now for safety
  allowedDevOrigins: [
    'http://localhost:3000',
    'http://localhost:3001',
    'http://127.0.0.1:3000',
    'http://127.0.0.1:3001',
    // Add your LAN IP/port here if different
    'http://10.0.0.137:3001',
  ],
  
  experimental: {
    optimizePackageImports: ['lucide-react'],
    // Allow importing assets from outside this app folder (monorepo assets)
    externalDir: true,
  },

  images: {
    remotePatterns: [
      {
        protocol: 'https',
        hostname: '**.amazonaws.com',
        pathname: '/**',
      },
      {
        protocol: 'https',
        hostname: '**.nicehouse.do',
        pathname: '/**',
      },
      {
        protocol: 'https',
        hostname: 'images.unsplash.com',
        pathname: '/**',
      },
      {
        protocol: 'https',
        hostname: 'unsplash.com',
        pathname: '/**',
      },
    ],
    formats: ['image/webp', 'image/avif'],
    deviceSizes: [640, 750, 828, 1080, 1200, 1920, 2048, 3840],
    imageSizes: [16, 32, 48, 64, 96, 128, 256, 384],
  },

  env: {
    NEXT_PUBLIC_APP_VERSION: process.env.npm_package_version,
  },

  async headers() {
    return [
      {
        source: '/(.*)',
        headers: [
          {
            key: 'X-Frame-Options',
            value: 'DENY',
          },
          {
            key: 'X-Content-Type-Options',
            value: 'nosniff',
          },
          {
            key: 'Referrer-Policy',
            value: 'origin-when-cross-origin',
          },
        ],
      },
      {
        source: '/api/(.*)',
        headers: [
          {
            key: 'Cache-Control',
            value: 'no-store, no-cache, must-revalidate, proxy-revalidate',
          },
        ],
      },
    ]
  },

  async rewrites() {
    const apiBase = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1'
    // Derive base without '/api/v1' for non-versioned mounts if needed
    const apiRoot = apiBase.replace(/\/api\/v1$/, '')
    return [
      // Proxy all REST API calls under /api/v1/* to backend API
      {
        source: '/api/v1/:path*',
        destination: `${apiBase}/:path*`,
      },
      // Backward compatibility for components using /api/verification/*
      {
        source: '/api/verification/:path*',
        destination: `${apiBase}/verification/:path*`,
      },
      // Notifications module using relative /api/notifications/*
      {
        source: '/api/notifications/:path*',
        destination: `${apiBase}/notifications/:path*`,
      },
      // Properties relative path used in real-time layer
      {
        source: '/api/properties/:path*',
        destination: `${apiBase}/properties/:path*`,
      },
      // NOTE: /api/auth/* routes are handled by NextAuth in Next.js API routes
      // Do NOT proxy these to the backend - they must stay in Next.js
      // Optional websocket admin or other mounts (kept commented for now)
      // { source: '/ws/:path*', destination: `${apiRoot}/ws/:path*` },
    ]
  },

  async redirects() {
    return [
      {
        source: '/home',
        destination: '/',
        permanent: true,
      },
    ]
  },

  webpack: (config, { buildId, dev, isServer, defaultLoaders, webpack }) => {
    // Optimize bundle size
    config.resolve.alias = {
      ...config.resolve.alias,
      '@': require('path').resolve(__dirname, './src'),
      '@ui': require('path').resolve(__dirname, '../../packages/ui/src'),
      '@types': require('path').resolve(__dirname, '../../packages/types/src'),
      '@constants': require('path').resolve(__dirname, '../../packages/constants/src'),
    }

    return config
  },
}

module.exports = nextConfig
