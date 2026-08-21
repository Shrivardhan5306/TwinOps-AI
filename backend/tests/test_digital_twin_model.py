import pytest
from app.models.digital_twin import DigitalTwin, DigitalTwinRelationship


def test_digital_twin_model_creation(db_session, mock_aws_account):
    twin = DigitalTwin(
        resource_id="i-test-model-01",
        cloud_account_id=mock_aws_account.id,
        provider="aws",
        resource_type="ec2_instance",
        name="test-instance",
        region="us-east-1",
        status="running",
        configuration={"key": "val"},
        twin_metadata={"env": "dev"},
        is_mock=True
    )

    db_session.add(twin)
    db_session.commit()
    db_session.refresh(twin)

    assert twin.id is not None
    assert twin.name == "test-instance"
    assert twin.is_mock is True
    assert twin.configuration["key"] == "val"


def test_digital_twin_relationship_model_creation(db_session, mock_aws_account):
    twin1 = DigitalTwin(
        resource_id="i-test-01",
        cloud_account_id=mock_aws_account.id,
        provider="aws",
        resource_type="ec2_instance",
        name="vm1",
        is_mock=True
    )
    twin2 = DigitalTwin(
        resource_id="vpc-test-01",
        cloud_account_id=mock_aws_account.id,
        provider="aws",
        resource_type="vpc",
        name="vpc1",
        is_mock=True
    )

    db_session.add_all([twin1, twin2])
    db_session.commit()

    rel = DigitalTwinRelationship(
        cloud_account_id=mock_aws_account.id,
        source_twin_id=twin1.id,
        target_twin_id=twin2.id,
        relationship_type="runs_in"
    )

    db_session.add(rel)
    db_session.commit()
    db_session.refresh(rel)

    assert rel.id is not None
    assert rel.source_twin_id == twin1.id
    assert rel.target_twin_id == twin2.id
    assert rel.relationship_type == "runs_in"
