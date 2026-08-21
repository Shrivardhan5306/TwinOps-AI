from fastapi import APIRouter, Depends, status
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from sqlalchemy import text
from datetime import datetime

from app.database.connection import get_db
from app.knowledge_graph.connection import verify_connection
from app.core.config import settings

router = APIRouter(prefix="/health", tags=["Health & Readiness"])

@router.get("", summary="Basic Health Check")
@router.get("/", summary="Basic Health Check")
def health_check():
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "app_name": settings.APP_NAME,
        "environment": settings.ENVIRONMENT
    }

@router.get("/live", summary="Liveness Probe")
def liveness_probe():
    return {
        "status": "alive",
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "version": "0.1.0"
    }

@router.get("/ready", summary="Readiness Probe")
def readiness_probe(db: Session = Depends(get_db)):
    db_status = "unhealthy"
    try:
        db.execute(text("SELECT 1"))
        db_status = "connected"
    except Exception as e:
        db_status = f"failed: {str(e)}"

    neo4j_msg = verify_connection()
    neo4j_status = "connected" if "Connected" in neo4j_msg else "mock_fallback"

    is_ready = db_status == "connected"
    response_status = "ready" if is_ready else "unhealthy"
    status_code = status.HTTP_200_OK if is_ready else status.HTTP_533_SERVICE_UNAVAILABLE if hasattr(status, 'HTTP_533_SERVICE_UNAVAILABLE') else status.HTTP_503_SERVICE_UNAVAILABLE

    return JSONResponse(
        status_code=status_code,
        content={
            "status": response_status,
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "environment": settings.ENVIRONMENT,
            "services": {
                "database": db_status,
                "neo4j": neo4j_status,
                "digital_twin": "ready",
                "ai_agents": "ready"
            }
        }
    )
