from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field, field_validator


class DeploymentRequirements(BaseModel):
    application_name: str = Field(..., description="Name of application to deploy")
    cpu_required: float = Field(..., ge=0.5, description="Required CPU cores")
    memory_required: float = Field(..., ge=0.5, description="Required RAM in GB")
    storage_required: float = Field(..., ge=1.0, description="Required disk storage in GB")
    expected_requests: int = Field(100, ge=1, description="Expected requests per minute")
    latency_requirement: float = Field(100.0, gt=0.0, description="Maximum acceptable latency in ms")
    availability_requirement: float = Field(99.9, ge=90.0, le=99.999, description="Target availability SLA percentage")
    budget_limit: float = Field(500.0, gt=0.0, description="Maximum monthly budget in USD")
    preferred_region: Optional[str] = Field(None, description="Preferred cloud region e.g. us-east-1, ap-south-1")
    security_level: Optional[str] = Field("standard", description="Security level requirement: standard, high, critical")
    sustainability_priority: Optional[str] = Field("medium", description="Sustainability priority: low, medium, high")
    cloud_account_id: Optional[int] = Field(None, description="Optional existing cloud account ID for Digital Twin context")


class DecisionWeights(BaseModel):
    cost: float = Field(0.20, ge=0.0, le=1.0)
    performance: float = Field(0.25, ge=0.0, le=1.0)
    security: float = Field(0.20, ge=0.0, le=1.0)
    reliability: float = Field(0.20, ge=0.0, le=1.0)
    sustainability: float = Field(0.10, ge=0.0, le=1.0)
    risk: float = Field(0.05, ge=0.0, le=1.0)

    def validate_and_normalize(self) -> "DecisionWeights":
        total = self.cost + self.performance + self.security + self.reliability + self.sustainability + self.risk
        if total <= 0:
            raise ValueError("Total weights sum must be greater than zero")
        if abs(total - 1.0) > 1e-4:
            return DecisionWeights(
                cost=self.cost / total,
                performance=self.performance / total,
                security=self.security / total,
                reliability=self.reliability / total,
                sustainability=self.sustainability / total,
                risk=self.risk / total,
            )
        return self


class CategoryScores(BaseModel):
    cost_score: float = Field(..., ge=0.0, le=100.0)
    performance_score: float = Field(..., ge=0.0, le=100.0)
    security_score: float = Field(..., ge=0.0, le=100.0)
    reliability_score: float = Field(..., ge=0.0, le=100.0)
    sustainability_score: float = Field(..., ge=0.0, le=100.0)
    risk_score: float = Field(..., ge=0.0, le=100.0)


class CandidateEvaluation(BaseModel):
    provider: str = Field(..., description="Cloud provider name: AWS, Azure, GCP")
    region: str = Field(..., description="Target cloud region")
    final_score: float = Field(..., ge=0.0, le=100.0, description="Weighted composite decision score")
    estimated_monthly_cost: float = Field(..., description="Estimated monthly cost in USD")
    estimated_latency_ms: float = Field(..., description="Estimated baseline network latency in ms")
    availability_sla: float = Field(..., description="Provider region SLA percentage")
    category_scores: CategoryScores = Field(..., description="Individual category scores (0-100)")
    reasons: List[str] = Field(default_factory=list, description="Category-level justifications")
    risks: List[str] = Field(default_factory=list, description="Identified risks for candidate")
    trade_offs: List[str] = Field(default_factory=list, description="Key trade-offs")


class ExplainableReport(BaseModel):
    summary: str = Field(..., description="Concise human-readable recommendation summary")
    why_won: List[str] = Field(..., description="Reasons why recommended option achieved highest score")
    why_alternatives_rejected: Dict[str, List[str]] = Field(..., description="Explanation of why alternatives ranked lower")
    major_trade_offs: List[str] = Field(..., description="Major trade-offs involved in recommendation")
    potential_risks: List[str] = Field(..., description="Potential operational or financial risks")


class DecisionRequest(BaseModel):
    requirements: DeploymentRequirements
    weights: Optional[DecisionWeights] = Field(default_factory=DecisionWeights)
    candidate_providers: Optional[List[str]] = Field(default=["AWS", "Azure", "GCP"])


class DecisionResponse(BaseModel):
    decision_id: str
    application_name: str
    cloud_account_id: Optional[int] = None
    recommended_provider: str
    recommended_region: str
    final_score: float
    weights_used: DecisionWeights
    category_scores: CategoryScores
    alternatives: List[CandidateEvaluation]
    explanation: ExplainableReport
    decision_timestamp: str


class RankingResponse(BaseModel):
    decision_id: str
    application_name: str
    rankings: List[CandidateEvaluation]
