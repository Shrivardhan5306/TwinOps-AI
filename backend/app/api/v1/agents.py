from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.schemas.agent import (
    AnalysisRequest,
    MultiAgentAnalysisResponse,
    AgentResult,
    AgentHealthResponse
)
from app.agents.orchestrator import AgentOrchestrator
from app.core.config import settings
from app.core.logging import logger

router = APIRouter(prefix="/agents", tags=["Multi-Agent AI Decision Layer"])


@router.get("/health", response_model=AgentHealthResponse)
def get_agents_health():
    """
    Returns the health status and configuration of the Multi-Agent decision layer.
    """
    return AgentHealthResponse(
        status="healthy",
        llm_provider=settings.LLM_PROVIDER,
        llm_model=settings.LLM_MODEL,
        available_agents=["cost", "performance", "security", "reliability"]
    )


@router.post("/analyze", response_model=MultiAgentAnalysisResponse)
async def analyze_infrastructure(
    req: AnalysisRequest,
    db: Session = Depends(get_db)
):
    """
    Executes a multi-agent evaluation across Cost, Performance, Security, and Reliability agents.
    Agents analyze infrastructure independently without mutating resources.
    """
    orchestrator = AgentOrchestrator()
    try:
        response = await orchestrator.run_analysis_for_account(
            db=db,
            account_id=req.cloud_account_id,
            candidate_providers=req.candidate_providers,
            candidate_regions=req.candidate_regions,
            constraints=req.constraints
        )
        return response
    except ValueError as ve:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(ve))
    except Exception as e:
        logger.error(f"Multi-agent analysis failed: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Multi-agent analysis failed: {str(e)}"
        )


@router.post("/cost", response_model=AgentResult)
async def analyze_cost(
    req: AnalysisRequest,
    db: Session = Depends(get_db)
):
    """
    Executes Cost Agent evaluation only.
    """
    orchestrator = AgentOrchestrator()
    try:
        context = orchestrator.build_context(
            db=db,
            account_id=req.cloud_account_id,
            candidate_providers=req.candidate_providers,
            candidate_regions=req.candidate_regions,
            constraints=req.constraints
        )
        return await orchestrator.run_single_agent("cost", context)
    except ValueError as ve:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(ve))


@router.post("/performance", response_model=AgentResult)
async def analyze_performance(
    req: AnalysisRequest,
    db: Session = Depends(get_db)
):
    """
    Executes Performance Agent evaluation only.
    """
    orchestrator = AgentOrchestrator()
    try:
        context = orchestrator.build_context(
            db=db,
            account_id=req.cloud_account_id,
            candidate_providers=req.candidate_providers,
            candidate_regions=req.candidate_regions,
            constraints=req.constraints
        )
        return await orchestrator.run_single_agent("performance", context)
    except ValueError as ve:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(ve))


@router.post("/security", response_model=AgentResult)
async def analyze_security(
    req: AnalysisRequest,
    db: Session = Depends(get_db)
):
    """
    Executes Security Agent evaluation only.
    """
    orchestrator = AgentOrchestrator()
    try:
        context = orchestrator.build_context(
            db=db,
            account_id=req.cloud_account_id,
            candidate_providers=req.candidate_providers,
            candidate_regions=req.candidate_regions,
            constraints=req.constraints
        )
        return await orchestrator.run_single_agent("security", context)
    except ValueError as ve:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(ve))


@router.post("/reliability", response_model=AgentResult)
async def analyze_reliability(
    req: AnalysisRequest,
    db: Session = Depends(get_db)
):
    """
    Executes Reliability Agent evaluation only.
    """
    orchestrator = AgentOrchestrator()
    try:
        context = orchestrator.build_context(
            db=db,
            account_id=req.cloud_account_id,
            candidate_providers=req.candidate_providers,
            candidate_regions=req.candidate_regions,
            constraints=req.constraints
        )
        return await orchestrator.run_single_agent("reliability", context)
    except ValueError as ve:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(ve))
