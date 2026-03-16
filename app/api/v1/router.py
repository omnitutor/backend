from __future__ import annotations

from fastapi import APIRouter

from app.api.v1.endpoints.health import router as health_router

v1_router = APIRouter()

# Register feature routers here as the project grows:
# from app.api.v1.endpoints.users import router as users_router
# v1_router.include_router(users_router, prefix="/users", tags=["users"])

v1_router.include_router(health_router, tags=["health"])
