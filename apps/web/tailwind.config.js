const { fontFamily } = require('tailwindcss/defaultTheme')

/** @type {import('tailwindcss').Config} */
const safeRequire = (name) => {
  try {
    return require(name)
  } catch {
    return null
  }
}

module.exports = {
  darkMode: ['class'],
  content: [
    './src/**/*.{js,ts,jsx,tsx,mdx}',
    '../../packages/ui/src/**/*.{js,ts,jsx,tsx}',
  ],
  theme: {
    container: {
      center: true,
      padding: '2rem',
      screens: {
        '2xl': '1400px',
      },
    },
    extend: {
      colors: {
        // Neo-Caribe Vibrante color palette
        primary: {
          DEFAULT: 'hsl(var(--primary))',
          foreground: 'hsl(var(--primary-foreground))',
          50: '#F0FDFA',   // Mint white
          100: '#CCFBF1',  // Pale turquoise
          200: '#99F6E4',  // Light turquoise
          300: '#5EEAD4',  // Bright turquoise
          400: '#2DD4BF',  // Teal turquoise
          500: '#14B8A6',  // Main Teal
          600: '#0D9488',  // Deep Teal
          700: '#0F766E',  // Dark Teal
          800: '#115E59',  // Darker Teal
          900: '#134E4A',  // Darkest Teal
          950: '#042F2E',  // Almost Black Teal
        },
        secondary: {
          DEFAULT: 'hsl(var(--secondary))',
          foreground: 'hsl(var(--secondary-foreground))',
          50: '#FFF7ED',   // Warm white
          100: '#FFEDD5',  // Pale orange
          200: '#FED7AA',  // Light orange
          300: '#FDBA74',  // Soft orange
          400: '#FB923C',  // Bright orange
          500: '#F97316',  // Orange - DEFAULT
          600: '#EA580C',  // Deep orange
          700: '#C2410C',  // Dark orange
          800: '#9A3412',  // Darker
          900: '#7C2D12',  // Very dark
          950: '#431407',  // Near black orange
        },
        // Neo-Caribe accent colors
        turquoise: {
          light: '#5EEAD4',
          DEFAULT: '#14B8A6',
          dark: '#0F766E',
          neon: '#45E9CD', // The Lineage Turquoise
        },
        coral: {
          light: '#FDBA74',
          DEFAULT: '#F97316',
          dark: '#C2410C',
        },
        // Legacy mappings
        ocean: {
          light: '#5EEAD4',
          DEFAULT: '#14B8A6',
          dark: '#0F766E',
          darker: '#115E59',
        },
        sky: {
          light: '#E0F2FE',
          DEFAULT: '#0EA5E9',
          dark: '#0284C7',
        },
        brand: {
          50: '#F0FDFA',
          100: '#CCFBF1',
          200: '#99F6E4',
          300: '#5EEAD4',
          400: '#2DD4BF',
          500: '#14B8A6',
          600: '#0D9488',
          700: '#0F766E',
          800: '#115E59',
          900: '#134E4A',
        },
        border: 'hsl(var(--border))',
        input: 'hsl(var(--input))',
        ring: 'hsl(var(--ring))',
        background: 'hsl(var(--background))',
        foreground: 'hsl(var(--foreground))',
        destructive: {
          DEFAULT: 'hsl(var(--destructive))',
          foreground: 'hsl(var(--destructive-foreground))',
        },
        muted: {
          DEFAULT: 'hsl(var(--muted))',
          foreground: 'hsl(var(--muted-foreground))',
        },
        accent: {
          DEFAULT: 'hsl(var(--accent))',
          foreground: 'hsl(var(--accent-foreground))',
        },
        popover: {
          DEFAULT: 'hsl(var(--popover))',
          foreground: 'hsl(var(--popover-foreground))',
        },
        card: {
          DEFAULT: 'hsl(var(--card))',
          foreground: 'hsl(var(--card-foreground))',
        },
      },
      borderRadius: {
        lg: 'var(--radius)',
        md: 'calc(var(--radius) - 2px)',
        sm: 'calc(var(--radius) - 4px)',
      },
      fontFamily: {
        // DM Sans for body text - clean, modern
        sans: ['var(--font-dm-sans)', 'DM Sans', ...fontFamily.sans],
        // Fraunces for display/headings - elegant, sophisticated
        display: ['var(--font-fraunces)', 'Fraunces', 'Georgia', 'serif'],
        heading: ['var(--font-fraunces)', 'Fraunces', 'Georgia', 'serif'],
      },
      fontSize: {
        xs: ['0.75rem', { lineHeight: '1rem' }],
        sm: ['0.875rem', { lineHeight: '1.25rem' }],
        base: ['1rem', { lineHeight: '1.5rem' }],
        lg: ['1.125rem', { lineHeight: '1.75rem' }],
        xl: ['1.25rem', { lineHeight: '1.75rem' }],
        '2xl': ['1.5rem', { lineHeight: '2rem' }],
        '3xl': ['1.875rem', { lineHeight: '2.25rem' }],
        '4xl': ['2.25rem', { lineHeight: '2.5rem' }],
        '5xl': ['3rem', { lineHeight: '1' }],
        '6xl': ['3.75rem', { lineHeight: '1' }],
      },
      spacing: {
        '18': '4.5rem',
        '88': '22rem',
      },
      // Design system z-index scale
      zIndex: {
        'dropdown': '10',
        'sticky': '20',
        'fixed': '30',
        'overlay': '40',
        'modal': '50',
        'popover': '60',
        'tooltip': '70',
        'toast': '80',
      },
      // Design system transition durations
      transitionDuration: {
        'fast': '150ms',
        'normal': '200ms',
        'slow': '300ms',
        'slower': '500ms',
      },
      keyframes: {
        'accordion-down': {
          from: { height: 0 },
          to: { height: 'var(--radix-accordion-content-height)' },
        },
        'accordion-up': {
          from: { height: 'var(--radix-accordion-content-height)' },
          to: { height: 0 },
        },
        'fade-in': {
          '0%': { opacity: '0', transform: 'translateY(10px)' },
          '100%': { opacity: '1', transform: 'translateY(0)' },
        },
        'slide-up': {
          '0%': { transform: 'translateY(100%)' },
          '100%': { transform: 'translateY(0)' },
        },
        'glow-pulse': {
          '0%, 100%': { boxShadow: '0 0 20px rgba(0, 171, 228, 0.3)' },
          '50%': { boxShadow: '0 0 40px rgba(0, 171, 228, 0.5)' },
        },
        'corner-glow-pulse': {
          '0%, 100%': { opacity: '0.4' },
          '50%': { opacity: '0.6' },
        },
        'float': {
          '0%, 100%': { transform: 'translateY(0)' },
          '50%': { transform: 'translateY(-10px)' },
        },
        'shimmer': {
          '0%': { backgroundPosition: '-200% 0' },
          '100%': { backgroundPosition: '200% 0' },
        },
        'scale-in': {
          '0%': { transform: 'scale(0.95)', opacity: '0' },
          '100%': { transform: 'scale(1)', opacity: '1' },
        },
        'slide-up-fade': {
          '0%': { transform: 'translateY(10px)', opacity: '0' },
          '100%': { transform: 'translateY(0)', opacity: '1' },
        },
        'gradient-shift': {
          '0%, 100%': { backgroundPosition: '0% 50%', transform: 'translateZ(0)' },
          '50%': { backgroundPosition: '100% 50%', transform: 'translateZ(0)' },
        },
        'subtle-bounce': {
          '0%, 100%': { transform: 'translateY(0)' },
          '50%': { transform: 'translateY(-4px)' },
        },
      },
      animation: {
        'accordion-down': 'accordion-down 0.3s ease-out',
        'accordion-up': 'accordion-up 0.3s ease-out',
        'fade-in': 'fade-in 0.5s ease-out',
        'slide-up': 'slide-up 0.4s ease-out',
        'glow-pulse': 'glow-pulse 2s ease-in-out infinite',
        'corner-glow-pulse': 'corner-glow-pulse 4s ease-in-out infinite',
        'float': 'float 3s ease-in-out infinite',
        'shimmer': 'shimmer 2s linear infinite',
        'scale-in': 'scale-in 0.3s ease-out',
        'slide-up-fade': 'slide-up-fade 0.4s ease-out',
        'gradient-shift': 'gradient-shift 3s ease infinite',
        'subtle-bounce': 'subtle-bounce 2s ease-in-out infinite',
      },
      backgroundImage: {
        // NEO-CARIBE GRADIENTS
        'gradient-brand': 'linear-gradient(135deg, #45E9CD 0%, #14B8A6 100%)',
        'gradient-brand-reverse': 'linear-gradient(135deg, #14B8A6 0%, #45E9CD 100%)',
        'gradient-dark': 'linear-gradient(135deg, #134E4A 0%, #042F2E 100%)',
        'gradient-glow': 'linear-gradient(135deg, rgba(69, 233, 205, 0.2) 0%, rgba(20, 184, 166, 0.1) 100%)',
        'gradient-neo': 'linear-gradient(135deg, #45E9CD 0%, #0EA5E9 100%)', // Turquoise to Sky
        'gradient-sunset': 'linear-gradient(135deg, #F97316 0%, #EC4899 100%)', // Orange to Pink
        // Radial gradient utility
        'gradient-radial': 'radial-gradient(var(--tw-gradient-stops))',
        // ALIASES
        'gradient-dominican': 'linear-gradient(135deg, #45E9CD 0%, #14B8A6 100%)',
        'gradient-caribbean': 'linear-gradient(135deg, #45E9CD 0%, #0EA5E9 100%)',
        'gradient-earth': 'linear-gradient(135deg, #14B8A6 0%, #0F766E 100%)',
      },
      boxShadow: {
        'warm-sm': '0 2px 8px rgba(0, 0, 0, 0.05)',
        'warm': '0 4px 12px rgba(0, 0, 0, 0.08)',
        'warm-md': '0 8px 24px rgba(0, 0, 0, 0.12)',
        'neo-sm': '0 2px 8px rgba(20, 184, 166, 0.15)',
        'neo': '0 8px 30px -4px rgba(20, 184, 166, 0.2)', // The "Pop" Shadow
        'neo-lg': '0 20px 50px -10px rgba(69, 233, 205, 0.3)',
        'neo-hover': '0 20px 40px -5px rgba(20, 184, 166, 0.3)',
        'glow': '0 0 20px rgba(69, 233, 205, 0.5)',
        'glow-lg': '0 0 40px rgba(69, 233, 205, 0.6)',
      },
    },
  },
  plugins: [
    require('tailwindcss-animate'),
    safeRequire('@tailwindcss/typography'),
    safeRequire('@tailwindcss/forms'),
    safeRequire('@tailwindcss/aspect-ratio'),
  ].filter(Boolean),
}
