"""
Simple FastAPI app for NiceHouse RD - Minimum viable version
"""

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

# Create FastAPI app
app = FastAPI(
    title="NiceHouse RD API",
    description="Real Estate Platform for Dominican Republic",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:3001"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Health check endpoint
@app.get("/health")
async def health_check():
    return {"status": "ok", "message": "NiceHouse RD API is running!"}


@app.get("/")
async def root():
    return {"message": "Welcome to NiceHouse RD API"}


# Mock properties endpoint
@app.get("/api/v1/properties")
async def get_properties():
    """Mock properties endpoint with Dominican data"""
    mock_properties = [
        {
            "id": "1",
            "title": "Apartamento en Piantini",
            "description": "Hermoso apartamento de 2 habitaciones en el corazón de Piantini",
            "price": 250000,
            "currency": "USD",
            "bedrooms": 2,
            "bathrooms": 2,
            "area_m2": 85,
            "location": {
                "province": "Distrito Nacional",
                "municipality": "Santo Domingo",
                "sector": "Piantini",
                "address": "Av. Sarasota #123",
            },
            "images": [
                "https://images.unsplash.com/photo-1560448204-e02f11c3d0e2?w=800",
                "https://images.unsplash.com/photo-1560448075-bb485b067938?w=800",
            ],
            "featured": True,
        },
        {
            "id": "2",
            "title": "Casa en Bella Vista",
            "description": "Casa familiar con patio y estacionamiento en Bella Vista",
            "price": 180000,
            "currency": "USD",
            "bedrooms": 3,
            "bathrooms": 2,
            "area_m2": 120,
            "location": {
                "province": "Distrito Nacional",
                "municipality": "Santo Domingo",
                "sector": "Bella Vista",
                "address": "Calle Mercedes #456",
            },
            "images": [
                "https://images.unsplash.com/photo-1568605114967-8130f3a36994?w=800",
                "https://images.unsplash.com/photo-1570129477492-45c003edd2be?w=800",
            ],
            "featured": False,
        },
        {
            "id": "3",
            "title": "Penthouse en Naco",
            "description": "Lujoso penthouse con vista panorámica de la ciudad",
            "price": 450000,
            "currency": "USD",
            "bedrooms": 3,
            "bathrooms": 3,
            "area_m2": 150,
            "location": {
                "province": "Distrito Nacional",
                "municipality": "Santo Domingo",
                "sector": "Naco",
                "address": "Av. Winston Churchill #789",
            },
            "images": [
                "https://images.unsplash.com/photo-1574391884720-bbc0878e4c26?w=800",
                "https://images.unsplash.com/photo-1572120360610-d971b9d7767c?w=800",
            ],
            "featured": True,
        },
        {
            "id": "4",
            "title": "Villa en Cap Cana",
            "description": "Villa de lujo cerca de la playa con 4 habitaciones",
            "price": 650000,
            "currency": "USD",
            "bedrooms": 4,
            "bathrooms": 4,
            "area_m2": 250,
            "location": {
                "province": "La Altagracia",
                "municipality": "Higüey",
                "sector": "Cap Cana",
                "address": "Marina Cap Cana",
            },
            "images": [
                "https://images.unsplash.com/photo-1582268611958-ebfd161ef9cf?w=800",
                "https://images.unsplash.com/photo-1613490493576-7fde63acd811?w=800",
            ],
            "featured": True,
        },
    ]

    return {
        "data": mock_properties,
        "total": len(mock_properties),
        "page": 1,
        "per_page": 20,
    }


# Mock featured properties
@app.get("/api/v1/properties/featured")
async def get_featured_properties():
    """Get featured properties"""
    # Call the main properties endpoint and filter featured
    all_properties = await get_properties()
    featured = [p for p in all_properties["data"] if p["featured"]]

    return {"data": featured, "total": len(featured)}


# Mock property detail
@app.get("/api/v1/properties/{property_id}")
async def get_property(property_id: str):
    """Get property details"""
    all_properties = await get_properties()
    property_detail = next(
        (p for p in all_properties["data"] if p["id"] == property_id), None
    )

    if not property_detail:
        return JSONResponse(status_code=404, content={"detail": "Property not found"})

    # Add more detailed info for single property view
    property_detail.update(
        {
            "amenities": ["Piscina", "Gym", "Seguridad 24h", "Área de juegos"],
            "nearby_pois": [
                {"name": "Agora Mall", "distance": 0.5, "type": "shopping"},
                {"name": "Hospital Abel González", "distance": 1.2, "type": "hospital"},
                {"name": "Colegio Carol Morgan", "distance": 0.8, "type": "school"},
            ],
            "virtual_tour_url": None,
            "contact_phone": "+1-809-555-0123",
            "agent_name": "María González",
        }
    )

    return property_detail


if __name__ == "__main__":
    uvicorn.run("main_simple:app", host="0.0.0.0", port=8001, reload=True)
