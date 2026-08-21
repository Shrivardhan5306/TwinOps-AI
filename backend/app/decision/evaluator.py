from typing import Dict, Any, List, Tuple, Optional
from app.decision.schemas import DeploymentRequirements, CategoryScores
from app.decision.provider_catalog import CloudProviderCandidate


class EvaluatorResult:
    """
    Holds individual score evaluations and justifications for a candidate.
    """
    def __init__(
        self,
        cost_score: float,
        performance_score: float,
        security_score: float,
        reliability_score: float,
        sustainability_score: float,
        risk_score: float,
        estimated_monthly_cost: float,
        estimated_latency_ms: float,
        availability_sla: float,
        reasons: List[str],
        risks: List[str],
        trade_offs: List[str]
    ):
        self.cost_score = max(0.0, min(100.0, cost_score))
        self.performance_score = max(0.0, min(100.0, performance_score))
        self.security_score = max(0.0, min(100.0, security_score))
        self.reliability_score = max(0.0, min(100.0, reliability_score))
        self.sustainability_score = max(0.0, min(100.0, sustainability_score))
        self.risk_score = max(0.0, min(100.0, risk_score))
        self.estimated_monthly_cost = estimated_monthly_cost
        self.estimated_latency_ms = estimated_latency_ms
        self.availability_sla = availability_sla
        self.reasons = reasons
        self.risks = risks
        self.trade_offs = trade_offs

    def to_category_scores(self) -> CategoryScores:
        return CategoryScores(
            cost_score=round(self.cost_score, 2),
            performance_score=round(self.performance_score, 2),
            security_score=round(self.security_score, 2),
            reliability_score=round(self.reliability_score, 2),
            sustainability_score=round(self.sustainability_score, 2),
            risk_score=round(self.risk_score, 2)
        )


class CostEvaluator:
    @staticmethod
    def evaluate(req: DeploymentRequirements, candidate: CloudProviderCandidate) -> Tuple[float, float, str, List[str]]:
        est_cost = candidate.estimate_monthly_cost(req.cpu_required, req.memory_required, req.storage_required)
        budget = req.budget_limit

        if est_cost <= budget:
            score = max(50.0, 100.0 - ((est_cost / budget) * 45.0))
            reason = f"Estimated monthly cost ${est_cost:.2f} is within budget limit ${budget:.2f}."
            risks = []
        else:
            overrun_pct = ((est_cost - budget) / budget) * 100.0
            score = max(5.0, 50.0 - (overrun_pct * 0.8))
            reason = f"Estimated monthly cost ${est_cost:.2f} exceeds budget limit of ${budget:.2f} by {overrun_pct:.1f}%."
            risks = [f"Budget overrun hazard: ${est_cost - budget:.2f}/month above limit"]

        return score, est_cost, reason, risks


class PerformanceEvaluator:
    @staticmethod
    def evaluate(req: DeploymentRequirements, candidate: CloudProviderCandidate) -> Tuple[float, float, str, List[str]]:
        lat_req = req.latency_requirement
        est_lat = candidate.base_latency_ms

        if req.preferred_region and req.preferred_region.lower() in candidate.region.lower():
            est_lat *= 0.8  # Region proximity bonus

        # Latency score calculation
        if est_lat <= lat_req:
            lat_score = max(60.0, 100.0 - ((est_lat / lat_req) * 35.0))
        else:
            lat_score = max(10.0, 60.0 - (((est_lat - lat_req) / lat_req) * 50.0))

        # Bandwidth / Capacity score
        bw_score = min(100.0, (candidate.network_bandwidth_gbps / 10.0) * 85.0)

        perf_score = (lat_score * 0.7) + (bw_score * 0.3)
        reason = f"Expected latency of {est_lat:.1f}ms satisfies requirement of <={lat_req}ms with {candidate.network_bandwidth_gbps}Gbps network capacity."

        risks = []
        if est_lat > lat_req:
            risks.append(f"Latency requirement breached: {est_lat:.1f}ms exceeds target {lat_req:.1f}ms")

        return perf_score, est_lat, reason, risks


class SecurityEvaluator:
    @staticmethod
    def evaluate(req: DeploymentRequirements, candidate: CloudProviderCandidate, twin_context: Optional[Dict[str, Any]] = None) -> Tuple[float, str, List[str]]:
        base_sec = candidate.security_rating
        sec_level = (req.security_level or "standard").lower()

        penalty = 0.0
        if sec_level == "critical":
            required_rating = 90.0
            if base_sec < required_rating:
                penalty = (required_rating - base_sec) * 2.5
        elif sec_level == "high":
            required_rating = 88.0
            if base_sec < required_rating:
                penalty = (required_rating - base_sec) * 1.5

        sec_score = max(10.0, base_sec - penalty)
        reason = f"{candidate.provider} {candidate.region} achieves security rating {sec_score:.1f}/100 for {sec_level} compliance level."

        risks = []
        if penalty > 0:
            risks.append(f"Security rating {base_sec} falls below strict threshold for '{sec_level}' security level")

        return sec_score, reason, risks


class ReliabilityEvaluator:
    @staticmethod
    def evaluate(req: DeploymentRequirements, candidate: CloudProviderCandidate) -> Tuple[float, float, str, List[str]]:
        sla = candidate.availability_sla
        target_sla = req.availability_requirement

        if sla >= target_sla:
            rel_score = max(70.0, 100.0 - ((100.0 - sla) * 200.0))
            reason = f"Availability SLA of {sla}% satisfies target availability requirement of {target_sla}%."
            risks = []
        else:
            rel_score = max(10.0, 70.0 - ((target_sla - sla) * 100.0))
            reason = f"Availability SLA {sla}% is below target availability requirement of {target_sla}%."
            risks = [f"Availability SLA gap: {sla}% is less than target {target_sla}%"]

        return rel_score, sla, reason, risks


class SustainabilityEvaluator:
    @staticmethod
    def evaluate(req: DeploymentRequirements, candidate: CloudProviderCandidate) -> Tuple[float, str]:
        sust_rating = candidate.sustainability_rating
        priority = (req.sustainability_priority or "medium").lower()

        multiplier = 1.0
        if priority == "high":
            multiplier = 1.1
        elif priority == "low":
            multiplier = 0.9

        sust_score = max(10.0, min(100.0, sust_rating * multiplier))
        reason = f"Sustainability score {sust_score:.1f}/100 based on provider carbon efficiency rating for priority '{priority}'."
        return sust_score, reason


class RiskEvaluator:
    @staticmethod
    def evaluate(
        cost_score: float,
        perf_score: float,
        sec_score: float,
        rel_score: float,
        sust_score: float
    ) -> Tuple[float, List[str]]:
        """
        Calculates Risk Score between 0 and 100.
        Note: High Risk Score = LOW overall deployment risk (100 = safest).
        """
        # Risk score is weighted composite of safety across categories
        weighted_safety = (cost_score * 0.3) + (perf_score * 0.3) + (sec_score * 0.2) + (rel_score * 0.2)
        risk_score = max(5.0, min(100.0, weighted_safety))

        trade_offs = []
        if cost_score > 80 and perf_score < 70:
            trade_offs.append("Cost savings chosen at the expense of peak performance")
        if perf_score > 85 and cost_score < 60:
            trade_offs.append("High performance achieved with premium infrastructure cost")
        if sust_score > 85 and cost_score < 70:
            trade_offs.append("Green energy region chosen with slightly higher baseline pricing")

        return risk_score, trade_offs
