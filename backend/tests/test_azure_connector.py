from unittest.mock import patch, MagicMock
from app.cloud_connectors.azure.connector import AzureConnector
from azure.core.exceptions import AzureError


def test_azure_connector_mock_discovery():
    connector = AzureConnector(
        cloud_account_id=2,
        region="eastus",
        mock=True
    )

    assert connector.authenticate() is True
    resources = connector.discover_resources()
    assert len(resources) > 0

    for res in resources:
        assert res["provider"] == "azure"
        assert res["cloud_account_id"] == 2
        assert res["is_mock"] is True
        assert "resource_id" in res
        assert "resource_type" in res
        assert "name" in res


def test_azure_connector_health_check():
    connector = AzureConnector(cloud_account_id=2, mock=True)
    health = connector.health_check()
    assert health["status"] == "healthy"
    assert health["provider"] == "azure"
    assert health["is_mock"] is True


def test_azure_connector_get_resource():
    connector = AzureConnector(cloud_account_id=2, mock=True)
    resources = connector.discover_resources()
    target_id = resources[0]["resource_id"]
    res = connector.get_resource(target_id)
    assert res is not None
    assert res["resource_id"] == target_id


def test_azure_connector_invalid_auth():
    with patch("azure.identity.ClientSecretCredential") as mock_cred_class, \
         patch("app.cloud_connectors.azure.connector.ResourceManagementClient") as mock_rm_class:
        mock_rm = MagicMock()
        mock_rm.resource_groups.list.side_effect = AzureError("Authentication failed")
        mock_rm_class.return_value = mock_rm

        connector = AzureConnector(
            cloud_account_id=2,
            tenant_id="invalid",
            client_id="invalid",
            client_secret="invalid",
            subscription_id="invalid",
            mock=False
        )

        assert connector.authenticate() is False
