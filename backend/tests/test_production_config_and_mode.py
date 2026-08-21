import pytest
from unittest.mock import patch
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.main import app
from app.core.config import Settings, settings
from app.cloud_connectors.aws.connector import AWSConnector
from app.cloud_connectors.azure.connector import AzureConnector

client = TestClient(app)


def test_settings_demo_mode_defaults():
    test_settings = Settings()
    assert test_settings.DEMO_MODE is True
    assert test_settings.active_env in ["development", "production", "test"]
    assert test_settings.active_neo4j_user == "neo4j"


def test_credential_configuration_checks():
    # 1. Unconfigured / placeholder state
    unconfig_settings = Settings(
        AWS_ACCESS_KEY_ID="your_aws_access_key_here",
        AWS_SECRET_ACCESS_KEY="your_aws_secret_key_here",
        AZURE_TENANT_ID="your_azure_tenant_id_here"
    )
    assert unconfig_settings.is_aws_configured is False
    assert unconfig_settings.is_azure_configured is False

    # 2. Configured state
    valid_settings = Settings(
        AWS_ACCESS_KEY_ID="AKIA1234567890EXAMPLE",
        AWS_SECRET_ACCESS_KEY="secret1234567890keyexample",
        AZURE_TENANT_ID="tenant-123",
        AZURE_CLIENT_ID="client-456",
        AZURE_CLIENT_SECRET="secret-789",
        AZURE_SUBSCRIPTION_ID="sub-000"
    )
    assert valid_settings.is_aws_configured is True
    assert valid_settings.is_azure_configured is True


def test_aws_connector_demo_mode_fallback():
    connector = AWSConnector(cloud_account_id=1, mock=False)
    # Since DEMO_MODE=True by default and real credentials aren't provided, should active mock mode safely
    assert connector._is_mock_active is True
    resources = connector.discover_resources()
    assert len(resources) > 0
    assert all(r["is_mock"] is True for r in resources)


def test_azure_connector_demo_mode_fallback():
    connector = AzureConnector(cloud_account_id=1, mock=False)
    assert connector._is_mock_active is True
    resources = connector.discover_resources()
    assert len(resources) > 0
    assert all(r["is_mock"] is True for r in resources)


def test_enhanced_health_check_endpoint():
    res = client.get("/health")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "healthy"
    assert "demo_mode" in data
    assert "components" in data
    assert "api" in data["components"]
    assert "aws" in data["components"]
    assert "azure" in data["components"]


def test_enhanced_readiness_probe_endpoint():
    res = client.get("/health/ready")
    assert res.status_code in [200, 503]
    data = res.json()
    assert "services" in data
    assert "database" in data["services"]
    assert "neo4j" in data["services"]
    assert "aws" in data["services"]
    assert "azure" in data["services"]
