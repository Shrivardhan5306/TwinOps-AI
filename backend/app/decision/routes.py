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


@router.post("/requirements", response_model=DeploymentRequirements)
def validate_requirements(requirements: DeploymentRequirements):
    """
    Validates and normalizes user application deployment requirements with default fallback values.
    """
    return requirements


@router.get("/{decision_id}/comparison", response_model=dict)
def get_decision_comparison(
    decision_id: str,
    db: Session = Depends(get_db)
):
    """
    Retrieves multi-cloud comparative matrix for a stored decision.
    """
    try:
        record = DecisionIntelligenceService.get_decision_by_id(db, decision_id)
        rankings = record.candidate_rankings
        winner = rankings[0] if rankings else {}
        return {
            "decision_id": decision_id,
            "winning_provider": f"{record.recommended_provider} ({record.recommended_region})",
            "overall_score": f"{record.final_score}/100",
            "rankings": rankings
        }
    except ValueError as ve:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(ve))


@router.get("/{decision_id}/deployment-plan", response_model=dict)
def get_decision_deployment_plan(
    decision_id: str,
    db: Session = Depends(get_db)
):
    """
    Retrieves visual deployment plan flow for a stored decision.
    """
    try:
        record = DecisionIntelligenceService.get_decision_by_id(db, decision_id)
        return {
            "decision_id": decision_id,
            "recommended_provider": record.recommended_provider,
            "recommended_region": record.recommended_region,
            "flow": [
                "Application",
                "Load Balancer",
                "Kubernetes Cluster",
                "Application Pods",
                "Managed PostgreSQL",
                "Object Storage",
                "Monitoring",
                "Auto Scaling"
            ],
            "steps": [
                {"step": 1, "name": "Provision VPC & Subnets", "status": "planned"},
                {"step": 2, "name": f"Deploy Managed Kubernetes ({record.recommended_provider})", "status": "planned"},
                {"step": 3, "name": "Provision Managed Relational Database", "status": "planned"},
                {"step": 4, "name": "Deploy Application Pods & HPA Scaling Policy", "status": "planned"},
                {"step": 5, "name": "Configure Load Balancer & Health Checks", "status": "planned"}
            ]
        }
    except ValueError as ve:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(ve))


@router.get("/{decision_id}/explanation", response_model=dict)
def get_decision_explanation(
    decision_id: str,
    db: Session = Depends(get_db)
):
    """
    Retrieves Explainable AI recommendation report for a stored decision.
    """
    try:
        record = DecisionIntelligenceService.get_decision_by_id(db, decision_id)
        return {
            "decision_id": decision_id,
            "explanation": record.explanation
        }
    except ValueError as ve:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(ve))


@router.get("/{decision_id}/iac", response_model=dict)
def get_decision_iac(
    decision_id: str,
    db: Session = Depends(get_db)
):
    """
    Retrieves safe, reviewable Terraform HCL infrastructure-as-code specification.
    """
    try:
        record = DecisionIntelligenceService.get_decision_by_id(db, decision_id)
        req = DeploymentRequirements(
            application_name=record.application_name,
            cpu_required=4.0,
            memory_required=8.0,
            storage_required=100.0
        )
        rankings = record.candidate_rankings
        winner_dict = rankings[0] if rankings else {}
        from app.decision.schemas import CandidateEvaluation
        from app.decision.iac_generator import IaCGenerator
        winner = CandidateEvaluation(**winner_dict) if winner_dict else CandidateEvaluation(
            provider=record.recommended_provider,
            region=record.recommended_region,
            final_score=record.final_score,
            estimated_monthly_cost=500.0,
            estimated_latency_ms=50.0,
            availability_sla=99.9,
            category_scores={"cost_score":80,"performance_score":80,"security_score":80,"reliability_score":80,"sustainability_score":80,"risk_score":80}
        )
        iac_resp = IaCGenerator.generate_terraform(decision_id, req, winner)
        return iac_resp.model_dump()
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
