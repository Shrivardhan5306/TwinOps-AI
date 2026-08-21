from fastapi import APIRouter
from app.api.cloud_accounts import router as cloud_accounts_router
from app.api.v1.resources import router as resources_router
from app.api.v1.digital_twin import router as digital_twin_router
from app.api.v1.topology import router as topology_router
from app.api.v1.knowledge_graph import router as knowledge_graph_router
from app.api.v1.agents import router as agents_router
from app.decision.routes import router as decision_router
from app.api.v1.health import router as health_router
from app.api.v1.sync import router as sync_router

api_v1_router = APIRouter(prefix="/api/v1")
api_v1_router.include_router(health_router)
api_v1_router.include_router(cloud_accounts_router)
api_v1_router.include_router(resources_router)
api_v1_router.include_router(digital_twin_router)
api_v1_router.include_router(topology_router)
api_v1_router.include_router(knowledge_graph_router)
api_v1_router.include_router(agents_router)
api_v1_router.include_router(decision_router)
api_v1_router.include_router(sync_router)

__all__ = ["api_v1_router"]
