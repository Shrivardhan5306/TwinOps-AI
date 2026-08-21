import pytest
from app.schemas.agent import DecisionContext, EvidenceItem, SecurityIssue, AgentResult
from app.agents.llm_client import MockLLMClient, OpenAILLMClient, get_llm_client, sanitize_context
from app.agents.base import BaseAgent
from app.agents.cost_agent import CostAgent
from app.agents.performance_agent import PerformanceAgent
from app.agents.security_agent import SecurityAgent
from app.agents.reliability_agent import ReliabilityAgent
from app.agents.orchestrator import AgentOrchestrator
from app.services.resource_service import ResourceService
from app.services.twin_service import DigitalTwinService
from app.services.knowledge_graph_service import KnowledgeGraphService
from app.core.config import settings


@pytest.fixture
def mock_deterministic_context():
    """
    Deterministic scenario:
    1 VPC, 2 Subnets, 2 EC2 instances, 1 Load Balancer, 1 Security Group, 1 Database
    """
    twins = [
        {"id": 1, "resource_id": "vpc-001", "resource_type": "vpc", "name": "main-vpc", "region": "ap-south-1", "configuration": {}},
        {"id": 2, "resource_id": "subnet-001", "resource_type": "subnet", "name": "public-subnet-1", "region": "ap-south-1", "configuration": {}},
        {"id": 3, "resource_id": "subnet-002", "resource_type": "subnet", "name": "private-subnet-2", "region": "ap-south-1", "configuration": {}},
        {"id": 4, "resource_id": "i-ec2-001", "resource_type": "ec2_instance", "name": "web-server-1", "region": "ap-south-1", "configuration": {}},
        {"id": 5, "resource_id": "i-ec2-002", "resource_type": "ec2_instance", "name": "web-server-2", "region": "ap-south-1", "configuration": {}},
        {"id": 6, "resource_id": "alb-001", "resource_type": "load_balancer", "name": "app-load-balancer", "region": "ap-south-1", "configuration": {}},
        {"id": 7, "resource_id": "sg-001", "resource_type": "security_group", "name": "web-sg", "region": "ap-south-1", "configuration": {}},
        {"id": 8, "resource_id": "db-001", "resource_type": "rds", "name": "prod-mysql-db", "region": "ap-south-1", "configuration": {}},
    ]
    edges = [
        {"source": "twin-6", "target": "twin-4", "relationship": "RUNS_IN"},
        {"source": "twin-6", "target": "twin-5", "relationship": "RUNS_IN"},
        {"source": "twin-4", "target": "twin-2", "relationship": "RUNS_IN"},
        {"source": "twin-5", "target": "twin-3", "relationship": "RUNS_IN"},
        {"source": "twin-4", "target": "twin-8", "relationship": "DEPENDS_ON"},
        {"source": "twin-7", "target": "twin-4", "relationship": "ATTACHED_TO"},
        {"source": "twin-7", "target": "twin-5", "relationship": "ATTACHED_TO"},
    ]
    return DecisionContext(
        request_id="req-test-scenario-001",
        cloud_account_id=1,
        candidate_providers=["aws"],
        candidate_regions=["ap-south-1"],
        resource_count=len(twins),
        digital_twins=twins,
        topology_edges=edges,
        constraints={"max_cost": 500, "min_reliability": 80},
        metadata={"scenario": "deterministic_mock"}
    )


@pytest.fixture
def empty_context():
    return DecisionContext(
        request_id="req-empty-001",
        cloud_account_id=1,
        candidate_providers=["aws"],
        candidate_regions=["us-east-1"],
        resource_count=0,
        digital_twins=[],
        topology_edges=[],
        constraints={"max_cost": 500},
        metadata={}
    )


# 1. Test LLM Abstraction & Provider Config
def test_mock_llm_client():
    client = get_llm_client()
    assert client.provider_name == "mock"


@pytest.mark.anyio
async def test_llm_client_mock_analysis():
    client = MockLLMClient()
    res = await client.analyze("cost", {"resource_count": 5, "constraints": {"max_cost": 500}})
    assert res["provider"] == "mock"
    assert "score" in res


def test_sanitize_context():
    dirty = {
        "cloud_account_id": 1,
        "credentials": {"password": "secret_password_123", "aws_secret_access_key": "xyz123"},
        "normal_field": "public_data"
    }
    cleaned = sanitize_context(dirty)
    assert cleaned["credentials"]["password"] == "[REDACTED_SECRET]"
    assert cleaned["credentials"]["aws_secret_access_key"] == "[REDACTED_SECRET]"
    assert cleaned["normal_field"] == "public_data"


# 2. Test Cost Agent
@pytest.mark.anyio
async def test_cost_agent(mock_deterministic_context):
    agent = CostAgent()
    result = await agent.analyze(mock_deterministic_context)
    assert result.agent == "cost"
    assert 0 <= result.score <= 100
    assert 0.0 <= result.confidence <= 1.0
    assert len(result.evidence) > 0
    assert result.provider == "mock"
    assert result.status == "success"


# 3. Test Performance Agent
@pytest.mark.anyio
async def test_performance_agent(mock_deterministic_context):
    agent = PerformanceAgent()
    result = await agent.analyze(mock_deterministic_context)
    assert result.agent == "performance"
    assert result.score > 70
    assert 0.0 <= result.confidence <= 1.0
    assert len(result.evidence) > 0


# 4. Test Security Agent
@pytest.mark.anyio
async def test_security_agent(mock_deterministic_context):
    agent = SecurityAgent()
    result = await agent.analyze(mock_deterministic_context)
    assert result.agent == "security"
    assert 0 <= result.score <= 100
    assert isinstance(result.issues, list)
    assert len(result.evidence) > 0


# 5. Test Reliability Agent
@pytest.mark.anyio
async def test_reliability_agent(mock_deterministic_context):
    agent = ReliabilityAgent()
    result = await agent.analyze(mock_deterministic_context)
    assert result.agent == "reliability"
    assert 0 <= result.score <= 100
    assert any("single point of failure" in r.lower() for r in result.risks)


# 6. Test Insufficient Data Handling
@pytest.mark.anyio
async def test_agents_insufficient_data(empty_context):
    agents = [CostAgent(), PerformanceAgent(), SecurityAgent(), ReliabilityAgent()]
    for agent in agents:
        res = await agent.analyze(empty_context)
        assert res.status == "insufficient_data"
        assert res.confidence <= 0.35


# 7. Test Agent Orchestrator with DB & KG
@pytest.mark.anyio
async def test_orchestrator_run_all(db_session, mock_aws_account):
    ResourceService.discover_resources_for_account(db_session, mock_aws_account.id, mock_override=True)
    DigitalTwinService.sync_account_digital_twins(db_session, mock_aws_account.id)
    KnowledgeGraphService.sync_account_graph(db_session, mock_aws_account.id)

    orchestrator = AgentOrchestrator()
    response = await orchestrator.run_analysis_for_account(db_session, mock_aws_account.id)

    assert response.cloud_account_id == mock_aws_account.id
    assert response.status == "success"
    assert len(response.results) == 4

    agent_names = {r.agent for r in response.results}
    assert agent_names == {"cost", "performance", "security", "reliability"}


# 8. Test One-Agent Failure Isolation
class FaultyAgent(BaseAgent):
    @property
    def agent_name(self) -> str:
        return "faulty"

    async def analyze(self, context: DecisionContext) -> AgentResult:
        raise RuntimeError("Simulated agent runtime failure")


@pytest.mark.anyio
async def test_agent_failure_isolation(mock_deterministic_context):
    orchestrator = AgentOrchestrator(agents=[CostAgent(), FaultyAgent()])
    results = await orchestrator.run_all_agents(mock_deterministic_context)

    assert len(results) == 2
    cost_res = next(r for r in results if r.agent == "cost")
    faulty_res = next(r for r in results if r.agent == "faulty")

    assert cost_res.status == "success"
    assert faulty_res.status == "failed"
    assert "Simulated agent runtime failure" in faulty_res.reasoning
