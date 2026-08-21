from app.schemas.resource import NormalizedResource


def test_aws_resource_normalization():
    data = {
        "resource_id": "i-0123456789abcdef0",
        "provider": "aws",
        "cloud_account_id": 1,
        "resource_type": "ec2_instance",
        "name": "web-server-prod",
        "region": "us-east-1",
        "status": "running",
        "tags": {"Environment": "prod"},
        "resource_metadata": {"instance_type": "t3.medium"},
        "is_mock": False
    }

    norm = NormalizedResource(**data)
    assert norm.resource_id == "i-0123456789abcdef0"
    assert norm.provider == "aws"
    assert norm.resource_type == "ec2_instance"
    assert norm.tags["Environment"] == "prod"


def test_azure_resource_normalization():
    data = {
        "resource_id": "/subscriptions/sub-id/resourceGroups/rg/providers/Microsoft.Compute/virtualMachines/vm-prod",
        "provider": "azure",
        "cloud_account_id": 2,
        "resource_type": "virtual_machine",
        "name": "vm-prod",
        "region": "eastus",
        "status": "running",
        "tags": {"Owner": "DevOps"},
        "resource_metadata": {"vm_size": "Standard_B2s"},
        "is_mock": True
    }

    norm = NormalizedResource(**data)
    assert norm.resource_id.endswith("vm-prod")
    assert norm.provider == "azure"
    assert norm.is_mock is True
    assert norm.tags["Owner"] == "DevOps"
