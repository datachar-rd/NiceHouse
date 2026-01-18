# 🏠 NiceHouse RD

A modern, full-stack real estate marketplace platform built specifically for the Dominican Republic market. This project showcases a comprehensive approach to building a production-ready application with geospatial capabilities, real-time features, and cross-platform support.

> **Note**: This is a public mirror of a private repository, sanitized for portfolio demonstration purposes. Infrastructure and deployment configurations are excluded.

---

## 🎯 Project Overview

NiceHouse RD is designed to connect property owners, renters, and real estate agents in the Dominican Republic. It features:

- **Property Listings** with advanced search and filtering
- **Geospatial Search** using PostGIS for location-based queries
- **Cross-Platform Apps** (Web + Mobile)
- **Real-time Messaging** between users
- **Identity Verification** for Dominican cédula
- **Localization** for Spanish (Dominican) with DOP/USD currency

---

## 🚀 Tech Stack

### Backend (FastAPI)

| Technology | Purpose |
|------------|---------|
| FastAPI | High-performance async API framework |
| Python 3.11 | Runtime with type hints |
| PostgreSQL 15 + PostGIS 3.4 | Database with geospatial extensions |
| SQLAlchemy 2.0 | Async ORM with relationship mapping |
| Alembic | Database migrations |
| Redis | Caching and session storage |
| ElasticSearch | Full-text property search |
| WebSocket (Socket.IO) | Real-time communications |
| Celery | Background task processing |
| Pydantic v2 | Data validation and serialization |

### Frontend (Next.js)

| Technology | Purpose |
|------------|---------|
| Next.js 15 | React framework with App Router |
| React 19 | UI library with Server Components |
| TypeScript | Type-safe JavaScript |
| TailwindCSS | Utility-first CSS |
| shadcn/ui | Accessible component library |
| TanStack Query v5 | Server state management |
| Zustand | Client state management |
| Mapbox GL JS | Interactive maps |
| React Hook Form + Zod | Form handling with validation |

### Mobile (Flutter)

| Technology | Purpose |
|------------|---------|
| Flutter 3.x | Cross-platform UI framework |
| Dart | Programming language |
| Riverpod | State management |
| Dio + Retrofit | HTTP client with type safety |
| Hive | Local NoSQL storage |
| Google Sign-In | OAuth authentication |
| Firebase Cloud Messaging | Push notifications |

### Infrastructure

| Technology | Purpose |
|------------|---------|
| Docker | Containerization |
| Turborepo | Monorepo build system |
| pnpm | Fast, efficient package manager |
| GitHub Actions | CI/CD pipelines |

---

## 📁 Project Structure

```
nicehouse/
├── apps/
│   ├── api/                 # FastAPI Backend
│   │   ├── app/
│   │   │   ├── models/      # SQLAlchemy models
│   │   │   ├── routers/     # API endpoints
│   │   │   ├── services/    # Business logic
│   │   │   ├── auth/        # Authentication
│   │   │   └── utils/       # Helpers
│   │   ├── alembic/         # DB migrations
│   │   └── tests/           # API tests
│   │
│   ├── web/                 # Next.js Frontend
│   │   ├── src/
│   │   │   ├── app/         # App Router pages
│   │   │   ├── components/  # React components
│   │   │   ├── lib/         # Utilities
│   │   │   ├── hooks/       # Custom hooks
│   │   │   └── providers/   # Context providers
│   │   └── public/          # Static assets
│   │
│   └── mobile/              # Flutter Application
│       └── lib/
│           ├── app/         # Configuration
│           ├── core/        # Utilities
│           ├── data/        # Repositories
│           ├── domain/      # Business logic
│           └── presentation/# UI layer
│
├── packages/
│   ├── types/               # Shared TypeScript types
│   └── constants/           # DR-specific constants
│
└── docs/                    # Documentation
```

---

## ✨ Key Features

### 🗺️ Geospatial Search

PostGIS-powered location queries for finding properties:

```sql
-- Find properties within 5km of Santo Domingo
SELECT * FROM properties p
JOIN property_locations pl ON p.id = pl.property_id
WHERE ST_DWithin(
  pl.coordinates,
  ST_Point(-69.9312, 18.4861)::geography,
  5000  -- meters
);
```

### 🏠 Property Management

- Full CRUD operations with media upload
- Multi-image galleries with optimization
- Property details: bedrooms, bathrooms, area, amenities
- Price in DOP and USD
- Status management: available, rented, sold

### 🔐 Authentication

- Email/password authentication
- Google OAuth integration
- JWT with refresh tokens
- Role-based access (user, agent, admin)

### 💬 Real-time Features

- WebSocket-based chat between users
- Property inquiry notifications
- Live property status updates

### 🇩🇴 Dominican Republic Localization

- Spanish (es-DO) interface
- Cédula format validation (XXX-XXXXXXX-X)
- Phone validation (+1-809, +1-829, +1-849)
- 32 municipalities with sectors
- DOP currency formatting

---

## 🛠️ Local Development

### Prerequisites

- **Node.js** 20+ (use `.nvmrc`)
- **Python** 3.11+
- **Docker** & Docker Compose
- **pnpm** 8+
- **Flutter** 3.x (for mobile development)

### Quick Start

```bash
# Clone the repository
git clone https://github.com/YOUR_USERNAME/nicehouse-rd-public.git
cd nicehouse-rd-public

# Install dependencies
pnpm install

# Setup environment
cp .env.example .env
cp apps/api/.env.example apps/api/.env
cp apps/web/.env.example apps/web/.env
# Edit .env files with your configuration

# Start infrastructure (PostgreSQL, Redis, MinIO)
docker-compose up -d

# Setup Python environment
cd apps/api
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Run database migrations
alembic upgrade head

# Seed initial data (optional)
python -m app.seed

# Start development servers
cd ../..
pnpm dev
```

### Available Scripts

| Command | Description |
|---------|-------------|
| `pnpm dev` | Start all apps in development mode |
| `pnpm dev:api` | Start only the API |
| `pnpm dev:web` | Start only the web app |
| `pnpm build` | Build all apps for production |
| `pnpm test` | Run tests across all apps |
| `pnpm lint` | Run linting |
| `pnpm type-check` | Run TypeScript checks |

### API Development

```bash
cd apps/api

# Activate virtual environment
source venv/bin/activate

# Run API with hot reload
uvicorn app.main:app --reload --port 8000

# Run tests
pytest

# Create new migration
alembic revision --autogenerate -m "description"

# Apply migrations
alembic upgrade head
```

### Mobile Development

```bash
cd apps/mobile

# Get dependencies
flutter pub get

# Run on device/emulator
flutter run

# Build release
flutter build apk --release
flutter build ios --release
```

---

## 🏗️ Architecture Highlights

### Clean Architecture (Mobile)

```
lib/
├── app/           # App configuration, themes, routes
├── core/          # Shared utilities, constants, config
├── data/          # Data layer
│   ├── datasources/   # API clients, local storage
│   ├── models/        # DTOs, data models
│   └── repositories/  # Repository implementations
├── domain/        # Business layer
│   ├── entities/      # Core business objects
│   ├── repositories/  # Repository interfaces
│   └── usecases/      # Application use cases
└── presentation/  # UI layer
    ├── pages/         # Screen widgets
    ├── widgets/       # Reusable components
    └── providers/     # State management (Riverpod)
```

### API Structure (FastAPI)

```python
# Layered architecture with dependency injection
app/
├── models/        # SQLAlchemy ORM models
├── schemas/       # Pydantic request/response schemas
├── routers/       # FastAPI route handlers
├── services/      # Business logic layer
├── repositories/  # Data access layer
└── dependencies/  # Dependency injection
```

### Type-Safe Frontend

```typescript
// Shared types across packages
import { Property, PropertyFilter } from '@nicehouse/types';

// Zod schemas for runtime validation
const PropertySchema = z.object({
  id: z.string().uuid(),
  title: z.string().min(1),
  price: z.number().positive(),
  currency: z.enum(['DOP', 'USD']),
  // ...
});
```

---

## 📊 Database Schema (Simplified)

```
┌─────────────────┐     ┌─────────────────┐
│     users       │     │   properties    │
├─────────────────┤     ├─────────────────┤
│ id              │────<│ owner_id        │
│ email           │     │ title           │
│ cognito_sub     │     │ description     │
│ role            │     │ price           │
│ created_at      │     │ currency        │
└─────────────────┘     │ status          │
                        └────────┬────────┘
                                 │
        ┌────────────────────────┼────────────────────────┐
        │                        │                        │
        ▼                        ▼                        ▼
┌───────────────┐    ┌───────────────────┐    ┌─────────────────┐
│property_details│    │property_locations │    │  property_media │
├───────────────┤    ├───────────────────┤    ├─────────────────┤
│ bedrooms      │    │ coordinates       │◄── PostGIS POINT
│ bathrooms     │    │ municipality      │    │ url             │
│ area_sqm      │    │ sector            │    │ type            │
│ property_type │    │ address           │    │ order           │
└───────────────┘    └───────────────────┘    └─────────────────┘
```

---

## 🔒 Security Features

- **JWT Authentication** with short-lived access tokens
- **Rate Limiting** per endpoint and IP
- **Input Validation** with Pydantic/Zod
- **SQL Injection Prevention** via ORM
- **XSS Protection** with Content Security Policy
- **File Upload Validation** (type, size, content scanning)
- **CORS Configuration** for allowed origins

---

## 🌍 API Endpoints

### Authentication
- `POST /api/v1/auth/register` - User registration
- `POST /api/v1/auth/login` - Email/password login
- `POST /api/v1/auth/google` - Google OAuth
- `POST /api/v1/auth/refresh` - Refresh access token

### Properties
- `GET /api/v1/properties` - List with filters
- `POST /api/v1/properties` - Create property
- `GET /api/v1/properties/{id}` - Get by ID
- `PUT /api/v1/properties/{id}` - Update
- `DELETE /api/v1/properties/{id}` - Delete

### Geospatial
- `POST /api/v1/geo/search` - Search by coordinates/radius
- `GET /api/v1/geo/municipalities` - List municipalities
- `GET /api/v1/geo/sectors/{municipality}` - Sectors by municipality

### Users
- `GET /api/v1/users/me` - Current user profile
- `PUT /api/v1/users/me` - Update profile
- `GET /api/v1/users/{id}/properties` - User's properties

---

## 📱 Screenshots

*Screenshots would be added here showcasing:*
- Property listing page
- Property detail view
- Search with map
- Mobile app screens

---

## 🤝 Contributing

This is a portfolio project and not accepting contributions. However, feel free to fork and adapt for your own purposes.

---

## 📄 License

This project is for portfolio/demonstration purposes. The code is provided as-is for educational reference.

---

## 👤 Author

Built with ❤️ for the Dominican Republic real estate market.

**Technologies demonstrated:**
- Full-stack TypeScript/Python development
- Monorepo architecture with Turborepo
- Cross-platform mobile development with Flutter
- Geospatial database design with PostGIS
- Real-time features with WebSockets
- Clean architecture patterns
- Modern authentication flows
