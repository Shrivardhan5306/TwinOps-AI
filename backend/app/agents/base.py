from abc import ABC, abstractmethod
from typing import Optional
from app.schemas.agent import DecisionContext, AgentResult, EvidenceItem, SecurityIssue
from app.agents.llm_client import BaseLLMClient, get_llm_client, sanitize_context
from app.core.logging import logger


class BaseAgent(ABC):
    """
    Common base class for specialized decision-support AI agents.
    Agents evaluate infrastructure independently and must NOT mutate cloud resources.
    """

    def __init__(self, llm_client: Optional[BaseLLMClient] = None):
        self.llm_client = llm_client or get_llm_client()

    @property
    @abstractmethod
    def agent_name(self) -> str:
        """Name of the specialized agent e.g. cost, performance, security, reliability"""
        pass

    @abstractmethod
    async def analyze(self, context: DecisionContext) -> AgentResult:
        """
        Independently analyzes the decision context and returns a structured AgentResult.
        """
        pass

    def calculate_confidence(self, context: DecisionContext) -> float:
        """
        Calculates confidence score between 0.0 and 1.0 based on data completeness.
        Complete data (twins > 0 and topology > 0): ~0.90
        Partial data (twins > 0): ~0.65
        Insufficient data: ~0.30
        """
        twin_count = context.resource_count
        edge_count = len(context.topology_edges)

        if twin_count >= 3 and edge_count >= 2:
            return 0.90
        elif twin_count >= 1:
            return 0.65
        else:
            return 0.30

    def prepare_sanitized_dict(self, context: DecisionContext) -> dict:
        """
        Converts DecisionContext to dict and sanitizes any sensitive credentials.
        """
        raw_dict = context.model_dump()
        return sanitize_context(raw_dict)
