from fastapi import status


def test_api_discover_resources(client, mock_aws_account):
    response = client.post(f"/api/v1/resources/discover/{mock_aws_account.id}?mock=true")
    assert response.status_code == status.HTTP_200_OK

    data = response.json()
    assert data["cloud_account_id"] == mock_aws_account.id
    assert data["provider"] == "aws"
    assert data["resources_discovered"] > 0
    assert data["mock"] is True


def test_api_discover_invalid_account(client):
    response = client.post("/api/v1/resources/discover/999999")
    assert response.status_code == status.HTTP_404_NOT_FOUND


def test_api_discover_unsupported_provider(client, mock_unsupported_account):
    response = client.post(f"/api/v1/resources/discover/{mock_unsupported_account.id}")
    assert response.status_code == status.HTTP_400_BAD_REQUEST


def test_api_list_and_filter_resources(client, mock_aws_account, mock_azure_account):
    # Perform discovery for both accounts
    client.post(f"/api/v1/resources/discover/{mock_aws_account.id}?mock=true")
    client.post(f"/api/v1/resources/discover/{mock_azure_account.id}?mock=true")

    # List all
    res_all = client.get("/api/v1/resources")
    assert res_all.status_code == status.HTTP_200_OK
    all_list = res_all.json()
    assert len(all_list) > 0

    # Filter by provider=aws
    res_aws = client.get("/api/v1/resources?provider=aws")
    assert res_aws.status_code == status.HTTP_200_OK
    aws_list = res_aws.json()
    assert all(r["provider"] == "aws" for r in aws_list)

    # Filter by resource_type=ec2_instance
    res_ec2 = client.get("/api/v1/resources?resource_type=ec2_instance")
    assert res_ec2.status_code == status.HTTP_200_OK
    ec2_list = res_ec2.json()
    assert all(r["resource_type"] == "ec2_instance" for r in ec2_list)


def test_api_get_account_resources(client, mock_aws_account):
    client.post(f"/api/v1/resources/discover/{mock_aws_account.id}?mock=true")

    response = client.get(f"/api/v1/resources/account/{mock_aws_account.id}")
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert len(data) > 0
    assert all(r["cloud_account_id"] == mock_aws_account.id for r in data)


def test_api_get_resource_by_id(client, mock_aws_account):
    client.post(f"/api/v1/resources/discover/{mock_aws_account.id}?mock=true")

    list_res = client.get("/api/v1/resources")
    first_res = list_res.json()[0]

    # Get by DB integer ID
    res_by_db_id = client.get(f"/api/v1/resources/{first_res['id']}")
    assert res_by_db_id.status_code == status.HTTP_200_OK
    assert res_by_db_id.json()["id"] == first_res["id"]

    # Get by string cloud resource_id
    res_by_cloud_id = client.get(f"/api/v1/resources/{first_res['resource_id']}")
    assert res_by_cloud_id.status_code == status.HTTP_200_OK
    assert res_by_cloud_id.json()["resource_id"] == first_res["resource_id"]


def test_api_get_resource_not_found(client):
    response = client.get("/api/v1/resources/non_existent_id_12345")
    assert response.status_code == status.HTTP_404_NOT_FOUND


def test_api_delete_resource(client, mock_aws_account):
    client.post(f"/api/v1/resources/discover/{mock_aws_account.id}?mock=true")

    list_res = client.get("/api/v1/resources")
    first_res = list_res.json()[0]

    del_res = client.delete(f"/api/v1/resources/{first_res['id']}")
    assert del_res.status_code == status.HTTP_200_OK

    get_res = client.get(f"/api/v1/resources/{first_res['id']}")
    assert get_res.status_code == status.HTTP_404_NOT_FOUND
