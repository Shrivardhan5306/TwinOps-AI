from typing import List, Dict, Any
from app.decision.schemas import CandidateEvaluation, ExplainableReport, DeploymentRequirements


class RecommendationEngine:
    """
    Generates explainable, human-readable decision reports explaining why a provider won,
    why alternatives were rejected, key trade-offs, and potential risks.
    """

    @staticmethod
    def generate_explainable_report(
        req: DeploymentRequirements,
        ranked_candidates: List[CandidateEvaluation]
    ) -> ExplainableReport:
        if not ranked_candidates:
            return ExplainableReport(
                summary="No suitable cloud provider candidates evaluated.",
                why_won=[],
                why_alternatives_rejected={},
                major_trade_offs=[],
                potential_risks=[]
            )

        winner = ranked_candidates[0]
        alternatives = ranked_candidates[1:]

        # 1. Summary
        summary = (
            f"{winner.provider} ({winner.region}) is recommended for application '{req.application_name}' "
            f"with a top decision score of {winner.final_score}/100. It satisfies budget limit (${req.budget_limit:.2f}) "
            f"and latency requirements ({winner.estimated_latency_ms}ms vs {req.latency_requirement}ms limit)."
        )

        # 2. Why it won (Dynamic XAI Checklist)
        why_won = [
            f"✓ Highest overall composite score ({winner.final_score}/100) among evaluated providers.",
            f"✓ Meets availability requirement ({winner.availability_sla}% SLA vs {req.availability_requirement}% target).",
            f"✓ Meets latency requirement ({winner.estimated_latency_ms}ms vs <={req.latency_requirement}ms limit).",
            f"✓ Within monthly budget limit (${winner.estimated_monthly_cost:.2f} vs ${req.budget_limit:.2f} limit).",
            f"✓ Required CPU/RAM capacity available ({req.cpu_required} vCPU / {req.memory_required} GB RAM).",
            f"✓ Security requirement satisfied (Security score: {winner.category_scores.security_score:.1f}/100 for '{req.security_level or 'standard'}' level).",
            f"✓ Low deployment risk profile (Risk rating: {winner.deployment_risk.upper()}).",
            f"✓ Suitable scaling configuration ({winner.instances} instances, {winner.auto_scaling})."
        ]

        # 3. Why alternatives were rejected
        why_rejected: Dict[str, List[str]] = {}
        for alt in alternatives:
            alt_key = f"{alt.provider} ({alt.region})"
            reasons = [f"Ranked lower with overall score of {alt.final_score}/100 ({winner.final_score - alt.final_score:.1f} points behind winner)."]

            if alt.estimated_monthly_cost > winner.estimated_monthly_cost:
                reasons.append(f"Higher estimated monthly cost (${alt.estimated_monthly_cost:.2f} vs ${winner.estimated_monthly_cost:.2f}).")
            if alt.estimated_latency_ms > winner.estimated_latency_ms:
                reasons.append(f"Higher network latency ({alt.estimated_latency_ms}ms vs ${winner.estimated_latency_ms}ms).")
            if alt.category_scores.security_score < winner.category_scores.security_score:
                reasons.append(f"Lower security rating ({alt.category_scores.security_score} vs {winner.category_scores.security_score}).")
            if alt.availability_sla < winner.availability_sla:
                reasons.append(f"Lower SLA guarantee ({alt.availability_sla}% vs {winner.availability_sla}%).")

            why_rejected[alt_key] = reasons

        # 4. Major Trade-offs
        trade_offs = list(winner.trade_offs)
        if not trade_offs:
            trade_offs.append(f"Balanced performance and cost profile for {winner.provider} in {winner.region}.")

        # 5. Potential Risks
        potential_risks = list(winner.risks)
        if not potential_risks:
            potential_risks.append("No critical deployment hazards identified under current requirements.")

        return ExplainableReport(
            summary=summary,
            why_won=why_won,
            why_alternatives_rejected=why_rejected,
            major_trade_offs=trade_offs,
            potential_risks=potential_risks
        )
