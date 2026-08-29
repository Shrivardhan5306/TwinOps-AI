from typing import List, Dict, Any, Optional
from app.decision.schemas import DeploymentRequirements, DecisionWeights, CandidateEvaluation
from app.decision.provider_catalog import CloudProviderCandidate, get_candidate_options
from app.decision.evaluator import (
    CostEvaluator,
    PerformanceEvaluator,
    SecurityEvaluator,
    ReliabilityEvaluator,
    SustainabilityEvaluator,
    RiskEvaluator,
    EvaluatorResult
)


class MultiCriteriaDecisionEngine:
    """
    Adaptive Multi-Criteria Scoring Engine for Multi-Cloud Decision Intelligence.
    Uses normalized scoring formula across Cost, Performance, Security, Reliability, Sustainability, and Risk.
    """

    def __init__(self, default_weights: Optional[DecisionWeights] = None):
        self.weights = (default_weights or DecisionWeights()).validate_and_normalize()

    def evaluate_candidate(
        self,
        req: DeploymentRequirements,
        candidate: CloudProviderCandidate,
        twin_context: Optional[Dict[str, Any]] = None
    ) -> CandidateEvaluation:
        # 1. Run category evaluations
        cost_score, est_cost, cost_reason, cost_risks = CostEvaluator.evaluate(req, candidate)
        perf_score, est_lat, perf_reason, perf_risks = PerformanceEvaluator.evaluate(req, candidate)
        sec_score, sec_reason, sec_risks = SecurityEvaluator.evaluate(req, candidate, twin_context)
        rel_score, sla, rel_reason, rel_risks = ReliabilityEvaluator.evaluate(req, candidate)
        sust_score, sust_reason = SustainabilityEvaluator.evaluate(req, candidate)

        # 2. Risk Evaluation & Trade-offs
        risk_score, trade_offs = RiskEvaluator.evaluate(cost_score, perf_score, sec_score, rel_score, sust_score)

        eval_result = EvaluatorResult(
            cost_score=cost_score,
            performance_score=perf_score,
            security_score=sec_score,
            reliability_score=rel_score,
            sustainability_score=sust_score,
            risk_score=risk_score,
            estimated_monthly_cost=est_cost,
            estimated_latency_ms=est_lat,
            availability_sla=sla,
            reasons=[cost_reason, perf_reason, sec_reason, rel_reason, sust_reason],
            risks=cost_risks + perf_risks + sec_risks + rel_risks,
            trade_offs=trade_offs
        )

        # 3. Transparent Decision Scoring Formula:
        # final_score = (cost_score * cost_weight) +
        #               (performance_score * performance_weight) +
        #               (security_score * security_weight) +
        #               (reliability_score * reliability_weight) +
        #               (sustainability_score * sustainability_weight) +
        #               (risk_score * risk_weight)
        w = self.weights
        final_score = (
            (eval_result.cost_score * w.cost) +
            (eval_result.performance_score * w.performance) +
            (eval_result.security_score * w.security) +
            (eval_result.reliability_score * w.reliability) +
            (eval_result.sustainability_score * w.sustainability) +
            (eval_result.risk_score * w.risk)
        )
        final_score = max(0.0, min(100.0, final_score))

        # Compute predicted CPU/memory & instances based on requirements
        inst_count = max(2, int((req.cpu_required / 2.0) + 1))
        strategy = "Kubernetes" if req.cpu_required >= 4 or req.memory_required >= 8 else "Virtual Machines"
        instance_spec = f"{int(req.cpu_required)} vCPU / {int(req.memory_required)} GB RAM"
        db_type = req.database_type or "PostgreSQL"
        db_spec = f"Managed {db_type}"
        lb_spec = f"Enabled ({candidate.provider} Load Balancer)"
        as_spec = f"Enabled (HPA Target 75% CPU, {inst_count}-{inst_count*3} pods)"

        # Predict baseline utilization and success probability
        pred_cpu = round(min(90.0, max(30.0, (req.expected_requests / 500.0) * 35.0 + 40.0)), 1)
        pred_mem = round(min(90.0, max(35.0, (req.memory_required / 16.0) * 30.0 + 35.0)), 1)
        succ_prob = round(max(70.0, min(99.0, final_score * 0.95 + 4.5)), 1)
        risk_lvl = "low" if eval_result.risk_score >= 70 else ("medium" if eval_result.risk_score >= 45 else "high")

        return CandidateEvaluation(
            provider=candidate.provider,
            region=candidate.region,
            final_score=round(final_score, 2),
            estimated_monthly_cost=eval_result.estimated_monthly_cost,
            estimated_latency_ms=round(eval_result.estimated_latency_ms, 1),
            availability_sla=eval_result.availability_sla,
            category_scores=eval_result.to_category_scores(),
            reasons=eval_result.reasons,
            risks=eval_result.risks,
            trade_offs=eval_result.trade_offs,
            deployment_strategy=strategy,
            instances=inst_count,
            instance_configuration=instance_spec,
            database=db_spec,
            load_balancer=lb_spec,
            auto_scaling=as_spec,
            predicted_cpu_utilization=pred_cpu,
            predicted_memory_utilization=pred_mem,
            deployment_success_probability=succ_prob,
            deployment_risk=risk_lvl
        )

    def rank_candidates(
        self,
        req: DeploymentRequirements,
        target_providers: Optional[List[str]] = None,
        twin_context: Optional[Dict[str, Any]] = None
    ) -> List[CandidateEvaluation]:
        providers = target_providers or ["AWS", "Azure", "GCP"]
        candidates = get_candidate_options(providers)

        evaluations = [self.evaluate_candidate(req, candidate, twin_context) for candidate in candidates]
        # Rank descending by final_score
        evaluations.sort(key=lambda e: e.final_score, reverse=True)
        return evaluations
