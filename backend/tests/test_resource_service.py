import pytest
from unittest.mock import patch, MagicMock
from app.services.resource_service import ResourceService
from app.models.resource import Resource


def test_discover_resources_aws(db_session, mock_aws_account):
    summary = ResourceService.discover_resources_for_account(
        db=db_session,
        account_id=mock_aws_account.id,
        mock_override=True
    )

    assert summary.cloud_account_id == mock_aws_account.id
    assert summary.provider == "aws"
    assert summary.resources_discovered > 0
    assert summary.resources_created == summary.resources_discovered
    assert summary.resources_updated == 0
    assert summary.mock is True

    db_resources = ResourceService.get_resources(db_session, cloud_account_id=mock_aws_account.id)
    assert len(db_resources) == summary.resources_discovered


def test_discover_resources_duplicate_handling(db_session, mock_aws_account):
    # First discovery (creates resources)
    summary1 = ResourceService.discover_resources_for_account(
        db=db_session,
        account_id=mock_aws_account.id,
        mock_override=True
    )
    assert summary1.resources_created > 0

    # Second discovery (should update existing resources, 0 created)
    summary2 = ResourceService.discover_resources_for_account(
        db=db_session,
        account_id=mock_aws_account.id,
        mock_override=True
    )

    assert summary2.resources_created == 0
    assert summary2.resources_updated == summary1.resources_discovered


def test_discover_resources_azure(db_session, mock_azure_account):
    summary = ResourceService.discover_resources_for_account(
        db=db_session,
        account_id=mock_azure_account.id,
        mock_override=True
    )

    assert summary.cloud_account_id == mock_azure_account.id
    assert summary.provider == "azure"
    assert summary.resources_discovered > 0


def test_discover_invalid_cloud_account(db_session):
    with pytest.raises(ValueError, match="not found"):
        ResourceService.discover_resources_for_account(
            db=db_session,
            account_id=99999
        )


def test_discover_unsupported_provider(db_session, mock_unsupported_account):
    with pytest.raises(ValueError, match="Unsupported cloud provider"):
        ResourceService.discover_resources_for_account(
            db=db_session,
            account_id=mock_unsupported_account.id
        )


def test_empty_discovery_result(db_session, mock_aws_account):
    with patch.object(ResourceService, "get_connector") as mock_get_conn:
        mock_conn = MagicMock()
        mock_conn.discover_resources.return_value = []
        mock_conn._is_mock_active = True
        mock_get_conn.return_value = mock_conn

        summary = ResourceService.discover_resources_for_account(
            db=db_session,
            account_id=mock_aws_account.id
        )

        assert summary.resources_discovered == 0
        assert summary.resources_created == 0
        assert summary.resources_updated == 0
