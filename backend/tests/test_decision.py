import pytest
from app.decision.schemas import (
    DeploymentRequirements,
    DecisionWeights,
    CategoryScores,
    DecisionRequest
)
from app.decision.provider_catalog import CloudProviderCandidate, PROVIDER_CANDIDATE_CATALOG
from app.decision.evaluator import (
    CostEvaluator,
    PerformanceEvaluator,
    SecurityEvaluator,
    ReliabilityEvaluator,
    SustainabilityEvaluator,
    RiskEvaluator
)
from app.decision.scoring import MultiCriteriaDecisionEngine
from app.decision.recommendation import RecommendationEngine
from app.decision.service import DecisionIntelligenceService
from app.services.resource_service import ResourceService
from app.services.twin_service import DigitalTwinService


@pytest.fixture
def sample_requirements():
    return DeploymentRequirements(
        application_name="E-Commerce API Service",
        cpu_required=4.0,
        memory_required=16.0,
        storage_required=100.0,
        expected_requests=500,
        latency_requirement=50.0,
        availability_requirement=99.9,
        budget_limit=400.0,
        preferred_region="us-east-1",
        security_level="high",
        sustainability_priority="high"
    )


# 1. Requirement Validation
def test_deployment_requirements_validation():
    req = DeploymentRequirements(
        application_name="Web Portal",
        cpu_required=2.0,
        memory_required=8.0,
        storage_required=50.0,
        budget_limit=250.0
    )
    assert req.application_name == "Web Portal"
    assert req.cpu_required == 2.0
    assert req.budget_limit == 250.0

    with pytest.raises(Exception):
        DeploymentRequirements(application_name="Bad Req", cpu_required=-1.0)


# 2. Weight Validation & Auto-normalization
def test_decision_weights_validation():
    weights = DecisionWeights(cost=0.30, performance=0.30, security=0.20, reliability=0.10, sustainability=0.05, risk=0.05)
    normalized = weights.validate_and_normalize()
    total = sum([normalized.cost, normalized.performance, normalized.security, normalized.reliability, normalized.sustainability, normalized.risk])
    assert abs(total - 1.0) < 1e-4

    unbalanced = DecisionWeights(cost=0.5, performance=0.5, security=0.5, reliability=0.5, sustainability=0.5, risk=0.5)
    auto_norm = unbalanced.validate_and_normalize()
    total_auto = sum([auto_norm.cost, auto_norm.performance, auto_norm.security, auto_norm.reliability, auto_norm.sustainability, auto_norm.risk])
    assert abs(total_auto - 1.0) < 1e-4


# 3. Cost Evaluator Test
def test_cost_evaluator(sample_requirements):
    candidate = PROVIDER_CANDIDATE_CATALOG[0]  # AWS us-east-1
    score, est_cost, reason, risks = CostEvaluator.evaluate(sample_requirements, candidate)
    assert 0.0 <= score <= 100.0
    assert est_cost > 0.0
    assert isinstance(reason, str)


# 4. Performance Evaluator Test
def test_performance_evaluator(sample_requirements):
    candidate = PROVIDER_CANDIDATE_CATALOG[0]
    score, est_lat, reason, risks = PerformanceEvaluator.evaluate(sample_requirements, candidate)
    assert 0.0 <= score <= 100.0
    assert est_lat > 0.0


# 5. Security Evaluator Test
def test_security_evaluator(sample_requirements):
    candidate = PROVIDER_CANDIDATE_CATALOG[0]
    score, reason, risks = SecurityEvaluator.evaluate(sample_requirements, candidate)
    assert 0.0 <= score <= 100.0


# 6. Reliability Evaluator Test
def test_reliability_evaluator(sample_requirements):
    candidate = PROVIDER_CANDIDATE_CATALOG[0]
    score, sla, reason, risks = ReliabilityEvaluator.evaluate(sample_requirements, candidate)
    assert 0.0 <= score <= 100.0
    assert sla >= 99.0


# 7. Sustainability Evaluator Test
def test_sustainability_evaluator(sample_requirements):
    candidate = PROVIDER_CANDIDATE_CATALOG[0]
    score, reason = SustainabilityEvaluator.evaluate(sample_requirements, candidate)
    assert 0.0 <= score <= 100.0


# 8. Risk Evaluator Test
def test_risk_evaluator():
    score, trade_offs = RiskEvaluator.evaluate(85.0, 90.0, 88.0, 95.0, 80.0)
    assert 0.0 <= score <= 100.0
    assert isinstance(trade_offs, list)


# 9. Multi-Criteria Scoring Formula Test
def test_scoring_formula(sample_requirements):
    engine = MultiCriteriaDecisionEngine()
    candidate = PROVIDER_CANDIDATE_CATALOG[0]
    evaluation = engine.evaluate_candidate(sample_requirements, candidate)

    assert evaluation.provider == candidate.provider
    assert evaluation.region == candidate.region
    assert 0.0 <= evaluation.final_score <= 100.0

    w = engine.weights
    cs = evaluation.category_scores
    expected = (cs.cost_score * w.cost) + (cs.performance_score * w.performance) + (cs.security_score * w.security) + (cs.reliability_score * w.reliability) + (cs.sustainability_score * w.sustainability) + (cs.risk_score * w.risk)
    assert abs(evaluation.final_score - round(expected, 2)) <= 0.1


# 10. Provider Ranking Test
def test_provider_ranking(sample_requirements):
    engine = MultiCriteriaDecisionEngine()
    rankings = engine.rank_candidates(sample_requirements, target_providers=["AWS", "Azure", "GCP"])

    assert len(rankings) >= 3
    # Check descending order of scores
    scores = [r.final_score for r in rankings]
    assert scores == sorted(scores, reverse=True)


# 11. Explainable Report Generation Test
def test_recommendation_explainability(sample_requirements):
    engine = MultiCriteriaDecisionEngine()
    rankings = engine.rank_candidates(sample_requirements)
    report = RecommendationEngine.generate_explainable_report(sample_requirements, rankings)

    assert report.summary is not None
    assert len(report.why_won) > 0
    assert len(report.why_alternatives_rejected) > 0


# 12. DecisionIntelligenceService Integration with DB & Digital Twin
def test_decision_service_with_db_and_twin(db_session, mock_aws_account, sample_requirements):
    ResourceService.discover_resources_for_account(db_session, mock_aws_account.id, mock_override=True)
    DigitalTwinService.sync_account_digital_twins(db_session, mock_aws_account.id)

    sample_requirements.cloud_account_id = mock_aws_account.id
    response = DecisionIntelligenceService.evaluate_and_recommend(db_session, sample_requirements)

    assert response.decision_id.startswith("dec-")
    assert response.recommended_provider in ("AWS", "Azure", "GCP")
    assert response.final_score > 0
    assert len(response.alternatives) > 0

    # Verify DB persistence
    db_rec = DecisionIntelligenceService.get_decision_by_id(db_session, response.decision_id)
    assert db_rec.application_name == sample_requirements.application_name
    assert db_rec.recommended_provider == response.recommended_provider
