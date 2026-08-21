from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.exceptions import RequestValidationError
from sqlalchemy.exc import SQLAlchemyError

from app.api.cloud_accounts import router as cloud_accounts_router
from app.api.v1 import api_v1_router
from app.api.v1.health import router as root_health_router
from app.database.init_db import init_db
from app.knowledge_graph.connection import close_connection as close_neo4j_connection
from app.core.logging import logger
from app.core.config import settings
from app.core.exceptions import (
    TwinOpsException,
    twinops_exception_handler,
    sqlalchemy_exception_handler,
    validation_exception_handler,
    generic_exception_handler
)

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Initializing TwinOps-AI application lifespan...")
    try:
        init_db()
        logger.info("Database schema initialized successfully.")
    except Exception as e:
        logger.warning(f"Database initialization warning on startup: {str(e)}")
    yield
    logger.info("Shutting down TwinOps-AI application...")
    try:
        close_neo4j_connection()
    except Exception as e:
        logger.warning(f"Error during shutdown connection cleanup: {str(e)}")

app = FastAPI(
    title=settings.APP_NAME,
    description="Agentic Digital Twin Platform for Autonomous Multi-Cloud Decision Intelligence",
    version="0.1.0",
    lifespan=lifespan
)

# Global Exception Handlers
app.add_exception_handler(TwinOpsException, twinops_exception_handler)
app.add_exception_handler(SQLAlchemyError, sqlalchemy_exception_handler)
app.add_exception_handler(RequestValidationError, validation_exception_handler)
app.add_exception_handler(Exception, generic_exception_handler)

# Environment-configurable CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Health & Readiness probe at root level
app.include_router(root_health_router)

# Root-level router for Phase 0 backwards compatibility
app.include_router(cloud_accounts_router)

# Versioned API router for Phase 1-8 (/api/v1/...)
app.include_router(api_v1_router)

@app.get("/")
def root():
    return {
        "project": settings.APP_NAME,
        "status": "running",
        "environment": settings.ENVIRONMENT,
        "docs_url": "/docs",
        "openapi_url": "/openapi.json"
    }
