from fastapi import status
from app.services.resource_service import ResourceService
from app.services.twin_service import DigitalTwinService


def test_api_evaluate_decision(client, db_session, mock_aws_account):
    ResourceService.discover_resources_for_account(db_session, mock_aws_account.id, mock_override=True)
    DigitalTwinService.sync_account_digital_twins(db_session, mock_aws_account.id)

    payload = {
        "requirements": {
            "application_name": "Analytics Dashboard",
            "cpu_required": 4.0,
            "memory_required": 16.0,
            "storage_required": 120.0,
            "expected_requests": 300,
            "latency_requirement": 60.0,
            "availability_requirement": 99.9,
            "budget_limit": 450.0,
            "preferred_region": "us-east-1",
            "security_level": "high",
            "sustainability_priority": "medium",
            "cloud_account_id": mock_aws_account.id
        },
        "weights": {
            "cost": 0.25,
            "performance": 0.25,
            "security": 0.20,
            "reliability": 0.15,
            "sustainability": 0.10,
            "risk": 0.05
        },
        "candidate_providers": ["AWS", "Azure", "GCP"]
    }

    response = client.post("/api/v1/decision/evaluate", json=payload)
    assert response.status_code == status.HTTP_201_CREATED
    data = response.json()

    assert "decision_id" in data
    assert data["application_name"] == "Analytics Dashboard"
    assert data["recommended_provider"] in ("AWS", "Azure", "GCP")
    assert data["final_score"] > 0
    assert len(data["alternatives"]) >= 2
    assert "explanation" in data


def test_api_recommend_decision(client):
    payload = {
        "application_name": "Payment Gateway Service",
        "cpu_required": 8.0,
        "memory_required": 32.0,
        "storage_required": 250.0,
        "expected_requests": 1000,
        "latency_requirement": 30.0,
        "availability_requirement": 99.99,
        "budget_limit": 800.0,
        "security_level": "critical"
    }

    response = client.post("/api/v1/decision/recommend", json=payload)
    assert response.status_code == status.HTTP_201_CREATED
    data = response.json()
    assert "decision_id" in data
    assert data["recommended_provider"] is not None


def test_api_get_decision_by_id_and_ranking(client):
    req_payload = {
        "application_name": "Mobile Backend Service",
        "cpu_required": 2.0,
        "memory_required": 8.0,
        "storage_required": 50.0,
        "budget_limit": 300.0
    }
    create_resp = client.post("/api/v1/decision/recommend", json=req_payload)
    assert create_resp.status_code == status.HTTP_201_CREATED
    created_data = create_resp.json()
    decision_id = created_data["decision_id"]

    # Test GET /{decision_id}
    get_resp = client.get(f"/api/v1/decision/{decision_id}")
    assert get_resp.status_code == status.HTTP_200_OK
    get_data = get_resp.json()
    assert get_data["decision_id"] == decision_id

    # Test GET /{decision_id}/ranking
    rank_resp = client.get(f"/api/v1/decision/{decision_id}/ranking")
    assert rank_resp.status_code == status.HTTP_200_OK
    rank_data = rank_resp.json()
    assert len(rank_data["rankings"]) > 0


def test_api_get_decision_history(client, db_session, mock_aws_account):
    payload = {
        "application_name": "History Test App",
        "cpu_required": 2.0,
        "memory_required": 4.0,
        "storage_required": 20.0,
        "budget_limit": 150.0,
        "cloud_account_id": mock_aws_account.id
    }
    client.post("/api/v1/decision/recommend", json=payload)

    hist_resp = client.get(f"/api/v1/decision/history/account/{mock_aws_account.id}")
    assert hist_resp.status_code == status.HTTP_200_OK
    hist_data = hist_resp.json()
    assert len(hist_data) >= 1


def test_api_decision_invalid_id(client):
    response = client.get("/api/v1/decision/dec-invalid-999")
    assert response.status_code == status.HTTP_404_NOT_FOUND


def test_api_decision_subresources_and_iac(client):
    req_payload = {
        "application_type": "Realtime Stream",
        "cpu_cores": 4.0,
        "ram_gb": 16.0,
        "storage_gb": 100.0,
        "monthly_budget": 600.0
    }
    create_resp = client.post("/api/v1/decision/recommend", json=req_payload)
    assert create_resp.status_code == status.HTTP_201_CREATED
    data = create_resp.json()
    decision_id = data["decision_id"]

    # 1. GET /{id}/comparison
    comp_resp = client.get(f"/api/v1/decision/{decision_id}/comparison")
    assert comp_resp.status_code == status.HTTP_200_OK
    assert "winning_provider" in comp_resp.json()

    # 2. GET /{id}/deployment-plan
    plan_resp = client.get(f"/api/v1/decision/{decision_id}/deployment-plan")
    assert plan_resp.status_code == status.HTTP_200_OK
    assert "flow" in plan_resp.json()

    # 3. GET /{id}/explanation
    exp_resp = client.get(f"/api/v1/decision/{decision_id}/explanation")
    assert exp_resp.status_code == status.HTTP_200_OK
    assert "explanation" in exp_resp.json()

    # 4. GET /{id}/iac
    iac_resp = client.get(f"/api/v1/decision/{decision_id}/iac")
    assert iac_resp.status_code == status.HTTP_200_OK
    assert iac_resp.json()["iac_format"] == "Terraform HCL"


def test_api_digital_twin_simulation(client):
    sim_payload = {
        "traffic_increase_pct": 200.0,
        "current_instances": 3,
        "current_cpu_utilization": 68.0,
        "current_memory_utilization": 62.0
    }
    resp = client.post("/api/v1/digital-twins/simulation", json=sim_payload)
    assert resp.status_code == status.HTTP_200_OK
    data = resp.json()
    assert data["traffic_increase_pct"] == 200.0
    assert data["data_origin"] == "SIMULATED"

