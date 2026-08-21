import pytest
import uuid
from unittest.mock import patch
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.main import app
from app.models.cloud_account import CloudAccount
from app.models.resource import Resource
from app.models.digital_twin import DigitalTwin, DigitalTwinRelationship
from app.services.sync_service import CloudSyncService

client = TestClient(app)


def test_cloud_sync_service_full_workflow(db_session: Session):
    # 1. Create a test CloudAccount
    acc_id_str = f"sync-test-{uuid.uuid4().hex[:6]}"
    account = CloudAccount(
        provider="aws",
        account_name="Phase 9 Sync Test Account",
        account_id=acc_id_str,
        region="us-east-1"
    )
    db_session.add(account)
    db_session.commit()
    db_session.refresh(account)

    # 2. Trigger CloudSyncService sync
    summary = CloudSyncService.sync_cloud_account(
        db=db_session,
        account_id=account.id,
        mock_override=True
    )

    assert summary.account_id == account.id
    assert summary.provider == "aws"
    assert summary.resources_discovered > 0
    assert summary.resources_created > 0
    assert summary.twins_created > 0
    assert summary.status in ["success", "partial_success"]
    assert summary.duration_ms > 0

    # Verify PostgreSQL state
    resources = db_session.query(Resource).filter(Resource.cloud_account_id == account.id).all()
    twins = db_session.query(DigitalTwin).filter(DigitalTwin.cloud_account_id == account.id).all()
    assert len(resources) == summary.resources_discovered
    assert len(twins) == summary.twins_created


def test_cloud_sync_idempotency(db_session: Session):
    """
    IDEMPOTENCY TEST: Run synchronization TWICE with the same mock resources.
    Verify 0 duplicate PostgreSQL resources and 0 duplicate Digital Twins on second run.
    """
    acc_id_str = f"idempotent-{uuid.uuid4().hex[:6]}"
    account = CloudAccount(
        provider="aws",
        account_name="Idempotency Test Account",
        account_id=acc_id_str,
        region="us-east-1"
    )
    db_session.add(account)
    db_session.commit()
    db_session.refresh(account)

    # First Sync Run
    run1 = CloudSyncService.sync_cloud_account(db=db_session, account_id=account.id, mock_override=True)
    initial_resources_count = run1.resources_created
    initial_twins_count = run1.twins_created
    assert initial_resources_count > 0
    assert initial_twins_count > 0

    # Second Sync Run (Idempotency Check)
    run2 = CloudSyncService.sync_cloud_account(db=db_session, account_id=account.id, mock_override=True)

    assert run2.resources_created == 0, "Second sync must create 0 new resources"
    assert run2.resources_updated == initial_resources_count, "Second sync should update existing resources"
    assert run2.twins_created == 0, "Second sync must create 0 new digital twins"
    assert run2.twins_updated == initial_twins_count, "Second sync should update existing digital twins"

    # Verify total database record counts remain unchanged
    total_resources = db_session.query(Resource).filter(Resource.cloud_account_id == account.id).count()
    total_twins = db_session.query(DigitalTwin).filter(DigitalTwin.cloud_account_id == account.id).count()
    assert total_resources == initial_resources_count
    assert total_twins == initial_twins_count


def test_cloud_sync_neo4j_failure_resilience(db_session: Session):
    """
    FAILURE TEST: If Neo4j graph operations fail, PostgreSQL data must NOT be corrupted,
    sync completes with partial_success/warnings, and neo4j_synced=False.
    """
    acc_id_str = f"neo4j-fail-{uuid.uuid4().hex[:6]}"
    account = CloudAccount(
        provider="azure",
        account_name="Neo4j Failure Resilience Account",
        account_id=acc_id_str,
        region="eastus"
    )
    db_session.add(account)
    db_session.commit()
    db_session.refresh(account)

    # Patch Neo4j driver / queries to simulate graph database offline failure
    with patch("app.services.sync_service.sync_cloud_account_node", return_value=False):
        summary = CloudSyncService.sync_cloud_account(
            db=db_session,
            account_id=account.id,
            mock_override=True
        )

        assert summary.status == "partial_success"
        assert summary.neo4j_synced is False
        assert len(summary.warnings) > 0

        # PostgreSQL data must remain intact and valid
        resources = db_session.query(Resource).filter(Resource.cloud_account_id == account.id).all()
        assert len(resources) > 0


def test_cloud_sync_api_endpoints(db_session: Session):
    # Register cloud account via API
    acc_payload = {
        "provider": "aws",
        "account_name": "API Sync Account",
        "account_id": f"api-sync-{uuid.uuid4().hex[:6]}",
        "region": "us-east-1"
    }
    res_acc = client.post("/cloud-accounts/", json=acc_payload)
    assert res_acc.status_code == 201
    account_id = res_acc.json()["id"]

    # Trigger Sync API Endpoint
    res_sync = client.post(f"/api/v1/sync/account/{account_id}?mock_override=true")
    assert res_sync.status_code == 200
    sync_data = res_sync.json()
    assert sync_data["account_id"] == account_id
    assert sync_data["resources_discovered"] > 0
    assert sync_data["status"] in ["success", "partial_success"]

    # Check Sync Status API Endpoint
    res_status = client.get(f"/api/v1/sync/status/{account_id}")
    assert res_status.status_code == 200
    status_data = res_status.json()
    assert status_data["account_id"] == account_id
    assert status_data["total_resources"] > 0
    assert status_data["status"] == "synced"


def test_cloud_sync_nonexistent_account_handling():
    res = client.post("/api/v1/sync/account/999999")
    assert res.status_code == 404

    res_status = client.get("/api/v1/sync/status/999999")
    assert res_status.status_code == 404
