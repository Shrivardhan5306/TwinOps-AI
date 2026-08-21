from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.decision.schemas import (
    DecisionRequest,
    DecisionResponse,
    RankingResponse,
    DeploymentRequirements
)
from app.decision.service import DecisionIntelligenceService
from app.core.logging import logger

router = APIRouter(prefix="/decision", tags=["Multi-Cloud Decision Intelligence"])


@router.post("/evaluate", response_model=DecisionResponse, status_code=status.HTTP_201_CREATED)
def evaluate_decision(
    request: DecisionRequest,
    db: Session = Depends(get_db)
):
    """
    Evaluates multi-cloud deployment options across AWS, Azure, and GCP using adaptive multi-criteria scoring.
    Returns a weighted ranking and explainable recommendation.
    """
    try:
        response = DecisionIntelligenceService.evaluate_and_recommend(
            db=db,
            req=request.requirements,
            weights=request.weights,
            candidate_providers=request.candidate_providers
        )
        return response
    except ValueError as ve:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(ve))
    except Exception as e:
        logger.error(f"Decision evaluation failed: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Decision evaluation failed: {str(e)}"
        )


@router.post("/recommend", response_model=DecisionResponse, status_code=status.HTTP_201_CREATED)
def recommend_deployment(
    requirements: DeploymentRequirements,
    db: Session = Depends(get_db)
):
    """
    Direct endpoint for deployment recommendations given application requirements.
    """
    try:
        response = DecisionIntelligenceService.evaluate_and_recommend(
            db=db,
            req=requirements
        )
        return response
    except ValueError as ve:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(ve))
    except Exception as e:
        logger.error(f"Recommendation generation failed: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Recommendation generation failed: {str(e)}"
        )


@router.get("/{decision_id}", response_model=dict)
def get_decision(
    decision_id: str,
    db: Session = Depends(get_db)
):
    """
    Retrieves a stored decision record by decision_id.
    """
    try:
        record = DecisionIntelligenceService.get_decision_by_id(db, decision_id)
        return record.to_dict()
    except ValueError as ve:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(ve))


@router.get("/{decision_id}/ranking", response_model=RankingResponse)
def get_decision_ranking(
    decision_id: str,
    db: Session = Depends(get_db)
):
    """
    Retrieves candidate provider rankings for a stored decision.
    """
    try:
        return DecisionIntelligenceService.get_ranking_by_decision_id(db, decision_id)
    except ValueError as ve:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(ve))


@router.get("/history/account/{cloud_account_id}", response_model=List[dict])
def get_account_decision_history(
    cloud_account_id: int,
    db: Session = Depends(get_db)
):
    """
    Retrieves historical decision records for a specific cloud account.
    """
    records = DecisionIntelligenceService.get_decisions_for_account(db, cloud_account_id)
    return [r.to_dict() for r in records]
