from typing import List, Dict, Any
from app.agents.base import BaseAgent
from app.schemas.agent import DecisionContext, AgentResult, EvidenceItem
from app.core.logging import logger

ESTIMATED_MONTHLY_RATES: Dict[str, float] = {
    "ec2_instance": 35.0,
    "virtual_machine": 40.0,
    "s3_bucket": 5.0,
    "storage_account": 5.0,
    "rds": 60.0,
    "sql_database": 65.0,
    "load_balancer": 20.0,
    "application_gateway": 25.0,
    "vpc": 0.0,
    "virtual_network": 0.0,
    "subnet": 0.0,
    "security_group": 0.0
}


class CostAgent(BaseAgent):
    """
    Evaluates infrastructure cost efficiency and provides optimization recommendations.
    Does NOT mutate cloud resources.
    """

    @property
    def agent_name(self) -> str:
        return "cost"

    async def analyze(self, context: DecisionContext) -> AgentResult:
        logger.info(f"[CostAgent] Starting analysis for request {context.request_id}")

        if context.resource_count == 0:
            return AgentResult(
                agent=self.agent_name,
                score=50,
                confidence=0.30,
                recommendation="Insufficient infrastructure resources discovered for cost evaluation.",
                reasoning="No digital twins exist in the current account context.",
                evidence=[EvidenceItem(source="digital_twin", field_or_relationship="resource_count", value=0)],
                risks=["Cost estimates cannot be determined without discovered resources"],
                provider=self.llm_client.provider_name,
                status="insufficient_data"
            )

        sanitized_dict = self.prepare_sanitized_dict(context)

        # 1. Query LLM or Mock Client
        llm_resp = await self.llm_client.analyze(self.agent_name, sanitized_dict)

        # 2. Heuristic domain evaluation based on Digital Twin & Knowledge Graph context
        estimated_monthly_cost = 0.0
        resource_breakdown: Dict[str, int] = {}

        for twin in context.digital_twins:
            res_type = twin.get("resource_type", "unknown")
            resource_breakdown[res_type] = resource_breakdown.get(res_type, 0) + 1
            estimated_monthly_cost += ESTIMATED_MONTHLY_RATES.get(res_type, 15.0)

        max_cost_constraint = context.constraints.get("max_cost", 500.0)

        # Calculate Cost Score: 100 is best (lowest cost relative to budget)
        if max_cost_constraint > 0:
            cost_ratio = estimated_monthly_cost / max_cost_constraint
            cost_score = max(10, min(95, int(100 - (cost_ratio * 40))))
        else:
            cost_score = 80

        confidence = self.calculate_confidence(context)

        # Build evidence items
        evidence: List[EvidenceItem] = [
            EvidenceItem(
                source="digital_twin",
                field_or_relationship="resource_count",
                value=context.resource_count
            ),
            EvidenceItem(
                source="estimated",
                field_or_relationship="estimated_monthly_cost_usd",
                value=round(estimated_monthly_cost, 2)
            ),
            EvidenceItem(
                source="digital_twin",
                field_or_relationship="resource_type_breakdown",
                value=resource_breakdown
            )
        ]

        if "max_cost" in context.constraints:
            evidence.append(EvidenceItem(
                source="constraints",
                field_or_relationship="max_cost_limit",
                value=max_cost_constraint
            ))

        target_region = context.candidate_regions[0] if context.candidate_regions else "us-east-1"
        recommendation = (
            f"Estimated monthly cost is ${estimated_monthly_cost:.2f} USD in region '{target_region}'. "
            "Consider leveraging spot instances for non-critical workloads and right-sizing idle compute."
        )
        reasoning = (
            f"The candidate infrastructure consists of {context.resource_count} resource(s) with an "
            f"estimated baseline cost of ${estimated_monthly_cost:.2f}/month. Cost efficiency score is {cost_score}/100."
        )

        risks = []
        if estimated_monthly_cost > max_cost_constraint:
            risks.append(f"Estimated cost ${estimated_monthly_cost:.2f} exceeds budget limit of ${max_cost_constraint:.2f}")
        if resource_breakdown.get("ec2_instance", 0) > 4 or resource_breakdown.get("virtual_machine", 0) > 4:
            risks.append("High compute instance count may lead to unoptimized idle resource costs")

        return AgentResult(
            agent=self.agent_name,
            score=cost_score,
            confidence=confidence,
            recommendation=recommendation,
            reasoning=reasoning,
            evidence=evidence,
            risks=risks,
            metadata={"estimated_monthly_cost_usd": round(estimated_monthly_cost, 2), "pricing_source": "estimated"},
            provider=self.llm_client.provider_name,
            status="success"
        )
