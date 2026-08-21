from fastapi import status
from app.services.resource_service import ResourceService


def test_api_sync_digital_twins(client, mock_aws_account):
    client.post(f"/api/v1/resources/discover/{mock_aws_account.id}?mock=true")

    response = client.post(f"/api/v1/digital-twins/sync/{mock_aws_account.id}")
    assert response.status_code == status.HTTP_200_OK

    data = response.json()
    assert data["cloud_account_id"] == mock_aws_account.id
    assert data["resources_processed"] > 0
    assert data["twins_created"] > 0
    assert data["relationships_created"] > 0


def test_api_list_digital_twins(client, mock_aws_account):
    client.post(f"/api/v1/resources/discover/{mock_aws_account.id}?mock=true")
    client.post(f"/api/v1/digital-twins/sync/{mock_aws_account.id}")

    response = client.get("/api/v1/digital-twins")
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert len(data) > 0

    acc_res = client.get(f"/api/v1/digital-twins/account/{mock_aws_account.id}")
    assert acc_res.status_code == status.HTTP_200_OK
    assert len(acc_res.json()) == len(data)


def test_api_get_digital_twin_by_id(client, mock_aws_account):
    client.post(f"/api/v1/resources/discover/{mock_aws_account.id}?mock=true")
    client.post(f"/api/v1/digital-twins/sync/{mock_aws_account.id}")

    list_res = client.get("/api/v1/digital-twins")
    first_twin = list_res.json()[0]

    detail_res = client.get(f"/api/v1/digital-twins/{first_twin['id']}")
    assert detail_res.status_code == status.HTTP_200_OK
    assert detail_res.json()["id"] == first_twin["id"]


def test_api_get_topology(client, mock_aws_account):
    client.post(f"/api/v1/resources/discover/{mock_aws_account.id}?mock=true")
    client.post(f"/api/v1/digital-twins/sync/{mock_aws_account.id}")

    # Account topology via digital-twins route
    top1 = client.get(f"/api/v1/digital-twins/topology/{mock_aws_account.id}")
    assert top1.status_code == status.HTTP_200_OK
    assert len(top1.json()["nodes"]) > 0
    assert len(top1.json()["edges"]) > 0

    # Account topology via dedicated topology route
    top2 = client.get(f"/api/v1/topology/{mock_aws_account.id}")
    assert top2.status_code == status.HTTP_200_OK
    assert len(top2.json()["nodes"]) == len(top1.json()["nodes"])

    # Twin-focused topology
    list_res = client.get("/api/v1/digital-twins")
    first_twin_id = list_res.json()[0]["id"]

    top3 = client.get(f"/api/v1/digital-twins/{first_twin_id}/topology")
    assert top3.status_code == status.HTTP_200_OK
    assert len(top3.json()["nodes"]) > 0


def test_api_delete_digital_twin(client, mock_aws_account):
    client.post(f"/api/v1/resources/discover/{mock_aws_account.id}?mock=true")
    client.post(f"/api/v1/digital-twins/sync/{mock_aws_account.id}")

    list_res = client.get("/api/v1/digital-twins")
    first_twin_id = list_res.json()[0]["id"]

    del_res = client.delete(f"/api/v1/digital-twins/{first_twin_id}")
    assert del_res.status_code == status.HTTP_200_OK

    get_res = client.get(f"/api/v1/digital-twins/{first_twin_id}")
    assert get_res.status_code == status.HTTP_404_NOT_FOUND


def test_api_sync_nonexistent_account(client):
    response = client.post("/api/v1/digital-twins/sync/999999")
    assert response.status_code == status.HTTP_404_NOT_FOUND
