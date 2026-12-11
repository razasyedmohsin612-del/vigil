"""Central API router aggregating modular monolith endpoints."""
from fastapi import APIRouter

from app.api.system import router as system_router
from app.api.website import router as website_router
from app.modules.auth.router import router as auth_router
from app.modules.copilot.router import router as copilot_router
from app.modules.devices.router import router as devices_router
from app.modules.incidents.router import router as incidents_router
from app.modules.insider_threat.router import router as insider_threat_router
from app.modules.knowledge.router import router as knowledge_router
from app.modules.pqc.router import router as pqc_router
from app.modules.ransomguard.router import router as ransomguard_router
from app.modules.users.router import router as users_router

api_router = APIRouter()
api_router.include_router(system_router)
api_router.include_router(auth_router)
api_router.include_router(users_router)
api_router.include_router(devices_router)
api_router.include_router(incidents_router)
api_router.include_router(ransomguard_router)
api_router.include_router(knowledge_router)
api_router.include_router(copilot_router)
api_router.include_router(pqc_router)
api_router.include_router(insider_threat_router)
api_router.include_router(website_router)
