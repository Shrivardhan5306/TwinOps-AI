import pytest
from app.services.resource_service import ResourceService
from app.services.twin_service import DigitalTwinService


def test_sync_digital_twins(db_session, mock_aws_account):
    # 1. Discover mock resources
    ResourceService.discover_resources_for_account(db_session, mock_aws_account.id, mock_override=True)

    # 2. Sync digital twins (first run: creates twins)
    summary1 = DigitalTwinService.sync_account_digital_twins(db_session, mock_aws_account.id)
    assert summary1.cloud_account_id == mock_aws_account.id
    assert summary1.resources_processed > 0
    assert summary1.twins_created == summary1.resources_processed
    assert summary1.twins_updated == 0
    assert summary1.relationships_created > 0

    # 3. Sync digital twins (second run: idempotency / updates existing)
    summary2 = DigitalTwinService.sync_account_digital_twins(db_session, mock_aws_account.id)
    assert summary2.twins_created == 0
    assert summary2.twins_updated == summary1.resources_processed
    assert summary2.relationships_created == 0  # No duplicate relationships


def test_digital_twin_topology_generation(db_session, mock_aws_account):
    ResourceService.discover_resources_for_account(db_session, mock_aws_account.id, mock_override=True)
    DigitalTwinService.sync_account_digital_twins(db_session, mock_aws_account.id)

    topology = DigitalTwinService.get_topology(db_session, cloud_account_id=mock_aws_account.id)
    assert len(topology.nodes) > 0
    assert len(topology.edges) > 0

    first_node = topology.nodes[0]
    assert first_node.id.startswith("twin-")
    assert first_node.provider == "aws"

    first_edge = topology.edges[0]
    assert first_edge.source.startswith("twin-")
    assert first_edge.target.startswith("twin-")
    assert first_edge.relationship in ["runs_in", "belongs_to", "uses"]


def test_digital_twin_filtering(db_session, mock_aws_account, mock_azure_account):
    ResourceService.discover_resources_for_account(db_session, mock_aws_account.id, mock_override=True)
    ResourceService.discover_resources_for_account(db_session, mock_azure_account.id, mock_override=True)

    DigitalTwinService.sync_account_digital_twins(db_session, mock_aws_account.id)
    DigitalTwinService.sync_account_digital_twins(db_session, mock_azure_account.id)

    aws_twins = DigitalTwinService.get_digital_twins(db_session, provider="aws")
    assert all(t.provider == "aws" for t in aws_twins)

    azure_twins = DigitalTwinService.get_digital_twins(db_session, provider="azure")
    assert all(t.provider == "azure" for t in azure_twins)

    ec2_twins = DigitalTwinService.get_digital_twins(db_session, resource_type="ec2_instance")
    assert all(t.resource_type == "ec2_instance" for t in ec2_twins)


def test_sync_invalid_cloud_account(db_session):
    with pytest.raises(ValueError, match="not found"):
        DigitalTwinService.sync_account_digital_twins(db_session, cloud_account_id=999999)


def test_get_topology_invalid_twin_id(db_session):
    with pytest.raises(ValueError, match="not found"):
        DigitalTwinService.get_topology(db_session, twin_id=888888)
