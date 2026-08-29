from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field, model_validator


class DeploymentRequirements(BaseModel):
    application_name: str = Field("TwinOps Application", description="Name of application to deploy")
    cpu_required: float = Field(4.0, ge=0.1, description="Required CPU cores")
    memory_required: float = Field(8.0, ge=0.1, description="Required RAM in GB")
    storage_required: float = Field(100.0, ge=1.0, description="Required disk storage in GB")
    expected_requests: int = Field(100, ge=1, description="Expected requests per minute")
    latency_requirement: float = Field(100.0, gt=0.0, description="Maximum acceptable latency in ms")
    availability_requirement: float = Field(99.9, ge=90.0, le=99.999, description="Target availability SLA percentage")
    budget_limit: float = Field(500.0, gt=0.0, description="Maximum monthly budget in USD")
    preferred_region: Optional[str] = Field(None, description="Preferred cloud region e.g. us-east-1, ap-south-1")
    security_level: Optional[str] = Field("standard", description="Security level requirement: standard, high, critical")
    sustainability_priority: Optional[str] = Field("medium", description="Sustainability priority: low, medium, high")
    database_type: Optional[str] = Field("PostgreSQL", description="Required database engine e.g. PostgreSQL, MySQL, Redis")
    cloud_account_id: Optional[int] = Field(None, description="Optional existing cloud account ID for Digital Twin context")

    # Specification Input Field Aliases / Optional Properties
    application_type: Optional[str] = Field(None, description="Alias for application_name")
    expected_users: Optional[int] = Field(None, description="Expected concurrent users")
    traffic_rps: Optional[int] = Field(None, description="Expected traffic requests per second")
    cpu_cores: Optional[float] = Field(None, description="Alias for cpu_required")
    ram_gb: Optional[float] = Field(None, description="Alias for memory_required")
    storage_gb: Optional[float] = Field(None, description="Alias for storage_required")
    database: Optional[str] = Field(None, description="Alias for database_type")
    max_latency_ms: Optional[float] = Field(None, description="Alias for latency_requirement")
    monthly_budget: Optional[float] = Field(None, description="Alias for budget_limit")
    security_requirement: Optional[str] = Field(None, description="Alias for security_level")
    deployment_preference: Optional[str] = Field(None, description="Alias for preferred_region/multi-cloud")

    @model_validator(mode="before")
    @classmethod
    def preprocess_and_alias_inputs(cls, data: Any) -> Any:
        if isinstance(data, dict):
            # 1. Alias mappings
            if "application_type" in data and ("application_name" not in data or not data["application_name"]):
                data["application_name"] = data["application_type"]
            if "cpu_cores" in data and ("cpu_required" not in data or data["cpu_required"] is None):
                data["cpu_required"] = float(data["cpu_cores"])
            if "ram_gb" in data and ("memory_required" not in data or data["memory_required"] is None):
                data["memory_required"] = float(data["ram_gb"])
            if "storage_gb" in data and ("storage_required" not in data or data["storage_required"] is None):
                data["storage_required"] = float(data["storage_gb"])
            if "database" in data and ("database_type" not in data or not data["database_type"]):
                data["database_type"] = data["database"]
            if "max_latency_ms" in data and ("latency_requirement" not in data or data["latency_requirement"] is None):
                data["latency_requirement"] = float(data["max_latency_ms"])
            if "security_requirement" in data and ("security_level" not in data or not data["security_level"]):
                data["security_level"] = data["security_requirement"]
            if "deployment_preference" in data and ("preferred_region" not in data or not data["preferred_region"]):
                pref = str(data["deployment_preference"]).lower()
                if pref not in ["multi-cloud", "any", "hybrid"]:
                    data["preferred_region"] = data["deployment_preference"]

            # 2. Traffic RPS to RPM conversion
            if "traffic_rps" in data and ("expected_requests" not in data or data["expected_requests"] == 100):
                data["expected_requests"] = int(data["traffic_rps"]) * 60

            # 3. Monthly budget & INR currency conversion (1 USD ≈ 85 INR)
            if "monthly_budget" in data and ("budget_limit" not in data or data["budget_limit"] == 500.0):
                val = float(data["monthly_budget"])
                if val > 5000:
                    val = val / 85.0
                data["budget_limit"] = round(val, 2)
            elif "budget_limit" in data and data["budget_limit"] is not None:
                val = float(data["budget_limit"])
                if val > 5000:
                    data["budget_limit"] = round(val / 85.0, 2)

        return data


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

    # Architecture & Prediction details
    deployment_strategy: str = Field("Kubernetes", description="Recommended deployment strategy")
    instances: int = Field(3, description="Recommended instance/pod count")
    instance_configuration: str = Field("8 vCPU / 16 GB RAM", description="Recommended compute configuration")
    database: str = Field("Managed PostgreSQL", description="Recommended database service")
    load_balancer: str = Field("Enabled (Application Load Balancer)", description="Load balancer setting")
    auto_scaling: str = Field("Enabled (HPA Target 75% CPU)", description="Auto scaling configuration")
    predicted_cpu_utilization: float = Field(68.5, description="Predicted CPU utilization percentage")
    predicted_memory_utilization: float = Field(62.0, description="Predicted memory utilization percentage")
    deployment_success_probability: float = Field(94.5, description="Estimated deployment success probability %")
    deployment_risk: str = Field("low", description="Deployment risk level: low, medium, high")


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


class CloudComparisonRow(BaseModel):
    parameter: str
    aws: str
    azure: str
    gcp: str


class MultiCloudComparison(BaseModel):
    winning_provider: str
    winning_region: str
    overall_score: str
    comparison_table: List[CloudComparisonRow]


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

    # Extended Specification Outputs
    deployment_strategy: str = Field("Kubernetes", description="Deployment strategy")
    instances: int = Field(3, description="Recommended instances count")
    instance_configuration: str = Field("8 vCPU / 16 GB RAM", description="Instance configuration specs")
    database: str = Field("Managed PostgreSQL", description="Database engine")
    load_balancer: str = Field("Enabled (Application Load Balancer)", description="Load Balancer status")
    auto_scaling: str = Field("Enabled (HPA Target 75% CPU)", description="Auto Scaling policy")

    estimated_monthly_cost: float = Field(..., description="Estimated monthly cost in USD")
    expected_latency_ms: float = Field(..., description="Expected latency in ms")
    expected_availability: float = Field(..., description="Expected availability SLA %")
    predicted_cpu: float = Field(68.5, description="Predicted CPU utilization %")
    predicted_memory: float = Field(62.0, description="Predicted memory utilization %")
    deployment_success_probability: float = Field(94.5, description="Deployment success probability %")
    deployment_risk: str = Field("low", description="Deployment risk level")
    sustainability_score: float = Field(85.0, description="Carbon/sustainability score")
    overall_score: float = Field(..., description="Overall decision score out of 100")
    confidence: float = Field(0.92, description="Recommendation confidence score (0-1)")

    data_origin_labels: Dict[str, str] = Field(
        default_factory=lambda: {
            "estimated_monthly_cost": "STATIC_CATALOG",
            "expected_latency_ms": "STATIC_CATALOG",
            "expected_availability": "PROVIDER_SLA",
            "predicted_cpu": "SIMULATED",
            "predicted_memory": "SIMULATED",
            "deployment_success_probability": "MODEL_PREDICTION",
            "deployment_risk": "MODEL_PREDICTION",
            "digital_twin_state": "DATABASE",
            "graph_topology": "NEO4J"
        },
        description="Clear classification of data sources for transparency"
    )

    deployment_plan: Dict[str, Any] = Field(
        default_factory=lambda: {
            "flow": [
                "Application",
                "Load Balancer",
                "Kubernetes Cluster",
                "Application Pods",
                "Managed PostgreSQL",
                "Object Storage",
                "Monitoring",
                "Auto Scaling"
            ],
            "steps": [
                {"step": 1, "name": "Provision VPC & Subnets", "status": "planned"},
                {"step": 2, "name": "Deploy Kubernetes Cluster (EKS/AKS/GKE)", "status": "planned"},
                {"step": 3, "name": "Create Managed Database Instance", "status": "planned"},
                {"step": 4, "name": "Deploy Application Pods & HPA Auto Scaler", "status": "planned"},
                {"step": 5, "name": "Configure Load Balancer & TLS Certificates", "status": "planned"}
            ]
        },
        description="Structured deployment flow representation"
    )

    comparison_matrix: Optional[MultiCloudComparison] = Field(None, description="Multi-cloud comparative matrix")
    iac_plan: Optional[Dict[str, Any]] = Field(None, description="Reviewable Terraform-ready IaC specification")


class RankingResponse(BaseModel):
    decision_id: str
    application_name: str
    rankings: List[CandidateEvaluation]


class SimulationRequest(BaseModel):
    traffic_increase_pct: float = Field(200.0, ge=0.0, description="Percentage increase in traffic (e.g. 200%)")
    cloud_account_id: Optional[int] = Field(None, description="Cloud account ID for digital twin simulation context")
    current_instances: int = Field(3, ge=1, description="Current baseline instance count")
    current_cpu_utilization: float = Field(68.0, ge=0.0, le=100.0, description="Current CPU utilization %")
    current_memory_utilization: float = Field(62.0, ge=0.0, le=100.0, description="Current memory utilization %")


class SimulationResponse(BaseModel):
    scenario: str = Field(..., description="Scenario description")
    traffic_increase_pct: float = Field(..., description="Traffic increase percentage")
    before: Dict[str, Any] = Field(..., description="Baseline state metrics before simulation")
    prediction: Dict[str, Any] = Field(..., description="Predicted state under stress before scaling")
    recommended_action: str = Field(..., description="Automated mitigation action")
    after_scaling: Dict[str, Any] = Field(..., description="Predicted state after applying scaling action")
    data_origin: str = Field("SIMULATED", description="Data origin label")
    updated_digital_twin_state: Dict[str, Any] = Field(..., description="Simulated Digital Twin state update")


class IaCPlanResponse(BaseModel):
    decision_id: str
    provider: str
    region: str
    iac_format: str = "Terraform HCL"
    main_tf: str
    variables_tf: str
    review_status: str = "REVIEWABLE_ONLY (NON_EXECUTABLE_SAFETY_MODE)"

