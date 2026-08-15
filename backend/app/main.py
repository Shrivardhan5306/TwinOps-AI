from fastapi import FastAPI

from app.api.cloud_accounts import router as cloud_accounts_router


app = FastAPI(
    title="TwinOps AI",
    description="Agentic Digital Twin Platform for Autonomous Multi-Cloud Decision Intelligence",
    version="0.1.0"
)


app.include_router(cloud_accounts_router)


@app.get("/")
def root():
    return {
        "project": "TwinOps AI",
        "status": "running",
        "message": "TwinOps AI backend is running"
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy"
    }
