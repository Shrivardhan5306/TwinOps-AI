from typing import List, Dict, Any
from app.agents.base import BaseAgent
from app.schemas.agent import DecisionContext, AgentResult, EvidenceItem
from app.core.logging import logger


class ReliabilityAgent(BaseAgent):
    """
    Evaluates infrastructure availability, single points of failure (SPOFs), and fault tolerance.
    Does NOT mutate cloud resources.
    """

    @property
    def agent_name(self) -> str:
        return "reliability"

    async def analyze(self, context: DecisionContext) -> AgentResult:
        logger.info(f"[ReliabilityAgent] Starting analysis for request {context.request_id}")

        if context.resource_count == 0:
            return AgentResult(
                agent=self.agent_name,
                score=50,
                confidence=0.30,
                recommendation="Insufficient infrastructure topology data to evaluate reliability.",
                reasoning="No digital twin resources found in target context.",
                evidence=[EvidenceItem(source="digital_twin", field_or_relationship="resource_count", value=0)],
                risks=["Reliability hazards cannot be detected without infrastructure topology"],
                provider=self.llm_client.provider_name,
                status="insufficient_data"
            )

        sanitized_dict = self.prepare_sanitized_dict(context)

        # 1. LLM / Mock call
        await self.llm_client.analyze(self.agent_name, sanitized_dict)

        # 2. Heuristic reliability evaluation
        db_twins = [t for t in context.digital_twins if t.get("resource_type") in ("rds", "database", "sql")]
        ec2_twins = [t for t in context.digital_twins if t.get("resource_type") in ("ec2_instance", "virtual_machine")]
        subnets = [t for t in context.digital_twins if t.get("resource_type") in ("subnet",)]

        risks: List[str] = []
        reliability_score = 90

        # SPOF Check 1: Standalone single database
        if len(db_twins) == 1:
            reliability_score -= 15
            risks.append("Single database instance creates a potential single point of failure (SPOF)")

        # SPOF Check 2: Single compute instance
        if len(ec2_twins) == 1:
            reliability_score -= 10
            risks.append("Single compute instance lacks high-availability redundancy")

        # SPOF Check 3: Single subnet (no multi-AZ deployment)
        if len(subnets) <= 1:
            reliability_score -= 10
            risks.append("Single subnet topology limits multi-AZ failover capability")

        reliability_score = max(25, min(95, reliability_score))
        confidence = self.calculate_confidence(context)

        evidence: List[EvidenceItem] = [
            EvidenceItem(source="knowledge_graph", field_or_relationship="database_count", value=len(db_twins)),
            EvidenceItem(source="digital_twin", field_or_relationship="compute_instance_count", value=len(ec2_twins)),
            EvidenceItem(source="knowledge_graph", field_or_relationship="subnet_count", value=len(subnets)),
            EvidenceItem(source="knowledge_graph", field_or_relationship="dependency_chain_length", value=len(context.topology_edges))
        ]

        recommendation = (
            "Implement multi-AZ database replication, deploy compute instances across multiple availability zones "
            "behind an automated load balancer, and schedule automated snapshot backups."
        )
        reasoning = (
            f"Infrastructure redundancy analysis identified {len(risks)} reliability risk(s). "
            f"Overall reliability score is {reliability_score}/100."
        )

        return AgentResult(
            agent=self.agent_name,
            score=reliability_score,
            confidence=confidence,
            recommendation=recommendation,
            reasoning=reasoning,
            evidence=evidence,
            risks=risks,
            metadata={"database_count": len(db_twins), "is_single_point_of_failure": len(db_twins) == 1},
            provider=self.llm_client.provider_name,
            status="success"
        )
