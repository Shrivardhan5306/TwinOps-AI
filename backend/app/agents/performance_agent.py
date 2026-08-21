from typing import List, Dict, Any
from app.agents.base import BaseAgent
from app.schemas.agent import DecisionContext, AgentResult, EvidenceItem
from app.core.logging import logger


class PerformanceAgent(BaseAgent):
    """
    Evaluates infrastructure performance posture, latency considerations, and capacity distribution.
    Does NOT mutate cloud resources.
    """

    @property
    def agent_name(self) -> str:
        return "performance"

    async def analyze(self, context: DecisionContext) -> AgentResult:
        logger.info(f"[PerformanceAgent] Starting analysis for request {context.request_id}")

        if context.resource_count == 0:
            return AgentResult(
                agent=self.agent_name,
                score=50,
                confidence=0.30,
                recommendation="Insufficient infrastructure data discovered for performance analysis.",
                reasoning="No digital twin nodes available in current context.",
                evidence=[EvidenceItem(source="digital_twin", field_or_relationship="resource_count", value=0)],
                risks=["Performance bottlenecks cannot be analyzed without resource topology"],
                provider=self.llm_client.provider_name,
                status="insufficient_data"
            )

        sanitized_dict = self.prepare_sanitized_dict(context)

        # 1. LLM / Mock call
        await self.llm_client.analyze(self.agent_name, sanitized_dict)

        # 2. Heuristic domain evaluation
        compute_count = sum(1 for t in context.digital_twins if t.get("resource_type") in ("ec2_instance", "virtual_machine"))
        lb_count = sum(1 for t in context.digital_twins if t.get("resource_type") in ("load_balancer", "alb", "application_gateway"))
        subnet_count = sum(1 for t in context.digital_twins if t.get("resource_type") in ("subnet",))

        # Base score 70, +15 for load balancing, +10 for multi-subnet
        performance_score = 70
        if lb_count > 0:
            performance_score += 15
        if subnet_count >= 2:
            performance_score += 10
        performance_score = min(98, performance_score)

        confidence = self.calculate_confidence(context)

        candidate_regions = context.candidate_regions or ["us-east-1"]
        primary_region = candidate_regions[0]

        evidence: List[EvidenceItem] = [
            EvidenceItem(source="digital_twin", field_or_relationship="compute_instance_count", value=compute_count),
            EvidenceItem(source="digital_twin", field_or_relationship="load_balancer_count", value=lb_count),
            EvidenceItem(source="digital_twin", field_or_relationship="subnet_count", value=subnet_count),
            EvidenceItem(source="knowledge_graph", field_or_relationship="topology_edge_count", value=len(context.topology_edges))
        ]

        recommendation = (
            f"Deploy primary workloads in '{primary_region}' with load balancing enabled. "
            "Ensure auto-scaling group thresholds are configured for peak compute demand."
        )
        reasoning = (
            f"Topology analysis indicates {compute_count} compute instance(s) and {lb_count} load balancer(s). "
            f"Expected performance score is {performance_score}/100."
        )

        risks = []
        if lb_count == 0 and compute_count > 1:
            risks.append("Multiple compute instances without a load balancer may lead to uneven traffic distribution")
        if subnet_count <= 1:
            risks.append("Single subnet topology limits network throughput isolation")

        return AgentResult(
            agent=self.agent_name,
            score=performance_score,
            confidence=confidence,
            recommendation=recommendation,
            reasoning=reasoning,
            evidence=evidence,
            risks=risks,
            metadata={"primary_region": primary_region, "has_load_balancer": lb_count > 0},
            provider=self.llm_client.provider_name,
            status="success"
        )
