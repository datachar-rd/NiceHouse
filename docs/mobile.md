# NiceHouse RD - Mobile App Complete Specification

**Version:** 1.0.0
**Platform:** Flutter 3.x
**Target:** iOS 13+ / Android 8.0+ (API 26+)
**Last Updated:** 2026-01-12

---

## 🔄 Recent Updates (2026-01-12)

**✅ CRITICAL CORRECTIONS MADE:**

1. **Color Palette Fixed:**
   - ❌ **Was using:** `Color(0xFF45E9CD)` as primary in light mode (WRONG!)
   - ✅ **Now using:** `Color(0xFF17B8A6)` for light mode, `Color(0xFF45E9CD)` ONLY for dark mode
   - Colors now exactly match `apps/web/src/app/globals.css` HSL values
   - Added clear documentation on when to use which colors

2. **Analytics Dashboard (Section 5.14):**
   - ✅ Documented actual implementation that already exists
   - Shows 4 key metrics: Total Properties, Total Views, Tour Requests, Conversion Rate
   - Includes top performing properties with ranking and conversion rates
   - Device breakdown (mobile/tablet/desktop)
   - 7-day trends bar chart
   - Marked as **FULLY IMPLEMENTED**

3. **Portfolio Screen (Section 5.15):**
   - ✅ Completely rewritten to match actual implementation
   - This is an **investment tracking screen**, NOT property management
   - Shows total portfolio value with ROI in collapsible SliverAppBar
   - Displays monthly cash flow, total properties, total equity
   - Lists properties with appreciation percentages
   - Marked as **FULLY IMPLEMENTED**

**📝 Note:** Both screens were already fully implemented in the codebase but were not accurately documented in the initial specification. This has been corrected.

---

## 📋 Table of Contents

1. [Project Overview](#project-overview)
2. [Design System (Neo-Caribe)](#design-system-neo-caribe)
3. [Assets to Generate](#assets-to-generate)
4. [Animations & Transitions](#animations--transitions)
5. [Screen-by-Screen Breakdown](#screen-by-screen-breakdown)
6. [Components Library](#components-library)
7. [State Management](#state-management)
8. [Navigation & Routing](#navigation--routing)
9. [API Integration](#api-integration)
10. [Local Storage](#local-storage)
11. [Push Notifications](#push-notifications)
12. [Performance & Optimization](#performance--optimization)

---

## 1. Project Overview

### Tech Stack

```yaml
Framework: Flutter 3.x (Dart SDK >=3.5.0 <4.0.0)
Architecture: Clean Architecture + MVVM
State Management: Riverpod 2.6.1 + Provider 6.1.2
Navigation: GoRouter 17.0.1
Networking: Dio 5.7.0 + Retrofit 4.4.1
Real-time: Socket.IO Client 3.1.3
Local Storage: Hive 2.2.3 + SharedPreferences 2.3.3
Maps: Flutter Map 8.2.2 (OpenStreetMap - NO incluir por ahora)
Image Loading: Cached Network Image 3.4.1
Animations: Lottie 3.2.1
Auth: AWS Amplify Flutter 2.7.0
Push Notifications: Firebase Cloud Messaging 16.1.0
Biometrics: Local Auth 3.0.0
```

### Design Philosophy

**Neo-Caribe Modern Real Estate App**
- Clean, premium, luxury feel
- Caribbean color palette with modern twist
- Smooth animations and micro-interactions
- Accessibility first (screen readers, high contrast)
- Offline-first with smart caching
- Dominican Republic specific features

---

## 2. Design System (Neo-Caribe)

### Color Palette

```dart
// Brand Colors - Light Mode (matching web globals.css)
// Light mode uses darker teal: hsl(171, 77%, 40%)
primaryColor: Color(0xFF17B8A6)         // Teal 500 (HSL: 171, 77%, 40%)
primaryColorLight: Color(0xFF2DD4BF)    // Teal 400 for hover states

// Brand Colors - Dark Mode (matching web globals.css)  
// Dark mode uses neon turquoise: hsl(168, 76%, 59%)
primaryColorDark: Color(0xFF45E9CD)     // Neon Turquoise (HSL: 168, 76%, 59%)

// Dominican Republic Official Colors
dominicanBlue: Color(0xFF1E40AF)
dominicanRed: Color(0xFFDC2626)
dominicanWhite: Color(0xFFFFFFFF)

// Secondary/Accent
secondaryColor: Color(0xFFDC2626)       // Dominican Red
accentGreen: Color(0xFF10B981)
accentOrange: Color(0xFFF59E0B)

// Status Colors
errorColor: Color(0xFFDC2626)           // Red
successColor: Color(0xFF10B981)         // Green
warningColor: Color(0xFFF59E0B)         // Amber

// Neutral Colors - Light Mode
backgroundColor: Color(0xFFF8FAFC)      // Cool White (Slate 50)
surfaceColor: Color(0xFFFFFFFF)         // Pure White
cardColor: Color(0xFFFFFFFF)

// Neutral Colors - Dark Mode
midnightBg: Color(0xFF0F172A)           // Deep Teal Black (Slate 950)
midnightSurface: Color(0xFF1E293B)      // Slate 800

// Text Colors (Light Mode)
textPrimary: Color(0xFF0F172A)          // Slate 950
textSecondary: Color(0xFF64748B)        // Slate 500
textTertiary: Color(0xFF94A3B8)         // Slate 400

// Text Colors (Dark Mode)
textPrimaryDark: Color(0xFFF8FAFC)      // Slate 50
textSecondaryDark: Color(0xFFCBD5E1)    // Slate 300
textTertiaryDark: Color(0xFF94A3B8)     // Slate 400

// Gradients (Light Mode)
gradientPrimary: LinearGradient(
  begin: Alignment.topLeft,
  end: Alignment.bottomRight,
  colors: [Color(0xFF17B8A6), Color(0xFF0D9488)], // Teal 500 → Teal 600
)

// Gradients (Dark Mode)
gradientPrimaryDark: LinearGradient(
  begin: Alignment.topLeft,
  end: Alignment.bottomRight,
  colors: [Color(0xFF45E9CD), Color(0xFF2DD4BF)], // Neon Turquoise → Teal 400
)

gradientCaribbean: LinearGradient(
  begin: Alignment.topLeft,
  end: Alignment.bottomRight,
  colors: [Color(0xFF17B8A6), Color(0xFF0EA5E9)], // Teal → Sky Blue (Chart 1 → Chart 2)
)

gradientCaribbeanDark: LinearGradient(
  begin: Alignment.topLeft,
  end: Alignment.bottomRight,
  colors: [Color(0xFF45E9CD), Color(0xFF38BDF8)], // Neon Turquoise → Sky 400
)

gradientSunset: LinearGradient(
  begin: Alignment.topLeft,
  end: Alignment.bottomRight,
  colors: [Color(0xFFF59E0B), Color(0xFFDC2626)],
)

// Chart Colors (from web globals.css)
chartColor1: Color(0xFF17B8A6)      // Teal (Primary)
chartColor2: Color(0xFF0EA5E9)      // Sky Blue
chartColor3: Color(0xFFF97316)      // Orange
chartColor4: Color(0xFFEC4899)      // Pink
chartColor5: Color(0xFFFBBF24)      // Yellow
```

**⚠️ CRITICAL: Color Usage Rules**

This color palette EXACTLY matches the web app's `globals.css` file:

1. **Light Mode (Default):**
   - Primary buttons, links, highlights: `Color(0xFF17B8A6)` (Teal 500)
   - This is converted from `hsl(171, 77%, 40%)` in web CSS
   - Background: `Color(0xFFF8FAFC)` (Cool White, Slate 50)
   - Text: `Color(0xFF0F172A)` (Slate 950)

2. **Dark Mode:**
   - Primary buttons, links, highlights: `Color(0xFF45E9CD)` (Neon Turquoise)
   - This is converted from `hsl(168, 76%, 59%)` in web CSS
   - Background: `Color(0xFF0F172A)` (Deep Teal Black, Slate 950)
   - Text: `Color(0xFFF8FAFC)` (Slate 50)

3. **Gradients:**
   - Use `gradientPrimary` for light mode AppBars, hero sections
   - Use `gradientPrimaryDark` for dark mode AppBars, hero sections
   - Caribbean and Sunset gradients are decorative, use sparingly

4. **Charts:**
   - Use `chartColor1-5` for data visualization
   - Order: Teal → Sky → Orange → Pink → Yellow

**DO NOT** use `Color(0xFF45E9CD)` in light mode - this is ONLY for dark mode!

### Typography

```dart
fontFamily: 'Inter' // System default (no custom fonts needed initially)

// Display Text (Headings) - Bold, Italic, Tight Letter Spacing
displayLarge: TextStyle(
  fontSize: 32,
  fontWeight: FontWeight.w900,      // Black
  letterSpacing: -1.2,
  fontStyle: FontStyle.italic,      // Italic for luxury feel
)

displayMedium: TextStyle(
  fontSize: 28,
  fontWeight: FontWeight.w900,
  letterSpacing: -1.0,
  fontStyle: FontStyle.italic,
)

displaySmall: TextStyle(
  fontSize: 24,
  fontWeight: FontWeight.w900,
  letterSpacing: -0.8,
  fontStyle: FontStyle.italic,
)

// Headline Text - Bold, No Italic
headlineLarge: TextStyle(
  fontSize: 22,
  fontWeight: FontWeight.w800,      // Extra Bold
  letterSpacing: -0.5,
)

headlineMedium: TextStyle(
  fontSize: 20,
  fontWeight: FontWeight.w800,
  letterSpacing: -0.4,
)

// Title Text
titleLarge: TextStyle(
  fontSize: 18,
  fontWeight: FontWeight.w700,      // Bold
)

titleMedium: TextStyle(
  fontSize: 16,
  fontWeight: FontWeight.w600,      // Semi Bold
)

// Body Text
bodyLarge: TextStyle(
  fontSize: 16,
  fontWeight: FontWeight.w400,      // Regular
  letterSpacing: 0.15,
)

bodyMedium: TextStyle(
  fontSize: 14,
  fontWeight: FontWeight.w400,
  letterSpacing: 0.25,
)

bodySmall: TextStyle(
  fontSize: 12,
  fontWeight: FontWeight.w400,
  letterSpacing: 0.4,
)

// Labels
labelLarge: TextStyle(
  fontSize: 14,
  fontWeight: FontWeight.w600,
  letterSpacing: 0.1,
)

labelMedium: TextStyle(
  fontSize: 12,
  fontWeight: FontWeight.w600,
  letterSpacing: 0.5,
)

labelSmall: TextStyle(
  fontSize: 11,
  fontWeight: FontWeight.w500,
  letterSpacing: 0.5,
)
```

### Spacing System

```dart
// Consistent spacing scale (8px base)
spacing_xs: 4.0
spacing_sm: 8.0
spacing_md: 12.0
spacing_lg: 16.0
spacing_xl: 20.0
spacing_2xl: 24.0
spacing_3xl: 32.0
spacing_4xl: 40.0
spacing_5xl: 48.0

// Border Radius
radius_sm: 8.0
radius_md: 12.0
radius_lg: 16.0
radius_xl: 20.0
radius_2xl: 24.0
radius_full: 9999.0
```

### Shadows

```dart
// Card Shadows - Neo-Caribe Style
shadowSm: BoxShadow(
  color: Colors.black.withOpacity(0.04),
  blurRadius: 10,
  offset: Offset(0, 4),
)

shadowMd: BoxShadow(
  color: Colors.black.withOpacity(0.06),
  blurRadius: 20,
  offset: Offset(0, 10),
)

shadowLg: BoxShadow(
  color: Colors.black.withOpacity(0.08),
  blurRadius: 30,
  offset: Offset(0, 15),
)

// Brand Shadow (Turquoise Glow)
shadowBrand: BoxShadow(
  color: Color(0xFF45E9CD).withOpacity(0.3),
  blurRadius: 20,
  offset: Offset(0, 8),
)
```

---

## 3. Assets to Generate

### 📐 Illustration Style Guide

**Style:** 3D Isometric Illustration with flat colors
**Color Palette:** Use brand colors (Neo Turquoise, Dominican Red, accents)
**Format:** SVG (vector) for scalability
**Size:** Minimum 1024x1024px export
**Background:** Transparent

### Required Assets

#### 1. Onboarding Illustrations

**`onboarding_welcome.svg`**
- **Scene:** 3D isometric house with palm trees and sun
- **Colors:** Primary turquoise house, orange sun, green palms
- **Elements:**
  - Modern Caribbean house (flat roof, large windows)
  - 2-3 palm trees
  - Sun with rays in background
  - Subtle shadow under house
- **Mood:** Welcoming, tropical, premium

**`onboarding_search.svg`**
- **Scene:** Giant magnifying glass over Dominican Republic map with location pins
- **Colors:** Turquoise magnifying glass, blue/green map, red pins
- **Elements:**
  - Large magnifying glass (3D rendered)
  - Simplified DR map silhouette
  - 4-5 location pins scattered
  - Small house icons near pins
- **Mood:** Discovery, exploration

**`onboarding_tours.svg`**
- **Scene:** Person wearing VR headset viewing virtual house
- **Colors:** Character in turquoise/blue tones, holographic house
- **Elements:**
  - Simplified person silhouette with VR headset
  - Semi-transparent 3D house floating in front
  - Sparkle/glow effects around house
  - Calendar icon in corner
- **Mood:** Innovation, technology, convenience

**`onboarding_verified.svg`**
- **Scene:** Shield with checkmark and floating document icons
- **Colors:** Green shield, turquoise checkmark, white documents
- **Elements:**
  - Large shield in center
  - Big checkmark on shield
  - 3-4 document/ID icons around shield
  - Subtle glow/rays from shield
- **Mood:** Security, trust, verification

#### 2. Empty State Illustrations

**`empty_favorites.svg`**
- **Scene:** Large heart outline with small house icon inside
- **Colors:** Light gray heart, turquoise house
- **Size:** 200x200px
- **Elements:** Minimalist, clean, simple

**`empty_search.svg`**
- **Scene:** Magnifying glass with "no results" icon
- **Colors:** Gray magnifying glass, red X or empty circle
- **Size:** 200x200px

**`empty_tours.svg`**
- **Scene:** Empty calendar with clock icon
- **Colors:** Light gray calendar, turquoise clock
- **Size:** 200x200px

**`empty_notifications.svg`**
- **Scene:** Bell icon with "0" badge
- **Colors:** Gray bell, light background
- **Size:** 200x200px

**`empty_portfolio.svg`**
- **Scene:** Folder with plus icon
- **Colors:** Light gray folder, turquoise plus
- **Size:** 200x200px

#### 3. Custom Icons (SVG)

**`property_verified_badge.svg`**
- Size: 48x48px
- Style: Shield with checkmark
- Colors: Green shield, white checkmark

**`featured_star.svg`**
- Size: 32x32px
- Style: Star with shine effect
- Colors: Gold/amber

**`chat_icon_custom.svg`**
- Size: 48x48px
- Style: Chat bubble with handshake inside
- Colors: Turquoise bubble, white handshake

**`tour_calendar_icon.svg`**
- Size: 48x48px
- Style: Calendar with location pin
- Colors: Turquoise calendar, red pin

#### 4. Lottie Animations (JSON)

**`loading_spinner.json`**
- Duration: 1.5s loop
- Style: Circular spinner with brand colors
- Colors: Turquoise → Blue gradient
- Size: 100x100px

**`success_checkmark.json`**
- Duration: 1s (no loop)
- Style: Checkmark drawing + scale + glow
- Colors: Green checkmark, turquoise glow
- Size: 120x120px

**`property_loading.json`**
- Duration: 2s loop
- Style: House building animation (bricks appearing)
- Colors: Turquoise house, white bricks
- Size: 150x150px

**`tour_scheduled.json`**
- Duration: 2s (no loop)
- Style: Confetti explosion with calendar check
- Colors: Multi-color confetti, green checkmark
- Size: 200x200px

**`favorite_heart.json`**
- Duration: 0.5s (no loop)
- Style: Heart fill animation with pulse
- Colors: Red heart
- Size: 60x60px

#### 5. Logo & Branding

**`logo.svg`** / **`logo.png`**
- **Full Logo:** "NiceHouse RD" with icon
- Sizes: @1x, @2x, @3x (72, 144, 216 px)
- Light version (for dark backgrounds)
- Dark version (for light backgrounds)

**`logo_icon.svg`** / **`logo_icon.png`**
- **Icon Only:** House icon without text
- Sizes: @1x, @2x, @3x (48, 96, 144 px)
- For app icon, splash screen, etc.

**`splash_logo.png`**
- Size: 512x512px
- Style: Icon with subtle glow effect
- Background: Transparent
- For splash screen

#### 6. Property Placeholder

**`property_placeholder.png`**
- Size: 1200x900px (4:3 aspect ratio)
- Style: Gradient mesh in brand colors
- Use when property has no images
- Subtle house silhouette watermark

#### 7. Avatar Placeholders

**`avatar_placeholder.svg`**
- Size: 200x200px
- Style: Circle with initials or user icon
- Colors: Light gray background, dark icon

---

## 4. Animations & Transitions

### Page Transitions

#### 1. **Shared Element Transition (Hero)**
```dart
// PropertyCard → PropertyDetailScreen
Hero(
  tag: 'property-image-${propertyId}',
  child: CachedNetworkImage(imageUrl: property.mainImage),
)
```
- **Duration:** 400ms
- **Curve:** `Curves.easeInOutCubicEmphasized`
- **Use for:** Property images, user avatars

#### 2. **Fade Through**
```dart
// Bottom Navigation transitions
PageTransitionsTheme(
  builders: {
    TargetPlatform.android: FadeThroughPageTransitionsBuilder(),
    TargetPlatform.iOS: CupertinoPageTransitionsBuilder(),
  },
)
```
- **Duration:** 300ms
- **Curve:** `Curves.easeInOut`
- **Use for:** Bottom nav tab switches

#### 3. **Slide Up (Modal)**
```dart
// Modals, Bottom Sheets
showModalBottomSheet(
  context: context,
  transitionAnimationController: AnimationController(
    duration: Duration(milliseconds: 300),
    vsync: this,
  ),
  builder: (context) => FilterBottomSheet(),
)
```
- **Duration:** 300ms
- **Curve:** `Curves.easeOut`
- **Use for:** Filters, options, confirmations

#### 4. **Scale + Fade (Dialog)**
```dart
// Alerts, Dialogs
showDialog(
  context: context,
  builder: (context) => ScaleTransition(
    scale: CurvedAnimation(
      parent: controller,
      curve: Curves.easeOutBack,
    ),
    child: AlertDialog(...),
  ),
)
```
- **Duration:** 250ms
- **Curve:** `Curves.easeOutBack`
- **Use for:** Alerts, confirmations

### Scroll Animations

#### 1. **Shrinking AppBar**
```dart
SliverAppBar(
  expandedHeight: 180,
  floating: false,
  pinned: true,
  stretch: true,
  flexibleSpace: FlexibleSpaceBar(
    stretchModes: [
      StretchMode.zoomBackground,
      StretchMode.blurBackground,
    ],
  ),
)
```

#### 2. **Staggered List Animation**
```dart
// PropertyCard list appearance
AnimationLimiter(
  child: ListView.builder(
    itemBuilder: (context, index) {
      return AnimationConfiguration.staggeredList(
        position: index,
        duration: const Duration(milliseconds: 375),
        child: SlideAnimation(
          verticalOffset: 50.0,
          child: FadeInAnimation(
            child: PropertyCard(...),
          ),
        ),
      );
    },
  ),
)
```
- **Stagger Delay:** 75ms per item
- **Total Duration:** 375ms
- **Curve:** `Curves.easeOut`

#### 3. **Parallax Effect**
```dart
// Property detail header image
Transform.translate(
  offset: Offset(0, scrollOffset * 0.5),
  child: Image(...),
)
```

### Micro-Interactions

#### 1. **Ripple Effect (Material)**
```dart
InkWell(
  onTap: () {},
  splashColor: primaryColor.withOpacity(0.3),
  highlightColor: primaryColor.withOpacity(0.1),
  borderRadius: BorderRadius.circular(16),
  child: Container(...),
)
```

#### 2. **Scale on Press**
```dart
// Favorite button
GestureDetector(
  onTapDown: (_) => setState(() => _scale = 0.9),
  onTapUp: (_) => setState(() => _scale = 1.0),
  child: AnimatedScale(
    scale: _scale,
    duration: Duration(milliseconds: 100),
    curve: Curves.easeInOut,
    child: Icon(Icons.favorite),
  ),
)
```

#### 3. **Shimmer Loading**
```dart
Shimmer.fromColors(
  baseColor: Colors.grey[300]!,
  highlightColor: Colors.grey[100]!,
  child: Container(
    width: double.infinity,
    height: 200,
    decoration: BoxDecoration(
      color: Colors.white,
      borderRadius: BorderRadius.circular(16),
    ),
  ),
)
```

#### 4. **Pull to Refresh**
```dart
RefreshIndicator(
  onRefresh: () async {
    await loadProperties();
  },
  color: primaryColor,
  child: ListView(...),
)
```

#### 5. **Swipe to Dismiss**
```dart
Dismissible(
  key: Key(notification.id),
  direction: DismissDirection.endToStart,
  background: Container(color: Colors.red),
  onDismissed: (direction) {
    deleteNotification(notification.id);
  },
  child: NotificationCard(...),
)
```

### Loading States

#### 1. **Skeleton Screens**
```dart
// Property Card Skeleton
Container(
  decoration: BoxDecoration(
    color: Colors.grey[300],
    borderRadius: BorderRadius.circular(24),
  ),
  child: Column(
    children: [
      // Image skeleton
      Container(height: 200, color: Colors.grey[400]),
      Padding(
        padding: EdgeInsets.all(16),
        child: Column(
          children: [
            // Title skeleton
            Container(height: 20, width: double.infinity, color: Colors.grey[400]),
            SizedBox(height: 8),
            // Subtitle skeleton
            Container(height: 16, width: 200, color: Colors.grey[400]),
          ],
        ),
      ),
    ],
  ),
)
```

#### 2. **Lottie Loading**
```dart
Lottie.asset(
  'assets/animations/property_loading.json',
  width: 150,
  height: 150,
  repeat: true,
)
```

---

## 5. Screen-by-Screen Breakdown

### 5.1 Splash Screen

**File:** `lib/presentation/screens/splash/splash_screen.dart`

**Purpose:** Brand introduction, initialization checks

**Duration:** 2-3 seconds

**Layout:**
```
┌─────────────────────┐
│                     │
│                     │
│    [LOGO + GLOW]    │ ← Animated logo with subtle glow
│                     │
│   "NiceHouse RD"    │ ← Fade in after logo
│                     │
│                     │
│   [Progress Bar]    │ ← Indeterminate progress (turquoise)
│                     │
└─────────────────────┘
```

**Background:**
- Light mode: White background
- Dark mode: `midnightBg` (0xFF0F172A)

**Animations:**
1. Logo scales from 0.8 to 1.0 (500ms, easeOut)
2. Logo subtle glow pulse (2s loop)
3. Text fades in after 300ms
4. Progress bar appears after 600ms

**Logic:**
```dart
@override
void initState() {
  super.initState();
  _initializeApp();
}

Future<void> _initializeApp() async {
  // Check authentication status
  await ref.read(authProvider.notifier).checkAuthStatus();

  // Check if first time (onboarding)
  final isFirstTime = await SharedPreferences.getInstance()
    .then((prefs) => prefs.getBool('isFirstTime') ?? true);

  await Future.delayed(Duration(seconds: 2));

  if (isFirstTime) {
    context.go(RouteConstants.onboarding);
  } else if (ref.read(authProvider).isAuthenticated) {
    context.go(RouteConstants.home);
  } else {
    context.go(RouteConstants.login);
  }
}
```

---

### 5.2 Onboarding Screens (4 Screens)

**Files:** `lib/presentation/screens/onboarding/onboarding_screen.dart`

**Navigation:** Swipeable PageView with dots indicator

#### Screen 1: Welcome

**Illustration:** `onboarding_welcome.svg`

**Layout:**
```
┌─────────────────────┐
│      [Skip]         │ ← Top right, link button
│                     │
│   [ILLUSTRATION]    │ ← 60% of screen height
│    Caribbean        │
│      House          │
│                     │
│  "Encuentra tu"     │ ← displayMedium, italic, bold
│  "hogar ideal en"   │
│  "República         │
│   Dominicana"       │
│                     │
│  "Miles de          │ ← bodyLarge, gray
│  propiedades        │
│  verificadas"       │
│                     │
│   [● ○ ○ ○]        │ ← Dots indicator
│   [Siguiente]       │ ← Primary button
└─────────────────────┘
```

#### Screen 2: Smart Search

**Illustration:** `onboarding_search.svg`

**Text:**
- **Title:** "Busca inteligentemente"
- **Subtitle:** "Filtra por ubicación, precio, habitaciones y mucho más. Encuentra exactamente lo que buscas."

**Features Listed:**
- 📍 Búsqueda por ubicación
- 💰 Rango de precios flexible
- 🏠 Filtros personalizados
- ⭐ Propiedades destacadas

#### Screen 3: Tours & Virtual Viewing

**Illustration:** `onboarding_tours.svg`

**Text:**
- **Title:** "Programa tu tour"
- **Subtitle:** "Tours presenciales o virtuales. Agenda en minutos y visita cuando quieras."

**Features Listed:**
- 📅 Agenda fácil y rápida
- 🏠 Tours presenciales
- 📱 Tours virtuales 360°
- ⏰ Confirmación inmediata

#### Screen 4: Secure & Verified

**Illustration:** `onboarding_verified.svg`

**Text:**
- **Title:** "100% Verificado y seguro"
- **Subtitle:** "Todas las propiedades y usuarios están verificados. Tu seguridad es nuestra prioridad."

**Features Listed:**
- ✅ Propiedades verificadas
- 🔒 Usuarios autenticados
- 📄 Documentos validados
- 🛡️ Transacciones seguras

**Last Screen Button:** "Comenzar" (larger, primary gradient button)

**Common Elements (All Screens):**
- Skip button (top right) → Goes to Login
- Dots indicator (bottom, above button)
- Swipe gesture enabled
- Auto-advance after 5s (optional, can disable)

---

### 5.3 Authentication Screens

#### 5.3.1 Login Screen

**File:** `lib/presentation/screens/auth/login_screen.dart`

**Layout:**
```
┌─────────────────────┐
│   [← Back]          │
│                     │
│   [LOGO]            │ ← Small logo, centered
│                     │
│  "Bienvenido de"    │ ← displaySmall, italic
│   "nuevo"           │
│                     │
│  [Email Input]      │ ← With email icon
│  [Password Input]   │ ← With lock icon, show/hide eye
│                     │
│  [ ] Recordarme     │ ← Checkbox
│  "¿Olvidaste tu     │ ← Link to forgot password
│   contraseña?"      │
│                     │
│  [Iniciar Sesión]   │ ← Primary button, gradient
│                     │
│  ──── o ────        │ ← Divider
│                     │
│  [Google Login]     │ ← White button with Google logo
│  [Apple Login]      │ ← Black button with Apple logo (iOS only)
│  [Facebook Login]   │ ← Blue button with FB logo
│                     │
│  "¿No tienes        │
│   cuenta?           │
│   Regístrate"       │ ← Link to register
│                     │
└─────────────────────┘
```

**Form Validation:**
- Email: Valid format required
- Password: Minimum 8 characters
- Show inline errors below fields (red text)
- Disable button until valid

**States:**
- Loading: Show spinner in button, disable form
- Error: Show SnackBar with error message
- Success: Navigate to home with fade transition

**Biometric Option:**
- If device supports and user enabled: Show fingerprint/face icon
- Tap to authenticate with biometrics
- Only after first successful login

#### 5.3.2 Register Screen

**File:** `lib/presentation/screens/auth/register_screen.dart`

**Layout:**
```
┌─────────────────────┐
│   [← Back]          │
│                     │
│  "Crea tu cuenta"   │ ← displaySmall, italic
│                     │
│  [Nombre]           │ ← With person icon
│  [Apellido]         │
│  [Email]            │ ← With email icon
│  [Teléfono]         │ ← With phone icon, format +1-809
│  [Contraseña]       │ ← With lock icon
│  [Confirmar Pass]   │ ← Match validation
│                     │
│  [Rol Selection]    │ ← Segmented control
│   • Usuario         │
│   • Agente          │
│                     │
│  [ ] Acepto los     │ ← Checkbox (required)
│  términos y         │
│  condiciones        │
│                     │
│  [Registrarse]      │ ← Primary button
│                     │
│  "¿Ya tienes        │
│   cuenta?           │
│   Inicia sesión"    │ ← Link to login
│                     │
└─────────────────────┘
```

**Form Validation:**
- Nombre/Apellido: Required, min 2 chars
- Email: Valid format, check if exists
- Teléfono: Dominican format (+1-809/829/849-XXX-XXXX)
- Contraseña: Min 8 chars, 1 uppercase, 1 number
- Confirmar: Must match password
- Términos: Must be checked

**Password Strength Indicator:**
- Weak: Red bar (< 8 chars)
- Medium: Yellow bar (8+ chars)
- Strong: Green bar (8+ chars + uppercase + number + special)

#### 5.3.3 Forgot Password Screen

**File:** `lib/presentation/screens/auth/forgot_password_screen.dart`

**Layout:**
```
┌─────────────────────┐
│   [← Back]          │
│                     │
│   [MAIL ICON]       │ ← Large mail illustration
│                     │
│  "¿Olvidaste tu"    │ ← displaySmall
│   "contraseña?"     │
│                     │
│  "No te preocupes,  │ ← bodyMedium, gray
│   te enviaremos"    │
│   "instrucciones"   │
│                     │
│  [Email Input]      │
│                     │
│  [Enviar]           │ ← Primary button
│                     │
│  "Volver a          │ ← Link back to login
│   iniciar sesión"   │
│                     │
└─────────────────────┘
```

**Flow:**
1. Enter email
2. Send reset email via AWS Cognito
3. Show success message: "Revisa tu correo"
4. Email contains link to reset password
5. Link opens web view with password reset form
6. After reset, redirect to login

---

### 5.4 Home Screen

**File:** `lib/presentation/screens/home/home_screen.dart`

**Purpose:** Main dashboard, property discovery

**Layout:**
```
┌─────────────────────┐
│ ┌─────────────────┐ │
│ │  GRADIENT BAR   │ │ ← Turquoise gradient AppBar
│ │  ¡Hola, Juan!   │ │   (expandedHeight: 180)
│ │  Tu hogar ideal │ │
│ │      [🔔]       │ │ ← Notification icon (top right)
│ └─────────────────┘ │
│                     │
│ ┌─────────────────┐ │ ← Glass search bar
│ │ 🔍 Buscar en RD │ │   (floating, -25 offset)
│ │             ⚙️  │ │   (readonly, tap → search screen)
│ └─────────────────┘ │
│                     │
│ "Acciones Rápidas"  │ ← Section header
│ ┌─────┐  ┌────────┐│
│ │ 🏠  │  │  🔑    ││ ← Action cards (2 columns)
│ │VENTA│  │ALQUILER││
│ └─────┘  └────────┘│
│                     │
│ "Destacadas" [>]    │ ← Section with "Ver todas"
│ ┌─────────────────┐ │
│ │ [PropertyCard]  │ │ ← Horizontal scroll
│ │ [PropertyCard]  │ │   (height: 320)
│ └─────────────────┘ │
│                     │
│ "Zonas Populares"   │
│ ┌───┐ ┌───┐ ┌───┐  │ ← Horizontal scroll
│ │PTA│ │SD │ │LT │  │   (120 height, gradient overlay)
│ │CNA│ │   │ │   │  │
│ └───┘ └───┘ └───┘  │
│                     │
│ "Recientes" [>]     │
│ ┌─────────────────┐ │
│ │ [PropertyCard]  │ │ ← Vertical list (5 items)
│ │ [PropertyCard]  │ │
│ │ [PropertyCard]  │ │
│ └─────────────────┘ │
│                     │
│ [Bottom Nav]        │ ← Bottom navigation bar
└─────────────────────┘
```

**SliverAppBar Details:**
- **Expanded Height:** 180px
- **Background:** `LinearGradient` (primaryColor → primaryColor.withOpacity(0.8))
- **Decoration:**
  - White circle blur (top-right, -50 offset, 200x200, opacity 0.1)
- **Title:**
  - "¡Hola, [FirstName]!" (white, 14px, w500)
  - "Tu hogar ideal" (white, 22px, displaySmall)
- **Actions:** Notification bell in glass container

**Search Bar:**
- **GlassContainer** with blur: 20, opacity: 0.8 (light) / 0.1 (dark)
- **Transform.translate** offset: Offset(0, -25)
- **ReadOnly TextField** → onTap: go to SearchScreen
- **Icons:** search (prefix), tune/filter (suffix)

**Action Cards:**
- **2 Cards** in Row (Expanded)
- **Colors:**
  - Venta: primaryColor background (opacity 0.05), border (opacity 0.1)
  - Alquiler: dominicanRed background (opacity 0.05), border (opacity 0.1)
- **Padding:** 20px all around
- **Icon:** 30px size
- **Title:** 18px, w900, colored

**Featured Properties:**
- **Horizontal ListView**
- **Card Width:** 280px
- **Spacing:** 20px right margin
- **Provider:** `featuredPropertiesProvider` (Riverpod)
- **Loading:** CircularProgressIndicator (center)
- **Empty:** "No hay propiedades destacadas"

**Popular Locations:**
- **Horizontal ListView**
- **Card Size:** 160x120
- **Spacing:** 12px right margin
- **Background:** Solid color placeholder (or future image)
- **Gradient Overlay:** Top transparent → Bottom black.withOpacity(0.7)
- **Text:** Location name (bold, white), "Explorar" (small, white70)

**Recent Properties:**
- **Vertical ListView** (shrinkWrap: true, physics: NeverScrollableScrollPhysics)
- **Provider:** `recentPropertiesProvider`
- **Limit:** 5 items (clamp)
- **Spacing:** 20px separator

**Bottom Navigation:** See section 5.15

---

### 5.5 Search Screen

**File:** `lib/presentation/screens/search/search_screen.dart`

**Purpose:** Advanced property search with filters

**Layout:**
```
┌─────────────────────┐
│ [← Back]   [Filter]│ ← AppBar
│                     │
│ ┌─────────────────┐ │
│ │ 🔍 Buscar...    │ │ ← Search bar (active, autofocus)
│ └─────────────────┘ │
│                     │
│ [Chips: Recent]     │ ← Recent searches (dismissible)
│  "Punta Cana"  ×    │
│  "2 hab, SD"   ×    │
│                     │
│ ┌─────────────────┐ │ ← Filter chips (tap to open bottom sheet)
│ │ Precio Tipo Hab │ │
│ └─────────────────┘ │
│                     │
│ "123 resultados"    │ ← Result count
│                     │
│ [Sort] [Grid/List]  │ ← Sort dropdown + view toggle
│                     │
│ ┌─────────────────┐ │
│ │ [PropertyCard]  │ │ ← Results list
│ │ [PropertyCard]  │ │
│ │ [PropertyCard]  │ │
│ └─────────────────┘ │
│                     │
└─────────────────────┘
```

**Search Bar:**
- **TextField** with search icon prefix
- **AutoFocus:** true when screen opens
- **OnChanged:** Debounced search (500ms)
- **Clear Button:** Shows when text not empty

**Recent Searches:**
- **Chips** from SharedPreferences
- **Max:** 5 recent searches
- **Dismissible:** Swipe to remove
- **OnTap:** Fill search bar with text

**Filter Chips (Horizontal Scroll):**
1. **Precio** → Shows "RD$50K - RD$2M" when active
2. **Tipo** → "Venta / Alquiler"
3. **Habitaciones** → "2+", "3+", "4+"
4. **Baños** → "1+", "2+", "3+"
5. **Área** → "50m² - 500m²"
6. **Ubicación** → "Santo Domingo, ..."

**Filter Bottom Sheet:**
```
┌─────────────────────┐
│  Filtros     [Reset]│ ← Header with reset button
│ ─────────────────── │
│                     │
│ Tipo de Propiedad   │
│ [ ] Venta           │ ← Checkboxes
│ [ ] Alquiler        │
│                     │
│ Rango de Precio     │
│ ├──────────────────┤│ ← RangeSlider
│ RD$50K    RD$2M     │
│                     │
│ Habitaciones        │
│ [1] [2] [3] [4+]    │ ← Segmented buttons
│                     │
│ Baños               │
│ [1] [2] [3+]        │
│                     │
│ Área (m²)           │
│ ├──────────────────┤│ ← RangeSlider
│ 50m²      500m²     │
│                     │
│ Características     │
│ [ ] Piscina         │
│ [ ] Parqueo         │
│ [ ] Amueblado       │
│ [ ] Aire Acondi...  │
│                     │
│ [Aplicar Filtros]   │ ← Primary button
└─────────────────────┘
```

**Sort Options (Dropdown):**
- Más recientes
- Precio: Menor a mayor
- Precio: Mayor a menor
- Más habitaciones
- Mayor área

**View Toggle:**
- Grid View (2 columns)
- List View (1 column, full width)
- Save preference to SharedPreferences

**Results:**
- **Provider:** `searchPropertiesProvider(query, filters)`
- **Pagination:** Load more on scroll
- **Empty State:** Show `empty_search.svg` with "No encontramos propiedades"
- **Loading:** Shimmer skeleton cards

---

### 5.6 Property Detail Screen

**File:** `lib/presentation/screens/properties/property_detail_screen.dart`

**Purpose:** Full property information, contact owner, schedule tour

**Layout:**
```
┌─────────────────────┐
│ [← Back] [❤️] [↗️] │ ← AppBar (transparent, floating)
│                     │
│ ┌─────────────────┐ │ ← Image Gallery (PageView)
│ │   [IMAGE 1/5]   │ │   (AspectRatio 16:9)
│ └─────────────────┘ │   (Dots indicator at bottom)
│                     │
│  RD$1.2M      /mes  │ ← Price (large, bold, turquoise)
│                     │
│  Casa moderna en    │ ← Title (titleLarge, bold)
│  Punta Cana         │
│                     │
│  📍 Bávaro, PC      │ ← Location (with icon)
│                     │
│ ┌─ ─ ─ ─ ─ ─ ─ ─ ─┐│ ← Info chips
│  🛏️ 3  🚿 2  📐 120m²│
│  💰 VENTA  ⭐ DEST  │
│ └─ ─ ─ ─ ─ ─ ─ ─ ─┘│
│                     │
│ "Descripción"       │ ← Section header
│ Lorem ipsum dolor   │ ← Expandable text (3 lines initially)
│ sit amet...         │   "Ver más" link
│                     │
│ "Características"   │
│ ✓ Piscina           │ ← Grid of features (2 columns)
│ ✓ Parqueo (2)       │
│ ✓ Amueblado         │
│ ✓ Aire Acondicionado│
│                     │
│ "Agente"            │ ← Agent card
│ ┌─────────────────┐ │
│ │ [Avatar] Juan P │ │
│ │ ⭐ 4.8 (23)     │ │ ← Rating + reviews
│ │ [Llamar] [Chat] │ │ ← Action buttons
│ └─────────────────┘ │
│                     │
│ "Ubicación"         │ ← Map section (NO INCLUIR POR AHORA)
│                     │
│ "Propiedades        │
│  similares"         │ ← Horizontal scroll
│ ┌─────────────────┐ │
│ │ [PropertyCard]  │ │
│ └─────────────────┘ │
│                     │
│ [Programar Tour]    │ ← Floating bottom button
│ [Contactar]         │   (gradient, large)
└─────────────────────┘
```

**AppBar:**
- **Transparent background** with blur
- **Floating:** true, **Pinned:** true
- **Actions:**
  - Favorite button (heart icon, filled if favorited)
  - Share button (opens share sheet)

**Image Gallery:**
- **PageView.builder** with cached images
- **Dots Indicator** (position indicator)
- **Zoom on tap** (full screen gallery)
- **Swipe gestures** enabled

**Info Chips:**
- **Wrap** with 8px spacing
- **Style:**
  - Icon + Text
  - Rounded background (color.withOpacity(0.1))
  - Border (color.withOpacity(0.2))

**Description:**
- **Expandable Text:** Show 3 lines initially
- **"Ver más"** link to expand
- **Markdown support** for formatting

**Features Grid:**
- **2 columns** (cross axis count: 2)
- **Checkmark icon** + Feature name
- **Highlighted** features in turquoise

**Agent Card:**
- **Row:** Avatar (left), Info (center), Actions (right)
- **Avatar:** 56x56 circle
- **Rating:** Stars + number + review count
- **Buttons:**
  - "Llamar" → Open dialer with agent phone
  - "Chat" → Navigate to ChatScreen

**Similar Properties:**
- **Horizontal ListView**
- **Card Width:** 240px
- **Provider:** `similarPropertiesProvider(propertyId)`

**Floating Bottom Buttons:**
- **Sticky** at bottom (even on scroll)
- **Two Buttons:**
  - "Programar Tour" (primary gradient)
  - "Contactar Propietario" (secondary outline)
- **Safe Area** padding

---

### 5.7 Favorites Screen

**File:** `lib/presentation/screens/favorites/favorites_screen.dart`

**Purpose:** Saved properties list

**Layout:**
```
┌─────────────────────┐
│  Favoritos          │ ← AppBar title
│                     │
│ [Todos] [Venta]     │ ← Filter tabs (segmented)
│ [Alquiler]          │
│                     │
│ "12 propiedades"    │ ← Count
│                     │
│ [Grid/List] [Sort]  │ ← View toggle + sort
│                     │
│ ┌─────────────────┐ │
│ │ [PropertyCard]  │ │ ← Grid or List view
│ │ [PropertyCard]  │ │
│ │ [PropertyCard]  │ │
│ └─────────────────┘ │
│                     │
└─────────────────────┘
```

**Filter Tabs:**
- Todos (default)
- Venta
- Alquiler
- **Animation:** Slide indicator under selected tab

**Empty State:**
- **Illustration:** `empty_favorites.svg`
- **Title:** "Aún no tienes favoritos"
- **Subtitle:** "Guarda propiedades que te gusten"
- **Button:** "Explorar Propiedades"

**Actions:**
- **Remove from favorites:** Swipe to dismiss
- **Share:** Long press card → share option

---

### 5.8 Profile Screen

**File:** `lib/presentation/screens/profile/profile_screen.dart`

**Purpose:** User settings, account management

**Layout:**
```
┌─────────────────────┐
│  Perfil             │ ← AppBar
│                     │
│ ┌─────────────────┐ │ ← Header card
│ │   [AVATAR 80]   │ │   (gradient background)
│ │   Juan Pérez    │ │
│ │   juan@mail.com │ │
│ │   [Editar]      │ │
│ └─────────────────┘ │
│                     │
│ Cuenta              │ ← Section divider
│ ┌─────────────────┐ │
│ │ 👤 Mi Perfil    │ │ ← List tiles
│ │ 🔔 Notificaciones│ │
│ │ 🔒 Privacidad   │ │
│ │ ✅ Verificación │ │ ← With badge if verified
│ └─────────────────┘ │
│                     │
│ Propiedades         │
│ ┌─────────────────┐ │
│ │ 🏠 Mis Propied. │ │ ← Only for agents
│ │ 📊 Analíticas   │ │
│ │ 📅 Mis Tours    │ │
│ │ 💬 Mensajes     │ │
│ └─────────────────┘ │
│                     │
│ Configuración       │
│ ┌─────────────────┐ │
│ │ 🌙 Modo Oscuro  │ │ ← Toggle switch
│ │ 🌐 Idioma (ES)  │ │
│ │ ❓ Ayuda        │ │
│ │ 📄 Términos     │ │
│ │ 🚪 Cerrar Sesión│ │ ← Red text
│ └─────────────────┘ │
│                     │
│ v1.0.0 (Build 1)    │ ← Version at bottom
└─────────────────────┘
```

**Header Card:**
- **Gradient Background:** `gradientCaribbean`
- **Avatar:** 80x80 circle with border
- **Name:** displaySmall, white
- **Email:** bodyMedium, white with 0.8 opacity
- **Edit Button:** Outlined, white

**List Tiles:**
- **Leading Icon:** 24x24, colored
- **Title:** titleMedium
- **Trailing:** Arrow icon (chevron right)
- **OnTap:** Navigate to respective screen
- **Divider** between items

**Verified Badge:**
- **Green checkmark** next to "Verificación"
- **If not verified:** "Pendiente" badge (yellow)

**Dark Mode Toggle:**
- **Switch** on trailing side
- **Persist:** SharedPreferences
- **Apply:** ThemeMode provider

**Logout:**
- **Red text** color
- **Confirmation Dialog:**
  - "¿Estás seguro?"
  - "Cancelar" / "Cerrar Sesión"

---

### 5.9 Tours Screen

**File:** `lib/presentation/screens/tours/user_tours_screen.dart`

**Purpose:** View and manage scheduled tours

**Layout:**
```
┌─────────────────────┐
│  Mis Tours          │ ← AppBar
│                     │
│ [Próximos] [Pasados]│ ← Tab selector
│                     │
│ "3 tours próximos"  │ ← Count
│                     │
│ ┌─────────────────┐ │ ← Tour Card
│ │ [Property Img]  │ │
│ │                 │ │
│ │ Casa en Punta...│ │
│ │ 📅 15 Ene, 2PM  │ │
│ │ 👤 Agent: Juan  │ │
│ │ 📍 Presencial   │ │
│ │                 │ │
│ │ [Reagendar]     │ │ ← Outlined button
│ │ [Cancelar]      │ │ ← Text button (red)
│ └─────────────────┘ │
│                     │
│ ┌─────────────────┐ │
│ │ [Next tour...]  │ │
│ └─────────────────┘ │
│                     │
└─────────────────────┘
```

**Tour Card:**
- **Image:** Property thumbnail (aspect ratio 16:9)
- **Title:** Property title (1 line, ellipsis)
- **Date/Time:** Large, bold
- **Agent:** Name + avatar (small)
- **Type:** Chip (Presencial / Virtual)
- **Status Badge:**
  - Pending: Yellow "Pendiente"
  - Confirmed: Green "Confirmado"
  - Completed: Gray "Completado"
  - Cancelled: Red "Cancelado"

**Actions:**
- **Reagendar:** Opens date/time picker
- **Cancelar:** Confirmation dialog
- **Ver Detalles:** Navigate to PropertyDetailScreen

**Empty State (Pasados):**
- **Illustration:** `empty_tours.svg`
- **Text:** "No has realizado tours aún"

---

### 5.10 Tour Request Screen

**File:** `lib/presentation/screens/tours/tour_request_screen.dart`

**Purpose:** Schedule a property tour

**Layout:**
```
┌─────────────────────┐
│ [← Back] Programar  │ ← AppBar
│         Tour        │
│                     │
│ ┌─────────────────┐ │ ← Property summary card
│ │ [Img] Casa en...│ │   (compact)
│ │ 📍 Punta Cana   │ │
│ └─────────────────┘ │
│                     │
│ Tipo de Tour        │ ← Section header
│ ┌─────────────────┐ │ ← Segmented control
│ │[Presencial][Virt]│ │
│ └─────────────────┘ │
│                     │
│ Fecha               │
│ ┌─────────────────┐ │ ← Date picker input
│ │ 📅 15 Ene 2026  │ │   (opens calendar)
│ └─────────────────┘ │
│                     │
│ Hora                │
│ ┌─────────────────┐ │ ← Time picker
│ │ 🕐 2:00 PM      │ │
│ └─────────────────┘ │
│                     │
│ Mensaje (opcional)  │
│ ┌─────────────────┐ │ ← TextField (multiline)
│ │ Escribe un      │ │
│ │ mensaje...      │ │
│ └─────────────────┘ │
│                     │
│ [Confirmar Tour]    │ ← Primary button
└─────────────────────┘
```

**Tour Type:**
- **Segmented Control** (2 options)
- **Presencial:** Default selected
- **Virtual:** Shows note "Recibirás link de videollamada"

**Date Picker:**
- **Min Date:** Today
- **Max Date:** +30 days
- **Disabled:** Sundays (configurable)
- **Material DatePicker** modal

**Time Picker:**
- **Available Hours:** 9 AM - 6 PM
- **30 min intervals:** 9:00, 9:30, 10:00, ...
- **Material TimePicker** modal

**Message Field:**
- **Optional:** Max 500 characters
- **Placeholder:** "Ej: Me interesa conocer el área, cuántos parqueos tiene, etc."
- **Max Lines:** 4

**Confirmation:**
- **On Submit:**
  1. Validate form
  2. Create tour request (POST /api/v1/tours)
  3. Show success animation (Lottie confetti)
  4. Navigate back with success message
- **Loading:** Disable button, show spinner

---

### 5.11 Chat Screen

**File:** `lib/presentation/screens/chat/chat_screen.dart`

**Purpose:** Direct messaging with property owners/agents

**Layout:**
```
┌─────────────────────┐
│ [← Back] [Avatar]   │ ← AppBar with agent info
│         Juan Pérez  │   (online status dot)
│                     │
│ ┌─────────────────┐ │ ← Messages ListView
│ │ [Their Message] │ │   (reverse: true, from bottom)
│ │                 │ │
│ │    [My Message] │ │
│ │                 │ │
│ │ [Their Message] │ │
│ │                 │ │
│ │    [My Message] │ │
│ │    [Typing...]  │ │ ← Typing indicator
│ └─────────────────┘ │
│                     │
│ ┌─────────────────┐ │ ← Message input
│ │ [+] [Text..]  [→]│ │
│ └─────────────────┘ │
└─────────────────────┘
```

**Message Bubbles:**

**Received (Left):**
- **Background:** `midnightSurface` (dark) / `backgroundColor` (light)
- **Text Color:** `textPrimary`
- **Alignment:** Left
- **Tail:** Bottom-left curve
- **Timestamp:** Below bubble (small, gray)

**Sent (Right):**
- **Background:** `primaryColor` (turquoise)
- **Text Color:** `midnightBg` (dark text on turquoise)
- **Alignment:** Right
- **Tail:** Bottom-right curve
- **Timestamp + Status:** Below bubble
  - ✓ Sent
  - ✓✓ Delivered
  - ✓✓ (blue) Read

**Typing Indicator:**
- **3 Dots** animating (bounce)
- **Text:** "[Name] está escribiendo..."
- **Color:** Gray

**Message Input Bar:**
- **TextField:** Multi-line (max 3 lines)
- **Plus Button:** Attach image/file (opens bottom sheet)
- **Send Button:** Only enabled when text not empty
- **Style:** Floating, rounded, with shadow

**Attach Options (Bottom Sheet):**
- 📷 Tomar Foto
- 🖼️ Galería
- 📄 Documento
- Cancelar

**Features:**
- **Real-time:** Socket.IO for instant messaging
- **Read Receipts:** Track message status
- **Scroll to Bottom:** Fab button when scrolled up
- **Load More:** Pagination on scroll up

---

### 5.12 Notifications Screen

**File:** `lib/presentation/screens/notifications/notification_history_screen.dart`

**Purpose:** View all notifications

**Layout:**
```
┌─────────────────────┐
│  Notificaciones     │ ← AppBar
│              [Mark All]│ ← Mark all as read
│                     │
│ [Todas] [No leídas] │ ← Filter tabs
│                     │
│ Hoy                 │ ← Date divider
│ ┌─────────────────┐ │
│ │ [●] [Icon] Title│ │ ← Notification item
│ │     Description │ │   (● = unread indicator)
│ │     2h ago      │ │
│ └─────────────────┘ │
│                     │
│ ┌─────────────────┐ │
│ │ [Icon] Title    │ │ ← Read notification (no dot)
│ │ Description     │ │
│ │ 5h ago          │ │
│ └─────────────────┘ │
│                     │
│ Ayer                │
│ ┌─────────────────┐ │
│ │ ...             │ │
│ └─────────────────┘ │
│                     │
└─────────────────────┘
```

**Notification Types & Icons:**
- **Tour Scheduled:** 📅 Calendar icon (green)
- **Tour Reminder:** ⏰ Clock icon (orange)
- **New Message:** 💬 Chat icon (blue)
- **Property Liked:** ❤️ Heart icon (red)
- **Price Change:** 💰 Dollar icon (turquoise)
- **New Property:** 🏠 House icon (turquoise)

**Notification Item:**
- **Swipe to Dismiss:** Delete notification
- **OnTap:** Navigate to relevant screen (property, chat, tour)
- **Long Press:** Show options (delete, mark read/unread)

**Grouping:**
- **Today:** Notifications from today
- **Ayer:** Yesterday
- **Esta Semana:** This week
- **Más Antiguas:** Older than a week

**Empty State:**
- **Illustration:** `empty_notifications.svg`
- **Text:** "No tienes notificaciones"

---

### 5.13 Verification Wizard Screen

**File:** `lib/presentation/screens/verification/verification_wizard_screen.dart`

**Purpose:** Identity & document verification flow

**Layout:**
```
┌─────────────────────┐
│ [← Back] Verificación│ ← AppBar
│                     │
│ [●──○──○──○]        │ ← Stepper indicator (4 steps)
│                     │
│ ┌─────────────────┐ │
│ │   [Content]     │ │ ← Step content changes
│ │                 │ │
│ └─────────────────┘ │
│                     │
│ [Siguiente]         │ ← Bottom button
└─────────────────────┘
```

**Step 1: Introduction**
- **Illustration:** `onboarding_verified.svg`
- **Title:** "Verificación de identidad"
- **Description:** "Necesitamos verificar tu identidad para garantizar la seguridad de todos."
- **Requirements:**
  - ✓ Cédula dominicana vigente
  - ✓ Buena iluminación
  - ✓ Cámara funcional
- **Button:** "Comenzar"

**Step 2: Cédula (Front)**
- **Title:** "Foto de tu cédula (frontal)"
- **Instructions:**
  - "Coloca tu cédula en un fondo oscuro"
  - "Asegúrate de que se vea claramente"
  - "No uses flash"
- **Camera View:** Full screen with overlay guide
- **Overlay:** Rectangle guide (cédula shape)
- **Buttons:**
  - "Tomar Foto" (center bottom)
  - "Galería" (top right, small)
- **After Capture:**
  - Show preview with retake option
  - OCR validation (extract number, name, etc.)

**Step 3: Cédula (Back)**
- **Same as Step 2** but for back of cédula

**Step 4: Selfie**
- **Title:** "Toma una selfie"
- **Instructions:**
  - "Mira directo a la cámara"
  - "Asegúrate de que tu rostro esté bien iluminado"
  - "No uses lentes de sol"
- **Camera View:** Front camera with face oval guide
- **Face Detection:** Real-time guide (face in oval)
- **Auto Capture:** Optional after face detected
- **Liveness Check:** "Sonríe" / "Guiña un ojo" (random)

**Step 5: Review & Submit**
- **Preview:** Show all 3 photos
- **Edit Option:** Retake any photo
- **Cédula Info:** Display extracted data
  - Nombre
  - Número de cédula
  - Fecha de nacimiento
- **Checkbox:** "Confirmo que la información es correcta"
- **Submit Button:** "Enviar para Revisión"

**Success:**
- **Animation:** Lottie success checkmark
- **Message:** "Verificación enviada"
- **Subtitle:** "Te notificaremos cuando sea revisada (24-48 horas)"
- **Button:** "Volver al inicio"

---

### 5.14 Analytics Dashboard (Agents)

**File:** `lib/presentation/screens/analytics/analytics_dashboard_screen.dart`

**Purpose:** Property performance metrics and analytics for agents

**⚠️ IMPLEMENTATION STATUS:** ✅ **FULLY IMPLEMENTED** - This screen already exists with complete functionality

**Current Implementation Details:**

**Layout:**
```
┌─────────────────────────┐
│  Analytics Dashboard    │ ← AppBar (no actions currently)
│                         │
│ "Key Metrics"           │ ← Section title
│ ┌─────────────────────┐ │
│ │ 🏠 Total Properties │ │ ← 2x2 Grid of metric cards
│ │      12             │ │
│ └─────────────────────┘ │
│ ┌─────────────────────┐ │
│ │ 👁️ Total Views      │ │
│ │      1,847          │ │
│ └─────────────────────┘ │
│ ┌─────────────────────┐ │
│ │ 📅 Tour Requests    │ │
│ │      23             │ │
│ └─────────────────────┘ │
│ ┌─────────────────────┐ │
│ │ 📊 Conversion Rate  │ │
│ │      12.5%          │ │
│ └─────────────────────┘ │
│                         │
│ "Top Performing"        │ ← Section title
│ ┌─────────────────────┐ │
│ │ #1 Casa Punta Cana  │ │ ← Property cards
│ │    856 views        │ │   with ranking
│ │    Conv: 18.2%      │ │
│ └─────────────────────┘ │
│ ┌─────────────────────┐ │
│ │ #2 Apto Santiago    │ │
│ │    734 views        │ │
│ │    Conv: 15.1%      │ │
│ └─────────────────────┘ │
│                         │
│ "Views by Device"       │ ← Section title
│ Mobile     65%  ████▓░  │ ← Progress bars
│ Tablet     10%  █░░░░░  │
│ Desktop    25%  ██▓░░░  │
│                         │
│ "Recent Trends"         │ ← Section title
│ ┌─────────────────────┐ │
│ │  [Bar Chart]        │ │ ← Simple 7-day bar chart
│ │    ▅▆▇█▇▆▅          │ │
│ │  L M M J V S D      │ │
│ └─────────────────────┘ │
└─────────────────────────┘
```

**Existing Components:**

**1. Key Metrics Grid (2x2):**
```dart
_buildMetricCard(
  icon: Icons.home,
  label: 'Total Properties',
  value: summary.totalProperties.toString(),
)

_buildMetricCard(
  icon: Icons.visibility,
  label: 'Total Views',
  value: summary.totalViews.toString(),
)

_buildMetricCard(
  icon: Icons.calendar_today,
  label: 'Tour Requests',
  value: summary.tourRequests.toString(),
)

_buildMetricCard(
  icon: Icons.trending_up,
  label: 'Conversion Rate',
  value: '${summary.conversionRate.toStringAsFixed(1)}%',
)
```

**2. Top Performing Properties:**
```dart
ListView.builder(
  itemCount: summary.topProperties.length,
  itemBuilder: (context, index) {
    return _buildPropertyPerformanceCard(
      property: summary.topProperties[index],
      rank: index + 1,
    );
  },
)

// Card shows:
- Rank badge (#1, #2, #3)
- Property image
- Property title and location
- View count
- Conversion rate percentage
```

**3. Views by Device Breakdown:**
```dart
_buildDeviceBreakdownSection(summary)

// Shows horizontal progress bars for:
- Mobile (with phone icon)
- Tablet (with tablet icon)  
- Desktop (with desktop icon)
// Each with percentage and visual bar
```

**4. Recent Trends Chart:**
```dart
_buildSimpleChart(summary.recentTrends)

// Simple bar chart showing last 7 days
// X-axis: Day names (L, M, M, J, V, S, D)
// Y-axis: View counts
// Bars: Teal color (chartColor1)
```

**Data Model:**
```dart
class DashboardSummary {
  final int totalProperties;
  final int totalViews;
  final int tourRequests;
  final double conversionRate;
  final List<PropertyPerformance> topProperties;
  final DeviceBreakdown deviceBreakdown;
  final List<TrendData> recentTrends;
}

class PropertyPerformance {
  final String id;
  final String title;
  final String imageUrl;
  final int views;
  final double conversionRate;
}

class DeviceBreakdown {
  final double mobilePercentage;
  final double tabletPercentage;
  final double desktopPercentage;
}

class TrendData {
  final String day;
  final int views;
}
```

**API Integration:**
```dart
// Endpoint: GET /api/v1/analytics/dashboard-summary
final summary = await analyticsRepository.getDashboardSummary();
```

**State Management:**
```dart
// Uses Riverpod AsyncNotifierProvider
final dashboardProvider = AsyncNotifierProvider<DashboardNotifier, DashboardSummary>(
  () => DashboardNotifier(),
);
```

**Styling Details:**
- Metric cards: White background, rounded corners, shadow elevation
- Ranking badges: Circular with gradient (gold #1, silver #2, bronze #3)
- Progress bars: chartColor1 (teal) with light gray background
- Chart bars: chartColor1 (teal) with rounded tops
- Loading state: Shimmer effect on all cards
- Error state: Retry button with error message

**Future Enhancements (NOT currently implemented):**
- [ ] Time period selector (7d/30d/90d)
- [ ] Export to PDF/Excel
- [ ] Interactive chart with tooltips
- [ ] Comparison with previous period
- [ ] Filter by property status
- [ ] Real-time updates via WebSocket

---

### 5.15 Portfolio Screen - Investment Tracker (Agents)

**File:** `lib/presentation/screens/portfolio/portfolio_screen.dart`

**Purpose:** Track investment portfolio value, ROI, and property appreciation for agents

**⚠️ IMPLEMENTATION STATUS:** ✅ **FULLY IMPLEMENTED** - This is an investment tracking screen, NOT a property management screen

**Current Implementation Details:**

**Layout:**
```
┌──────────────────────────┐
│                          │ ← SliverAppBar with gradient
│   TOTAL PORTFOLIO VALUE  │   (gradientPrimary)
│                          │
│      $2,450,000          │ ← Large display text
│                          │
│   [ ROI: +15.3% 📈 ]     │ ← Badge with ROI percentage
│                          │
└──────────────────────────┘
│                          │
│ "Key Metrics"            │ ← Sticky section header
│ ┌────────────────────┐   │
│ │ 💵 Monthly Cash    │   │ ← 3 metric cards
│ │    Flow            │   │
│ │    $8,450          │   │
│ └────────────────────┘   │
│ ┌────────────────────┐   │
│ │ 🏠 Total           │   │
│ │    Properties      │   │
│ │    12              │   │
│ └────────────────────┘   │
│ ┌────────────────────┐   │
│ │ 📊 Total Equity    │   │
│ │    $1,850,000      │   │
│ └────────────────────┘   │
│                          │
│ "Properties"             │ ← Section header
│ ┌────────────────────┐   │
│ │ [Property Image]   │   │ ← Property card
│ │ Casa Punta Cana    │   │
│ │ $450,000           │   │
│ │ ↗ +12.5% ($50,000) │   │ ← Appreciation
│ └────────────────────┘   │
│ ┌────────────────────┐   │
│ │ [Property Image]   │   │
│ │ Apto Santiago      │   │
│ │ $180,000           │   │
│ │ ↗ +8.2% ($13,680)  │   │
│ └────────────────────┘   │
│                          │
│ [More properties...]     │
│                          │
└──────────────────────────┘
```

**Existing Components:**

**1. Collapsible Header (SliverAppBar):**
```dart
SliverAppBar(
  expandedHeight: 200,
  floating: false,
  pinned: true,
  flexibleSpace: FlexibleSpaceBar(
    background: Container(
      decoration: BoxDecoration(
        gradient: AppTheme.gradientPrimary, // Light mode
      ),
      child: Column(
        mainAxisAlignment: MainAxisAlignment.center,
        children: [
          Text(
            'TOTAL PORTFOLIO VALUE',
            style: TextStyle(
              color: Colors.white,
              fontSize: 14,
              fontWeight: FontWeight.w600,
              letterSpacing: 1.2,
            ),
          ),
          SizedBox(height: 8),
          Text(
            NumberFormat.currency(symbol: '\$').format(totalValue),
            style: TextStyle(
              color: Colors.white,
              fontSize: 36,
              fontWeight: FontWeight.w900,
              letterSpacing: -1.0,
            ),
          ),
          SizedBox(height: 12),
          // ROI Badge
          Container(
            padding: EdgeInsets.symmetric(horizontal: 16, vertical: 8),
            decoration: BoxDecoration(
              color: Colors.white.withOpacity(0.2),
              borderRadius: BorderRadius.circular(20),
            ),
            child: Row(
              mainAxisSize: MainAxisSize.min,
              children: [
                Icon(Icons.trending_up, color: Colors.white, size: 20),
                SizedBox(width: 4),
                Text(
                  'ROI: ${portfolio.roiPercentage.toStringAsFixed(1)}%',
                  style: TextStyle(
                    color: Colors.white,
                    fontWeight: FontWeight.w700,
                  ),
                ),
              ],
            ),
          ),
        ],
      ),
    ),
  ),
)
```

**2. Key Metrics Cards (3 in row):**
```dart
Row(
  children: [
    Expanded(
      child: _buildMetricCard(
        icon: Icons.attach_money,
        label: 'Monthly Cash Flow',
        value: NumberFormat.currency(symbol: '\$')
            .format(portfolio.monthlyCashFlow),
        color: AppTheme.successColor,
      ),
    ),
    Expanded(
      child: _buildMetricCard(
        icon: Icons.home,
        label: 'Total Properties',
        value: portfolio.properties.length.toString(),
        color: AppTheme.primaryColor,
      ),
    ),
    Expanded(
      child: _buildMetricCard(
        icon: Icons.trending_up,
        label: 'Total Equity',
        value: NumberFormat.currency(symbol: '\$')
            .format(portfolio.totalEquity),
        color: AppTheme.chartColor4,
      ),
    ),
  ],
)
```

**3. Property List with Appreciation:**
```dart
ListView.builder(
  itemCount: portfolio.properties.length,
  itemBuilder: (context, index) {
    final property = portfolio.properties[index];
    return _PortfolioPropertyCard(property: property);
  },
)

// _PortfolioPropertyCard shows:
class _PortfolioPropertyCard extends StatelessWidget {
  final PortfolioProperty property;

  Widget build(BuildContext context) {
    return Card(
      child: ListTile(
        leading: ClipRRect(
          borderRadius: BorderRadius.circular(8),
          child: CachedNetworkImage(
            imageUrl: property.imageUrl,
            width: 80,
            height: 80,
            fit: BoxFit.cover,
          ),
        ),
        title: Text(
          property.title,
          style: TextStyle(fontWeight: FontWeight.w700),
        ),
        subtitle: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            SizedBox(height: 4),
            Text(
              NumberFormat.currency(symbol: '\$').format(property.currentValue),
              style: TextStyle(
                fontSize: 16,
                fontWeight: FontWeight.w600,
                color: AppTheme.primaryColor,
              ),
            ),
            SizedBox(height: 4),
            // Appreciation indicator
            Row(
              children: [
                Icon(
                  property.appreciation > 0 
                      ? Icons.trending_up 
                      : Icons.trending_down,
                  size: 16,
                  color: property.appreciation > 0 
                      ? AppTheme.successColor 
                      : AppTheme.errorColor,
                ),
                SizedBox(width: 4),
                Text(
                  '${property.appreciationPercentage.toStringAsFixed(1)}% '
                  '(${NumberFormat.currency(symbol: '\$').format(property.appreciation)})',
                  style: TextStyle(
                    color: property.appreciation > 0 
                        ? AppTheme.successColor 
                        : AppTheme.errorColor,
                    fontWeight: FontWeight.w600,
                  ),
                ),
              ],
            ),
          ],
        ),
        trailing: IconButton(
          icon: Icon(Icons.chevron_right),
          onPressed: () {
            // Navigate to property detail
            context.push('/properties/${property.id}');
          },
        ),
      ),
    );
  }
}
```

**Data Model:**
```dart
class Portfolio {
  final double totalValue;
  final double roiPercentage;
  final double monthlyCashFlow;
  final double totalEquity;
  final List<PortfolioProperty> properties;
}

class PortfolioProperty {
  final String id;
  final String title;
  final String imageUrl;
  final double purchasePrice;
  final double currentValue;
  final double appreciation; // Dollar amount
  final double appreciationPercentage; // Percentage
  final double monthlyIncome;
}
```

**API Integration:**
```dart
// Endpoint: GET /api/v1/portfolio/summary
final portfolio = await portfolioRepository.getPortfolioSummary();
```

**State Management:**
```dart
// Uses Riverpod AsyncNotifierProvider
final portfolioProvider = AsyncNotifierProvider<PortfolioNotifier, Portfolio>(
  () => PortfolioNotifier(),
);
```

**Styling Details:**
- SliverAppBar gradient: `gradientPrimary` (light mode) / `gradientPrimaryDark` (dark mode)
- ROI badge: Semi-transparent white overlay on gradient
- Metric cards: White background with colored icons
- Property cards: Standard Material Card with shadow
- Appreciation indicators: Green (↗) for positive, Red (↘) for negative
- Loading state: Shimmer effect on all cards
- Pull to refresh: RefreshIndicator at the top

**Scroll Behavior:**
- SliverAppBar collapses as user scrolls down
- "Key Metrics" header becomes sticky when reached
- Smooth scroll physics with overscroll glow

**Future Enhancements (NOT currently implemented):**
- [ ] Filter properties by appreciation/cash flow
- [ ] Sort properties by value/ROI
- [ ] Detailed property performance view
- [ ] Historical value chart per property
- [ ] Export portfolio report
- [ ] Add new property to portfolio
- [ ] Edit property purchase details

**⚠️ IMPORTANT NOTE:**
This is **NOT** a property management screen for editing listings. For managing agent listings (edit, delete, publish), there should be a separate "My Properties" or "Listings Management" screen that is **NOT currently implemented**.

---

### 5.16 Bottom Navigation Bar

**File:** `lib/presentation/widgets/bottom_navigation_wrapper.dart`

**Purpose:** Main app navigation

**Layout:**
```
┌─────────────────────┐
│                     │
│     [CONTENT]       │
│                     │
├─────────────────────┤
│ [🏠] [🔍] [❤️] [👤]│ ← Bottom Navigation Bar
│ Inicio Buscar Favs  │
│               Perfil│
└─────────────────────┘
```

**Items (4 Total):**

1. **Inicio (Home)**
   - Icon: `home_rounded` / `home_outlined`
   - Route: `/home`
   - Active: Turquoise background + fill icon

2. **Buscar (Search)**
   - Icon: `search_rounded`
   - Route: `/search`

3. **Favoritos (Favorites)**
   - Icon: `favorite_rounded` / `favorite_outline`
   - Route: `/favorites`
   - Badge: Count of favorites (if > 0)

4. **Perfil (Profile)**
   - Icon: `person_rounded` / `person_outline`
   - Route: `/profile`

**Style:**
- **Background:** White with shadow (light) / midnightSurface (dark)
- **Shadow:** Subtle top shadow
- **Height:** 64px + SafeArea bottom
- **Item Padding:** 12px horizontal, 8px vertical

**Active Indicator:**
- **Background:** `primaryColor.withOpacity(0.1)`
- **Border Radius:** 12px
- **Icon Color:** `primaryColor`
- **Label Color:** `primaryColor`
- **Label Font:** labelSmall, w600

**Inactive:**
- **Icon Color:** `textTertiary`
- **Label Color:** `textTertiary`
- **Label Font:** labelSmall, w400

**Animation:**
- **Duration:** 200ms
- **Curve:** easeInOut
- **Transition:** Scale + color change

**Badge (Favorites):**
- **Position:** Top-right of icon
- **Background:** Red circle
- **Text:** White number
- **Size:** 16x16 minimum

---

## 6. Components Library

### 6.1 PropertyCard

**File:** `lib/presentation/widgets/property_card.dart`

**Purpose:** Reusable property display card

**Props:**
```dart
property: Map<String, dynamic>  // Property data
onTap: Function(property)       // Tap callback
showFavoriteButton: bool        // Show/hide favorite (default: true)
```

**Layout:**
```
┌─────────────────┐
│  [IMAGE]        │ ← AspectRatio 4:3
│  [VENTA] [⭐]   │   (Badges overlaid)
│  [❤️]           │   (Favorite button top-right)
└─────────────────┘
│ RD$1.2M    /mes │ ← Price
│ Casa moderna... │ ← Title (1 line)
│ 📍 Punta Cana   │ ← Location
│ 🛏️ 3 🚿 2 📐 120│ ← Features
└─────────────────┘
```

**Features:**
- **Cached Image:** CachedNetworkImage with placeholder
- **Gradient Overlay:** On image (for badge contrast)
- **Glass Badges:** Frosted glass effect
- **Favorite Button:** GlassContainer with heart icon
- **Hover Effect:** Scale up slightly on press (mobile)
- **Shadow:** Neo-Caribe shadow on card

---

### 6.2 GlassContainer

**File:** `lib/core/widgets/glass_container.dart`

**Purpose:** Frosted glass background effect

**Props:**
```dart
child: Widget                   // Content
blur: double                    // Blur amount (default: 10)
opacity: double                 // Background opacity (default: 0.2)
borderRadius: double            // Border radius (default: 16)
border: Border?                 // Optional border
color: Color?                   // Optional background color override
```

**Implementation:**
```dart
ClipRRect(
  borderRadius: BorderRadius.circular(borderRadius),
  child: BackdropFilter(
    filter: ImageFilter.blur(sigmaX: blur, sigmaY: blur),
    child: Container(
      decoration: BoxDecoration(
        color: color ?? Colors.white.withOpacity(opacity),
        borderRadius: BorderRadius.circular(borderRadius),
        border: border,
      ),
      child: child,
    ),
  ),
)
```

---

### 6.3 CustomTextField

**File:** `lib/presentation/widgets/custom_text_field.dart`

**Purpose:** Styled text input with validation

**Props:**
```dart
controller: TextEditingController
label: String
hint: String?
prefixIcon: IconData?
suffixIcon: Widget?
obscureText: bool               // For passwords
validator: String? Function(String?)
keyboardType: TextInputType
maxLines: int                   // Default: 1
enabled: bool                   // Default: true
```

**Style:**
- **Height:** 56px
- **Border Radius:** 16px
- **Border:** 2px solid border color
- **Background:** `backgroundColor` (light) / `midnightSurface` (dark)
- **Focus:** Border changes to `primaryColor`, shadow glow
- **Error:** Border changes to `errorColor`

---

### 6.4 LoadingOverlay

**File:** `lib/presentation/widgets/loading_overlay.dart`

**Purpose:** Full-screen loading with blur backdrop

**Props:**
```dart
isLoading: bool
message: String?                // Optional loading text
child: Widget
```

**Implementation:**
```dart
Stack(
  children: [
    child,
    if (isLoading)
      BackdropFilter(
        filter: ImageFilter.blur(sigmaX: 5, sigmaY: 5),
        child: Container(
          color: Colors.black.withOpacity(0.3),
          child: Center(
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                Lottie.asset('assets/animations/loading_spinner.json'),
                if (message != null)
                  Text(message, style: TextStyle(color: Colors.white)),
              ],
            ),
          ),
        ),
      ),
  ],
)
```

---

## 7. State Management

### Riverpod Providers

**Auth Provider:**
```dart
// lib/presentation/providers/auth_provider.dart
final authProvider = StateNotifierProvider<AuthNotifier, AuthState>((ref) {
  return AuthNotifier();
});

class AuthState {
  final bool isAuthenticated;
  final bool isFirstTime;
  final User? user;
  final bool loading;
  final String? error;
}
```

**Properties Provider:**
```dart
// lib/presentation/providers/properties_provider.dart
final featuredPropertiesProvider = FutureProvider<List<Property>>((ref) async {
  final repo = ref.read(propertiesRepositoryProvider);
  return repo.getFeaturedProperties();
});

final recentPropertiesProvider = FutureProvider<List<Property>>((ref) async {
  final repo = ref.read(propertiesRepositoryProvider);
  return repo.getRecentProperties(limit: 5);
});

final searchPropertiesProvider = FutureProvider.family<List<Property>, SearchQuery>(
  (ref, query) async {
    final repo = ref.read(propertiesRepositoryProvider);
    return repo.searchProperties(query);
  },
);
```

**Favorites Provider:**
```dart
// lib/presentation/providers/favorites_provider.dart
final favoritesProvider = StateNotifierProvider<FavoritesNotifier, FavoritesState>((ref) {
  return FavoritesNotifier();
});

class FavoritesState {
  final Set<String> ids;     // Property IDs
  final bool loading;
}

// Methods:
void toggle(String propertyId);
void add(String propertyId);
void remove(String propertyId);
Future<void> sync();         // Sync with backend
```

---

## 8. Navigation & Routing

**GoRouter Configuration:**

```dart
// lib/app/router.dart
final routerProvider = Provider<GoRouter>((ref) {
  final authState = ref.watch(authProvider);

  return GoRouter(
    initialLocation: RouteConstants.splash,

    redirect: (context, state) {
      final isAuthenticated = authState.isAuthenticated;
      final isOnboarding = authState.isFirstTime;
      final currentPath = state.matchedLocation;

      // Logic detailed in section 5
    },

    routes: [
      // Splash
      GoRoute(path: '/splash', builder: (context, state) => SplashScreen()),

      // Onboarding
      GoRoute(path: '/onboarding', builder: (context, state) => OnboardingScreen()),

      // Auth
      GoRoute(path: '/login', builder: (context, state) => LoginScreen()),
      GoRoute(path: '/register', builder: (context, state) => RegisterScreen()),

      // Main Shell (with bottom nav)
      ShellRoute(
        builder: (context, state, child) => BottomNavigationWrapper(child: child),
        routes: [
          GoRoute(path: '/home', pageBuilder: (context, state) =>
            NoTransitionPage(child: HomeScreen())),
          GoRoute(path: '/search', pageBuilder: (context, state) =>
            NoTransitionPage(child: SearchScreen())),
          GoRoute(path: '/favorites', pageBuilder: (context, state) =>
            NoTransitionPage(child: FavoritesScreen())),
          GoRoute(path: '/profile', pageBuilder: (context, state) =>
            NoTransitionPage(child: ProfileScreen())),
        ],
      ),

      // Property Detail (full screen, no bottom nav)
      GoRoute(
        path: '/properties/:id',
        builder: (context, state) {
          final propertyId = state.pathParameters['id']!;
          return PropertyDetailScreen(propertyId: propertyId);
        },
      ),

      // ... other routes
    ],
  );
});
```

---

## 9. API Integration

**Base Configuration:**

```dart
// lib/data/services/api_service.dart
@RestApi(baseUrl: "https://api.nicehouse.do/api/v1/")
abstract class ApiService {
  factory ApiService(Dio dio) = _ApiService;

  // Properties
  @GET("/properties")
  Future<List<Property>> getProperties(@Queries() Map<String, dynamic> queries);

  @GET("/properties/featured")
  Future<List<Property>> getFeaturedProperties();

  @GET("/properties/{id}")
  Future<Property> getPropertyById(@Path("id") String id);

  // Tours
  @POST("/tours")
  Future<Tour> createTourRequest(@Body() TourRequest request);

  @GET("/tours/user/{userId}")
  Future<List<Tour>> getUserTours(@Path("userId") String userId);

  // Chat
  @GET("/chat/conversations")
  Future<List<Conversation>> getConversations();

  @GET("/chat/messages/{conversationId}")
  Future<List<Message>> getMessages(@Path("conversationId") String id);

  @POST("/chat/messages")
  Future<Message> sendMessage(@Body() MessageRequest request);

  // Favorites
  @POST("/favorites")
  Future<void> addFavorite(@Body() FavoriteRequest request);

  @DELETE("/favorites/{propertyId}")
  Future<void> removeFavorite(@Path("propertyId") String id);

  // Analytics
  @GET("/analytics/dashboard")
  Future<DashboardSummary> getDashboardSummary();
}
```

**Dio Configuration:**

```dart
// lib/data/services/api_client.dart
final dioProvider = Provider<Dio>((ref) {
  final dio = Dio(BaseOptions(
    baseUrl: AppConfig.apiBaseUrl,
    connectTimeout: Duration(seconds: 30),
    receiveTimeout: Duration(seconds: 30),
    headers: {
      'Content-Type': 'application/json',
      'Accept': 'application/json',
    },
  ));

  // Interceptors
  dio.interceptors.add(AuthInterceptor(ref));
  dio.interceptors.add(LoggingInterceptor());
  dio.interceptors.add(ErrorInterceptor());

  return dio;
});
```

---

## 10. Local Storage

**Hive Configuration:**

```dart
// lib/data/local/hive_service.dart
class HiveService {
  static Future<void> initialize() async {
    await Hive.initFlutter();

    // Register adapters
    Hive.registerAdapter(UserAdapter());
    Hive.registerAdapter(PropertyAdapter());
    Hive.registerAdapter(TourAdapter());
    Hive.registerAdapter(NotificationAdapter());

    // Open boxes
    await Hive.openBox<User>('users');
    await Hive.openBox<Property>('properties');
    await Hive.openBox<Tour>('tours');
    await Hive.openBox<String>('favorites');
    await Hive.openBox<Map>('cache');
  }

  static Box<User> get usersBox => Hive.box<User>('users');
  static Box<Property> get propertiesBox => Hive.box<Property>('properties');
  static Box<Tour> get toursBox => Hive.box<Tour>('tours');
  static Box<String> get favoritesBox => Hive.box<String>('favorites');
  static Box<Map> get cacheBox => Hive.box<Map>('cache');
}
```

**Cached Data:**
- User profile (offline access)
- Favorites (sync on reconnect)
- Recent searches
- Property details (last viewed)
- Tours (upcoming)

---

## 11. Push Notifications

**Firebase Configuration:**

```dart
// lib/data/services/notification_service.dart
class NotificationService {
  static FirebaseMessaging messaging = FirebaseMessaging.instance;

  static Future<void> initialize() async {
    // Request permission
    await messaging.requestPermission(
      alert: true,
      badge: true,
      sound: true,
    );

    // Get FCM token
    final token = await messaging.getToken();
    print('FCM Token: $token');
    // Send token to backend

    // Handle foreground messages
    FirebaseMessaging.onMessage.listen((RemoteMessage message) {
      _showLocalNotification(message);
    });

    // Handle background messages
    FirebaseMessaging.onBackgroundMessage(_firebaseMessagingBackgroundHandler);

    // Handle notification tap
    FirebaseMessaging.onMessageOpenedApp.listen((RemoteMessage message) {
      _handleNotificationTap(message);
    });
  }

  static void _showLocalNotification(RemoteMessage message) {
    // Use flutter_local_notifications
  }

  static void _handleNotificationTap(RemoteMessage message) {
    // Navigate based on notification type
  }
}
```

**Notification Types:**
- New message (chat)
- Tour reminder (1 day before, 1 hour before)
- Tour confirmation
- Property price change
- New property matching saved search
- Verification status update

---

## 12. Performance & Optimization

### Image Optimization

```dart
// Use CachedNetworkImage everywhere
CachedNetworkImage(
  imageUrl: property.imageUrl,
  placeholder: (context, url) => Shimmer.fromColors(...),
  errorWidget: (context, url, error) => Icon(Icons.error),
  memCacheWidth: 800,  // Resize for memory efficiency
  maxWidthDiskCache: 1000,
)
```

### List Performance

```dart
// Use ListView.builder (not ListView)
ListView.builder(
  itemCount: items.length,
  itemBuilder: (context, index) => PropertyCard(property: items[index]),
)

// For static lists, use ListView.separated
ListView.separated(
  itemCount: items.length,
  itemBuilder: (context, index) => PropertyCard(property: items[index]),
  separatorBuilder: (context, index) => SizedBox(height: 16),
)
```

### Pagination

```dart
// Infinite scroll with pagination
class _PropertyListState extends State<PropertyListScreen> {
  final ScrollController _scrollController = ScrollController();
  int _page = 1;
  bool _loading = false;

  @override
  void initState() {
    super.initState();
    _scrollController.addListener(_onScroll);
    _loadProperties();
  }

  void _onScroll() {
    if (_scrollController.position.pixels >=
        _scrollController.position.maxScrollExtent * 0.8 &&
        !_loading) {
      _loadMore();
    }
  }

  Future<void> _loadMore() async {
    setState(() => _loading = true);
    _page++;
    await _loadProperties();
    setState(() => _loading = false);
  }
}
```

### Build Optimization

```dart
// Use const constructors
const Text('Hello')
const SizedBox(height: 16)

// Extract widgets to avoid rebuilds
class _HeaderWidget extends StatelessWidget {
  const _HeaderWidget({Key? key}) : super(key: key);
  @override
  Widget build(BuildContext context) => ...;
}

// Use keys for list items
ListView.builder(
  itemBuilder: (context, index) => PropertyCard(
    key: ValueKey(properties[index].id),
    property: properties[index],
  ),
)
```

---

## 13. Testing Strategy

### Unit Tests

```dart
// test/presentation/providers/favorites_provider_test.dart
void main() {
  group('FavoritesProvider', () {
    test('toggle adds property to favorites', () {
      final container = ProviderContainer();
      final notifier = container.read(favoritesProvider.notifier);

      notifier.toggle('property-1');

      expect(
        container.read(favoritesProvider).ids,
        contains('property-1'),
      );
    });
  });
}
```

### Widget Tests

```dart
// test/presentation/widgets/property_card_test.dart
void main() {
  testWidgets('PropertyCard displays property info', (tester) async {
    final property = {
      'id': '1',
      'title': 'Casa Test',
      'price': 1000000,
      'bedrooms': 3,
    };

    await tester.pumpWidget(
      MaterialApp(
        home: Scaffold(
          body: PropertyCard(
            property: property,
            onTap: (_) {},
          ),
        ),
      ),
    );

    expect(find.text('Casa Test'), findsOneWidget);
    expect(find.text('RD\$1.0M'), findsOneWidget);
  });
}
```

### Integration Tests

```dart
// test/integration/e2e_user_journey_test.dart
void main() {
  testWidgets('Complete user journey', (tester) async {
    await tester.pumpWidget(MyApp());

    // Navigate through onboarding
    await tester.tap(find.text('Siguiente'));
    await tester.pumpAndSettle();

    // Login
    await tester.enterText(find.byType(TextField).first, 'test@example.com');
    await tester.enterText(find.byType(TextField).last, 'your-password');
    await tester.tap(find.text('Iniciar Sesión'));
    await tester.pumpAndSettle();

    // Verify home screen
    expect(find.text('Tu hogar ideal'), findsOneWidget);
  });
}
```

---

## 14. Build & Release Checklist

### Pre-Release

- [ ] Update version in `pubspec.yaml`
- [ ] Update app icons (iOS & Android)
- [ ] Update splash screen assets
- [ ] Generate app signing keys
- [ ] Configure Firebase (prod)
- [ ] Configure AWS Amplify (prod)
- [ ] Update API base URL (prod)
- [ ] Run `flutter analyze` (0 issues)
- [ ] Run `flutter test` (all pass)
- [ ] Test on real devices (iOS & Android)
- [ ] Test deep links
- [ ] Test push notifications
- [ ] Performance profiling (no jank)

### iOS

- [ ] Configure Xcode project
- [ ] Set bundle identifier
- [ ] Configure App Store Connect
- [ ] Add required permissions (Info.plist)
- [ ] Generate provisioning profiles
- [ ] Build for release: `flutter build ios --release`
- [ ] Upload to TestFlight
- [ ] Submit for App Store review

### Android

- [ ] Configure signing in `android/app/build.gradle`
- [ ] Set application ID
- [ ] Configure Play Console
- [ ] Add required permissions (AndroidManifest.xml)
- [ ] Generate signed APK/AAB
- [ ] Build for release: `flutter build appbundle --release`
- [ ] Upload to Play Console (Internal Testing)
- [ ] Submit for production

---

## 15. Appendix

### Dominican Republic Specific

**Phone Format:**
- Prefixes: +1-809, +1-829, +1-849
- Format: +1-XXX-XXX-XXXX
- Validation regex: `^\+1-(809|829|849)-\d{3}-\d{4}$`

**Cédula Format:**
- Format: XXX-XXXXXXX-X
- 11 digits total (3-7-1)
- Last digit is verification digit
- Validation: Implement Luhn algorithm variant

**Currency:**
- Primary: Peso Dominicano (RD$ or DOP)
- Secondary: US Dollar (US$ or USD)
- Exchange rate API: https://api.exchangerate-api.com/v4/latest/DOP

**Popular Locations (Preset):**
- Santo Domingo (Capital Nacional)
- Santiago
- Punta Cana
- La Romana
- Puerto Plata
- Las Terrenas
- Samaná
- Bávaro
- Cabarete
- Sosúa

**Property Types:**
- Casa (House)
- Apartamento (Apartment)
- Villa (Villa)
- Penthouse (Penthouse)
- Estudio (Studio)
- Terreno (Land)
- Local Comercial (Commercial)
- Oficina (Office)

---

## Final Notes

This specification is comprehensive and pixel-perfect for recreating the **NiceHouse RD** mobile app from scratch. Every screen, component, animation, and interaction has been documented with:

✅ **Exact layouts** with ASCII diagrams
✅ **Complete color palette** (Neo-Caribe)
✅ **Typography system** with font sizes and weights
✅ **All animations** with durations and curves
✅ **Assets to generate** with detailed specifications
✅ **State management** patterns
✅ **API integration** endpoints
✅ **Local storage** structure
✅ **Push notifications** setup
✅ **Performance optimization** strategies

**No maps included** as requested. Maps can be added later by implementing the MapScreen and PropertyDetailScreen map section.

Use this document as the **single source of truth** for mobile app development. Update it as features evolve or new requirements emerge.

---

**Generated:** 2026-01-12
**Author:** NiceHouse RD Development Team
**License:** Proprietary
