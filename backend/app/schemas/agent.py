from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field


class EvidenceItem(BaseModel):
    source: str = Field(..., description="Source of evidence: digital_twin, knowledge_graph, estimated, etc.")
    field_or_relationship: str = Field(..., description="Field name or graph relationship type")
    value: Any = Field(..., description="Observed value or count")


class SecurityIssue(BaseModel):
    issue_type: str = Field(..., description="Category of security issue")
    severity: str = Field(..., description="Severity level: low, medium, high, critical")
    resource_id: Optional[str] = Field(None, description="Identifier of affected resource")
    description: str = Field(..., description="Detailed explanation of detected security risk")


class DecisionContext(BaseModel):
    request_id: str = Field(..., description="Unique analysis request ID")
    cloud_account_id: int = Field(..., description="Associated cloud account ID")
    candidate_providers: List[str] = Field(default_factory=list, description="Target cloud providers")
    candidate_regions: List[str] = Field(default_factory=list, description="Target cloud regions")
    resource_count: int = Field(0, description="Total number of digital twins evaluated")
    digital_twins: List[Dict[str, Any]] = Field(default_factory=list, description="Digital twin resource metadata")
    topology_edges: List[Dict[str, Any]] = Field(default_factory=list, description="Knowledge graph edges and relationships")
    constraints: Dict[str, Any] = Field(default_factory=dict, description="Evaluation constraints e.g. max_cost, min_reliability")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Additional context metadata")


class AgentResult(BaseModel):
    agent: str = Field(..., description="Agent name: cost, performance, security, reliability")
    score: int = Field(..., ge=0, le=100, description="Evaluation score from 0 (worst) to 100 (best)")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Confidence level based on data completeness")
    recommendation: str = Field(..., description="Actionable domain recommendation")
    reasoning: str = Field(..., description="Concise justification for score and recommendation")
    evidence: List[EvidenceItem] = Field(default_factory=list, description="Traceable evidence items")
    risks: List[str] = Field(default_factory=list, description="Identified risks in domain")
    issues: Optional[List[SecurityIssue]] = Field(None, description="Security issues if applicable")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Agent domain metadata")
    provider: str = Field("mock", description="LLM provider used e.g. mock or openai")
    status: str = Field("success", description="Status: success, partial, insufficient_data, failed")


class AnalysisRequest(BaseModel):
    cloud_account_id: int = Field(..., description="Cloud account ID to analyze")
    candidate_providers: Optional[List[str]] = Field(default=["aws", "azure"], description="Target cloud providers")
    candidate_regions: Optional[List[str]] = Field(default=["us-east-1", "ap-south-1"], description="Target cloud regions")
    constraints: Optional[Dict[str, Any]] = Field(default_factory=dict, description="Evaluation constraints")


class MultiAgentAnalysisResponse(BaseModel):
    request_id: str = Field(..., description="Unique request identifier")
    cloud_account_id: int = Field(..., description="Analyzed cloud account ID")
    status: str = Field(..., description="Overall analysis status: success, partial, failed")
    results: List[AgentResult] = Field(..., description="Structured results from each independent agent")


class AgentHealthResponse(BaseModel):
    status: str = Field("healthy", description="Health status of multi-agent system")
    llm_provider: str = Field(..., description="Configured LLM provider")
    llm_model: str = Field(..., description="Configured LLM model")
    available_agents: List[str] = Field(..., description="List of active specialized agents")
