from fastapi import status


def test_api_sync_knowledge_graph(client, mock_aws_account):
    client.post(f"/api/v1/resources/discover/{mock_aws_account.id}?mock=true")
    client.post(f"/api/v1/digital-twins/sync/{mock_aws_account.id}")

    response = client.post(f"/api/v1/knowledge-graph/sync/{mock_aws_account.id}")
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["cloud_account_id"] == mock_aws_account.id
    assert "completed successfully" in data["message"]


def test_api_get_account_graph(client, mock_aws_account):
    client.post(f"/api/v1/resources/discover/{mock_aws_account.id}?mock=true")
    client.post(f"/api/v1/digital-twins/sync/{mock_aws_account.id}")
    client.post(f"/api/v1/knowledge-graph/sync/{mock_aws_account.id}")

    response = client.get(f"/api/v1/knowledge-graph/account/{mock_aws_account.id}")
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert len(data["nodes"]) > 0
    assert len(data["edges"]) > 0

    # Test filtering via query params
    filtered_res = client.get(f"/api/v1/knowledge-graph/account/{mock_aws_account.id}?provider=aws")
    assert filtered_res.status_code == status.HTTP_200_OK
    assert all(n["provider"] == "aws" for n in filtered_res.json()["nodes"])


def test_api_get_twin_graph(client, mock_aws_account):
    client.post(f"/api/v1/resources/discover/{mock_aws_account.id}?mock=true")
    client.post(f"/api/v1/digital-twins/sync/{mock_aws_account.id}")

    list_res = client.get("/api/v1/digital-twins")
    first_twin_id = list_res.json()[0]["id"]

    response = client.get(f"/api/v1/knowledge-graph/twin/{first_twin_id}")
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert len(data["nodes"]) > 0


def test_api_get_dependencies_and_dependents(client, mock_aws_account):
    client.post(f"/api/v1/resources/discover/{mock_aws_account.id}?mock=true")
    client.post(f"/api/v1/digital-twins/sync/{mock_aws_account.id}")

    list_res = client.get("/api/v1/digital-twins")
    first_twin_id = list_res.json()[0]["id"]

    deps_res = client.get(f"/api/v1/knowledge-graph/twin/{first_twin_id}/dependencies?max_depth=2")
    assert deps_res.status_code == status.HTTP_200_OK
    assert deps_res.json()["target_twin_id"] == first_twin_id

    dependents_res = client.get(f"/api/v1/knowledge-graph/twin/{first_twin_id}/dependents?max_depth=2")
    assert dependents_res.status_code == status.HTTP_200_OK
    assert dependents_res.json()["target_twin_id"] == first_twin_id


def test_api_get_impact_analysis(client, mock_aws_account):
    client.post(f"/api/v1/resources/discover/{mock_aws_account.id}?mock=true")
    client.post(f"/api/v1/digital-twins/sync/{mock_aws_account.id}")

    list_res = client.get("/api/v1/digital-twins")
    first_twin_id = list_res.json()[0]["id"]

    impact_res = client.get(f"/api/v1/knowledge-graph/twin/{first_twin_id}/impact")
    assert impact_res.status_code == status.HTTP_200_OK
    data = impact_res.json()
    assert data["target_twin_id"] == first_twin_id
    assert "direct_dependencies" in data
    assert "direct_dependents" in data
    assert "total_affected_count" in data


def test_api_get_by_provider_region_type(client, mock_aws_account):
    client.post(f"/api/v1/resources/discover/{mock_aws_account.id}?mock=true")
    client.post(f"/api/v1/digital-twins/sync/{mock_aws_account.id}")

    prov_res = client.get("/api/v1/knowledge-graph/provider/aws")
    assert prov_res.status_code == status.HTTP_200_OK
    assert all(n["provider"] == "aws" for n in prov_res.json()["nodes"])

    region_res = client.get("/api/v1/knowledge-graph/region/us-east-1")
    assert region_res.status_code == status.HTTP_200_OK

    type_res = client.get("/api/v1/knowledge-graph/resource-type/ec2_instance")
    assert type_res.status_code == status.HTTP_200_OK
    assert all(n["resource_type"] == "ec2_instance" for n in type_res.json()["nodes"])


def test_api_invalid_twin_or_account(client):
    res1 = client.get("/api/v1/knowledge-graph/account/999999")
    assert res1.status_code == status.HTTP_404_NOT_FOUND

    res2 = client.get("/api/v1/knowledge-graph/twin/888888")
    assert res2.status_code == status.HTTP_404_NOT_FOUND

    res3 = client.post("/api/v1/knowledge-graph/sync/999999")
    assert res3.status_code == status.HTTP_404_NOT_FOUND
