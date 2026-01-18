"""API routers package."""

from .auth import router as auth_router
from .health import router as health_router
from .images import router as images_router
from .properties import router as properties_router
from .users import router as users_router

__all__ = [
    "health_router",
    "auth_router",
    "users_router",
    "properties_router",
    "images_router",
]
