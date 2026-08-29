import pytest
from app.cloud_connectors.gcp.connector import GCPConnector


def test_gcp_connector_mock_mode():
    connector = GCPConnector(cloud_account_id=1, region="us-central1", mock=True)
    assert connector.authenticate() is True

    health = connector.health_check()
    assert health["status"] == "healthy"
    assert health["provider"] == "gcp"
    assert health["is_mock"] is True

    resources = connector.discover_resources()
    assert len(resources) >= 4
    types = [r["resource_type"] for r in resources]
    assert "gcp_compute_instance" in types
    assert "gcp_storage_bucket" in types
    assert "gcp_vpc_network" in types
    assert "gcp_cloudsql_instance" in types


def test_gcp_connector_get_resource():
    connector = GCPConnector(cloud_account_id=1, region="us-central1", mock=True)
    resources = connector.discover_resources()
    target_id = resources[0]["resource_id"]

    res = connector.get_resource(target_id)
    assert res is not None
    assert res["resource_id"] == target_id
