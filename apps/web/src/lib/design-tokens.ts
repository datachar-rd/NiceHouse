/**
 * NiceHouse RD Design Tokens
 * Single source of truth for all design values
 *
 * This file centralizes design decisions to ensure consistency
 * across the entire frontend application.
 */

// ============================================
// SPACING SCALE
// ============================================

/**
 * Section vertical padding standards
 * Use these for consistent page section spacing
 */
export const sectionPadding = {
  /** 48px - compact sections, CTAs, footer */
  sm: 'py-12',
  /** 64px - standard content sections */
  md: 'py-16',
  /** 96px - hero sections, major features */
  lg: 'py-16 lg:py-24',
} as const

/**
 * Container horizontal padding
 * Mobile-first responsive padding
 */
export const containerPadding = {
  default: 'px-4',
  responsive: 'px-4 md:px-6 lg:px-8',
} as const

/**
 * Gap scale for flex/grid layouts
 */
export const gap = {
  xs: 'gap-2', // 8px
  sm: 'gap-4', // 16px
  md: 'gap-6', // 24px
  lg: 'gap-8', // 32px
  xl: 'gap-12', // 48px
} as const

// ============================================
// Z-INDEX SCALE
// ============================================

/**
 * Z-index scale for layering elements
 * Use these values instead of arbitrary z-* classes
 */
export const zIndex = {
  base: 0,
  dropdown: 10,
  sticky: 20,
  fixed: 30,
  overlay: 40,
  modal: 50,
  popover: 60,
  tooltip: 70,
  toast: 80,
  max: 99,
} as const

// ============================================
// TRANSITION TIMING
// ============================================

/**
 * Standard transition durations
 */
export const duration = {
  fast: 'duration-150',
  normal: 'duration-200',
  slow: 'duration-300',
  slower: 'duration-500',
} as const

/**
 * Easing functions
 */
export const easing = {
  default: 'ease-out',
  smooth: 'ease-[0.21,0.47,0.32,0.98]',
  bounce: 'ease-[0.68,-0.55,0.265,1.55]',
} as const

// ============================================
// SEMANTIC COLORS (Tailwind classes)
// ============================================

/**
 * Text color tokens - use instead of text-slate-*
 */
export const textColor = {
  /** Primary text - headings, important content */
  primary: 'text-foreground',
  /** Secondary text - descriptions, subtitles */
  secondary: 'text-muted-foreground',
  /** Tertiary text - captions, hints */
  tertiary: 'text-muted-foreground/70',
  /** Inverse text - on dark backgrounds */
  inverse: 'text-background',
  /** Brand accent text */
  accent: 'text-primary',
} as const

/**
 * Background color tokens - use instead of bg-slate-*
 */
export const bgColor = {
  /** Primary background */
  primary: 'bg-background',
  /** Secondary/muted background */
  secondary: 'bg-muted',
  /** Subtle background */
  subtle: 'bg-muted/50',
  /** Card/elevated surfaces */
  elevated: 'bg-card',
  /** Inverse background */
  inverse: 'bg-foreground',
} as const

/**
 * Border color tokens - use instead of border-slate-*
 */
export const borderColor = {
  default: 'border-border',
  subtle: 'border-border/50',
  strong: 'border-foreground/20',
} as const

// ============================================
// COMPONENT VARIANTS
// ============================================

/**
 * Badge size variants
 */
export const badgeSize = {
  sm: 'px-2 py-0.5 text-xs',
  default: 'px-2.5 py-0.5 text-xs',
  lg: 'px-3 py-1 text-sm',
} as const

/**
 * Icon button size variants
 */
export const iconButtonSize = {
  sm: 'h-8 w-8',
  default: 'h-9 w-9',
  lg: 'h-10 w-10',
} as const

/**
 * Card hover effect variants
 */
export const cardHover = {
  /** Subtle lift - for dense layouts */
  subtle: 'hover:-translate-y-0.5 hover:shadow-md',
  /** Normal lift - standard cards */
  normal: 'hover:-translate-y-1 hover:shadow-lg',
  /** Elevated lift - featured items */
  elevated: 'hover:-translate-y-2 hover:shadow-xl',
} as const

/**
 * Price display variants
 */
export const priceDisplay = {
  /** Large primary price */
  primary: 'text-2xl font-bold tracking-tight',
  /** Medium secondary price */
  secondary: 'text-lg font-semibold',
  /** Compact inline price */
  compact: 'text-base font-semibold',
} as const

// ============================================
// LAYOUT PATTERNS
// ============================================

/**
 * Standard container class
 */
export const container = 'container mx-auto px-4'

/**
 * Grid configurations for common layouts
 */
export const gridLayout = {
  /** Property card grid - 1-2-3 columns */
  properties: 'grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6',
  /** Stats grid - 1-2-4 columns */
  stats: 'grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-8',
  /** Feature grid - 1-2 columns */
  features: 'grid grid-cols-1 sm:grid-cols-2 gap-4',
  /** Specs grid - responsive 1-3 columns */
  specs: 'grid grid-cols-1 sm:grid-cols-3 gap-4',
} as const

// ============================================
// UTILITY CLASSES
// ============================================

/**
 * Glass morphism effect
 */
export const glassEffect =
  'bg-white/70 dark:bg-background/70 backdrop-blur-md border border-border/60'

/**
 * Glow effect for accent elements
 */
export const glowEffect = 'shadow-[0_0_20px_rgba(69,233,205,0.3)]'

/**
 * Standard card base styles
 */
export const cardBase = 'bg-card border border-border rounded-2xl'

/**
 * Interactive card with hover animation
 */
export const cardInteractive =
  'transition-all duration-300 hover:shadow-lg hover:-translate-y-1'

// ============================================
// COMPOUND UTILITIES
// ============================================

/**
 * Generate section wrapper classes
 */
export function sectionWrapper(
  size: keyof typeof sectionPadding = 'md'
): string {
  return `${sectionPadding[size]} ${containerPadding.default}`
}

/**
 * Generate full-width section with container
 */
export function section(size: keyof typeof sectionPadding = 'md'): string {
  return sectionPadding[size]
}
