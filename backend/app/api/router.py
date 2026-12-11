"""Central API router aggregating modular monolith endpoints."""
from fastapi import APIRouter

from app.api.system import router as system_router
from app.api.website import router as website_router
from app.modules.auth.router import router as auth_router
from app.modules.insider_threat.router import router as insider_threat_router
from app.modules.users.router import router as users_router

api_router = APIRouter()
api_router.include_router(system_router)
api_router.include_router(auth_router)
api_router.include_router(users_router)
api_router.include_router(insider_threat_router)
api_router.include_router(website_router)
