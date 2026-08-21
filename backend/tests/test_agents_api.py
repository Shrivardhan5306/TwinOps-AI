from fastapi import status
from app.services.resource_service import ResourceService
from app.services.twin_service import DigitalTwinService


def test_api_agents_health(client):
    response = client.get("/api/v1/agents/health")
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["status"] == "healthy"
    assert data["llm_provider"] == "mock"
    assert "cost" in data["available_agents"]


def test_api_analyze_all_agents(client, db_session, mock_aws_account):
    # Setup infrastructure
    ResourceService.discover_resources_for_account(db_session, mock_aws_account.id, mock_override=True)
    DigitalTwinService.sync_account_digital_twins(db_session, mock_aws_account.id)

    payload = {
        "cloud_account_id": mock_aws_account.id,
        "candidate_providers": ["aws"],
        "candidate_regions": ["us-east-1"],
        "constraints": {"max_cost": 500, "min_reliability": 80}
    }
    response = client.post("/api/v1/agents/analyze", json=payload)
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["cloud_account_id"] == mock_aws_account.id
    assert data["status"] in ("success", "partial")
    assert len(data["results"]) == 4

    for result in data["results"]:
        assert "agent" in result
        assert "score" in result
        assert "confidence" in result
        assert "recommendation" in result
        assert "evidence" in result
        assert result["provider"] == "mock"


def test_api_single_agent_endpoints(client, db_session, mock_aws_account):
    ResourceService.discover_resources_for_account(db_session, mock_aws_account.id, mock_override=True)
    DigitalTwinService.sync_account_digital_twins(db_session, mock_aws_account.id)

    payload = {"cloud_account_id": mock_aws_account.id}

    for agent_name in ["cost", "performance", "security", "reliability"]:
        response = client.post(f"/api/v1/agents/{agent_name}", json=payload)
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["agent"] == agent_name
        assert 0 <= data["score"] <= 100


def test_api_agents_invalid_account(client):
    payload = {"cloud_account_id": 999999}
    response = client.post("/api/v1/agents/analyze", json=payload)
    assert response.status_code == status.HTTP_404_NOT_FOUND

    single_res = client.post("/api/v1/agents/cost", json=payload)
    assert single_res.status_code == status.HTTP_404_NOT_FOUND
