import pytest
from app.services.resource_service import ResourceService
from app.services.twin_service import DigitalTwinService
from app.services.knowledge_graph_service import KnowledgeGraphService


def test_knowledge_graph_sync(db_session, mock_aws_account):
    # 1. Discover mock resources & sync digital twins
    ResourceService.discover_resources_for_account(db_session, mock_aws_account.id, mock_override=True)
    DigitalTwinService.sync_account_digital_twins(db_session, mock_aws_account.id)

    # 2. Sync Knowledge Graph (first run)
    summary1 = KnowledgeGraphService.sync_account_graph(db_session, mock_aws_account.id)
    assert summary1.cloud_account_id == mock_aws_account.id
    assert summary1.message == "Knowledge Graph synchronization completed successfully"

    # 3. Re-sync Knowledge Graph (idempotency check)
    summary2 = KnowledgeGraphService.sync_account_graph(db_session, mock_aws_account.id)
    assert summary2.cloud_account_id == mock_aws_account.id


def test_knowledge_graph_retrieval(db_session, mock_aws_account):
    ResourceService.discover_resources_for_account(db_session, mock_aws_account.id, mock_override=True)
    DigitalTwinService.sync_account_digital_twins(db_session, mock_aws_account.id)
    KnowledgeGraphService.sync_account_graph(db_session, mock_aws_account.id)

    graph = KnowledgeGraphService.get_account_graph(db_session, account_id=mock_aws_account.id)
    assert len(graph.nodes) > 0
    assert len(graph.edges) > 0

    first_node = graph.nodes[0]
    assert first_node.id.startswith("twin-")
    assert first_node.label == "DigitalTwin"
    assert first_node.provider == "aws"


def test_knowledge_graph_dependencies_and_dependents(db_session, mock_aws_account):
    ResourceService.discover_resources_for_account(db_session, mock_aws_account.id, mock_override=True)
    DigitalTwinService.sync_account_digital_twins(db_session, mock_aws_account.id)

    twins = DigitalTwinService.get_digital_twins(db_session, cloud_account_id=mock_aws_account.id)
    ec2_twin = next((t for t in twins if t.resource_type == "ec2_instance"), twins[0])

    deps = KnowledgeGraphService.get_resource_dependencies(db_session, twin_id=ec2_twin.id, max_depth=3)
    assert deps.target_twin_id == ec2_twin.id
    assert deps.target_name == ec2_twin.name

    subnet_twin = next((t for t in twins if t.resource_type == "subnet"), twins[0])
    dependents = KnowledgeGraphService.get_resource_dependents(db_session, twin_id=subnet_twin.id, max_depth=3)
    assert dependents.target_twin_id == subnet_twin.id


def test_knowledge_graph_impact_analysis(db_session, mock_aws_account):
    ResourceService.discover_resources_for_account(db_session, mock_aws_account.id, mock_override=True)
    DigitalTwinService.sync_account_digital_twins(db_session, mock_aws_account.id)

    twins = DigitalTwinService.get_digital_twins(db_session, cloud_account_id=mock_aws_account.id)
    first_twin = twins[0]

    impact = KnowledgeGraphService.get_resource_impact(db_session, twin_id=first_twin.id)
    assert impact.target_twin_id == first_twin.id
    assert impact.total_affected_count >= 0
    assert isinstance(impact.direct_dependencies, list)
    assert isinstance(impact.direct_dependents, list)


def test_knowledge_graph_filtering(db_session, mock_aws_account, mock_azure_account):
    ResourceService.discover_resources_for_account(db_session, mock_aws_account.id, mock_override=True)
    ResourceService.discover_resources_for_account(db_session, mock_azure_account.id, mock_override=True)
    DigitalTwinService.sync_account_digital_twins(db_session, mock_aws_account.id)
    DigitalTwinService.sync_account_digital_twins(db_session, mock_azure_account.id)

    aws_graph = KnowledgeGraphService.get_graph_by_provider(db_session, provider="aws")
    assert all(n.provider == "aws" for n in aws_graph.nodes)

    ec2_graph = KnowledgeGraphService.get_graph_by_resource_type(db_session, resource_type="ec2_instance")
    assert all(n.resource_type == "ec2_instance" for n in ec2_graph.nodes)

    region_graph = KnowledgeGraphService.get_graph_by_region(db_session, region="us-east-1")
    assert all(n.region == "us-east-1" for n in region_graph.nodes)


def test_knowledge_graph_invalid_account(db_session):
    with pytest.raises(ValueError, match="not found"):
        KnowledgeGraphService.sync_account_graph(db_session, account_id=999999)

    with pytest.raises(ValueError, match="not found"):
        KnowledgeGraphService.get_account_graph(db_session, account_id=999999)


def test_knowledge_graph_invalid_twin_id(db_session):
    with pytest.raises(ValueError, match="not found"):
        KnowledgeGraphService.get_twin_graph(db_session, twin_id=888888)

    with pytest.raises(ValueError, match="not found"):
        KnowledgeGraphService.get_resource_dependencies(db_session, twin_id=888888)
