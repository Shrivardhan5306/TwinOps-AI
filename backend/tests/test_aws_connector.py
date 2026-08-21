from unittest.mock import patch, MagicMock
from app.cloud_connectors.aws.connector import AWSConnector
from botocore.exceptions import ClientError


def test_aws_connector_mock_discovery():
    connector = AWSConnector(
        cloud_account_id=1,
        region="us-east-1",
        mock=True
    )

    assert connector.authenticate() is True
    resources = connector.discover_resources()
    assert len(resources) > 0

    for res in resources:
        assert res["provider"] == "aws"
        assert res["cloud_account_id"] == 1
        assert res["is_mock"] is True
        assert "resource_id" in res
        assert "resource_type" in res
        assert "name" in res


def test_aws_connector_health_check():
    connector = AWSConnector(cloud_account_id=1, mock=True)
    health = connector.health_check()
    assert health["status"] == "healthy"
    assert health["provider"] == "aws"
    assert health["is_mock"] is True


def test_aws_connector_get_resource():
    connector = AWSConnector(cloud_account_id=1, mock=True)
    res = connector.get_resource("i-mock-aws-ec2-01")
    assert res is not None
    assert res["name"] == "mock-web-server"
    assert res["resource_type"] == "ec2_instance"


def test_aws_connector_invalid_auth():
    with patch("boto3.Session") as mock_session_class:
        mock_session = MagicMock()
        mock_sts = MagicMock()
        mock_sts.get_caller_identity.side_effect = ClientError(
            {"Error": {"Code": "InvalidClientTokenId", "Message": "The security token included in the request is invalid."}},
            "GetCallerIdentity"
        )
        mock_session.client.return_value = mock_sts
        mock_session_class.return_value = mock_session

        connector = AWSConnector(
            cloud_account_id=1,
            aws_access_key_id="invalid_key",
            aws_secret_access_key="invalid_secret",
            mock=False
        )

        assert connector.authenticate() is False
