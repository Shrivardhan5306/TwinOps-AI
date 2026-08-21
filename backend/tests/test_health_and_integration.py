import pytest
import uuid
from fastapi.testclient import TestClient
from app.main import app
from app.core.config import settings

client = TestClient(app)


def test_root_endpoint():
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert data["project"] == "TwinOps AI"
    assert data["status"] == "running"
    assert "environment" in data
    assert "docs_url" in data
    assert "openapi_url" in data


def test_health_root_endpoint():
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert "timestamp" in data
    assert "environment" in data


def test_health_live_endpoint():
    response = client.get("/health/live")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "alive"
    assert data["version"] == "0.1.0"
    assert "timestamp" in data


def test_health_ready_endpoint():
    response = client.get("/health/ready")
    assert response.status_code in [200, 503]
    data = response.json()
    assert "status" in data
    assert "services" in data
    assert "database" in data["services"]
    assert "neo4j" in data["services"]


def test_api_v1_health_ready():
    response = client.get("/api/v1/health/ready")
    assert response.status_code in [200, 503]
    data = response.json()
    assert "services" in data
    assert data["services"]["digital_twin"] == "ready"


def test_validation_error_handling():
    # Sending invalid payload to decision evaluate
    response = client.post("/api/v1/decision/evaluate", json={"invalid_field": True})
    assert response.status_code == 422
    data = response.json()
    assert data["error"] == "ValidationError"
    assert "details" in data


def test_dual_mode_discovery_contracts():
    unique_acc_id = f"dual-mode-acc-{uuid.uuid4().hex[:6]}"
    # Create test account
    acc_payload = {
        "provider": "aws",
        "account_name": "Dual Mode Test Account",
        "account_id": unique_acc_id,
        "region": "us-east-1"
    }
    res_acc = client.post("/cloud-accounts/", json=acc_payload)
    assert res_acc.status_code == 201
    acc_id = res_acc.json()["id"]

    # Demo Mode Discovery (mock_override=True)
    res_demo = client.post(f"/api/v1/resources/discover/{acc_id}?mock_override=True")
    assert res_demo.status_code == 200
    assert res_demo.json()["mock"] is True

    # Real Mode Discovery (mock_override=False - falls back safely to mock if no AWS keys)
    res_real = client.post(f"/api/v1/resources/discover/{acc_id}?mock_override=False")
    assert res_real.status_code == 200
    assert "resources_discovered" in res_real.json()


def test_cors_preflight_and_headers():
    origin = settings.cors_origins_list[0] if settings.cors_origins_list else "http://localhost:5173"
    response = client.options(
        "/health",
        headers={
            "Origin": origin,
            "Access-Control-Request-Method": "GET",
            "Access-Control-Request-Headers": "Content-Type"
        }
    )
    assert response.status_code == 200
    assert response.headers.get("access-control-allow-origin") == origin
