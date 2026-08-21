import uuid
import asyncio
from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session

from app.models.cloud_account import CloudAccount
from app.services.twin_service import DigitalTwinService
from app.services.knowledge_graph_service import KnowledgeGraphService
from app.agents.base import BaseAgent
from app.agents.cost_agent import CostAgent
from app.agents.performance_agent import PerformanceAgent
from app.agents.security_agent import SecurityAgent
from app.agents.reliability_agent import ReliabilityAgent
from app.schemas.agent import (
    DecisionContext,
    AgentResult,
    MultiAgentAnalysisResponse
)
from app.core.logging import logger


class AgentOrchestrator:
    """
    Orchestrates independent execution of specialized decision-support agents (Cost, Performance, Security, Reliability).
    Does NOT negotiate agent results (negotiation belongs to Phase 5).
    """

    def __init__(self, agents: Optional[List[BaseAgent]] = None):
        self.agents: List[BaseAgent] = agents or [
            CostAgent(),
            PerformanceAgent(),
            SecurityAgent(),
            ReliabilityAgent()
        ]

    def build_context(
        self,
        db: Session,
        account_id: int,
        candidate_providers: Optional[List[str]] = None,
        candidate_regions: Optional[List[str]] = None,
        constraints: Optional[Dict[str, Any]] = None
    ) -> DecisionContext:
        """
        Gathers Digital Twin records and Knowledge Graph topology to build a DecisionContext.
        """
        cloud_account = db.query(CloudAccount).filter(CloudAccount.id == account_id).first()
        if not cloud_account:
            raise ValueError(f"Cloud account with ID {account_id} not found")

        # 1. Fetch Digital Twins
        twins = DigitalTwinService.get_digital_twins(db, cloud_account_id=account_id)
        twins_dict = [
            {
                "id": t.id,
                "resource_id": t.resource_id,
                "provider": t.provider,
                "resource_type": t.resource_type,
                "name": t.name,
                "region": t.region,
                "status": t.status,
                "configuration": t.configuration or {},
                "twin_metadata": t.twin_metadata or {}
            }
            for t in twins
        ]

        # 2. Fetch Knowledge Graph topology
        kg_response = KnowledgeGraphService.get_account_graph(db, account_id=account_id)
        topology_edges = [edge.model_dump() for edge in kg_response.edges]

        request_id = f"req-{uuid.uuid4().hex[:8]}"

        providers = candidate_providers or [cloud_account.provider]
        regions = candidate_regions or [twins[0].region if twins else "us-east-1"]

        return DecisionContext(
            request_id=request_id,
            cloud_account_id=account_id,
            candidate_providers=providers,
            candidate_regions=regions,
            resource_count=len(twins_dict),
            digital_twins=twins_dict,
            topology_edges=topology_edges,
            constraints=constraints or {"max_cost": 500, "min_reliability": 80},
            metadata={"cloud_account_name": cloud_account.account_name}
        )

    async def _safe_run_agent(self, agent: BaseAgent, context: DecisionContext) -> AgentResult:
        """
        Executes a single agent safely catching exceptions so one agent failure does not crash the system.
        """
        try:
            logger.info(f"[Orchestrator] Executing agent '{agent.agent_name}'")
            return await agent.analyze(context)
        except Exception as e:
            logger.error(f"[Orchestrator] Agent '{agent.agent_name}' failed: {str(e)}")
            return AgentResult(
                agent=agent.agent_name,
                score=0,
                confidence=0.0,
                recommendation=f"Agent '{agent.agent_name}' encountered an internal analysis error.",
                reasoning=f"Error: {str(e)}",
                evidence=[],
                risks=[f"Analysis failed: {str(e)}"],
                provider=agent.llm_client.provider_name,
                status="failed"
            )

    async def run_all_agents(self, context: DecisionContext) -> List[AgentResult]:
        """
        Executes all specialized agents concurrently.
        """
        tasks = [self._safe_run_agent(agent, context) for agent in self.agents]
        results = await asyncio.gather(*tasks)
        return list(results)

    async def run_single_agent(self, agent_name: str, context: DecisionContext) -> AgentResult:
        """
        Executes a specific agent by name.
        """
        target_agent = next((a for a in self.agents if a.agent_name == agent_name.lower()), None)
        if not target_agent:
            raise ValueError(f"Agent with name '{agent_name}' not found")
        return await self._safe_run_agent(target_agent, context)

    async def run_analysis_for_account(
        self,
        db: Session,
        account_id: int,
        candidate_providers: Optional[List[str]] = None,
        candidate_regions: Optional[List[str]] = None,
        constraints: Optional[Dict[str, Any]] = None
    ) -> MultiAgentAnalysisResponse:
        """
        Full orchestration flow: builds DecisionContext, runs all agents concurrently, and aggregates results.
        """
        context = self.build_context(
            db=db,
            account_id=account_id,
            candidate_providers=candidate_providers,
            candidate_regions=candidate_regions,
            constraints=constraints
        )

        results = await self.run_all_agents(context)

        # Determine overall analysis status
        failed_count = sum(1 for r in results if r.status == "failed")
        if failed_count == 0:
            overall_status = "success"
        elif failed_count < len(results):
            overall_status = "partial"
        else:
            overall_status = "failed"

        return MultiAgentAnalysisResponse(
            request_id=context.request_id,
            cloud_account_id=account_id,
            status=overall_status,
            results=results
        )
