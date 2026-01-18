# NiceHouse RD API

Modern FastAPI backend for Dominican Republic real estate marketplace with comprehensive property management, user authentication, and Dominican-specific validations.

## 🚀 Quick Start

### Prerequisites
- Python 3.11+
- PostgreSQL 14+ with PostGIS extension
- AWS Cognito (for authentication)

### Installation

```bash
# Clone repository
git clone <repository-url>
cd nicehouse/apps/api

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Set environment variables
cp .env.example .env
# Edit .env with your configuration
```

### Database Setup

```bash
# Create database
createdb nicehouse

# Enable PostGIS
psql -d nicehouse -c "CREATE EXTENSION postgis;"

# Run migrations (when available)
alembic upgrade head
```

### Running the Server

```bash
# Development server
python run_server.py

# Or with uvicorn directly
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

API will be available at:
- **API Base**: http://localhost:8000
- **Documentation**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc
- **Health Check**: http://localhost:8000/health

## 📋 API Endpoints

### Health & Monitoring
- `GET /health` - Comprehensive health check
- `GET /health/live` - Kubernetes liveness probe
- `GET /health/ready` - Readiness probe with dependency checks
- `GET /health/metrics` - Performance metrics

### Authentication (`/api/v1/auth/`)
- `GET /auth/me` - Current user information
- `POST /auth/register` - Register from AWS Cognito
- `POST /auth/logout` - Logout confirmation
- `GET /auth/token/verify` - Token validation
- `GET /auth/profile/completion` - Profile completion status

### User Management (`/api/v1/users/`)
- `GET /users/me` - Current user profile
- `PUT /users/me` - Update basic information
- `POST /users/me/profile` - Create/update Dominican profile
- `PUT /users/me/profile` - Update profile fields
- `DELETE /users/me` - Delete account (soft delete)

**Admin Endpoints:**
- `GET /users/{id}` - Get user by ID
- `PUT /users/{id}` - Update user
- `DELETE /users/{id}` - Delete user
- `POST /users/{id}/activate` - Activate user
- `POST /users/{id}/suspend` - Suspend user
- `GET /users/` - List users with pagination
- `GET /users/stats/overview` - User statistics

### Properties (`/api/v1/properties/`)
- `GET /properties/` - Search with advanced filters
- `GET /properties/featured` - Featured properties
- `GET /properties/nearby` - Geographic proximity search
- `GET /properties/{id}` - Property details
- `POST /properties/` - Create property (agent+)
- `PUT /properties/{id}` - Update property
- `DELETE /properties/{id}` - Delete property
- `PATCH /properties/{id}/status` - Update status
- `POST /properties/{id}/publish` - Publish property
- `POST /properties/{id}/favorite` - Toggle favorites
- `GET /properties/my/listings` - User's properties

## 🇩🇴 Dominican-Specific Features

### Cédula Validation
- Validates 11-digit Dominican national ID
- Implements official check digit algorithm
- Formats: `001-1234567-8` or `00112345678`

### Phone Number Validation
- Dominican phone format: `+1(809|829|849)XXXXXXX`
- Supports all three area codes
- Automatic formatting

### Geographic Validation
- All 32 Dominican provinces supported
- Coordinate validation within DR boundaries
- PostGIS integration for geographic queries

### Address System
- Province → City → Sector hierarchy
- Dominican postal code validation
- Geographic search with radius

## 🔍 Advanced Property Search

### Search Parameters
```bash
GET /api/v1/properties/?province=Santo%20Domingo&property_type=house&min_bedrooms=2&max_price_sale=5000000&search=piscina
```

**Supported Filters:**
- **Location**: `province`, `city`, `sector`
- **Property Type**: `house`, `apartment`, `condo`, `villa`, etc.
- **Listing Type**: `sale`, `rent`, `both`
- **Price Range**: `min_price_sale`, `max_price_sale`, `min_price_rent`, `max_price_rent`
- **Property Details**: `min_bedrooms`, `max_bedrooms`, `min_bathrooms`, `max_bathrooms`
- **Area**: `min_area`, `max_area` (square meters)
- **Features**: `features[]`, `amenities[]`
- **Conditions**: `furnished`, `pets_allowed`, `featured_only`
- **Text Search**: `search` (title, description, address)
- **Geographic**: `near_lat`, `near_lng`, `radius_km`
- **Sorting**: `sort_by`, `sort_order`

### Geographic Search Example
```bash
# Properties within 10km of Santo Domingo center
GET /api/v1/properties/nearby?lat=18.4861&lng=-69.9312&radius=10
```

## 🔒 Authentication & Authorization

### JWT Token Flow
1. User authenticates with AWS Cognito
2. Frontend receives Cognito JWT token
3. API validates token with Cognito JWKS
4. User permissions based on role

### User Roles
- **User**: Basic property browsing
- **Agent**: Property management + user features  
- **Admin**: User management + agent features
- **Super Admin**: Full system access

### Security Features
- JWT token validation with Cognito
- Rate limiting (100 req/min per user)
- Account lockout after failed attempts
- CORS protection
- Input validation and sanitization
- Comprehensive error handling

## 📊 Data Models

### User Profile
```json
{
  "id": "uuid",
  "email": "user@example.com",
  "first_name": "Juan",
  "last_name": "Pérez",
  "status": "active",
  "role": "user",
  "profile": {
    "cedula": "001-1234567-8",
    "phone_primary": "+18091234567",
    "address_street": "Av. Winston Churchill 123",
    "address_city": "Santo Domingo",
    "address_province": "Distrito Nacional",
    "cedula_verified": true,
    "phone_verified": false
  }
}
```

### Property Listing
```json
{
  "id": "uuid",
  "title": "Casa en Bella Vista",
  "description": "Hermosa casa...",
  "property_type": "house",
  "listing_type": "sale",
  "price_sale": 4500000,
  "bedrooms": 3,
  "bathrooms": 2.5,
  "area_total": 150.5,
  "address_street": "Calle Principal 123",
  "address_city": "Santo Domingo",
  "address_province": "Distrito Nacional",
  "latitude": 18.4861,
  "longitude": -69.9312,
  "status": "active",
  "featured": false,
  "views_count": 42,
  "images": [...],
  "created_at": "2025-01-15T10:30:00Z"
}
```

## ⚡ Performance Optimizations

### Database
- Connection pooling (10-30 connections)
- Optimized indexes for common queries
- PostGIS spatial indexes for geographic queries
- Eager loading for relationships
- Soft delete pattern for data integrity

### API Performance
- Background task processing for non-critical operations
- Efficient pagination with cursor support
- Optimized query patterns
- Response caching headers
- Comprehensive error handling

### Search Optimization
- Full-text search indexes
- Geographic spatial indexes
- Multi-column indexes for filters
- Query result caching (when Redis configured)

## 🧪 Testing

### Run API Tests
```bash
# Install test dependencies
pip install requests

# Start the API server
python run_server.py

# Run test suite in another terminal
python test_api.py
```

### Test Coverage
- Health check endpoints
- Property search functionality
- Authentication flow (without tokens)
- Validation error handling
- Dominican-specific validations

### Manual Testing
Use the interactive API documentation at `/docs` for manual testing with built-in Swagger UI.

## 🚀 Deployment

### Environment Variables
```bash
# Application
ENVIRONMENT=production
DEBUG=false
APP_NAME="NiceHouse RD API"
VERSION="1.0.0"

# Database
DB_HOST=your-postgres-host
DB_NAME=nicehouse
DB_USER=nicehouse_user
DB_PASSWORD=secure-password

# AWS/Cognito
AWS_REGION=us-east-1
AWS_ACCESS_KEY_ID=your-access-key
AWS_SECRET_ACCESS_KEY=your-secret-key
AWS_COGNITO_USER_POOL_ID=your-pool-id
AWS_COGNITO_APP_CLIENT_ID=your-client-id

# S3 Storage
AWS_S3_BUCKET=nicehouse-images

# Security
SECURITY_SECRET_KEY=your-secure-secret-key
```

### Production Deployment
```bash
# Install production dependencies
pip install gunicorn

# Run with Gunicorn
gunicorn app.main:app -w 4 -k uvicorn.workers.UvicornWorker \
  --bind 0.0.0.0:8000 --access-logfile - --error-logfile -
```

### Docker Deployment
```dockerfile
FROM python:3.11-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app/ ./app/
EXPOSE 8000

CMD ["gunicorn", "app.main:app", "-w", "4", "-k", "uvicorn.workers.UvicornWorker", "--bind", "0.0.0.0:8000"]
```

## 📋 API Response Formats

### Success Response
```json
{
  "success": true,
  "message": "Operation completed successfully",
  "data": {...}
}
```

### Paginated Response
```json
{
  "data": [...],
  "meta": {
    "page": 1,
    "size": 20,
    "total": 150,
    "pages": 8,
    "has_next": true,
    "has_prev": false
  }
}
```

### Error Response
```json
{
  "success": false,
  "message": "Error description",
  "error_code": "VALIDATION_ERROR",
  "errors": [
    {
      "field": "email",
      "message": "Invalid email format",
      "code": "value_error"
    }
  ],
  "request_id": "req_123456"
}
```

## 🔧 Development

### Project Structure
```
apps/api/
├── app/
│   ├── auth/          # Authentication & JWT handling
│   ├── models/        # SQLAlchemy models
│   ├── routers/       # FastAPI route handlers
│   ├── schemas/       # Pydantic models
│   ├── services/      # Business logic layer
│   ├── utils/         # Utilities and helpers
│   ├── config.py      # Configuration management
│   ├── database.py    # Database setup
│   └── main.py        # FastAPI application
├── test_api.py        # API test suite
├── run_server.py      # Development server
└── requirements.txt   # Python dependencies
```

### Code Quality
- Type hints throughout
- Comprehensive error handling
- Structured logging with request IDs
- Input validation with Pydantic
- SQL injection protection
- Rate limiting and security measures

### Monitoring
- Health check endpoints for Kubernetes
- Request timing and logging
- Error tracking with context
- Resource usage monitoring
- Database connection pool stats

## 📝 Contributing

1. Follow existing code style and patterns
2. Add comprehensive error handling
3. Include type hints for all functions
4. Write tests for new features
5. Update documentation for API changes
6. Follow security best practices

## 📄 License

Copyright (c) 2025 NiceHouse RD. All rights reserved.

---

## 🆘 Support

For technical support or questions:
- Check the `/docs` endpoint for API documentation
- Review the test suite in `test_api.py` for usage examples
- Verify health status at `/health` endpoint

**Happy coding! 🇩🇴** 
