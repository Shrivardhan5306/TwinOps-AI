import uuid
from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from datetime import datetime, timezone

from app.models.decision import DecisionRecord
from app.services.twin_service import DigitalTwinService
from app.decision.schemas import (
    DeploymentRequirements,
    DecisionWeights,
    DecisionRequest,
    DecisionResponse,
    RankingResponse,
    CandidateEvaluation
)
from app.decision.scoring import MultiCriteriaDecisionEngine
from app.decision.recommendation import RecommendationEngine
from app.core.logging import logger


class DecisionIntelligenceService:
    """
    Core orchestration service for Multi-Cloud Decision Intelligence in TwinOps AI.
    Integrates Digital Twin context, runs multi-criteria scoring, generates explainable recommendations,
    and persists decisions into PostgreSQL.
    """

    @staticmethod
    def evaluate_and_recommend(
        db: Session,
        req: DeploymentRequirements,
        weights: Optional[DecisionWeights] = None,
        candidate_providers: Optional[List[str]] = None
    ) -> DecisionResponse:
        logger.info(f"[DecisionIntelligenceService] Evaluating requirements for application: {req.application_name}")

        # 1. Digital Twin Integration (if cloud_account_id provided)
        twin_context = None
        if req.cloud_account_id is not None:
            try:
                twins = DigitalTwinService.get_digital_twins(db, cloud_account_id=req.cloud_account_id)
                twin_context = {
                    "resource_count": len(twins),
                    "twins": [t.to_dict() for t in twins]
                }
            except Exception as e:
                logger.warning(f"Could not load Digital Twin context for account {req.cloud_account_id}: {str(e)}")

        # 2. Multi-Criteria Decision Scoring Engine
        engine = MultiCriteriaDecisionEngine(default_weights=weights)
        providers = candidate_providers or ["AWS", "Azure", "GCP"]
        ranked_candidates = engine.rank_candidates(req, target_providers=providers, twin_context=twin_context)

        if not ranked_candidates:
            raise ValueError("No cloud provider candidates could be evaluated.")

        winner = ranked_candidates[0]
        alternatives = ranked_candidates[1:]

        # 3. Explainable AI Recommendation
        explanation = RecommendationEngine.generate_explainable_report(req, ranked_candidates)

        decision_id = f"dec-{uuid.uuid4().hex[:8]}"
        timestamp_str = datetime.now(timezone.utc).isoformat()

        # 4. Save to PostgreSQL Database
        record = DecisionRecord(
            decision_id=decision_id,
            application_name=req.application_name,
            cloud_account_id=req.cloud_account_id,
            recommended_provider=winner.provider,
            recommended_region=winner.region,
            final_score=winner.final_score,
            criteria_scores=winner.category_scores.model_dump(),
            weights_used=engine.weights.model_dump(),
            candidate_rankings=[c.model_dump() for c in ranked_candidates],
            explanation=explanation.model_dump()
        )
        db.add(record)
        db.commit()
        db.refresh(record)

        logger.info(f"[DecisionIntelligenceService] Decision {decision_id} created successfully: Winner={winner.provider} ({winner.region}) Score={winner.final_score}")

        return DecisionResponse(
            decision_id=decision_id,
            application_name=req.application_name,
            cloud_account_id=req.cloud_account_id,
            recommended_provider=winner.provider,
            recommended_region=winner.region,
            final_score=winner.final_score,
            weights_used=engine.weights,
            category_scores=winner.category_scores,
            alternatives=alternatives,
            explanation=explanation,
            decision_timestamp=timestamp_str
        )

    @staticmethod
    def get_decision_by_id(db: Session, decision_id: str) -> DecisionRecord:
        record = db.query(DecisionRecord).filter(DecisionRecord.decision_id == decision_id).first()
        if not record:
            raise ValueError(f"Decision record with ID '{decision_id}' not found.")
        return record

    @staticmethod
    def get_ranking_by_decision_id(db: Session, decision_id: str) -> RankingResponse:
        record = DecisionIntelligenceService.get_decision_by_id(db, decision_id)
        rankings = [CandidateEvaluation(**c) for c in record.candidate_rankings]
        return RankingResponse(
            decision_id=record.decision_id,
            application_name=record.application_name,
            rankings=rankings
        )

    @staticmethod
    def get_decisions_for_account(db: Session, cloud_account_id: int) -> List[DecisionRecord]:
        return db.query(DecisionRecord).filter(DecisionRecord.cloud_account_id == cloud_account_id).all()
